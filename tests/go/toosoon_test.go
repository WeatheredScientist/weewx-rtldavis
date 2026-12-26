package timegate

// DEC-0268 (S246): a frame that comes too soon after a real one.
// tests/test_missdiag_patch.py copies this file into the patched tree's timegate/
// directory, beside timegate_test.go, and runs it.

import (
	"math/rand"
	"testing"
)

func TestANoiseFrameJustAfterARealOneIsDropped(t *testing.T) {
	for _, after := range []int64{1 * ms, 60 * ms, 99 * ms, 100 * ms, 700 * ms, period/2 - 1} {
		// POSITIVE CONTROL: up to the tolerance, Judge alone lets it through.
		var cand int64
		if v := Judge(after, anchor+after, &cand, period, tol); (v == Accept) != (after <= tol) {
			t.Fatalf("%d ns after a real frame: Judge alone says %d", after, v)
		}
		cand = 0
		if v := JudgeSince(anchor, after, anchor+after, &cand, period, tol); v != Drop {
			t.Fatalf("%d ns after a real frame: verdict %d", after, v)
		}
		// The station's next frame is on schedule and clears the memory of the noise.
		next := anchor + period
		if v := JudgeSince(anchor, Offset(next, anchor, period), next, &cand, period, tol); v != Accept || cand != 0 {
			t.Fatalf("the next real frame got verdict %d, candidate %d", v, cand)
		}
	}
}

// A miss moves the schedule on but is not a frame, so main.go passes the last ACCEPTED
// arrival. With the schedule's own time instead, a station whose frames moved to 0.4
// periods after their slots would be too soon after every miss, and never followed.
func TestAScheduleThatMovedToJustAfterItsSlotIsStillFollowed(t *testing.T) {
	var cand int64
	shift := period * 4 / 10
	first := anchor + shift
	if v := JudgeSince(anchor, Offset(first, anchor, period), first, &cand, period, tol); v != Drop {
		t.Fatalf("first moved frame: verdict %d", v)
	}
	schedule := anchor + period // one miss booked
	second := schedule + shift
	if v := JudgeSince(anchor, Offset(second, schedule, period), second, &cand, period, tol); v != Reanchor {
		t.Fatalf("second moved frame: verdict %d", v)
	}
}

func TestLaterFramesAreJudgedExactlyAsBefore(t *testing.T) {
	rng := rand.New(rand.NewSource(1))
	for i := 0; i < 200000; i++ {
		arrival := anchor + period/2 + rng.Int63n(5*period)
		offset := Offset(arrival, anchor, period)
		a := int64(0)
		if rng.Intn(2) == 1 {
			a = arrival - rng.Int63n(4*period)
		}
		b := a
		va, vb := Judge(offset, arrival, &a, period, tol), JudgeSince(anchor, offset, arrival, &b, period, tol)
		if va != vb || a != b {
			t.Fatalf("arrival %d: %d and %d, candidates %d and %d", arrival-anchor, va, vb, a, b)
		}
	}
}

func TestTooSoonIsOffWithTheGateAndBeforeTheFirstFrame(t *testing.T) {
	if TooSoon(anchor+60*ms, anchor, period, 0) {
		t.Fatal("on with -tolerance 0")
	}
	if TooSoon(anchor, 0, period, tol) {
		t.Fatal("on before any frame was accepted")
	}
}
