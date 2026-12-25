package timegate

// DEC-0265 (S242): the decoder's clock and the re-anchor rule.
// tests/test_reanchor_patch.py copies this file into the patched tree's timegate/
// directory and runs it.
//
// The two arrival lists are real. They are the decoder's own time stamps, in
// microseconds from the first, for every decode of this station's frames in two
// spells of 2026-12-06, when the host's clock moved: 449 ms in one step in the
// first, and a drift to 353 ms in the second. The gate as shipped dropped 51 real
// frames in the first spell and 27 in the second (a few were decoded twice, so the
// lists hold 53 and 28 dropped decodes). A second receiver on another host decoded
// 414 of the 427 frames sent in those twenty minutes, so the station never moved.

import (
	"testing"
	"time"
)

const us = int64(1000)

var stepArrivals = []int64{
	0, 2812877, 5627811, 8440988, 11255852, 14068575, 16883365, 19246809, 19248547, 22061483,
	24876175, 27688713, 30503383, 33316302, 36130617, 38943582, 41758243, 44570812, 47385508,
	50200181, 52973680, 55727980, 58498948, 61285012, 64078169, 66879204, 69682399, 72490629,
	75299159, 78110796, 80923375, 83735853, 86572461, 89400320, 92225261, 95044873, 97864420,
	100680629, 103497583, 106311731, 109127494, 111942889, 114755991, 117567497, 120372571,
	123180484, 125987276, 128796989, 131605559, 134416497, 137225770, 137227873, 140037512,
	142849600, 145660202, 148472774, 151283415, 154096340, 156907647, 159720788,
}

var slewArrivals = []int64{
	0, 2812765, 5627686, 8440760, 11255228, 14092084, 17007973, 19891423, 22750840, 25597565,
	28432368, 31261989, 34084827, 36906541, 39724316, 42542312, 45357150, 45359243, 48173398,
	50989157, 53802808, 56618003, 59430926, 62245838, 65058924, 67873713, 70686360, 73501090,
	76315799, 79128751, 81943447, 84756030, 87570706, 90383298, 92771620, 95584575, 98399237,
	101211786, 104026456, 106841144, 109654070,
}

// loneNoise is every other frame the gate dropped in 31 days of one station's logs
// (2026-11-25 to 12-25): its offset from the schedule, in ms. Each is one frame of
// noise that passed the CRC.
var loneNoise = []float64{-1344.1, -616.4, 310.5, 343.0, -648.5, 759.9, -526.8, 418.9, -528.6, 645.5, -679.3, 699.0, 1160.0}

// replay runs arrival times through the gate the way main.go does: a frame the
// gate accepts anchors the schedule, a dropped one does not. With confirm false it
// is the gate as shipped before DEC-0265.
func replay(arrivals []int64, confirm bool) (accepted, dropped, reanchored int) {
	last := anchor + arrivals[0]*us
	var cand int64
	accepted = 1
	for _, a := range arrivals[1:] {
		t := anchor + a*us
		offset := Offset(t, last, period)
		v := Accept
		if confirm {
			v = Judge(offset, t, &cand, period, tol)
		} else if Off(offset, tol) {
			v = Drop
		}
		switch v {
		case Drop:
			dropped++
		case Reanchor:
			reanchored++
			last = t
		default:
			accepted++
			last = t
		}
	}
	return
}

func TestAStepOfTheClockCostsOneSlotNotFiftyOne(t *testing.T) {
	_, before, _ := replay(stepArrivals, false)
	if before != 53 {
		t.Fatalf("as shipped the gate dropped %d decodes here, want 53 (51 frames, two of them decoded twice)", before)
	}
	accepted, dropped, reanchored := replay(stepArrivals, true)
	// The first frame after the step is dropped, and it was decoded twice. The
	// next one confirms it.
	if dropped != 2 || reanchored != 1 {
		t.Fatalf("dropped %d, re-anchored %d; want 2 and 1", dropped, reanchored)
	}
	if accepted+dropped+reanchored != len(stepArrivals) {
		t.Fatalf("frames unaccounted for")
	}
}

func TestADriftOfTheClockCostsTwoSlotsNotTwentySeven(t *testing.T) {
	_, before, _ := replay(slewArrivals, false)
	if before != 28 {
		t.Fatalf("as shipped the gate dropped %d decodes here, want 28 (27 frames, one decoded twice)", before)
	}
	_, dropped, reanchored := replay(slewArrivals, true)
	// One frame is lost where the drift passes the tolerance, and one where the
	// clock jumps back at the end.
	if dropped != 2 || reanchored != 2 {
		t.Fatalf("dropped %d, re-anchored %d; want 2 and 2", dropped, reanchored)
	}
}

func TestALoneNoiseFrameIsStillDropped(t *testing.T) {
	for _, off := range loneNoise {
		for at := 3; at < 20; at += 7 {
			last := anchor
			var cand int64
			dropped, reanchored := 0, 0
			for k := int64(1); k <= 40; k++ {
				if int(k) == at {
					n := last + period + int64(off*1e6)
					switch Judge(Offset(n, last, period), n, &cand, period, tol) {
					case Drop:
						dropped++
					case Reanchor:
						reanchored++
					default:
						t.Fatalf("noise at %+.1f ms was accepted", off)
					}
				}
				real := anchor + k*period
				if v := Judge(Offset(real, last, period), real, &cand, period, tol); v != Accept {
					t.Fatalf("noise at %+.1f ms: real frame %d got verdict %d", off, k, v)
				}
				last = real
			}
			if dropped != 1 || reanchored != 0 {
				t.Fatalf("noise at %+.1f ms: dropped %d, re-anchored %d", off, dropped, reanchored)
			}
		}
	}
}

func TestJudge(t *testing.T) {
	type frame struct {
		at   int64 // ns after the anchor
		want Verdict
	}
	for name, frames := range map[string][]frame{
		"on schedule":                             {{period, Accept}, {2 * period, Accept}},
		"inside the tolerance":                    {{period + 99*ms, Accept}},
		"one frame off":                           {{period + 400*ms, Drop}},
		"the next frame agrees":                   {{period + 400*ms, Drop}, {2*period + 405*ms, Reanchor}},
		"agrees two slots later":                  {{period + 400*ms, Drop}, {3*period + 395*ms, Reanchor}},
		"agrees three slots later":                {{period - 600*ms, Drop}, {4*period - 600*ms, Reanchor}},
		"four slots later is too late":            {{period + 400*ms, Drop}, {5*period + 400*ms, Drop}},
		"the same burst decoded twice":            {{period + 400*ms, Drop}, {period + 402*ms, Drop}},
		"then its next frame agrees":              {{period + 400*ms, Drop}, {period + 402*ms, Drop}, {2*period + 400*ms, Reanchor}},
		"two that disagree":                       {{period + 400*ms, Drop}, {2*period + 700*ms, Drop}},
		"the second of those can confirm":         {{period + 400*ms, Drop}, {2*period + 700*ms, Drop}, {3*period + 700*ms, Reanchor}},
		"a frame on schedule clears it":           {{period + 400*ms, Drop}, {2 * period, Accept}, {3*period + 400*ms, Drop}},
		"after a re-anchor it starts over":        {{period + 400*ms, Drop}, {2*period + 400*ms, Reanchor}, {3*period + 900*ms, Drop}},
		"a re-anchor forgets the frame before it": {{period + 400*ms, Drop}, {2*period + 490*ms, Reanchor}, {3*period + 380*ms, Drop}},
	} {
		last := anchor
		var cand int64
		for i, f := range frames {
			arrival := anchor + f.at
			got := Judge(Offset(arrival, last, period), arrival, &cand, period, tol)
			if got != f.want {
				t.Errorf("%s: frame %d got verdict %d, want %d", name, i, got, f.want)
			}
			if got != Drop {
				last = arrival
			}
		}
	}
}

func TestTheGateTurnedOffAcceptsEverything(t *testing.T) {
	var cand int64
	for _, off := range []int64{0, 400 * ms, -900 * ms} {
		arrival := anchor + period + off
		if v := Judge(Offset(arrival, anchor, period), arrival, &cand, period, 0); v != Accept || cand != 0 {
			t.Fatalf("offset %d: verdict %d, candidate %d", off, v, cand)
		}
	}
}

func TestWithNoScheduleEveryFrameIsAccepted(t *testing.T) {
	var cand int64
	arrival := anchor + 777*ms
	if v := Judge(Offset(arrival, 0, period), arrival, &cand, period, tol); v != Accept {
		t.Fatalf("verdict %d", v)
	}
}

func TestTheDecodersClockNeverRunsBackwardAndStartsOnTheHostsClock(t *testing.T) {
	a := Now()
	if d := time.Now().UnixNano() - a; d < -int64(time.Second) || d > int64(time.Second) {
		t.Fatalf("the decoder's clock is %d ns from the host's at start", d)
	}
	for i := 0; i < 100000; i++ {
		b := Now()
		if b < a {
			t.Fatalf("clock went back by %d ns", a-b)
		}
		a = b
	}
	time.Sleep(20 * time.Millisecond)
	if d := Now() - a; d < 15*ms || d > 500*ms {
		t.Fatalf("20 ms of sleep measured as %d ns", d)
	}
}

func TestAHostTimeIsTurnedIntoTheDecodersClock(t *testing.T) {
	wall := time.Now().UnixNano()
	if d := FromWall(wall) - Now(); d < -50*ms || d > 50*ms {
		t.Fatalf("a host time read now is %d ns from the decoder's clock", d)
	}
	if d := FromWall(wall-3*int64(time.Second)) - FromWall(wall); d < -3050*ms || d > -2950*ms {
		t.Fatalf("3 s earlier on the host is %d ns earlier here", d)
	}
}
