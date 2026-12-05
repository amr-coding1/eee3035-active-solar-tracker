# Start here: EEE3035 Group 8, Active Solar Tracker

Everything for the project is in this repository: the tracker firmware, the data link and dashboard, the bench plan, the energy model, the team status, the marks playbook, the report drafts and the AI logs. This page says where we are and where each thing lives. Updated 1 Dec 2026 (AM).

**Live:** [phone dashboard](https://amr-coding1.github.io/eee3035-active-solar-tracker/dashboard/) · [project hub](https://amr-coding1.github.io/eee3035-active-solar-tracker/) · ThingSpeak [raw samples 3578277](https://thingspeak.mathworks.com/channels/3578277) and [daily results 3578278](https://thingspeak.mathworks.com/channels/3578278)

## 5 Dec: current, not power; tools for the test data

Since 3 Dec the tracking gain is taken from the panel **current** (≈ short-circuit current, linear in light), not its power, and the tests follow **Lem's bench procedure and run sheets** (v2, 3 Dec 16:48) on his bench build of Chimdi's firmware, logged over USB serial. On 4 Dec Chimdi added a **×4 current mirror** in front of the panel INA219 (its "power" now reads ≈ 0). New today:

- [`analysis/py/fill_run_sheets.py`](analysis/RUN_SHEETS_FROM_LOGS.md): fills the run sheets straight from the PlatformIO serial logs (keep the log, type `run`/`pos` as in the procedure), so nobody copies numbers by hand. 20 tests.
- [Independent review of the bench method](docs/team/BENCH_METHOD_REVIEW_5DEC.md): predictions confirmed; fix before the runs: PDF case D lamp gain is +78 % (not +49 %), guard part-filled pairs in the sheets, check the mirror's linearity and keep the lamp-0° reading under ~70 mA, add a five-angle pointing check.
- The [Bluetooth page](https://amr-coding1.github.io/eee3035-active-solar-tracker/ble/) and the dashboard have a **current mode** (default): ThingSpeak fields 1–2 carry the panel current in mA ([what changed](ble/CHANGES_CURRENT_MODE.md)).
- `analysis/py/e6_check.py`: the data-path test (E6) evidence → the report's Table 4.a.
- AM's sections (3.2.6, the data-link part of 3.5, 3.6, 4.3.6, Appendix F v3.1, his Table 1.2 row and 5.7.2 reflection) are now in the shared report. 4.3.6 still has `[TBM]` placeholders until E6 runs on the board. The AI-assisted drafts were taken out of `docs/report/` (DMP item 5).

AI log: [5 Dec](docs/AI_LOG_ENTRY_2026-12-05.md).

## 3 Dec: lab kit for the single-panel design

On 2 Dec the group moved to **one panel with a fixed mode and a tracking mode**, with the four INA219s on the panel, the Nano, the servo and the sensing circuit. [`firmware/ble_transmission/lab_3dec/`](firmware/ble_transmission/lab_3dec/README.md) is Chimdi's newest code (b60595e, whose `main.cpp` did not compile) with the Bluetooth link, `mode track` / `mode fixed <deg>`, the new channel map and `sen=` / `m=` in the lines. It builds (espressif32 6.9.0) and passes a PC test of the whole program, but **it has not run on the board**. How to flash it from any laptop: [FLASH.md](firmware/ble_transmission/lab_3dec/FLASH.md); flashing checks and how to tag the runs: [firmware card](firmware/ble_transmission/lab_3dec/LAB_CARD_3DEC.md). **The test method is Lem's** (group chat, 3 Dec 08:18). The [Bluetooth page](https://amr-coding1.github.io/eee3035-active-solar-tracker/ble/) now has *Track the lamp* / *Hold fixed* buttons and saves the mode in its CSV. Tonight's numbers: `python3 analysis/py/single_panel_results.py --csv <page CSV> --out analysis/results/3DEC` ([how](analysis/SINGLE_PANEL.md)). AI log: [3 Dec](docs/AI_LOG_ENTRY_2026-12-03.md).

## 1 Dec: the data link is now Bluetooth, written the way Chimdi asked

Chimdi asked for Bluetooth instead of Wi-Fi and for just the `.h` and `.cpp`, not a rewrite. In the evening he asked for it to be object-oriented: no second INA219, nothing outside a class, a `Transmission` that holds references to the other objects, reads them in `update()` and is scheduled with `Task<>` like the rest. Done: [`firmware/ble_transmission/`](firmware/ble_transmission/README.md). `transmission.h/.cpp` and `ble_uart.h/.cpp` go into his project; it reads the sensors through his `PowerMonitor` (new `getReading()`), with 8 lines in `main.cpp` and a getter in `ServoDriver`. No new library. [`tracker_project/`](firmware/ble_transmission/tracker_project/) is his whole project with it added, and it builds. The board sends its readings over Bluetooth LE to [the Bluetooth page](https://amr-coding1.github.io/eee3035-active-solar-tracker/ble/) (Chrome/Edge; Bluefy on iPhone), which shows them live and forwards each minute to ThingSpeak, so the dashboard, the nightly job and `report_results.py` are unchanged. Builds on espressif32 6.9.0 and 7.1.3, the versions his project builds on. The whole-program PC test (his `setup()` + `loop()`), 377 checks, a ThreadSanitizer run and the page's tests pass; an independent review's findings are fixed. Not yet run on the board. Bench steps: [Bluetooth bench card](docs/team/BENCH_CARD_BLE_2-3DEC.md). The Wi-Fi module stays as the fallback for unattended outdoor runs.

## Where we are (30 Nov)

Eleven days to the report (Fri 11 Dec, 4 pm). The tracker is built and follows the lamp, but it shakes, and no real data has reached the dashboard yet.

1. **The report criteria are out (23 Nov), and the report is bigger than we planned.** The main body is 35–40 pages. Ch 3/4 are individual (about 4 pages each, initials on every block), Ch 2 is 60 % of the group mark, and Ch 5 needs at least 1 page on our AI use. See [the criteria, page budget and plan](docs/team/REPORT_CRITERIA_AND_PLAN.md).
2. **The group runs Chimdi's firmware** ([Chimdi-O/Sun-Tracking-Solar-Panel](https://github.com/Chimdi-O/Sun-Tracking-Solar-Panel)). It tracks the light; the 6 kg·cm servo shakes with the unbalanced panel.
3. **The data link for Chimdi's firmware is written** ([integration](firmware/integration_chimdi/INTEGRATION.md)). Three files plus a few marked lines send the one-minute data to ThingSpeak and the dashboard. It builds on both PlatformIO versions; 176 PC test checks and an end-to-end test pass, and an independent review's findings are fixed. **Not yet run on the board** (bench steps D1–D10, Wed 2 / Thu 3 Dec).
4. **[Review of Chimdi's firmware](firmware/integration_chimdi/REVIEW_77558f0.md).** It builds on Chimdi's laptop but not on a fresh PlatformIO install (the branch pins the version), and `while (!Serial)` blocks power-bank runs (the branch waits at most 10 s). The servo needs a deadband. The servo is already at the middle of the panel, so for the shaking, first test whether it is hunting or the supply. Chimdi's reply is answered at the end of the review.
5. **The cloud side is live and waiting:** ThingSpeak, the nightly MATLAB job (00:20 UTC) and the phone dashboard.
6. **The report is a skeleton** (Lem's .docx, every section "[Write here]"). Drafts are due Fri 4 Dec. The AI-assisted drafts for AM's sections and the Ch 2/Ch 5 evidence pack were taken out of this public repository on 5 Dec (DMP item 5); AM keeps a private copy. AM's sections are now written into the shared report.
7. **Thursday's data goes straight into Chapter 4.** [`report_results.py`](analysis/py/report_results.py) turns the lab runs into the energy table, gains with uncertainty, consumption by state against the model, and five figures, in one command ([worked example on simulated data](analysis/results/EXAMPLE_SIMULATED/results.md)). The [bench card](docs/team/BENCH_CARD_2-3DEC.md) for Wed/Thu fixes the run ids and lamp positions it needs.

Full status, what happened since 19 Nov, owners, to-dos and messages: [docs/team/STATUS_2026-11-30.md](docs/team/STATUS_2026-11-30.md).

## Is it ready end to end?

| Part | State on 30 Nov | Evidence | Still to do |
| --- | --- | --- | --- |
| Tracker firmware (Chimdi's, Nano ESP32) | Tracks the lamp; shakes | Video 27 Nov (group chat) | Hunting-or-supply test, then a deadband ([review](firmware/integration_chimdi/REVIEW_77558f0.md)) |
| Data link inside Chimdi's firmware | Written, builds, tested on a PC | 176 host-test checks; end-to-end PASS; independent review ([integration](firmware/integration_chimdi/INTEGRATION.md)) | Merge with CO; confirm the sensor map; flash; D1–D10 |
| Nightly analysis (MATLAB) | Live on ThingSpeak, 00:20 UTC | Daily rows match the Python reference ([analysis](analysis/README.md)) | Writes zeros until real data arrives |
| Phone dashboard | Live | 32 unit and 9 real-Chrome tests ([dashboard](dashboard/README.md)) | Real data from the board |
| Energy model | Done; modelled, not measured | [Power budget](docs/energy/power_budget.md) | Measured P_use from the own-use channel (3 Dec) |
| Results pipeline for Ch 4 | Written, independently reviewed, tested on simulated data | 76 analysis tests; recovers a simulated session's known k_cal and gains; Monte Carlo agrees with the budget; the review's 2 high and 6 medium findings fixed ([analysis](analysis/README.md), [review](docs/research/review_report_results_2026-11-30.md)) | Run on the 3 Dec data |
| AM's full tracker firmware (19 Nov) | Not adopted; kept as the tested reference | 215 PC tests ([tests](firmware/TESTS.md)) | — |
| Report | Lem's skeleton matches the official structure | [Criteria and plan](docs/team/REPORT_CRITERIA_AND_PLAN.md) | Agree the split; drafts Fri 4 Dec; upload Fri 11 Dec |
| Minutes, action log, AI log | Behind: no minutes for 25/11, 26/11; 6 AI-usage entries | Notion | Back-fill this week; everyone logs their AI use |

## What we've done

| Date | What | Where |
| --- | --- | --- |
| 1 Dec | Bluetooth data link for Chimdi's firmware (two files), the Bluetooth page (live view, CSV, forwarding to ThingSpeak), Bluetooth bench card | [Firmware](firmware/ble_transmission/README.md), [page](https://amr-coding1.github.io/eee3035-active-solar-tracker/ble/), [bench card](docs/team/BENCH_CARD_BLE_2-3DEC.md) |
| 30 Nov, evening | Results pipeline for Ch 4 with uncertainty budget and figures; bench card for 2–3 Dec; AM's sections v4, viva Q&A, four report figures; Ch 5 AI-evaluation draft | [Pipeline](analysis/py/report_results.py), [bench card](docs/team/BENCH_CARD_2-3DEC.md); drafts taken off the repo on 5 Dec |
| 30 Nov | Data link for Chimdi's firmware (drop-in transmission, tests, bench steps), review of his code, official report criteria with a page budget and plan, report drafts and evidence pack | [Integration](firmware/integration_chimdi/INTEGRATION.md), [plan](docs/team/REPORT_CRITERIA_AND_PLAN.md), [status](docs/team/STATUS_2026-11-30.md) |
| 23–29 Nov | Report criteria released; prototype built (25 Nov); Chimdi's firmware tracks but shakes (27 Nov); printed sunflower tower (29 Nov) | Group chat, SurreyLearn |
| 19 Nov, evening | Everything gathered in this repo: team status, marks playbook, report draft, this page | This page |
| 19 Nov | Tracker firmware (transmission, sensing, servo, control), servo update, V_supply rename, energy model with the servo, Wednesday bench plan; pushed to GitHub | [firmware/tracker](firmware/tracker/README.md), [runbook](docs/BENCH_RUNBOOK_26NOV.md) |
| 19 Nov | Parts arrived; subsystems picked in the group chat | [Status](docs/team/STATUS_2026-11-19.md) |
| 19 Nov, morning | Energy model redone bottom-up; ThingSpeak write keys renewed; nightly job writing to channel 2 | [Power budget](docs/energy/power_budget.md) |
| 17 Nov | BOM ordered (£120.27 of £125); P_use agreed as everything the tracker draws | Notion (BOM) |
| 13 Nov | Data link, nightly MATLAB job and dashboard built and tested; dashboard live; data host changed to ThingSpeak | [Contract](docs/CONTRACT.md), [V&V](docs/VV_RESULTS.md), [decision matrix](docs/decisions/data_host_matrix.md) |
| 12 Nov | Design-brief feedback: 82/100, with project management and risk at 11/20 | [Marks playbook](docs/team/MARKS_PLAYBOOK.md) |
| 3 Nov | Design brief submitted | SurreyLearn |

## Next steps

| When | Who | What |
| --- | --- | --- |
| Tue 1 Dec | LA + all | Agree the section split, page budget and editor ([plan](docs/team/REPORT_CRITERIA_AND_PLAN.md)); back-fill the minutes for 25/11 and 26/11 |
| Tue 1 Dec | CO + AM | Review and merge the data link (`am/transmission`); fixes from the review |
| Tue 1 Dec | CH | Balance the panel; re-test the shaking; ask Lawrence for a metal-gear servo from stock |
| Wed 2 Dec | CO + AM | Flash; bench steps D1–D6 and the zero check ([bench card](docs/team/BENCH_CARD_2-3DEC.md)) |
| Thu 3 Dec | All | Calibration run 900, tracking runs 1–2, Wi-Fi-off run 11 (then 901 and 3 if time), on the power bank; minutes. Same day: `report_results.py` |
| Fri 4 Dec | Everyone | First drafts in the .docx, own words, initialled |
| Tue 8 Dec | LA | Results freeze |
| Fri 11 Dec | Everyone | Upload "Group 8 Final Group Report.pdf" before 4 pm |
| Mon 25 Jan | All | Presentation (≤15 min) + 5 min dashboard demo; peer marking by 12:00 |

## Where everything is

**Team**

- [Team status, 30 Nov](docs/team/STATUS_2026-11-30.md): TL;DR, what happened since 19 Nov, what is built, AM's to-dos, messages
- [Report criteria (23 Nov) and plan to 11 Dec](docs/team/REPORT_CRITERIA_AND_PLAN.md): marks map, page budget, proposed section split, risks
- [Team status, 19 Nov](docs/team/STATUS_2026-11-19.md): BOM against the block diagram (older)
- [Marks playbook](docs/team/MARKS_PLAYBOOK.md): how the marks work, what the report is marked on, page budget, brief feedback mapped to fixes, lab plan, presentation, decisions

**Firmware**

- **[Data link for Chimdi's firmware](firmware/integration_chimdi/INTEGRATION.md)** (the group's firmware): drop-in `transmission.h/.cpp`, bench steps D1–D8, [patches](firmware/integration_chimdi/patches), [review of his code](firmware/integration_chimdi/REVIEW_77558f0.md)
- [Tracker firmware](firmware/tracker/README.md): wiring, servo switch, serial commands, first power-up. Start here for Wednesday.
- [Firmware overview](firmware/README.md) · [interface between control and the data link](firmware/INTERFACE.md) · [tests and results](firmware/TESTS.md)
- Pins and settings: [`firmware/tracker/config.h`](firmware/tracker/config.h)

**Bench tests**

- [Bench runbook, 25–26 Nov](docs/BENCH_RUNBOOK_26NOV.md) (W1–W8, S1–S7, M0–M13) · [one-page bench card](docs/BENCH_CARD_26NOV.md)

**Data link, cloud and dashboard**

- [Data contract v1.5](docs/CONTRACT.md): the one specification every part follows
- [Set-up](docs/SETUP.md) · [V&V results](docs/VV_RESULTS.md) · [end-to-end results](tests/e2e/results/e2e_summary.md)
- [Dashboard](dashboard/README.md) · [analysis (MATLAB, Python)](analysis/README.md) · [report figures](analysis/figures)

**Energy**

- [Power budget and break-even](docs/energy/power_budget.md) · [net gain by month](docs/energy/net_gain_by_month.md) · [figures](docs/figures)

**Report**

- AM's sections (3.2.6, 3.5 data link, 3.6, 4.3.6, Appendix F) are in the shared report. The AI-assisted drafts behind them and the Ch 2/Ch 5 evidence pack were taken out of this public repository on 5 Dec; the prompts and outputs stay in the AI logs below.
- [AM's report plan](docs/REPORT_PLAN_AM.md)
- [Data-link objectives, traceability and FMEA](docs/AM_OBJECTIVES_FMEA.md) · [data management plan v2](docs/DMP_v2.md) · [data-host decision matrix](docs/decisions/data_host_matrix.md)

**AI logs** (verbatim prompts and what was checked)

- [13 Nov](docs/AI_LOG_ENTRY_2026-11-13.md) · [19 Nov, morning](docs/AI_LOG_ENTRY_2026-11-19.md) · [19 Nov, afternoon](docs/AI_LOG_ENTRY_2026-11-19b.md) · [19 Nov, evening](docs/AI_LOG_ENTRY_2026-11-19c.md) · [30 Nov](docs/AI_LOG_ENTRY_2026-11-30.md)

**Outside this repo**

- [Chimdi's firmware repo](https://github.com/Chimdi-O/Sun-Tracking-Solar-Panel) (the code on the tracker)
- The group chat (WhatsApp) and the [Notion workspace](https://fishy-canoe-485.notion.site/EPS-YR3SEM1-3ebf4629be36801c8fabcd4547e0255c): minutes, action log, AI-usage database, block diagram, BOM
- LA's final report draft (.docx on OneDrive)
- SurreyLearn (university login): briefs, slides, sample reports, submission folders
- AM's appendices draft (.docx) and the 19 Nov evidence pack (.zip) were shared in AM's AI chat (not in this repository)

## Rules

- **This repository is public.** Anyone can read it, including the drafts and marks in `docs/`.
- **Never commit keys or passwords.** Wi-Fi and ThingSpeak keys go in `secrets.h`, which git ignores; on the board they are typed with the `keys` command.
- **Log AI use verbatim:** prompt, raw output, how you checked it and what you changed. Vlad checks the AI log strictly.
- **Own your subsystem's code.** `sensing`, `servo` and `control` are starter code for CO and CH: change them, test them, and say what you changed in the commit message.
