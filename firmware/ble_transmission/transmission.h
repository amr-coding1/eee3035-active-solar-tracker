// transmission.h - sends the tracker's readings to a phone or laptop over
// Bluetooth LE. EEE3035 Group 8, data link (AM), 1 Dec 2026.
//
// Copy this file to include/ and transmission.cpp to src/. Nothing else in
// the project changes and no library is added: it uses the Adafruit INA219
// library already in platformio.ini and the BLE library built into the ESP32
// core. (The Nano ESP32 has Bluetooth LE only, so BluetoothSerial.h will not
// compile on it; this is the LE version of "Bluetooth serial".)
//
// Add to main.cpp:
//   #include "transmission.h"
//   Transmission transmission;
//   Task<Transmission> transmit_task {97, 0, &transmission, &Transmission::update, 0};
//   in setup():  transmission.begin();
//   in loop():   executeTask(transmit_task, sun_angle);
// 97 ms rather than 100 so the power readings drift through the servo's
// steps: each reading is a 0.5 ms snapshot, and readings locked to the
// servo's 500 ms would always see it moving, or never.
//
// What it does each time update() runs:
//   - reads the four INA219s (addresses at the top of transmission.cpp)
//   - once a second sends a live line, e.g.
//       L up=189.2 trk=507.3 fix=439.3 ard=300.0 mot=50.0 use=350.0 V=5.000 sun=97 run=0 p=A rec=3*26
//   - once a minute sends the minute averages, e.g.
//       M boot=3F2A91C0 seq=4 up=180.1 n=619 trk=464.0 fix=431.8 ard=300.0 mot=150.2 use=450.2 V=5.000 sun=97 run=0 p=A*30
//     and keeps them (8 days in PSRAM), so a phone that was away gets the
//     missed minutes when it reconnects. Minute lines also go to Serial.
//   trk/fix = tracked/fixed panel, ard/mot = Arduino/servo branch, use =
//   ard + mot (the tracker's own use), all in mW; V = supply volts;
//   up = seconds since power-on; *26 = checksum.
//
// To see it: the web page https://amr-coding1.github.io/eee3035-active-solar-tracker/ble/
// (Chrome or Edge on Android, Mac, Windows; on iPhone the free Bluefy
// browser) shows it live and forwards each minute to ThingSpeak. Any BLE
// terminal app also works, e.g. nRF Connect or "Serial Bluetooth Terminal":
// look for G8-SolarTracker; it is a Nordic UART service.
// Commands you can send from the page or the app: run <0-999>, panel A,
// panel B, since <seq> (resend minutes after seq), status.
//
// Running from the power bank: setup() waits at while (!Serial) until a
// serial monitor opens, so without the laptop it never gets here. Use
//   while (!Serial && millis() < 10000) { delay(1); }
// to keep the start-up output when the monitor is open and still start alone.
//
// Optional, for the panel angle on the dashboard: add to ServoDriver
//   int position() { return _current_position; }
// and in loop(): transmission.setServo(servodriver.position());
#pragma once

#include <Arduino.h>

class Transmission {
  public:
    Transmission();

    // Starts the power sensors and Bluetooth. Call once in setup().
    // Returns false if a power sensor did not answer (it still runs).
    bool begin(const char* name = "G8-SolarTracker");

    // One reading of everything; sends what is due. For the Task scheduler
    // (every 97 ms). sun_angle is your sun_angle. Returns 1 when a phone is
    // connected, else 0.
    int update(int sun_angle);

    // Optional: the servo position as your code has it (0-180).
    void setServo(int position);

    bool connected();
};
