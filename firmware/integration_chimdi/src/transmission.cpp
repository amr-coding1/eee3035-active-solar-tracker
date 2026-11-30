// transmission.cpp - see transmission.h. Owner: AM (data link).
// EEE3035 Group 8, Active Solar Tracker.
//
// Two parts that never wait for each other:
//   - loop()/sample() run in the control loop (core 1): about ten INA219
//     readings a second, one-minute averages, records into a queue;
//   - uploader() runs as its own FreeRTOS task (core 0): Wi-Fi, NTP time,
//     HTTPS bulk upload to ThingSpeak.
// Record format, minute averaging, the queue and the fault codes are in
// transmission_format.h (unit-tested on a PC).
#include "transmission.h"

#include <Adafruit_INA219.h>
#include <HTTPClient.h>
#include <Preferences.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <Wire.h>
#include <esp_heap_caps.h>
#include <esp_sntp.h>
#include <stdarg.h>
#include <time.h>

#include <new>
#include <string>
#include <vector>

#include "transmission_format.h"

#if __has_include("secrets.h")
#include "secrets.h"  // git-ignored: copy secrets.example.h (defaults only; `tx wifi`/`tx keys` win)
#endif
#ifndef WIFI_SSID
#define WIFI_SSID ""
#endif
#ifndef WIFI_PASS
#define WIFI_PASS ""
#endif
#ifndef TS_CH1
#define TS_CH1 ""
#endif
#ifndef TS_WRITE_KEY
#define TS_WRITE_KEY ""
#endif

namespace {

// Root certificates for api.thingspeak.com. Its certificate is issued by
// "DigiCert Global G2 TLS RSA SHA256 2020 CA1", which chains to DigiCert
// Global Root G2 (valid to 2038). ISRG Root X1 is a spare in case MathWorks
// changes CA. Both are public roots from the Mozilla store (SHA-256
// CB:3C:CB:B7:...:CB:5F and 96:BC:EC:06:...:08:C6). The server certificate
// is always verified: setInsecure() is never used (contract 7.3).
#ifdef TS_ROOT_CA_PEM
const char* const kRootCA = TS_ROOT_CA_PEM;
#else
const char kRootCA[] =
    // DigiCert Global Root G2
    "-----BEGIN CERTIFICATE-----\n"
    "MIIDjjCCAnagAwIBAgIQAzrx5qcRqaC7KGSxHQn65TANBgkqhkiG9w0BAQsFADBh\n"
    "MQswCQYDVQQGEwJVUzEVMBMGA1UEChMMRGlnaUNlcnQgSW5jMRkwFwYDVQQLExB3\n"
    "d3cuZGlnaWNlcnQuY29tMSAwHgYDVQQDExdEaWdpQ2VydCBHbG9iYWwgUm9vdCBH\n"
    "MjAeFw0xMzA4MDExMjAwMDBaFw0zODAxMTUxMjAwMDBaMGExCzAJBgNVBAYTAlVT\n"
    "MRUwEwYDVQQKEwxEaWdpQ2VydCBJbmMxGTAXBgNVBAsTEHd3dy5kaWdpY2VydC5j\n"
    "b20xIDAeBgNVBAMTF0RpZ2lDZXJ0IEdsb2JhbCBSb290IEcyMIIBIjANBgkqhkiG\n"
    "9w0BAQEFAAOCAQ8AMIIBCgKCAQEAuzfNNNx7a8myaJCtSnX/RrohCgiN9RlUyfuI\n"
    "2/Ou8jqJkTx65qsGGmvPrC3oXgkkRLpimn7Wo6h+4FR1IAWsULecYxpsMNzaHxmx\n"
    "1x7e/dfgy5SDN67sH0NO3Xss0r0upS/kqbitOtSZpLYl6ZtrAGCSYP9PIUkY92eQ\n"
    "q2EGnI/yuum06ZIya7XzV+hdG82MHauVBJVJ8zUtluNJbd134/tJS7SsVQepj5Wz\n"
    "tCO7TG1F8PapspUwtP1MVYwnSlcUfIKdzXOS0xZKBgyMUNGPHgm+F6HmIcr9g+UQ\n"
    "vIOlCsRnKPZzFBQ9RnbDhxSJITRNrw9FDKZJobq7nMWxM4MphQIDAQABo0IwQDAP\n"
    "BgNVHRMBAf8EBTADAQH/MA4GA1UdDwEB/wQEAwIBhjAdBgNVHQ4EFgQUTiJUIBiV\n"
    "5uNu5g/6+rkS7QYXjzkwDQYJKoZIhvcNAQELBQADggEBAGBnKJRvDkhj6zHd6mcY\n"
    "1Yl9PMWLSn/pvtsrF9+wX3N3KjITOYFnQoQj8kVnNeyIv/iPsGEMNKSuIEyExtv4\n"
    "NeF22d+mQrvHRAiGfzZ0JFrabA0UWTW98kndth/Jsw1HKj2ZL7tcu7XUIOGZX1NG\n"
    "Fdtom/DzMNU+MeKNhJ7jitralj41E6Vf8PlwUHBHQRFXGU7Aj64GxJUTFy8bJZ91\n"
    "8rGOmaFvE7FBcf6IKshPECBV1/MUReXgRPTqh5Uykw7+U0b6LJ3/iyK5S9kJRaTe\n"
    "pLiaWN0bfVKfjllDiIGknibVb63dDcY3fe0Dkhvld1927jyNxF1WW6LZZm6zNTfl\n"
    "MrY=\n"
    "-----END CERTIFICATE-----\n"
    // ISRG Root X1
    "-----BEGIN CERTIFICATE-----\n"
    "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\n"
    "-----END CERTIFICATE-----\n";
#endif

// ---------------- settings (NVS namespace "tx") ----------------
// Default sensor map = the labels in Chimdi's power_monitor.h: 0x41 "Tracking
// System" (tracked panel), 0x40 "Solar Panel" (fixed panel), 0x42 "Motor" and
// 0x43 "Arduino" (the tracker's two supply branches, so P_use = their sum).
// Confirm on the bench with `tx ina` (step D3) and change with `tx ina map`.
struct Settings {
  String ssid = WIFI_SSID, pass = WIFI_PASS, channel = TS_CH1, key = TS_WRITE_KEY;
  uint8_t upload_min = 5;  // 1-60
  uint16_t run = 0;        // contract section 5
  char panel = 'A';
  float level_deg = 90.0f;  // raw servo / arc reading when the panel is level
  int8_t sign = 1;          // -1 if east comes out positive
  float dark_sum = 200.0f;  // sum of the 4 averaged ADC readings below this = dark
  uint8_t addr[4] = {0x41, 0x40, 0x42, 0x43};  // tracked, fixed, own use, 2nd own-use branch (0 = none)
  bool map_confirmed = false;  // set by `tx ina map`
  bool keep_wifi = true;   // stay connected: phone hotspots drop idle clients (off = less P_use)
};
Settings g_set;
Preferences g_prefs;
SemaphoreHandle_t g_mutex = nullptr;  // guards the queue, the settings strings and the shared flags below

void lock() { xSemaphoreTake(g_mutex, portMAX_DELAY); }
void unlock() { xSemaphoreGive(g_mutex); }

void txlog(const char* fmt, ...) {
  if (!Serial) return;  // no USB host: nothing to print to
  char buf[220] = "[tx] ";
  va_list ap;
  va_start(ap, fmt);
  vsnprintf(buf + 5, sizeof buf - 7, fmt, ap);
  va_end(ap);
  strncat(buf, "\r\n", sizeof buf - strlen(buf) - 1);
  Serial.write(reinterpret_cast<const uint8_t*>(buf), strlen(buf));  // one write: no interleaving
}

void load_settings() {
  g_prefs.begin("tx", true);
  if (g_prefs.isKey("ssid")) g_set.ssid = g_prefs.getString("ssid");
  if (g_prefs.isKey("pass")) g_set.pass = g_prefs.getString("pass");
  if (g_prefs.isKey("ch")) g_set.channel = g_prefs.getString("ch");
  if (g_prefs.isKey("key")) g_set.key = g_prefs.getString("key");
  g_set.upload_min = g_prefs.getUChar("upmin", g_set.upload_min);
  g_set.run = g_prefs.getUShort("run", g_set.run);
  g_set.panel = static_cast<char>(g_prefs.getUChar("panel", g_set.panel));
  g_set.level_deg = g_prefs.getFloat("level", g_set.level_deg);
  g_set.sign = g_prefs.getChar("sign", g_set.sign);
  g_set.dark_sum = g_prefs.getFloat("dark", g_set.dark_sum);
  if (g_prefs.isKey("addr")) {
    g_prefs.getBytes("addr", g_set.addr, sizeof g_set.addr);
    g_set.map_confirmed = true;
  }
  g_set.keep_wifi = g_prefs.getBool("keepwifi", g_set.keep_wifi);
  g_prefs.end();
}

template <typename F>
void save(F f) {
  g_prefs.begin("tx", false);
  f(g_prefs);
  g_prefs.end();
}

// ---------------- power sensors (INA219, I2C on A4/A5, loop task only) ----------------
Adafruit_INA219* g_ina[4] = {nullptr, nullptr, nullptr, nullptr};
bool g_ina_found[4] = {false, false, false, false};
uint32_t g_ina_retry_ms[4] = {0, 0, 0, 0};
const char* const kInaName[4] = {"tracked panel", "fixed panel", "own use", "own use 2"};

bool i2c_present(uint8_t addr) {
  Wire.beginTransmission(addr);
  return Wire.endTransmission() == 0;
}

void init_sensors() {
  Wire.begin();
  Wire.setTimeOut(10);  // a stuck bus costs 10 ms per transaction, not 50
  for (int i = 0; i < 4; ++i) {
    delete g_ina[i];
    g_ina[i] = nullptr;
    g_ina_found[i] = false;
    if (g_set.addr[i] == 0) continue;
    g_ina[i] = new Adafruit_INA219(g_set.addr[i]);
    g_ina_found[i] = g_ina[i]->begin(&Wire);  // 32 V / 2 A range (servo peaks fit)
  }
  txlog("INA219 tracked 0x%02X %s, fixed 0x%02X %s, own use 0x%02X %s, own use 2 0x%02X %s%s",
        g_set.addr[0], g_ina_found[0] ? "ok" : "MISSING", g_set.addr[1], g_ina_found[1] ? "ok" : "MISSING",
        g_set.addr[2], g_ina_found[2] ? "ok" : "MISSING", g_set.addr[3],
        g_set.addr[3] ? (g_ina_found[3] ? "ok" : "MISSING") : "none",
        g_set.map_confirmed ? "" : " (map NOT confirmed: run `tx ina`, then `tx ina map`)");
}

// One reading; false if the chip did not answer. A chip missing at boot is
// retried every 5 s, so a loose wire that reconnects starts reporting again
// with a proper calibration (an uninitialised driver would read 0 mW).
bool read_ina(int i, float* p_mw, float* v_bus) {
  if (!g_ina[i]) return false;
  if (!g_ina_found[i]) {
    if (millis() - g_ina_retry_ms[i] < 5000) return false;
    g_ina_retry_ms[i] = millis();
    if (!i2c_present(g_set.addr[i])) return false;
    g_ina_found[i] = g_ina[i]->begin(&Wire);
    if (!g_ina_found[i]) return false;
    txlog("INA219 0x%02X (%s) found", g_set.addr[i], kInaName[i]);
  }
  const float v = g_ina[i]->getBusVoltage_V();
  const bool ok_v = g_ina[i]->success();
  const float ma = g_ina[i]->getCurrent_mA();  // signed, 0.1 mA steps (the power register has 2 mW steps)
  const bool ok_i = g_ina[i]->success();
  if (!ok_v || !ok_i) return false;
  *v_bus = v;
  *p_mw = v * ma;  // reverse current gives negative power; minute means are clamped at 0
  return true;
}

// ---------------- inputs from the control loop ----------------
int g_servo_raw = -1;  // -1 until setAngles() is called (loop task only)
int g_sun_raw = 0;
float g_reading_sum = 0;
bool g_moved = false;  // servo position changed since the last sample (sticky)
uint32_t g_last_sample_ms = 0;
constexpr uint32_t kSampleMs = 97;  // ~10 Hz, deliberately not a divisor of the servo's 500 ms step

// ---------------- records ----------------
// 8 days at one record a minute in the Nano ESP32's 8 MB PSRAM (meets F7: a
// week of Wi-Fi outage loses nothing); 12 h in internal RAM if PSRAM is absent.
// RAM is lost at a reboot or power cut, unlike the full data link's flash buffer.
constexpr size_t kCapPsram = 8u * 1440u;
constexpr size_t kCapRam = 720u;
tx::Record* g_ring = nullptr;
tx::RecordQueue g_queue;
uint32_t g_last_minute = 0;  // strictly increasing timestamps (RAM only)
tx::MinuteAccumulator g_acc;
uint32_t g_seq = 1, g_seq_reserved = 0;  // seq persisted in blocks of 50 (never reused)
bool g_fault4_pending = false;
bool g_overflow_pending = false;

// ---------------- upload state (shared: read/written under the lock) ----------------
volatile bool g_time_valid = false;
bool g_upload_now = false;
bool g_resched = false;     // upload interval changed
bool g_reconnect = false;   // hotspot changed while connected
uint32_t g_last_ok_unix = 0;
int g_failures = 0;
uint32_t g_uploads_ok = 0;      // since boot, for the report: read with `tx status` at the end of a session
uint32_t g_records_ok = 0;
uint32_t g_uploads_failed = 0;
bool g_wifi_on = false;
uint32_t g_boot_unix = 0;   // when the clock was first set (fault 9 counts from here if no upload yet)
size_t g_max_batch = 120;
int g_drops_since_ok = 0;
TaskHandle_t g_uploader = nullptr;
bool g_sntp_started = false;

uint32_t now_unix() { return static_cast<uint32_t>(time(nullptr)); }

void next_seq_block() {
  g_seq_reserved = g_seq + 50;
  save([](Preferences& p) { p.putUInt("seqnext", g_seq_reserved); });
}

void push_record(tx::Record r) {
  if (r.minute_unix <= g_last_minute) {
    txlog("skip: minute %lu not after %lu", (unsigned long)r.minute_unix, (unsigned long)g_last_minute);
    return;
  }
  g_last_minute = r.minute_unix;
  if (g_seq >= g_seq_reserved) next_seq_block();
  r.seq = g_seq++;
  lock();
  r.run = g_set.run;
  r.panel = g_set.panel;
  const uint32_t ref = g_last_ok_unix ? g_last_ok_unix : g_boot_unix;
  const bool failing = g_failures > 0 && g_queue.size() > 0 && ref > 0 && r.minute_unix >= ref + 3600;
  if (g_queue.take_overflow()) g_overflow_pending = true;
  r.fault = tx::apply_link_fault(r.fault, &g_fault4_pending, &g_overflow_pending, failing);
  g_queue.push(r);
  unlock();
}

// ---------------- Wi-Fi, time and upload (task on core 0) ----------------
bool wifi_up(const String& ssid, const String& pass, uint32_t timeout_ms) {
  if (WiFi.status() == WL_CONNECTED) {
    lock(); g_wifi_on = true; unlock();
    return true;
  }
  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid.c_str(), pass.c_str());
  const uint32_t t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < timeout_ms) vTaskDelay(pdMS_TO_TICKS(200));
  const bool on = WiFi.status() == WL_CONNECTED;
  lock(); g_wifi_on = on; unlock();
  if (!on) txlog("Wi-Fi: no connection to \"%s\" in %lu s", ssid.c_str(), (unsigned long)(timeout_ms / 1000));
  return on;
}

void wifi_down() {
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);
  lock(); g_wifi_on = false; unlock();
}

// Asks NTP for the time (starts SNTP once, then re-syncs). Returns true once the clock is valid.
bool sync_time(uint32_t timeout_ms) {
  if (!g_sntp_started) {
    configTime(0, 0, "pool.ntp.org", "time.google.com", "time.cloudflare.com");
    g_sntp_started = true;
  } else {
    sntp_restart();  // ask again now (re-sync after Wi-Fi was off)
  }
  const uint32_t t0 = millis();
  while (millis() - t0 < timeout_ms) {
    if (g_time_valid ? sntp_get_sync_status() == SNTP_SYNC_STATUS_COMPLETED : now_unix() >= 1735689600UL) break;
    vTaskDelay(pdMS_TO_TICKS(200));
  }
  if (now_unix() < 1735689600UL) { txlog("NTP: no time yet"); return false; }  // before 2025: not set
  if (!g_time_valid) {
    lock();
    g_fault4_pending = true;  // contract 7.1: the first sample after the clock is set carries e=4
    g_boot_unix = now_unix();
    unlock();
    g_time_valid = true;
    char ts[tx::kCreatedAtLen + 1];
    tx::format_created_at(now_unix(), ts);
    txlog("time from NTP: %s; logging starts now", ts);
  }
  return true;
}

bool post_bulk(const String& channel, const std::string& body, int* code, std::string* resp) {
  WiFiClientSecure client;
  client.setCACert(kRootCA);
  client.setHandshakeTimeout(30);  // seconds
  HTTPClient http;
  http.setConnectTimeout(15000);
  http.setTimeout(30000);
  const String url = String("https://api.thingspeak.com/channels/") + channel + "/bulk_update.json";
  if (!http.begin(client, url)) { *code = -1; return false; }
  http.addHeader("Content-Type", "application/json");
  *code = http.POST(reinterpret_cast<uint8_t*>(const_cast<char*>(body.data())), body.size());
  if (*code > 0) *resp = http.getString().c_str();
  http.end();
  return *code > 0;
}

// Returns the minutes to wait before the next try.
uint32_t upload_failed(int code, const char* why) {
  lock();
  const int f = ++g_failures;
  ++g_uploads_failed;
  unlock();
  // Wrong channel or key: retry at the 15 min cap (contract 7.3); otherwise back off 1, 2, 4, 8, 15 min.
  const uint32_t wait = (code == 401 || code == 403 || code == 404) ? 15u : tx::backoff_minutes(f);
  txlog("upload failed (%s, HTTP %d); retry in %lu min", why, code, (unsigned long)wait);
  return wait;
}

// Uploads everything waiting, in batches 16 s apart. Returns 0 on success,
// otherwise the minutes to wait before trying again.
uint32_t upload_all() {
  lock();
  const String ssid = g_set.ssid, pass = g_set.pass, ch = g_set.channel, key = g_set.key;
  const bool keep = g_set.keep_wifi;
  unlock();
  if (!wifi_up(ssid, pass, 20000)) {
    wifi_down();  // stop the radio retrying in the background until the next attempt
    return upload_failed(-1, "no Wi-Fi");
  }
  sync_time(3000);  // re-sync the clock while connected; harmless if it times out
  uint32_t wait = 0;
  std::vector<tx::Record> batch;
  for (int round = 0; round < 60; ++round) {
    lock();
    batch.resize(g_max_batch);
    batch.resize(g_queue.peek(batch.data(), g_max_batch));
    unlock();
    if (batch.empty()) break;
    size_t skipped = 0;
    const std::string body = tx::build_bulk_json(key.c_str(), batch.data(), batch.size(), &skipped);
    int code = 0;
    std::string resp;
    const uint32_t t0 = millis();
    post_bulk(ch, body, &code, &resp);
    if (tx::response_ok(code, resp)) {
      lock();
      g_queue.remove_through_seq(batch.back().seq);
      const size_t left = g_queue.size();
      g_failures = 0;
      g_drops_since_ok = 0;
      g_max_batch = 120;
      g_last_ok_unix = now_unix();
      ++g_uploads_ok;
      g_records_ok += static_cast<uint32_t>(batch.size() - skipped);
      unlock();
      txlog("uploaded %u records (HTTP %d, %lu ms)%s; waiting %u", (unsigned)(batch.size() - skipped), code,
            (unsigned long)(millis() - t0), skipped ? " (some skipped: time not increasing)" : "",
            (unsigned)left);
      if (left == 0) break;
      vTaskDelay(pdMS_TO_TICKS(16000));  // ThingSpeak free licence: 1 write per 15 s
      continue;
    }
    if (code == 400 || ((code == 200 || code == 202) && resp.find("\"success\":true") == std::string::npos)) {
      // Rejected content: halve the batch until one record is rejected; drop that one (at most 3 in a row).
      if (batch.size() > 1) {
        lock(); g_max_batch = batch.size() / 2; unlock();
        txlog("batch rejected (HTTP %d): retrying with %u records", code, (unsigned)(batch.size() / 2));
      } else if (g_drops_since_ok < 3) {
        lock();
        g_queue.remove_front_if_seq(batch[0].seq);
        ++g_drops_since_ok;
        unlock();
        txlog("dropped record seq %lu: rejected by ThingSpeak (HTTP %d)", (unsigned long)batch[0].seq, code);
      } else {
        wait = upload_failed(code, "rejected");
        break;
      }
      vTaskDelay(pdMS_TO_TICKS(16000));
      continue;
    }
    wait = upload_failed(code, code == 401 || code == 403 || code == 404 ? "wrong channel or key" : "network/server");
    break;
  }
  if (!keep) wifi_down();
  return wait;
}

uint32_t next_slot(uint32_t now, uint8_t every_min) {
  // Second 20 of the next minute that is a multiple of every_min (contract 7.3).
  const uint32_t step = 60u * (every_min ? every_min : 5);
  uint32_t t = now - (now % step) + 20;
  if (t <= now) t += step;
  return t;
}

void uploader(void*) {
  uint32_t next = 0;
  for (;;) {
    lock();
    const bool configured = g_set.ssid.length() && g_set.channel.length() && g_set.key.length();
    const String ssid = g_set.ssid, pass = g_set.pass;
    const uint8_t every = g_set.upload_min;
    const bool keep = g_set.keep_wifi;
    const size_t waiting = g_queue.size();
    const bool now_asked = g_upload_now;
    g_upload_now = false;
    if (g_resched) { next = 0; g_resched = false; }
    const bool reconnect = g_reconnect;
    g_reconnect = false;
    unlock();
    if (reconnect) wifi_down();  // new hotspot: drop the old connection
    if (!configured) { vTaskDelay(pdMS_TO_TICKS(2000)); continue; }
    if (!g_time_valid) {  // first job: get the time, so logging can start
      if (wifi_up(ssid, pass, 20000)) sync_time(15000);
      if (!g_time_valid || !keep) wifi_down();
      if (!g_time_valid) vTaskDelay(pdMS_TO_TICKS(30000));
      next = 0;
      continue;
    }
    const uint32_t now = now_unix();
    if (next == 0) next = next_slot(now, every);
    if (now_asked || now >= next) {
      if (waiting > 0 || now_asked) {
        const uint32_t wait = upload_all();
        next = wait == 0 ? next_slot(now_unix(), every) : now_unix() + 60u * wait;
      } else {
        next = next_slot(now, every);
      }
    }
    vTaskDelay(pdMS_TO_TICKS(500));
  }
}

// ---------------- serial commands (loop task) ----------------
String g_line;
bool g_line_too_long = false;

// Splits on spaces; "double quotes" keep spaces (hotspot names often have them).
std::vector<String> tokens(const String& s) {
  std::vector<String> out;
  String cur;
  bool q = false;
  for (size_t i = 0; i < s.length(); ++i) {
    const char c = s[i];
    if (c == '"') { q = !q; continue; }
    if (c == ' ' && !q) { if (cur.length()) { out.push_back(cur); cur = ""; } continue; }
    cur += c;
  }
  if (cur.length()) out.push_back(cur);
  return out;
}

bool all_digits(const String& s) {
  if (s.length() == 0) return false;
  for (size_t i = 0; i < s.length(); ++i) if (s[i] < '0' || s[i] > '9') return false;
  return true;
}

void print_help() {
  Serial.println(F(
      "[tx] commands (115200 baud, end with Enter):\n"
      "  tx status                    what the data link is doing\n"
      "  tx wifi \"<ssid>\" <password>  2.4 GHz phone hotspot; quote names or passwords with spaces\n"
      "  tx keys <channel> <writekey> ThingSpeak channel 1 id and WRITE key (stored, never printed)\n"
      "  tx upload                    upload now\n"
      "  tx upload every <1-60>       minutes between uploads (default 5)\n"
      "  tx run <n> | tx panel A|B    label the test (contract 5: 900-999 = calibration)\n"
      "  tx level <deg> | tx sign <1|-1>  servo/arc reading when the panel is level; east negative\n"
      "  tx dark <sum>                sum of the 4 sensor readings below which it is 'dark'\n"
      "  tx ina                       read every INA219 now (0x40-0x4F) and show the map\n"
      "  tx ina map <trk> <fix> <use> [use2]  set the map, hex, e.g. tx ina map 41 40 42 43\n"
      "  tx wifi keep on|off          stay connected between uploads (default on; off = less P_use)\n"
      "  tx buffer | tx buffer clear yes"));
}

void print_status() {
  lock();
  const size_t waiting = g_queue.size(), cap = g_queue.capacity();
  const Settings s = g_set;
  const bool wifi_on = g_wifi_on;
  const int failures = g_failures;
  const uint32_t last_ok = g_last_ok_unix;
  const uint32_t ups_ok = g_uploads_ok, recs_ok = g_records_ok, ups_failed = g_uploads_failed;
  unlock();
  char ts[tx::kCreatedAtLen + 1] = "-";
  if (g_time_valid) tx::format_created_at(now_unix(), ts);
  const String ago = last_ok ? String((now_unix() - last_ok) / 60) + " min ago" : String("never");
  Serial.printf("[tx] time %s | Wi-Fi %s | waiting %u of %u | next seq %lu | failures %d | last upload %s\r\n",
                g_time_valid ? ts : "NOT SET (needs Wi-Fi + NTP)", wifi_on ? "on" : "off", (unsigned)waiting,
                (unsigned)cap, (unsigned long)g_seq, failures, ago.c_str());
  Serial.printf("[tx] uploads since boot: %lu ok (%lu records), %lu failed\r\n", (unsigned long)ups_ok,
                (unsigned long)recs_ok, (unsigned long)ups_failed);
  Serial.printf("[tx] hotspot \"%s\" | channel %s | key %s | every %u min | Wi-Fi %s | run %u panel %c\r\n",
                s.ssid.c_str(), s.channel.length() ? s.channel.c_str() : "NOT SET",
                s.key.length() ? "set" : "NOT SET", s.upload_min, s.keep_wifi ? "kept on" : "off between uploads",
                s.run, s.panel);
  Serial.printf("[tx] sensors: tracked 0x%02X %s, fixed 0x%02X %s, use 0x%02X %s, use2 0x%02X %s%s\r\n",
                s.addr[0], g_ina_found[0] ? "ok" : "missing", s.addr[1], g_ina_found[1] ? "ok" : "missing",
                s.addr[2], g_ina_found[2] ? "ok" : "missing", s.addr[3],
                s.addr[3] ? (g_ina_found[3] ? "ok" : "missing") : "none",
                s.map_confirmed ? "" : " | map NOT confirmed (tx ina, then tx ina map)");
  Serial.printf("[tx] level %.1f deg, sign %d, dark below %.0f | servo %d sun %d (raw) | sensor sum %.0f\r\n",
                s.level_deg, s.sign, s.dark_sum, g_servo_raw, g_sun_raw, g_reading_sum);
  Serial.printf("[tx] heap free %u (min %u) | upload task stack spare %u\r\n", (unsigned)ESP.getFreeHeap(),
                (unsigned)ESP.getMinFreeHeap(),
                g_uploader ? (unsigned)uxTaskGetStackHighWaterMark(g_uploader) : 0u);
}

void handle(const String& line) {
  std::vector<String> t = tokens(line);
  if (t.empty() || t[0] != "tx") return;  // not ours (no other code reads serial today)
  const String c = t.size() > 1 ? t[1] : "help";
  if (c == "help") { print_help(); return; }
  if (c == "status") { print_status(); return; }
  if (c == "wifi" && t.size() >= 4 && t[2] == "keep") {
    const bool on = t[3] == "on";
    lock(); g_set.keep_wifi = on; unlock();
    save([on](Preferences& p) { p.putBool("keepwifi", on); });
    Serial.printf("[tx] Wi-Fi %s between uploads\r\n", on ? "stays ON" : "goes off");
    return;
  }
  if (c == "wifi" && t.size() >= 3) {
    const String ssid = t[2], pass = t.size() >= 4 ? t[3] : "";
    lock(); g_set.ssid = ssid; g_set.pass = pass; g_reconnect = true; unlock();
    save([&](Preferences& p) { p.putString("ssid", ssid); p.putString("pass", pass); });
    Serial.printf("[tx] hotspot set to \"%s\" (stored)\r\n", ssid.c_str());
    return;
  }
  if (c == "keys" && t.size() >= 4) {
    if (!all_digits(t[2])) { Serial.println(F("[tx] the channel id is a number, e.g. 3578277")); return; }
    const String ch = t[2], key = t[3];
    lock(); g_set.channel = ch; g_set.key = key; unlock();
    save([&](Preferences& p) { p.putString("ch", ch); p.putString("key", key); });
    Serial.printf("[tx] channel %s and write key stored (the key is not printed)\r\n", ch.c_str());
    return;
  }
  if (c == "upload" && t.size() >= 4 && t[2] == "every") {
    const int m = constrain(t[3].toInt(), 1, 60);
    lock(); g_set.upload_min = static_cast<uint8_t>(m); g_resched = true; unlock();
    save([m](Preferences& p) { p.putUChar("upmin", static_cast<uint8_t>(m)); });
    Serial.printf("[tx] upload every %d min\r\n", m);
    return;
  }
  if (c == "upload") { lock(); g_upload_now = true; unlock(); Serial.println(F("[tx] uploading now")); return; }
  if (c == "run" && t.size() >= 3) {
    const int r = constrain(t[2].toInt(), 0, 999);
    lock(); g_set.run = static_cast<uint16_t>(r); unlock();
    save([r](Preferences& p) { p.putUShort("run", static_cast<uint16_t>(r)); });
    Serial.printf("[tx] run %d%s\r\n", r, r >= 900 ? " (calibration: both panels fixed side by side)" : "");
    return;
  }
  if (c == "panel" && t.size() >= 3) {
    const char pnl = (t[2] == "B" || t[2] == "b") ? 'B' : 'A';
    lock(); g_set.panel = pnl; unlock();
    save([pnl](Preferences& p) { p.putUChar("panel", static_cast<uint8_t>(pnl)); });
    Serial.printf("[tx] panel %c is on the tracker\r\n", pnl);
    return;
  }
  if (c == "level" && t.size() >= 3) {
    const float v = t[2].toFloat();
    g_set.level_deg = v;  // only the loop task reads it
    save([v](Preferences& p) { p.putFloat("level", v); });
    Serial.printf("[tx] level = %.1f (raw)\r\n", v);
    return;
  }
  if (c == "sign" && t.size() >= 3) {
    const int8_t sg = t[2].toInt() < 0 ? -1 : 1;
    g_set.sign = sg;
    save([sg](Preferences& p) { p.putChar("sign", sg); });
    Serial.printf("[tx] sign %d\r\n", sg);
    return;
  }
  if (c == "dark" && t.size() >= 3) {
    const float v = t[2].toFloat();
    g_set.dark_sum = v;
    save([v](Preferences& p) { p.putFloat("dark", v); });
    Serial.printf("[tx] dark below sensor sum %.0f\r\n", v);
    return;
  }
  if (c == "ina" && t.size() >= 5 && t[2] == "map") {
    uint8_t a[4] = {0, 0, 0, 0};
    for (int i = 0; i < 4 && i + 3 < (int)t.size(); ++i) a[i] = static_cast<uint8_t>(strtol(t[i + 3].c_str(), nullptr, 16));
    memcpy(g_set.addr, a, sizeof a);  // addresses are only used by the loop task
    g_set.map_confirmed = true;
    save([&](Preferences& p) { p.putBytes("addr", a, sizeof a); });
    init_sensors();
    return;
  }
  if (c == "ina") {
    // Every INA219 on the bus (0x40-0x4F), with its role in the current map: cover a
    // panel or move the servo and watch which line changes.
    for (uint8_t a = 0x40; a <= 0x4F; ++a) {
      if (!i2c_present(a)) continue;
      int role = -1;
      for (int i = 0; i < 4; ++i) if (g_set.addr[i] == a) role = i;
      Adafruit_INA219 probe(a);
      if (!probe.begin(&Wire)) continue;
      const float v = probe.getBusVoltage_V(), ma = probe.getCurrent_mA();
      Serial.printf("[tx] 0x%02X %-13s %6.3f V %8.1f mA %8.1f mW\r\n", a, role >= 0 ? kInaName[role] : "(not mapped)",
                    v, ma, v * ma);
    }
    Serial.printf("[tx] map: tracked 0x%02X, fixed 0x%02X, own use 0x%02X, own use 2 0x%02X%s\r\n", g_set.addr[0],
                  g_set.addr[1], g_set.addr[2], g_set.addr[3],
                  g_set.map_confirmed ? " (confirmed)" : " (default, NOT confirmed)");
    return;
  }
  if (c == "buffer" && t.size() >= 4 && t[2] == "clear" && t[3] == "yes") {
    lock(); g_queue.clear(); unlock();
    g_last_minute = 0;
    Serial.println(F("[tx] buffer cleared (seq is kept)"));
    return;
  }
  if (c == "buffer") {
    lock();
    const size_t n = g_queue.size(), cap = g_queue.capacity();
    const uint32_t first = n ? g_queue.front()->seq : 0, last = n ? g_queue.back()->seq : 0;
    unlock();
    Serial.printf("[tx] %u records waiting (seq %lu-%lu), room for %u\r\n", (unsigned)n, (unsigned long)first,
                  (unsigned long)last, (unsigned)(cap - n));
    return;
  }
  print_help();
}

}  // namespace

// ---------------- public API ----------------
Transmission::Transmission() {}

bool Transmission::begin() {
  if (g_mutex) return true;  // already started
  g_mutex = xSemaphoreCreateMutex();
  load_settings();
  // Record buffer: PSRAM first (8 days), internal RAM as the fallback (12 h).
  void* mem = nullptr;
  size_t cap = kCapPsram;
#if defined(BOARD_HAS_PSRAM)
  if (psramFound()) mem = heap_caps_malloc(cap * sizeof(tx::Record), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
#endif
  if (!mem) { cap = kCapRam; mem = malloc(cap * sizeof(tx::Record)); }
  if (!mem) { cap = 60; mem = malloc(cap * sizeof(tx::Record)); }  // last resort: one hour
  g_ring = static_cast<tx::Record*>(mem);
  for (size_t i = 0; i < cap; ++i) new (&g_ring[i]) tx::Record();
  g_queue.init(g_ring, cap);
  g_prefs.begin("tx", true);
  g_seq = g_prefs.getUInt("seqnext", 1);
  g_prefs.end();
  next_seq_block();  // reserve seq..seq+49, so a reboot never reuses a number
  WiFi.persistent(false);  // Wi-Fi settings live in our own NVS keys only
  WiFi.mode(WIFI_OFF);
  init_sensors();
  xTaskCreatePinnedToCore(uploader, "tx_upload", 12288, nullptr, 1, &g_uploader, 0);
  txlog("record buffer: %u minutes (%s)", (unsigned)cap,
        cap == kCapPsram ? "PSRAM, 8 days" : (cap == kCapRam ? "internal RAM, 12 h" : "internal RAM, 1 h"));
  txlog("data link started; type `tx help`. %s",
        g_set.ssid.length() && g_set.key.length() ? "Getting the time from the internet..."
                                                   : "Set the hotspot and key: tx wifi / tx keys");
  return g_ina_found[0] || g_ina_found[1] || g_ina_found[2];
}

void Transmission::setAngles(int servo_deg, int sun_deg, const float readings[4]) {
  if (g_servo_raw >= 0 && servo_deg != g_servo_raw) g_moved = true;  // caught on every loop pass
  g_servo_raw = servo_deg;
  g_sun_raw = sun_deg;
  float sum = 0;
  if (readings) for (int i = 0; i < 4; ++i) sum += readings[i];
  g_reading_sum = sum;
}

int Transmission::sample(int) {
  if (!g_mutex) return 0;
  tx::Sample s;
  float v = 0;
  s.trk_ok = read_ina(0, &s.trk_mw, &v);
  s.fix_ok = read_ina(1, &s.fix_mw, &v);
  float v_use = 0;
  s.use_ok = read_ina(2, &s.use_mw, &v_use);
  s.v_supply = v_use;
  if (s.use_ok && g_set.addr[3]) {  // tracker fed by two branches: P_use is their sum
    float p2 = 0, v2 = 0;
    if (read_ina(3, &p2, &v2)) s.use_mw += p2;
    else s.use_ok = false;
  }
  const int servo = g_servo_raw;
  s.panel_ok = servo >= 0;
  s.panel_deg = tx::to_contract_deg(static_cast<float>(servo), g_set.level_deg, g_set.sign);
  s.sun_ok = g_reading_sum >= g_set.dark_sum;
  s.sun_deg = tx::to_contract_deg(static_cast<float>(g_sun_raw), g_set.level_deg, g_set.sign);
  s.moving = g_moved;
  g_moved = false;
  if (!g_time_valid) { g_acc.clear(); return 0; }  // no clock: nothing is logged before NTP
  tx::Record r;
  if (g_acc.add(now_unix(), s, &r)) push_record(r);
  return 0;
}

void Transmission::loop() {
  if (millis() - g_last_sample_ms >= kSampleMs) {
    g_last_sample_ms = millis();
    sample(0);
  }
  poll();
}

void Transmission::poll() {
  while (Serial.available() > 0) {
    const char ch = static_cast<char>(Serial.read());
    if (ch == '\r') continue;
    if (ch == '\n') {
      if (g_line_too_long) Serial.println(F("[tx] line too long: ignored"));
      else { g_line.trim(); if (g_line.length()) handle(g_line); }
      g_line = "";
      g_line_too_long = false;
      continue;
    }
    if (g_line.length() < 160) g_line += ch;
    else g_line_too_long = true;
  }
}

uint32_t Transmission::waiting() const {
  if (!g_mutex) return 0;
  lock();
  const uint32_t n = g_queue.size();
  unlock();
  return n;
}

bool Transmission::timeValid() const { return g_time_valid; }
