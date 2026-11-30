# AM – likely questions and model answers (report and presentation Q&A)

> **AI-assisted draft (Claude Fable 5.2 + Opus 5.5, 30 Nov 2026).** These are prompts for AM's own answers, not a script. Say them in your own words, and only say what you can explain if asked "why?" twice. Log this use.

State at 30 Nov: **nothing has run on the board.** Answers marked **[after bench]** must be updated with the measured values from `analysis/py/report_results.py` and your lab notes; until then give the model or PC-test figure and say that is what it is. Paths are relative to the repository root. "v4" is `docs/report/AM_REPORT_SECTIONS_DRAFT_v4.md`.

## A. Decisions

**1. Why ThingSpeak and not Supabase, Firebase or your own server?**
I scored five hosts in a weighted decision matrix: ThingSpeak 4.55 out of 5, Supabase 3.80, Firebase 3.30. ThingSpeak won on built-in MATLAB analysis, which the group had chosen, and on effort: its bulk-write call accepts the device's own time stamps, which back-filling after an outage needs. I checked that the result did not depend on my weights: it stays first in 2,184 of 2,187 weight combinations. Supabase is better on data governance (London region), and I accepted that because the data are not personal.
*Evidence:* `docs/decisions/data_host_matrix.md`; v4 section 3.2.6, Table 3.1.

**2. The design brief said Supabase. Why did you change it, and who agreed?**
The group decided to analyse in MATLAB, and Supabase has no analysis or charts, so we would have written and tested all of that ourselves. Supabase also pauses free projects after a week of inactivity. The change was made on 13 Nov and the data management plan was redrafted as version 2. `[AM: say when the group agreed it, from the minutes.]`
*Evidence:* `docs/decisions/data_host_matrix.md` ("Consequence for the design"); `docs/DMP_v2.md`.

**3. You wrote a whole tracker firmware. Why is the board running CO's with only a module of yours?**
CO's firmware was tracking on the real prototype by 25 Nov; mine passed 215 PC tests but had never run on a board, and two labs remained. Adopting the proven code was the right systems decision. His had no transmission, so I re-scoped to one `transmission.h/.cpp` pair that changes about a dozen lines of his code. My first firmware was not wasted: its data contract, mock server and Python reference became the test rig for the module.
*Evidence:* `firmware/integration_chimdi/INTEGRATION.md` ("What changes in Chimdi's project"); `docs/team/STATUS_2026-11-30.md`; v4 section 3.5.

**4. Why sample every 97 ms? Why not 100 ms or once a second?**
The servo steps every 500 ms. My first version read the power monitor once a second, in step with the servo, so every reading fell just after a servo command and before the motor drew current. P_use would have read low and the net gain high, with no fault code. 97 shares no factor with 500, so the samples drift through every phase of the servo step: after 500 samples, about 48.5 s, they have covered every millisecond offset once. 100 ms would be faster but still locked to five fixed phases.
*Evidence:* `docs/research/review_transmission_2026-11-30.md`, finding M1; `firmware/integration_chimdi/src/transmission.cpp` (`kSampleMs = 97`); figure `fig_am_tasks`.

**5. Why does the upload run on a separate task?**
A TLS connection and upload take seconds, and a failed Wi-Fi connection takes longer. If that ran in the main loop the servo and sensing would stop while it waited. The uploader is pinned to the other processor core and shares the record queue under a lock that is never held during a network call, so CO's loop is never blocked.
*Evidence:* `transmission.cpp` (`xTaskCreatePinnedToCore`); review, "Checked and found sound: Locking"; `fig_am_tasks`.

**6. Why keep Wi-Fi connected when your own model says the radio is expensive?**
Because we use a phone hotspot, and hotspots stop advertising soon after their last client leaves, so cycling the radio would make uploads unreliable on the bench. Reliability of the data came first for the lab runs. The cost is real, and I measure it: bench step D9 records P_use with Wi-Fi kept on and with it off. **[after bench]** `[AM: the two values.]`
*Evidence:* review finding M5; `INTEGRATION.md` step D9; v4 section 3.5.

**7. Why is the reference panel tilted? A flat panel would show a bigger gain.**
That is exactly why. Against a flat panel the modelled November "gain" is +146 %, but most of that comes from tilting the panel, which costs no energy. Giving the fixed panel the tracker's tilt isolates what tracking itself adds: +12 % in December, +29 % over the year (model).
*Evidence:* `docs/energy/power_budget.md` sections 2 and 6; v4 section 3.1.

## B. Failure behaviour

**8. What happens when the Wi-Fi drops?**
Records keep being made every minute and wait in a queue that holds 8 days in the board's PSRAM. The uploader retries with a growing delay (1, 2, 4, 8, then 15 minutes), and after an hour of failure records carry fault code 9 so the outage is visible. When Wi-Fi returns the backlog goes up in batches, and the nightly MATLAB job rewrites the last nine days so back-filled days are corrected. On a PC this lost 0 of 11,535 minutes over 7.5 virtual days, but that was the reference design. **[after bench]** `[AM: hotspot-off test: hours off, records lost.]`
*Evidence:* `docs/VV_RESULTS.md` (S3, S6); `docs/CONTRACT.md` 7.3; `INTEGRATION.md`.

**9. What happens when the board reboots or the power bank cuts out?**
Unsent records are lost, because the queue is in RAM, not flash. Nothing is logged until the board has reached the hotspot and set its clock from NTP; the first record then carries fault code 4. Sequence numbers are reserved in blocks of 50, so a reboot shows as a gap in the numbering and is never silent. This is the module's main weakness against my reference design, which buffers in flash. I accepted it to avoid adding a file system to CO's project two labs before the deadline.
*Evidence:* `INTEGRATION.md` ("Not the same as the full data link"); review ("seq"); v4 section 4.3.6, Limitations.

**10. So do you meet F7, "more than seven days offline"?**
Partly. For a Wi-Fi outage with the board powered, yes by design: 11,520 one-minute records is 8 days. For a power loss, no. And it has only been shown on a PC so far. I report it that way and do not call it a pass.
*Evidence:* v4 section 4.3.6 and the verdict table; figure `fig_am_vv`.

**11. Could a duplicate or a bad record corrupt the energy totals?**
A batch can be sent twice if the acknowledgement is lost, so every calculation removes duplicates by sequence number and time stamp together. A record the server rejects is found by halving the batch and only that record is dropped. Unknown values are left out, never sent as zero, because a zero would be integrated as real energy. One point is still open: I have not confirmed on the real service how ThingSpeak answers a repeated time stamp.
*Evidence:* `docs/CONTRACT.md` 6.1; `docs/VV_RESULTS.md` (review items 2, 3, 10); `docs/AM_OBJECTIVES_FMEA.md`.

## C. Measurement and uncertainty

**12. How do you know P_use is correct?**
Four things, and one gap. The monitors sit in the tracker's supply branches, and the address map is confirmed at the bench by covering a panel and moving the servo (step D3). Sampling at 97 ms captures the move current. The minute averaging was tested against energies summed independently from a 1 Hz input and agreed within 0.02 %. And a sensor that drops out is omitted, not logged as zero. The gap is absolute accuracy: that needs a zero check and a comparison with a multimeter in series. **[after bench]** `[AM: result of the DMM comparison, or say it was not done.]`
*Evidence:* `INTEGRATION.md` steps D3, D9 and "Checked so far"; `docs/energy/power_budget.md` section 8 (M0, M1); review findings M1–M3.

**13. How did you estimate the uncertainty on net gain?**
A GUM budget with five terms in quadrature (the script prints it in `results.md`). One: k_cal, the tracked/fixed ratio of the calibration runs, with the scatter between 5-minute blocks as a Type A uncertainty. Dividing by k_cal removes every gain difference between the two panel paths, so the INA219 gain error does not enter the gross gain. Two: the INA219 current, voltage and shunt errors (0.5 %, 0.5 %, 1 %, rectangular), which do enter E_use because it is measured on a different channel. Three: the INA219 offset, up to 200 µV across the 0.1 Ω shunt (2 mA): it dominates the net gain unless I measure it with the loads disconnected. Four: the 0.1 mA resolution, negligible. Five: the scatter between tracking runs. U = 2u_c; with few runs I also give the t-factor for the effective degrees of freedom, because k = 2 then covers less than 95 %. The script reproduces a simulated session's known k_cal and gains within U, and a Monte Carlo of the measurement chain matches the analytic budget within 3 %. **[after bench]** Net gain was `[TBM:net_pct]` ± `[TBM:net_u95]` %.
*Evidence:* v4 section 4.5; `analysis/py/report_results.py` and `test_report_results.py`; INA219 datasheet SBOS448G section 7.5.

**14. Why calibration runs? The panels are the same model.**
Two nominally identical hobby panels, their shunts and their 15 Ω resistors can differ by more than the December tracking gain of about 12 %. With both panels fixed side by side, any difference is mismatch, not tracking. Runs 900–999 give one factor, k_cal = E_tracked / E_fixed, that lumps all of it, and every gain divides E_tracked by it. Running the calibration once with each panel on the tracker mount splits it: the square root of k_A / k_B is the panel difference, the square root of k_A × k_B the channel difference. A panel swap alone cancels the panel difference but not the channel one, which is why I calibrated as well. **[after bench]** `k_cal` = `[TBM:k_cal]`.
*Evidence:* `docs/CONTRACT.md` section 5; `technical_evidence` section 4 ("Cross-calibrating"); v4 section 4.5.

**15. What result would have refuted your objective?**
I fixed the rule before the runs: the tracker pays for itself if net gain minus its uncertainty is above zero; it does not if net gain plus its uncertainty is below zero; otherwise the result is undecided. A negative December result does not refute the model: the model predicts one for any tracker drawing more than 29 mW on average. **[after bench]** `[AM: which case occurred.]`
*Evidence:* v4 sections 3.1 and 4.5.

**16. Can you compare your measured gain with PVGIS or published trackers?**
Not directly, for three reasons. The lamp gives no diffuse light, and the gain depends on the lamp positions we chose. Each panel drives a fixed 15 Ω resistor, not a maximum-power-point tracker, so in dim light power rises roughly with the square of irradiance and the gain is exaggerated. And the runs last minutes, not days. What the lamp runs do give reliably is consumption by state, and that is what I compare with the monthly budgets.
*Evidence:* v4 section 4.5, "Limits of the evidence"; `technical_evidence` sections 4 and 6.

**17. What does your energy model say, in one sentence, and how far do you trust it?**
At this panel size the electronics that run all day decide the result: the December budget is 0.70 Wh/day, 29 mW on average, and an awake ESP32 alone exceeds it. It is a model built from PVGIS and datasheet currents. A PVGIS re-run with a different axis geometry moved the December budget between 0.43 and 0.81 Wh/day, so I trust the order of magnitude and the conclusion, not the second decimal place. **[after bench]** Measured consumption by state: `[TBM:P_use_mW_by_state]` mW.
*Evidence:* `docs/energy/power_budget.md` sections 1, 5, 6; figure `fig_am_energy_breakeven`.

## D. Dashboard and data

**18. What does the "MATLAB check" column on the dashboard prove?**
That two independent programs reach the same daily figures from the same raw records: a MATLAB job on ThingSpeak, and JavaScript in the browser. They agree when energies match to three significant figures, gains to one decimal place and the sample count exactly. They share a written contract but no code, so an error in paging, duplicate removal or arithmetic in either one shows up. It does not prove the sensors are right, since both start from the same data.
*Evidence:* `docs/CONTRACT.md` 6.5; `docs/VV_RESULTS.md` (S10, S3); v4 section 3.6.

**19. Did that check ever find anything?**
Yes. After a simulated 7.5-day outage, one day stayed wrong: the MATLAB job rewrote the last seven days while the device could back-fill eight. I widened the window to nine days and the check then agreed on 8 of 8 days. I would not have found that by reading either program alone.
*Evidence:* `docs/VV_RESULTS.md` (S3.6–S3.8).

**20. The channels are public. Is that secure, and does it match your data management plan?**
Reading is public on purpose: the channels hold power, angles and status, no personal data, and the dashboard is a public web page, so a read key inside it would protect nothing. Writing needs a key that exists only on the device, typed at the bench and never printed or committed, and inside the MATLAB job. The connection is HTTPS with the server certificate verified against a pinned root. The honest weak points are that the data sit in the United States, mitigated by a weekly export to University OneDrive, and that the plan submitted with the brief described Supabase, so it had to be revised. `[AM: confirm the group agreed DMP v2 and when.]`
*Evidence:* `docs/CONTRACT.md` section 9; `docs/DMP_v2.md`; `INTEGRATION.md` (certificate paragraph); FMEA row "Write key leaked".

**21. How do we know the dashboard is not showing simulated data?**
Every simulated sample carries a flag in its status string, the dashboard shows a banner when flagged data are present, and the CSV export keeps the flag. The raw channel is cleared before the real runs. In the FMEA this risk had a priority number of 81 before those measures and 9 after. `[AM: date the channel was cleared.]`
*Evidence:* `docs/AM_OBJECTIVES_FMEA.md`; `docs/CONTRACT.md` section 4.

## E. AI use and verification

**22. What did the AI do, and what did you do?**
The AI wrote the transmission module, its tests, the mock server, the MATLAB job, the dashboard and first drafts of my report sections, and read the group's material to produce a status summary. I set the task and the constraints, chose between options (for example what to publish, and one short group message in place of three long ones), approved or rejected each action, and I am responsible for the result. `[AM: add what you personally re-ran, read and measured: the host tests, transmission.cpp, bench steps D1–D10, the hand re-score of the matrix.]` Everything is declared in the AI log with the prompts.
*Evidence:* `docs/AI_LOG_ENTRY_2026-11-30.md` and the earlier entries; Appendix C transcripts.

**23. How did you verify AI-written code, given that the AI also wrote the tests?**
That was the weakness, and I can show it: 126 tests written by the same AI passed while the code held five measurement faults. They were found by a second AI agent that had not written the code. So I used routes that do not share the author's blind spots: an independent review, an end-to-end test against expected values computed separately from the code under test, compiling on two platform versions, primary sources for every datasheet number, and finally the bench. Until it has run on the board I describe it as verified on a PC only.
*Evidence:* `docs/research/review_transmission_2026-11-30.md`; `docs/AI_LOG_ENTRY_2026-11-30.md` items 4–8; `INTEGRATION.md` "Checked so far".

**24. Give one example where the AI was wrong.**
It advised feeding 5 V into the Nano's VBUS pin; Arduino's reference manual shows VBUS is an output and VIN takes 6–21 V. Its first estimate of the data link's energy, 2.3 Wh/day, left out converter loss, the power LED and other loads; the bottom-up model gave 2.87, which moved the modelled year from four losing months to five. And it once typed a root certificate from memory; that was replaced with a copy from the Mozilla root store and checked by fingerprint.
*Evidence:* `docs/report/AM_REPORT_SECTIONS_DRAFT_v3.md` Part C (examples 1 and 3); `docs/AI_LOG_ENTRY_2026-11-30.md` item 6; `docs/energy/power_budget.md` section 5 cross-check.

## F. Reflection and next steps

**25. What would you do differently, and how would this scale to a real installation?**
Differently: agree subsystem owners and interfaces before writing code, build only the module the group needed, and put code on the real board in the first week it existed. I would also measure the electronics' own consumption first, because it decides the result. For a real installation I would restore the reference design's flash buffer and a clock so data survive a reboot, replace the phone hotspot with a fixed link and give each device its own write key, and put the processor into light sleep with the servo switched off between moves, which the model puts at 0.49 Wh/day. Scale helps: the December break-even budget is about 0.13 Wh/day per watt-peak in my model, so a 400 Wp panel would allow roughly 50 Wh/day, about 2 W on average, where an always-on controller is affordable. That last figure is the model scaled linearly; it ignores the larger motor and wind loads. Each tracker uses two channels and 18 % of ThingSpeak's free message allowance, and the free licence has four channels, so more than two trackers would need a paid licence or a different host.
*Evidence:* v4 Part B and section 4.5 (recommendation); `docs/energy/power_budget.md` sections 5 and 7; `INTEGRATION.md` comparison table; `technical_evidence` section 7.

---

## Numbers to have in your head

| Quantity | Value | Status |
| --- | --- | --- |
| December break-even budget | 0.70 Wh/day = 29 mW mean (range 0.43–0.81 by axis geometry) | model |
| Gross tracking gain | +12 % December, +29 % year | model |
| Always awake, Wi-Fi on, servo powered | 7.18 Wh/day; loss in 9 months | model |
| Light sleep, 15-minute uploads | 0.49 Wh/day; gain in every month | model, not built |
| Host matrix | ThingSpeak 4.55, Supabase 3.80; first in 2,184 of 2,187 | analysis |
| Sampling | 97 ms against a 500 ms servo step | as built |
| Queue | 11,520 records = 8 days in PSRAM (12 h in RAM); lost on reboot | as built |
| Upload | every 5 min by default, HTTPS, separate core | as built |
| PC tests of the module | 176 checks; end-to-end 120 minutes, energies within 0.02 % | PC test |
| Independent review | 0 high, 7 medium, 21 low; M1, M2, M4, M6, M7 fixed | review |
| Builds | espressif32 6.9.0 and 8.0.0, no warnings in the module | build |
| First real upload, completeness, net gain | `[TBM:first_upload_utc]`, `[TBM:completeness_pct]` %, `[TBM:net_pct]` ± `[TBM:net_u95]` % | **[after bench]** |

## Do not claim

- That anything of yours was verified on hardware, until it has been.
- That the University licence covers ThingSpeak: the only source is one forum answer.
- That the servo data are for our servo: the match of "DS-R001" to the DFRobot part is probable, not confirmed.
- A gain smaller than its uncertainty.
- That the lamp result is a December yield.
