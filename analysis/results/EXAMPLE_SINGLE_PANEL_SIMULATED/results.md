# Single-panel results - SIMULATED DATA - example only, not a measurement

> **SIMULATED DATA - example only, not a measurement.** Every number and figure below comes from `analysis/py/single_panel_sim.py`. Do not quote any of them in the report.

Made by `analysis/py/single_panel_results.py` from: simulated_board_lines_SIMULATED.txt (board lines, 186 minutes). One panel, run fixed (flat) and tracking one after the other under the same lamp positions; each lamp position stands for 1 h of sun. Numbers by name are in `results.json` (`numbers`).

## Check these before using any number

- Short-circuit series (5PP/6PP): the records carry no panel current, so sqrt(power) was used as the current. Check in section 3b that the powers are well above the sensor's step.
- 1 damaged or incomplete line(s) were dropped.
- 1 minute(s) left out: fewer than 300 readings in the minute.
- Minutes are missing inside the record (see completeness): fetch them from the board again if it is still powered.

## 1. Data hygiene

| Item | Value |
|---|---|
| Minute records read | 186 (0 duplicate(s) removed, 1 damaged line(s) dropped) |
| Used | 128 |
| Left out: handling (run 0) | 10 |
| Left out: first 1 minute(s) after each run change | 47 |
| Left out: too few readings in the minute (n < 300; median n = 600) | 1 |
| Left out: mode tag does not fit the run id | 0 |
| Completeness (minutes received / span of seq, all boots) | 99.5 % |
| Boot 51A0D3C7 | seq 1 to 187, 186 received, 1 missing (seq 40) |

Completeness counts the minutes between the first and the last record of each boot; minutes lost before the first or after the last record are not seen.

| Run | Occurrence | Minutes | Used |
|---|---|---|---|
| 900 | 1 | 4 | 3 |
| 101 | 1 | 4 | 3 |
| 102 | 1 | 4 | 3 |
| 103 | 1 | 4 | 3 |
| 104 | 1 | 4 | 3 |
| 105 | 1 | 4 | 3 |
| 106 | 1 | 4 | 3 |
| 107 | 1 | 4 | 3 |
| 201 | 1 | 3 | 2 |
| 202 | 1 | 4 | 3 |
| 203 | 1 | 4 | 2 |
| 204 | 1 | 4 | 3 |
| 205 | 1 | 4 | 3 |
| 206 | 1 | 4 | 3 |
| 207 | 1 | 4 | 3 |
| 910 | 1 | 5 | 4 |
| 911 | 1 | 5 | 4 |
| 912 | 1 | 5 | 4 |
| 201 | 2 | 4 | 3 |
| 202 | 2 | 4 | 3 |
| 203 | 2 | 4 | 3 |
| 204 | 2 | 4 | 3 |
| 205 | 2 | 4 | 3 |
| 206 | 2 | 4 | 3 |
| 207 | 2 | 4 | 3 |
| 101 | 2 | 4 | 3 |
| 102 | 2 | 4 | 3 |
| 103 | 2 | 4 | 3 |
| 104 | 2 | 4 | 3 |
| 105 | 2 | 4 | 3 |
| 106 | 2 | 4 | 3 |
| 107 | 2 | 4 | 3 |
| 900 | 2 | 4 | 3 |
| 501 | 1 | 3 | 2 |
| 601 | 1 | 3 | 2 |
| 502 | 1 | 3 | 2 |
| 602 | 1 | 3 | 2 |
| 503 | 1 | 3 | 2 |
| 603 | 1 | 3 | 2 |
| 504 | 1 | 3 | 2 |
| 604 | 1 | 3 | 2 |
| 505 | 1 | 3 | 2 |
| 605 | 1 | 3 | 2 |
| 506 | 1 | 3 | 2 |
| 606 | 1 | 3 | 2 |
| 507 | 1 | 3 | 2 |
| 607 | 1 | 3 | 2 |

## 2. Lamp stability (reference run 900)

| Reference run | Panel power, mean (mW) | SD (mW) | Minutes |
|---|---|---|---|
| 1 | 449.9 | 3.00 | 3 |
| 2 | 454.0 | 2.64 | 3 |

Drift from the first to the last reference run: **+0.92 %** (± 1.42 %, 95 %, from the scatter of the minutes) over 137 min. This is a drift of the power into the load; in the regime where power goes as irradiance squared the lamp itself drifted by about half of it.

## 3. Fixed against tracking, per lamp position

| Lamp position | Angle (°) | Fixed: mean (mW) | SD | n | Tracking: mean (mW) | SD | n | Ratio |
|---|---|---|---|---|---|---|---|---|
| 1 | -45 | 228.7 | 1.0 | 6 | 454.3 | 2.2 | 5 | 1.987 |
| 2 | -30 | 340.1 | 2.4 | 6 | 453.1 | 2.4 | 6 | 1.332 |
| 3 | -15 | 423.0 | 3.6 | 6 | 451.7 | 3.6 | 5 | 1.068 |
| 4 | +0 | 451.4 | 2.8 | 6 | 450.7 | 3.2 | 6 | 0.998 |
| 5 | +15 | 421.5 | 2.8 | 6 | 450.9 | 1.8 | 6 | 1.070 |
| 6 | +30 | 340.2 | 2.9 | 6 | 450.4 | 1.9 | 6 | 1.324 |
| 7 | +45 | 228.3 | 2.4 | 6 | 452.3 | 2.7 | 6 | 1.981 |

Mean = mean of the block means (one block per sweep), after the drift correction; SD and n are over all used minutes of that position. 

| Quantity | Value |
|---|---|
| Energy over the sweep, fixed (7 positions x 1 h) | 2.433 Wh |
| Energy over the sweep, tracking | 3.164 Wh |
| **Gross tracking gain** = ΣE_track / ΣE_fixed − 1 (drift-corrected) | **+30.0 %** |
| 95 % interval, bootstrap over minutes (5000 resamples) | +29.7 to +30.3 % |
| Gain without the drift correction | +30.0 % |
| Effect of the drift correction | +0.00 percentage points |
| Worst case if the whole drift lay between the fixed and the tracking runs | ± 1.19 percentage points |
| Paired t-test on P_track − P_fixed per position | mean +104.3 mW, t(6) = 2.98, p = 0.025 |
| 95 % CI of the mean difference (t distribution) | +18.6 to +190.0 mW |
| The same interval as a gain | +5.4 to +54.7 % |
| Sweep 1 alone (7 position(s)) | +30.2 % |
| Sweep 2 alone (7 position(s)) | +29.8 % |
| Between complete sweeps (n = 2) | mean +30.0 %, SD 0.24, 95 % CI ± 2.2 percentage points |

Assumptions behind the intervals:

- **Pairing.** The same panel, load and INA219 channel are used in both modes and the lamp is put back at the same positions, so each position is a pair and any scale error of the channel cancels in the ratio. The lamp must give the same light in both halves of a pair: section 2 checks that.
- **Paired t-test.** The pairs are the lamp positions (sweeps averaged first), n = 7. The test asks whether the mean difference over the positions is zero. The differences are not expected to be equal (the gain grows with the lamp angle), so their spread is mostly real, the interval is wide, and it should be read as conservative. It assumes the differences are roughly normal; with n this small that cannot be checked.
- **Bootstrap.** Minutes are resampled inside each block (and inside the reference runs). It assumes the minutes of a block are independent readings of a steady value; with only a few minutes per block the interval is somewhat too narrow, and slow drifts inside a block make it narrower still. It is the repeatability of this lamp set-up, not the uncertainty of a yield.
- **No ANOVA.** With one panel and this few sweeps there is nothing an ANOVA would add; the sweep-to-sweep line above is the repeat evidence.

## 3b. Short-circuit series (runs 5PP fixed, 6PP tracking; load replaced by a short)

Quantity compared: sqrt of the panel power (proportional to the current). Panel power in these runs: 3.7 to 7.4 mW.

| Lamp position | Angle (°) | Fixed | n | Tracking | n | Ratio |
|---|---|---|---|---|---|---|
| 1 | -45 | 1.92 | 2 | 2.70 | 2 | 1.405 |
| 2 | -30 | 2.36 | 2 | 2.70 | 2 | 1.147 |
| 3 | -15 | 2.62 | 2 | 2.69 | 2 | 1.029 |
| 4 | +0 | 2.70 | 2 | 2.69 | 2 | 0.997 |
| 5 | +15 | 2.62 | 2 | 2.70 | 2 | 1.032 |
| 6 | +30 | 2.35 | 2 | 2.70 | 2 | 1.152 |
| 7 | +45 | 1.94 | 2 | 2.69 | 2 | 1.390 |

**Isc-based gain** (Σ I_track / Σ I_fixed − 1, 7 positions): **+14.5 %** (bootstrap 95 %: +14.1 to +14.9 %); cosine geometry for these positions: +15.2 %. This is the gain in light, to set beside the gain in power into the load of section 3; it is a separate, shorter series and is not drift-corrected.

The board sends power, not current: √P was used as the current (with a short, P = I² x the small resistance left in the loop). That holds only if the short was not touched between runs and the powers above are many times the INA219 power step; if they are a few mW or less, do not use this figure.

## 4. Own use (P_use) by state

| State | Minutes | Nano (mW) | Servo (mW) | Sensing (mW) | Total (mW) |
|---|---|---|---|---|---|
| run 910: fixed, servo powered and idle, page connected (Bluetooth streaming) | 4 | 99.9 ± 2.1 | 18.5 ± 1.7 | 0.58 ± 0.04 | **119.1 ± 3.4** |
| run 911: fixed, servo powered and idle, page disconnected | 4 | 85.6 ± 1.5 | 19.1 ± 0.8 | 0.59 ± 0.10 | **105.3 ± 1.1** |
| run 912: tracking while the lamp is swept (servo moving) | 4 | 100.5 ± 1.9 | 79.8 ± 0.9 | 0.59 ± 0.10 | **181.0 ± 2.4** |
| tracking runs (2PP), all minutes | 40 | 100.1 ± 0.6 | 19.6 ± 0.3 | 0.61 ± 0.02 | **120.3 ± 0.7** |
| tracking runs, minutes with a servo move | 0 | n/a | n/a | n/a | **n/a** |
| tracking runs, minutes without a move | 40 | 100.1 ± 0.6 | 19.6 ± 0.3 | 0.61 ± 0.02 | **120.3 ± 0.7** |
| fixed runs (1PP), all minutes | 42 | 99.5 ± 0.4 | 19.5 ± 0.3 | 0.60 ± 0.02 | **119.5 ± 0.6** |

Mean ± 95 % CI (t distribution over the used minutes; minutes next to each other are not fully independent, so the CI is a lower limit of the real uncertainty). The first minute after each run change is left out, which also removes the slew to a new lamp position: the cost of moving is read from run 912, not from the tracking runs. Every run has the page connected except run 911.

## 5. Measured against modelled

### 5.1 PVGIS check (does the repository reproduce the report's Section 3.1?)

Series used: docs/energy/pvgis_PVcalc_horizNS_vs_flat_guildford.json, E_m (keys fixed_flat, track_horiz_NS); PVGIS 5.3 PVcalc, Guildford, 14 % loss, scaled to the 5.4 W panel; tracked = horizontal north-south axis, fixed = flat.

| Quantity | Report (3.1) | This script | Reproduced |
|---|---|---|---|
| Fixed flat, kWh/yr | 4.65 | 4.651 | yes |
| Tracked, kWh/yr | 6.45 | 6.431 | **no** |
| Yearly gain | +38.7 % | +38.3 % | **no** |
| December extra energy, Wh/day | 1.70 | 1.23 | **no** |
| December budget, mW average | 71 | 51.3 | **no** |

**Discrepancy, not forced.** The fixed-flat year agrees. The tracked year (6.431 kWh, +38.3 %) and above all December (1.23 Wh/day = 51 mW, a December gain of +50 %) do not match the report's 6.45 kWh, +38.7 % and 1.70 Wh/day (71 mW). With the 2-decimal E_d table instead of E_m the result is 6.430 kWh, +38.2 % and 1.19 Wh/day: the same conclusion. The report's December budget would need a December tracked yield of 0.770 kWh/kWp/day; PVGIS gives 0.683. That difference in one month is worth about 15 Wh of the 19 Wh gap in the year, so December is where the two differ most; the cause cannot be found from the repository (the report's own monthly table is needed). Until the group settles it, both budgets are shown below; the PVGIS one is the stricter.

### 5.2 Measured own use against the model

Measured P_use = **120.3 mW** (all used minutes of the tracking runs (2PP); n = 40 min). Type A (scatter) ± 0.7 mW (95 %); with the INA219 limits (scale 0.5/0.5/1.0 %, offset 2.0 mA per channel, Type B) the expanded uncertainty is **U = 20.0 mW (k = 2)**. As energy: 2.89 Wh/day if drawn 24 h a day.

| Model scenario (report Table 3.1) | Model (mW) | Measured / model |
|---|---|---|
| (a) always awake, Wi-Fi on, servo powered | 289.0 | 0.42 |
| (b) as built: awake, radio off, servo gated | 110.0 | 1.09 |
| (c) light sleep, 15-min uploads | 12.0 | 10.02 |
| (d) light sleep, hourly uploads | 7.5 | 16.04 |

Closest scenario: (b). Against the December break-even budget:

| Budget | mW | Measured / budget | Measured ± U is |
|---|---|---|---|
| Report, 1.70 Wh/day | 71 | 1.69 | above the budget |
| PVGIS re-check, 1.23 Wh/day | 51.3 | 2.34 | above the budget |

Moving: a minute with the servo moving (run 912) costs +61.9 mW more than an idle one (run 910). With 31 moves a day, each counted as a whole such minute (an upper limit), that adds at most 1.33 mW to the daily mean.

Bluetooth: with the page connected (run 910) the tracker draws +13.8 mW more than with it disconnected (run 911). This is the cost of a live connection, not of the radio itself, which keeps advertising.

### 5.3 Monthly net gain = (E_tracked − E_fixed − E_use) / E_fixed

E_tracked and E_fixed from PVGIS (5.1); E_use = P_use x 24 h. Band = P_use ± U.

| Month | Budget (mW) | Gross gain | measured | servo_only | servo_plus_c | servo_gated |
|---|---|---|---|---|---|---|
| Jan | 76 | +57 % | -34 % (-49 to -19) | +43 % | +34 % | -19 % |
| Feb | 132 | +52 % | +5 % (-3 to +12) | +44 % | +40 % | +12 % |
| Mar | 212 | +44 % | +19 % (+15 to +23) | +41 % | +38 % | +23 % |
| Apr | 305 | +40 % | +24 % (+22 to +27) | +37 % | +36 % | +27 % |
| May | 289 | +33 % | +19 % (+17 to +21) | +31 % | +29 % | +21 % |
| Jun | 287 | +30 % | +17 % (+15 to +19) | +28 % | +26 % | +19 % |
| Jul | 297 | +32 % | +19 % (+17 to +21) | +30 % | +29 % | +21 % |
| Aug | 273 | +36 % | +20 % (+17 to +23) | +33 % | +32 % | +23 % |
| Sep | 253 | +44 % | +23 % (+19 to +26) | +40 % | +38 % | +26 % |
| Oct | 160 | +49 % | +12 % (+6 to +18) | +43 % | +40 % | +18 % |
| Nov | 102 | +60 % | -10 % (-22 to +1) | +49 % | +42 % | +1 % |
| Dec | 51 | +50 % | -67 % (-87 to -48) | +32 % | +20 % | -48 % |
| **Year** | | +38.3 % | **+15.6 %** | **+34.8 %** | **+32.5 %** | **+19.3 %** |

| Case | P_use (mW) | Months with a net gain | Range over the band | Year net | December net |
|---|---|---|---|---|---|
| `measured`: as measured: all used minutes of the tracking runs (2PP) | 120.3 ± 20.0 | 9 (Feb, Mar, Apr, May, Jun, Jul, Aug, Sep, Oct) | 8 to 10 | +15.6 % (+11.9 to +19.4) | -67 % |
| `servo_only`: servo cannot hold unpowered: measured servo standby, always on, nothing else | 18.5 ± 11.5 | 12 (Jan, Feb, Mar, Apr, May, Jun, Jul, Aug, Sep, Oct, Nov, Dec) | 12 to 12 | +34.8 % (+32.6 to +37.0) | +32 % |
| `servo_plus_c`: servo always on (measured) + electronics of model (c), 12 mW | 30.5 ± 11.5 | 12 (Jan, Feb, Mar, Apr, May, Jun, Jul, Aug, Sep, Oct, Nov, Dec) | 12 to 12 | +32.5 % (+30.4 to +34.7) | +20 % |
| `servo_gated`: hypothetical self-locking actuator: measured Nano + sensing, servo off | 100.7 ± 16.3 | 10 (Feb, Mar, Apr, May, Jun, Jul, Aug, Sep, Oct, Nov) | 9 to 10 | +19.3 % (+16.2 to +22.4) | -48 % |

**The servo cannot hold the panel unpowered** (CO, 2 Dec), so its standby draw is on all day. Measured servo standby: **18.5 ± 11.5 mW** (U, k = 2; from state_910) = 0.44 Wh/day; the model assumed 100 mW (20 mA at 5 V). Row `servo_only` is that draw alone, `servo_plus_c` adds the 12 mW electronics of scenario (c): the best this servo allows even with a sleeping Nano. Row `servo_gated` is what a self-locking actuator (the worm-gear motor of the first BOM) would leave: the measured Nano and sensing circuit only.

## 6. Caveats: what these numbers are NOT

- **A lamp is not the sun.** One lamp at 1.2 m gives a narrow, uneven beam with almost no diffuse light and a different spectrum. The gain above belongs to this lamp, these positions and this load. It checks that tracking works and by roughly how much; it is not a yield forecast. Under an overcast sky (64 % of December light at Guildford is diffuse) a tracker gains little.
- **Into 15 Ω, not at the maximum-power point.** With a fixed resistor and dim light the panel acts as a current source, so P = I²R goes as irradiance **squared**: a 13 % gain in light reads as about 28 % in power. The measured ratio is "into 15 Ω" and overstates what an MPPT load would see; near the knee of the panel it understates it instead.
- **Geometry against measurement.** For these positions pure cosine geometry gives +15.2 % (power proportional to light) and +30.5 % if power goes as light squared; measured: +30.0 %. The fixed sweep fell off as cos^1.97 (fit of ln P against ln cos θ; 1 = linear, 2 = squared; diffuse light and the lamp's beam shape also enter). The load current (√(P/R), close to the short-circuit current and so to the light in the current-source regime) gained +14.9 %: that is the fairer figure to set beside geometry. Highest load voltage: 2.61 V.
- **1 h per position is a convention.** Seven positions of 15° stand for seven hours around noon on a clear equinox-like day; the real sun path, the season and the weather are in the PVGIS model (section 5), not in the lamp test.
- **Sequential, not simultaneous.** Fixed and tracking are measured at different times; the reference run bounds the lamp drift, but the panel also warms up under the lamp (lower voltage when hot), which the reference run only partly captures.
- **Own use is a bench figure.** It is the draw at the 5 V feed with the firmware of the day (no sleep), times 24 h. If the INA219 boards are fed from the Nano's 3V3 pin their own draw is inside the Nano figure; check the wiring before quoting the split. Without a measured zero offset the INA219 datasheet limit (2 mA per channel) dominates U: note the three readings with the loads disconnected and pass --ina-offset-ma.

## 7. Figures

![fig_f1_power_vs_position](fig_f1_power_vs_position.png)

**Figure F1.** SIMULATED DATA. Panel power into 15 Ω against lamp position, panel fixed (flat) and tracking; points are means, bars ± 1 SD of the minute means. Gross gain over the sweep +30.0 %. Data source: simulated_board_lines_SIMULATED.txt (board lines, 186 minutes) (SIMULATED, not a measurement). [AM]

![fig_f2_puse_by_state](fig_f2_puse_by_state.png)

**Figure F2.** SIMULATED DATA. Tracker's own use by state, split into Nano, servo and sensing circuit; bars are the 95 % CI of the total over minutes. Dashed line: December break-even budget of the report's model (71 mW); dotted line: the same budget from the PVGIS re-check. Data source: simulated_board_lines_SIMULATED.txt (board lines, 186 minutes) (SIMULATED, not a measurement); PVGIS 5.3 (docs/energy). [AM]

![fig_f3_monthly_net_gain](fig_f3_monthly_net_gain.png)

**Figure F3.** SIMULATED DATA. Monthly net gain over a fixed flat panel: PVGIS gain of a horizontal north-south axis tracker (5.4 W panel, Guildford) minus the measured own use drawn 24 h a day; band: own use ± U (k = 2). A month pays for itself where its line is above zero. Data source: simulated_board_lines_SIMULATED.txt (board lines, 186 minutes) (SIMULATED, not a measurement); PVGIS 5.3 (docs/energy). [AM]

## 8. Named numbers

`results.json` -> `numbers` holds every value above under a fixed name, for the report text:

| Name | Value |
|---|---|
| `simulated` | True |
| `minutes_read` | 186 |
| `minutes_used` | 128 |
| `minutes_handling_run0` | 10 |
| `minutes_trimmed` | 47 |
| `minutes_low_n` | 1 |
| `minutes_mode_mismatch` | 0 |
| `lines_damaged` | 1 |
| `completeness_pct` | 99.47 |
| `lamp_drift_pct` | 0.9187 |
| `lamp_drift_u95_pct` | 1.422 |
| `gross_gain_pct` | 30.01 |
| `gross_gain_basis` | drift-corrected |
| `gross_gain_uncorrected_pct` | 30.01 |
| `gross_gain_boot_lo_pct` | 29.74 |
| `gross_gain_boot_hi_pct` | 30.29 |
| `paired_t` | 2.979 |
| `paired_df` | 6 |
| `paired_p` | 0.02466 |
| `paired_mean_diff_mw` | 104.3 |
| `paired_gain_ci_lo_pct` | 5.361 |
| `paired_gain_ci_hi_pct` | 54.67 |
| `E_fixed_Wh` | 2.433 |
| `E_track_Wh` | 3.164 |
| `n_positions` | 7 |
| `n_sweeps` | 2 |
| `current_gain_pct` | 14.94 |
| `isc_gain_pct` | 14.47 |
| `isc_gain_boot_lo_pct` | 14.1 |
| `isc_gain_boot_hi_pct` | 14.85 |
| `geometric_cos_gain_pct` | 15.17 |
| `geometric_cos2_gain_pct` | 30.45 |
| `fixed_sweep_exponent` | 1.967 |
| `P_use_state_910_mW` | 119.1 |
| `P_use_state_910_ci95_mW` | 3.353 |
| `P_use_state_911_mW` | 105.3 |
| `P_use_state_911_ci95_mW` | 1.097 |
| `P_use_state_912_mW` | 181 |
| `P_use_state_912_ci95_mW` | 2.404 |
| `P_use_tracking_mW` | 120.3 |
| `P_use_tracking_ci95_mW` | 0.6565 |
| `P_use_tracking_moving_mW` | n/a |
| `P_use_tracking_moving_ci95_mW` | n/a |
| `P_use_tracking_still_mW` | 120.3 |
| `P_use_tracking_still_ci95_mW` | 0.6565 |
| `P_use_fixed_mW` | 119.5 |
| `P_use_fixed_ci95_mW` | 0.5779 |
| `P_use_mW` | 120.3 |
| `P_use_U_k2_mW` | 19.99 |
| `E_use_Wh_day` | 2.887 |
| `P_use_over_dec_budget_report` | 1.694 |
| `P_use_vs_dec_budget_report` | above |
| `P_use_over_dec_budget_pvgis` | 2.344 |
| `P_use_vs_dec_budget_pvgis` | above |
| `closest_model_scenario` | b |
| `net_year_pct_measured` | 15.63 |
| `net_dec_pct_measured` | -67.34 |
| `gain_months_measured` | 9 |
| `net_year_pct_servo_only` | 34.8 |
| `net_dec_pct_servo_only` | 32.02 |
| `gain_months_servo_only` | 12 |
| `net_year_pct_servo_plus_c` | 32.54 |
| `net_dec_pct_servo_plus_c` | 20.3 |
| `gain_months_servo_plus_c` | 12 |
| `net_year_pct_servo_gated` | 19.32 |
| `net_dec_pct_servo_gated` | -48.22 |
| `gain_months_servo_gated` | 10 |
| `moving_extra_mW` | 61.9 |
| `connection_extra_mW` | 13.75 |
| `servo_standby_mW` | 18.52 |
| `servo_standby_Wh_day` | 0.4446 |
| `pvgis_fixed_kWh_yr` | 4.651 |
| `pvgis_tracked_kWh_yr` | 6.431 |
| `pvgis_gain_pct` | 38.29 |
| `pvgis_dec_budget_Wh_day` | 1.232 |
| `pvgis_dec_budget_mW` | 51.31 |
| `pvgis_reproduces_report` | False |
