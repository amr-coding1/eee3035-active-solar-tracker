# Lab build, Thu 3 Dec 2026: one panel, two modes, Bluetooth

> **What changed against Chimdi's b60595e (5 lines, for a fast review; every change is marked `// AM lab 3 Dec:`)**
> 1. `main.cpp`: the `Transmit()` stub that did not compile is removed; 4 lines add `Transmission` as a task like the others; `while (!Serial)` stops waiting after 10 s; the servo gets `transmission.servoTarget(sun_angle)`.
> 2. `power_monitor`: `begin()` still prints "where?" but gives up after 5 s, and begins **all four** sensors (the `else if` chain stopped at the first one that answered); new `getReading(channel, reading)`; one channel table in `power_monitor.h`.
> 3. `servo_driver`: `getPosition()`, and the limits 20/146 of `set()` get names (`SERVO_MIN`, `SERVO_MAX`); same values.
> 4. `transmission.*` + `ble_uart.*`: the 1 Dec evening object-oriented version (no INA219 of its own) replaces the morning one, with `mode track` / `mode fixed <deg>`, `sen=` and `m=`.
> 5. `platformio.ini`: `platform = espressif32@6.9.0`; `output_handler.cpp` left out of the build (both output_handler files untouched). `DEADBAND 3`, the 16V_400mA calibration, the labels, the tasks and their intervals are as he wrote them.
>
> The same as a diff: [`changes_vs_chimdi_b60595e.patch`](changes_vs_chimdi_b60595e.patch) (`git apply` works on a clean b60595e).

AM, written with AI on 3 Dec 2026 (Claude). **Built and tested on a PC only. Nobody has run it on the board yet.**

| Here | What |
| --- | --- |
| [`tracker_lab/`](tracker_lab/) | The PlatformIO project to flash: Chimdi's b60595e + the changes above |
| [`flash/`](flash/) | Ready-built images: `firmware.bin` (the app), and `g8_lab3dec_merged_0x0.bin` (bootloader + partitions + boot_app0 + app, for address 0x0), the parts, `SHA256SUMS.txt`, the build log |
| [`FLASH.md`](FLASH.md) | How to get it on the board (three routes) |
| [`LAB_CARD_3DEC.md`](LAB_CARD_3DEC.md) | Flashing checks and how to tag the runs in the page. **The test method is Lem's** (group chat, 3 Dec 08:18) |
| [`host_test/`](host_test/) | PC test of the whole program (`./run_lab_tests.sh`) |

## The channel table (change it in one place: `tracker_lab/include/power_monitor.h`)

| Row | Name | Measures | Address | Key in the lines |
| --- | --- | --- | --- | --- |
| 0 | `CH_PANEL` | the solar panel | 0x43 | `trk=` in mode track, `fix=` in mode fixed |
| 1 | `CH_MOTOR` | the servo | 0x42 | `mot=` |
| 2 | `CH_SENSING` | the sensing circuit ("Tracking System") | 0x41 | `sen=` |
| 3 | `CH_ARDUINO` | the Nano ESP32 | 0x40 | `ard=`, and `V=` |

From the labels of `takeReading()` in b60595e. If a sensor turns out to be on another branch, swap the **addresses** in `_sensors[]`; nothing else changes.

## Modes

Commands, from the page (Bluetooth) or typed in the Serial monitor (end with Enter):

| Command | Does |
| --- | --- |
| `mode track` | The servo follows `sun_angle` (the default after power-on) |
| `mode fixed <deg>` | The servo goes to `<deg>` and is held there; the tracker still measures the sun angle |
| `mode fixed` | Holds the servo where it is now |
| `run <0-999>`, `status`, `since <seq>`, `panel A/B` | As before |

- `<deg>` is the servo value, as in `ServoDriver` (83 = where it starts). The mode and the angle are **not kept over a power cut**: the board starts in mode track. The page sends its last mode again when it sees a restart.
- **Limits.** `servoTarget()` keeps every target inside `SERVO_MIN`..`SERVO_MAX` = 20..146, the limits already in `ServoDriver::set()` (83 ± 63). No new limit was invented. For the 60° hard stop agreed on 2 Dec, change the two numbers in `servo_driver.h` to 23 and 143 (if 83 is the middle; check at the bench). Side effect: `set()` clamped the position but not the target, so a `sun_angle` above 146 made the servo step between 146 and 147 for ever; with the target kept in range it stops at 146.
- A mode change starts a fresh minute, like a run change, so no minute mixes the two modes.

## Lines (fw=ble3)

```
H fw=ble3 boot=3F2A91C0 up=459.3 rec=6 keep=1440 run=900 p=A m=T deg=83 trk=ok ard=ok mot=ok sen=ok*2E
L up=187.1 trk=515.2 ima=128.8 ard=300.0 mot=50.0 sen=0.75 use=350.8 V=5.000 sun=97 srv=97 m=T run=204 p=A rec=3*..
M boot=3F2A91C0 seq=4 up=190.0 n=619 fix=660.0 ima=165.0 ard=300.0 mot=50.0 sen=0.75 use=350.8 V=5.000 sun=124 srv=90 mov=0 m=F run=104 p=A*..
```

- The panel's power is `trk=` in mode track and `fix=` in mode fixed. The other key is absent, so the page records "unknown", not 0.
- `ima=` is the panel's mean current in mA (one decimal), averaged over the same readings as its power, in both modes; it is left out when the panel's power is. Added later on 3 Dec, still `fw=ble3`: a reader that does not know the key ignores it. It is for the short-circuit sweep and for seeing the 400 mA limit.
- `sen=` is new (two decimals: the circuit is under 1 mW). `use` = ard + mot + sen, and is left out if any of the three is unknown.
- `m=T` or `m=F` on L and M lines; `m=` and `deg=` (the fixed angle) on the H line.
- The checksum, the minute store, `since`, and the 185-byte packets are unchanged.
- Run ids the analysis reads: **1PP** fixed at lamp position PP, **2PP** tracking at PP, **900** lamp reference, **0** handling (not analysed). Tag Lem's runs this way; see the card.

## What was done to `output_handler`

Nothing in the files. `include/output_handler.h` and the empty `src/output_handler.cpp` are as Chimdi left them. `platformio.ini` has `build_src_filter = +<*> -<output_handler.cpp>`, and no file includes the header, so the missing hd44780 library is never looked for. When the LCD class is ready: add the library to `lib_deps` and delete that line.

## Checked, and not checked

| Check | Result |
| --- | --- |
| `tracker_lab/` built with PlatformIO 6.2.0, espressif32@6.9.0 (Arduino-ESP32 2.0.17), board `arduino_nano_esp32` | OK. RAM 36.9 % (121,028 of 327,680 bytes), flash 31.3 % (985,793 of 3,145,728 bytes) |
| Warnings with `-Wall -Wextra` | None in the new or changed lines. Three in Chimdi's own lines: `main.cpp:18` (`power_task` has no last initialiser), `solar_tracker.cpp:53-54` (two unused variables) |
| Whole program on the PC (`host_test/run_lab_tests.sh`: his `main.cpp`, `setup()` + `loop()`, simulated clock, AddressSanitizer + UBSan): 71 checks | Pass. Track follows the sun; `mode fixed 90` holds 90 while the sun moves; fresh minute at a mode change; limits; 9 malformed commands ignored; Serial commands, also with no phone; resend keeps the mode; panel sensor absent at power-on: 5 s wait, then runs; sensing sensor absent: no `sen`, no `use`; `ima` equals the panel's current in both modes and is absent with the panel sensor |
| Merged image | Made with esptool 4.5.1 `merge_bin`; each part compared byte for byte at 0x0, 0x8000, 0xe000, 0x10000; `image_info` valid |
| The page (`ble/`) reads these lines | `node --test ble/tests/*.test.mjs`: 23 of 23 pass (10 new) |
| **Not checked: anything on the real board** | No upload was made by any route. The radio, the INA219 wiring and addresses, the servo, real currents, and running from the power bank are for the bench |

Things only the bench can answer:

1. **Serial with no USB.** `takeReading()` prints 10 lines a second. Reading the core's source (`USBCDC::write`), a print returns at once when no computer is listening, so it should not slow a power-bank run; watch that the page still gets a line every second.
2. **The 400 mA calibration.** `setCalibration_16V_400mA()` on the panel sensor measures up to 400 mA. If the panel can push more than that into its load under the lamp, `trk`/`fix` will flatten at the top. Note the largest current seen.
3. **The sensing circuit is at the edge of what an INA219 resolves** (0.1 mA steps on the default range). Expect `sen` near 0 to 1 mW and noisy; it shows the size, not fine changes.
4. **Which INA219 is where.** The table above is from the code's labels, not from the wiring.

## Changes to the page (`ble/`), same day

- `protocol.js`: a record keeps `sen` and `mode`; in a single-panel minute the absent panel key of the other mode is not a fault (fault 1 or 2 only if the key of its own mode is missing). Lines without `m` (fw=ble2) are read exactly as before.
- **ThingSpeak: no field changed.** field1 is still P_trk and field2 P_fix; a tracking minute sends no field2 and a fixed minute no field1 (left out, never 0). The status text gains `;m=T` or `;m=F` (the contract lets readers ignore unknown keys). `sen` is not sent on its own: it is inside field3 (own use). `ima` is not sent to ThingSpeak at all: it is in the page's CSV, and the *Supply* tile shows it live.
- CSV: four columns added **at the end**, `p_sen_mw, mode, moved, i_panel_ma`; the earlier columns keep their places and names.
- `index.html` / `app.js`: *Track the lamp* and *Hold fixed at ‹servo value›* buttons, the mode shown, sensing shown in the own-use tile, and the mode sent again after a board restart. The demo board (`?demo=1`) still plays the two-panel lines.
- Tests: `ble/tests/lab3dec.test.mjs` (10 new); one line of `protocol.test.mjs` now finds the `forwarded` column by name instead of "last". The browser check (`browser_check.mjs`, Playwright) was **not** run: Playwright is not installed here, so the new buttons have not been clicked in a real browser.
- The live page on GitHub Pages only gets this when the repository is pushed. Until then: `python3 -m http.server 8000` in the repository folder and open <http://localhost:8000/ble/> in Chrome (Web Bluetooth works on localhost; the minutes kept there are separate from the ones kept on the GitHub page).

The two-panel version of 1 Dec (`../tracker_project/`, `../transmission.*`, `../host_test/`) is unchanged.
