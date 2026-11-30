# Chapter 4 results - SIMULATED EXAMPLE

Generated 2026-11-30 07:44 UTC by `analysis/py/report_results.py` (contract v1.5).

> **SIMULATED DATA - example only, not a measurement.** 370 of 370 records carry s=1.

- Source: lab_sim.simulate_session() - SIMULATED lamp session
- Command: `python3 analysis/py/report_results.py --demo --deadband 3 --out analysis/results/EXAMPLE_SIMULATED`
- Records: 370 unique (0 duplicates dropped), 2026-12-03 10:00 UTC to 2026-12-03 16:09 UTC

## Table 4.1 - energy and gain per tracking run

Gains use E_trk / k_cal; +/- is the expanded uncertainty U (k = 2). Per-run U leaves out the repeatability between runs; the pooled row includes it.

| Run | Panel on tracker | Label | Minutes | Complete % | E_trk (Wh) | E_fix (Wh) | E_use (Wh) | k_cal | Gross gain (%) | Net gain (%) | Following error (deg) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | A | lamp 5 positions | 40 | 100.0 | 0.312 | 0.264 | 0.198 | 1.042 | 13.57 +/- 0.55 | -61.7 +/- 4.4 | 0.6 |
| 2 | A | lamp 5 positions | 40 | 100.0 | 0.311 | 0.263 | 0.199 | 1.042 | 13.42 +/- 0.55 | -62.0 +/- 4.4 | 0.5 |
| 3 | A | lamp 5 positions | 40 | 100.0 | 0.308 | 0.260 | 0.198 | 1.042 | 13.58 +/- 0.55 | -62.7 +/- 4.5 | 0.7 |
| 4 | B | lamp 5 positions | 40 | 100.0 | 0.293 | 0.263 | 0.199 | 0.980 | 13.77 +/- 0.41 | -61.9 +/- 4.4 | 0.6 |
| 5 | B | lamp 5 positions | 40 | 100.0 | 0.295 | 0.265 | 0.198 | 0.980 | 13.58 +/- 0.42 | -61.0 +/- 4.4 | 0.6 |
| 11 | A | Wi-Fi kept on, D9 | 20 | 100.0 | 0.154 | 0.131 | 0.101 | 1.042 | 12.64 +/- 0.54 | -64.6 +/- 4.4 | 0.3 |
| 12 (not pooled) | A | Wi-Fi off between uploads, D9 | 20 | 100.0 | 0.153 | 0.130 | 0.0760 | 1.042 | 12.89 +/- 0.54 | -45.5 +/- 4.4 | 0.3 |
| **All** |  | 6 runs pooled | 220 |  | 1.67 | 1.45 | 1.09 | A 1.0418, B 0.9801 | **13.50 +/- 0.50** | **-62.1 +/- 4.5** | 0.6 |

Run 12 is not pooled (another configuration).

## Calibration (runs 900-999, both panels fixed side by side)

| Panel on mount | Runs | Minutes | k_cal | U (k = 2) | Method |
| --- | --- | --- | --- | --- | --- |
| A | 900 | 40 | 1.0418 | 0.0050 | standard error over 8 blocks of 5 min |
| B | 901 | 40 | 0.9801 | 0.0035 | standard error over 8 blocks of 5 min |

Measured both ways round, k splits into the two panels' ratio A/B = 1.0310 and the tracked/fixed INA219 channel ratio = 1.0105.

## Uncertainty budget - all tracking runs pooled

| Source | Type | Distribution | u, gross (pp) | u, net (pp) | dof |
| --- | --- | --- | --- | --- | --- |
| k_cal, panel A on the tracker (runs 900) | A | normal | 0.171 | 0.171 | 7 |
| k_cal, panel B on the tracker (runs 901) | A | normal | 0.073 | 0.073 | 7 |
| INA219 offset on the panel channels, left after k_cal (2 mA, 15 ohm loads) | B | rectangular | 0.048 | 0.048 | inf |
| INA219 + shunt gain, use channel against fixed channel (0.7 % each) | B | rectangular | 0.000 | 0.756 | inf |
| INA219 offset on P_use (2 mA x 2 channels at 4.97 V) | B | rectangular | 0.000 | 2.058 | inf |
| resolution (0.1 mA current LSB) | B | rectangular | 0.003 | 0.004 | inf |
| repeatability between 6 runs | A | normal | 0.163 | 0.507 | 5 |
| **combined, gross** |  |  | u_c = 0.252 |  | nu_eff = 15.1 |
| **combined, net** |  |  |  | u_c = 2.259 | nu_eff = 1954.1 |

Gross gain 13.50 +/- 0.50 % (U = 2 u_c); with the t-factor for nu_eff (k = 2.13): +/- 0.54 %.
Net gain -62.1 +/- 4.5 % (U = 2 u_c); with the t-factor (k = 1.96): +/- 4.43 %.

Cross-check without k_cal: geometric mean of the raw ratios with A and with B on the tracker gives a gross gain of 14.7 % (R_A = 1.1814, R_B = 1.1141); panel swap cancels the difference between the panels, not between the two INA219 channels; the calibrated figure removes both.

Break-even: tracking added 53.2 mW on average and the tracker used 298.2 mW, so the panels would have to be 5.6 times larger (same consumption) for the net gain to reach zero.

## Consumption by tracker state (P_use, field 3)

| State | Mean (mW) | SD (mW) | Minutes | Share of minutes (%) | Share of energy (%) |
| --- | --- | --- | --- | --- | --- |
| TRK | 289.9 | 10.5 | 260 | 74.3 | 72.6 |
| MOV | 350.0 | 10.4 | 40 | 11.4 | 13.5 |
| IDL | 290.1 | 10.5 | 50 | 14.3 | 14.0 |

Mean over all minutes: 296.8 mW +/- 16.8 mW (U, k = 2; INA219 gain, shunt and offset).

Model (docs/energy/power_budget.md): case (a) always awake, Wi-Fi on, servo powered = 299 mW; case (b) data link as built = 120 mW. Measured / case (a) = 0.99: inside the +/-20 % acceptance of sub-objective AM-1.

Against the monthly break-even budgets of power_budget.md section 5: 10.2 times the December budget (29 mW); budget above the measured mean in: May, June and July.

Movement (MOV minus TRK, over the MOV minutes) is 2.3 % of the consumption; the rest is drawn whether or not the panel moves.

By run (bench step D9: compare the Wi-Fi kept on / off runs):

| Run | Label | TRK (mW) | MOV (mW) |
| --- | --- | --- | --- |
| 1 | lamp 5 positions | 289.8 | 351.4 |
| 2 | lamp 5 positions | 290.7 | 350.2 |
| 3 | lamp 5 positions | 290.1 | 350.9 |
| 4 | lamp 5 positions | 290.4 | 351.6 |
| 5 | lamp 5 positions | 289.2 | 349.5 |
| 11 | Wi-Fi kept on, D9 | 288.7 | 349.1 |
| 12 | Wi-Fi off between uploads, D9 | 213.0 | 273.0 |
| 900 | calibration | 290.0 | 348.6 |
| 901 | calibration | 289.6 | 348.6 |

## Following error (tracking runs, states TRK/MOV/HLD)

Mean absolute error 0.57 deg, 95th percentile of |error| 1.5 deg, over 220 minutes.

## Data link

- Records stored: 370
- Completeness: 100.0 % (320 of 320 minutes, inside the 9 runs)
- No serial log given (--serial-log): uploads_ok not available; first_upload_utc falls back to the first stored record (uploaded within the upload interval after it).

## Notes

- 370 of 370 records are SIMULATED (s=1): not a measurement.
- Run 12 is listed but not pooled (another configuration): left out of the pooled gains, P_use by state, the model check and the following error.
- The following error compares the panel with the tracker's own sun estimate from the photodiodes, so it is a control error, not an absolute pointing accuracy.
- Lamp tests: the gain depends on the lamp positions chosen; it is not a field (sun) gain.

## Values for the report placeholders

| Key | Value |
| --- | --- |
| `[TBM:E_trk_Wh]` | 1.67 |
| `[TBM:E_fix_Wh]` | 1.45 |
| `[TBM:E_use_Wh]` | 1.09 |
| `[TBM:k_cal]` | 1.0418 (panel A on the tracker) and 0.9801 (panel B on the tracker) |
| `[TBM:gross_pct]` | 13.50 |
| `[TBM:gross_u95]` | 0.50 |
| `[TBM:net_pct]` | -62.1 |
| `[TBM:net_u95]` | 4.5 |
| `[TBM:P_use_mW_by_state]` | 290 / 350 / 290 |
| `[TBM:P_use_mean_mW]` | 297 |
| `[TBM:P_use_u95_mW]` | 17 |
| `[TBM:model_ratio]` | 0.99 |
| `[TBM:dec_budget_ratio]` | 10.2 |
| `[TBM:breakeven_months]` | May, June and July |
| `[TBM:movement_share_pct]` | 2.3 |
| `[TBM:mae_deg]` | 0.6 |
| `[TBM:completeness_pct]` | 100.0 |
| `[TBM:n_minutes]` | 220 |
| `[TBM:n_records]` | 370 |
| `[TBM:uploads_ok]` | n/a |
| `[TBM:first_upload_utc]` | 2026-12-03 10:00 UTC |
