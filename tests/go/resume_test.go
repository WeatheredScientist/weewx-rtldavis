package resume

import (
	"strings"
	"testing"
	"time"
)

func TestParseGivesTheFramesInTheDecodersOrder(t *testing.T) {
	got, err := Parse("4:17:2812,0:50:3599999,6:1:5", []int{0, 4}, 51)
	want := []Frame{{0, 50, 3599999 * int64(time.Millisecond)}, {4, 17, 2812 * int64(time.Millisecond)}}
	if err != nil || len(got) != 2 || got[0] != want[0] || got[1] != want[1] {
		t.Fatalf("got %v, %v", got, err)
	}
}

func TestParseRefusesEveryDoubt(t *testing.T) {
	for in, says := range map[string]string{
		"":                  "cannot read",
		"4:17":              "cannot read",
		"4:17:x":            "cannot read",
		"4:17:1:2":          "cannot read",
		"4:17:1,":           "cannot read",
		"4:51:1000":         "no channel 51",
		"4:-1:1000":         "no channel -1",
		"4:17:-1":           "last frame",
		"4:17:3600000":      "last frame 3600 s ago",
		"0:17:1000":         "no frame of transmitter 4",
		"4:17:1000,4:18:20": "given twice",
	} {
		got, err := Parse(in, []int{4}, 51)
		if err == nil || got != nil || !strings.Contains(err.Error(), says) {
			t.Errorf("%q: got %v, %v", in, got, err)
		}
	}
}

func TestToleranceIsWiderOnlyWhileWaitingAndNeverTurnsTheGateOn(t *testing.T) {
	const ms = int64(time.Millisecond)
	for _, c := range []struct {
		waiting bool
		in, out int64
	}{{true, 100, 350}, {false, 100, 100}, {true, 0, 0}, {true, 500, 500}} {
		if got := Tolerance(c.waiting, c.in*ms); got != c.out*ms {
			t.Errorf("%v: got %d", c, got/ms)
		}
	}
}

func TestGiveUpAtTheEighthMiss(t *testing.T) {
	if GiveUp(true, 7) || !GiveUp(true, 8) || GiveUp(false, 50) {
		t.Error("wrong limit")
	}
}
