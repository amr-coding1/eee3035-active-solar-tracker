# AI interaction log — 1 Dec 2026, evening (AM, Group 8)

Follows [the morning entry](AI_LOG_ENTRY_2026-12-01.md). Same claude.ai project ("EEE3035"), a new session.

**Tool.** Claude (Anthropic) on claude.ai with agent tools. Claude Opus 5.5 wrote the code. One background agent on Claude Fable 5.2 did the independent review. The group chat was read in AM's Chrome (WhatsApp Web) through the Claude in Chrome extension, read only. Builds and tests ran in Claude's cloud workspace.

**Reference entry (adapt to the report's style).** Anthropic, "Claude" (Opus 5.5 and Fable 5.2), large language model, accessed 1 Dec 2026. [Online]. Available: https://claude.ai

## Prompt (verbatim)

1. "right so continuing from ur other chats into EEE3035,  i got this message in the whatsapp- break everything down internally then execute it end to end". It came with a screenshot of Chimdi's message in the group chat (1 Dec, 17:47): "@Abdulrahman claude still got it wrong tell it to focus on making the its code more object oriented with separate concepts being handled by separate objects. The biggest offender of this is the ina the transmission class creates a new instance of the ina when there is already one in the main code onto of this many variables amd functions are just hanging around free when they should be encapsulated in an object. The transmission object should contain references to all the other objects so it can easily read their data in ::update(). The program should be written so that after begin is called update can be put into a task structure and scheduled like all of the other objects. Also the solution should be as straightforward as possible. Ideally there should be two files transmission.h and transmission.cpp but if making more files simplifies the code then do so"

The project's standing instructions were in force, as in earlier entries. The prompt to the review agent and its raw output are in the session transcript: export it for Appendix C.

## What the AI did

- **Read:**
  - The group chat for the day: AM's 15:13 message with the morning version, then Chimdi's "Much appreciated", "im seeing if I cant get transmission working" and the 17:47 review. Chimdi also said this is probably his only free day this week.
  - Chimdi's repository, still at 77558f0 (27 Nov): `PowerMonitor` owns the four INA219s in `_sensors[4]`, and his `Reading` struct is not used yet. `SolarTracker::sun_angle` is public. `ServoDriver::_current_position` is private.
  - The morning `transmission.cpp`: its own four `Adafruit_INA219` objects, and 51 variables and functions at file scope.
- **Built** (`firmware/ble_transmission/`):
  - `transmission.h/.cpp`: `class Transmission`, constructed with references to `PowerMonitor`, `SolarTracker` and `ServoDriver`. `begin()` starts Bluetooth; `int update(int)` goes in a `Task<Transmission>` like his other objects and reads all three objects. Helper classes: `PowerAverage` (mean power per channel over a second or a minute) and `MinuteStore` (the last 24 h of minute records).
  - `ble_uart.h/.cpp`: `class BleUart`, the Nordic UART service. The BLE library's callbacks are nested classes. Commands reach `loop()` through a FreeRTOS queue.
  - Changes to his files, all in `changes_to_chimdi_files.patch`:
    - `PowerMonitor::getReading(channel, Reading&)` and `enum PowerChannel`;
    - `PowerMonitor::begin()` starts all four sensors (see corrections);
    - `ServoDriver::getPosition()`;
    - 8 lines in `main.cpp`;
    - `platform = espressif32@6.9.0`.
  - `tracker_project/`: his project with all of it applied.
  - `host_test/`: mocks, scenario tests, a whole-program test that runs his `setup()` and `loop()`, and a structure check on the compiled objects.
- **Kept:** the line format the web page reads (H/L/M lines, checksum, commands), so the page, ThingSpeak forwarding, the CSV and `report_results.py` did not change.
- **Updated:** the README, the Bluetooth bench card (B1, B3, B7), START_HERE, the docs index, and two strings in the page (where the sensor addresses now live; the demo board's status line).
- **Pushed and sent, after AM approved both in the session:** commit b1e1941 to main, then the reply to Chimdi in the group chat at 18:49. AM saw the exact text before approving.

## Decisions the AI made, and why

1. **Four files, not two.** Chimdi allowed more files if they simplify the code. The BLE library needs callback classes and a hand-over between the Bluetooth task and `loop()`. In their own class, `transmission.cpp` is plain logic with no `#if`.
2. **Two small changes to Chimdi's classes, rather than a second INA219.** Reading "their data" needs an interface on each object. His `Reading` struct was already there, unused, so `getReading()` fills it. `getPosition()` is one line.
3. **Transmission takes its own readings through `getReading()` every 97 ms, instead of reusing `takeReading()`.** `takeReading()` only prints, and its task was planned at 5 s. Averaging its values would make the minute means depend on another task's interval.
4. **Cut for simplicity:**
   - the Arduino-ESP32 4.x code path (his project cannot build on that core: Servo fails);
   - MTU tracking (it always sends 20-byte pieces);
   - PSRAM (24 h in an array instead of 8 days).
   The page asks for missed minutes within seconds of reconnecting, so 24 h is plenty for bench work. Unattended multi-day runs were always the Wi-Fi module's job.
5. **`while (!Serial)` changed in the shipped `main.cpp`** (10 s limit). Without it the tracker never starts on the power bank, which Thursday's counted runs need.

## Challenges and corrections found during the session

1. **A bug in Chimdi's `PowerMonitor::begin()`.** Its `else if` chain never started `_sensors[3]` (0x40, the fixed reference panel), and it skipped sensors 1 and 2 whenever sensor 0 failed. The fixed panel is half of every gain figure, so `begin()` now starts all four, each on its own, and remembers which answered.
2. **The Edit tool stripped trailing spaces** on the lines it touched in Chimdi's files. The first patch was 175 lines for a handful of real changes. The changes were re-applied with a script that keeps his whitespace: 37 lines added and 10 changed.
3. **The AI's own test expectations were wrong in four places, not the code:**
   - a minute closes on the first update at or after its end (up to 97 ms late), so the "3 minutes" check ran 10 ms too early;
   - `findAngle()` reads the photodiodes on 9 runs in 10, so "10 per second" is 9 by design;
   - the first minute starts at `transmission.begin()`, before `setup()`'s `delay(2000)`, so it has about 20 fewer readings;
   - the test script printed "ALL PASSED" even when a test failed (a pipe hid the exit code). Fixed, and checked by planting a failing check.
4. **The BLE mock was checked against the 2.0.17 library source.** The library calls `onWrite(c, param)`, and its default forwards to `onWrite(c)`, which `BleUart` overrides. The mock now does exactly that.
5. **The lossy-link test found a limit of the protocol, which dates from the morning version.** With 20-byte packets, a lost piece goes unnoticed by the XOR checksum 1 time in 256. In the test, 1 of 318 damaged lines passed the checksum. Its seq did not parse, so the page would drop it, and no minute was kept damaged. A stronger checksum would mean changing the page as well. Instead, the board now offers 185-byte packets: Chrome, Edge and Bluefy accept them, so a line is never split. Bench step B7 checks that the page shows no damaged lines.

## Independent review

A separate agent (Claude Fable 5.2) that had not written the code reviewed it against Chimdi's message point by point. It read the Arduino-ESP32 2.0.17 BLE library source on disk, built the project for the board, ran the host and page tests, and checked the patch against his untouched files. It found no high-severity defect. Its verdict: all of Chimdi's points met, except "as straightforward as possible", which was only partly met. Its findings, and what was done:

- **Medium:**
  - **M1:** notifications went out in unpaced 20-byte bursts, which a congested link could drop without warning. → 185-byte packets are now agreed (`onMtuChanged`), so a line is one notification. A lossy-link test was added (see correction 5).
  - **M2:** a sensor that died 2 s into a minute (20 readings) had its 2 s mean reported as the whole minute. → A channel now needs at least half of the minute's readings. Tested with a sensor that stops answering 10 s into a minute.
  - **M3:** the README said the platform pin was in the patch, but it was not. The working copy had been pinned before the baseline commit. → The patch was regenerated against Chimdi's original files. `git apply --check` is clean, and the result is byte-identical to `tracker_project/`.
- **Low, fixed:**
  - the boot id is now drawn after the radio starts (`esp_random()` is only truly random then);
  - the minute closes before commands are read, so a run command arriving on that tick no longer discards a full minute (tested);
  - V= and the sensor status survive a single failed read (`missing` now means 10 failures in a row; tested with flaky sensors);
  - `_resend_last` was dropped;
  - the code paths for the 3.x/4.x cores were removed;
  - the README notes that `executeTask()` prints its argument.
- **Low, test blind spots, now covered:** a ThreadSanitizer test of the Bluetooth task against `loop()` (it catches a planted race), and a target build in the test script (the real `String` and BLE headers).
- **Not changed:**
  - `getReading()` still reads the shunt voltage, so his `Reading` struct is filled completely;
  - `_found[4]` still matches his `_sensors[4]`;
  - the `PowerChannel` enum stays in his header, next to the array it describes;
  - `Transmission` still does averaging, logging, protocol and commands. The reviewer thought Chimdi might question that. The other helper classes keep it at about 240 lines.

## Verification

- **Builds:** `tracker_project/` (his code + the changes) on espressif32 6.9.0 and 7.1.3: RAM 35.1 % (with the 57.6 KB 24-hour store), flash 31.3 %. No warnings with `-Wall -Wextra` in the new or changed files. The patch applies cleanly to his untouched 77558f0.
- **Structure, from the compiled objects:** no `Adafruit_INA219` in the transmission files. Every symbol defined by `transmission.cpp` and `ble_uart.cpp` belongs to `Transmission`, `PowerAverage`, `MinuteStore` or `BleUart` (the morning file: 51 at file scope). At run time only PowerMonitor's four INA219 objects exist.
- **Whole program on a PC:** Chimdi's `setup()` and `loop()` ran for 30 simulated minutes with a moving sun, photodiodes, the servo following and servo current pulses (AddressSanitizer, UBSan, C++11). Results:
  - every line's checksum is valid;
  - `srv` and `sun` match the objects' values;
  - minute means are within 0.03 % of the truth for the panels and 3.2 % for the pulsed servo branch;
  - `loop()` never calls `delay()`, and the tracking task stays on time.
- **Scenarios:** 333 checks, plus the 44 whole-program checks and a ThreadSanitizer run. **Page:** 13 Node tests on the new firmware's output, and the headless-Chrome check (21 items).
- **Not tested without the board:** the radio, the wiring, real currents.

## By AM personally

Taken from the session record: AM's prompts, his answers to the AI's questions, what he approved, and the messages he sent.

- Brought Chimdi's 17:47 review into the session.
- Approved the push (commit b1e1941) and, after seeing its exact text, the reply to Chimdi that went to the group at 18:49.
