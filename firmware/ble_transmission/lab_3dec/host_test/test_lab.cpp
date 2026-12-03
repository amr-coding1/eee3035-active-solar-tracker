// Whole-program host test of the lab build (3 Dec, single panel): the real
// tracker_lab/src/main.cpp runs setup() and loop() on a simulated clock.
// Checks the two modes (track / fixed), the commands from Bluetooth and from
// Serial, the line format (trk or fix, sen, m, use = ard + mot + sen), the
// servo limits and a missing sensor at power-on.
//   test_lab [main|nopanel|nosensing]
// "main" also writes e2e_lab_lines.txt: the lines the page's tests read.
#include <fstream>

#include "power_monitor.h"
#include "servo_driver.h"
#include "solar_tracker.h"
#include "test_common.h"
#include "transmission.h"

extern ServoDriver servodriver;
extern PowerMonitor powermonitor;
extern SolarTracker solartracker;
extern Transmission transmission;
void setup();
void loop();

// The lab's world: 0x43 panel, 0x42 servo, 0x41 sensing circuit, 0x40 Nano.
static double sun_deg = 90;
static std::map<uint8_t, bool> gone;
static InaWorld labWorld(uint8_t a, uint32_t ms) {
  if (gone[a]) return {false, false, 0, 0};
  switch (a) {
    case 0x43: return {true, true, 4.0f, (float)(100 + 0.5 * sun_deg)};  // panel
    case 0x42: return {true, true, 5.0f, (float)maOf(0x42, ms)};         // servo: 10 mA, 210 mA pulses
    case 0x41: return {true, true, 5.0f, 0.15f};                         // sensing: 0.75 mW
    case 0x40: return {true, true, 5.0f, 60.0f};                         // Nano: 300 mW
  }
  return {false, false, 0, 0};
}
static int photodiode(uint8_t pin) {
  const double at = 60.0 * (pin - A0);
  return 100 + (int)(3000 * std::max(0.0, cos((sun_deg - at) * M_PI / 180.0)));
}

static Assembler as;
static size_t writes_seen = 0;
static int servo_min = 999, servo_max = -999;
static void run(uint32_t ms) {
  const uint32_t end = mock_millis + ms;
  while ((int32_t)(end - mock_millis) > 0) {
    mock_millis++;
    loop();
    for (; writes_seen < mock_servo_writes.size(); writes_seen++) {
      pulse_times.push_back(mock_servo_writes[writes_seen].first);
      servo_min = std::min(servo_min, mock_servo_writes[writes_seen].second);
      servo_max = std::max(servo_max, mock_servo_writes[writes_seen].second);
    }
    as.take();
  }
}
static std::map<std::string, std::string> lastFields(char type) {
  auto v = as.of(type);
  return v.empty() ? std::map<std::string, std::string>() : fields(v.back());
}
static bool has(const std::map<std::string, std::string>& f, const char* k) { return f.count(k) > 0; }
static int finish(const char* what) {
  int bad = 0;
  for (auto& line : as.lines) bad += !sumOk(line);
  CHECK(bad == 0, "%d lines with a bad checksum", bad);
  printf("%s: %d checks, %d failed (%s)\n", failures ? "FAILED" : "PASSED", checks, failures, what);
  return failures ? 1 : 0;
}

// ------------------------------------------------------------------- main
static int scenarioMain() {
  setup();
  CHECK(Serial.out.find("[tx] H fw=ble3 boot=3F2A91C0") != std::string::npos, "setup() prints the status");
  CHECK(Serial.out.find(" m=T deg=83 trk=ok ard=ok mot=ok sen=ok") != std::string::npos, "mode track, four sensors ok");
  CHECK(Serial.out.find("where?") == std::string::npos, "no waiting when the panel sensor answers");
  const long delays_after_setup = mock_delay_calls;
  std::vector<std::string> kept;  // every line, for the page's tests

  // --- mode track (default): the servo follows the sun
  phoneConnect();
  phoneWrite("status");
  sun_deg = 60;
  run(125000);
  auto h = lastFields('H'), l = lastFields('L');
  CHECK(h["fw"] == "ble3" && h["m"] == "T" && h["trk"] == "ok" && !has(h, "fix") && h["sen"] == "ok", "status in track");
  CHECK(has(l, "trk") && !has(l, "fix") && l["m"] == "T", "live line: trk, no fix, m=T");
  CHECK(fabs(num(l, "trk") - 4.0 * 130) < 1, "trk is the panel (0x43): %s", l["trk"].c_str());
  CHECK(fabs(num(l, "ima") - 130) < 0.06, "ima is the panel's current, mA: %s", l["ima"].c_str());
  CHECK(fabs(num(l, "ard") - 300) < 0.2 && fabs(num(l, "sen") - 0.75) < 0.06 && fabs(num(l, "mot") - 50) < 0.2,
        "ard (0x40) %s, sen (0x41) %s, mot (0x42) %s", l["ard"].c_str(), l["sen"].c_str(), l["mot"].c_str());
  CHECK(fabs(num(l, "use") - (num(l, "ard") + num(l, "mot") + num(l, "sen"))) < 0.11, "use = ard + mot + sen: %s", l["use"].c_str());
  CHECK(fabs(num(l, "V") - 5.0) < 0.001, "V is the Nano's supply");
  CHECK(abs(servodriver.getPosition() - solartracker.sun_angle) <= 1 && abs(solartracker.sun_angle - 60) <= 8,
        "servo follows the sun: srv %d, sun %d", servodriver.getPosition(), solartracker.sun_angle);
  auto m = as.of('M');
  CHECK(m.size() == 2, "two minute lines: %zu", m.size());
  if (!m.empty()) {
    auto f = fields(m.back());
    CHECK(f["m"] == "T" && has(f, "trk") && !has(f, "fix") && has(f, "sen") && has(f, "use") && f["mov"] == "0",
          "minute line in track: %s", m.back().c_str());
    CHECK(fabs(num(f, "ima") - 130) < 0.06 && fabs(num(f, "trk") - 4.0 * num(f, "ima")) < 0.3, "minute: ima %s mA, trk = 4 V x ima", f["ima"].c_str());
  }

  // --- mode fixed 90 from the phone: the servo goes to 90 and stays there
  phoneWrite("run 104");
  phoneWrite("mode fixed 90");
  run(200);
  h = lastFields('H');
  CHECK(h["m"] == "F" && h["deg"] == "90" && h["fix"] == "ok" && !has(h, "trk") && h["run"] == "104", "status in fixed");
  run(5000);
  CHECK(servodriver.getPosition() == 90, "servo went to 90: %d", servodriver.getPosition());
  sun_deg = 130;  // the lamp moves: the tracker sees it, the servo does not follow
  const size_t writes_before = mock_servo_writes.size();
  as.clear();
  run(130000);
  CHECK(solartracker.sun_angle > 120, "the tracker still finds the sun: %d", solartracker.sun_angle);
  CHECK(servodriver.getPosition() == 90 && mock_servo_writes.size() == writes_before, "servo held at 90 in mode fixed");
  l = lastFields('L');
  CHECK(has(l, "fix") && !has(l, "trk") && l["m"] == "F" && l["srv"] == "90" && l["run"] == "104", "live line in fixed");
  CHECK(fabs(num(l, "mot") - 50) < 0.2, "servo standby power in mot: %s", l["mot"].c_str());
  m = as.of('M');
  CHECK(m.size() == 2, "two minute lines in fixed: %zu", m.size());
  for (auto& line : m) {
    auto f = fields(line);
    CHECK(f["m"] == "F" && has(f, "fix") && !has(f, "trk") && f["run"] == "104", "minute line in fixed: %s", line.c_str());
    CHECK(has(f, "ima") && fabs(num(f, "fix") - 4.0 * num(f, "ima")) < 0.3, "ima in mode fixed too: %s", f["ima"].c_str());
  }
  CHECK(!m.empty() && fields(m.back())["mov"] == "0", "mov=0 once it holds");

  // --- back to track: a fresh minute, so no minute mixes the two modes
  phoneWrite("run 204");
  phoneWrite("mode track");
  as.clear();
  run(70000);
  h = lastFields('H');
  CHECK(h["m"] == "T" && h["deg"] == "90" && h["trk"] == "ok" && !has(h, "fix"), "status back in track (the angle is remembered)");
  m = as.of('M');
  CHECK(m.size() == 1 && fields(m[0])["m"] == "T" && fields(m[0])["run"] == "204" && fields(m[0])["mov"] == "1" &&
            has(fields(m[0]), "trk") && !has(fields(m[0]), "fix"),
        "first minute after the change is all track: %zu", m.size());
  CHECK(abs(servodriver.getPosition() - solartracker.sun_angle) <= 1, "servo follows again: %d", servodriver.getPosition());

  // --- limits: the angle is kept inside Chimdi's servo range
  phoneWrite("mode fixed 200");
  run(200);
  CHECK(lastFields('H')["deg"] == String(SERVO_MAX).c_str(), "200 becomes %d: %s", SERVO_MAX, lastFields('H')["deg"].c_str());
  phoneWrite("mode fixed 5");
  run(200);
  CHECK(lastFields('H')["deg"] == String(SERVO_MIN).c_str(), "5 becomes %d", SERVO_MIN);
  run(20000);
  CHECK(servodriver.getPosition() == SERVO_MIN, "servo at the lower limit: %d", servodriver.getPosition());

  // --- commands that are not understood change nothing
  const char* bad[] = {"mode", "mode fixed abc", "mode fixed 1234", "mode fixed -5", "mode fixed 9 0", "mode tracking",
                       "mode fixed 90.5", "modefixed 90", "mode  fixed 90"};
  for (const char* c : bad) {
    phoneWrite(c);
    run(200);
    h = lastFields('H');
    CHECK(h["m"] == "F" && h["deg"] == String(SERVO_MIN).c_str(), "'%s' ignored", c);
  }

  // --- "mode fixed" alone holds the servo where it is now
  phoneWrite("mode track");
  sun_deg = 75;
  run(30000);
  const int here = servodriver.getPosition();
  phoneWrite("mode fixed");
  sun_deg = 110;
  run(10000);
  h = lastFields('H');
  CHECK(h["m"] == "F" && atoi(h["deg"].c_str()) == here && servodriver.getPosition() == here, "held at %d: deg %s", here, h["deg"].c_str());

  // --- the same commands typed in the Serial monitor (with Chimdi's prints around them)
  Serial.out.clear();
  Serial.in = "mode tr";
  run(300);
  CHECK(lastFields('H')["m"] == "F", "half a line does nothing yet");
  Serial.in = "ack\r\n";
  run(300);
  CHECK(lastFields('H')["m"] == "T", "Serial: mode track");
  CHECK(Serial.out.find("[tx] H fw=ble3") != std::string::npos && Serial.out.find(" m=T ") != std::string::npos, "the reply is printed on Serial");
  Serial.in = "MODE FIXED 100\n";
  run(300);
  CHECK(lastFields('H')["m"] == "F" && lastFields('H')["deg"] == "100", "Serial: mode fixed 100 (capitals are fine)");
  Serial.in = "run 900\nmode fixed 83\n";
  run(300);
  CHECK(lastFields('H')["run"] == "900" && lastFields('H')["deg"] == "83", "two Serial commands at once");
  Serial.in = std::string(200, 'x') + "\nmode track\n";
  run(300);
  CHECK(lastFields('H')["m"] == "T", "a line that is too long is dropped; the next one works");
  phoneDisconnect();
  Serial.out.clear();
  Serial.in = "mode fixed 83\n";
  run(300);
  CHECK(Serial.out.find(" m=F deg=83 fix=ok") != std::string::npos, "Serial commands work with no phone connected");
  phoneConnect();

  // --- an extreme sun: the servo is never asked to leave its range
  Serial.in = "mode track\n";
  mock_analog = [](uint8_t pin) { return pin == A0 ? 3000 : 0; };  // sun at 0 degrees
  run(30000);
  CHECK(servodriver.getPosition() == SERVO_MIN, "sun at 0: servo stops at %d: %d", SERVO_MIN, servodriver.getPosition());
  mock_analog = [](uint8_t pin) { return pin == A3 ? 3000 : 0; };  // sun at 180 degrees
  run(30000);
  CHECK(servodriver.getPosition() == SERVO_MAX, "sun at 180: servo stops at %d: %d", SERVO_MAX, servodriver.getPosition());
  CHECK(servo_min >= SERVO_MIN && servo_max <= SERVO_MAX, "every servo.write() within %d..%d: %d..%d", SERVO_MIN, SERVO_MAX, servo_min, servo_max);
  mock_analog = photodiode;

  // --- the phone was away: the kept minutes come back with their mode
  as.clear();
  phoneWrite("since 0");
  run(8000);
  int track = 0, fixed = 0, both = 0;
  for (auto& line : as.of('M')) {
    auto f = fields(line);
    track += f["m"] == "T" && has(f, "trk") && !has(f, "fix");
    fixed += f["m"] == "F" && has(f, "fix") && !has(f, "trk");
    both += has(f, "trk") == has(f, "fix");
  }
  CHECK(track >= 3 && fixed >= 2 && both == 0, "resent minutes: %d track, %d fixed, %d wrong", track, fixed, both);
  size_t longest = 0;
  for (auto& line : as.lines) longest = std::max(longest, line.size());
  CHECK(as.max_piece <= 182 && longest + 1 <= 182, "whole lines in one 185-byte packet (longest %zu)", longest);
  CHECK(mock_delay_calls == delays_after_setup, "no delay() inside loop()");
  CHECK(mock_ina_objects == 4, "only PowerMonitor's four INA219 objects: %d", mock_ina_objects);

  std::ofstream out("e2e_lab_lines.txt");
  for (auto& line : as.of('H')) out << line << "\n";
  for (auto& line : as.of('M')) out << line << "\n";
  for (auto& line : as.of('L')) out << line << "\n";
  return finish("whole program: modes, commands, limits");
}

// ---------------------------------------------- a sensor missing at power-on
static int scenarioMissing(uint8_t address) {
  gone[address] = true;
  const uint32_t t0 = mock_millis;
  setup();
  const uint32_t took = mock_millis - t0;
  // setup() without the wait: 10 x 300 ms (tracker) + 2000 ms
  if (address == 0x43) {
    CHECK(took >= 9900 && took <= 10300, "the panel sensor is waited for 5 s, not for ever: setup took %u ms", took);
    CHECK(Serial.out.find("where?") != std::string::npos, "Chimdi's 'where?' is still printed");
    CHECK(Serial.out.find(" trk=missing ard=ok mot=ok sen=ok") != std::string::npos, "status: panel missing, the others ok");
  } else {
    CHECK(took <= 5300, "no waiting: %u ms", took);
    CHECK(Serial.out.find(" trk=ok ard=ok mot=ok sen=missing") != std::string::npos, "status: sensing missing");
  }
  phoneConnect();
  run(62000);
  auto l = lastFields('L');
  auto m = as.of('M');
  CHECK(m.size() == 1, "the minute is still logged: %zu", m.size());
  auto f = m.empty() ? std::map<std::string, std::string>() : fields(m[0]);
  if (address == 0x43) {
    CHECK(!has(l, "ima") && !has(f, "ima"), "no panel sensor: no ima");
    CHECK(!has(l, "trk") && !has(l, "fix") && has(l, "ard") && has(l, "mot") && has(l, "sen") && has(l, "use"), "no panel value; the rest is there");
    CHECK(!has(f, "trk") && !has(f, "fix") && has(f, "use"), "minute: no panel value");
  } else {
    CHECK(has(l, "trk") && has(l, "ard") && has(l, "mot") && !has(l, "sen") && !has(l, "use"), "no sen, so no use (unknown, not a smaller number)");
    CHECK(has(f, "trk") && !has(f, "sen") && !has(f, "use"), "minute: no sen, no use");
  }
  return finish(address == 0x43 ? "panel sensor missing at power-on" : "sensing sensor missing at power-on");
}

int main(int argc, char** argv) {
  const std::string s = argc > 1 ? argv[1] : "main";
  mock_ina = labWorld;
  mock_analog = photodiode;
  if (s == "main") return scenarioMain();
  if (s == "nopanel") return scenarioMissing(0x43);
  if (s == "nosensing") return scenarioMissing(0x41);
  return 2;
}
