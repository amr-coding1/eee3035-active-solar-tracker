// transmission_format.h - the pure part of transmission.cpp: turns 1-second
// readings into one-minute records and records into ThingSpeak JSON.
// No Arduino calls, so it is unit-tested on a PC (host_test/).
// Owner: AM (data link). EEE3035 Group 8, Active Solar Tracker.
//
// Output follows the data contract v1.5, channel 1 (docs/CONTRACT.md in
// github.com/amr-coding1/eee3035-active-solar-tracker), so the nightly MATLAB
// job and the phone dashboard read it without changes:
//   field1 P_trk mW   field2 P_fix mW   field3 P_use mW   (1 dp, minute means)
//   field4 panel angle deg   field5 sun angle deg   (1 dp, end of minute;
//          0 = level, east negative, west positive; sun angle omitted when dark)
//   field7 V_supply V (3 dp)   field8 seq   status "TRK;r=0;p=A;e=0"
//   created_at "YYYY-MM-DD HH:MM:00 +0000" (start of the UTC minute)
#pragma once

#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

#include <string>

namespace tx {

// One logged minute.
struct Record {
  uint32_t minute_unix = 0;  // start of the UTC minute (seconds since 1970)
  uint32_t seq = 0;          // never reused (persisted in NVS)
  bool has_trk = false, has_fix = false, has_use = false;
  bool has_panel = false, has_sun = false, has_vsup = false;
  float p_trk_mw = 0, p_fix_mw = 0, p_use_mw = 0;
  float panel_deg = 0, sun_deg = 0;
  float v_supply = 0;
  char state[4] = {'I', 'D', 'L', 0};  // TRK MOV HLD IDL STW FLT
  uint16_t run = 0;                    // 0 free running, 1-899 tests, 900-999 calibration
  char panel = 'A';                    // which panel is on the tracker
  uint8_t fault = 0;                   // contract section 4
};

// One 1-second reading, as the main loop sees it.
struct Sample {
  bool trk_ok = false, fix_ok = false, use_ok = false;
  float trk_mw = 0, fix_mw = 0, use_mw = 0;  // instantaneous power
  float v_supply = 0;                        // bus voltage of the P_use sensor
  bool panel_ok = false;
  float panel_deg = 0;  // contract convention (already converted)
  bool sun_ok = false;  // false: dark or no direction
  float sun_deg = 0;    // contract convention (already converted)
  bool moving = false;  // servo position changed since the last sample
};

// raw angle (servo / sensor-arc degrees, 0-180) -> contract angle.
// level_deg: the raw reading when the panel is level; sign: +1 or -1 so that
// east is negative. Both are set on the bench with the inclinometer.
inline float to_contract_deg(float raw_deg, float level_deg, int sign) {
  return (raw_deg - level_deg) * (sign < 0 ? -1.0f : 1.0f);
}

// "YYYY-MM-DD HH:MM:00 +0000" (25 chars + NUL).
constexpr size_t kCreatedAtLen = 25;
inline void format_created_at(uint32_t minute_unix, char out[kCreatedAtLen + 1]) {
  const time_t t = static_cast<time_t>(minute_unix - (minute_unix % 60u));
  struct tm g;
#if defined(_WIN32)
  gmtime_s(&g, &t);
#else
  gmtime_r(&t, &g);
#endif
  char buf[64];  // roomy, so the compiler can prove nothing is cut off
  snprintf(buf, sizeof buf, "%04d-%02d-%02d %02d:%02d:00 +0000", g.tm_year + 1900, g.tm_mon + 1,
           g.tm_mday, g.tm_hour, g.tm_min);
  memcpy(out, buf, kCreatedAtLen);
  out[kCreatedAtLen] = '\0';
}

// Fixed-point text like the full data link: 1 dp ("12.3", "-0.5") and 3 dp.
inline void format_dp(float v, int decimals, char* out, size_t cap) {
  const double scale = (decimals == 3) ? 1000.0 : 10.0;
  const long long n = llround(static_cast<double>(v) * scale);
  const bool neg = n < 0;
  const unsigned long long a = static_cast<unsigned long long>(neg ? -n : n);
  const unsigned long long whole = a / static_cast<unsigned long long>(scale);
  const unsigned long long frac = a % static_cast<unsigned long long>(scale);
  if (decimals == 3) {
    snprintf(out, cap, "%s%llu.%03llu", neg ? "-" : "", whole, frac);
  } else {
    snprintf(out, cap, "%s%llu.%llu", neg ? "-" : "", whole, frac);
  }
}

// "TRK;r=12;p=A;e=0"
inline std::string build_status(const Record& r) {
  char b[48];
  snprintf(b, sizeof b, "%s;r=%u;p=%c;e=%u", r.state, static_cast<unsigned>(r.run),
           (r.panel == 'B' ? 'B' : 'A'), static_cast<unsigned>(r.fault % 10u));
  return std::string(b);
}

// One entry of the bulk update: {"created_at":"...","field1":12.3,...,"status":"..."}
// Unknown values are left out (ThingSpeak stores null), never sent as 0.
inline std::string format_entry(const Record& r) {
  std::string o;
  o.reserve(200);
  char ts[kCreatedAtLen + 1];
  char num[32];
  format_created_at(r.minute_unix, ts);
  o += "{\"created_at\":\"";
  o += ts;
  o += "\"";
  if (r.has_trk) { format_dp(r.p_trk_mw, 1, num, sizeof num); o += ",\"field1\":"; o += num; }
  if (r.has_fix) { format_dp(r.p_fix_mw, 1, num, sizeof num); o += ",\"field2\":"; o += num; }
  if (r.has_use) { format_dp(r.p_use_mw, 1, num, sizeof num); o += ",\"field3\":"; o += num; }
  if (r.has_panel) { format_dp(r.panel_deg, 1, num, sizeof num); o += ",\"field4\":"; o += num; }
  if (r.has_sun) { format_dp(r.sun_deg, 1, num, sizeof num); o += ",\"field5\":"; o += num; }
  if (r.has_vsup) { format_dp(r.v_supply, 3, num, sizeof num); o += ",\"field7\":"; o += num; }
  snprintf(num, sizeof num, "%lu", static_cast<unsigned long>(r.seq));
  o += ",\"field8\":";
  o += num;
  o += ",\"status\":\"";
  o += build_status(r);  // only A-Z, digits, ; = : no escaping needed
  o += "\"}";
  return o;
}

// {"write_api_key":"KEY","updates":[...]} for records [0, n), oldest first.
// Records whose minute is not later than the previous one are skipped
// (strictly increasing timestamps, contract 7.1).
inline std::string build_bulk_json(const char* write_key, const Record* recs, size_t n,
                                   size_t* skipped = nullptr) {
  std::string body;
  body.reserve(64 + n * 200);  // one allocation for a whole batch
  body += "{\"write_api_key\":\"";
  for (const char* p = write_key; p && *p; ++p) {
    if (*p != '"' && *p != '\\' && static_cast<unsigned char>(*p) >= 0x20) body.push_back(*p);
  }
  body += "\",\"updates\":[";
  uint32_t last = 0;
  size_t used = 0, skip = 0;
  for (size_t i = 0; i < n; ++i) {
    if (used > 0 && recs[i].minute_unix <= last) { ++skip; continue; }
    if (used > 0) body += ",";
    body += format_entry(recs[i]);
    last = recs[i].minute_unix;
    ++used;
  }
  body += "]}";
  if (skipped) *skipped = skip;
  return body;
}

// ThingSpeak bulk update: HTTP 202 (or 200) and "success":true in the body.
inline bool response_ok(int http_code, const std::string& body) {
  if (http_code != 200 && http_code != 202) return false;
  return body.find("\"success\":true") != std::string::npos;
}

// Retry wait after `failures` consecutive failed uploads: 1, 2, 4, 8, 15 min (cap).
inline uint32_t backoff_minutes(int failures) {
  if (failures <= 0) return 0;
  if (failures == 1) return 1;
  if (failures == 2) return 2;
  if (failures == 3) return 4;
  if (failures == 4) return 8;
  return 15;
}

// Averages samples (any rate, e.g. 10 Hz) over each UTC minute. add() returns
// true when a minute has finished and *out holds its record (seq/run/panel are
// filled in by the caller). Powers are minute means (negative means clamped to
// 0); angles and voltage are the last values seen in the minute. A minute whose
// samples span less than 30 s is dropped (see finish()).
class MinuteAccumulator {
 public:
  bool add(uint32_t now_unix, const Sample& s, Record* out) {
    const uint32_t minute = now_unix - (now_unix % 60u);
    bool done = false;
    if (active_ && minute != minute_) {
      if (minute > minute_) done = finish(out);  // false: too little of the minute was seen
      // minute < minute_: the clock stepped back; drop the partial minute.
      reset();
    }
    if (!active_) {
      reset();
      active_ = true;
      minute_ = minute;
    }
    if (n_ == 0) first_s_ = now_unix % 60u;
    last_s_ = now_unix % 60u;
    if (s.trk_ok) { sum_trk_ += s.trk_mw; ++n_trk_; }
    if (s.fix_ok) { sum_fix_ += s.fix_mw; ++n_fix_; }
    if (s.use_ok) { sum_use_ += s.use_mw; ++n_use_; v_supply_ = s.v_supply; has_vsup_ = true; }
    has_panel_ = s.panel_ok;
    panel_deg_ = s.panel_deg;
    sun_ok_ = s.sun_ok;
    sun_deg_ = s.sun_deg;
    if (s.moving) moved_ = true;
    ++n_;
    return done;
  }
  bool active() const { return active_; }
  uint32_t minute() const { return minute_; }
  void clear() { reset(); }

 private:
  static float clamp0(double v) { return v < 0 ? 0.0f : static_cast<float>(v); }
  // A minute is logged only if the samples span at least kMinSpanS seconds
  // of it (e.g. the first minute after the clock is set is usually partial):
  // the analysis integrates every entry as a full 60 s (contract 6.2).
  static constexpr uint32_t kMinSpanS = 30;
  bool finish(Record* out) const {
    if (n_ == 0 || last_s_ - first_s_ < kMinSpanS) return false;
    Record r;
    r.minute_unix = minute_;
    r.has_trk = n_trk_ > 0;
    r.has_fix = n_fix_ > 0;
    r.has_use = n_use_ > 0;
    if (r.has_trk) r.p_trk_mw = clamp0(sum_trk_ / n_trk_);
    if (r.has_fix) r.p_fix_mw = clamp0(sum_fix_ / n_fix_);
    if (r.has_use) r.p_use_mw = clamp0(sum_use_ / n_use_);
    r.has_vsup = has_vsup_;
    r.v_supply = v_supply_;
    r.has_panel = has_panel_;
    r.panel_deg = panel_deg_;
    r.has_sun = sun_ok_;
    r.sun_deg = sun_deg_;
    const char* st = !sun_ok_ ? "IDL" : (moved_ ? "MOV" : "TRK");
    memcpy(r.state, st, 4);
    // Missing power sensor for the whole minute: fault 1/2/3 (contract 4).
    r.fault = !r.has_trk ? 1 : (!r.has_fix ? 2 : (!r.has_use ? 3 : 0));
    if (out) *out = r;
    return true;
  }
  void reset() {
    active_ = false;
    minute_ = 0;
    sum_trk_ = sum_fix_ = sum_use_ = 0;
    n_trk_ = n_fix_ = n_use_ = 0;
    n_ = 0;
    first_s_ = last_s_ = 0;
    v_supply_ = 0;
    has_vsup_ = false;
    has_panel_ = false;
    panel_deg_ = 0;
    sun_ok_ = false;
    sun_deg_ = 0;
    moved_ = false;
  }
  bool active_ = false;
  uint32_t minute_ = 0;
  double sum_trk_ = 0, sum_fix_ = 0, sum_use_ = 0;
  uint16_t n_trk_ = 0, n_fix_ = 0, n_use_ = 0, n_ = 0;
  uint32_t first_s_ = 0, last_s_ = 0;  // seconds into the minute of the first/last sample
  float v_supply_ = 0;
  bool has_vsup_ = false;
  bool has_panel_ = false;
  float panel_deg_ = 0;
  bool sun_ok_ = false;
  float sun_deg_ = 0;
  bool moved_ = false;
};

// Data-link fault code for a finished record (contract section 4). A code the
// record already carries (1/2/3: a power sensor missing all minute) wins; the
// data link's own codes 4 (first sample after the clock was set), 6 (data
// lost) and 9 (upload failing) are used only otherwise, in that priority. A
// pending 4 or 6 waits for the next record that can carry it.
inline uint8_t apply_link_fault(uint8_t record_fault, bool* fault4_pending, bool* overflow_pending,
                                bool upload_failing) {
  if (record_fault != 0) return record_fault;
  if (fault4_pending && *fault4_pending) { *fault4_pending = false; return 4; }
  if (overflow_pending && *overflow_pending) { *overflow_pending = false; return 6; }
  if (upload_failing) return 9;
  return 0;
}

// Fixed-size FIFO of records waiting for upload (no locking: the caller holds
// its mutex). When full, push() overwrites the oldest unsent record and sets
// the overflow flag (data loss is visible, never silent: fault 6).
class RecordQueue {
 public:
  void init(Record* storage, size_t capacity) {
    buf_ = storage;
    cap_ = capacity;
    head_ = count_ = 0;
    overflow_ = false;
  }
  size_t size() const { return count_; }
  size_t capacity() const { return cap_; }
  // Adds r at the back. Returns true if an unsent record had to be overwritten.
  bool push(const Record& r) {
    if (cap_ == 0) return false;
    bool lost = false;
    if (count_ == cap_) {
      head_ = (head_ + 1) % cap_;
      --count_;
      overflow_ = true;
      lost = true;
    }
    buf_[(head_ + count_) % cap_] = r;
    ++count_;
    return lost;
  }
  // Copies up to max of the oldest records into out; returns how many.
  size_t peek(Record* out, size_t max) const {
    const size_t n = count_ < max ? count_ : max;
    for (size_t i = 0; i < n; ++i) out[i] = buf_[(head_ + i) % cap_];
    return n;
  }
  const Record* front() const { return count_ ? &buf_[head_] : nullptr; }
  const Record* back() const { return count_ ? &buf_[(head_ + count_ - 1) % cap_] : nullptr; }
  // After an accepted upload: drops records from the front while seq <= last_seq
  // (by seq, because the queue may have moved on while the request was out).
  size_t remove_through_seq(uint32_t last_seq) {
    size_t n = 0;
    while (count_ > 0 && buf_[head_].seq <= last_seq) {
      head_ = (head_ + 1) % cap_;
      --count_;
      ++n;
    }
    return n;
  }
  // Drops the front record only if it is still the one with this seq.
  bool remove_front_if_seq(uint32_t seq) {
    if (count_ == 0 || buf_[head_].seq != seq) return false;
    head_ = (head_ + 1) % cap_;
    --count_;
    return true;
  }
  void clear() { head_ = count_ = 0; }
  // Returns and clears "an unsent record was overwritten since the last call".
  bool take_overflow() {
    const bool o = overflow_;
    overflow_ = false;
    return o;
  }

 private:
  Record* buf_ = nullptr;
  size_t cap_ = 0, head_ = 0, count_ = 0;
  bool overflow_ = false;
};

}  // namespace tx
