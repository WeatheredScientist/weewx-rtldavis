package missdiag

// DEC-0267 and DEC-0269 (S246): does the measurement tell the causes of a miss apart?
// Synthetic packets go through the real Demodulate and Parse, and the tracker describes
// the slot of every packet that was not decoded. The lines are written to $MISS_OUT;
// tests/test_missdiag_patch.py names each with the driver's own rules and holds the
// result to the table in docs/MISS-CAUSE-DESIGN.md.

import (
	"bytes"
	"fmt"
	"math"
	"math/rand"
	"os"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/lheijst/rtldavis/protocol"
)

const (
	fs      = 268800
	block   = 512
	symbol  = 14
	leadIn  = 32 * symbol
	spacing = 50 * block // the test's loop period, 95 ms: long enough for a noise figure
	noise   = 0.02       // per I and Q
	strong  = 20.0       // dB, the station's usual signal to noise
)

func airBits(p *protocol.Parser, payload []byte) (bits []byte) {
	put := func(b byte) {
		for i := 7; i >= 0; i-- {
			bits = append(bits, b>>uint(i)&1)
		}
	}
	c := p.Checksum(payload)
	for _, b := range []byte{0xAA, 0xAA, 0xAA, 0xAA, 0xCB, 0x89} {
		put(b)
	}
	for _, b := range append(append([]byte{}, payload...), byte(c>>8), byte(c)) {
		put(protocol.SwapBitOrder(b))
	}
	put(0xAA)
	return bits
}

func amplitude(snr float64) float64 {
	return math.Sqrt(2 * noise * noise * math.Pow(10, snr/10))
}

// jammer is another device: 2-FSK at half the bit rate, off to one side.
type jammer struct {
	from, n     int // samples; from counts from the start of the slot
	amp, offset float64
}

func toNs(samples int) int64 { return int64(samples) * 1000000000 / fs }

// trial sends one packet at amplitude first, which the decoder must receive, and one at
// amplitude second a loop period later. It returns the tracker's line if the second was
// missed, and whether the trial counts at all.
func trial(r *rand.Rand, first, second float64, jam *jammer) (line string, valid bool) {
	p := protocol.NewParser(symbol, "US")
	tr := New(fs, p.Cfg.BufferLength, leadIn, 0, int64(time.Hour))
	payload := make([]byte, 6)
	r.Read(payload)
	payload[0] = payload[0]&0xF8 | 4
	bits := airBits(&p, payload)

	one := 30*block + r.Intn(block) // 57 ms of noise first, for a noise figure
	slot := one + spacing
	var phase, jamPhase, jamFreq = r.Float64() * 6, r.Float64() * 6, 0.0
	buf := make([]byte, 2*block)
	toByte := func(x float64) byte {
		return byte(math.Max(0, math.Min(255, math.Round(127.4+127.6*x))))
	}
	heardOne, heardTwo := false, false
	blocks := slot/block + 30
	for b := 0; b < blocks; b++ {
		for i := 0; i < block; i++ {
			s := b*block + i
			re, im := noise*r.NormFloat64(), noise*r.NormFloat64()
			for _, tx := range []struct {
				at  int
				amp float64
			}{{one, first}, {slot, second}} {
				k := s - tx.at
				if k < 0 || k/symbol >= len(bits) || tx.amp == 0 {
					continue
				}
				phase += 2 * math.Pi * (-0.25 + 9600*(2*float64(bits[k/symbol])-1)/fs)
				re += tx.amp * math.Cos(phase)
				im += tx.amp * math.Sin(phase)
			}
			if jam != nil {
				if k := s - slot - jam.from; k >= 0 && k < jam.n {
					if k%(2*symbol) == 0 {
						jamFreq = jam.offset + 7000*float64(2*r.Intn(2)-1)
					}
					jamPhase += 2 * math.Pi * (-0.25 + jamFreq/fs)
					re += jam.amp * math.Cos(jamPhase)
					im += jam.amp * math.Sin(jamPhase)
				}
			}
			buf[2*i], buf[2*i+1] = toByte(re), toByte(im)
		}
		msgs := p.Parse(p.Demodulate(buf))
		tr.Feed(p.Demodulator.Filtered[1:])
		for _, m := range msgs {
			if !bytes.Equal(m.Data[:6], payload) {
				continue
			}
			if b*block > one+spacing/2 {
				heardTwo = true
			} else if !heardOne {
				heardOne = true
				tr.Accept(4, 38, int64(b+1)*block+int64(m.Idx), toNs((b+1)*block))
			}
		}
	}
	if !heardOne {
		return "", false
	}
	if heardTwo {
		return "", true
	}
	return tr.Miss(4, 38, toNs(spacing), tr.last[4].time+toNs(spacing), toNs(blocks*block)), true
}

func TestScenarios(t *testing.T) {
	out := os.Getenv("MISS_OUT")
	if out == "" {
		t.Skip("MISS_OUT not set")
	}
	usual := amplitude(strong)
	short := func(r *rand.Rand, rel float64) *jammer { // 2 to 42 ms, somewhere over the slot
		n := int((2 + 40*r.Float64()) / 1000 * fs)
		return &jammer{r.Intn(n+1500) - n, n, usual * math.Pow(10, rel/20), 40000*r.Float64() - 20000}
	}
	long := func(r *rand.Rand, rel float64) *jammer { // most of the time the tracker sees
		return &jammer{-38 * block, 70 * block, usual * math.Pow(10, rel/20), 20000*r.Float64() - 10000}
	}
	type setup func(r *rand.Rand) (float64, float64, *jammer)
	var lines []string
	for _, sc := range []struct {
		name string
		n    int
		make setup
	}{
		{"nothing sent", 400, func(r *rand.Rand) (float64, float64, *jammer) { return usual, 0, nil }},
		{"weak", 400, func(r *rand.Rand) (float64, float64, *jammer) { return usual, amplitude(4*r.Float64() - 2), nil }},
		{"interferer -10 dB", 400, func(r *rand.Rand) (float64, float64, *jammer) { return usual, usual, short(r, -10) }},
		{"interferer -3 dB", 400, func(r *rand.Rand) (float64, float64, *jammer) { return usual, usual, short(r, -3) }},
		{"interferer equal", 400, func(r *rand.Rand) (float64, float64, *jammer) { return usual, usual, short(r, 0) }},
		{"interferer +10 dB", 400, func(r *rand.Rand) (float64, float64, *jammer) { return usual, usual, short(r, 10) }},
		{"interferer, not sent", 400, func(r *rand.Rand) (float64, float64, *jammer) { return usual, 0, short(r, 0) }},
		{"long interferer equal", 200, func(r *rand.Rand) (float64, float64, *jammer) { return usual, usual, long(r, 0) }},
		{"long interferer +10 dB", 200, func(r *rand.Rand) (float64, float64, *jammer) { return usual, usual, long(r, 10) }},
		{"always near the limit", 400, func(r *rand.Rand) (float64, float64, *jammer) { return amplitude(1.5), amplitude(1.5), nil }},
	} {
		// Eight streams of random numbers whatever the machine, so the counts repeat.
		const streams = 8
		results := make([][]string, streams)
		var wg sync.WaitGroup
		for g := 0; g < streams; g++ {
			wg.Add(1)
			go func(g int) {
				defer wg.Done()
				r := rand.New(rand.NewSource(int64(100 + g)))
				for i := g; i < sc.n; i += streams {
					a, b, jam := sc.make(r)
					line, valid := trial(r, a, b, jam)
					switch {
					case !valid:
						results[g] = append(results[g], "invalid")
					case line == "":
						results[g] = append(results[g], "heard")
					default:
						results[g] = append(results[g], line)
					}
				}
			}(g)
		}
		wg.Wait()
		for _, rs := range results {
			for _, l := range rs {
				lines = append(lines, sc.name+"|"+l)
			}
		}
	}
	if err := os.WriteFile(out, []byte(strings.Join(lines, "\n")+"\n"), 0o644); err != nil {
		t.Fatal(err)
	}
}

// fill feeds n steps of constant power (dB).
func fill(tr *Tracker, n int, level float64) {
	v := complex(math.Pow(10, level/20), 0)
	step := make([]complex128, Chunk)
	for i := range step {
		step[i] = v
	}
	for i := 0; i < n; i++ {
		tr.Feed(step)
	}
}

func field(line, key string) string {
	for _, f := range strings.Fields(line) {
		if v, ok := strings.CutPrefix(f, key+"="); ok {
			return v
		}
	}
	return ""
}

func TestTheSlotIsFoundByCountingSamplesAcrossMissedSlots(t *testing.T) {
	const period = 1000 * Chunk
	for _, missed := range []int{1, 2, 7} {
		tr := New(fs, 0, 0, 0, 1)
		fill(tr, 500, -40)
		fill(tr, 13, -10) // the accepted packet: steps 500 to 512
		tr.Accept(4, 5, 500*Chunk, toNs(513*Chunk))
		fill(tr, 1000*missed-13, -40)
		fill(tr, 13, -25) // the packet that was not decoded
		fill(tr, 700, -40)
		visit := toNs(513*Chunk) + int64(missed)*toNs(period)
		line := tr.Miss(4, 5, toNs(period), visit, toNs(int(tr.n)*Chunk))
		for key, want := range map[string]string{"noise": "-40.0", "floor": "-40.0", "usual": "-10.0",
			"slot": "-25.0", "burst": "-25.0", "at": "0.0", "len": "6.2", "short": "0"} {
			if got := field(line, key); got != want {
				t.Fatalf("%d periods on, %s=%s, want %s: %s", missed, key, got, want, line)
			}
		}
	}
}

func TestLostSamplesAreCountedAndAnUnreadSlotIsNotMeasured(t *testing.T) {
	tr := New(fs, 0, 0, 0, 1)
	fill(tr, 513, -40)
	tr.Accept(4, 5, 500*Chunk, toNs(513*Chunk))
	fill(tr, 100, -40) // then the host stops: 1,600 steps of time, 100 of samples
	line := tr.Miss(4, 5, toNs(1000*Chunk), toNs(1513*Chunk), toNs((513+1600)*Chunk))
	if field(line, "slot") != "-" || field(line, "burst") != "-" || field(line, "short") != fmt.Sprint(1500*Chunk) {
		t.Fatal(line)
	}
}

func TestAChannelNeverHeardBorrowsTheOthersLevels(t *testing.T) {
	tr := New(fs, 0, 0, 0, 1)
	for ch, level := range []float64{-10, -12, -30} {
		tr.Hopped()
		fill(tr, 300, -40)
		at := tr.n
		fill(tr, 13, level)
		tr.Accept(4, ch, at*Chunk, toNs(int(tr.n)*Chunk))
	}
	if v, ok := tr.usual(4, 9); !ok || math.Abs(v+12) > 0.1 {
		t.Fatalf("usual %f %v", v, ok)
	}
	if v, ok := tr.usualNoise(9); !ok || math.Abs(v+40) > 0.1 {
		t.Fatalf("noise %f %v", v, ok)
	}
	if _, ok := tr.usual(3, 0); ok {
		t.Fatal("transmitter 3 was never heard")
	}
}

func TestNoiseIsTakenOnTheCurrentChannelOnly(t *testing.T) {
	tr := New(fs, 0, 0, 0, 1)
	fill(tr, 1500, -20)
	tr.Hopped()
	fill(tr, settle, -20)
	fill(tr, minNoise-1, -40)
	if _, ok := tr.floor(); ok {
		t.Fatal("a noise figure from too few steps")
	}
	fill(tr, 1, -40)
	if v, ok := tr.floor(); !ok || math.Abs(v+40) > 0.1 {
		t.Fatalf("noise %f %v", v, ok)
	}
}

func TestTheRingReachesTheSlotWhenTheDecoderWaitsLonger(t *testing.T) {
	if a, b := len(New(fs, 0, 0, 0, 1).ring), len(New(fs, 0, 0, 1000, 1).ring); a != 2100 || b != 4200 {
		t.Fatalf("%d steps, %d with -ex 1000", a, b)
	}
}

func TestNoTransmitterOrChannelNumberCanPanic(t *testing.T) {
	tr := New(fs, 0, 0, -5, 1)
	for _, id := range []int{-1, 0, 7, 8, 99} {
		for _, ch := range []int{-1, 0, 50, 64} {
			tr.Accept(id, ch, -5, 0)
			tr.Miss(id, ch, 0, 0, 0)
			tr.Miss(id, ch, 1, 1<<62, 1<<62)
		}
	}
}

func TestChanStatsComesOnceAnIntervalWithOneLinePerTransmitter(t *testing.T) {
	tr := New(fs, 0, 0, 0, 100)
	fill(tr, 500, -40)
	fill(tr, 13, -10)
	tr.Accept(4, 38, 500*Chunk, 1)
	tr.Accept(2, 7, 500*Chunk, 1)
	if l := tr.ChanStats(1); l != nil {
		t.Fatal("the first call only starts the clock", l)
	}
	if l := tr.ChanStats(100); l != nil {
		t.Fatal("too early", l)
	}
	want := "chan_stats: id=2 usual/noise 7:-10.0/-40.0|chan_stats: id=4 usual/noise 38:-10.0/-40.0"
	if l := strings.Join(tr.ChanStats(101), "|"); l != want {
		t.Fatal(l)
	}
	if l := tr.ChanStats(102); l != nil {
		t.Fatal("twice", l)
	}
}

func TestHealthReportsAndResets(t *testing.T) {
	h := NewHealth(fs, 0)
	raw := make([]byte, 2*block)
	for i := range raw {
		raw[i] = 127
	}
	raw[0], raw[clipStride] = 0, 255 // two of the 147 bytes looked at
	raw[1] = 255                     // not one of them
	second := int64(time.Second)
	for i := 1; i <= 525; i++ {
		h.Block(raw, int64(i)*second/525)
	}
	if got, want := h.Report(second, 0), "rx_stats: samples=268800 expected=268800 gap_ms=1 late_ms=0 clip=1.36%"; got != want {
		t.Fatal(got)
	}
	// The samples stop: the open gap counts, and nothing divides by zero.
	if got, want := h.Report(4*second, 5e9), "rx_stats: samples=0 expected=806400 gap_ms=3000 late_ms=5000 clip=0.00%"; got != want {
		t.Fatal(got)
	}
}
