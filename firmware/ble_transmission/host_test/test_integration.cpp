// Whole-program host test: Chimdi's main.cpp (tracker_project/src, with the
// transmission lines added) runs setup() and then loop() on a simulated
// clock, with a sun that moves, photodiodes, the servo following it and
// current pulses on the servo branch whenever the servo steps. The phone
// side checks what arrives, and the test checks that Transmission reads the
// objects main.cpp owns and does not slow the other tasks down.
#include "power_monitor.h"
#include "servo_driver.h"
#include "solar_tracker.h"
#include "test_common.h"
#include "transmission.h"

// main.cpp's objects and functions
extern ServoDriver servodriver;
extern PowerMonitor powermonitor;
extern SolarTracker solartracker;
extern Transmission transmission;
void setup();
void loop();

// The sun moves from 50 to 130 degrees over 30 minutes; each photodiode
// (at 0, 60, 120, 180 degrees, as in solar_tracker.h) sees cos(angle off).
static uint32_t t_start = 0;
static long analog_reads = 0;
static double sunDeg() {
  const double minutes = (mock_millis - t_start) / 60000.0;
  return 50 + 80 * std::min(1.0, std::max(0.0, minutes / 30.0));
}
static int photodiode(uint8_t pin) {
  analog_reads++;
  const double at = 60.0 * (pin - A0);
  const double c = cos((sunDeg() - at) * M_PI / 180.0);
  return 100 + (int)(3000 * std::max(0.0, c));
}

int main() {
  mock_ina = inaWorld;
  mock_analog = photodiode;
  CHECK(mock_ina_objects == 4, "only PowerMonitor's four INA219 objects exist: %d", mock_ina_objects);

  setup();
  CHECK(Serial.out.find("[tx] H fw=ble2 boot=3F2A91C0") != std::string::npos &&
            Serial.out.find("trk=ok fix=ok ard=ok mot=ok") != std::string::npos,
        "setup() prints the status with all four sensors");
  const long delays_after_setup = mock_delay_calls;
  t_start = mock_millis;

  Assembler as;
  phoneConnect();
  phoneWrite("status");
  size_t writes_seen = 0;
  long loops = 0;
  int m_checked = 0, srv_mismatch = 0, sun_mismatch = 0;
  const uint32_t end = t_start + 30 * 60000 + 500;
  while ((int32_t)(end - mock_millis) > 0) {
    mock_millis++;
    loop();
    loops++;
    for (; writes_seen < mock_servo_writes.size(); writes_seen++) pulse_times.push_back(mock_servo_writes[writes_seen].first);
    const size_t before = as.lines.size();
    as.take();
    for (size_t i = before; i < as.lines.size(); i++) {
      if (as.lines[i][0] != 'M') continue;
      auto f = fields(as.lines[i]);
      m_checked++;
      srv_mismatch += num(f, "srv") != servodriver.getPosition();  // read in this same loop()
      sun_mismatch += num(f, "sun") != solartracker.sun_angle;
    }
  }

  auto m = as.of('M'), l = as.of('L'), h = as.of('H');
  CHECK(h.size() == 1 && fields(h[0])["trk"] == "ok", "status reply over Bluetooth: %zu", h.size());
  CHECK(m.size() == 30, "30 minute lines: %zu", m.size());
  CHECK(l.size() >= 1795 && l.size() <= 1801, "a live line every second: %zu", l.size());
  CHECK(as.max_piece > 100 && as.max_piece <= 182, "185-byte packets agreed: whole lines (%zu bytes max)", as.max_piece);
  int bad = 0;
  for (auto& line : as.lines) bad += !sumOk(line);
  CHECK(bad == 0, "%d lines with a bad checksum", bad);
  CHECK(srv_mismatch == 0 && sun_mismatch == 0 && m_checked == 30,
        "srv and sun are ServoDriver's and SolarTracker's values (%d srv, %d sun differ)", srv_mismatch, sun_mismatch);

  const uint8_t addr[4] = {0x41, 0x40, 0x43, 0x42};
  const char* key[4] = {"trk", "fix", "ard", "mot"};
  double worst[4] = {0, 0, 0, 0};
  int moved_minutes = 0, mov_wrong = 0;
  for (size_t i = 0; i < m.size(); i++) {
    auto f = fields(m[i]);
    const uint32_t from = (uint32_t)llround(num(f, "up") * 1000);
    // Minute 1 starts at transmission.begin(), before setup()'s delay(2000):
    // it has about 20 fewer readings and its means cover 58 s, so it is not
    // compared with the 60-second truth.
    CHECK(num(f, "n") >= (i == 0 ? 590 : 615) && num(f, "n") <= 620, "readings a minute: %s", f["n"].c_str());
    for (int c = 0; c < 4 && i > 0; c++) {
      const double want = trueMean(addr[c], from, 60000), got = num(f, key[c]);
      worst[c] = std::max(worst[c], fabs(got - want) / want);
    }
    // mov: 1 if the servo stepped well inside the minute, 0 if not near it at all
    bool inside = false, near = false;
    for (auto& w : mock_servo_writes) {
      if (w.first >= from + 200 && w.first < from + 59800) inside = true;
      if (w.first + 200 >= from && w.first < from + 60200) near = true;
    }
    moved_minutes += f["mov"] == "1";
    if ((inside && f["mov"] != "1") || (!near && f["mov"] != "0")) mov_wrong++;
  }
  CHECK(worst[0] < 0.005 && worst[1] < 0.005 && worst[2] < 0.005 && worst[3] < 0.06,
        "minute means vs the truth: trk %.3f%% fix %.3f%% ard %.3f%% mot %.2f%%", 100 * worst[0], 100 * worst[1],
        100 * worst[2], 100 * worst[3]);
  CHECK(mov_wrong == 0 && moved_minutes > 0, "mov follows the servo (%d wrong, %d minutes moved)", mov_wrong,
        moved_minutes);

  // The other tasks are not held up: nothing blocks in loop(), the tracking
  // task still runs every 100 ms (findAngle reads the photodiodes on 9 runs
  // in 10 and averages on the 10th: 36 analogRead calls a second) and the
  // servo still steps.
  CHECK(mock_delay_calls == delays_after_setup, "no delay() inside loop(): %ld", mock_delay_calls - delays_after_setup);
  const double reads_per_s = analog_reads / 1800.0;
  CHECK(reads_per_s > 35.9 && reads_per_s < 36.1, "tracking task on time: %.2f photodiode reads a second", reads_per_s);
  CHECK(mock_servo_writes.size() > 40, "servo kept moving with the sun: %zu writes", mock_servo_writes.size());
  CHECK(mock_ina_objects == 4, "still only four INA219 objects: %d", mock_ina_objects);
  const double reads_per_update = mock_ina_reads / (1800000.0 / 97.0);
  printf("minute means vs truth: trk %.3f%%  fix %.3f%%  ard %.3f%%  mot %.2f%%; %d of 30 minutes moved; "
         "%.1f INA219 register reads per update; servo at %d at the end\n",
         100 * worst[0], 100 * worst[1], 100 * worst[2], 100 * worst[3], moved_minutes, reads_per_update,
         servodriver.getPosition());
  printf("%s: %d checks, %d failed (whole program: setup() + loop())\n", failures ? "FAILED" : "PASSED", checks,
         failures);
  return failures ? 1 : 0;
}
