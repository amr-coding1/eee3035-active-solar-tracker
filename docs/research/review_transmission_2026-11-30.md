# Review: ESP32 data-link module `transmission.{h,cpp}` + `transmission_format.h`

Reviewed 30 Nov 2026 against branch `am/transmission` (HEAD c39446f) and `docs/CONTRACT.md` v1.5. Static review plus builds and host tests; nothing was run on a board. No files were edited.

Paths: `T` = `firmware/integration_chimdi/src/transmission.cpp`, `F` = `firmware/integration_chimdi/include/transmission_format.h`, `M` = Chimdi's `src/main.cpp` (the copies in Chimdi's branch are byte-identical to the repo copies).

## What I ran

| Check | Result |
| --- | --- |
| `host_test/run_host_tests.sh` | 126 passed, 0 failed (ASan + UBSan) |
| `host_test/run_e2e.sh` | E2E PASS, 120 records, HTTP 202 |
| Rebuild `/home/claude/build/int_v6` (espressif32 6.9.0), `transmission.cpp` recompiled with `-Wall -Wextra` | SUCCESS, RAM 18.0 %, flash 30.5 %, no warnings in the module |
| Rebuild `/home/claude/build/int_v8` (espressif32 8.0.0, Arduino-ESP32 3.3.12) | SUCCESS, RAM 25.1 %, flash 35.5 % |
| Embedded root certificates vs the system store | Both SHA-256 fingerprints match (DigiCert Global Root G2, ISRG Root X1) |
| Live chain of `api.thingspeak.com` (`openssl s_client`) | `*.thingspeak.com` <- DigiCert Global G2 TLS RSA SHA256 2020 CA1 <- DigiCert Global Root G2, verifies |

No source file was changed in either build directory; I only deleted object files to force a recompile.

## Findings

No high-severity defect found by reading. The medium ones give wrong data or a flaky link.

| ID | Sev | Where | Finding | Minimal fix |
| --- | --- | --- | --- | --- |
| M1 | medium | T:627-640, M:63-67 | **P_use sampling is phase-locked to the servo step.** All tasks first fire on the same loop pass, and the servo (500 ms) and data-link (1000 ms) timers re-arm from the same `millis()`. So the single INA219 read happens within a few ms *after* `servo.write()`, and the register then holds a 0.5 ms conversion taken *before* the motor starts. The move current is never sampled; only the holding current is. P_use reads low, so net gain reads high. | Read power faster and out of phase: run the task at 100 ms (the accumulator already averages any count per minute; `n_` is `uint16_t`, 600 fits), and set the INA219 to 64- or 128-sample averaging (34/68 ms). At minimum use an interval that is not a multiple of 500 ms (e.g. 970 ms). |
| M2 | medium | T:181-182, 191-195 | **A sensor missing at boot that later answers logs 0.0 mW as valid.** `read_ina` tests `g_ina[i]`, not `g_ina_found[i]`. If `begin()` failed, the Adafruit object never ran `init()`: `ina219_powerMultiplier_mW` is 0 and `ina219_calValue` is uninitialised (confirmed in Adafruit_INA219.cpp 1.2.3). When a loose wire reconnects, `i2c_present` passes, garbage is written to the calibration register, and power = raw x 0 = 0 with `e=0`. Contract 3.1: unknown must be omitted, never 0. | In `read_ina`: `if (!g_ina_found[i]) { if (!i2c_present(addr)) return false; g_ina_found[i] = g_ina[i]->begin(&Wire); if (!g_ina_found[i]) return false; }`. Also return `g_ina[i]->success()` after the reads. |
| M3 | medium | T:120 vs `src/power_monitor.cpp:8-17`, `include/power_monitor.h:24-29` | **Default sensor map disagrees with the host firmware's own labels.** Chimdi's code has four INA219s: 0x43 "Arduino", 0x42 "Motor", 0x41 "Tracking System", 0x40 "Solar Panel". The module defaults to 0x40 tracked, 0x41 fixed, 0x42 own use, 4th none. If his labels are right, P_use leaves out the Arduino branch (MCU + Wi-Fi), and tracked/fixed may be swapped. Nothing flags this; only bench step D3 would catch it. | Confirm the wiring with Chimdi before flashing. If two supply branches: default `addr = {.., .., 0x42, 0x43}`. Print the map and a "not confirmed" note in `tx status` until `tx ina map` has been run once. |
| M4 | medium | T:322 | **Wi-Fi stays on after a failed connect.** `upload_all` returns on `wifi_up` failure without `wifi_down()`. The radio keeps scanning/retrying in STA mode through the whole backoff, which raises P_use and contradicts "Wi-Fi off between uploads". The next attempt calls `WiFi.begin` on a station that is still connecting. | `if (!wifi_up(...)) { wifi_down(); upload_failed(-1, "no Wi-Fi"); return false; }` |
| M5 | medium | T:114, 121, 385 (design) | **Phone hotspots drop idle clients.** With Wi-Fi off for 5 min between uploads, an iPhone hotspot stops advertising about 90 s after the last client leaves (unless its settings page is open), and Android hotspots switch off after about 10 min with no client. Expect "no Wi-Fi" failures and backoff on the bench. After any reboot nothing is logged until the hotspot is reachable again. | For the demo and unattended runs use `tx wifi keep on` (consider making it the default) and write the hotspot settings into the bench steps. |
| M6 | medium | T:246-248, F:279 | **Data-link fault codes overwrite sensor faults.** `finish()` sets e=1/2/3, then `push_record` replaces it with 4, 6 or 9. During an outage every record carries 9 (or 6 once the ring is full), so a missing power sensor is hidden for hours. Contract 4: a non-zero code from the control side wins; the data link's own are used "otherwise". | Wrap the three branches in `if (r.fault == 0) { ... }`; keep `g_fault4_once`/`g_overflow` set until a record can carry them. |
| M7 | medium | T:646-647, M:66 | **MOV is aliased.** `moving` compares the servo position at 1 Hz, but the servo steps every 500 ms. With no deadband it can step +1 then -1 inside one second; both samples see the same value and the minute is logged TRK while the servo is hunting. | Detect movement in `setAngles()` (called every pass): keep `g_last_servo`, set a sticky `g_moved = true` on change; `sample()` reads and clears it. |
| L1 | low | T:246, 286; CONTRACT 7.1 | e=4 is sent once. The contract says "with no RTC fitted, every sample does". Sending it on every sample would mask all other codes, so this needs a decision. | Either amend the contract ("NTP-only build: e=4 once per boot") or follow it; record the choice in INTEGRATION.md. |
| L2 | low | T:243-244, 312, 223 | Fault 9 is timed from the first failure, not from the last success (or boot) as contract 7.3 says. `g_boot_unix` is written but never used. `g_first_fail_unix` is written by the uploader without the lock and read by the loop under it. | `const uint32_t ref = g_last_ok_unix ? g_last_ok_unix : g_boot_unix;` and test `minute >= ref + 3600`; make it `volatile` or write under the lock. |
| L3 | low | T:377, 425 | 401/403/404 use the normal 1-2-4-8-15 backoff; contract 7.3 says retry at the 15 min cap. | On those codes set `next = now + 900`. |
| L4 | low | T:278-281, 323 | Clock re-sync is unlikely to complete. `sync_time(5000)` returns at once when time is already valid, `configTime` restarts SNTP each cycle, and Wi-Fi goes off 2-4 s later. Drift is about 1-2 s/day, against the F7 target of 2 s. | After the upload, wait up to 5 s for `sntp_get_sync_status() == SNTP_SYNC_STATUS_COMPLETED` before `wifi_down()`; call `configTime` once. |
| L5 | low | T:209, 233, 580; CONTRACT 7.1 | `g_last_minute` is not persisted and `tx buffer clear yes` does not reset it (the contract says it removes the guard). A duplicate minute after a reboot is not reachable in practice, because a minute is only pushed after it ends. | Reset `g_last_minute = 0` in `buffer clear yes`; note the RAM-only guard as a known difference. |
| L6 | low | F:231-243, T:648-650 | Partial minutes count as full ones: the first minute after NTP (and any minute with few samples) is a mean of fewer samples, integrated as 60 s by contract 6.2. Unbiased, but noisier. | Drop a minute with fewer than about 30 samples (`n_` is already counted), or accept and document. |
| L7 | low | T:182, 194 | INA219 left on the 32 V / 2 A range: power LSB is 2 mW and the power register is unsigned, so `clamp0` never acts and reverse current reads positive. Coarse for small panels. | Panel channels: `setCalibration_16V_400mA()` (1 mW) if panel current stays below 400 mA; or compute bus V x `getCurrent_mA()`. |
| L8 | low | T:240-242, 525, 532 | Run and panel labels are taken when the minute is pushed, so the minute in which `tx run` was typed gets the new label for all 60 s. | Accept, or start a new minute on a label change. |
| L9 | low | T:282-287 | `g_time_valid` is set before `g_fault4_once`. A push between the two would miss e=4; needs a minute boundary inside microseconds. | Set the flag under the lock first, then `g_time_valid`. |
| L10 | low | T:419-428, 516-518 | `tx upload every N` only takes effect after the already-computed `next` slot passes (up to the old interval). Range 1-60 and default 5 differ from the contract (5-60, default 15). | Set a `g_resched` flag in the command; the uploader then sets `next = 0`. |
| L11 | low | T:261, 501-505 | With `keep on`, a new `tx wifi` is ignored while still connected to the old hotspot. | In the command, request a disconnect (flag read by the uploader). |
| L12 | low | T:325-380 | Rejected-batch search restarts at 120 after each success, so a poison record deep in the backlog costs many 16 s rounds; the 30-round cap then ends the cycle with `ok = true`. It converges over later cycles and the 3-drop limit holds. `g_max_batch` stays 1 after a drop until a success, as intended. | Fine for now; optionally keep the halved size until the poison record is found. |
| L13 | low | T:296-299; CONTRACT 7.3 | TLS handshake timeout is the 120 s default (connect timeout only covers TCP). The contract says the core CA bundle; the module pins two roots. Verification is on and `setInsecure()` is absent. | `client.setHandshakeTimeout(30);`. Note the pinned roots as a known difference. |
| L14 | low | T:334, F:187-203, T:605 | `build_bulk_json` grows the body by doubling (about 23 KB for 120 records, about 48 KB peak). The ring (about 35 KB) and all `new` calls are unchecked; with exceptions off a failed allocation aborts and the RAM buffer is lost. The board has PSRAM with `SPIRAM_USE_MALLOC`, so this is unlikely. | `body.reserve(64 + n * 200);` and check `g_ring` in `begin()`. |
| L15 | low | T:271-275, 610 | Wi-Fi is fully de-initialised and re-initialised every cycle (`esp_wifi_deinit` in 2.0.17). Leak or reconnect failure over days is untested on both cores. `WiFi.persistent` is left true, so credentials are also written to the Wi-Fi NVS. | Soak test 24 h printing `ESP.getFreeHeap()`/`getMinFreeHeap()` and the uploader stack high-water mark in `tx status`. Add `WiFi.persistent(false)`. |
| L16 | low | T:130-139, 612 | `txlog` writes prefix and text as two calls, so Chimdi's prints interleave. If a terminal is attached but stops reading, `USBCDC::write` spins; from the uploader on core 0 for over 5 s this trips the task watchdog (panic enabled) and the reboot loses the buffer. | One `Serial.write` of a pre-built line; optionally `Serial.setTxTimeoutMs(50)`. |
| L17 | low | T:169-172, 575, 632-640 | On a stuck I2C bus each transaction waits the 50 ms Wire timeout: up to about 200 ms per sample, and `tx ina` blocks the tracker for about 5.6 s. A missing device NACKs at once, so the normal case does not block. | `Wire.setTimeOut(10);` in `init_sensors()`. |
| L18 | low | T:301, 508-512 | Channel id goes into the URL unchecked (path characters possible from the serial port). The write key is sanitised for JSON. | Accept digits only in `tx keys`. |
| L19 | low | T:438-450, 659 | Lines over 160 characters are cut and still executed; a `"` cannot appear in an SSID or password; the help does not say a password with spaces needs quotes. | Discard over-long lines with a message; support `\"`. |
| L20 | low | M:24-28, 67 | `executeTask` prints its argument, so the new task adds one `0` to the serial stream each second, and `[tx]` replies are buried in the existing 10 lines/s of prints. | Remove `Serial.print(argument);` (already item 7 of REVIEW_77558f0.md). |
| L21 | low | F:117 | Comment says "26 chars + NUL"; the string is 25. | Fix the comment. |

## Checked and found sound

- **Locking.** The uploader reads the settings strings, `upload_min`, `keep_wifi` and the ring only under the mutex and never holds it across network calls. `g_set` fields read without the lock in `sample()` (`addr`, `level_deg`, `sign`, `dark_sum`) are only written from the loop task. `Preferences` is only used from the loop task. The `volatile` on `g_servo_raw`, `g_sun_raw` and `g_reading_sum` is unnecessary (single task) but harmless.
- **Ring.** Removal by seq is correct when records arrive, when the ring overflows, and when the buffer is cleared during an upload.
- **seq.** Reserved in blocks of 50 in NVS, so never reused; a reboot leaves a gap of up to 50. One NVS write per 50 minutes from the loop task.
- **Format.** `created_at`, 1 dp / 3 dp, omitted fields, status grammar, `next_slot` (second 20), 16 s spacing, backoff values.
- **Blocking.** `Serial` is TinyUSB CDC on this board; writes return at once with no host, so `print_status`/`print_help` cannot stall a power-bank run.
- **Pins.** A0-A3 are GPIO1-4 (ADC1), so Wi-Fi does not disturb `analogRead`; I2C on A4/A5 matches `Wire` defaults.
- **Secrets.** The key and password are never printed; `secrets.h` is git-ignored.

## INTEGRATION.md claims

| Claim | Verdict |
| --- | --- |
| Builds on 6.9.0 and 8.0.0 with the stated RAM/flash, no warnings | Confirmed. The 8.0.0 build needs the un-pinned platform *and* `ESP32Servo.h`; the branch itself now pins 6.9.0. |
| "126 host tests" | 126 assertions in 9 test functions. They cover `transmission_format.h` only. |
| E2E "energies identical" | They agree within the script's 0.1 % tolerance (E_fix 1.058310 vs 1.05835). The "expected" energies are summed from the accumulator's own records (`e2e_emit.cpp:51-53`), so the averaging is not checked independently. |
| Coverage | Nothing in `transmission.cpp` (ring, seq, fault codes, uploader state machine, Wi-Fi) is exercised by any test. |
| "16 lines, all marked [AM]" | 18 changed lines in four existing files; the `platformio.ini` pin (commit c39446f) is missing from the table. REVIEW_77558f0.md says the serial wait is the only change to Chimdi's code, but the branch also pins the platform and adds `position()`. |
| "Wi-Fi off between uploads" | Not true after a failed connect (M4). |
| Certificate statement | Confirmed. |

## Verdict

The module is carefully built: the locking is sound, the record format matches the contract, and both builds and both test scripts pass as claimed. I found no defect that crashes the board or blocks the tracker. The risk sits in the measurements and in what has never run. M1-M3 can each put wrong power figures on the dashboard without any fault code, and they bias net gain, the project's headline number. M4 and M5 will make the link look flaky on a phone hotspot. The uploader, Wi-Fi cycling and TLS path have no automated test and no board time, and the RAM-only buffer means any reboot (brown-out when the radio and servo share a rail, watchdog) loses unsent data. Fix M1-M4, M6 and M7 before Thursday (each is a few lines), settle the sensor map with Chimdi, and add a 24 h soak with heap logging to the bench plan.
