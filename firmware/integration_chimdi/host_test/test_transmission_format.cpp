// Host tests for transmission_format.h (no Arduino needed).
// Build and run:  ./run_host_tests.sh   (g++ -std=c++17)
#include <assert.h>
#include <stdio.h>
#include <string.h>

#include <string>
#include <vector>

#include "../include/transmission_format.h"

static int g_fail = 0, g_pass = 0;
#define CHECK(cond)                                                     \
  do {                                                                  \
    if (cond) { ++g_pass; }                                             \
    else { ++g_fail; printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #cond); } \
  } while (0)
#define CHECK_STR(a, b)                                                                     \
  do {                                                                                      \
    const std::string _a = (a), _b = (b);                                                   \
    if (_a == _b) { ++g_pass; }                                                             \
    else { ++g_fail; printf("FAIL %s:%d\n  got:  %s\n  want: %s\n", __FILE__, __LINE__, _a.c_str(), _b.c_str()); } \
  } while (0)

using namespace tx;

// 2026-11-30 10:15:00 UTC
static const uint32_t kT0 = 1796033700;

static Sample sample(float trk, float fix, float use, float v, float panel, bool sun_ok, float sun, bool moving) {
  Sample s;
  s.trk_ok = s.fix_ok = s.use_ok = true;
  s.trk_mw = trk; s.fix_mw = fix; s.use_mw = use; s.v_supply = v;
  s.panel_ok = true; s.panel_deg = panel;
  s.sun_ok = sun_ok; s.sun_deg = sun;
  s.moving = moving;
  return s;
}

static void test_created_at() {
  char ts[kCreatedAtLen + 1];
  format_created_at(kT0, ts);
  CHECK_STR(ts, "2026-11-30 10:15:00 +0000");
  format_created_at(kT0 + 59, ts);  // seconds are always 00
  CHECK_STR(ts, "2026-11-30 10:15:00 +0000");
  format_created_at(1767225599, ts);  // 2025-12-31 23:59:59 -> minute start
  CHECK_STR(ts, "2025-12-31 23:59:00 +0000");
}

static void test_numbers() {
  char b[32];
  format_dp(12.34f, 1, b, sizeof b); CHECK_STR(b, "12.3");
  format_dp(12.35f, 1, b, sizeof b); CHECK(std::string(b) == "12.3" || std::string(b) == "12.4");  // float rounding either way
  format_dp(-0.5f, 1, b, sizeof b); CHECK_STR(b, "-0.5");
  format_dp(-0.04f, 1, b, sizeof b); CHECK_STR(b, "0.0");   // no "-0.0"
  format_dp(0.0f, 1, b, sizeof b); CHECK_STR(b, "0.0");
  format_dp(4.9876f, 3, b, sizeof b); CHECK_STR(b, "4.988");
  format_dp(5.0f, 3, b, sizeof b); CHECK_STR(b, "5.000");
  format_dp(1234.56f, 1, b, sizeof b); CHECK_STR(b, "1234.6");
}

static void test_angles() {
  CHECK(to_contract_deg(90, 90, 1) == 0.0f);
  CHECK(to_contract_deg(135, 90, 1) == 45.0f);
  CHECK(to_contract_deg(45, 90, 1) == -45.0f);
  CHECK(to_contract_deg(45, 90, -1) == 45.0f);
  CHECK(to_contract_deg(83, 83, 1) == 0.0f);
}

static void test_status_and_entry() {
  Record r;
  r.minute_unix = kT0;
  r.seq = 7;
  r.has_trk = r.has_fix = r.has_use = r.has_panel = r.has_sun = r.has_vsup = true;
  r.p_trk_mw = 600.14f; r.p_fix_mw = 457.8f; r.p_use_mw = 120.0f;
  r.panel_deg = -30.0f; r.sun_deg = -28.4f; r.v_supply = 5.0123f;
  memcpy(r.state, "TRK", 4);
  r.run = 12; r.panel = 'A'; r.fault = 0;
  CHECK_STR(build_status(r), "TRK;r=12;p=A;e=0");
  CHECK_STR(format_entry(r),
            "{\"created_at\":\"2026-11-30 10:15:00 +0000\",\"field1\":600.1,\"field2\":457.8,"
            "\"field3\":120.0,\"field4\":-30.0,\"field5\":-28.4,\"field7\":5.012,\"field8\":7,"
            "\"status\":\"TRK;r=12;p=A;e=0\"}");
  // Unknown values are omitted, never 0; field6 (temperature) is never sent here.
  Record d;
  d.minute_unix = kT0; d.seq = 1; d.has_panel = true; d.panel_deg = 0;
  memcpy(d.state, "IDL", 4); d.fault = 1;
  CHECK_STR(format_entry(d),
            "{\"created_at\":\"2026-11-30 10:15:00 +0000\",\"field4\":0.0,\"field8\":1,"
            "\"status\":\"IDL;r=0;p=A;e=1\"}");
  d.panel = 'B';
  CHECK_STR(build_status(d), "IDL;r=0;p=B;e=1");
}

static void test_bulk_json() {
  std::vector<Record> v(3);
  for (int i = 0; i < 3; ++i) {
    v[i].minute_unix = kT0 + 60u * i;
    v[i].seq = 10 + i;
    memcpy(v[i].state, "TRK", 4);
  }
  v[2].minute_unix = v[1].minute_unix;  // not increasing -> skipped
  size_t skipped = 99;
  const std::string body = build_bulk_json("KEY\"\\x", v.data(), v.size(), &skipped);
  CHECK(skipped == 1);
  CHECK(body.find("{\"write_api_key\":\"KEYx\",\"updates\":[") == 0);  // quote/backslash stripped
  CHECK(body.find("\"field8\":10") != std::string::npos);
  CHECK(body.find("\"field8\":11") != std::string::npos);
  CHECK(body.find("\"field8\":12") == std::string::npos);
  CHECK(body.substr(body.size() - 2) == "]}");
  size_t s2 = 0;
  CHECK_STR(build_bulk_json("K", nullptr, 0, &s2), "{\"write_api_key\":\"K\",\"updates\":[]}");
}

static void test_response_and_backoff() {
  CHECK(response_ok(202, "{\"success\":true}"));
  CHECK(response_ok(200, "{\"success\":true}"));
  CHECK(!response_ok(202, "{\"success\":false}"));
  CHECK(!response_ok(400, "{\"success\":true}"));
  CHECK(!response_ok(-1, ""));
  CHECK(backoff_minutes(0) == 0);
  CHECK(backoff_minutes(1) == 1);
  CHECK(backoff_minutes(2) == 2);
  CHECK(backoff_minutes(3) == 4);
  CHECK(backoff_minutes(4) == 8);
  CHECK(backoff_minutes(5) == 15);
  CHECK(backoff_minutes(50) == 15);
}

static void test_accumulator_minute_means() {
  MinuteAccumulator acc;
  Record out;
  // 60 samples in minute kT0: powers 100..159 mW tracked, constant others.
  for (int i = 0; i < 60; ++i) {
    const bool done = acc.add(kT0 + i, sample(100.0f + i, 50.0f, 20.0f, 5.0f, -10.0f + i * 0.1f, true, 3.0f, false), &out);
    CHECK(!done);
  }
  // First sample of the next minute closes the previous one.
  const bool done = acc.add(kT0 + 60, sample(999, 999, 999, 4.0f, 0, true, 0, false), &out);
  CHECK(done);
  CHECK(out.minute_unix == kT0);
  CHECK(out.has_trk && out.has_fix && out.has_use);
  CHECK(out.p_trk_mw > 129.49f && out.p_trk_mw < 129.51f);  // mean of 100..159
  CHECK(out.p_fix_mw == 50.0f);
  CHECK(out.p_use_mw == 20.0f);
  CHECK(out.v_supply == 5.0f);                               // last value of the minute
  CHECK(out.panel_deg > -4.11f && out.panel_deg < -4.09f);   // end-of-minute angle (-10 + 5.9)
  CHECK(out.has_sun && out.sun_deg == 3.0f);
  CHECK_STR(out.state, "TRK");
  CHECK(out.fault == 0);
}

static void test_accumulator_states_and_faults() {
  MinuteAccumulator acc;
  Record out;
  // Servo moved once in the minute -> MOV.
  acc.add(kT0, sample(1, 1, 1, 5, 0, true, 0, false), &out);
  acc.add(kT0 + 10, sample(1, 1, 1, 5, 1, true, 0, true), &out);
  acc.add(kT0 + 50, sample(1, 1, 1, 5, 1, true, 0, false), &out);
  CHECK(acc.add(kT0 + 60, sample(1, 1, 1, 5, 1, true, 0, false), &out));
  CHECK_STR(out.state, "MOV");
  // Dark at the end of the minute -> IDL and no sun angle.
  acc.add(kT0 + 110, sample(1, 1, 1, 5, 1, false, 0, false), &out);
  CHECK(acc.add(kT0 + 120, sample(1, 1, 1, 5, 1, true, 0, false), &out));
  CHECK_STR(out.state, "IDL");
  CHECK(!out.has_sun);
  // Fixed-panel sensor missing all minute -> e=2, field2 omitted.
  // (The sample that closes a minute belongs to the next one, so use a fresh minute.)
  MinuteAccumulator acc2;
  Sample s = sample(1, 1, 1, 5, 0, true, 0, false);
  s.fix_ok = false;
  acc2.add(kT0 + 120, s, &out);
  acc2.add(kT0 + 170, s, &out);
  CHECK(acc2.add(kT0 + 180, sample(1, 1, 1, 5, 0, true, 0, false), &out));
  CHECK(!out.has_fix);
  CHECK(out.fault == 2);
  CHECK(format_entry(out).find("field2") == std::string::npos);
  // Negative mean clamped to 0 (contract 3.1).
  MinuteAccumulator acc3;
  acc3.add(kT0 + 180, sample(-5, 1, 1, 5, 0, true, 0, false), &out);
  acc3.add(kT0 + 230, sample(-5, 1, 1, 5, 0, true, 0, false), &out);
  CHECK(acc3.add(kT0 + 240, sample(1, 1, 1, 5, 0, true, 0, false), &out));
  CHECK(out.p_trk_mw == 0.0f);
}

static void test_accumulator_clock_steps() {
  MinuteAccumulator acc;
  Record out;
  acc.add(kT0 + 30, sample(1, 1, 1, 5, 0, true, 0, false), &out);
  // Clock steps back a minute (NTP correction): partial minute dropped, no record.
  CHECK(!acc.add(kT0 - 60, sample(2, 2, 2, 5, 0, true, 0, false), &out));
  CHECK(acc.minute() == kT0 - 60);
  acc.add(kT0 - 10, sample(2, 2, 2, 5, 0, true, 0, false), &out);
  // Gap of several minutes (loop blocked): the old minute is still closed once.
  CHECK(acc.add(kT0 + 300, sample(3, 3, 3, 5, 0, true, 0, false), &out));
  CHECK(out.minute_unix == kT0 - 60);
  CHECK(out.p_trk_mw == 2.0f);
}

static void test_accumulator_short_minute_dropped() {
  // The first minute after the clock is set usually starts part-way: if the
  // samples span less than 30 s it is not logged (contract 6.2 integrates 60 s).
  MinuteAccumulator acc;
  Record out;
  for (int s = 40; s < 60; ++s) CHECK(!acc.add(kT0 + s, sample(100, 100, 10, 5, 0, true, 0, false), &out));
  CHECK(!acc.add(kT0 + 60, sample(100, 100, 10, 5, 0, true, 0, false), &out));  // 19 s span: dropped
  for (int s = 61; s < 120; ++s) acc.add(kT0 + s, sample(100, 100, 10, 5, 0, true, 0, false), &out);
  CHECK(acc.add(kT0 + 120, sample(1, 1, 1, 5, 0, true, 0, false), &out));       // full minute: logged
  CHECK(out.minute_unix == kT0 + 60);
  // At 10 Hz a full minute has ~600 samples: still fine.
  MinuteAccumulator fast;
  for (int i = 0; i < 619; ++i) fast.add(kT0 + (uint32_t)(i * 0.097), sample(50, 40, 5, 5, 0, true, 0, false), &out);
  CHECK(fast.add(kT0 + 60, sample(1, 1, 1, 5, 0, true, 0, false), &out));
  CHECK(out.p_trk_mw == 50.0f && out.p_use_mw == 5.0f);
}

static Record rec(uint32_t minute, uint32_t seq) {
  Record r;
  r.minute_unix = minute;
  r.seq = seq;
  memcpy(r.state, "TRK", 4);
  return r;
}

static void test_record_queue() {
  Record store[4];
  RecordQueue q;
  q.init(store, 4);
  CHECK(q.size() == 0 && q.capacity() == 4 && q.front() == nullptr);
  for (uint32_t i = 1; i <= 3; ++i) CHECK(!q.push(rec(kT0 + 60 * i, i)));
  CHECK(q.size() == 3 && q.front()->seq == 1 && q.back()->seq == 3);
  Record out[8];
  CHECK(q.peek(out, 2) == 2 && out[0].seq == 1 && out[1].seq == 2);
  CHECK(q.size() == 3);                       // peek does not remove
  CHECK(q.remove_through_seq(2) == 2);        // upload of seq 1-2 accepted
  CHECK(q.size() == 1 && q.front()->seq == 3);
  // Wrap round and overflow: capacity 4, push 5 more -> oldest unsent overwritten.
  for (uint32_t i = 4; i <= 8; ++i) q.push(rec(kT0 + 60 * i, i));
  CHECK(q.size() == 4 && q.front()->seq == 5 && q.back()->seq == 8);
  CHECK(q.take_overflow());
  CHECK(!q.take_overflow());                  // flag clears once read
  // An upload of seq 1-6 was in flight while the queue overflowed: removal by seq is still right.
  CHECK(q.remove_through_seq(6) == 2 && q.front()->seq == 7);
  CHECK(!q.remove_front_if_seq(99));
  CHECK(q.remove_front_if_seq(7) && q.size() == 1);
  CHECK(q.peek(out, 8) == 1 && out[0].seq == 8);
  q.clear();
  CHECK(q.size() == 0 && q.peek(out, 8) == 0 && q.remove_through_seq(100) == 0);
}

static void test_fault_priority() {
  bool f4 = true, ov = true;
  CHECK(apply_link_fault(2, &f4, &ov, true) == 2);   // a missing sensor is not hidden
  CHECK(f4 && ov);                                   // pending codes wait for the next record
  CHECK(apply_link_fault(0, &f4, &ov, true) == 4);   // then 4 ...
  CHECK(!f4 && ov);
  CHECK(apply_link_fault(0, &f4, &ov, true) == 6);   // ... then 6 ...
  CHECK(!ov);
  CHECK(apply_link_fault(0, &f4, &ov, true) == 9);   // ... then 9 while uploads fail
  CHECK(apply_link_fault(0, &f4, &ov, false) == 0);
}

int main() {
  test_created_at();
  test_numbers();
  test_angles();
  test_status_and_entry();
  test_bulk_json();
  test_response_and_backoff();
  test_accumulator_minute_means();
  test_accumulator_states_and_faults();
  test_accumulator_clock_steps();
  test_accumulator_short_minute_dropped();
  test_record_queue();
  test_fault_priority();
  printf("%d passed, %d failed\n", g_pass, g_fail);
  return g_fail == 0 ? 0 : 1;
}
