package burstgate

// DEC-0265 (S242): the re-anchor rule, replayed through the real Demodulate and
// Parse. tests/test_reanchor_patch.py copies this file next to
// timegate_replay_test.go, whose helpers it uses, and runs it.

import (
	"bytes"
	"testing"

	"lheijst/rtldavis/timegate"
)

// reanchorRun is timeRun with main.go's check as DEC-0265 left it: Judge in place
// of Off. A frame Judge re-anchors on is accepted like any other.
func reanchorRun(tol int64, batches [][]decode) (accepted []decode, offsched, reanchored int) {
	g := New(window)
	var lastMsg []byte
	var lastPos, anchor, cand int64
	const dupWindow = fs / 2
	synced := false
	for _, batch := range batches {
		pos := make([]int64, len(batch))
		for i, d := range batch {
			pos[i] = d.pos
		}
		conflict := g.Conflicts(pos)
		for i, d := range batch {
			if lastMsg != nil && bytes.Equal(d.data, lastMsg) && d.pos-lastPos < dupWindow {
				continue
			}
			if conflict[i] >= 0 || g.Copy(d.pos) {
				continue
			}
			if synced {
				v := timegate.Judge(timegate.Offset(ns(d.pos), anchor, periodNs), ns(d.pos), &cand, periodNs, tol)
				if v == timegate.Drop {
					offsched++
					continue
				}
				if v == timegate.Reanchor {
					reanchored++
				}
			}
			lastMsg, lastPos = d.data, d.pos
			g.Accept(d.pos)
			anchor = ns(d.pos)
			synced = true
			accepted = append(accepted, d)
		}
	}
	return
}

var (
	real4 = []byte{0x84, 0x12, 0x34, 0x56, 0x78, 0x04}
	real5 = []byte{0x84, 0x12, 0x34, 0x56, 0x78, 0x05}
)

func TestAScheduleThatMovesIsFollowedFromItsSecondFrame(t *testing.T) {
	const start = 4000
	const shift = -120691 // 449 ms early, the step of 2026-12-06
	batches := plant(t, 7, map[int][]byte{
		start:                   real1,
		start + loop4:           real2,
		start + 2*loop4 + shift: real3,
		start + 3*loop4 + shift: real4,
		start + 4*loop4 + shift: real5,
	})
	accepted, offsched, reanchored := reanchorRun(tolerance, batches)
	if !same(payloads(accepted), [][]byte{real1, real2, real4, real5}) {
		t.Fatalf("accepted %02X", payloads(accepted))
	}
	if offsched != 1 || reanchored != 1 {
		t.Fatalf("offsched=%d reanchored=%d", offsched, reanchored)
	}

	// POSITIVE CONTROL: the gate as shipped before DEC-0265 drops every frame of
	// the moved schedule.
	accepted, offsched, _ = timeRun(tolerance, batches)
	if !same(payloads(accepted), [][]byte{real1, real2}) || offsched != 3 {
		t.Fatalf("before DEC-0265: accepted %02X, offsched %d", payloads(accepted), offsched)
	}
}

func TestANoiseDecodeIsStillDroppedWhenTwoOffScheduleFramesCanReanchor(t *testing.T) {
	const start = 4000
	const off = 300000 // 1.116 s after the second frame: a random phase
	batches := plant(t, 5, map[int][]byte{
		start:               real1,
		start + loop4:       real2,
		start + loop4 + off: noise,
		start + 2*loop4:     real3,
		start + 3*loop4:     real4,
	})
	accepted, offsched, reanchored := reanchorRun(tolerance, batches)
	if !same(payloads(accepted), [][]byte{real1, real2, real3, real4}) {
		t.Fatalf("accepted %02X", payloads(accepted))
	}
	if offsched != 1 || reanchored != 0 {
		t.Fatalf("offsched=%d reanchored=%d", offsched, reanchored)
	}
}

func TestTwoNoiseDecodesThatDisagreeAreBothDropped(t *testing.T) {
	const start = 4000
	batches := plant(t, 9, map[int][]byte{
		start:                    real1,
		start + loop4:            real2,
		start + loop4 + 300000:   noise,
		start + 2*loop4 + 420000: {0xE4, 0x0E, 0x21, 0x10, 0x77, 0x56},
		start + 4*loop4:          real3,
	})
	accepted, offsched, reanchored := reanchorRun(tolerance, batches)
	if !same(payloads(accepted), [][]byte{real1, real2, real3}) {
		t.Fatalf("accepted %02X", payloads(accepted))
	}
	if offsched != 2 || reanchored != 0 {
		t.Fatalf("offsched=%d reanchored=%d", offsched, reanchored)
	}
}
