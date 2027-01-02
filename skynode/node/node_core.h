// SPDX-License-Identifier: GPL-3.0-or-later
//
// The sky and lightning node's decisions, with no hardware in them (DEC-0283).
//
// node.ino reads the sensors, sleeps and talks to Wi-Fi. Everything that can be wrong without a
// board being at fault is here instead: what is kept, what is sent and when, when to stop listening
// to noise. This file builds on any computer, and tests/test_skynode_node.py runs it there.
//
// Time is a count of seconds since power-up. The node never knows the time of day; the receiver
// works it out (skynode/receiver.py, NodeClock).
#pragma once

#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

namespace skynode {

constexpr uint32_t kMagic = 0x534B5901;      // change it when State changes shape
constexpr uint32_t kSkyEvery = 60;
constexpr uint32_t kSendEvery = 600;
constexpr uint32_t kSendEveryFailing = 3600; // a dead receiver must not empty the battery
constexpr uint32_t kFailsBeforeSlow = 6;
constexpr uint32_t kHour = 3600;
constexpr uint32_t kStrikeSendGap = 60;
constexpr uint32_t kStrikeSendsPerHour = 20; // false strikes must not empty the battery either
constexpr uint32_t kNoisePerHour = 30;
constexpr uint32_t kDeafFor = 3600;
constexpr size_t kSkyKept = 720;             // 12 hours
constexpr size_t kStrikesKept = 48;
constexpr size_t kSkyPerMessage = 120;
constexpr uint16_t kNoAnswer = 0xFFFF;

// ---------------------------------------------------------------- the sky sensor's words

// SMBus packet error code: CRC-8, x^8 + x^2 + x + 1.
inline uint8_t crc8(const uint8_t* data, size_t length) {
  uint8_t crc = 0;
  for (size_t i = 0; i < length; i++) {
    crc ^= data[i];
    for (int bit = 0; bit < 8; bit++) crc = (crc & 0x80) ? uint8_t((crc << 1) ^ 0x07) : uint8_t(crc << 1);
  }
  return crc;
}

// The 16-bit word the sensor sent for `command`, or kNoAnswer if its check byte is wrong. The
// sensor's own error bit is left in: the receiver tells the two apart.
inline uint16_t sensor_word(uint8_t address, uint8_t command, uint8_t low, uint8_t high, uint8_t pec) {
  const uint8_t sent[5] = {uint8_t(address << 1), command, uint8_t((address << 1) | 1), low, high};
  return crc8(sent, sizeof sent) == pec ? uint16_t(low | (high << 8)) : kNoAnswer;
}

// ---------------------------------------------------------------- the lightning chip's antenna

constexpr uint32_t kAntennaHz = 500000;

// The tuning step (0 to 15) whose measured frequency is nearest 500 kHz.
inline uint8_t best_step(const uint32_t hz[16]) {
  uint8_t best = 0;
  uint32_t best_off = UINT32_MAX;
  for (uint8_t step = 0; step < 16; step++) {
    const uint32_t off = hz[step] > kAntennaHz ? hz[step] - kAntennaHz : kAntennaHz - hz[step];
    if (off < best_off) { best_off = off; best = step; }
  }
  return best;
}

// The datasheet's limit is 3.5 %.
inline bool tuned(uint32_t hz) { return hz >= 482500 && hz <= 517500; }

// ---------------------------------------------------------------- what is kept

struct Sky { uint32_t t; uint16_t sky; uint16_t sensor; };
struct Strike { uint32_t t; uint32_t energy; uint8_t km; uint8_t radio; };

// Numbered items, oldest first. When it is full the oldest goes and is counted as lost.
template <typename T, size_t N>
struct Kept {
  T items[N];
  uint32_t first;   // the number of the oldest item; numbers start at 1 and never repeat
  uint32_t count;
  uint32_t lost;

  void clear() { first = 1; count = 0; lost = 0; }
  void add(const T& item) {
    if (count == N) { first++; count--; lost++; }
    items[(first + count - 1) % N] = item;
    count++;
  }
  const T& at(uint32_t i) const { return items[(first + i - 1) % N]; }
  // The receiver has everything up to `number`. A number we never gave out is ignored.
  void stored(uint32_t number) {
    if (number < first || number >= first + count) return;
    count -= number - first + 1;
    first = number + 1;
  }
};

// Everything that must survive sleep. It lives in the chip's sleep memory, which is 8 KB.
struct State {
  uint32_t magic;
  uint32_t boot;            // random at each power-up: a counter could repeat after reflashing
  Kept<Sky, kSkyKept> sky;
  Kept<Strike, kStrikesKept> strikes;
  uint32_t next_sky;
  uint32_t next_send;
  uint32_t last_try;
  uint32_t fails_now;       // in a row
  uint32_t fails;           // since power-up, like every count below
  bool tried;
  bool strike_waiting;
  uint32_t strike_hour;
  uint32_t strike_sends;
  uint32_t noise_hour;
  uint32_t noise_now;
  uint32_t noise;
  uint32_t disturbers;
  uint32_t deaf_since;
  uint32_t deaf_until;      // 0: listening
  uint32_t deaf_seconds;
  uint32_t antenna_hz;
  uint8_t antenna_step;
  uint8_t clocks_ok;
  uint8_t lightning_ok;     // the chip answers
};
static_assert(sizeof(State) <= 7 * 1024, "State must leave room in the 8 KB sleep memory");

inline void start(State& s, uint32_t boot) {
  memset(&s, 0, sizeof s);
  s.magic = kMagic;
  s.boot = boot ? boot : 1;   // the receiver takes 1 and up
  s.sky.clear();
  s.strikes.clear();
}

// ---------------------------------------------------------------- what is due

inline bool sky_due(const State& s, uint32_t now) { return now >= s.next_sky; }

inline void keep_sky(State& s, uint32_t now, uint16_t sky, uint16_t sensor) {
  s.sky.add(Sky{now, sky, sensor});
  // Stay on the minute, and do not rush to catch up after a long send.
  s.next_sky += kSkyEvery;
  if (s.next_sky <= now) s.next_sky = now + kSkyEvery;
}

inline void keep_strike(State& s, uint32_t now, uint8_t km, uint32_t energy, bool radio_on) {
  s.strikes.add(Strike{now, energy & 0x1FFFFF, uint8_t(km & 0x3F), uint8_t(radio_on ? 1 : 0)});
  s.strike_waiting = true;
}

// A strike is sent at once, but at most one send a minute, and not when nobody has answered lately.
inline bool strike_send_allowed(const State& s, uint32_t now) {
  if (!s.strike_waiting || s.fails_now >= kFailsBeforeSlow) return false;
  if (s.tried && now - s.last_try < kStrikeSendGap) return false;
  return now - s.strike_hour >= kHour || s.strike_sends < kStrikeSendsPerHour;
}

inline bool send_due(const State& s, uint32_t now) {
  return now >= s.next_send || strike_send_allowed(s, now);
}

// Call before each connection.
inline void send_started(State& s, uint32_t now) {
  if (now < s.next_send) {     // only a strike brings us here early
    if (now - s.strike_hour >= kHour) { s.strike_hour = now; s.strike_sends = 0; }
    s.strike_sends++;
  }
  s.last_try = now;
  s.tried = true;
  s.strike_waiting = false;
}

// Call after it, with whether everything was taken.
inline void send_ended(State& s, uint32_t now, bool all_taken) {
  if (all_taken) {
    s.fails_now = 0;
  } else {
    s.fails_now++;
    s.fails++;
    if (s.strikes.count) s.strike_waiting = true;
  }
  s.next_send = now + (s.fails_now >= kFailsBeforeSlow ? kSendEveryFailing : kSendEvery);
}

// ---------------------------------------------------------------- noise

inline bool deaf(const State& s) { return s.deaf_until != 0; }

// The chip woke us for noise or a man-made signal. True: stop listening now.
inline bool noise_heard(State& s, uint32_t now, bool disturber) {
  (disturber ? s.disturbers : s.noise)++;
  if (now - s.noise_hour >= kHour) { s.noise_hour = now; s.noise_now = 0; }
  if (++s.noise_now <= kNoisePerHour || deaf(s)) return false;
  s.deaf_since = now;
  s.deaf_until = now + kDeafFor;
  return true;
}

// True: the hour is over, listen again.
inline bool deaf_over(State& s, uint32_t now) {
  if (!deaf(s) || now < s.deaf_until) return false;
  s.deaf_seconds += now - s.deaf_since;
  s.deaf_until = 0;
  s.noise_hour = now;
  s.noise_now = 0;
  return true;
}

inline uint32_t deaf_total(const State& s, uint32_t now) {
  return s.deaf_seconds + (deaf(s) ? now - s.deaf_since : 0);
}

// ---------------------------------------------------------------- sleep

// Seconds until something is due. Never 0: a sleep of 0 would keep the board awake.
inline uint32_t sleep_for(const State& s, uint32_t now) {
  uint32_t next = s.next_sky < s.next_send ? s.next_sky : s.next_send;
  if (deaf(s) && s.deaf_until < next) next = s.deaf_until;
  if (s.strike_waiting && s.fails_now < kFailsBeforeSlow && s.tried &&
      (now - s.strike_hour >= kHour || s.strike_sends < kStrikeSendsPerHour)) {
    const uint32_t at = s.last_try + kStrikeSendGap;
    if (at < next) next = at;
  }
  return next > now ? next - now : 1;
}

// ---------------------------------------------------------------- the message

struct Health { uint32_t millivolts; int rssi; };
struct Settings {
  const char* node;      // a to z, 0 to 9 and -, at most 16
  const char* firmware;
  uint8_t gain, noise_floor, watchdog, spike;
  bool mask_disturbers;
};

// Write one message into `out`. Returns its length, or 0 if it did not fit.
inline size_t message(const State& s, const Settings& c, const Health& h, uint32_t now, char* out,
                      size_t size) {
  size_t used = 0;
  bool fits = true;
  auto put = [&](const char* format, auto... values) {
    if (!fits) return;
    const int n = snprintf(out + used, size - used, format, values...);
    if (n < 0 || size_t(n) >= size - used) { fits = false; return; }
    used += size_t(n);
  };
  const auto u = [](uint32_t value) { return static_cast<unsigned long>(value); };
  put("{\"v\":1,\"node\":\"%s\",\"boot\":%lu,\"t\":%lu,\"sky\":[", c.node, u(s.boot), u(now));
  for (uint32_t i = 0; i < s.sky.count && i < kSkyPerMessage; i++) {
    const Sky& k = s.sky.at(i);
    put("%s[%lu,%lu,%u,%u]", i ? "," : "", u(s.sky.first + i), u(k.t), unsigned(k.sky), unsigned(k.sensor));
  }
  put("%s", "],\"strikes\":[");
  for (uint32_t i = 0; i < s.strikes.count; i++) {
    const Strike& k = s.strikes.at(i);
    put("%s[%lu,%lu,%u,%lu,%u]", i ? "," : "", u(s.strikes.first + i), u(k.t), unsigned(k.km), u(k.energy),
        unsigned(k.radio));
  }
  put("],\"st\":{\"mv\":%lu,\"rssi\":%d,\"fails\":%lu,\"lost_sky\":%lu,\"lost_strikes\":%lu,", u(h.millivolts),
      h.rssi, u(s.fails), u(s.sky.lost), u(s.strikes.lost));
  put("\"noise\":%lu,\"disturbers\":%lu,\"deaf_s\":%lu,\"lightning_ok\":%u,", u(s.noise), u(s.disturbers),
      u(deaf_total(s, now)), unsigned(s.lightning_ok));
  put("\"antenna_hz\":%lu,\"antenna_step\":%u,\"clocks_ok\":%u},", u(s.antenna_hz), unsigned(s.antenna_step),
      unsigned(s.clocks_ok));
  put("\"cfg\":{\"fw\":\"%s\",\"gain\":%u,\"noise_floor\":%u,\"watchdog\":%u,\"spike\":%u,\"mask\":%u}}", c.firmware,
      unsigned(c.gain), unsigned(c.noise_floor), unsigned(c.watchdog), unsigned(c.spike),
      unsigned(c.mask_disturbers));
  return fits ? used : 0;
}

// Read the receiver's "ok <boot> <sky> <strikes>" and let go of what it has. False: not an ok for us.
inline bool taken(State& s, const char* answer) {
  unsigned long boot = 0, sky = 0, strikes = 0;
  if (sscanf(answer, "ok %lu %lu %lu", &boot, &sky, &strikes) != 3 || boot != s.boot) return false;
  s.sky.stored(uint32_t(sky));
  s.strikes.stored(uint32_t(strikes));
  return true;
}

}  // namespace skynode
