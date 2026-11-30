# EEE3035 Group 8 – AM report sections (draft v3, new report structure)

> **AI-assisted draft (Claude, 30 Nov 2026) — AM must rewrite in his own words and verify every number before it goes into the report; log this in the AI log.**

30 Nov 2026. Replaces [draft v2](AM_REPORT_SECTIONS_DRAFT_v2.md), which was written for a 1.8-page share. The structure released on 23 Nov gives each student about 4 pages across Chapters 3 and 4, marks them individually, and gives no individual credit for anything without initials. Section numbers follow LA's skeleton (OneDrive, read 30 Nov).

**Status of every number in this draft**

| Label | Meaning |
| --- | --- |
| *model* | Calculated from PVGIS and datasheets. Not a measurement. |
| *simulation* | Test run on a PC in virtual time against a mock ThingSpeak. Checks logic, not hardware. |
| `[TBM Dn/Bn/Mn: …]` | To be measured. Dn = step in `firmware/integration_chimdi/INTEGRATION.md`; Bn = bench procedure in `docs/VV_RESULTS.md`; Mn = `docs/energy/power_budget.md` section 8. |
| `[AM: …]` | AM must supply or confirm. |

Nothing in this draft has been measured on the board. No placeholder may survive into the report.

**Word count (prose only; tables, captions and bracketed notes to AM excluded)**

| Part | Section | Words |
| --- | --- | --- |
| A | 3.1 Energy Model (E0) [AM] | 378 |
| A | 3.2.6 Data Host [AM] | 267 |
| A | 3.5 Firmware – data link [AM] | 509 |
| A | 3.6 Data Pipeline and Dashboard [AM] | 270 |
| A | 4.3.6 Data Path [AM] | 247 |
| A | 4.4 Measured vs Modelled [AM part] | 256 |
| A | 4.5 Energy Gained vs Energy Cost [AM part] | 274 |
| A | **Chapters 3 and 4 total** | **2,201** (budget 1,800–2,200), plus 4 tables and 1 figure |
| B | Chapter 5 individual parts | 321 prose (390 with tables) |
| C | Material for the group AI evaluation | 315 prose (783 with the examples table) |

---

# Part A – Chapters 3 and 4

## 3.1 Energy Model (E0) [AM]

**Sub-objective AM-1.** By 19 Nov, calculate for each month how much energy the tracker may consume before it cancels its own gain, for the group's 5.4 Wp panel at Guildford; by 3 Dec, compare the consumption model with a bench measurement of P_use and explain any difference above ±20 %. `[AM: confirm this wording matches your goals in the Chapter 1 table.]`

**Method.** Net gain is (E_tracked − E_fixed − E_use) / E_fixed. It is positive only when E_use is below E_tracked − E_fixed, which I call the break-even budget. I took the monthly yield of a fixed panel and of a single-axis tracker at the same tilt from PVGIS 5.3 [6] and scaled it to 5.4 Wp. The fixed reference shares the tracker's tilt on purpose. Against a flat panel the November "gain" is +146 %, but most of that is tilt, not tracking.

The consumption side is a bottom-up sum of datasheet currents [7], [9]–[12] at the 5 V feed, weighted by the share of the day spent in each mode. Table 3.1 gives four scenarios.

**Table 3.1 [AM]. Modelled tracker consumption against the break-even budget (model; PVGIS inclined-axis tracker against a fixed panel at the same tilt).**

| Scenario | E_use (Wh/day) | Mean power (mW) | December net gain | Annual net gain | Months with a net loss |
| --- | --- | --- | --- | --- | --- |
| Break-even budget, December | 0.70 | 29 | 0 % | – | – |
| (a) Always awake, Wi-Fi on, servo powered | 7.18 | 299 | −108 % | −18 % | 9 |
| (b) Radio off between uploads, servo switched off between moves | 2.87 | 120 | −36 % | +10 % | 5 (Oct–Feb) |
| (c) Light sleep, 15 min uploads | 0.49 | 20 | +4 % | +26 % | 0 |
| (d) Light sleep, hourly uploads, LED removed | 0.29 | 12 | +7 % | +27 % | 0 |

**Findings.** The gross gain is +29 % over the year but only +12 % in December, when about 64 % of the light at Guildford is diffuse [6]. The December budget is 0.70 Wh/day, a mean of 29 mW. An ESP32-S3 that stays awake draws 22–36 mA with the radio idle [7], which alone exceeds that budget. The servo is the second term. Its standby current of 10–40 mA (listings disagree [12]) costs 1.2–4.8 Wh/day if it stays powered, yet 31 moves a day cost about 4 mWh. So the electronics that run for 24 hours decide the result, not the movement. Published prototypes subtract motor energy only [4], [5], and one review advises against tracking small panels at all [1]. This model shows why.

From this I set a design target of P_use ≤ 22.5 mW (0.54 Wh/day), the December budget divided by 1.3.

**Limitations.** PVGIS assumes maximum-power operation; our panels drive a fixed 15 Ω load (section 4.4). It also assumes an inclined axis with full travel, whereas the prototype is limited to about ±45° `[AM: confirm the axis geometry with CH]`. A PVGIS re-run on 30 Nov at 38° gave a December budget of 0.43 Wh/day for a vertical axis and 0.81 Wh/day for an inclined one [6], so 0.70 Wh/day is a mid-range figure, not an exact one.

**Verdict against AM-1.** The model was delivered on 19 Nov. The measurement half is open: `[TBM M2–M4, D3: P_use by state, 3 Dec]`.

## 3.2.6 Data Host [AM]

**Sub-objective AM-2.** By 13 Nov, choose a host that is free, accepts authenticated HTTPS writes and supports the group's MATLAB analysis, and show that the choice does not depend on the weights I picked.

The design brief named Supabase. I compared five hosts on seven weighted criteria (Table 3.2). The weights come from the client brief (free, secure, timed transmission), requirements F7–F9 and LA's decision to analyse in MATLAB.

**Table 3.2 [AM]. Data-host decision matrix (scores 1–5). The two lowest-ranked options, Adafruit IO (3.05) and Google Sheets (2.55), are in Appendix G.**

| Criterion | Weight | ThingSpeak | Supabase | Firebase RTDB |
| --- | --- | --- | --- | --- |
| Free, HTTPS, authenticated writes | 0.20 | 5 | 4 | 4 |
| Built-in analysis and charts | 0.20 | 5 | 2 | 1 |
| Back-fill with device time stamps (F7) | 0.15 | 4 | 5 | 4 |
| ESP32 effort and team familiarity | 0.15 | 5 | 3 | 4 |
| Free-tier capacity and retention | 0.10 | 4 | 5 | 4 |
| Governance: region, export, deletion | 0.10 | 3 | 5 | 3 |
| Phone access: public read, embeds | 0.10 | 5 | 4 | 4 |
| **Weighted total** | 1.00 | **4.55** | **3.80** | **3.30** |

**Sensitivity.** Scaling each weight by 0.5, 1 or 1.5 independently gives 2,187 combinations; ThingSpeak ranks first in 2,184. Supabase is first in the other three, and ThingSpeak's smallest lead is −0.09 points. Moving every score by −1, 0 or +1 at random (20,000 draws) leaves ThingSpeak first in 95.8 %.

**Trade-off accepted.** Supabase scores higher on governance because it offers a London region, while ThingSpeak stores data in the United States. I accepted this because the data are non-personal sensor readings, and I mitigated it with a weekly CSV export to University OneDrive. Reads are public: a private channel would put a read key into a public web page, which protects nothing. Writes need a key held only by the device and the MATLAB job. One message a minute uses about 18 % of the free allowance of 3 million messages a year [15].

**Verdict against AM-2.** Met on 13 Nov. Two caveats remain. The matrix was produced with AI help on the day the host was changed, so it is a check on the decision, not its origin. `[AM: re-score it by hand and report whether the winner changed.]` The claim that the University's MathWorks licence covers ThingSpeak rests on one MathWorks forum answer [18]; my account shows a Free licence.

## 3.5 Firmware – data link [AM]

**Sub-objective AM-3.** By the 3 Dec lab, add data transmission to the group's firmware so that each one-minute record reaches ThingSpeak in the agreed format, while changing fewer than 20 lines of CO's code and never blocking his control loop.

**What changed and why.** Between 13 and 19 Nov I produced a complete tracker firmware with AI agents, including an 8-day flash buffer and 215 PC tests. In parallel CO wrote his own firmware and had it tracking on the prototype by 25 Nov [23]. The group adopted CO's. That was the right systems decision: his code was proven on the real hardware, mine had never run on a board, and two labs remained. CO's firmware had no transmission, so on 30 Nov I re-scoped to a drop-in module with the interface LA had requested on 19 Nov: one `transmission.h/.cpp` pair. The first firmware's data contract, mock server and Python reference became the test rig for the new module, and it stays in the repository as the reference design [22].

**Design.** The module reads the INA219 monitors about ten times a second (tracked panel, fixed panel, tracker supply). The 97 ms interval is deliberately out of step with the servo's 500 ms steps, so the move current is captured. It averages each UTC minute into one record and uploads from a separate task on the second processor core, so CO's control loop never waits for the network. The integration adds 11 lines and changes 1 in his `main.cpp`, adds one getter, and pins the platform version; all of it is marked `[AM]`.

Three decisions involved a trade-off:

- **Buffer: 8 days in the board's PSRAM, not in flash.** This meets the F7 margin of 7 days offline for Wi-Fi outages without adding a file system to CO's project. A reboot or power cut still loses unsent records, which the reference design's flash buffer avoids (section 4.3.6).
- **Clock: NTP only.** The as-built hardware has no clock module, so logging starts after the first connection. A wrongly dated sample is worse than a missing one.
- **Wi-Fi kept connected by default, uploads every 5 minutes.** Phone hotspots stop advertising soon after their last client leaves, so cycling the radio made uploads unreliable on the bench set-up (review finding M5). The price is energy. Switching the radio off between uploads (`tx wifi keep off`) costs about 4.2 J per upload instead: 0.34 Wh/day at 5 minutes and 0.11 Wh/day at 15 (model). Keeping it on costs the modem-sleep current all day. The bench measures both (`[TBM D9: P_use with Wi-Fi kept on vs off]`); that measurement is itself a result for 4.5.

The server certificate is always verified against the DigiCert root; the check is never disabled.

**Review of CO's firmware.** As second on firmware I read and compiled commit 77558f0 and wrote up eight points for CO with suggested code. Two matter most. `while (!Serial)` blocks start-up without a laptop, which would stop any power-bank run; I changed this line because the data link needs it. The servo limit is applied to the current position, not the target, and there is no deadband, so a flicker in the sun angle makes the servo step back and forth. I proposed a ±3° deadband, which costs at most 0.14 % of output (1 − cos 3°). I also suggested balancing the panel before buying a larger servo; the masses and the fix are untested: `[AM: measure the panel mass and offset; record the holding current before and after balancing.]`

**Verdict against AM-3.** The module builds on both PlatformIO platform versions and passes its PC tests (section 4.3.6). It has not run on the board: `[TBM D1–D8, 3 Dec]`.

## 3.6 Data Pipeline and Dashboard [AM]

**Sub-objective AM-4.** By 10 Dec, show the tracked, fixed and own-use energy and the gross and net gain on a phone, calculated two independent ways that must agree on every complete day.

**Figure 3.1 [AM]. Data path from sensors to phone. `[AM: redraw as a block diagram; text at least 10 pt.]`**

```
INA219 ×3–4 + angles → transmission module (~10 Hz read, 1-min mean, 8-day PSRAM buffer)
   → HTTPS bulk write, every 5 min → ThingSpeak channel 1 "AST raw" (public read)
        → nightly MATLAB job (00:20 UTC) → channel 2 "AST results" → ThingSpeak charts
        → phone dashboard (static page; recalculates from channel 1 and checks channel 2)
        → weekly CSV export → University OneDrive
```

**What is sent, and why it is stored twice.** Each minute the device sends eight fields: tracked, fixed and own-use power (mW), panel angle, sun angle, panel temperature if fitted, supply voltage and a sequence number, plus a status string carrying state, run number, panel letter, fault code and a simulated-data flag. It is held on the device so that an outage loses nothing, and online so that analysis and display do not depend on the device. This answers the design-brief questions "store what?" and "send what?".

**Two calculations that check each other.** A nightly MATLAB job on ThingSpeak [16], [17] rewrites daily energy, gross gain, net gain and completeness for the last nine complete days. The dashboard computes the same quantities in the browser from the raw channel and shows a "MATLAB check" column. The nine-day window came from a test, not from the design: the first version rewrote seven days while the device buffered eight, so a day back-filled after a long outage stayed wrong permanently.

**Data integrity.** Duplicates are removed by sequence number and time stamp together. Unknown values are omitted, never sent as zero. Simulated samples carry `s=1`, and the raw channel will be cleared before real runs `[AM: date cleared]`.

**Verdict against AM-4.** The pipeline has run end to end on the real ThingSpeak service since 13 Nov, but only with simulated data. The nightly job currently writes rows of zeros because no real data exist yet.

## 4.3.6 Data Path [AM]

Table 4.1 gives the verification of F7–F9. Simulation results come from two rigs: the reference data link of 13 Nov (scenarios S1–S12, 129 of 129 checks) and the module integrated into CO's firmware (176 PC unit-test checks and one end-to-end run on 30 Nov, after an independent review). All of these ran on a PC with a mock server. They show that the logic meets the target; they say nothing about Wi-Fi, TLS, timing or the sensors.

**Table 4.1 [AM]. Verification of the data path. S = simulation scenario, D and B = bench steps. `[AM: map these to the E-numbers in section 4.2.]`**

| Req. | Target | Test ID | Simulation result | Bench result | Status |
| --- | --- | --- | --- | --- | --- |
| F7 | ≥ 99 % of 1,440 samples a day stored | S1, S11; B1 | 1,440 of 1,440 on 3 virtual days; 100 % with a 45 min drop | `[TBM B1: 24 h run, % complete]` | Pass (simulation) |
| F7 | No logged sample lost in an outage | S3 (reference, 7.5 days); B2 | 0 of 11,535 minutes missing | `[TBM B2: hotspot off, hours, samples lost]` | Reference: pass (simulation). Module as integrated: limited to 12 h, lost on reboot |
| F7 | Loss beyond the buffer is reported | S8 | 1,455 minutes lost, all flagged with fault 6 | – | Pass (simulation), reference only |
| F7 | Time stamps within 2 s of UTC | S9; B3 | Nothing logged while the clock is invalid | `[TBM B3: clock error, s]` | Logic only |
| F8 | Sample stored ≤ 16 min after its minute | S1, S12; B1 | Maximum 14 min 20 s at 15 min uploads (n = 4,335), no network delay | `[TBM D6: first real upload, date]` `[TBM B1: max delay]` | Pass (simulation) |
| F8 | HTTPS only; write key stays on the device | S10; B1 | Key in 0 of 48 dashboard requests | `[TBM B1: traffic capture]` | HTTPS not testable on the mock |
| F8 | Module format accepted by the server | e2e, 30 Nov | 120 minutes stored (HTTP 202), completeness 100 %, energies identical to the Python reference | `[TBM D6]` | Pass (simulation) |
| F9 | Dashboard and MATLAB agree on every complete day | S10, S3 | 5 of 5 days; 8 of 8 after back-fill | `[TBM: first real night, date]` | Pass (simulation) |
| F9 | Two phones show the same figures | S10; B4 | Two browser profiles identical | `[TBM B4: two real phones]` | Logic only |

**Discussion.** The simulations found defects that reading the code had not. Scenario S3 exposed the seven-day rewrite window (section 3.6). An independent review found that after one rejected batch the uploader stayed at one record per request, so clearing a backlog would have taken hours; it now doubles back to 960.

The honest gap is in F7. The design brief asks for more than seven days offline. The module that runs on the prototype holds 8 days in PSRAM, so it meets that for Wi-Fi outages, but unlike the reference design's flash buffer it does not survive a reboot or power cut. I accepted this when the group adopted CO's firmware. Moving the flash buffer across is possible but untested on his build, and with two labs left I judged a first real upload more valuable.

One question stays open from the review: whether ThingSpeak rejects a record whose time stamp it already holds. If it does, every lost acknowledgement would start a batch bisection. `[TBM: send one small batch twice to a test channel.]`

**Verdict against AM-3 and AM-4.** `[AM: write after 3 Dec. State which rows passed on hardware, which failed and why.]` At 30 Nov: every row passes in simulation; none is verified on hardware.

## 4.4 Measured vs Modelled [AM part: consumption]

**Table 4.2 [AM]. Tracker consumption: model against measurement. Give the instrument, number of repeats, mean and spread for every measured value.**

| Quantity | Model (source) | Measured | Difference |
| --- | --- | --- | --- |
| Board awake, radio off, 80 MHz | 114 mW; range 85–179 mW (3.1) | `[TBM M2]` | |
| Energy per upload | 4.2 J: 466 mW for 9 s (3.1) | `[TBM M3]` | |
| Board in light sleep | 13.9 mW (3.1) | `[TBM M4]` | |
| Servo holding current, before and after balancing | 10–40 mA standby from listings [12] | `[TBM D3: tx ina, own-use channel]` | |
| P_use over a run, CO's firmware with the data link | Between scenarios (b) and (a): 2.9–7.2 Wh/day | `[TBM D8, M12]` | |
| Tracked and fixed energy per lamp run | Not modelled (lamp) | `[TBM D7, with CO and AO]` | |

**How far the model applies to the prototype.** Scenario (b) assumed a servo switched off between moves, INA226 monitors and a clock module. The prototype has a servo that is always powered, INA219 monitors and no clock. Its consumption should therefore fall between scenarios (b) and (a). I expect the measurement to exceed the December budget several times over, and I would rather report that than quote scenario (c), which has not been built.

**Measurement uncertainty.** The INA219 has a 12-bit converter and an offset of up to 100 µV [11]. With an assumed 0.1 Ω shunt `[AM: read the value off the board]`, a 20 mA reading is a 2 mV signal, so the offset alone is 5 % of reading. In bright light the 1 % shunt tolerance dominates. Combining the limits as rectangular distributions [13] gives about ±1.7 percentage points (k = 2) on a tracked-against-fixed gain in bright light, and more in dim light. That figure was derived for the INA226 [10], so it is a lower bound here. A gain smaller than about 2 points cannot be claimed without first running both panels fixed side by side to obtain a matching factor (step D7, run 900).

**The load.** Each panel drives a fixed 15 Ω resistor, which matches the panel at one irradiance only [14]. Below roughly 440 W/m² power rises with the square of irradiance, so a 13 % irradiance gain appears as about a 28 % power gain; above it the power saturates. This rests on assumed panel ratings `[AM/AO: check the FIT0330 datasheet]`. Our figure must be reported as "gain into 15 Ω" and not compared directly with PVGIS or the literature.

## 4.5 Energy Gained vs Energy Cost [AM part: the budget]

The design-brief feedback asked whether the panel can pay for its own movement. The criterion is

**net gain > 0 when E_tracked − E_fixed > E_use.**

Section 3.1 gives the right-hand limit by month (model): 0.70 Wh/day in December, 1.46 in November, 7.61 in June, and 4.44 as the yearly mean.

**Modelled answer.** A tracker of this size that never sleeps does not pay for itself in a UK winter. At 2.87 Wh/day it loses in five months yet gains +10 % over the year, because the summer budget is about ten times the winter one. With light sleep (0.49 Wh/day) it gains in every month. The December margin of 0.21 Wh/day survives a 30 % overrun in consumption, but not a servo left powered.

**Measured answer.** `[TBM: E_tracked, E_fixed and E_use for each lamp run, with the matching factor from run 900 applied; gross and net gain with k = 2 limits.]` `[AM: two or three sentences comparing the measured P_use with the monthly budgets: in which months would the as-built tracker pay for itself?]`

**What the lamp runs can show.** They verify the mechanism and give energy per move and P_use by state. They cannot give a yield: there is no diffuse light, and the "gain" depends on the lamp positions chosen (section 4.7). Outdoors under overcast, the best result for a sun-seeking tracker is a gain near zero and a net of −E_use; in one study a horizontal panel collected nearly 50 % more than a two-axis tracker under cloud [3]. A short December test can legitimately give either sign.

**Recommendation (model, untested).** Balance the panel and switch the servo off between moves; put the processor into light sleep between samples; upload every 15 minutes or less often.

**Verdict against AM-1.** `[AM: write after 3 Dec.]` At 30 Nov the budget is delivered and has changed the group's framing from "does it gain?" to "below what consumption does it gain, and in which months?". It is a model until P_use is measured.

---

# Part B – AM's individual parts of Chapter 5

`[AM: this part must be yours. The text below only arranges facts from the repository and the chat. Replace it.]`

### 5.x Personal reflection [AM]

**Went well.** The data contract was fixed early, so the firmware, the MATLAB job and the dashboard could each be tested against one reference. Testing the whole path in simulation found faults before any hardware existed. The energy model changed the group's central question.

**What I would do differently.** I built a complete tracker firmware before the group had agreed who owned firmware. It passed 215 PC tests and was not adopted, because CO's code was already running on the prototype. I should have agreed the interface with CO in the week of 19 Nov and built only the transmission module. I would also put code on the real board in the first week it was available: at 30 Nov nothing of mine had run on hardware. `[AM: your attendance and its effect on the group, in your own words, checked against the minutes.]`

**Advice to another group.** Agree subsystem owners and interfaces before anyone writes code. Measure the electronics' own consumption first, because at this panel size it decides the result. Treat AI output as a draft from a colleague who is often wrong and never says so.

### 5.x Contribution against personal goals [AM]

| Personal goal (as in the Chapter 1 table) | Evidence | Met? |
| --- | --- | --- |
| `[AM: goal 1, e.g. deliver a working path from tracker to phone]` | 4.3.6, Table 4.1 | `[after 3 Dec]` |
| `[AM: goal 2, e.g. quantify whether the tracker pays for itself]` | 3.1, 4.5 | `[ ]` |
| `[AM: goal 3, a skill or CPD goal with a date]` | `[ ]` | `[ ]` |

AM's personal goals were not found in any file read for this draft.

### 5.x Man-hours: method [AM]

Count project hours only, not report writing; include documentation such as code, test logs, the DMP and the AI log. Suggested sources, so the total can be defended:

| Category | Source of evidence | Hours |
| --- | --- | --- |
| Timetabled labs and meetings attended | Minutes, Appendix A | `[AM]` |
| Supervising AI sessions (prompting, approving, reading output) | Session times in the AI logs: 19 Nov about 05:40–08:00 and 14:10–18:00; `[AM: 13 Nov and 30 Nov]` | `[AM]` |
| Own checking, reading code, bench work | Lab notes, commit history | `[AM]` |
| Documentation by hand | Commit history | `[AM]` |
| **Total** | | `[AM]` |

Count your own time in an AI session, not the agents' running time. State the AI running time separately, because it is a resource the group used.

### 5.x What I learned about verifying AI output [AM]

Passing tests written by the same AI that wrote the code prove less than they appear to. The faults in my work were found by three other routes: a test of the whole chain against an independent reference; a second agent that had not written the code; and comparison with a primary source such as a datasheet. None of these replaces running on hardware, and 126 passing PC tests did not catch the five measurement bugs a second reviewer found (sampling in phase with the servo, a reconnecting sensor logging 0 mW, hidden fault codes); nor could they tell me whether the board would connect to a hotspot. `[AM: add what you personally re-ran and can explain unaided.]`

---

# Part C – Material for the group's AI critical evaluation (Chapter 5)

Six examples, each checkable against a file. Full prompts and outputs go in Appendix C.

| # | Tool, date | What was asked | What went wrong or right | How it was detected | What changed |
| --- | --- | --- | --- | --- | --- |
| 1 | Claude agent, 19 Nov (AM) | How to power the Nano ESP32 on the bench | **Wrong.** It advised feeding 5 V into the VBUS pin | Checked against Arduino's reference manual [9]: VBUS is an output; VIN takes 6–21 V | Runbook corrected the same day: power through USB-C |
| 2 | Claude agent, 19 Nov (AM) | Describe the firmware's bench commands | **Wrong.** It described the `power` command as a 1 Hz INA226 stream | A second agent read `esp_app.cpp` and found it is not | Runbook corrected. A summary of code was wrong although the code itself was available |
| 3 | Claude, 13 Nov then 19 Nov (AM) | Estimate the data link's daily energy | **Wrong by 26 %.** First estimate 2.3 Wh/day; it omitted converter loss, the power LED, the photodiode bias and the motor driver | A bottom-up model from datasheets, required to reproduce all 72 cells of the earlier monthly table | 3.11 Wh/day, then 2.87 after the change to a servo. Annual net gain fell from +14 % to +10 %; months with a loss rose from four to five. Both are still models |
| 4 | Claude, 13 Nov (AM) | Map the design-brief feedback to fixes | **Wrong.** It read comment 20 as "list every logged quantity" and comment 6 as a requirements point | Re-reading the marked brief on 19 Nov: comment 20 asks for full AI prompts and outputs; comment 6 is a wrong table caption | Plan corrected. Uncorrected, the report would have "fixed" two things the marker never raised and missed the real ones |
| 5 | ChatGPT, 27 Nov (AA) | Review CO's firmware after the servo shook | **Right.** It found that the limit is applied to the current position, not the target, and that there is no deadband | It was dismissed in the group chat. On 30 Nov AM read `servo_driver.h` at commit 77558f0 and confirmed both: a target of 170 writes 147 every 500 ms indefinitely | Fix proposed to CO with code. AI output should be neither accepted nor dismissed unread. Its view that the shaking is mostly mechanical is plausible but untested |
| 6 | Claude agents, 13 and 19 Nov (AM) | Write and test the data link and a tracker firmware | **Mixed.** The code passed its own unit tests while holding real faults | End-to-end scenario S3 (seven-day rewrite against an eight-day buffer); an independent agent's review (in diffuse light 44 % of tries gave a random "valid" direction, about 350 moves an hour) | Both fixed and re-tested. Independent checking found what the authoring AI did not |

**Where AI saved time.** The data link, mock server, MATLAB job, dashboard and their tests were produced in days instead of weeks. The energy model drew on PVGIS and datasheets with sources that could be opened and checked.

**Where it cost time or created risk.**

- **Work nobody needed.** AI made it cheap to build a whole tracker firmware, so AM built one before the group had agreed ownership. It was not adopted. Low cost of production hid a planning failure.
- **Confident errors.** Examples 1–4 were all stated without any sign of doubt.
- **Unverified claims carried forward.** The statement that the University licence covers ThingSpeak rests on one forum answer [18]. The servo's identity (DS-R001 as DFRobot SER0051) is probable, not confirmed.
- **Governance.** On 19 Nov AM chose to publish report drafts and the design-brief marks in a public repository, against the AI's recommendation. `[AM: say whether the group agreed and whether this stands.]` The public channels and repository also contradict the DMP and ethics form submitted with the brief until DMP v2 is agreed.
- **Incomplete logging.** At 30 Nov the group's AI database held six entries. The Claude-made test method and case table (LA, 26 Nov) and the ChatGPT reviews (AA, 27 Nov) were not logged.

**How outputs were verified.** Automated tests against an independent Python reference; byte-for-byte comparison of the MATLAB code on ThingSpeak with the repository; primary sources for every datasheet figure; review by an agent that had not written the code; and reading the code by hand (example 5). **Not yet verified:** anything on hardware.

**Academic integrity.** Tools are cited as [19] and [20]. Surrey's regulations treat undeclared AI help as misconduct and allow a request for drafts made before AI improvement [21]. Surrey's guidance recommends Microsoft Copilot or the University's own service and advises against unverified autonomous agents; AM used Claude with agents, and declares it.

**For the costing.**

| Item | Value |
| --- | --- |
| Claude subscription (AM) | `[AM: plan, £ per month, months used]` |
| ChatGPT (AA; CO's tools) | `[AA, CO: free or paid, £]` |
| AM's supervised session time | 19 Nov: about 2 h 20 min and 3 h 50 min. `[AM: 13 Nov, 30 Nov]` |
| Time spent verifying and correcting AI output | `[AM: hours]` |
| ThingSpeak, GitHub Pages, OneDrive | Free; ThingSpeak at about 18 % of the free quota |

---

# Part D – What AM still must do personally

**Before the 3 Dec lab**

- [ ] Read `transmission.cpp` and `transmission_format.h` until you can explain the buffer, the upload task and the JSON format without notes.
- [ ] Re-run `host_test/run_host_tests.sh` and `run_e2e.sh` yourself; note the date and result.
- [ ] Agree the `am/transmission` branch with CO, including the `while (!Serial)` change.
- [ ] Clear the 9,465 simulated rows from channel 1 and record the date.
- [ ] Re-score the host matrix by hand (section 3.2.6).

**At the bench (3 and 10 Dec)**

- [ ] Run D1–D8 and B1–B4. Write lab notes at the time: instrument, repeats, mean, spread.
- [ ] Read the shunt value off the INA219 board. Measure both 15 Ω resistors.
- [ ] Measure P_use by state, and the servo holding current before and after balancing.
- [ ] Replace every `[TBM]` with a measured value, or delete the row. Never estimate one.

**Writing**

- [ ] Rewrite every section in your own words. Keep this file and your rewrite as separate dated versions.
- [ ] Keep drafts you wrote before any AI help; regulations B2 allow the University to ask for them [21].
- [ ] Write the reflection, the personal goals and the verdicts yourself.
- [ ] Put `[AM]` on every heading, figure and table. Redraw Figure 3.1.
- [ ] Give the group the section numbers and initials for the contents page, and your goals for the Chapter 1 table.
- [ ] Ask a group member to peer-review your sections, and review theirs.

**AI log and Appendix C**

- [ ] Fill "By AM personally" and "Adaptation" in the entries of 13 Nov, 19 Nov, 19b and 19c.
- [ ] Write a new entry for 30 Nov covering the transmission module, the firmware review and this draft.
- [ ] Export the full transcripts of all sessions from claude.ai to PDF. The appendix takes files, not links.
- [ ] Add your entries to the group's Notion AI database, and ask LA and AA to log their 26–27 Nov uses.

**Facts to confirm**

- [ ] The tracker's axis geometry and travel (3.1).
- [ ] The FIT0330 ratings (4.4); the load arithmetic assumes 6 V and 0.9 A.
- [ ] The source for ThingSpeak's 960-entry bulk limit: it is cited in the contract, but its reference was not in the files used here.
- [ ] Which PVGIS run the report uses. The repository model gives a December fixed yield of 5.99 Wh/day; the 30 Nov run gives 6.26 Wh/day at 38°. Use one and state the tilt.
- [ ] Details of references marked † below.

---

# References

IEEE numeric style. "TE n" is the number of the same source in `research/technical_evidence.md`, so the group can merge lists. † = details not confirmed on the publisher's page; check before submission.

[1] H. Mousazadeh, A. Keyhani, A. Javadi, H. Mobli, K. Abrinia, and A. Sharifi, "A review of principle and sun-tracking methods for maximizing solar systems output," *Renew. Sustain. Energy Rev.*, vol. 13, no. 8, pp. 1800–1818, 2009, doi: 10.1016/j.rser.2009.01.022. † (abstract only read) (TE 1)

[2] T. Huld, M. Šúri, and T. Cebecauer, "Performance of single-axis tracking photovoltaic systems in Europe," *Photovoltaics International*, 6th ed., pp. 155–159, c. 2009. † (TE 4) *Not cited above; use if 3.1 compares the +29 % model figure with the published 20–25 % for the British Isles.*

[3] N. A. Kelly and T. L. Gibson, "Improved photovoltaic energy output for cloudy conditions with a solar tracking system," *Solar Energy*, vol. 83, no. 11, pp. 2092–2102, 2009, doi: 10.1016/j.solener.2009.08.009. (TE 7)

[4] J.-M. Wang and C.-L. Lu, "Design and implementation of a sun tracker with a dual-axis single motor for an optical sensor-based photovoltaic system," *Sensors*, vol. 13, no. 3, pp. 3157–3168, 2013. † (TE 13)

[5] M. J. Fadhil, R. A. Fayadh, and M. K. Wali, "Design and implementation of smart electronic solar tracker based on Arduino," *TELKOMNIKA*, vol. 17, no. 5, pp. 2486–2496, 2019, doi: 10.12928/TELKOMNIKA.v17i5.10912. (TE 14)

[6] European Commission Joint Research Centre, "Photovoltaic Geographical Information System (PVGIS) 5.3," PVGIS-SARAH3, 2005–2023. Queried for 51.24°N, 0.59°W on 13 Nov and 30 Nov 2026. [Online]. Available: https://re.jrc.ec.europa.eu/pvg_tools/en/ (TE 20)

[7] Espressif Systems, *ESP32-S3 Series Datasheet*, v2.2, 2026. [Online]. Available: https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf (TE 22)

[8] Espressif Systems, "Current consumption measurement of modules," *ESP-IDF Programming Guide (ESP32-S3)*. [Online]. Available: https://docs.espressif.com/projects/esp-idf/en/v6.1/esp32s3/api-guides/current-consumption-measurement-modules.html (TE 24) *Not cited above; use in 4.4 to justify measuring board-level sleep current.*

[9] Arduino, *Arduino Nano ESP32 Product Reference Manual (ABX00083)*, rev. 12, 2026. [Online]. Available: https://docs.arduino.cc/resources/datasheets/ABX00083-datasheet.pdf (TE 25)

[10] Texas Instruments, *INA226 36-V, 16-bit, ultra-precise I2C output current, voltage and power monitor with alert*, SBOS547 (Rev. C). [Online]. Available: https://www.ti.com/lit/ds/symlink/ina226.pdf (TE 26)

[11] Texas Instruments, *INA219 zero-drift, bidirectional current/power monitor with I2C interface*, SBOS448 (Rev. G). † [Online]. Available: https://www.ti.com/lit/ds/symlink/ina219.pdf (TE 27)

[12] DFRobot, "6 kg 180° clutch servo (SER0051)," product specification, reproduced by Core Electronics. [Online]. Available: https://core-electronics.com.au/6kg-180-clutch-servo.html (TE 28) *The match of "DS-R001" to this part is not confirmed.*

[13] Joint Committee for Guides in Metrology, *Evaluation of measurement data — Guide to the expression of uncertainty in measurement*, JCGM 100:2008, doi: 10.59161/JCGM100-2008E. (TE 30)

[14] J. Appelbaum, "The quality of load matching in a direct-coupling photovoltaic system," *IEEE Trans. Energy Convers.*, vol. EC-2, no. 4, pp. 534–541, 1987. † (abstract only read) (TE 34)

[15] MathWorks, "ThingSpeak licensing FAQ." [Online]. Available: https://thingspeak.mathworks.com/pages/license_faq (TE 40)

[16] MathWorks, "TimeControl app," ThingSpeak documentation. [Online]. Available: https://www.mathworks.com/help/thingspeak/timecontrol-app.html (TE 41)

[17] MathWorks, "MATLAB Analysis app," ThingSpeak documentation. [Online]. Available: https://www.mathworks.com/help/thingspeak/matlab-analysis-app.html (TE 42)

[18] MathWorks, MATLAB Answers, question 754094 (ThingSpeak under a Campus-Wide licence). [Online]. Available: https://www.mathworks.com/matlabcentral/answers/754094 † *Forum answer cited in DMP v2; title and date not checked. Replace with an official page if one exists.*

[19] Anthropic, "Claude" (Opus 5.5 and Fable 5.2), large language model, accessed 13, 19 and 30 Nov 2026. [Online]. Available: https://claude.ai

[20] OpenAI, "ChatGPT," large language model, used by AA on 27 Nov 2026. `[AA: version and access date.]` [Online]. Available: https://chatgpt.com

[21] University of Surrey, *Regulations for Academic Misconduct (B2), 2026/27*. [Online]. Available: https://www.surrey.ac.uk/sites/default/files/2026-09/B2-regulations-for-academic-misconduct-2026-27.pdf

[22] A. Mustafa, "eee3035-active-solar-tracker," GitHub repository, 2026. [Online]. Available: https://github.com/amr-coding1/eee3035-active-solar-tracker

[23] C. Oguejiofor, "Sun-Tracking-Solar-Panel," GitHub repository, commit 77558f0, 2026. [Online]. Available: https://github.com/Chimdi-O/Sun-Tracking-Solar-Panel
