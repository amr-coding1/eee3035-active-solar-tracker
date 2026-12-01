# Bluetooth data link for the tracker: `transmission.h` / `transmission.cpp`

AM, 1 Dec 2026, written with AI (see [the AI log](../../docs/AI_LOG_ENTRY_2026-12-01.md)). Chimdi asked on 1 Dec: *"can it be done w Bluetooth instead of WiFi?"* and *"just write the .h and cpp files for transmission instead of rewriting the entire thing"*. This is that: two files for his PlatformIO project ([Chimdi-O/Sun-Tracking-Solar-Panel](https://github.com/Chimdi-O/Sun-Tracking-Solar-Panel)), nothing else in it changes, and no library is added.

## Add it

1. Copy [`transmission.h`](transmission.h) to `include/` and [`transmission.cpp`](transmission.cpp) to `src/`.
2. Add five lines to `main.cpp`:

```cpp
#include "transmission.h"
Transmission transmission;
Task<Transmission> transmit_task {97, 0, &transmission, &Transmission::update, 0};
// in setup():
transmission.begin();
// in loop(), after the servo task:
executeTask(transmit_task, sun_angle);
```

That's all. 97 ms rather than 100 so the power readings drift through the servo's 500 ms steps: each reading is a 0.5 ms snapshot, and readings locked to the servo would always catch it moving, or never. The servo branch's minute mean is then unbiased, with about 2–3 % noise.

**On the power bank** `setup()` waits at `while (!Serial)` until a serial monitor opens, so without the laptop it never starts. `while (!Serial && millis() < 10000) { delay(1); }` keeps the start-up output when the monitor is open and still starts alone.

Optional, for the panel angle on the dashboard: `int position() { return _current_position; }` in `ServoDriver`, and `transmission.setServo(servodriver.position());` in `loop()`.

## See it

- **Web page:** <https://amr-coding1.github.io/eee3035-active-solar-tracker/ble/> in Chrome or Edge (Android, Mac, Windows; on iPhone the free Bluefy browser). Press *Connect* and pick **G8-SolarTracker**. It shows the readings live, keeps every minute on the device, downloads a CSV, and forwards each minute to ThingSpeak channel 1, so the dashboard, the nightly MATLAB job and `analysis/py/report_results.py` work as before. Without the board: [demo](https://amr-coding1.github.io/eee3035-active-solar-tracker/ble/?demo=1).
- **Any BLE terminal app** (nRF Connect, Serial Bluetooth Terminal, Bluefruit Connect): it is a Nordic UART service, so the lines show up as text. Good for debugging without a laptop.

The Nano ESP32 has Bluetooth LE only, so the usual `BluetoothSerial.h` examples (Bluetooth Classic) do not compile on it. This is the LE equivalent.

## What it sends

```
H fw=ble1 boot=3F2A91C0 up=189.1 rec=3 keep=11520 run=0 p=A trk=ok fix=ok ard=ok mot=ok*47                          status
L up=189.2 trk=507.3 fix=439.3 ard=300.0 mot=50.0 use=350.0 V=5.000 sun=97 run=0 p=A rec=3*26                      every second
M boot=3F2A91C0 seq=4 up=180.1 n=619 trk=464.0 fix=431.8 ard=300.0 mot=150.2 use=450.2 V=5.000 sun=97 run=0 p=A*30  every minute
```

trk and fix are the tracked and fixed panels; ard and mot are the Arduino and servo branches; use = ard + mot, the tracker's own use. Powers are in mW (bus voltage × current, read about 10 times a second), averaged over the second (L) or the minute (M). `up` is the board's uptime in seconds (for M, when the minute started). `*30` is a checksum (XOR of the characters before it): a line that lost a piece on the way is dropped, and a dropped minute is fetched again. A sensor read fewer than 20 times in a minute is left out of that minute. The board keeps the minutes (8 days in PSRAM), so a phone that was away gets the missed ones when it reconnects (about 10 a second); nothing is lost while the board stays powered, except the part-minute when a run starts or ends. Minute lines also go to Serial.

Commands (from the page or a terminal app): `run <0-999>`, `panel A`, `panel B`, `since <seq>`, `status`. A run or panel change starts a fresh minute, so every minute belongs to one run. Run and panel live in RAM: if the board restarts mid-run, the page sends them again when it reconnects and says so.

Only one phone or laptop can be connected at a time (the board stops advertising while connected), so close a terminal app before connecting the page.

Sensor addresses are at the top of `transmission.cpp`, with the labels from `power_monitor.h`: 0x41 tracked, 0x40 fixed, 0x43 Arduino, 0x42 motor. Set one to 0 if it is not fitted.

## Checked (1 Dec, no board yet)

| Check | Result |
| --- | --- |
| Builds in Chimdi's project as it is on GitHub (77558f0) plus the five lines, espressif32 6.9.0 and 7.1.3 (Arduino-ESP32 2.0.17, Bluedroid) | OK, RAM 17.6 %, flash 31.1 % |
| Builds on espressif32 8.0.0 (core 3.3.12, NimBLE) and 9.0.0 (core 4.0.0, new BLE library); his Servo library does not build there, so these compile the two files alone | OK |
| Compiler warnings in `transmission.*` (`-Wall -Wextra`), every platform | None |
| PC tests of the real `transmission.cpp` against stand-ins for the core, the INA219 and both BLE APIs, AddressSanitizer + UBSan (`host_test/run_host_tests.sh`): minute means against the true means of a simulated 30 minutes with servo current pulses, live-line rate, checksums on every line, paced resend after a disconnect, run/panel changes, bad commands, a missing, a flaky and a rarely-answering sensor, 1-day ring wrap-round without PSRAM | About 1,800 checks per BLE API, 0 failed. Worst minute-mean error: 0.09 % panels, 2.4 % servo branch (pulse sampling) |
| Web page: 13 Node tests, incl. end to end (the firmware's own stream → page → ThingSpeak entries and CSV → the Python reference reads the same energies; `report_results.py --csv` reads the page's CSV), and a headless-Chrome run against a simulated board and a fake ThingSpeak (connect, missed minutes, run/panel, forwarding order, auto-reconnect, board restart mid-run, reversed sensor, HTTP 401, CSV, demo, no-Bluetooth browser) | Pass |
| Independent review by a separate AI agent (Claude Fable 5.2) that had not written the code | No high; 6 medium, 3 low-medium/low groups. Fixed: checksums on every line, a sensor read under 20 times counts as missing, a reversed sensor makes P_use unknown instead of 0, run/panel re-sent after a restart, paced resend, re-check of the channel after a clear or a failed upload, safe pruning, connect timeout, per-minute supply voltage, `strtol` for commands. Not changed: dropping the part-minute at a run change (correct under contract 6.2; the bench card says when to end a run) |
| Not covered without the board | The radio itself, the INA219 wiring and addresses, and the real current draw. Bench steps: [`docs/team/BENCH_CARD_BLE_2-3DEC.md`](../../docs/team/BENCH_CARD_BLE_2-3DEC.md) |

## Wi-Fi version

The 30 Nov Wi-Fi module ([`../integration_chimdi/`](../integration_chimdi/)) stays in the repository. It is the one to use if the tracker ever has to upload on its own with no phone or laptop nearby (outdoors, days at a time). For the bench and the demo, Bluetooth needs no hotspot, no password and no key on the board, and it should draw less power than keeping Wi-Fi connected; Thursday's runs measure that.
