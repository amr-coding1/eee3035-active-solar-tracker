# Chapter 4 results - SIMULATED EXAMPLE

Generated 2026-11-30 08:08 UTC by `analysis/py/report_results.py` (contract v1.5).

> **SIMULATED DATA - example only, not a measurement.** 255 of 255 records carry s=1.

- Source: lab_sim.simulate_session() - SIMULATED lamp session
- Command: `python3 analysis/py/report_results.py --demo --deadband 3 --out analysis/results/EXAMPLE_SIMULATED`
- Records: 255 unique (0 duplicates dropped), 2026-12-03 10:00 UTC to 2026-12-03 14:14 UTC

## Table 4.1 - energy and gain per tracking run

Gains use E_trk / k_cal. ± is the expanded uncertainty U = k u_c at about 95 % coverage, with k from the t-distribution for the effective degrees of freedom (1.96 for many). Per-run U leaves out the scatter between runs; the pooled row includes it. Minutes = minutes with all three powers.

| Run | Panel on tracker | Label | Minutes | Complete % | E_trk (Wh) | E_fix (Wh) | E_use (Wh) | k_cal | Gross gain (%) | Net gain (%) | Following error (deg) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | A | A, 7 lamp positions | 35 | 100.0 | 0.273 | 0.235 | 0.176 | 1.041 | 11.83 ± 0.61 | −63.2 ± 4.2 | 0.6 |
| 2 | A | A, 7 lamp positions | 35 | 100.0 | 0.275 | 0.236 | 0.176 | 1.041 | 11.69 ± 0.61 | −63.0 ± 4.2 | 0.6 |
| 3 | B | B, 7 lamp positions | 35 | 100.0 | 0.259 | 0.237 | 0.176 | 0.982 | 11.52 ± 0.57 | −62.8 ± 4.2 | 0.8 |
| 11 (not pooled) | A | Wi-Fi off between uploads, D9 | 30 | 100.0 | 0.157 | 0.129 | 0.114 | 1.041 | 16.54 ± 0.64 | −71.7 ± 6.4 | 0.5 |
| 12 (lamp off) | A | lamp off, Wi-Fi kept on, D9 | 10 | 100.0 | 0.000340 | 0.000325 | 0.0484 | 1.041 | n/a (lamp off) | n/a (lamp off) | n/a |
| **All** |  | 3 runs pooled | 105 |  | 0.807 | 0.708 | 0.528 | A 1.0414, B 0.9822 | **11.68 ± 0.46** | **−63.0 ± 4.2** | 0.7 |

Run 11 is not pooled (another configuration).

## Calibration (runs 900-999, both panels fixed side by side)

| Panel on mount | Runs (k each) | Minutes | k_cal | U | Method | Slope against light |
| --- | --- | --- | --- | --- | --- | --- |
| A | 900 (1.0414) | 35 | 1.0414 | 0.0057 | standard error over 7 blocks of 5 min | -0.0142 ± 0.058 per W |
| B | 901 (0.9822) | 35 | 0.9822 | 0.0050 | standard error over 7 blocks of 5 min | +0.00665 ± 0.051 per W |

Measured both ways round, k splits into the two panels' ratio A/B = 1.0297 and the tracked/fixed INA219 channel ratio = 1.0114.

## Uncertainty budget - all pooled tracking runs

| Source | Type | Distribution | u, gross (pp) | u, net (pp) | dof |
| --- | --- | --- | --- | --- | --- |
| k_cal, panel A on the tracker (runs 900) | A | normal | 0.166 | 0.166 | 6 |
| k_cal, panel B on the tracker (runs 901) | A | normal | 0.078 | 0.078 | 6 |
| k_cal against light level (slope of the calibration ratio, A: -0.014 /W, B: +0.0067 /W) | B | rectangular | 0.030 | 0.030 | inf |
| INA219 offset on the panel channels, left after k_cal (2 mA, 15 ohm loads) | B | rectangular | 0.041 | 0.041 | inf |
| INA219 + shunt gain, use channel against fixed channel (0.7 % each) | B | rectangular | 0.000 | 0.747 | inf |
| INA219 offset on P_use (2 mA x 2 channels at 4.97 V) | B | rectangular | 0.000 | 2.008 | inf |
| resolution (0.1 mA current LSB) | B | rectangular | 0.005 | 0.006 | inf |
| repeatability between 3 runs | A | normal | 0.088 | 0.125 | 2 |
| **combined, gross gain** |  |  | u_c = 0.209 |  | nu_eff = 11.9, k = 2.18 |
| **combined, net gain** |  |  |  | u_c = 2.155 | nu_eff = 84994.7, k = 1.96 |

Gross gain 11.68 ± 0.46 %, net gain −63.0 ± 4.2 % (U = k u_c; with k = 2 instead: ± 0.42 and ± 4.31).

Cross-check without k_cal: geometric mean of the raw ratios with A and with B on the tracker gives a gross gain of 12.9 % (R_A = 1.1639, R_B = 1.0954); panel swap cancels the difference between the panels, not between the two INA219 channels; the calibrated figure removes both.

Break-even: tracking added 47.2 mW on average and the tracker used 302.0 mW, so the panels would have to be 6.4 times larger (same consumption) for the net gain to reach zero.

## Consumption by tracker state (P_use, field 3)

Scope: minutes inside runs (run 0 left out), not-pooled runs left out.

| State | Mean (mW) | SD (mW) | Minutes | Share of minutes (%) | Share of energy (%) |
| --- | --- | --- | --- | --- | --- |
| TRK | 284.8 | 3.0 | 140 | 75.7 | 71.6 |
| MOV | 369.7 | 2.9 | 35 | 18.9 | 23.2 |
| IDL | 290.6 | 11.5 | 10 | 5.4 | 5.2 |

Mean over these minutes: 301 ± 16 mW (U at about 95 %: INA219 gain, shunt and offset).

Model (docs/energy/power_budget.md): case (a) always awake, Wi-Fi on, servo powered = 299 mW; case (b) data link as built = 120 mW (the 13 Nov firmware with the servo switched off between moves). Measured / case (a) = 1.01: inside the ±20 % acceptance of sub-objective AM-1.

Against the monthly break-even budgets of power_budget.md section 5: 10.4 times the December budget (29 mW); months whose budget exceeds the measured mean: May, June and July.

Movement (MOV minus TRK, over the MOV minutes) is 5.3 % of the consumption; the rest is drawn whether or not the panel moves.

By run (bench step D9: compare the Wi-Fi kept on / off runs):

| Run | Label | TRK (mW) | MOV (mW) | IDL (mW) |
| --- | --- | --- | --- | --- |
| 1 | A, 7 lamp positions | 285.0 | 370.1 |  |
| 2 | A, 7 lamp positions | 285.3 | 369.4 |  |
| 3 | B, 7 lamp positions | 284.5 | 370.5 |  |
| 11 | Wi-Fi off between uploads, D9 | 207.5 | 285.3 | 214.7 |
| 12 | lamp off, Wi-Fi kept on, D9 |  |  | 290.6 |
| 900 | calibration | 284.3 | 369.6 |  |
| 901 | calibration | 284.8 | 369.1 |  |

## Following error (pooled tracking runs, states TRK/MOV/HLD)

Mean absolute error 0.66 deg, 95th percentile of |error| 1.8 deg, over 105 minutes.

## Data link

- Records stored: 255
- Completeness: 100.0 % (215 of 215 minutes, inside the 7 runs (first to last record of each run))
- No serial log given (--serial-log): uploads_ok not available; first_upload_utc is the time stamp of the first stored record.

## Notes

- 255 of 255 records are SIMULATED (s=1): not a measurement.
- Run 12 has the lamp off for most minutes (or no fixed-panel energy): used for consumption only, not for gains.
- Run 11 is listed but not pooled (another configuration): left out of the pooled gains, P_use by state, the model check and the following error.
- The following error compares the panel with the tracker's own sun estimate from the photodiodes, so it is a control error, not an absolute pointing accuracy.
- Lamp tests: the gain depends on the lamp positions chosen; it is not a field (sun) gain.

## Values for the report placeholders

| Key | Value |
| --- | --- |
| `[TBM:E_trk_Wh]` | 0.807 |
| `[TBM:E_fix_Wh]` | 0.708 |
| `[TBM:E_use_Wh]` | 0.528 |
| `[TBM:k_cal]` | 1.0414 (panel A on the tracker) and 0.9822 (panel B on the tracker) |
| `[TBM:gross_pct]` | 11.68 |
| `[TBM:gross_u95]` | 0.46 |
| `[TBM:net_pct]` | −63.0 |
| `[TBM:net_u95]` | 4.2 |
| `[TBM:P_use_mW_by_state]` | 285 / 370 / 291 |
| `[TBM:P_use_mean_mW]` | 301 |
| `[TBM:P_use_u95_mW]` | 16 |
| `[TBM:model_ratio]` | 1.01 |
| `[TBM:dec_budget_ratio]` | 10.4 |
| `[TBM:breakeven_months]` | May, June and July |
| `[TBM:movement_share_pct]` | 5.3 |
| `[TBM:mae_deg]` | 0.7 |
| `[TBM:completeness_pct]` | 100.0 |
| `[TBM:n_minutes]` | 105 |
| `[TBM:n_records]` | 255 |
| `[TBM:uploads_ok]` | n/a |
| `[TBM:first_upload_utc]` | 2026-12-03 10:00 UTC (time stamp of the first stored record) |
