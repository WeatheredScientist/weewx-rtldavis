// Package rtlsdr here is a stand-in for the gortlsdr wrapper: no radio, no cgo.
//
// tests/test_missdiag_patch.py copies this file over the vendored wrapper, so the whole
// decoder runs in CI: its hop timer, its schedule, its log. It sends one station (id 4,
// EU pattern) in real time. A packet is heard only while the decoder is tuned to the
// channel the packet is on, as on the air. Environment:
//
//	FAKE_SKIP       number of a packet the station does not send (1 = the first)
//	FAKE_NOISE_AT   number of a packet that gets a CRC-valid noise frame near it
//	FAKE_NOISE_MS   when that noise starts, ms after the packet starts (may be negative)
//	FAKE_DIE_S      seconds after which no more samples arrive
package rtlsdr

import (
	"math"
	"math/rand"
	"os"
	"strconv"
	"sync/atomic"
	"time"
)

type Context struct{ freq int64 }
type UserCtx interface{}

func GetDeviceCount() int { return 1 }
func GetDeviceUsbStrings(int) (string, string, string, error) {
	return "stand-in", "no radio", "1", nil
}
func Open(int) (*Context, error)                 { return &Context{}, nil }
func (d *Context) Close() error                  { return nil }
func (d *Context) SetSampleRate(int) error       { return nil }
func (d *Context) SetTunerGainMode(bool) error   { return nil }
func (d *Context) GetTunerGains() ([]int, error) { return []int{372}, nil }
func (d *Context) SetTunerGain(int) error        { return nil }
func (d *Context) GetTunerGain() int             { return 372 }
func (d *Context) SetFreqCorrection(int) error   { return nil }
func (d *Context) ResetBuffer() error            { return nil }
func (d *Context) CancelAsync() error            { return nil }
func (d *Context) SetCenterFreq(f int) error {
	atomic.StoreInt64(&d.freq, int64(f))
	return nil
}

const (
	rate   = 268800
	symbol = 14
	period = 756000 // 2.8125 s, transmitter id 4
)

// The EU channels in the order the station visits them.
var visits = [5]int64{868077250, 868317250, 868557250, 868197250, 868437250}

func crc(b []byte) (c uint16) {
	for _, x := range b {
		c ^= uint16(x) << 8
		for i := 0; i < 8; i++ {
			if c&0x8000 != 0 {
				c = c<<1 ^ 0x1021
			} else {
				c <<= 1
			}
		}
	}
	return c
}

// frame turns six payload bytes into the bits on the air: lead-in, sync word, then
// payload and CRC with each byte's bits reversed.
func frame(payload []byte) (bits []byte) {
	put := func(b byte, reversed bool) {
		for i := 0; i < 8; i++ {
			shift := uint(7 - i)
			if reversed {
				shift = uint(i)
			}
			bits = append(bits, b>>shift&1)
		}
	}
	for _, b := range []byte{0xAA, 0xAA, 0xAA, 0xAA, 0xCB, 0x89} {
		put(b, false)
	}
	c := crc(payload)
	for _, b := range append(append([]byte{}, payload...), byte(c>>8), byte(c)) {
		put(b, true)
	}
	put(0xAA, false)
	return bits
}

func setting(name string, missing float64) float64 {
	if v, err := strconv.ParseFloat(os.Getenv(name), 64); err == nil {
		return v
	}
	return missing
}

func toByte(x float64) byte {
	return byte(math.Max(0, math.Min(255, math.Round(127.4+127.6*x))))
}

func (d *Context) ReadAsync(f func([]byte), _ *UserCtx, _, bufLen int) error {
	skip := int64(setting("FAKE_SKIP", 0))
	noiseAt := int64(setting("FAKE_NOISE_AT", 0))
	noiseMs := setting("FAKE_NOISE_MS", 0)
	die := setting("FAKE_DIE_S", math.Inf(1))
	start := func(n int64) int64 { return (n-1)*period + period/2 }
	noise := int64(-1)
	if noiseAt > 0 {
		noise = start(noiseAt) + int64(noiseMs*rate/1000)
	}

	rng := rand.New(rand.NewSource(1))
	began := time.Now()
	var sending []byte
	var since int64
	phase := 0.0
	for s := int64(0); ; {
		if float64(s)/rate > die {
			select {} // the dongle is gone: librtlsdr never calls back again
		}
		buf := make([]byte, bufLen)
		for i := 0; i < bufLen; i += 2 {
			if n := s/period + 1; s == start(n) && n != skip {
				off := atomic.LoadInt64(&d.freq) - visits[(n-1)%5]
				if off > -20000 && off < 20000 {
					sending, since = frame([]byte{0x54, byte(n), 0x40, 0xE1, 0x03, 0x00}), s
				}
			}
			if s == noise {
				sending, since = frame([]byte{0x04, 0xAA, 0x31, 0x77, 0x19, 0x55}), s
			}
			amp, freq := 0.0, -float64(rate)/4
			if k := int(s-since) / symbol; sending != nil && k < len(sending) {
				amp = 0.3
				freq += 9600 * (2*float64(sending[k]) - 1)
			} else {
				sending = nil
			}
			phase += 2 * math.Pi * freq / rate
			buf[i] = toByte(amp*math.Cos(phase) + 0.02*rng.NormFloat64())
			buf[i+1] = toByte(amp*math.Sin(phase) + 0.02*rng.NormFloat64())
			s++
		}
		f(buf)
		ahead := time.Duration(float64(s)/rate*1e9) - time.Since(began)
		if ahead > 2*time.Millisecond {
			time.Sleep(ahead)
		} else if ahead < -time.Second {
			// The process was stopped. A real dongle keeps sampling and nobody reads it.
			s += int64(-ahead.Seconds() * rate)
		}
	}
}
