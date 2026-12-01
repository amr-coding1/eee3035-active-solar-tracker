// Host tests for transmission.cpp + ble_uart.cpp, with Chimdi's real
// PowerMonitor, SolarTracker and ServoDriver (tracker_project/) on top of
// stand-ins for the Arduino core, the INA219 and BLE libraries (mock/).
// One scenario per run:
//   test_transmission [main|missing|wrap|gap|millis_wrap|queue|coverage|tick|lossy]
//
// "main" also writes e2e_notifications.txt and e2e_expected.json for the web
// page's end-to-end test (ble/tests/e2e.test.mjs).
#include <fstream>

#include "power_monitor.h"
#include "servo_driver.h"
#include "solar_tracker.h"
#include "test_common.h"
#include "transmission.h"

static PowerMonitor power;
static SolarTracker tracker;
static ServoDriver servo;
static Transmission tx(power, tracker, servo);

// Chimdi's scheduler: a task runs when millis() - last >= interval. Here the
// transmission task (97 ms) and, for the servo branch's current, a servo
// step every 500 ms.
static uint32_t last_tx = 0, last_step = 0;
static bool steps_on = true;
static void runUntil(uint32_t end_ms, Assembler& as) {
  for (;;) {
    const uint32_t next_tx = last_tx + 97, next_step = last_step + 500;
    uint32_t next = next_tx;
    if (steps_on && (int32_t)(next_step - next_tx) < 0) next = next_step;
    if ((int32_t)(next - end_ms) > 0) break;
    mock_millis = next;
    if (steps_on && mock_millis - last_step >= 500) {
      last_step = mock_millis;
      pulse_times.push_back(mock_millis);
    }
    if (mock_millis - last_tx >= 97) {
      last_tx = mock_millis;
      tx.update(0);
    }
    as.take();
  }
  mock_millis = end_ms;
  as.take();
}

static void start(uint32_t at_ms) {
  mock_millis = at_ms;
  last_tx = last_step = at_ms;
  mock_ina = inaWorld;
  power.begin();
  servo.begin();
  tx.begin();
}

static std::string lastOf(const Assembler& as, char type) {
  auto v = as.of(type);
  return v.empty() ? std::string() : v.back();
}

// ------------------------------------------------------------------- main
static int scenarioMain() {
  start(5000);
  CHECK(mock_ina_objects == 4, "only PowerMonitor's four INA219 objects exist: %d", mock_ina_objects);
  CHECK(mock_name == "G8-SolarTracker", "name %s", mock_name.c_str());
  CHECK(mock_adv_starts == 1, "advertising started: %d", mock_adv_starts);
  CHECK(mock_descriptors == 1, "notify descriptor added: %d", mock_descriptors);
  BLEService* svc = mock_server->service;
  CHECK(svc->uuid == "6e400001-b5a3-f393-e0a9-e50e24dcca9e" && svc->started, "Nordic UART service");
  CHECK(svc->chars.size() == 2 && svc->chars[0]->uuid == "6e400003-b5a3-f393-e0a9-e50e24dcca9e" &&
            svc->chars[0]->props == BLECharacteristic::PROPERTY_NOTIFY,
        "TX characteristic");
  CHECK(svc->chars[1]->uuid == "6e400002-b5a3-f393-e0a9-e50e24dcca9e" &&
            svc->chars[1]->props == (BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_NR),
        "RX characteristic");
  CHECK(BLEDevice::getAdvertising()->service_uuid == svc->uuid && BLEDevice::getAdvertising()->scan_response,
        "advertises the service, name in the scan response");
  CHECK(Serial.out.find("[tx] H fw=ble2 boot=3F2A91C0 up=5.0 rec=0 keep=1440 run=0 p=A trk=ok fix=ok ard=ok mot=ok*") !=
            std::string::npos,
        "status on Serial at begin(): %s", Serial.out.c_str());

  // 1. Nobody connected: nothing sent, the minutes are kept (and printed).
  Assembler as;
  runUntil(5000 + 3 * 60000 + 100, as);
  CHECK(as.lines.empty(), "%zu lines with no phone", as.lines.size());
  size_t serial_m = 0;
  for (size_t p = 0; (p = Serial.out.find("[tx] M boot=3F2A91C0 seq=", p)) != std::string::npos; p++) serial_m++;
  CHECK(serial_m == 3, "3 minute lines on Serial: %zu", serial_m);

  // 2. The page connects (a phone that keeps 20-byte packets) and asks for the status.
  CHECK(mock_local_mtu == 185, "board offers 185-byte packets: %u", mock_local_mtu);
  phoneConnect(23);
  phoneWrite("status");
  runUntil(mock_millis + 150, as);
  auto h = as.of('H');
  CHECK(h.size() == 1 && sumOk(h[0]), "one status reply: %zu", h.size());
  auto f = fields(h.empty() ? std::string("H x") : h[0]);
  CHECK(f["fw"] == "ble2" && f["boot"] == "3F2A91C0" && f["rec"] == "3" && f["keep"] == "1440" && f["run"] == "0" &&
            f["p"] == "A" && f["trk"] == "ok" && f["fix"] == "ok" && f["ard"] == "ok" && f["mot"] == "ok",
        "status fields: %s", h.empty() ? "" : h[0].c_str());

  // 3. It asks for the minutes it missed: paced, in order, once each.
  as.clear();
  phoneWrite("since 0");
  runUntil(mock_millis + 1500, as);
  auto m = as.of('M');
  CHECK(m.size() == 3, "3 kept minutes resent: %zu", m.size());
  std::vector<uint32_t> mt;
  for (size_t i = 0; i < as.lines.size(); i++)
    if (as.lines[i][0] == 'M') mt.push_back(as.times[i]);
  for (size_t i = 0; i < m.size(); i++) {
    CHECK(sumOk(m[i]) && fields(m[i])["seq"] == std::to_string(i + 1), "resent in order: %s", m[i].c_str());
    if (i) CHECK(mt[i] - mt[i - 1] >= 250, "paced at least 250 ms apart: %u", mt[i] - mt[i - 1]);
  }

  // 4. Thirty minutes with the page connected.
  as.clear();
  as.max_piece = 0;
  phoneWrite("since 3");  // nothing to resend: just a status line
  const uint32_t t0 = mock_millis;
  runUntil(t0 + 30 * 60000, as);
  m = as.of('M');
  auto l = as.of('L');
  CHECK(m.size() == 30, "30 minute lines: %zu", m.size());
  CHECK(l.size() >= 1795 && l.size() <= 1801, "a live line every second: %zu", l.size());
  CHECK(as.max_piece <= 20, "pieces of at most 20 bytes: %zu", as.max_piece);
  int bad = 0;
  for (auto& line : as.lines) bad += !sumOk(line);
  CHECK(bad == 0, "%d lines with a bad checksum", bad);
  const uint8_t addr[4] = {0x41, 0x40, 0x43, 0x42};
  const char* key[4] = {"trk", "fix", "ard", "mot"};
  double worst[4] = {0, 0, 0, 0};
  uint32_t prev = 3;
  for (auto& line : m) {
    f = fields(line);
    const uint32_t seq = (uint32_t)num(f, "seq");
    CHECK(seq == prev + 1, "seq %u after %u", seq, prev);
    prev = seq;
    const uint32_t from = (uint32_t)llround(num(f, "up") * 1000);
    CHECK(num(f, "n") >= 615 && num(f, "n") <= 620, "about 618 readings a minute: %s", f["n"].c_str());
    for (int c = 0; c < 4; c++) {
      const double want = trueMean(addr[c], from, 60000), got = num(f, key[c]);
      const double rel = fabs(got - want) / want;
      worst[c] = std::max(worst[c], rel);
      CHECK(rel < (c == 3 ? 0.06 : 0.005), "%s %.1f vs true %.1f (%s)", key[c], got, want, line.c_str());
    }
    CHECK(fabs(num(f, "use") - (num(f, "ard") + num(f, "mot"))) <= 0.11, "use = ard + mot: %s", line.c_str());
    CHECK(f["V"] == "5.000" && f["sun"] == "0" && f["srv"] == "83" && f["mov"] == "0" && f["run"] == "0" &&
              f["p"] == "A",
          "%s", line.c_str());
  }
  auto lf = fields(l.empty() ? std::string("L x") : l.back());
  CHECK(lf.count("trk") && lf.count("fix") && lf.count("use") && lf["srv"] == "83" && lf["rec"] == "33",
        "live line fields: %s", l.empty() ? "" : l.back().c_str());
  printf("worst minute-mean error over 30 min: trk %.3f%%  fix %.3f%%  ard %.3f%%  mot %.2f%% (servo pulses)\n",
         100 * worst[0], 100 * worst[1], 100 * worst[2], 100 * worst[3]);
  {  // the stream and the true minute means, for the web page's end-to-end test
    std::ofstream o("e2e_notifications.txt");
    for (auto& line : as.lines) o << line << "\n";
    std::ofstream e("e2e_expected.json");
    e << "{\"records\": [";
    for (size_t i = 0; i < m.size(); i++) {
      f = fields(m[i]);
      const uint32_t from = (uint32_t)llround(num(f, "up") * 1000);
      char b[256];
      snprintf(b, sizeof b, "%s{\"seq\": %s, \"trk\": %.4f, \"fix\": %.4f, \"ard\": %.4f, \"mot\": %.4f}", i ? ", " : "",
               f["seq"].c_str(), trueMean(0x41, from, 60000), trueMean(0x40, from, 60000),
               trueMean(0x43, from, 60000), trueMean(0x42, from, 60000));
      e << b;
    }
    e << "]}\n";
  }

  // 5. A run starts half-way into a minute: that part-minute is dropped and
  //    the run's first minute starts at the command.
  as.clear();
  const uint32_t t_run = mock_millis + 30500;
  runUntil(t_run, as);
  phoneWrite("RUN 900 \r\n");
  runUntil(t_run + 150, as);
  f = fields(lastOf(as, 'H'));
  CHECK(f["run"] == "900", "run 900 set: %s", lastOf(as, 'H').c_str());
  const uint32_t before = (uint32_t)num(f, "rec");
  runUntil(t_run + 60000 + 150, as);
  f = fields(lastOf(as, 'M'));
  CHECK(num(f, "seq") == before + 1 && f["run"] == "900" && fabs(num(f, "up") * 1000 - t_run) < 100,
        "first run-900 minute starts at the command: %s", lastOf(as, 'M').c_str());
  phoneWrite("  Panel B ");
  runUntil(mock_millis + 61000, as);
  CHECK(fields(lastOf(as, 'M'))["p"] == "B", "panel B: %s", lastOf(as, 'M').c_str());
  phoneWrite("run 0");
  phoneWrite("panel a");
  runUntil(mock_millis + 150, as);
  f = fields(lastOf(as, 'H'));
  CHECK(f["run"] == "0" && f["p"] == "A", "back to run 0, panel A: %s", lastOf(as, 'H').c_str());

  // 6. Commands that must change nothing (each still gets one status reply).
  for (const char* cmd : {"run -1", "run 1000", "run", "panel c", "since -3", "hello", "", "runner 5", "run 12abc",
                          "run  ", "since x", "since 1234567890", "panel", "run 5 6"}) {
    as.clear();
    phoneWrite(cmd);
    runUntil(mock_millis + 300, as);
    f = fields(lastOf(as, 'H'));
    int resent = 0;  // a minute line older than the status reply would be a resend
    for (auto& line : as.of('M')) resent += num(fields(line), "seq") <= num(f, "rec");
    CHECK(as.of('H').size() == 1 && f["run"] == "0" && f["p"] == "A" && resent == 0,
          "'%s' changed something or was not answered", cmd);
  }

  // 7. The phone goes away for 5 minutes and comes back.
  phoneDisconnect();
  CHECK(mock_adv_starts == 2, "advertising again after a disconnect: %d", mock_adv_starts);
  as.clear();
  runUntil(mock_millis + 5 * 60000, as);
  CHECK(as.lines.empty(), "nothing sent while away: %zu", as.lines.size());
  phoneConnect();  // this phone agrees bigger packets (185): one notification per line
  as.max_piece = 0;
  phoneWrite("status");
  runUntil(mock_millis + 150, as);
  const uint32_t newest = (uint32_t)num(fields(lastOf(as, 'H')), "rec");
  phoneWrite("since " + std::to_string(newest - 5));
  runUntil(mock_millis + 2000, as);
  m.clear();
  for (auto& line : as.of('M'))
    if (num(fields(line), "seq") <= newest) m.push_back(line);  // (a new minute may also close meanwhile)
  CHECK(m.size() == 5, "the 5 missed minutes on request: %zu", m.size());
  for (size_t i = 0; i < m.size(); i++)
    CHECK(num(fields(m[i]), "seq") == newest - 4 + i, "missed minute %zu: %s", i, m[i].c_str());
  CHECK(as.max_piece > 100 && as.max_piece <= 182, "whole lines in one notification: %zu", as.max_piece);

  // 8. The servo moves during a minute: srv and mov follow ServoDriver.
  as.clear();
  runUntil(mock_millis + 61000, as);  // a whole minute without moves first
  CHECK(fields(lastOf(as, 'M'))["mov"] == "0", "no move: %s", lastOf(as, 'M').c_str());
  for (int k = 0; k < 5; k++) {
    servo.set(100);  // one degree per call, as in ServoDriver::set
    runUntil(mock_millis + 1000, as);
  }
  runUntil(mock_millis + 125000, as);
  auto ms = as.of('M');
  bool moved_seen = false;
  for (auto& line : ms) moved_seen = moved_seen || (fields(line)["mov"] == "1" && fields(line)["srv"] == "88");
  CHECK(moved_seen, "a minute with mov=1 and srv=88 after five steps from 83");
  CHECK(fields(ms.back())["mov"] == "0" && fields(ms.back())["srv"] == "88", "next minute: still, at 88: %s",
        ms.back().c_str());
  CHECK(fields(lastOf(as, 'L'))["srv"] == "88", "live line has the servo: %s", lastOf(as, 'L').c_str());

  // 9. Notifications switched off on the phone: sends are dropped, no harm.
  mock_subscribed = false;
  runUntil(mock_millis + 3000, as);
  mock_subscribed = true;

  CHECK(mock_ina_objects == 4, "still only four INA219 objects: %d", mock_ina_objects);
  printf("%s: %d checks, %d failed (main)\n", failures ? "FAILED" : "PASSED", checks, failures);
  return failures ? 1 : 0;
}

// ---------------------------------------------------------------- missing
// The fixed panel's INA219 is not connected, the servo branch's one fails
// 10 % of reads, the tracked panel's one answers only rarely after start-up.
static int scenarioMissing() {
  absent[0x40] = true;
  flaky[0x42] = true;
  mock_ina = inaWorld;
  mock_millis = last_tx = last_step = 5000;
  CHECK(!power.begin(), "PowerMonitor::begin() reports the missing sensor");
  servo.begin();
  tx.begin();
  rare[0x41] = true;
  CHECK(Serial.out.find("fix=missing") != std::string::npos && Serial.out.find("ard=ok") != std::string::npos,
        "status names the missing sensor: %s", Serial.out.c_str());
  Assembler as;
  phoneConnect();
  runUntil(mock_millis + 2 * 60000 + 100, as);
  const std::string line = lastOf(as, 'M');
  auto f = fields(line);
  CHECK(sumOk(line) && !f.count("fix") && f.count("use") && f.count("ard") && f.count("mot"),
        "fix left out, use kept: %s", line.c_str());
  CHECK(!f.count("trk"), "a sensor that rarely answers is left out of the minute: %s", line.c_str());
  CHECK(num(f, "n") >= 615, "readings still counted: %s", f["n"].c_str());
  const uint32_t from = (uint32_t)llround(num(f, "up") * 1000);
  const double want = trueMean(0x42, from, 60000), got = num(f, "mot");
  CHECK(fabs(got - want) / want < 0.10, "servo branch mean from the reads that worked: %.1f vs %.1f", got, want);
  phoneWrite("status");
  runUntil(mock_millis + 150, as);
  f = fields(lastOf(as, 'H'));
  CHECK(f["fix"] == "missing" && f["trk"] == "missing" && f["ard"] == "ok", "status: %s", lastOf(as, 'H').c_str());
  printf("%s: %d checks, %d failed (missing/flaky sensors)\n", failures ? "FAILED" : "PASSED", checks, failures);
  return failures ? 1 : 0;
}

// ------------------------------------------------------------------- wrap
// 25 h with no phone: the oldest hour is overwritten; "since 0" resends
// from the oldest minute still kept while new minutes keep going out live.
static int scenarioWrap() {
  steps_on = false;
  start(5000);
  Assembler as;
  runUntil(5000 + 1500u * 60000u + 100, as);
  phoneConnect();
  phoneWrite("status");
  runUntil(mock_millis + 150, as);
  auto f = fields(lastOf(as, 'H'));
  CHECK(f["rec"] == "1500" && f["keep"] == "1440", "1500 made, 1440 kept: %s", lastOf(as, 'H').c_str());
  phoneWrite("since 0");
  runUntil(mock_millis + 600 * 1000, as);
  std::vector<uint32_t> old_ones, new_ones;
  for (auto& line : as.of('M')) {
    const uint32_t s = (uint32_t)num(fields(line), "seq");
    (s <= 1500 ? old_ones : new_ones).push_back(s);
  }
  CHECK(!old_ones.empty() && old_ones.front() == 61, "resend starts at the oldest kept: %u",
        old_ones.empty() ? 0 : old_ones.front());
  CHECK(old_ones.size() == 1440, "all 1440 kept minutes resent: %zu", old_ones.size());
  bool ordered = true;
  for (size_t i = 1; i < old_ones.size(); i++) ordered = ordered && old_ones[i] == old_ones[i - 1] + 1;
  CHECK(ordered, "resent in order");
  CHECK(new_ones.size() >= 2 && new_ones[0] == 1501, "new minutes still go out during the resend: %zu",
        new_ones.size());
  printf("%s: %d checks, %d failed (24 h store, wrap-round)\n", failures ? "FAILED" : "PASSED", checks, failures);
  return failures ? 1 : 0;
}

// -------------------------------------------------------------------- gap
// Something blocks loop() for 3.5 minutes: no empty minutes are logged and
// the next minute starts when update() runs again.
static int scenarioGap() {
  start(5000);
  Assembler as;
  phoneConnect();
  runUntil(5000 + 90000, as);  // 1.5 minutes
  const uint32_t resume = mock_millis + 210000;
  mock_millis = resume;
  last_tx = last_step = resume - 97;
  runUntil(resume + 60000 + 500, as);
  auto m = as.of('M');
  CHECK(m.size() == 3, "3 minutes: before, the one the gap began in, after: %zu", m.size());
  if (m.size() == 3) {
    auto f1 = fields(m[1]), f2 = fields(m[2]);
    CHECK(num(f1, "seq") == 2 && num(f2, "seq") == 3, "no empty minutes in between");
    CHECK(num(f1, "n") < 400, "the gap minute has only the readings before the gap: %s", f1["n"].c_str());
    CHECK(fabs(num(f2, "up") * 1000 - resume) < 100, "the next minute starts at the resume: %s", m[2].c_str());
  }
  printf("%s: %d checks, %d failed (loop blocked)\n", failures ? "FAILED" : "PASSED", checks, failures);
  return failures ? 1 : 0;
}

// ------------------------------------------------------------ millis_wrap
// millis() wraps after 49.7 days: seconds and minutes carry on across it.
static int scenarioMillisWrap() {
  steps_on = false;
  start(0xFFFFFFFFu - 90000u);
  Assembler as;
  phoneConnect();
  runUntil(mock_millis + 3 * 60000 + 200, as);
  auto m = as.of('M');
  CHECK(m.size() == 3, "3 minutes across the wrap: %zu", m.size());
  CHECK(as.of('L').size() >= 179 && as.of('L').size() <= 181, "live lines across the wrap: %zu", as.of('L').size());
  for (auto& line : m) {
    auto f = fields(line);
    CHECK(sumOk(line) && num(f, "n") >= 615 && num(f, "n") <= 620, "%s", line.c_str());
  }
  printf("%s: %d checks, %d failed (millis wrap)\n", failures ? "FAILED" : "PASSED", checks, failures);
  return failures ? 1 : 0;
}

// ------------------------------------------------------------------ queue
// 20 commands at once: 8 are queued and answered, the rest dropped, no harm.
static int scenarioQueue() {
  start(5000);
  Assembler as;
  phoneConnect();
  for (int i = 0; i < 20; i++) phoneWrite(i == 3 ? "run 42" : "status");
  runUntil(mock_millis + 300, as);
  CHECK(as.of('H').size() == 8, "8 commands answered: %zu", as.of('H').size());
  CHECK(fields(lastOf(as, 'H'))["run"] == "42", "a queued command still acts: %s", lastOf(as, 'H').c_str());
  phoneWrite(std::string(200, 'x'));  // longer than a command: cut, answered, ignored
  runUntil(mock_millis + 300, as);
  CHECK(fields(lastOf(as, 'H'))["run"] == "42", "a long write changes nothing");
  printf("%s: %d checks, %d failed (command queue)\n", failures ? "FAILED" : "PASSED", checks, failures);
  return failures ? 1 : 0;
}

// --------------------------------------------------------------- coverage
// The fixed panel's INA219 stops answering 10 s into a minute: its 10 s mean
// must not stand for that minute. A flaky channel (about 73 % of readings
// answer) is kept. A flaky Arduino channel keeps V= and shows as ok.
static int scenarioCoverage() {
  flaky[0x42] = true;
  flaky[0x43] = true;
  start(5000);
  Assembler as;
  phoneConnect();
  dies_at[0x40] = 5000 + 2 * 60000 + 10000;  // 10 s into minute 3
  runUntil(5000 + 4 * 60000 + 200, as);
  auto m = as.of('M');
  CHECK(m.size() == 4, "4 minutes: %zu", m.size());
  if (m.size() == 4) {
    CHECK(fields(m[1]).count("fix"), "minute 2 has fix: %s", m[1].c_str());
    CHECK(!fields(m[2]).count("fix"), "minute 3 (10 s of fix) leaves fix out: %s", m[2].c_str());
    CHECK(!fields(m[3]).count("fix"), "minute 4 (no fix) leaves it out: %s", m[3].c_str());
  }
  int v_missing = 0, mot_missing = 0;
  for (auto& line : m) {
    v_missing += !fields(line).count("V");
    mot_missing += !fields(line).count("mot");
  }
  CHECK(v_missing == 0, "V= in every minute despite a flaky Arduino channel (%d without)", v_missing);
  CHECK(mot_missing == 0, "a flaky channel that answers most of the time is kept (%d without)", mot_missing);
  phoneWrite("status");
  runUntil(mock_millis + 150, as);
  auto f = fields(lastOf(as, 'H'));
  CHECK(f["ard"] == "ok" && f["mot"] == "ok" && f["fix"] == "missing", "status: %s", lastOf(as, 'H').c_str());
  printf("%s: %d checks, %d failed (channel coverage)\n", failures ? "FAILED" : "PASSED", checks, failures);
  return failures ? 1 : 0;
}

// ------------------------------------------------------------------- tick
// A run command handled on the very update that closes a minute: the full
// minute is still logged, under the old run.
static int scenarioTick() {
  start(5000);
  Assembler as;
  phoneConnect();
  runUntil(5000 + 2 * 60000 - 1, as);  // every update before minute 2 ends
  phoneWrite("run 5");                 // handled by the update that closes minute 2
  runUntil(5000 + 2 * 60000 + 200, as);
  auto f = fields(lastOf(as, 'M'));
  CHECK(num(f, "seq") == 2 && f["run"] == "0" && num(f, "n") >= 615, "minute 2 kept whole, run 0: %s",
        lastOf(as, 'M').c_str());
  runUntil(mock_millis + 60000, as);
  f = fields(lastOf(as, 'M'));
  CHECK(num(f, "seq") == 3 && f["run"] == "5", "minute 3 is run 5: %s", lastOf(as, 'M').c_str());
  printf("%s: %d checks, %d failed (command on a minute tick)\n", failures ? "FAILED" : "PASSED", checks, failures);
  return failures ? 1 : 0;
}

// ------------------------------------------------------------------ lossy
// A congested link loses every 13th notification, with 20-byte packets (a
// phone that does not agree bigger ones), so most lines are several
// notifications and a lost one damages a line. The receiver does what the
// page does: drops lines that fail the checksum or whose seq is not a number,
// keeps the first copy of each minute, and asks again with "since" the first
// missing minute. Every minute must come back, and none may be kept damaged.
// (An XOR checksum misses a lost piece 1 time in 256; with packets of 155
// bytes or more, which Chrome and Bluefy agree, a line is never split.)
static bool seqOf(const std::string& line, long* seq) {
  auto f = fields(line);
  if (!f.count("seq")) return false;
  char* end = nullptr;
  *seq = strtol(f["seq"].c_str(), &end, 10);
  return end && *end == '\0' && *seq > 0;
}
static int scenarioLossy() {
  start(5000);
  Assembler as;
  phoneConnect(23);
  mock_drop_every = 13;
  runUntil(5000 + 10 * 60000 + 200, as);
  std::map<long, std::string> kept;  // first copy of each minute, as the page keeps it
  int damaged = 0, passed_but_damaged = 0;
  auto collect = [&]() {
    for (auto& line : as.lines) {
      long seq;
      if (!sumOk(line)) { damaged++; continue; }
      if (line[0] != 'M') continue;
      if (!seqOf(line, &seq)) { passed_but_damaged++; continue; }  // the page drops these too
      if (!kept.count(seq)) kept[seq] = line;
    }
    as.clear();
  };
  collect();
  const int lost_first = 10 - (int)kept.size();
  CHECK(damaged > 0 && lost_first > 0, "the link lost pieces: %d damaged lines, %d minutes missing", damaged,
        lost_first);
  int rounds = 0;
  for (; rounds < 40; rounds++) {
    long missing = 0;
    for (long q = 1; q <= 10 && !missing; q++)
      if (!kept.count(q)) missing = q;
    if (!missing) break;
    phoneWrite("since " + std::to_string(missing - 1));
    runUntil(mock_millis + 5000, as);
    collect();
  }
  CHECK(kept.size() >= 10 && kept.count(1) && kept.count(10), "all 10 minutes back after %d requests (%d were missing)",
        rounds, lost_first);
  // Compare what was kept with clean copies (link repaired, ask for everything again).
  mock_drop_every = 0;
  as.clear();
  phoneWrite("since 0");
  runUntil(mock_millis + 5000, as);
  std::map<long, std::string> clean;
  for (auto& line : as.of('M')) {
    long seq;
    if (sumOk(line) && seqOf(line, &seq)) clean[seq] = line;
  }
  int wrong = 0;
  for (long q = 1; q <= 10; q++) wrong += kept[q] != clean[q];
  CHECK(wrong == 0, "no minute kept damaged: %d differ from the clean copy", wrong);
  printf("%s: %d checks, %d failed (lossy link: %d minutes lost, back after %d requests; %d damaged lines caught "
         "by the checksum, %d more by the seq check)\n",
         failures ? "FAILED" : "PASSED", checks, failures, lost_first, rounds, damaged, passed_but_damaged);
  return failures ? 1 : 0;
}

int main(int argc, char** argv) {
  const std::string s = argc > 1 ? argv[1] : "main";
  if (s == "main") return scenarioMain();
  if (s == "missing") return scenarioMissing();
  if (s == "wrap") return scenarioWrap();
  if (s == "gap") return scenarioGap();
  if (s == "millis_wrap") return scenarioMillisWrap();
  if (s == "queue") return scenarioQueue();
  if (s == "coverage") return scenarioCoverage();
  if (s == "tick") return scenarioTick();
  if (s == "lossy") return scenarioLossy();
  printf("unknown scenario %s\n", s.c_str());
  return 2;
}
