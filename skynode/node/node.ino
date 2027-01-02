// SPDX-License-Identifier: GPL-3.0-or-later
//
// The sky and lightning node (DEC-0283): an Adafruit ESP32 Feather V2, a Waveshare 13461 sky sensor and
// a DFRobot SEN0290 lightning board on a battery. Design: docs/SKY-NODE-DESIGN.md. Wiring, and how to
// build it: skynode/README.md.
//
// The board is asleep almost all the time. Every wake runs setup() once from the top and sleeps again;
// loop() is never reached. What must outlast sleep is in `state`. Every decision is in node_core.h,
// which is tested on an ordinary computer. This file has only been compiled until the README says
// otherwise.

#include <Arduino.h>
#include <HTTPClient.h>
#include <WiFi.h>
#include <Wire.h>
#include <bootloader_random.h>
#include <driver/rtc_io.h>
#include <esp_sleep.h>
#include <esp_timer.h>
#include <mbedtls/md.h>
#include <sys/time.h>

#include "node_core.h"
#include "secrets.h"

using namespace skynode;

// Set to 1 on the desk, over USB, to see what it does. It costs battery: leave it at 0 outdoors.
#ifndef NODE_TALKS
#define NODE_TALKS 0
#endif
#if NODE_TALKS
#define SAY(...) Serial.printf(__VA_ARGS__)
#else
#define SAY(...) do {} while (0)
#endif

// The sky sensor is on the board's own sensor plug, whose power GPIO 2 switches. The lightning board has
// its own two wires: a switched-off sky board would hold shared ones down.
constexpr int kSkyPower = NEOPIXEL_I2C_POWER;
constexpr int kSkyData = SDA, kSkyClock = SCL;
constexpr int kLightningData = 33, kLightningClock = 32, kLightningWake = 27;
constexpr uint8_t kSkyAddress = 0x5A, kLightningAddress = 0x03;

constexpr Settings kSettings{"sky1", "0.1.0", /*gain: outdoors*/ 14, /*noise floor*/ 2, /*watchdog*/ 2,
                             /*spike*/ 2, /*mask man-made signals*/ false};

RTC_DATA_ATTR State state;
RTC_DATA_ATTR uint8_t access_point[6];
RTC_DATA_ATTR int32_t access_channel;     // 0: not known

bool radio_on = false;
volatile bool sending = false;
char buffer[8192];

// Seconds since power-up. This clock runs on through sleep, and nothing ever sets it.
uint32_t now_s() {
  timeval t;
  gettimeofday(&t, nullptr);
  return uint32_t(t.tv_sec);
}

// ---------------------------------------------------------------- the sky

// kNoAnswer if the sensor does not answer, or what came was damaged.
uint16_t sky_word(uint8_t command) {
  Wire.beginTransmission(kSkyAddress);
  Wire.write(command);
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom(kSkyAddress, uint8_t(3)) != 3) return kNoAnswer;
  const uint8_t low = Wire.read(), high = Wire.read(), pec = Wire.read();
  return sensor_word(kSkyAddress, command, low, high, pec);
}

void read_sky(uint32_t now) {
  rtc_gpio_hold_dis(gpio_num_t(kSkyPower));
  pinMode(kSkyPower, OUTPUT);
  digitalWrite(kSkyPower, HIGH);
  // 0.25 s until the sensor answers and 0.14 s until it has settled. Doze through it.
  const int64_t on = esp_timer_get_time();
  esp_sleep_enable_timer_wakeup(400000);
  esp_light_sleep_start();
  while (esp_timer_get_time() - on < 400000) delay(5);

  Wire.begin(kSkyData, kSkyClock, 50000);
  const uint16_t sky = sky_word(0x07), sensor = sky_word(0x06);
  Wire.end();
  // Let go of the wires before the power goes, so that they do not feed the sensor.
  pinMode(kSkyData, INPUT);
  pinMode(kSkyClock, INPUT);
  digitalWrite(kSkyPower, LOW);
  rtc_gpio_hold_en(gpio_num_t(kSkyPower));
  keep_sky(state, now, sky, sensor);
  SAY("sky %u sensor %u\n", sky, sensor);
}

// ---------------------------------------------------------------- lightning

bool lightning_write(uint8_t reg, uint8_t value) {
  Wire1.beginTransmission(kLightningAddress);
  Wire1.write(reg);
  Wire1.write(value);
  return Wire1.endTransmission() == 0;
}

int lightning_read(uint8_t reg) {     // -1: no answer
  Wire1.beginTransmission(kLightningAddress);
  Wire1.write(reg);
  if (Wire1.endTransmission(false) != 0 || Wire1.requestFrom(kLightningAddress, uint8_t(1)) != 1) return -1;
  return Wire1.read();
}

// The chip's two clocks are lost with its power, and the slow one also when it stops listening.
void calibrate_clocks() {
  lightning_write(0x3D, 0x96);
  lightning_write(0x08, 0x40 | state.antenna_step);
  delay(2);
  lightning_write(0x08, state.antenna_step);
  const int slow = lightning_read(0x3A), fast = lightning_read(0x3B);
  state.clocks_ok = slow >= 0 && fast >= 0 && (slow & 0xC0) == 0x80 && (fast & 0xC0) == 0x80;
}

volatile uint32_t edges;
void IRAM_ATTR count_edge() { edges = edges + 1; }

// Show the antenna's frequency on the wake pin, divided by 16, and count it at every tuning step.
void tune_antenna() {
  uint32_t hz[16];
  for (uint8_t step = 0; step < 16; step++) {
    lightning_write(0x08, 0x80 | step);
    delay(5);
    edges = 0;
    const int64_t from = esp_timer_get_time();
    attachInterrupt(digitalPinToInterrupt(kLightningWake), count_edge, RISING);
    delay(100);
    detachInterrupt(digitalPinToInterrupt(kLightningWake));
    hz[step] = uint32_t(uint64_t(edges) * 16 * 1000000 / uint64_t(esp_timer_get_time() - from));
    SAY("step %u: %lu Hz\n", step, (unsigned long)hz[step]);
  }
  state.antenna_step = best_step(hz);
  state.antenna_hz = hz[state.antenna_step];
  lightning_write(0x08, state.antenna_step);
  delay(2);
}

void start_lightning() {
  state.lightning_ok = 0;
  if (!lightning_write(0x3C, 0x96)) return;     // no lightning board: the sky goes on alone
  delay(2);
  if (lightning_read(0x00) != 0x24) return;     // the chip's documented starting value
  lightning_write(0x00, kSettings.gain << 1);
  lightning_write(0x01, uint8_t(kSettings.noise_floor << 4) | kSettings.watchdog);
  lightning_write(0x02, 0xC0 | kSettings.spike);
  lightning_write(0x03, kSettings.mask_disturbers ? 0x20 : 0x00);
  tune_antenna();
  calibrate_clocks();
  lightning_read(0x03);                         // clears whatever tuning left behind
  state.lightning_ok = 1;
  SAY("antenna %lu Hz, step %u, clocks %u\n", (unsigned long)state.antenna_hz, state.antenna_step, state.clocks_ok);
}

// Deal with everything the lightning chip has raised its pin for.
void listen() {
  for (int i = 0; i < 3 && state.lightning_ok && !deaf(state) && digitalRead(kLightningWake); i++) {
    delay(2);                                   // the datasheet's wait
    const int why = lightning_read(0x03);       // lowers the pin
    if (why < 0) { state.lightning_ok = 0; return; }
    if (why & 0x08) {
      const int km = lightning_read(0x07), low = lightning_read(0x04), mid = lightning_read(0x05),
                high = lightning_read(0x06);
      if (km < 0 || low < 0 || mid < 0 || high < 0) { state.lightning_ok = 0; return; }
      keep_strike(state, now_s(), uint8_t(km & 0x3F), uint32_t(low) | uint32_t(mid) << 8 | uint32_t(high & 0x1F) << 16,
                  radio_on);
      SAY("strike, %d km\n", km & 0x3F);
    } else if (why & 0x05) {
      if (noise_heard(state, now_s(), why & 0x04)) lightning_write(0x00, uint8_t(kSettings.gain << 1) | 1);
    }
  }
}

// ---------------------------------------------------------------- sending

bool join() {
  WiFi.persistent(false);
  WiFi.mode(WIFI_STA);
  // The same access point as last time saves the search, which is most of the cost of a send.
  if (access_channel) {
    WiFi.begin(WIFI_NAME, WIFI_PASSWORD, access_channel, access_point);
    if (WiFi.waitForConnectResult(4000) == WL_CONNECTED) return true;
    WiFi.disconnect();
    access_channel = 0;
  }
  WiFi.begin(WIFI_NAME, WIFI_PASSWORD);
  if (WiFi.waitForConnectResult(10000) != WL_CONNECTED) return false;
  memcpy(access_point, WiFi.BSSID(), sizeof access_point);
  access_channel = WiFi.channel();
  return true;
}

String signature(const char* text, size_t length) {
  uint8_t mac[32];
  mbedtls_md_hmac(mbedtls_md_info_from_type(MBEDTLS_MD_SHA256), reinterpret_cast<const uint8_t*>(NODE_KEY),
                  strlen(NODE_KEY), reinterpret_cast<const uint8_t*>(text), length, mac);
  char hex[65];
  for (int i = 0; i < 32; i++) snprintf(hex + 2 * i, 3, "%02x", mac[i]);
  return String(hex);
}

// True when the receiver has everything.
bool send_all(uint32_t millivolts) {
  for (int i = 0; i < 8; i++) {
    const size_t length = message(state, kSettings, Health{millivolts, WiFi.RSSI()}, now_s(), buffer, sizeof buffer);
    if (!length) return false;
    HTTPClient http;
    http.setConnectTimeout(3000);
    http.setTimeout(5000);
    http.setReuse(false);
    if (!http.begin(RECEIVER_ADDRESS, RECEIVER_PORT, "/v1/node")) return false;
    http.addHeader("X-Signature", signature(buffer, length));
    const int code = http.POST(reinterpret_cast<uint8_t*>(buffer), length);
    const bool ok = code == 200 && http.getSize() < 64 && taken(state, http.getString().c_str());
    http.end();
    SAY("sent %u bytes: %d, %lu left\n", unsigned(length), code, (unsigned long)state.sky.count);
    if (!ok) return false;
    if (!state.sky.count && !state.strikes.count) return true;
  }
  return false;
}

void send_now(uint32_t now) {
  // Read the battery before the radio pulls it down.
  const uint32_t millivolts = analogReadMilliVolts(BATT_MONITOR) * 2;
  send_started(state, now);
  sending = true;
  radio_on = true;
  const bool all_taken = join() && send_all(millivolts);
  listen();
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);
  radio_on = false;
  sending = false;
  send_ended(state, now_s(), all_taken);
}

// ---------------------------------------------------------------- waking and sleeping

void sleep_now() {
  // Waking on a pin that is already high would mean never sleeping at all.
  esp_sleep_disable_wakeup_source(ESP_SLEEP_WAKEUP_ALL);
  if (state.lightning_ok && !deaf(state) && !digitalRead(kLightningWake)) {
    esp_sleep_enable_ext0_wakeup(gpio_num_t(kLightningWake), 1);
  }
  esp_sleep_enable_timer_wakeup(uint64_t(sleep_for(state, now_s())) * 1000000);
  SAY("sleep\n");
#if NODE_TALKS
  Serial.flush();
#endif
  esp_deep_sleep_start();
}

// Something hung. Sleep anyway: what is kept stays kept.
void give_up(void*) {
  if (sending) send_ended(state, now_s(), false);
  sleep_now();
}

void setup() {
#if NODE_TALKS
  Serial.begin(115200);
#endif
  const esp_timer_create_args_t guard_settings = {.callback = give_up, .arg = nullptr, .dispatch_method = ESP_TIMER_TASK,
                                                  .name = "guard", .skip_unhandled_events = true};
  esp_timer_handle_t guard;
  if (esp_timer_create(&guard_settings, &guard) == ESP_OK) esp_timer_start_once(guard, 90 * 1000000ULL);

  rtc_gpio_deinit(gpio_num_t(kLightningWake));
  pinMode(kLightningWake, INPUT_PULLDOWN);
  Wire1.begin(kLightningData, kLightningClock, 100000);

  const bool woke = esp_sleep_get_wakeup_cause() != ESP_SLEEP_WAKEUP_UNDEFINED && state.magic == kMagic;
  if (!woke) {
    bootloader_random_enable();                 // without it the number is not random before Wi-Fi starts
    const uint32_t boot = esp_random();
    bootloader_random_disable();
    start(state, boot);
    access_channel = 0;
    start_lightning();
  }

  if (deaf_over(state, now_s())) {
    lightning_write(0x00, kSettings.gain << 1);
    calibrate_clocks();
  }
  listen();
  if (sky_due(state, now_s())) read_sky(now_s());
  if (send_due(state, now_s())) {
    const bool on_schedule = now_s() >= state.next_send;
    send_now(now_s());
    // A lightning board that stopped answering gets another chance with every scheduled send.
    if (on_schedule && !state.lightning_ok) start_lightning();
  }
  listen();
  sleep_now();
}

void loop() {}
