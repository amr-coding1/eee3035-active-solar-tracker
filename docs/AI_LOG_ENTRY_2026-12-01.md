# AI interaction log — 1 Dec 2026 (AM, Group 8)

*Privacy note (11 Dec 2026): AM's prompts in this public copy are replaced by one-line summaries, his typed answers are paraphrased, and teammates' chat messages are paraphrased. The unredacted record is available on request.*

Follows [the 30 Nov entries](AI_LOG_ENTRY_2026-11-30b.md). A new claude.ai session in the EEE3035 project.

**Tool.** Claude (Anthropic) on claude.ai with agent tools. The lead model was Claude Opus 5.5; one background agent on Claude Fable 5.2 did the independent review. The chat was read in AM's Chrome (WhatsApp Web) through the Claude in Chrome extension, read only. Builds and tests ran in Claude's cloud workspace.

**Reference entry (adapt to the report's style).** Anthropic, "Claude" (Opus 5.5 and Fable 5.2), large language model, accessed 1 Dec 2026. [Online]. Available: https://claude.ai

## Prompt (summarised for privacy)

1. Shared a screenshot of CO's two group-chat messages (1 Dec, 13:43 and 13:45) and asked the AI to break them down and carry them out end to end. CO asked whether the data link could use Bluetooth instead of Wi-Fi, as simpler, and asked for only the transmission .h and .cpp files rather than a rewrite of his code.

The project's standing instructions (claude.ai project "EEE3035") were in force, as in the 30 Nov entries. The lead model's prompt to the review agent and the agent's raw output are in the session transcript; export it for Appendix C.

## What the AI did

- **Read:** the group chat around the messages (Chimdi on 30 Nov at 20:30 on the Wi-Fi module: "Just got around to reading this and I think im gonna cry", "Its so complicated"; the LCD idea; the PCB v2 with the INA219s on it), Chimdi's repository (still at 77558f0, 27 Nov), the 30 Nov Wi-Fi module, the data contract and the results script.
- **Checked the facts the answer rests on:** the Nano ESP32's ESP32-S3 has Bluetooth LE only (Espressif docs), so the usual `BluetoothSerial.h` examples do not compile on it; Web Bluetooth works in Chrome and Edge on Android, Mac and Windows but not in Safari (Bluefy on iPhone); ThingSpeak's API answers cross-origin requests (`access-control-allow-origin: *`, POST and `content-type` allowed), so a web page can forward to it. The client requirement "timed data transmission to a known free secure location" (contract section 0) is why the page forwards to ThingSpeak rather than stopping at the phone.
- **Built:**
  - `firmware/ble_transmission/transmission.h` and `transmission.cpp`: two files for Chimdi's project in his `Task<T>` style; five lines in his `main.cpp`, no other change, no new library. Reads the four INA219s about ten times a second (P = V × I), sends a live line each second and the minute means each minute over a Nordic UART service, keeps the minutes (8 days in PSRAM), resends missed ones on request, takes `run`/`panel` commands. One code path for the Arduino-ESP32 2.x/3.x BLE library and one for the 4.0 library.
  - `firmware/ble_transmission/host_test/`: PC tests of the real `.cpp` against stand-ins for the core, the INA219 and both BLE libraries.
  - `ble/` (the Bluetooth page): Web Bluetooth connection, live tiles and chart, minute store, CSV in the dashboard's raw-export format, forwarding to ThingSpeak channel 1 in order (contract v1.5), demo mode. Node tests and a headless-Chrome check.
  - `docs/team/BENCH_CARD_BLE_2-3DEC.md`, `firmware/ble_transmission/README.md`; links in the hub, START_HERE and the docs index.
- **Drafted, not sent:** the reply to Chimdi in the group chat (left in the WhatsApp message box for AM to edit and send).

## Decisions the AI made, and why

1. **Bluetooth LE, with the page as the gateway.** On the bench BLE needs no hotspot, password or ThingSpeak key on the board and no TLS, and should draw less than keeping Wi-Fi connected (measured on Thursday: runs 11 and 12). Its weakness is that someone's phone or laptop must be in range; the board keeps 8 days of minutes so a receiver that was away loses nothing while the board stays powered.
2. **Only two files, no changes to Chimdi's other files.** The 30 Nov module (about 1,190 lines in three files plus four patches and a review of his code) was what he called "too much". This one is about 500 lines in two files. The `while (!Serial)` wait and the optional servo getter are mentioned, not patched.
3. **The board has no clock.** The page maps the board's uptime to UTC with one offset per power-on and files each minute under the nearest whole minute, so consecutive minutes stay consecutive.
4. **A run change starts a fresh minute** (the part-minute is dropped), so every minute belongs to one run. This replaces the bench card's "end every run with `tx run 0`" safeguard (the 30 Nov review's H1) by construction.

## Challenges and corrections found during the session

1. **The BLE library changed under us.** The first build on espressif32 9.0.0 (published 30 Nov; Arduino-ESP32 4.0.0) failed: the old `BLEDevice.h` API is gone, replaced by a new library with a built-in Nordic UART class (`BLEStream`). On 8.0.0 (core 3.3.12) the S3 uses NimBLE, where `BLE2902` is deprecated and the MTU callback has another signature. The two files now have one small code path per library, and all four platforms build. Chimdi's own project builds only on 6.9.0 and 7.1.3 (his Servo library fails on 8.0.0 and 9.0.0; ESP32Servo fails on 9.0.0 too).
2. **Live lines came every 1.067 s, not every second** (11 × 97 ms): 1,687 lines in 30 minutes instead of 1,800. Found by the PC test; the schedule now advances by exactly 1 s.
3. **Two of the AI's own test expectations were wrong, not the code:** the first line after connecting is a live line (the status line follows 1.5 s later), and new minutes are sent live while old ones are being resent, so the resent ones are not consecutive in the stream.
4. **Clock-offset bug.** A minute line arriving before the status line could set the board's clock offset from that minute's start: 60 s wrong for a live minute, hours wrong for a resent one, for every minute of that power-on. The page now accepts minute lines only after the status line. Found by the lead model while the review ran; the reviewer had found it too.
5. **East direction inverted in the settings list** (the two options had swapped signs). Fixed before the first browser test.
6. **On a 400 px phone the minutes table widened the whole page.** Seen in the headless-Chrome screenshot; fixed so the table scrolls inside its box.

## Independent review

A separate agent (Claude Fable 5.2) that had not written the code reviewed the two firmware files, the PC tests, the page, its tests, the bench card and the contract against the library sources on disk. A first attempt stopped when the agent asked for web access; it was restarted with the local sources only. It found no high-severity defect, six medium, and smaller items. All were fixed except where noted:

- **M1** run and panel live in RAM, so a restart mid-run (servo brown-out on the power bank) would tag the rest of the run as run 0 → the page re-sends them after a restart and says so.
- **M2** a sensor wired backwards gives a negative mean, which the contract's clamp turned into 0, silently raising the net gain → such a mean is now unknown (fault 1/2/3), the page warns live, and bench step B3 checks that all four readings are positive.
- **M3** the part-minute at the end of a run is dropped → kept (it is right under contract 6.2); the page counts the run's minutes and the card says to end a run just after its last minute.
- **M4** a minute mean could rest on three readings of a flaky sensor → a sensor read fewer than 20 times in a minute now counts as missing.
- **M5** no flow control; a dropped piece could corrupt a live or status line, and a bad uptime in the status line would shift every timestamp of that power-on → every line now carries the checksum, status lines without a valid uptime are rejected, and resends are paced to the packet size.
- **M6** "Clear" or a lost HTTP response could upload minutes twice → the page re-reads the channel's newest entry first.
- **Low:** two devices forwarding could file a minute under different times (card: only one device forwards); the run 11/12 wording (12 − 11 is the cost of a connection, not of Bluetooth; a multimeter run for the off baseline is on the card); contract differences written up (CONTRACT.md 0.1); stale supply voltage; pruning could have dropped unsent minutes; a hanging reconnect; `sscanf` on the Bluetooth task's small stack.
- **Not taken:** cutting the code paths for the newer cores (they keep the files building after a PlatformIO update) and the 8-day store.

## Verification

- Builds: Chimdi's project at 77558f0 plus the five lines, espressif32 6.9.0 and 7.1.3, RAM 17.6 %, flash 31.1 %; the two files alone on 8.0.0 and 9.0.0; no warnings in `transmission.*` with `-Wall -Wextra`.
- PC tests of the real `transmission.cpp` (AddressSanitizer, UBSan), both BLE APIs: about 1,800 checks each, 0 failed. Minute means within 0.09 % of the true means for the panels and 2.4 % for the pulsed servo branch.
- Page: 13 Node tests (incl. the firmware's own stream through the page, the CSV read by the Python reference with the same energies, and `report_results.py --csv` reading the page's CSV); a headless-Chrome check with a simulated board and a fake ThingSpeak (21 checks).
- After the push (commit 94ce1db), in AM's Chrome on his Mac: the page loads from GitHub Pages, the demo connects and fetches its 30 minutes, and Web Bluetooth is available (`navigator.bluetooth.getAvailability()` is true). A POST from the page's origin to the real ThingSpeak bulk-update endpoint, with a deliberately invalid key and no entries, came back as a readable HTTP 401: the browser lets the page forward, and nothing was written. This settles the review's point that forwarding had only been tested against a fake server.
- **Not verified:** anything that needs the board (radio range, the INA219 wiring and addresses, real currents, the advertising packet). These are bench steps B1–B7.

## By AM personally

Taken from the session record: AM's prompts, his answers to the AI's questions, what he approved, and the messages he sent.

- Brought Chimdi's two messages of 1 Dec (13:43 and 13:45: Bluetooth instead of Wi-Fi, and only the `.h` and `.cpp`) into the session.
- Sent the group the morning version himself at 15:13; the AI had left a draft in the message box (1 Dec evening entry).
