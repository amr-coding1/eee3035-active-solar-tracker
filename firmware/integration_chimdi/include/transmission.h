// transmission.h - sends the tracker's data to ThingSpeak, so the phone
// dashboard and the nightly MATLAB job get it. Owner: AM (data link,
// App/Website). EEE3035 Group 8, Active Solar Tracker.
//
// Drop-in module for Chimdi's PlatformIO project (Sun-Tracking-Solar-Panel):
// it uses the same Task<T> scheduler and the INA219 library already in
// platformio.ini. See INTEGRATION.md for the lines to add to main.cpp.
//
// What it does
//   - about ten times a second (loop()): reads the INA219 power sensors
//     (tracked panel, fixed panel, the tracker's own use) and takes the panel
//     and sun angles last passed to setAngles(); fast enough to catch the
//     servo's current while it moves
//   - averages each UTC minute into one record (data contract v1.5, channel 1)
//   - keeps the records in PSRAM (8 days; 12 h in RAM if there is no PSRAM),
//     so a Wi-Fi outage loses nothing (a reboot does: there is no flash buffer)
//   - a background task on the other CPU core uploads the waiting records to
//     ThingSpeak over HTTPS every `upload_min` minutes (default 5) in one bulk
//     request; the control loop never waits for the network. Wi-Fi stays
//     connected by default (phone hotspots drop idle clients); `tx wifi keep
//     off` switches it off between uploads to save power
//   - serial commands at 115200 baud: type `tx help`
//
// Time comes from the internet (NTP) at the first connection; there is no
// clock module, so nothing is logged until the first connection succeeds.
// Wi-Fi: a 2.4 GHz phone hotspot (eduroam needs a university login, which
// the board must not store).
#pragma once

#include <Arduino.h>

class Transmission {
 public:
  Transmission();

  // Call in setup() after Serial.begin(): power sensors, settings from flash
  // (Wi-Fi, ThingSpeak key, angle calibration), starts the upload task.
  bool begin();

  // Call every loop() pass, after setAngles(): takes a reading about every
  // 97 ms (10 Hz, deliberately out of step with the servo's 500 ms steps) and
  // handles serial commands. Returns at once.
  void loop();

  // One reading of everything (loop() calls it; usable as a Task<> callback).
  int sample(int unused);

  // Call every loop() pass with the servo position and the sun angle exactly
  // as Chimdi's code has them (0-180 degrees), plus the four averaged sensor
  // readings (dark = no sun angle uploaded).
  void setAngles(int servo_deg, int sun_deg, const float readings[4]);

  // Handles `tx ...` serial commands (loop() calls it). Returns at once.
  void poll();

  // For other code / debugging.
  uint32_t waiting() const;  // records not yet on ThingSpeak
  bool timeValid() const;

 private:
  // Implementation in transmission.cpp (one instance only).
};
