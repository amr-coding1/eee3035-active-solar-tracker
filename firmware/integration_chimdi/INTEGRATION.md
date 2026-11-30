# Data link for Chimdi's tracker firmware (`transmission.h` / `transmission.cpp`)

AM, 30 Nov 2026 (written with AI; see docs/AI_LOG_ENTRY_2026-11-30.md). For the group's firmware in [Chimdi-O/Sun-Tracking-Solar-Panel](https://github.com/Chimdi-O/Sun-Tracking-Solar-Panel) (PlatformIO, folder `Sun Tracking Solar Panel/Sun-Tracking-Solar-Panel`, commit `77558f0` "almost done"). Chimdi's code tracks the light but has no transmission yet ("apart from transmission the code is 90 % done", 26 Nov). This adds it without changing how his code works.

## What it does

- Reads the INA219 power sensors about ten times a second: tracked panel, fixed panel, the tracker's own use (P_use). The 97 ms interval is deliberately out of step with the servo's 500 ms moves, so the move current is sampled too. A 1 Hz read taken just after each `servo.write()` would see only the holding current and make the net gain look better than it is.
- Averages each UTC minute into one record in the format the dashboard and the nightly MATLAB job already read (data contract v1.5, channel 1). The [phone dashboard](https://amr-coding1.github.io/eee3035-active-solar-tracker/dashboard/) then shows the real tracker with no other change. A minute is logged only if its samples cover at least 30 s, because the analysis counts every entry as a full minute.
- Keeps the records in the Nano ESP32's PSRAM: 8 days, so a week of Wi-Fi outage loses nothing (requirement F7). Without PSRAM it falls back to 12 h in RAM. A reboot or power cut does lose unsent records, because there is no flash buffer.
- Uploads from a separate task on the other CPU core: one HTTPS bulk request to ThingSpeak every 5 minutes (configurable), with backoff on failure. The servo and sensing loop never waits for the network.
- Keeps Wi-Fi connected by default, because phone hotspots stop advertising soon after their last client leaves. `tx wifi keep off` turns the radio off between uploads, which saves power. Measuring P_use both ways (bench step D9) is a result in itself.
- Gets the time from the internet (NTP) and re-syncs at each upload. There is no clock module, so logging starts once the first connection succeeds. That first record carries fault code 4 once per boot. The contract asks for e=4 on every sample when no clock is fitted, but that would hide every other code, so this build flags it once and starts logging only with valid NTP time.

## What changes in Chimdi's project (all marked `[AM]`)

| File | Change |
| --- | --- |
| `include/transmission.h`, `include/transmission_format.h`, `src/transmission.cpp` | New (the data link) |
| `src/main.cpp` (11 lines added, 1 changed) | `#include "transmission.h"`, one `Transmission` object, `transmission.begin()` in `setup()`, two lines in `loop()` |
| `src/main.cpp` | The `while (!Serial)` wait now gives up after 10 s, so an open monitor still gets all the start-up output (Chimdi's reason for the wait). **Without a limit the tracker never starts on a power bank** (no laptop), which rules out outdoor runs, 24 h runs and the demo |
| `include/servo_driver.h` (1 line) | A `position()` getter, so the data link can log the panel angle |
| `platformio.ini` (1 line, second commit) | Pins `espressif32@6.9.0`: a fresh install of 8.0.0 cannot build the Servo library (see the review) |
| `include/secrets.example.h`, `.gitignore` | Template for the hotspot and key; `secrets.h` is never committed |

The two lines in `loop()`, after the servo task:

```cpp
transmission.setAngles(servodriver.position(), sun_angle, solartracker.average_readings);
transmission.loop();   // reads the power sensors ~10x a second; serial commands: type "tx help"
```

**How to get the code into Chimdi's repo.** The branch `am/transmission` exists only on AM's machine; the same code is here as three files and four patches in [`patches/`](patches/). The patches make every change in the table above in one go (checked on a fresh clone of 77558f0, his latest commit). From the root folder of his repo, with nothing uncommitted:

```
git clone https://github.com/amr-coding1/eee3035-active-solar-tracker /tmp/am
git checkout -b am/transmission
git am /tmp/am/firmware/integration_chimdi/patches/*.patch
```

On Windows, run it in Git Bash. Or copy `include/transmission.h`, `include/transmission_format.h` and `src/transmission.cpp` into his project and make the edits in the table by hand. No secrets file is needed: the Wi-Fi and the ThingSpeak key are typed at the serial monitor (`tx wifi`, `tx keys`) and kept on the board.

Patch 0004 (30 Nov, after Chimdi's reply) lengthens the serial wait from 2 s to 10 s. Patch 0003 (30 Nov, evening) adds upload counters since boot to `tx status` (`uploads since boot: N ok (M records), F failed`), so the report can quote the uploads even though the board prints nothing while the USB is unplugged; it builds without warnings on espressif32 6.9.0 and 8.0.0.

**Sensor map.** The default follows the labels in Chimdi's `power_monitor.h`: 0x41 "Tracking System" = tracked panel, 0x40 "Solar Panel" = fixed panel, 0x42 "Motor" + 0x43 "Arduino" = the tracker's two supply branches, so P_use is their sum. The Notion block diagram instead puts one channel before the split. **Confirm it with Chimdi at the bench** (step D3); until `tx ina map` has been run once, `tx status` says the map is not confirmed.

## Checked so far (30 Nov, no board yet)

| Check | Result |
| --- | --- |
| Builds for `arduino_nano_esp32` from the branch exactly as committed (espressif32 6.9.0, Arduino-ESP32 2.0.17) | OK, RAM 18.0 %, flash 30.6 % |
| Builds on the current espressif32 8.0.0 (Arduino-ESP32 3.3.12), with ESP32Servo in place of the Servo library | OK, RAM 25.2 %, flash 35.5 % |
| Compiler warnings (`-Wall -Wextra`) in `transmission.*` and `main.cpp` | None on either platform |
| PC unit tests of `transmission_format.h`: record format, numbers, angles, status, bulk JSON, minute averaging (incl. clock steps, short minutes, 10 Hz), the record queue (wrap-round, overflow, removal by seq during an upload), fault-code priority (`host_test/run_host_tests.sh`, AddressSanitizer + UBSan) | 176 checks in 12 groups, 0 failed |
| End to end without a board (`host_test/run_e2e.sh`): the board's own record code → mock ThingSpeak → the Python reference that the dashboard and MATLAB must match. Expected energies are summed straight from the 1 Hz input, independently of the averaging | PASS: 120 minutes stored (HTTP 202), completeness 100 %, energies within 0.02 % (1-dp rounding), MOV/TRK parsed |
| Independent review by a separate AI agent (no high, 7 medium, 21 low findings) | Medium M1, M2, M4, M6, M7 fixed. M3 (sensor map) flagged above. M5 handled by keeping Wi-Fi on by default. Most lows fixed |
| Not covered by any automated test | The Wi-Fi/TLS/upload state machine and the INA219 reads (`transmission.cpp`). They need the board: steps D1–D9 |

The HTTPS certificate is verified, never skipped. `api.thingspeak.com` is signed by DigiCert ("DigiCert Global G2 TLS RSA SHA256 2020 CA1"), so the code carries DigiCert Global Root G2 (valid to 2038), plus ISRG Root X1 as a spare. Both were copied from the Mozilla root store and checked byte for byte.

## Bench steps (Thu 3 Dec lab, about 20 min)

| # | Do | Expect |
| --- | --- | --- |
| D1 | Flash, open the serial monitor at 115200 | `[tx] record buffer: 11520 minutes (PSRAM, 8 days)` and `[tx] INA219 tracked 0x41 ok, ...` (or MISSING) |
| D2 | `tx wifi "<phone hotspot name>" <password>` (2.4 GHz hotspot, not eduroam), then AM types `tx keys 3578277 <write key>` | `[tx] time from NTP: ...; logging starts now`. The key is stored on the board and never printed |
| D3 | `tx ina` lists every INA219 with its role. Cover the tracked panel, then make the servo move | The tracked line drops; the motor line jumps when the servo moves. Then set the map, even if the default was right: `tx ina map <trk> <fix> <use> [use2]` in hex, e.g. `tx ina map 41 40 42 43`. Give a fourth address only if the Nano and servo have separate supply branches (P_use = their sum) |
| D4 | Inclinometer on the panel: get it level, read `servo` in `tx status`, then `tx level <that value>`. Tilt towards the east: the panel angle must come out negative, otherwise `tx sign -1` | Angles follow the contract: 0 = level, east negative |
| D5 | Lamp off, read `sensor sum` in `tx status`; lamp on, read it again; then `tx dark <value in between>` | Dark minutes show IDL and no sun angle |
| D6 | `tx upload every 1` (demo), then `tx upload` | `[tx] uploaded N records (HTTP 202 ...)`. The dashboard shows them within a minute or two |
| D7 | Calibration first: both panels fixed side by side, `tx run 900`, at least 30 min. Then tracking runs, `tx run 1`, `tx run 2`, ..., following the agreed lamp positions (−45° to +45°, 15° steps). `tx panel B` after swapping panels | Runs and panels are separated on the dashboard; the mismatch from run 900 corrects the gains |
| D8 | Unplug the laptop and run from the power bank for 10 min | It keeps tracking and uploading. Proves the `while (!Serial)` fix |
| D9 | P_use by state: 10 min idle (lamp off), 10 min tracking, then repeat with `tx wifi keep off` | Own-use mW per state and the cost of keeping Wi-Fi on: numbers for Ch 4 (energy gained vs energy cost) |
| D10 | Leave it running overnight (24 h soak); `tx status` before and after | Heap free and its minimum stay steady; no reboots (seq continues without a 50-gap) |

The run plan, the zero check and the after-lab command are on the one-page [bench card](../../docs/team/BENCH_CARD_2-3DEC.md). End every run with `tx run 0` before handling anything, run on the power bank, and finish with `tx status` so the upload counters reach the saved log.

## Not the same as the full data link (`firmware/ast_datalink`)

| | Full data link (13 Nov) | This module |
| --- | --- | --- |
| Buffer | 8 days in flash, survives reboots | 8 days in PSRAM (12 h in RAM without PSRAM), lost on reboot |
| Clock | DS3231 + NTP | NTP only: nothing is logged until the first connection; e=4 once per boot |
| Sensors | INA226 or INA219, auto-detected, two-point calibration | INA219 (Adafruit library already in the project), 32 V / 2 A range, P = V × I |
| Upload | Same ThingSpeak bulk format, backoff, rejected-batch halving, CA bundle | Same format, backoff and halving; two pinned root certificates |
| Tests | 215 host tests incl. closed-loop twin, 129/129 end-to-end | 176 host-test checks (pure part only), 1 end-to-end run |

It is smaller on purpose. The group's firmware is Chimdi's, and Lem asked on 19 Nov for one transmission `.h/.cpp` that plugs into a multi-file VS Code project. The full data link stays in this repository as the tested reference (contract, V&V tables).

## Also found while compiling (for Chimdi): [REVIEW_77558f0.md](REVIEW_77558f0.md)

The main points: the build breaks on a fresh PlatformIO install, though not on his laptop; `while (!Serial)` blocks standalone runs; and there is no deadband. The limit applying to the current position costs at most one degree, which is minor. The servo is already at the middle of the panel, so the review's shaking section now starts with a one-minute test that separates hunting from supply problems. Chimdi's reply and where we landed are at the end of the review.
