# Bluetooth data link: `transmission.h` / `transmission.cpp` (+ `ble_uart.h` / `ble_uart.cpp`)

AM, rewritten 1 Dec 2026 (evening) after Chimdi's review, written with AI (see [the AI log](../../docs/AI_LOG_ENTRY_2026-12-01b.md)). The morning version is in the git history.

## What Chimdi asked for, and what changed

| Chimdi's point | Now |
| --- | --- |
| "the transmission class creates a new instance of the ina when there is already one in the main code" | Transmission has **no INA219**. It reads the four sensors through main.cpp's `PowerMonitor`, with one new method, `PowerMonitor::getReading(channel, reading)`, which fills his existing `Reading` struct. |
| "many variables and functions are just hanging around free" | **None.** Every variable and function is a member of a class. The host test checks this from the compiled code: the 1 Dec file had 51 file-scope variables and functions; these files have 0. |
| "references to all the other objects so it can easily read their data in ::update()" | `Transmission transmission(powermonitor, solartracker, servodriver);` In `update()` it reads `powermonitor.getReading()`, `solartracker.sun_angle` and `servodriver.getPosition()` (one new one-line getter). |
| "after begin is called update can be put into a task structure and scheduled like all of the other objects" | `transmission.begin();` in `setup()`, then `Task<Transmission> transmit_task {97,0, &transmission, &Transmission::update,0};` and `executeTask(transmit_task,0);` like the others. `update()` never blocks: it reads, sends what is due, and returns. |
| "as straightforward as possible" | One job per class. `transmission.cpp` went from 428 to 244 lines, with no `#if` in it. The Bluetooth library code is in its own small class, for the one core your project builds on (Arduino-ESP32 2.x). Dropped: the code paths for the 3.x and 4.x cores (your Servo library doesn't build there anyway) and the PSRAM allocation (24 h are kept in an ordinary array). |
| "two files, but more if that simplifies it" | Four: `transmission.*` (what to send) and `ble_uart.*` (how: the Bluetooth link). Keeping the Bluetooth library's callbacks out of `transmission.cpp` makes it plain logic. |

The classes:

| Class | Concept | File |
| --- | --- | --- |
| `Transmission` | Reads the other objects, makes the lines, keeps the timing, answers commands | transmission.* |
| `PowerAverage` | Mean power of each channel over a second or a minute | transmission.* |
| `MinuteStore` | The last 24 h of minute records, so a phone that was away can catch up | transmission.* |
| `BleUart` | "Bluetooth serial": a Nordic UART service; send text, read commands | ble_uart.* |

## Add it to the project

1. Copy `transmission.h` and `ble_uart.h` to `include/`, and `transmission.cpp` and `ble_uart.cpp` to `src/`.
2. Make the small changes to the existing files. They are all in [`changes_to_chimdi_files.patch`](changes_to_chimdi_files.patch) (`git apply` it in the project folder, or copy them by hand):
   - `power_monitor.h`: `enum PowerChannel { CH_ARDUINO, CH_MOTOR, CH_TRACKED, CH_FIXED, CH_COUNT };` (the order of `_sensors[]`), `bool getReading(int channel, Reading &reading);` and `bool _found[4]`.
   - `power_monitor.cpp`: `getReading()` (P = bus voltage × current), and a `begin()` that starts **all four** sensors. The old `else if` chain never started `_sensors[3]` (0x40, the fixed panel) and skipped 1 and 2 when 0 failed.
   - `servo_driver.h`: `int getPosition() { return _current_position; }`.
   - `main.cpp` (8 lines):
     ```cpp
     #include "transmission.h"
     PowerMonitor powermonitor;                                     // uncommented
     Transmission transmission(powermonitor, solartracker, servodriver);
     Task<Transmission> transmit_task {97,0, &transmission, &Transmission::update,0};
     // setup():  powermonitor.begin();  (uncommented)  then  transmission.begin();
     // loop():   executeTask(transmit_task,0);
     ```
     plus `while (!Serial && millis() < 10000)` instead of `while (!Serial)`, or the tracker never starts on the power bank.
   - `platformio.ini`: `platform = espressif32@6.9.0`. Unpinned, a fresh install takes 9.0.0, where the Servo library and the BLE library both fail.

97 ms rather than 100: the readings then drift through the servo's 500 ms steps instead of always landing at the same point of one. (`executeTask()` prints its argument, so the new task adds a `0` to Serial about 10 times a second; remove that `Serial.print(argument)` if it gets in the way.)

[`tracker_project/`](tracker_project/) is the whole project with all of this done: Chimdi's code as on GitHub on 27 Nov (77558f0) plus these changes. It builds as it is. When Chimdi pushes his newer code, use his and make the same changes.

Sensor addresses: still only in `power_monitor.h`. 0x43 Arduino, 0x42 motor (servo), 0x41 "Tracking System" (the panel on the tracker), 0x40 "Solar Panel" (the fixed panel).

## See it

- **Web page:** <https://amr-coding1.github.io/eee3035-active-solar-tracker/ble/> in Chrome or Edge (Android, Mac, Windows; on iPhone the free Bluefy browser). Press *Connect* and pick **G8-SolarTracker**. It shows the readings live, keeps every minute, downloads a CSV and forwards each minute to ThingSpeak channel 1, so the dashboard, the nightly MATLAB job and `analysis/py/report_results.py` work as before. Without the board: [demo](https://amr-coding1.github.io/eee3035-active-solar-tracker/ble/?demo=1).
- **Any BLE terminal app** (nRF Connect, Serial Bluetooth Terminal): the lines show up as text, which is handy for debugging without a laptop. Close it before connecting the page, because only one device can be connected at a time.

## What it sends

```
H fw=ble2 boot=3F2A91C0 up=186.8 rec=3 keep=1440 run=0 p=A trk=ok fix=ok ard=ok mot=ok*74                    reply to every command
L up=187.1 trk=515.2 fix=443.3 ard=300.0 mot=140.9 use=440.9 V=5.000 sun=97 srv=97 run=0 p=A rec=3*..          every second
M boot=3F2A91C0 seq=4 up=185.0 n=618 trk=.. fix=.. ard=.. mot=.. use=.. V=5.000 sun=97 srv=97 mov=0 run=0 p=A*..   every minute
```

- **Fields:**
  - trk and fix are the tracked and fixed panels; ard and mot are the Arduino and servo branches; use = ard + mot (the tracker's own use). All are in mW, averaged over the second (L) or the minute (M) from a reading every 97 ms.
  - V is the supply voltage on the Arduino channel. sun is `solartracker.sun_angle` and srv is `servodriver.getPosition()`. mov=1 if the servo moved during that minute.
  - `*74` is a checksum (the XOR of the characters before it).
- **Missing values:** a channel that answered in fewer than half of a minute's readings is left out of that minute (its mean would stand for time it didn't cover), and so is `use` if ard or mot is out. The status line calls a sensor `missing` after 10 failed readings in a row (1 s).
- **Packets:** the board offers 185-byte packets, which Chrome, Edge and Bluefy accept, so each line goes out in one notification. With a phone that keeps 20-byte packets, lines go in pieces. A line that loses a piece fails the checksum and is dropped, and the page asks for the minute again.
- **Minute store and Serial:** the board keeps the last 24 h of minutes. A phone that was away gets the missed ones when it reconnects (`since`, about 3 a second). Minute lines also go to Serial as `[tx] M ...`.
- **Commands:** `run <0-999>`, `panel A`, `panel B`, `since <seq>`, `status`. A run or panel change starts a fresh minute, so every minute belongs to one run.
- **Same format as the morning version.** Only `fw=ble2` and `keep=1440` changed, and srv/mov are always there now, so the page needs no change.

## Checked (1 Dec evening, no board yet)

| Check | Result |
| --- | --- |
| `tracker_project/` builds on espressif32 **6.9.0** and **7.1.3** (Arduino-ESP32 2.0.17, the core Chimdi's project builds on) | OK; RAM 35.1 % (115 KB, including the 57.6 KB 24-hour store), flash 31.3 % |
| Compiler warnings (`-Wall -Wextra`) in the new files and the changed ones | None. Chimdi's `solar_tracker.cpp` has 3 old unused-variable warnings |
| `changes_to_chimdi_files.patch` against his untouched 77558f0 | `git apply --check` clean; the result is byte-identical to `tracker_project/` |
| Structure, from the compiled objects (`host_test/run_host_tests.sh`) | No `Adafruit_INA219` in the transmission files. Every symbol is a member of `Transmission`, `PowerAverage`, `MinuteStore` or `BleUart`. Only PowerMonitor's 4 INA219 objects exist at run time |
| Whole program on the PC: Chimdi's `main.cpp` `setup()` + `loop()` for 30 simulated minutes. The sun moves, the photodiodes follow it, the servo follows the tracker and the servo branch draws current pulses when it steps (AddressSanitizer + UBSan, C++11; 44 checks) | 30 minute lines, about 1,800 live lines, all checksums OK, whole lines in one notification. srv/sun equal ServoDriver/SolarTracker. Minute means within 0.03 % of the truth for the panels and 3.2 % for the pulsed servo branch. No `delay()` in `loop()`, and the tracking task stays on time |
| Scenarios (`test_transmission.cpp`, 333 checks) | Status and resend after connecting; 30 minutes; run/panel changes; 14 bad commands ignored; disconnect and catch up; 20- and 185-byte packets; servo moves; missing, flaky, rarely-answering and dying sensors; a run command on the update that closes a minute; 24 h store wrap-round; loop blocked for 3.5 min; millis() wrap at 49.7 days; 20 commands at once. A lossy link drops every 13th 20-byte packet: 317 damaged lines caught by the checksum and 1 more by the seq check. All 10 minutes come back and none is kept damaged |
| The Bluetooth task and `loop()` at once (ThreadSanitizer) | No data race. A planted one (a plain `bool` for "connected") is caught |
| The web page's own tests on the new firmware's output (`node --test ble/tests/*.test.mjs`, including firmware stream → page → ThingSpeak entries and CSV → the Python reference) | 13/13 pass |
| Independent review by a separate AI agent (Claude Fable 5.2) that had not written the code | No high. 3 medium, all fixed: a channel that died early in a minute stood for the whole minute, so it now needs half the readings; lines went out in 20-byte bursts, so 185-byte packets are now agreed and a lossy-link test was added; the README and the patch disagreed on `platformio.ini`. Lows fixed: the boot id is drawn after the radio starts; a minute closes before commands are read; V and sensor status survive a single failed read; resend bookkeeping simplified; the code paths for other cores removed; ThreadSanitizer and target-build steps added to the tests |
| Not covered without the board | The radio itself, the INA219 wiring and addresses, real currents. Bench steps: [`docs/team/BENCH_CARD_BLE_2-3DEC.md`](../../docs/team/BENCH_CARD_BLE_2-3DEC.md) |

## Wi-Fi version

The 30 Nov Wi-Fi module ([`../integration_chimdi/`](../integration_chimdi/)) stays in the repository as the option for an unattended outdoor run with no phone nearby. It has not been restructured like this one.
