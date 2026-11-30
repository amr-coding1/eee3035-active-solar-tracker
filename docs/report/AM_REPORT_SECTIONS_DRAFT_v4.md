# EEE3035 Group 8 – AM report sections (draft v4)

> **AI-assisted draft v4 (Claude Fable 5.2 + Opus 5.5, 30 Nov 2026). AM must rewrite in his own words, verify every number, and log this use; keep this file as the pre-final draft (Surrey B2: drafts may be requested).**

Replaces [draft v3](AM_REPORT_SECTIONS_DRAFT_v3.md). Structure follows the criteria of 23 Nov: Chapters 3 and 4 are individual, about 4 pages per student, and every block carries initials. Section numbers follow LA's skeleton; figure and table numbers are provisional until LA fixes the group numbering.

**How to read the numbers**

| Label | Meaning |
| --- | --- |
| *model* | Calculated from PVGIS and datasheets. Not a measurement. |
| *PC test* | Run on a PC against a mock ThingSpeak. Checks logic, not hardware. |
| `[TBM:key]` | To be measured. `key` is an output of `analysis/py/report_results.py`; paste the value it prints. |
| `[AM: …]` | AM must supply, confirm or measure by hand (not a pipeline output). |

At 30 Nov nothing in this draft has been measured on the board. No placeholder may survive into the report. If a value cannot be measured, delete the sentence; do not estimate it.

**Word count** (prose only; tables, captions, headings and bracketed notes excluded; one alternative of each pair; numbers and symbols count as words; recounted by script on 30 Nov after the 4.5 changes for `report_results.py`)

| Part | Section | Words |
| --- | --- | --- |
| A | 3.1 Energy Model (E0) [AM] | 390 |
| A | 3.2.6 Data Host [AM] | 241 |
| A | 3.5 Firmware – data link [AM] | 600 |
| A | 3.6 Data Pipeline and Dashboard [AM] | 290 |
| A | 4.3.6 Data Path [AM] | 328 |
| A | 4.5 Energy Gained vs Energy Cost [AM] (one outcome kept) | 544 |
| A | **Part A total** | **2,393**: about 90 over the 1,900–2,300 target; take it out of 3.5 or 4.5 when rewriting. Plus 4 figures and 3 tables ≈ 4.5 pages |
| B | Chapter 5 individual reflection | 245 |

The counts include the sub-objective statements, verdict lines and the MoSCoW line; where alternatives are offered (4.3.6, 4.5), one is counted.

Figures and tables in Part A: Fig. 3.1 `fig_am_energy_breakeven`, Fig. 3.2 `fig_am_datapath`, Fig. 3.3 `fig_am_tasks`, Fig. 4.1 `fig_am_vv`; Table 3.1 (host decision matrix), Table 3.2 (FMEA excerpt), Table 4.1 (measured energy). `data_host_radar` and the full matrix go to Appendix G. Figures are expected in `docs/figures/`. If the pages run over, Table 3.2 is the first candidate to shrink to three rows. After the lab, `analysis/py/report_results.py` also draws `fig_r1_gain_by_run`, `fig_r2_puse_by_state` and three more (Appendix, or an optional Fig. 4.2 if a page is free).

**Lecture tools used visibly** (design-brief feedback of 12 Nov): weighted decision matrix with sensitivity check (3.2.6, Table 3.1); FMEA with RPN (3.5, Table 3.2); MoSCoW (3.5); Technology Readiness Level (4.3.6); one standard, IEC 61724-1 [24] (4.5); measurement uncertainty to the GUM [13] (4.5).

---

# Part A – Chapters 3 and 4

## 3.1 Energy Model (E0) [AM]

**Sub-objective AM-1.** By 19 Nov, calculate for each month how much energy the tracker may consume before it cancels its own gain, for the group's 5.4 Wp panel at Guildford; by the 3 Dec lab, measure the tracker's consumption by state and explain any difference from the model above ±20 %. `[AM: make this wording match your goals in the Chapter 1 table.]`

**Method.** Net gain is (E_tracked − E_fixed − E_use) / E_fixed. It is positive only while E_use stays below E_tracked − E_fixed, the break-even budget. Monthly yields for a fixed panel and a single-axis tracker came from PVGIS 5.3 [6], scaled to 5.4 Wp. The fixed reference has the tracker's tilt deliberately: against a flat panel the November "gain" is +146 %, mostly tilt. Consumption is a bottom-up sum of datasheet currents [7], [9]–[12] at the 5 V feed, weighted by the time spent in each mode.

**Figure 3.1 [AM]. Modelled monthly tracking gain (the break-even budget) against three consumption cases, with the months in which each case breaks even (model; PVGIS inclined-axis tracker against a fixed panel at the same tilt).** `fig_am_energy_breakeven`

**Findings (all model).** Tracking adds +29 % over the year but only +12 % in December, when about 64 % of the light at Guildford is diffuse [6]. The December budget is therefore 0.70 Wh/day, a mean of 29 mW; June allows 7.61 Wh/day. Figure 3.1 plots three cases:

- always awake, Wi-Fi on, servo powered, 7.18 Wh/day: a loss in nine months, −18 % over the year;
- radio and servo off when idle, 2.87 Wh/day: a loss from October to February, +10 % over the year;
- light sleep, 15-minute uploads, 0.49 Wh/day: a gain in every month, +4 % in December.

An awake ESP32-S3 draws 22–36 mA with its radio idle [7], which alone exceeds the December budget. A servo left powered costs 1.2–4.8 Wh/day in standby (10–40 mA; listings disagree [12]), whereas 31 moves a day cost about 4 mWh. The parts that run all day decide the result, not the movement; published prototypes subtract motor energy only [4], [5].

**Design consequence.** Target: P_use ≤ 22.5 mW (0.54 Wh/day), the December budget divided by 1.3, so a 30 % overrun still breaks even.

**Limitations.** PVGIS assumes maximum-power operation and full axis travel; our panels drive fixed 15 Ω loads and the prototype moves about ±45° `[AM: confirm the axis geometry with CH]`. A re-run on 30 Nov gave a December budget between 0.43 Wh/day (vertical axis) and 0.81 Wh/day (inclined) [6], so 0.70 is a mid-range value.

**Verdict against AM-1.** Model delivered on 19 Nov. It changed the group's question from "does it gain?" to "below what consumption, and in which months?". The measured half is in section 4.5.

## 3.2.6 Data Host [AM]

**Sub-objective AM-2.** By 13 Nov, choose a host that is free, accepts authenticated HTTPS writes and supports the group's MATLAB analysis, and show that the choice does not depend on the weights I picked.

The design brief named Supabase. I compared five hosts in a weighted decision matrix (Table 3.1). The weights come from the client brief (free, secure, timed transmission), requirements F7–F9 and LA's decision to analyse in MATLAB.

**Table 3.1 [AM]. Weighted decision matrix for the data host (scores 1–5). Adafruit IO (3.05) and Google Sheets (2.55) ranked lowest; full matrix and spider plot in Appendix G.**

| Criterion | Weight | ThingSpeak | Supabase | Firebase |
| --- | --- | --- | --- | --- |
| Free, HTTPS, authenticated writes | 0.20 | 5 | 4 | 4 |
| Built-in analysis and charts | 0.20 | 5 | 2 | 1 |
| Back-fill with device time stamps (F7) | 0.15 | 4 | 5 | 4 |
| ESP32 effort and team familiarity | 0.15 | 5 | 3 | 4 |
| Free-tier capacity and retention | 0.10 | 4 | 5 | 4 |
| Governance: region, export, deletion | 0.10 | 3 | 5 | 3 |
| Phone access: public read, embeds | 0.10 | 5 | 4 | 4 |
| **Weighted total** | 1.00 | **4.55** | **3.80** | **3.30** |

**Sensitivity check.** Weights are a judgement, so I tested them. Scaling each weight by 0.5, 1 or 1.5 independently gives 2,187 combinations; ThingSpeak ranks first in 2,184 and Supabase in three. Moving every score by −1, 0 or +1 at random (20,000 draws) leaves ThingSpeak first in 95.8 %.

**Trade-off accepted.** Supabase is better on governance: it offers a London region, while ThingSpeak stores data in the United States. I accepted this because the channels hold no personal data, and mitigated it with a weekly CSV export to University OneDrive. Reads are public, because a private channel would put a read key inside a public web page, which protects nothing. Writes need a key held only by the device and the MATLAB job. One record a minute uses about 18 % of the free allowance of 3 million messages a year [15].

**Verdict against AM-2.** Met on 13 Nov. The matrix was produced with AI help on the day the host changed, so it tests the decision and did not originate it. `[AM: re-score the matrix by hand and state whether the winner changed.]`

## 3.5 Firmware – data link [AM]

**Sub-objective AM-3.** By the 3 Dec lab, add data transmission to the group's firmware so that every one-minute record reaches ThingSpeak in the agreed format, changing fewer than 20 lines of CO's code and never blocking his control loop.

**Requirements, prioritised (MoSCoW).** *Must:* one-minute records with UTC time stamps, authenticated HTTPS writes, own-use power measured, control loop never blocked. *Should:* seven days of outage buffered (F7); two independent calculations. *Could:* survive a reboot; light sleep. *Won't, in this project:* private channels or user accounts. `[AM: drafted 30 Nov from F7–F9; confirm it is how you would rank them.]`

**Why a module and not my firmware.** By 19 Nov I had a complete tracker firmware, written with AI agents and passing 215 PC tests. CO's firmware was tracking on the prototype by 25 Nov [23]. The group adopted his, correctly: it was proven on hardware and mine was not. His had no transmission, so on 30 Nov I re-scoped to what LA had requested: one `transmission.h/.cpp` pair that drops into his project. It adds 11 lines to his `main.cpp`, changes one, adds one getter and pins the platform version, each marked `[AM]`. Data contract v1.5 is unchanged on the wire, so the dashboard and MATLAB job work unmodified; my first firmware became the test rig [22].

**Figure 3.2 [AM]. Data path from the power monitors to the phone.** `fig_am_datapath`

**Figure 3.3 [AM]. The two tasks and their timing: CO's control loop with 97 ms power sampling on one core, the uploader on the other; 97 ms samples against the 500 ms servo step.** `fig_am_tasks`

**Design (Figures 3.2 and 3.3).** The module reads the INA219 monitors (both panels and the tracker supply) every 97 ms, averages each UTC minute into one record and queues it. A task on the second processor core uploads the queue over HTTPS every 5 minutes, so CO's loop never waits for the network. The server certificate is always verified against a pinned DigiCert root.

Four trade-offs:

- **97 ms, not 1 s.** My first version sampled once a second, in step with the 500 ms servo step. An independent review showed that each read would fall just after a servo command, before the motor drew current, so P_use would read low and net gain high. Because 97 and 500 share no factor, the samples drift through every phase of the servo step within a minute.
- **Queue in PSRAM, not flash.** Eight days fit in the board's PSRAM (12 hours in ordinary RAM as a fallback). This covers F7's seven days of outage without adding a file system to CO's project, but a reboot loses unsent records.
- **Clock from NTP only.** With no clock module fitted, logging starts after the first connection (fault code 4 once per boot): a wrongly dated sample is worse than a missing one.
- **Wi-Fi kept connected by default.** Phone hotspots stop advertising soon after their last client leaves, so cycling the radio would make uploads unreliable. The cost is modem-sleep current all day; switching off instead costs about 4.2 J per upload, 0.34 Wh/day at 5-minute uploads (model). The bench measures both.

**Risk.** Table 3.2 is an excerpt of my failure mode and effects analysis of 13 Nov, which decided which faults got a mitigation and a test.

**Table 3.2 [AM]. FMEA excerpt for the data link. S severity, O occurrence, D difficulty of detection, each 1–10; RPN = S × O × D. "After" scores are those of 13 Nov for the reference design.** `[AM: re-score the first two rows for the as-built tracker: Wi-Fi is kept on, and the queue is lost on reboot.]`

| Failure mode | Effect | S × O × D = RPN | Mitigation | RPN after |
| --- | --- | --- | --- | --- |
| Processor's own current cancels the gain | Net gain negative | 9 × 7 × 4 = 252 | Measure P_use at 97 ms; sleep and radio policy (3.1) | 72 |
| Wi-Fi or hotspot unavailable for days | Gap in results; F7 fails | 8 × 6 × 3 = 144 | 8-day queue, back-fill, nightly rewrite of nine days | 32 |
| One bad record makes the server reject a batch | Queue blocked permanently | 9 × 3 × 7 = 189 | Strictly increasing time stamps; halve a rejected batch, drop only the bad record | 27 |
| Write key leaked | Anyone can write false data | 8 × 3 × 6 = 144 | Key typed at the bench, stored on the device, never printed or committed | 24 |
| Simulated data mistaken for real | False conclusion in the report | 9 × 3 × 3 = 81 | Flag on every simulated sample; channel cleared before real runs | 9 |

**Verification before hardware.** The module builds without warnings on PlatformIO espressif32 6.9.0 and 8.0.0. 176 PC test checks cover the record format, minute averaging, queue and fault-code priority. An end-to-end run stored 120 minutes on a mock server, with energies within 0.02 % of values summed independently from the 1 Hz input. An independent review by a second AI agent found no high, 7 medium and 21 low issues; M1, M2, M4, M6 and M7 are fixed, the sensor map (M3) awaits the bench, and M5 led to the Wi-Fi default. No test exercises the Wi-Fi, TLS or sensor code: that needs the board.

**Verdict against AM-3.** Met on a PC at 30 Nov; hardware result in section 4.3.6.

## 3.6 Data Pipeline and Dashboard [AM]

**Sub-objective AM-4.** By 10 Dec, show tracked, fixed and own-use energy and the gross and net gain on a phone, calculated by two independent routes that must agree on every complete day.

**What is sent, and why it is stored twice.** Each minute the device sends tracked, fixed and own-use power, panel and sun angle, supply voltage, a sequence number and a status string (state, run, panel, fault code). Records wait on the device so that an outage loses nothing, and live online so that analysis and display do not depend on the device (Figure 3.2).

**Two calculations that check each other.** A nightly MATLAB job on ThingSpeak [16], [17] writes daily energies, gross gain, net gain and completeness for the last nine complete days to a second channel. The dashboard, a static web page, recalculates them in the browser from the raw channel and shows a "MATLAB check" column. Agreement means energies equal to three significant figures, gains to one decimal place and an identical sample count. The two share a data contract but no code, so a paging, duplicate-handling or arithmetic fault in either shows as a mismatch. The check cannot detect a wrong sensor reading, because both routes start from the same records.

The nine-day window came from a test: the first version rewrote seven days while the device buffered eight, so a day back-filled after a long outage stayed wrong permanently.

**Data integrity.** Duplicates are removed by sequence number and time stamp together. Unknown values are omitted, never sent as zero. Simulated samples are flagged, and the raw channel is cleared before real runs `[AM: date cleared]`.

**Verdict against AM-4.** Running on the real ThingSpeak service since 13 Nov, but with simulated data only. Hardware result in section 4.3.6.

## 4.3.6 Data Path [AM]

**Figure 4.1 [AM]. Verification matrix for F7–F9 at three levels: PC simulation, the real ThingSpeak service, and the board.** `[AM: regenerate after the bench so the last two columns show results, not "not yet".]` `fig_am_vv` (full table in Appendix `[AM: letter]`)

**Method.** Each requirement was tested at three levels: on a PC in virtual time against a mock ThingSpeak, on the real service, then on the tracker. PC tests show that the logic meets the target; they say nothing about Wi-Fi, TLS, timing or the sensors, so Figure 4.1 keeps the levels apart.

**PC-test results.** The reference design passed 129 of 129 end-to-end checks on 13 Nov, including a 7.5-day virtual outage with 0 of 11,535 minutes missing and a worst delay to the server of 14 min 20 s (target 16 min). The module on the prototype passed its 176 checks and one end-to-end run.

**Bench results.** The first real record reached ThingSpeak at `[TBM:first_upload_utc]`. Over the runs of `[AM: dates]`, `[TBM:uploads_ok]` uploads succeeded and `[TBM:n_records]` one-minute records were stored; `[TBM:completeness_pct]` % of the minutes inside the runs (between the start and end times in the lab notes) arrived, against the F7 target of 99 %. `[AM: one sentence each, only if done: hotspot-off test (hours off, records lost); 10 minutes on the power bank (D8); clock error in seconds; two phones showing the same figures; first night on which the dashboard and MATLAB agreed.]`

**What the tests found.** Testing the whole chain found defects that reading the code had not: the seven-day rewrite window (section 3.6), and an uploader that stayed at one record per request after one rejected batch. The independent review found the sampling fault of section 3.5, which would have biased the headline number without raising a fault code. `[AM: add any defect found at the bench, with its cause.]`

**Limitations.** F7 asks for more than seven days offline. The module meets that for Wi-Fi outages but does not survive a reboot, after which it logs nothing until the hotspot returns. I accepted this: porting the flash buffer to CO's build was untested, and with two labs left a first real upload was worth more. Completeness above is measured over hours, not the 24 hours the target specifies `[AM: delete if a 24 h run was done]`. One question is open: whether ThingSpeak rejects a record whose time stamp it already holds `[AM: result of sending one small batch twice to a test channel, or leave as open]`.

**Readiness.** *(Keep one.)*

> **(E) Ran on the bench.** The data link is at Technology Readiness Level 5: validated on the integrated tracker in the laboratory under a lamp. TRL 6 needs an unattended outdoor run of several days.
>
> **(F) Did not run on the bench.** The data link is at Technology Readiness Level 4: validated in the laboratory against a mock server and the real ThingSpeak service with simulated data, but not on the integrated tracker.

**Verdict against AM-3 and AM-4.** `[AM: write after the bench. State which targets passed on hardware, which failed and why.]`

## 4.5 Energy Gained vs Energy Cost [AM]

The design-brief feedback asked whether the panel can pay for its own movement. AM-1 makes that a test: **it does when E_tracked − E_fixed > E_use.**

**Method.** The pipeline removes duplicates and sums the one-minute mean powers over a run to give E_tracked, E_fixed and E_use. Two "identical" hobby panels can differ by more than the December tracking gain, so calibration runs (900–999) were made with both panels fixed side by side under the same lamp positions. Their ratio k_cal = E_tracked / E_fixed captures every difference between the two measurement paths (panel, load resistor, shunt, INA219 gain), and every gain uses E_tracked / k_cal. Calibrating once with each panel on the tracker mount also splits k_cal into a panel part and a channel part. IEC 61724-1 [24] counts both measurement uncertainty and the monitoring equipment's own consumption as part of PV monitoring.

**Uncertainty.** Following the GUM [13], the contributions combine in quadrature (budget in Appendix `[AM: letter]`). The calibration contributes the scatter of the tracked/fixed ratio between blocks of each calibration run (Type A), and the change of that ratio with light level, because a fixed load can make it depend on irradiance. The INA219 current, voltage and shunt errors (0.5 %, 0.5 % and 1 % [11], rectangular) cancel in the gross gain through k_cal but remain in E_use, measured on a different channel. The INA219 offsets were measured with no current and subtracted, leaving one 0.1 mA step `[AM: or, if not measured: up to 200 µV across the 0.1 Ω shunt [11]]`. The scatter between tracking runs completes the budget. The expanded uncertainty is U = k u_c at about 95 % coverage, with k from the t-distribution for the effective degrees of freedom. `[AM: read the shunt value off the board. k_cal (panel factor) and the coverage factor k are different symbols.]`

**Decision rule, fixed before the runs.** The objective is confirmed for a run if the net gain minus its uncertainty is above zero, refuted if the net gain plus its uncertainty is below zero, and undecided otherwise.

**Table 4.1 [AM]. Measured energy per run (lamp, 15 Ω loads). Gains use E_tracked / k_cal, with k_cal = `[TBM:k_cal]`; ± is the expanded uncertainty U at about 95 % coverage, which for a single run leaves out the scatter between runs.**

| Run | Minutes | E_tracked (Wh) | E_fixed (Wh) | E_use (Wh) | Gross gain (%) | Net gain (%) |
| --- | --- | --- | --- | --- | --- | --- |
| `[AM: run no., lamp positions]` | `[TBM:n_minutes]` | `[TBM:E_trk_Wh]` | `[TBM:E_fix_Wh]` | `[TBM:E_use_Wh]` | `[TBM:gross_pct]` ± `[TBM:gross_u95]` | `[TBM:net_pct]` ± `[TBM:net_u95]` |
| All tracking runs | `[TBM:n_minutes]` | `[TBM:E_trk_Wh]` | `[TBM:E_fix_Wh]` | `[TBM:E_use_Wh]` | `[TBM:gross_pct]` ± `[TBM:gross_u95]` | `[TBM:net_pct]` ± `[TBM:net_u95]` |

**Results.** Over all tracking runs the gross gain was `[TBM:gross_pct]` ± `[TBM:gross_u95]` % and the net gain `[TBM:net_pct]` ± `[TBM:net_u95]` %. The tracker's mean consumption by state (tracking, moving, idle) was `[TBM:P_use_mW_by_state]` mW, and the mean absolute following error (the tracker's own sun estimate minus the panel angle) `[TBM:mae_deg]`°. `[AM: one sentence on Wi-Fi kept on against off, from D9, with both values.]`

**Model against measurement.** The modelled case closest to the as-built tracker (servo always powered, Wi-Fi connected) is case (a), 299 mW. The measured mean was `[TBM:P_use_mean_mW]` ± `[TBM:P_use_u95_mW]` mW, `[TBM:model_ratio]` times the model, against the ±20 % acceptance of AM-1. `[AM: if outside ±20 %, give the cause you found.]`

**What the result means.** *(Keep one of A or B, and one of C or D.)*

> **(A) Net gain positive under the lamp.** Under the lamp the tracker returned more than it consumed: the net gain stayed above zero after subtracting its uncertainty, so the criterion is met for these runs.
>
> **(B) Net gain negative under the lamp.** Under the lamp the tracker consumed more than tracking returned: the net gain stayed below zero even after adding its uncertainty, so the criterion is not met for these runs. The gross gain shows that the mechanism works; the electronics' own consumption removes it.

> **(C) Consumption within the December budget.** The measured mean consumption of `[TBM:P_use_mean_mW]` mW is below the 29 mW December budget of section 3.1, so the model predicts a net gain in every month. `[AM: state the margin and whether it survives the uncertainty on E_use.]`
>
> **(D) Consumption above the December budget.** The measured mean consumption of `[TBM:P_use_mean_mW]` mW is `[TBM:dec_budget_ratio]` times the 29 mW December budget of section 3.1, so in an average Guildford December this tracker would lose energy. The months whose budget exceeds it (Figure 3.1): `[TBM:breakeven_months]`. The loss comes from parts that run all day, not from movement: moving accounts for `[TBM:movement_share_pct]` % of the consumption.

**Limits of the evidence.** Lamp runs verify the mechanism and measure consumption; they give no yearly yield. With no diffuse light, lamp positions of our choosing and a 15 Ω load (power roughly proportional to irradiance squared in dim light [14]), the figure is "gain into 15 Ω", not comparable with PVGIS. Under overcast a tracker gains almost nothing and still pays E_use [3].

**Recommendation (model, untested).** Balance the panel, switch the servo off between moves, and put the processor into light sleep between samples: section 3.1 predicts 0.49 Wh/day and a gain in every month.

**Verdict against AM-1.** `[AM: one sentence: confirmed, refuted or undecided under the lamp; which months the model predicts for the measured consumption.]`

---

# Part B – Chapter 5: individual reflection [AM]

`[AM: this must be yours. The text below only arranges facts found in the repository; replace it.]`

### 5.x Individual reflection [AM]

**Went well.** Fixing the data contract early meant that the firmware, the MATLAB job and the dashboard could each be tested against one reference, and that changing firmware on 30 Nov did not touch the dashboard. The energy model changed the group's central question before any hardware existed.

**What I would do differently.** I built a whole tracker firmware before the group had agreed who owned firmware. It passed 215 PC tests and was not adopted. I should have agreed the interface with CO in the week of 19 Nov, built only the transmission module, and put it on the real board in the first week one was available: at 30 Nov nothing of mine had run on hardware. I also relied on tests written by the same AI that wrote the code; a second reviewer then found five measurement faults those tests had passed. `[AM: your attendance and its effect on the group, in your own words, checked against the minutes.]`

**Advice to another group.** Agree subsystem owners and interfaces before anyone writes code. Measure the electronics' own consumption in week one, because at this panel size it decides the result. Treat AI output as a draft from a colleague who is often wrong and never says so.

**Personal goals.** `[AM: goal 1, e.g. a working path from tracker to phone]`: `[met / partly / not, with section]`. `[AM: goal 2, e.g. show whether the tracker pays for itself]`: `[ ]`. `[AM: goal 3, a skill goal with a date]`: `[ ]`. These must match the Chapter 1 table; they were not found in any file.

**Personal project management.** I planned against dated objectives (AM-1 to AM-4) and kept three records: the repository commit history, the App/Website progress log in Notion, and an AI log for each session (13, 19 and 30 Nov). `[AM: add hours, and say what you changed after each lab.]`

### Personal PM evidence [AM] (for an appendix, or to support the paragraph above)

| Evidence | Where | What it shows | Gap to close before 11 Dec |
| --- | --- | --- | --- |
| Commit history | GitHub [22]; branch `am/transmission` on CO's repository [23] | What was delivered and when | The public history shows commits on 19 and 30 Nov only. Commit bench work on the day it is done, so the record covers the labs |
| Notion progress log | App / Website log; Action Log | Planned actions with owners and dates | The 30 Nov entries were inserted by the AI with AM's approval. Add your own entries for 3 and 10 Dec |
| AI logs | `docs/AI_LOG_ENTRY_2026-11-13.md`, `-19`, `-19b`, `-19c`, `-30` | Prompt, output, errors found, verification | "By AM personally" and "Adaptation" are empty in every entry. Export full transcripts for the appendix |
| Objectives and risk | `docs/AM_OBJECTIVES_FMEA.md` (O1–O7, 13 Nov) | Dated objectives and an FMEA before building | State in the report that O1–O7 were re-scoped to AM-1 to AM-4 on 30 Nov, and why (below) |
| Reviews given | `firmware/integration_chimdi/REVIEW_77558f0.md` | Eight points on CO's firmware, with code | Record which CO accepted |

### Verdict table: AM-1 to AM-4 [AM]

Status at 30 Nov. Update after the bench; "met" needs hardware evidence wherever the objective names hardware.

| Objective | Test | Evidence | Status at 30 Nov |
| --- | --- | --- | --- |
| **AM-1** Monthly break-even budget by 19 Nov; consumption measured by state and compared with the model (±20 %) by 3 Dec | Model reproduces all 72 cells of the earlier monthly table; bench D9 and Table 4.1 | 3.1, Fig. 3.1; 4.5 `[TBM:P_use_mW_by_state]`, `[TBM:net_pct]` ± `[TBM:net_u95]` | **Partly**: model delivered; no measurement yet |
| **AM-2** Free, authenticated, MATLAB-capable host chosen by 13 Nov, robust to the weights | Weight sensitivity (2,187 cases) and score sensitivity (20,000 draws) | 3.2.6, Appendix G | **Met**, pending AM's hand re-score |
| **AM-3** Every one-minute record reaches ThingSpeak in the contract format by 3 Dec; fewer than 20 lines of CO's code changed; control loop never blocked | Two platform builds; 176 PC checks; end-to-end run; independent review; bench D1–D10 | 3.5; 4.3.6 `[TBM:first_upload_utc]`, `[TBM:uploads_ok]`, `[TBM:completeness_pct]` | **Partly**: passes on a PC; not yet run on the board. Does not survive a reboot (known limitation) |
| **AM-4** Energies and gains on a phone by 10 Dec, by two independent calculations that agree on every complete day | "MATLAB check" column; two-phone test | 3.6; 4.3.6 `[AM: first real night of agreement]` | **Partly**: agrees on simulated data (5 of 5 days; 8 of 8 after back-fill); no real data yet |

**Objectives that changed.** The 13 Nov objectives included O5, a measured data-link consumption of at most 0.5 Wh/day, and O3, no loss across an outage proven on hardware with a flash buffer. Neither can be met by the as-built tracker: the group's firmware keeps the processor awake and the servo powered, and the module has no flash buffer. Say so in the report; an examiner will respect a stated miss with a cause more than a silently dropped objective.

---

# Part C – What AM still must do

**Before the bench**

- [ ] Read `transmission.cpp` and `transmission_format.h` until you can explain the queue, the upload task and the 97 ms choice without notes.
- [ ] Re-run `host_test/run_host_tests.sh` and `run_e2e.sh` yourself; note date and result in the AI log.
- [ ] Re-score the host matrix by hand (3.2.6).
- [ ] Clear the simulated rows from channel 1 and record the date (3.6).

**At the bench**

- [ ] D1–D10 with lab notes written at the time: instrument, repeats, mean, spread.
- [ ] Read the shunt value off the INA219 boards; measure both 15 Ω resistors.
- [ ] Zero check and one DMM comparison of the own-use channel (power budget M0, M1). Without it, "P_use is correct" rests on the datasheet alone.
- [ ] One calibration run with each panel on the tracker mount (900: A, 901: B), each at least 40 minutes over the same lamp positions as the tracking runs. The pipeline takes the scatter between 5-minute blocks; the pair splits k_cal into panel and channel parts.
- [ ] D9 twice: Wi-Fi kept on, then off. Give every condition its own run id (`tx run N`, `tx panel A|B`) and write down what each run was.
- [ ] Save the serial monitor output with timestamps on (Arduino IDE "Show timestamp", or `pio device monitor -f time`) as `bench_YYYY-MM-DD.txt`.

**After the bench**

- [ ] `python3 analysis/py/report_results.py --since "2026-12-03 09:00" --until "2026-12-03 18:00" --serial-log bench_2026-12-03.txt --run-label "1=..." --not-pooled <Wi-Fi-off run> --deadband <deg> --out analysis/results/2026-12-03 --fill docs/report/AM_REPORT_SECTIONS_DRAFT_v4.md` (worked example on simulated data: `analysis/results/EXAMPLE_SIMULATED/`). Check every filled value against `results.md` before pasting.

**Facts still open (do not write them as settled)**

- The INA219 address map (review finding M3): confirm with CO at step D3.
- Settled 30 Nov: review finding L7 does not apply. The INA219 stays on the 32 V / 2 A calibration, but the module computes P = V_bus × I from the current register (0.1 mA steps, `transmission.cpp` line 221), not from the 2 mW power register. k_cal = E_tracked / E_fixed of the calibration runs; gains divide E_tracked by it.
- INA219 grade on the boards (A or B): the budget assumes the A grade's 200 µV offset unless the measured offset is given.
- Line count changed in CO's files: the patches show 12 lines in `main.cpp`, 1 in `servo_driver.h`, 1 changed in `platformio.ini`, 2 in `.gitignore`. Recount with `git diff --stat` at the final commit.
- Tracker axis geometry and travel (3.1); FIT0330 ratings (4.5; the load argument assumes 6 V, 0.9 A).
- Source for ThingSpeak's 960-entry bulk limit; whether the University licence covers ThingSpeak (one forum answer [18]; not used in the text above).
- Which PVGIS run the report uses: the repository model has a December fixed yield of 5.99 Wh/day at 39°; the 30 Nov run gave 6.26 Wh/day at 38°.
- Whether the group has agreed DMP v2: public channels and a public repository contradict the DMP submitted with the brief until it is.
- References marked †.

---

# References

IEEE numeric style, numbers as in draft v3 so the group list can be merged; [24] is new and is the one standard cited (Week 5a). "TE n" is the same source in `docs/research/technical_evidence_2026-11-30.md`. † = details not confirmed on the publisher's page. [2], [8], [10], [18]–[21] are not cited in Part A above; they are kept for the group chapters and Appendix C.

[1] H. Mousazadeh, A. Keyhani, A. Javadi, H. Mobli, K. Abrinia, and A. Sharifi, "A review of principle and sun-tracking methods for maximizing solar systems output," *Renew. Sustain. Energy Rev.*, vol. 13, no. 8, pp. 1800–1818, 2009, doi: 10.1016/j.rser.2009.01.022. † (abstract only read) (TE 1)

[2] T. Huld, M. Šúri, and T. Cebecauer, "Performance of single-axis tracking photovoltaic systems in Europe," *Photovoltaics International*, 6th ed., pp. 155–159, c. 2009. † (TE 4)

[3] N. A. Kelly and T. L. Gibson, "Improved photovoltaic energy output for cloudy conditions with a solar tracking system," *Solar Energy*, vol. 83, no. 11, pp. 2092–2102, 2009, doi: 10.1016/j.solener.2009.08.009. (TE 7)

[4] J.-M. Wang and C.-L. Lu, "Design and implementation of a sun tracker with a dual-axis single motor for an optical sensor-based photovoltaic system," *Sensors*, vol. 13, no. 3, pp. 3157–3168, 2013. † (TE 13)

[5] M. J. Fadhil, R. A. Fayadh, and M. K. Wali, "Design and implementation of smart electronic solar tracker based on Arduino," *TELKOMNIKA*, vol. 17, no. 5, pp. 2486–2496, 2019, doi: 10.12928/TELKOMNIKA.v17i5.10912. (TE 14)

[6] European Commission Joint Research Centre, "Photovoltaic Geographical Information System (PVGIS) 5.3," PVGIS-SARAH3, 2005–2023. Queried for 51.24°N, 0.59°W on 13 Nov and 30 Nov 2026. [Online]. Available: https://re.jrc.ec.europa.eu/pvg_tools/en/ (TE 20)

[7] Espressif Systems, *ESP32-S3 Series Datasheet*, v2.2, 2026. [Online]. Available: https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf (TE 22)

[8] Espressif Systems, "Current consumption measurement of modules," *ESP-IDF Programming Guide (ESP32-S3)*. [Online]. Available: https://docs.espressif.com/projects/esp-idf/en/v6.1/esp32s3/api-guides/current-consumption-measurement-modules.html (TE 24)

[9] Arduino, *Arduino Nano ESP32 Product Reference Manual (ABX00083)*, rev. 12, 2026. [Online]. Available: https://docs.arduino.cc/resources/datasheets/ABX00083-datasheet.pdf (TE 25)

[10] Texas Instruments, *INA226 36-V, 16-bit, ultra-precise I2C output current, voltage and power monitor with alert*, SBOS547 (Rev. C). [Online]. Available: https://www.ti.com/lit/ds/symlink/ina226.pdf (TE 26)

[11] Texas Instruments, *INA219 zero-drift, bidirectional current/power monitor with I2C interface*, SBOS448 (Rev. G). † [Online]. Available: https://www.ti.com/lit/ds/symlink/ina219.pdf (TE 27)

[12] DFRobot, "6 kg 180° clutch servo (SER0051)," product specification, reproduced by Core Electronics. [Online]. Available: https://core-electronics.com.au/6kg-180-clutch-servo.html (TE 28) *The match of "DS-R001" to this part is not confirmed.*

[13] Joint Committee for Guides in Metrology, *Evaluation of measurement data — Guide to the expression of uncertainty in measurement*, JCGM 100:2008, doi: 10.59161/JCGM100-2008E. (TE 30)

[14] J. Appelbaum, "The quality of load matching in a direct-coupling photovoltaic system," *IEEE Trans. Energy Convers.*, vol. EC-2, no. 4, pp. 534–541, 1987. † (abstract only read) (TE 34)

[15] MathWorks, "ThingSpeak licensing FAQ." [Online]. Available: https://thingspeak.mathworks.com/pages/license_faq (TE 40)

[16] MathWorks, "TimeControl app," ThingSpeak documentation. [Online]. Available: https://www.mathworks.com/help/thingspeak/timecontrol-app.html (TE 41)

[17] MathWorks, "MATLAB Analysis app," ThingSpeak documentation. [Online]. Available: https://www.mathworks.com/help/thingspeak/matlab-analysis-app.html (TE 42)

[18] MathWorks, MATLAB Answers, question 754094 (ThingSpeak under a Campus-Wide licence). [Online]. Available: https://www.mathworks.com/matlabcentral/answers/754094 † *Forum answer; title and date not checked.*

[19] Anthropic, "Claude" (Opus 5.5 and Fable 5.2), large language model, accessed 13, 19 and 30 Nov 2026. [Online]. Available: https://claude.ai

[20] OpenAI, "ChatGPT," large language model, used by AA on 27 Nov 2026. `[AA: version and access date.]` [Online]. Available: https://chatgpt.com

[21] University of Surrey, *Regulations for Academic Misconduct (B2), 2026/27*. [Online]. Available: https://www.surrey.ac.uk/sites/default/files/2026-09/B2-regulations-for-academic-misconduct-2026-27.pdf

[22] A. Mustafa, "eee3035-active-solar-tracker," GitHub repository, 2026. [Online]. Available: https://github.com/amr-coding1/eee3035-active-solar-tracker

[23] C. Oguejiofor, "Sun-Tracking-Solar-Panel," GitHub repository, commit 77558f0, 2026. [Online]. Available: https://github.com/Chimdi-O/Sun-Tracking-Solar-Panel

[24] IEC 61724-1:2021, *Photovoltaic system performance — Part 1: Monitoring*, ed. 2.0. † (abstract and contents list read: 5.1 "Measurement precision and uncertainty", 5.4 "Power consumption"; the sections themselves not read) [Online]. Available: https://webstore.iec.ch/en/publication/65561 (TE 32)
