# Independent review: `analysis/py/report_results.py` (30 Nov 2026)

Scope: `report_results.py`, `lab_sim.py`, `test_report_results.py`, against draft v4 section 4.5, the bench card and `transmission.cpp`. No existing file was changed. All 61 tests pass. Every reproduction below was run (simulated sessions built with `lab_sim.simulate_session`, then edited; the mock ThingSpeak for the fetch tests). Line numbers refer to `report_results.py` unless stated.

**Counts: 2 high, 6 medium, 12 low.**

## High

**H1. Minutes between runs are counted in the run before them (k_cal and gains).** Lines 329-340; bench card, Thursday table.
The firmware stamps each minute with the run id in force when the minute ends (`transmission.cpp:281`) and keeps it until the next `tx run`. The card only gives a "command before the run", so the minutes spent moving the panels from "side by side" onto the tracker are still run 900. `k_cal` sums every minute of the run; the dark-block filter (352-354) only affects the uncertainty.
- Repro (900, 1, 2 of 35 min): 4 handling minutes labelled 900 with the tracked panel reading 30 mW: k 1.041 -> 0.929, pooled gross 13.5 ± 0.5 -> **27 ± 33 %**. 5 handling minutes labelled run 1 with USB plugged in (P_use 60 mW): gross 13.5 -> 10.0 ± 6.4 %.
- Dark minutes are harmless (k 1.0414 -> 1.0413); partly shaded ones are not.
- Fix: card: type `tx run 0` at the end of every run, before touching panels, lamp or USB. Code: per-run trim (`--trim RUN=start,end` from the hand-written times) and a warning when a calibration block lies far from the others.

**H2. `uploads_ok` and `first_upload_utc` will be wrong if the card is followed.** Lines 235-285, 781-791; `transmission.cpp:140`; bench card.
`txlog` prints nothing without a USB host, and the card requires USB unplugged for every run, so the 3 Dec log holds only the uploads that happen while a command is typed. The NTP line is also missing (board already running), and then a timestamped log gives no date.
- Repro: log `10:03:02.001 -> [tx] uploaded 5 records ...` without an NTP line: `first_upload_utc = None`; the key silently falls back to `created_at` of the first record in the window, while `results.md` prints "no timestamps in the log".
- Impact on 4.3.6: "N uploads succeeded" is a large undercount; "the first real record reached ThingSpeak at" becomes the first 3 Dec record's time stamp, not the 2 Dec upload of step D6 (only the 3 Dec log is passed).
- Fix: take the first upload from `bench_2026-12-02.txt` (accept several `--serial-log`); do not fill `uploads_ok` from a partial log (report records stored instead, or add a counter to `tx status`); label the fallback as "time stamp of the first stored record".

## Medium

**M1. A null power field counts as 0 with no note.** Lines 329-330; `ast_metrics.summarise` (contract 6.2). Three null `p_trk` minutes in run 1: its gross gain 13.5 -> 4.5 %, pooled 9.0 ± 8.9 %; three null `p_fix` in run 900: k 1.124, gross 5 ± 41 %. Nothing in `notes`. Fix: leave minutes with a null panel power out of k and the gains (both panels), and report the count.

**M2. A measured offset is used as a ± limit, not as a correction, and one value serves four channels.** Lines 464, 472; card "Zero" row. With +1 mA on both use channels the net gain shifts by -2.52 pp; `--ina-offset-ma 1` gives an offset term of U = 2.06 pp, less than the bias. Fix: subtract the measured offset per channel (the card records three readings) and keep a small residual limit (LSB, drift).

**M3. `P_use_mean_mW` and `model_ratio` depend on what else is in the time window.** Lines 601, 641-657. The mean is over every minute in the window except the not-pooled runs: run 0, calibration runs, minutes with USB plugged in. Adding 60 idle minutes at 120 mW: mean 297 -> 240 mW, ratio 0.99 -> 0.80, IDL 291 -> 163 mW. The draft compares this mean with "always awake" case (a) and the December budget. Fix: state the scope and compute it over the pooled tracking runs (IDL from run 0 separately).

**M4. A wrong panel letter is not detected.** Lines 322-325, 403-412, 740-750.
- `tx panel B` forgotten after the swap: runs 900 and 901 merge into one "A" k = 1.010; runs 1, 2 give 17.0 %, run 3 gives 10.3 %, pooled 14.7 ± 5.1 % (correct: 13.54 ± 0.41). No note.
- Calibration without a letter, tracking on A: gains use k = 1 (gross 18.2 %) while `[TBM:k_cal]` still prints 1.0414.
- Fix: warn when calibration runs of one letter disagree by more than their U; fill `k_cal` only with values actually used.

**M5. U (k = 2) is filled under keys named `*_u95` even when nu_eff is small.** Lines 494, 734-739. Card "Must" set (900, 1, 2): nu_eff = 7.3, t = 2.35 (U 0.54 against 0.63). In the H1 case nu_eff = 1.0: U = 6.4 pp against 40 pp. The draft's decision rule uses the filled U. Fix: fill the t-based U when nu_eff < 30, or rename the keys and add the coverage sentence.

**M6. k_cal is assumed independent of light level; with a fixed 15 Ω load it need not be.** Lines 313-369; `lab_sim.py` (mismatch purely multiplicative, so no test can see this). Toy single-diode panel, +3 % current: P_A/P_B = 1.061 while the load line is in the current region, falling to 1.042 / 1.007 near the knee. Tracking puts the tracked panel at a higher level than the calibration average. Not in the budget or in 4.5. Fix: regress block ratio on block P_fix, report the slope, add a term or a limitation sentence. The demo's fig_r5 already shows a monotonic trend treated as random scatter.

## Low

- **L1** `fmt_unc` (561-568): u is not rounded before the decimal place is chosen: 0.996 -> "1.00", 9.96 -> "10.0", 0.0996 -> "0.100", 123.4 -> "123" (three figures); value -0.04 with u 1.2 -> "-0.0". u = 0.095 and negative values are otherwise right.
- **L2** `_TBM` (1185): a placeholder inside a longer code span loses one backtick: `` `x [TBM:gross_pct]` `` -> `` `x 13.50 ``.
- **L3** Template row (1209): `[AM: Run no.]` (capital R) is not expanded and is filled with the pooled values; `[AM: runs]` is expanded.
- **L4** A non-JSON answer (HTML error page) raises `JSONDecodeError`: traceback from `main` (163, 1291).
- **L5** Serial log date (281-284): a log crossing midnight gives the previous day (23:58 NTP, 00:03 upload -> "2026-12-03 00:03"); under BST near midnight the UTC NTP date is taken as the local date (one day off).
- **L6** Completeness (536-545) is first-to-last record per run: 16 minutes lost at run edges still give 100.0 %. Say so in 4.3.6.
- **L7** Repeatability (480-488) weighs runs equally; a 3-minute run gives U = 11 pp. With A and B pooled it also contains part of the k_A/k_B errors (conservative).
- **L8** Silent cases: a run with E_fix = 0 is dropped from the pool without a note; a calibration with E_fix = 0 falls back to k = 1 without a note; `--not-pooled 77` (no such run) is accepted.
- **L9** Figures: `bbox_inches="tight"` changes the width (14.7 to 16.5 cm), so at 16 cm fig_r2 and fig_r3 text is 9.7 pt and the check does not see it; fig_r2 labels are hard-coded ("servo gated") while power_budget.md calls case (b) "data link as built"; error bars are not explained in the figures (r1: U, k = 2; r2: SD of minute means).
- **L10** Fixed-channel offset term (463) weights panels by corrected tracked energy, not by E_fix; negligible.
- **L11** Draft against code: "five contributions" (the code lists six or seven rows); "5-minute blocks" (automatic 5 to 30 min); "mean following error" is a mean absolute error; `LOAD_OHM = 15` is fixed although the card asks for the measured loads.
- **L12** Negative gains are written with a hyphen next to "±"; "Only the budgets of no month exceed it" in alternative (D).

## Checked and found correct

- Gain cancellation: tracked or fixed channel x1.02 everywhere leaves G unchanged to 1e-14; the fixed channel shifts N by F x 2 % as the budget states.
- Panel-channel offset: +2 mA on the tracked channel moves G by -0.082 pp; the budget's limit is 0.083 pp. Sensitivity of k (E_trk/k/E_fix x u_rel), per-letter terms for k_A and k_B, linear (correlated) sum of offsets across letters, Welch-Satterthwaite and the t table (interpolation in 1/nu, 12.706 at nu <= 1) are right.
- Calibration split recovers 1.0310 / 1.0105 (truth 1.03 / 1.01); pooled gross 13.50 against true 13.5.
- `fetch_channel` against the mock: 600 records, 1 h windows, record exactly on every edge: none lost or doubled; since inclusive, until exclusive; cap 100 and 60 split correctly; re-sent batch merged then de-duplicated (700 -> 600); body `-1` with HTTP 400 or 200 gives the TS_READ_KEY message; 404 handled.
- No calibration (k = 1, ±5 %, noted), one letter only (noted), duplicates, run across a panel swap (two rows), simulated records dropped by default and flagged when included, 1- and 4-minute calibrations, `--not-pooled`.
- `--fill`: draft unchanged (same md5), adjacent placeholders, unknown keys left and listed, SIMULATED banner. Serial formats: Arduino IDE, PlatformIO, dated lines, BST, no timestamps.
- Model parse: case (a) 299 mW, December 29 mW, as in the draft.

Not checked: INA219 datasheet limits (taken from memory of SBOS448G, consistent), behaviour of the real ThingSpeak service.

## Response (added by the lead model, 30 Nov; the review text above is unchanged)

| Finding | Fix | Test |
| --- | --- | --- |
| H1 | Bench card: `tx run 0` at the end of every run; `--trim RUN=HH:MM-HH:MM`; warnings for calibration blocks far from the median and for minutes with P_use under half the run's median | `test_handling_minutes_are_flagged_and_trim_removes_them`, `test_usb_minutes_with_low_p_use_are_flagged` |
| H2 | Firmware patch 0003: `uploads since boot: N ok (M records), F failed` in `tx status`; several `--serial-log`, dated from the NTP line or the file name, midnight rollover; "at least N" without the counters; the fallback first-upload time is labelled | `test_serial_status_counters_and_dates`, `test_uploads_key_from_status_or_lower_bound` |
| M1 | Minutes missing a power are left out of k_cal, energies and gains, and reported per run | `test_minutes_without_a_power_are_left_out_not_zero` |
| M2 | `--zero use=,trk=,fix=` subtracts the measured offsets (panel channels through sqrt(P R)); the residual limit becomes one LSB | `test_measured_offsets_are_subtracted` |
| M3 | P_use statistics over the minutes inside runs (run 0 holds the handling); scope printed; lamp-off runs used for consumption only | `test_p_use_statistics_ignore_run_0`, `test_dark_run_is_used_for_consumption_only` |
| M4 | Warning when calibration runs of one letter disagree by more than 1.5 % and when a calibration has no letter; the k_cal key shows only the values the gains used | `test_forgotten_panel_letter_is_reported`, `test_k_cal_key_shows_only_what_the_gains_used` |
| M5 | U = t95(nu_eff) u_c everywhere (keys, tables, figures); 2 u_c also reported | `test_t_factor_sets_the_pooled_u` |
| M6 | Slope of the calibration block ratio against block power; applied to the tracked panel's level as a Type B term; noted when significant | `test_light_level_slope_enters_the_budget` |
| L1, L12 | u rounded before choosing the decimal place; typographic minus; no "−0.0"; "none" for no break-even month | `test_formatting_rules` |
| L2, L3 | Placeholder regex keeps backticks of longer code spans; template row matched case-insensitively | `test_fill_handles_code_spans_and_capital_run` |
| L4 | Non-JSON answer raises a clear ChannelError | `test_non_json_answer_is_a_channel_error` |
| L5 | Local date from the NTP line; file-name date; midnight rollover | `test_serial_status_counters_and_dates` |
| L6 | Trimmed runs expect every minute of their window; scope printed | (via the trim test) |
| L7 | Kept: equal weighting of runs is conservative | — |
| L8 | Notes for lamp-off runs, calibration without light, unknown `--not-pooled` runs | `test_unknown_not_pooled_run_is_reported`, `test_dark_run_is_used_for_consumption_only` |
| L9 | Figures saved at exactly 16 cm (no tight bounding box); every label checked to lie inside the figure; error bars explained; case (b) labelled as the 13 Nov build | `test_cli_demo_writes_everything` |
| L10 | Fixed-channel offset term weighted by E_fix | — |
| L11 | Draft wording aligned (terms, U, "mean absolute following error"); `--load-ohm` | — |

All 76 analysis tests pass after the fixes.
