# AM figures: files, caption suggestions, sources

Made by `python3 docs/figures/make_am_figures.py` (matplotlib only). Each figure is a 300-dpi PNG and an SVG, drawn 16 cm wide with no text below 10 pt at that width. Place them at 16 cm; do not enlarge or shrink. The script stops with a warning if any text is under 10 pt, leaves the page or overlaps other text.

Replace "X" with the report's figure number. The captions are suggestions: rewrite them in your own words.

## fig_am_datapath_ble (3 Dec: use this one for the single-panel build)

Made by `python3 docs/figures/make_am_datapath_ble.py` (same helpers and checks as below).

**Figure X [AM].** Data path as built for the lab of 3 Dec 2026. Four INA219 sensors (panel 0x43, servo 0x42, sensing circuit 0x41, Nano 0x40, from the labels in CO's code, to be confirmed against the wiring) and the angles from CO's tracking code feed my Transmission task inside CO's firmware. It reads them every 97 ms, keeps one-minute means tagged with the mode (track or fixed) and holds the last 24 h in RAM. The records reach a gateway page in Chrome over Bluetooth LE; the page keeps about 10 days, exports the CSV used for the results in Chapter 4, and forwards each minute to ThingSpeak channel 1. A nightly MATLAB job writes daily results to channel 2, and the phone dashboard recomputes from channel 1 and checks itself against channel 2. The numbered notes say what each failure loses. Built and tested on a PC; not yet run on the board.

| Value in the figure | Source |
| --- | --- |
| four INA219 roles and addresses | `firmware/ble_transmission/lab_3dec/README.md`, "The channel table" (labels in CO's b60595e) |
| task every 97 ms, one-minute means, fresh minute at a mode change, 1440 minutes in RAM | `lab_3dec/tracker_lab/include/transmission.h` (`MinuteStore::CAPACITY`, `MinuteRecord _records[]`), `src/transmission.cpp` |
| live line about once a second, checksummed minute records, commands | `lab_3dec/README.md`, "Lines (fw=ble3)" and "Modes" |
| reconnect every 5 s, `since` for missing minutes, ~10 days kept, upload every 20 s, retry after 40 s doubling to 10 min, forwarding off on HTTP 401/403/404 | `ble/app.js`: `onClosed`, `syncMissing`, `MAX_RECORDS = 15000`, `forwardTick` |
| channels, nightly job at 00:20 UTC | `docs/CONTRACT.md` |

## fig_am_datapath (30 Nov, Wi-Fi and two panels: superseded)

**Figure X [AM].** Data path as built on 30 Nov 2026. Four INA219 sensors and the two angles from CO's tracking code feed my transmission module inside CO's firmware; it samples about ten times a second, averages each minute and queues up to 8 days of records in PSRAM. Records go to ThingSpeak channel 1 by HTTPS every 5 minutes; a nightly MATLAB job writes daily results to channel 2; the phone dashboard recalculates from channel 1 and checks itself against channel 2. The sensor addresses are the default map and are confirmed at bench step D3. The module had passed its PC tests but had not yet run on the board.

## fig_am_tasks

**Figure X [AM].** How the data link shares the ESP32-S3 with the tracking code. Sampling runs in CO's loop on core 1; uploading runs as a separate task on core 0, so a slow or failed upload never delays the servo. The two meet only at a mutex-protected queue. Below: sampling every 97 ms shifts by 15 ms against each 500 ms servo step, so the move current is sampled; a 1 s read would always land on the servo write and miss it. The width of the shaded move is illustrative, not measured.

## fig_am_energy_breakeven

**Figure X [AM].** Modelled, not measured: monthly tracking gain (tracked minus fixed panel at the same tilt; PVGIS 5.3, Guildford, one 5.4 W panel) against the tracker's own modelled consumption in three cases. Case (a), 7.18 Wh/day, is the closest to the build of 30 Nov and breaks even only from May to July. Case (b), 2.87 Wh/day, is the 13 Nov data-link firmware with the servo switched off between moves: March to September. Case (c), 0.49 Wh/day, light sleep, gains in every month. Log scale. Bench step D9 replaces the consumption lines with measured values.

## fig_am_vv

**Figure X [AM].** Verification of requirements F7 to F9 on 30 Nov 2026, by where the test ran. All three pass in simulation on a PC. Only F9 has been checked on the real ThingSpeak service, and only with simulated data. Nothing has been verified on the board; bench steps D1 to D10 are planned for 2–3 Dec.

## Where each number comes from

| Figure | Value | Source |
| --- | --- | --- |
| datapath | 0x41 tracked, 0x40 fixed, 0x42 motor, 0x43 Arduino; "to confirm" | `firmware/integration_chimdi/INTEGRATION.md`, "Sensor map" |
| datapath, tasks | 97 ms sampling, 1-min averages, 8 days in PSRAM, upload every 5 min | INTEGRATION.md "What it does"; `transmission.cpp` (`kSampleMs`, `kCapPsram`) |
| datapath | channel names, public read, nightly job at 00:20 UTC | `docs/CONTRACT.md` 1, 3, 9; `docs/SETUP.md` |
| datapath | dashboard check against channel 2; CSV export to OneDrive | `docs/CONTRACT.md` 6.5; `docs/DMP_v2.md` |
| tasks | core 1 / core 0, mutex, batches of at most 120, 16 s apart, back-off 1/2/4/8/15 min | `transmission.cpp` (`uploader`, `upload_all`, `g_max_batch`); `transmission_format.h` (`backoff_minutes`) |
| tasks | servo 1° step every 500 ms | CO's `main.cpp` (`servo_task = {500, ...}`, in the patch); `docs/team/STATUS_2026-11-30.md` |
| tasks | tracking task every 100 ms | CO's `main.cpp` line 19, `Task<SolarTracker> track_task {100, ...}` (commit 77558f0; checked 30 Nov on branch `am/transmission`) |
| tasks | 1 s read lands on the servo write | `docs/research/review_transmission_2026-11-30.md`, finding M1 |
| tasks | 15 ms shift per servo step | arithmetic: 500 − 5 × 97 |
| tasks | width of the shaded servo move (150 ms) | **Illustrative only.** The move time is bench item M8 |
| energy | monthly gain | `docs/energy/pvgis_Ed_per_kWp_guildford.json` × 5.4 W, tracked minus fixed, read by the script |
| energy | 7.18, 2.87, 0.49 Wh/day and the case names | `docs/energy/power_budget.md` section 1, read by the script |
| energy | break-even months | computed; the script asserts they match the loss months listed in `power_budget.md` (9, 5 and 0 months) |
| energy | "(a) is closest to the build of 30 Nov" | the Ch 2/Ch 5 evidence pack of 30 Nov, point 2 (AI-assisted; taken out of the public repository on 5 Dec) |
| vv | scenario ids, 129 of 129 checks | `docs/VV_RESULTS.md` |
| vv | 176 PC checks, one end-to-end run, D1–D10 | INTEGRATION.md, "Checked so far" and "Bench steps" |
| vv | F9 on real ThingSpeak: 9 of 9 rows, simulated data | `docs/VV_RESULTS.md`, "Other verification" |

## Three things to know before using them

1. **The name "(b) data link as built" is the repository's, and it means the 13 Nov firmware with the servo switched off between moves.** It is not the build of 30 Nov. CO's firmware keeps the servo powered, so case (a) is the nearest. The figure says so on each line.
2. **The 7.18 Wh/day case is a model with an assumed servo standby current** (20 mA; listings give 10 to 40 mA, so 1.2 to 4.8 Wh/day for the servo alone). It also assumes three INA226 sensors and a DS3231, not the four INA219 on the bench.
3. **The S scenarios in the verification figure tested the 13 Nov reference data link** (flash buffer, 15-minute uploads). The module in CO's firmware has its own, smaller test set. The footnote in the figure says this; keep it in the caption or the text.

## Figure for §4.5 (added 5 Dec, evening)

`fig_4_5_energy_balance.png`, drawn by `make_am_energy_balance_4_5.py` (numbers in `fig_4_5_numbers.json`).

**Caption:** "Figure 4.x: Monthly break-even own use against three own-use cases (model). As built (a), the tracker costs more than it gains from October to February. A low-power design (c) stays below the break-even in every month. [AM]"

- Bars: monthly extra energy from tracking ÷ 24 h, from the PVGIS 5.3 PVcalc series for Guildford (fixed flat vs horizontal N–S axis), scaled to 5.4 W. The diamond is §3.1's December value (1.66 Wh/day = 69 mW).
- Lines: (a) as built, servo powered, 205 mW (`docs/team/BENCH_METHOD_REVIEW_5DEC.md` C3); (b) servo gated, 110 mW (report Table 3.1 row (b)); (c) low-power design, 20 mW (`docs/energy/power_budget.md`).
- Model only. Re-run with the measured P_use after E6 (runs 610/611): change case (a) in the script and run `python3 docs/figures/make_am_energy_balance_4_5.py .`
- Known difference: PVGIS gives 1.19–1.23 Wh/day for December where §3.1 gives 1.66; §4.5 states it as model uncertainty.
