# Single-panel results: from the lab CSV to Chapter 4 (3 Dec 2026)

EEE3035 Group 8. Since 2 Dec there is **one** panel, run fixed (flat) and tracking one after the other under the same lamp positions. `py/single_panel_results.py` turns that session into `results.md`, `results.json` and three report figures. `py/report_results.py` (two panels at once, k_cal) is unchanged and still works for the old design.

Run ids follow `firmware/ble_transmission/lab_3dec/LAB_CARD_3DEC.md` (fw=ble3).

## Tonight, in 3 commands

```bash
# 1. the tests (43, about 5 s): nothing is trusted before they pass
python3 -m pytest analysis/py/test_single_panel_results.py -q

# 2. the results, from the CSV downloaded from the Bluetooth page before leaving the lab
python3 analysis/py/single_panel_results.py --csv G8_ble_20261203-20261203.csv --out analysis/results/3DEC

# 3. read "Check these before using any number" first, then the rest
less analysis/results/3DEC/results.md
```

Needs Python 3.9+ and matplotlib (figures only). Useful options: `--load-ohm 14.8` (the measured load), `--ina-offset-ma 0.3` (measured zero offset, see below), `--trim-min 0`, `--positions "8=-60,9=60"`, `--states "913=lamp off"`, `--initials "AM, CO"`, `--no-drift-correction`, `--panel-sign -1`.

If the page CSV is missing, any of these works instead (they can be mixed):

```bash
python3 analysis/py/single_panel_results.py --csv thingspeak_feeds.csv --out analysis/results/3DEC      # ThingSpeak > Data Import/Export > Export
python3 analysis/py/single_panel_results.py --lines board_lines.txt --out analysis/results/3DEC         # saved "M boot=..." lines
python3 analysis/py/single_panel_results.py --serial-log lab.txt --out analysis/results/3DEC            # CO's firmware, serial monitor
```

## Run ids

| Run | Meaning | Mode it must have |
|---|---|---|
| 0 | handling: left out | any |
| 900 | lamp reference: lamp at 0°, panel fixed; the **same id** at the start and at the end | fixed |
| 1PP | fixed, lamp at position PP | fixed |
| 2PP | tracking, lamp at position PP | tracking |
| 910 | own use: fixed, servo powered and idle, page connected | fixed |
| 911 | own use: the same with the page disconnected (minutes come back later) | fixed |
| 912 | own use: tracking while the lamp is swept (servo moving) | tracking |
| 5PP / 6PP | optional: fixed / tracking with the load replaced by a short | fixed / tracking |

PP to lamp angle: 01 = −45°, 02 = −30°, 03 = −15°, 04 = 0°, 05 = +15°, 06 = +30°, 07 = +45°, 08 = −60°, 09 = +60°. Each position stands for 1 h of sun. The tables are at the top of the script (`POSITIONS_DEG`, `STATE_RUNS`, `MODE_OF_RUN`) and can be changed with `--positions` and `--states`.

## Input formats

**1. Bluetooth page CSV** (`--csv`, the normal case). Columns are found by name, so their order does not matter: `created_at_utc, seq, p_trk_mw, p_fix_mw, p_use_mw, v_supply_v, state, run, sim, status, boot, uptime_s, n_readings, p_ard_mw, p_mot_mw, sun_raw, servo_raw` and, added on 3 Dec at the end, `p_sen_mw, mode, moved`. The panel power is in `p_trk_mw` when `mode` = T and in `p_fix_mw` when `mode` = F. A CSV from the 1 Dec page (without the last three columns) still works: the mode then comes from which of the two panel columns is filled, and there is no sensing figure.

**2. Board lines** (`--lines`, or `--csv` if the file holds lines): text with one line per minute, anything in front of the `M` is ignored:

```
M boot=3F2A91C0 seq=4 up=180.1 n=619 trk=464.0 ard=300.0 mot=150.2 sen=0.60 use=450.8 V=5.000 sun=97 srv=97 mov=1 m=T run=203 p=A*xx
```

`trk=` in mode T, `fix=` in mode F (the other is absent); `*xx` is the XOR checksum and is verified: a damaged line is dropped and counted. `boot`, `seq` and `run` are required; any other missing key becomes "unknown", never 0.

**3. ThingSpeak channel-1 CSV export** (`--csv`): `created_at, entry_id, field1..field8, status`. field1 = tracking power, field2 = fixed power, field3 = own use, field7 = volts, field8 = seq; the run comes from `r=` in the status (and the mode from `m=` if present, else from which of field1/field2 is filled). ThingSpeak has **no** Nano / servo / sensing split and no reading count, so figure F2 shows totals only and short minutes cannot be flagged. Prefer the page CSV.

**4. Serial-log fallback** (`--serial-log`): the raw serial monitor output of CO's firmware. Used lines:

```
 Panel: 123.4  Motor:56.7  Tracking System: 0.5  Arduino: 300.1      (mW, about every 100 ms)
Sun_angle: 97                                                          (printed when the angle changes)
```

`Sensor Readings: ...` and everything else is ignored. The runs are marked in one of two ways:

- **Marker lines in the log.** Put a line `# run 203` where a run starts and `# run 0` where it ends (type them into the saved log afterwards from the times in the lab notes, or let the logging tool insert them). Every reading after a marker belongs to that run.
- **A times file**: `--runs runs.csv` with the times written on the lab card. This needs a clock time in front of each log line (Arduino IDE "Show timestamp", or `pio device monitor --filter time`):

  ```
  run,start,end
  900,10:05:00,10:10:00
  101,10:12:30,10:17:30
  ```

The readings are averaged into 60 s minutes from the start of each run; `n` is the number of readings in the minute; the mode is taken from the run id (there is no mode tag, so a wrong mode cannot be caught); "moved" is a minute in which `Sun_angle` changed. Without time stamps the time is counted from the readings (`--sample-ms 100`).

## What the script does, and what each output means

`results.md` has eight sections; `results.json` holds the same numbers (`numbers` = flat names for quoting, for example `gross_gain_pct`, `P_use_mW`, `P_use_U_k2_mW`, `net_year_pct_measured`, `gain_months_measured`).

| Section | What it is | How to read it |
|---|---|---|
| Check these first | every warning | read before quoting anything |
| 1 Data hygiene | run 0 dropped; first minute after each run change dropped; minutes with fewer than half the median readings dropped; minutes whose mode does not fit the run id dropped; duplicates removed; completeness = minutes received / span of seq | F7/F8 evidence (E6) |
| 2 Lamp stability | panel power in the first and last run 900, drift in % | a drift over 2 % is flagged |
| 3 Fixed against tracking | per position: mean, SD, n for both modes and the ratio; gross gain = ΣE_track / ΣE_fixed − 1 with 1 h a position; bootstrap 95 % interval; paired t-test over the positions with its CI; each sweep alone | 4.3.5 (E5). The headline gain is drift-corrected when there are two reference runs; the uncorrected value is given beside it |
| 3b Short-circuit series | only if 5PP/6PP runs exist: gain in panel current (light), separate from section 3 | 4.7; see the note on √P below |
| 4 Own use by state | Nano, servo, sensing and total, mean ± 95 % CI, for 910, 911, 912, the tracking runs and the fixed runs | 4.3.2 (E2) |
| 5 Measured against modelled | 5.1 PVGIS check against the report's Section 3.1; 5.2 measured P_use against scenarios (a) to (d) and the December budget; 5.3 monthly net gain, break-even months and the "servo cannot hold unpowered" cases | 4.4, 4.5 |
| 6 Caveats | lamp ≠ sun; into 15 Ω, not MPPT; geometry against measurement | 4.7; quote, do not drop |
| 7 Figures | three figures with captions that end in `[AM]` | paste figure and caption together |
| 8 Named numbers | the content of `results.json -> numbers` | |

Figures (PNG at 300 dpi and SVG, exactly 16 cm wide, no text under 10 pt, Okabe-Ito colours plus different markers, line styles and hatches):

- `fig_f1_power_vs_position`: panel power against lamp position, fixed and tracking, bars ± 1 SD of the minute means.
- `fig_f2_puse_by_state`: own use by state, stacked Nano / servo / sensing, 95 % CI of the total, with the December budget of the report (71 mW) and of the PVGIS re-check (51 mW).
- `fig_f3_monthly_net_gain`: monthly net gain = PVGIS gain − measured own use, band = own use ± U, zero line = break-even.

### The statistics, in plain words

- **Pairs.** One panel, one load, one INA219 channel in both modes: the channel's scale error cancels in the ratio and no calibration factor is needed (E1 no longer applies). Each lamp position is a pair; sweeps are averaged first.
- **Paired t-test** on P_track − P_fixed over the positions (n = 7 or 9), 95 % CI from the t distribution. The differences are expected to differ (more gain at large angles), so this interval is wide and conservative; it answers "is the mean difference over the sweep above zero".
- **Bootstrap** (5000 resamples of the minutes inside every block, reference runs included): the repeatability of the gain for this lamp set-up. With 4 minutes a block it is a little too narrow (on simulated sessions it covered the truth in 51 of 60 cases, 85 %, where 95 % is nominal; the test asserts at least 80 %).
- **Drift.** The two runs 900 give the lamp drift; the correction divides each minute by the reference value interpolated in time. Because the card alternates the order (fixed first, then tracking first), most of the drift cancels anyway; the "worst case" row bounds what is left.
- **No ANOVA, no Tukey**: one panel and one sweep per position do not support them. Say so in 4.1 instead of running them.
- **Own use.** Mean ± 95 % CI over minutes (Type A), then combined with the INA219 limits (0.5 % current, 0.5 % voltage, 1 % shunt, 2 mA offset per channel, rectangular) into U (k = 2). Without a measured zero the offset term is about ± 20 mW on three channels and dominates. **Measure it:** note the three own-use readings with the loads disconnected and pass `--ina-offset-ma <largest reading in mA>`.

### The model side (section 5)

- PVGIS series used: `docs/energy/pvgis_PVcalc_horizNS_vs_flat_guildford.json`, monthly energy E_m for a fixed flat panel and a horizontal north–south axis tracker (PVGIS 5.3 PVcalc, SARAH-3 2005–2023, 14 % loss), × 5.4 W, ÷ days of the month. It was fetched from the PVGIS API on 3 Dec and agrees with the 2-decimal table already in `docs/energy/pvgis_Ed_per_kWp_guildford.json` (`fixed_flat|fixed`, `track_horiz_NS|inclined_axis`).
- **It does not reproduce the report's numbers, and the script says so instead of forcing it:** fixed flat 4.651 kWh/yr (report 4.65: agrees); tracked 6.431 kWh/yr, +38.3 % (report 6.45, +38.7 %); December extra energy 1.23 Wh/day = 51 mW (report 1.70 Wh/day = 71 mW). Both budgets are shown everywhere until the group settles which is right.
- Monthly net gain = (E_tracked − E_fixed − P_use × 24 h) / E_fixed, for four cases: `measured` (the tracking runs), `servo_only` (measured servo standby alone, always on), `servo_plus_c` (that plus the 12 mW of model scenario (c)), `servo_gated` (measured Nano + sensing, what a self-locking actuator would leave).

## Things the group must confirm

1. **Which December budget is right**, 71 mW (report) or 51 mW (PVGIS as in the repository)? LA's monthly table is needed to find the difference.
2. **Trim.** The first minute after every run change is dropped (default). The lab firmware already starts a fresh minute at each run change and the card says to wait for the servo to stop, so `--trim-min 0` may be justified; decide once and say which in 4.1.
3. **"Own use × 24 h".** The measured P_use is taken as constant all day (firmware never sleeps). Runs 2PP have the page connected, so the figure includes a live Bluetooth connection (run 910 − 911 gives its cost).
4. **Short-circuit sweep.** The board sends power, not current. With a short the script uses √P as the current, which only holds if the short is not touched between runs and the powers are well above the INA219 power step. If the group wants this series to carry weight, add the panel current to the line (`ima=` in the line or `i_panel_ma` in the CSV are read if present).
5. **Load value** actually fitted (15 Ω, 1 kΩ or 10 kΩ?): pass `--load-ohm`. The squared-irradiance caveat is written for a low-value resistor; with 1 kΩ or more the panel sits near open circuit and power barely follows the light at all, which changes caveat 2.
6. **Positions 08/09** measured after the second run 900 get the nearest reference value, not an interpolation (flagged in the notes).

## Example and tests

`results/EXAMPLE_SINGLE_PANEL_SIMULATED/` is the output of `--demo` on a simulated session (`py/single_panel_sim.py`: true gain 30 %, own use 120 mW, lamp drift 1 %, one damaged line and one short minute on purpose). **Simulated**: the word is in the header of `results.md`, in every figure title and in every caption. Regenerate with:

```bash
python3 analysis/py/single_panel_results.py --demo --out analysis/results/EXAMPLE_SINGLE_PANEL_SIMULATED
```

`py/test_single_panel_results.py` (43 tests): parsing of good, damaged and incomplete lines; missing keys; mixed and wrong modes; hand-computed gain, t-test and drift correction; recovery of the simulated truth within the stated intervals; coverage of the bootstrap over 30 seeds; page CSV, ThingSpeak CSV and serial log (markers, times file, no time stamps); the PVGIS check; the monthly arithmetic; figure width, text size and SIMULATED labels.
