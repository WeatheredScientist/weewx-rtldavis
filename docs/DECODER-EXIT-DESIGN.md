# Design: should the decoder exit when `ReadAsync` returns?

**Status:** Accepted as DEC-0258 (S231, Opus 5.6). §4, the driver change, was built in S232 and ships in v2.8.0; the Go patch was not.
**Answers:** the optional follow-up in DEC-0237 (#579, item 1).

**Recommendation: drop the Go patch.** It would work, and it would cut recovery from a lost dongle
by about 3.5 minutes. But the driver can get the same gain in a few lines, from a line librtlsdr already
prints, with no sixth patch to carry. That driver change (§4) is worth making with the next driver
edit. It isn't urgent: prod logged no stall and no decoder exit from 2026-11-21 to 12-21.

## 1. What happens today

Line numbers are the pinned `main.go` (`RTLDAVIS_SRC_COMMIT` `bfa9e3d9…`) with our five patches applied.

1. Line 293 runs `go dev.ReadAsync(...)` and discards its return value. The callback writes samples
   into an `io.Pipe`.
2. librtlsdr v2.0.3 (`797f8143…`, `src/librtlsdr.c` 1721 to 1746) sets `dev_lost` on `NO_DEVICE`, or once
   transfer errors reach the buffer count. The decoder asks for **one** buffer, so a single transfer
   error is enough. It prints `cb transfer status: N, canceling...` and `rtlsdr_read_async` returns -1.
3. The main loop sits in `in.Read(block)` (line 409) on a pipe nobody writes. The hop timer and the
   signal case are never reached again. The process stays alive and silent.
4. The driver raises `rtldavis process stalled` 150 to 160 s after the last packet. weewxd waits 60 s
   and rebuilds the driver. If the stick is gone, each new decoder exits at once, and the third exit
   raises `RtldavisDecoderFatal`.

**The log also misleads.** The driver calls a stall `child mute -- process/USB class` only when it saw zero
stderr lines since the last data packet. A decoder whose stream has just died has already printed its
hop lines and librtlsdr's message, so the driver logs `child emitting -- RF class`. Nothing logs the
`cb transfer status` line at prod's debug level. A dead USB stream therefore looks like DEC-0081's
RF-dead episode, and "RF class" in an old log doesn't rule out USB.

## 2. The Go patch

Replace line 293's bare call:

```go
go func() {
    err := dev.ReadAsync(func(buf []byte) { out.Write(buf) }, nil, 1, p.Cfg.BlockSize2)
    log.Fatalf("dongle: sample stream ended: %v", err)
}()
```

On SIGINT the deferred cleanup cancels the read, so this line could race `os.Exit(0)`. That is harmless
here: the driver kills with SIGKILL and ignores the exit code.

## 3. Measured without hardware

Scratch build, 2026-12-21: the real patched decoder linked to a stub librtlsdr, run under the real
`ProcManager` and `genLoopPackets`. The stall timers were cut to 15 s. "Lost" means the stub prints
librtlsdr's line and returns -1 after 2 s of samples. "RF-dead" means samples keep flowing and
nothing decodes.

| Case | Today | Go patch | Driver-only (§4) |
|---|---|---|---|
| Decoder alone, stream lost | alive and silent until killed at 12 s | exits 1 in about 1 s | as today |
| Driver, stream lost | stall raise, labeled "RF class" | decoder exit, noticed 7 to 8 s after the loss | decoder exit, under 1 s |
| Driver, RF-dead | not run | stall raise, count stays 0 | stall raise, count stays 0 |
| No dongle, 3 starts | not run; both decoders exit 1 at once | `RtldavisDecoderFatal` on the third | not run |

So neither change turns an RF-dead episode into an exit: samples, noise or not, keep the transfers
completing.

### Recovery time in prod

Computed from the 150 s timer, weewxd's 60 s `retry_wait` and the driver's 10 s poll, not measured on a radio.
Add the supervisor's restart delay (10 s in prod) where the container exits, and 10 to 134 s for the
decoder's init.

| Event | Today | Either change | Saved |
|---|---|---|---|
| Stick gone or re-enumerated: loss to container exit | 330 to 370 s | 120 to 150 s | about 3.5 min |
| One transfer error, stick still usable: loss to new decoder | 210 to 220 s | 60 to 70 s | about 2.5 min |

DEC-0237 estimated 2.5 minutes for the first row. It's 3.5, because the loss itself becomes the first
counted exit and saves one retry as well.

## 4. The alternative: let the driver react

In `_tally_stderr_line`, when a line contains `cb transfer status:`, log it at error level and kill the
child. `genLoopPackets` then leaves its loop through the existing "not running" branch, so DEC-0237's
count, the log line and the exit all work unchanged.

| | Go patch | Driver-only |
|---|---|---|
| Carried code | a sixth patch, its allow-list audit, a Dockerfile guard, a stub-library test | a few driver lines, plain pytest |
| Cost at a pin move | patch may need a rebase | the string must still exist |
| Reports the real cause in the log | yes | yes |
| Catches `ReadAsync` returning without that line (a failed first submit) | yes | no, still a 150 to 240 s stall |
| Catches librtlsdr printing the line but not returning | no | yes |
| Could go upstream | yes | no |

The string is a dependency on librtlsdr's wording. The Dockerfile already greps the built library for
`Blog V4L`; the same check for `cb transfer status` would stop a build that lost it. Both v2.0.3 and the older
copy bundled in `src.tgz` print it.

## 5. Interactions (both options)

- **DEC-0237's count.** The loss becomes exit 1 of 3 instead of an uncounted stall.
- **A stick that opens but keeps dying.** Every start prints one `Hop:` line with `Transmitter:0`. A
  station on transmitter ID 1 reads that as a received packet, which resets the count. In the harness,
  ID 5 reached the fatal exit on the third loss; ID 1 stayed at 1 through four. ID 1 would retry every 60 s
  without exiting the container, much as it does today. A dongle that is gone is not affected: the
  decoder exits before that line, and ID 1 reached the fatal exit there.
- **Hot swap.** The swap kills the old decoder with SIGKILL and starts the new one before the loop
  checks `running()`, so the old decoder can't report an exit. A driver-only build must act only on lines
  from the current child, because the stderr queue outlives a swap.
- **Not covered by either.** A transfer that ends as a stall, overflow or timeout is neither resubmitted
  nor counted as lost in librtlsdr, so `ReadAsync` keeps waiting. The 150 s timer stays the backstop.

## 6. Proof, if either is built

- **Go patch:** put the stub library (C, about 40 lines) in `tests/go/` and build the whole program against
  it. The patched binary must exit non-zero within 5 s of the loss and stay up while samples flow. The
  unpatched binary must still be alive at 5 s, as the positive control. `REQUIRE_GO_TESTS=1` (DEC-0230)
  stops CI from skipping it.
- **Driver-only:** pytest cases for the line causing one counted exit, a normal hop line causing none, an
  RF-dead run still raising the stall, and a stale line after a hot swap being ignored. Mutation-check
  the match.

## 7. Why drop the Go patch

- **The event is rare.** Retained prod logs (2026-11-21 to 12-21) hold no `STALL`, no `WeeWxIOError` and no decoder
  exit. DEC-0237 found the same for 11-04 to 11-15.
- **DEC-0237 already bounds the harm.** The station recovers by itself; the patch only makes that faster.
- **A sixth patch has a standing cost:** every upstream or librtlsdr pin move must re-prove it.
- **The driver gets the same gain** in code we already own and test.

Revisit the Go patch if upstream asks for it, or if a log shows `ReadAsync` ending without librtlsdr's line.

## 8. For the owner

1. Drop the Go patch? Recommended: yes.
2. Make the driver change with the next driver edit? Recommended: yes, as its own small DEC. The better log
   line alone would justify it, because today a USB failure is filed as RF.
