# Bench method review — Group 8 solar tracker (E1/E2/E5)

Independent review, 5 Dec 2026. Inputs: `Bench_Test_Procedure_E1_E2_E5.pdf/.txt` (PDF), `EPS_Bench_Run_Sheets_v2_3dec1648.xlsx` (v2), `..._v1_3dec1438.xlsx` (v1), `report_text_5dec.txt` (report, line numbers = text-dump lines), `lem_firmware_3dec1119/` (read only, not built or run).

How it was checked: predictions recomputed from the PDF equations (`recompute_predictions.py`); every v2 formula read with openpyxl; a copy of v2 was filled with synthetic cosine-model data (3 % lamp drift, 0.5 mA background, 2° pointing offset) and recalculated in LibreOffice (`synthetic_test.py`). Not checked: behaviour in Excel itself, the final firmware (only the 11:19 snapshot exists; it has no `pos`, `watch`, `level` or current output), and the real mirror circuit (no schematic or transistor type; the mirror analysis is from the description in the brief).

**Bottom line.** The sun geometry, weights, row references, drift-correction direction and statistics formulas are right. The sheet predictions (A +97/+66, C +96/+102, D +78/+50) are right; the PDF's D lamp gain (+49 %) is wrong. The method's weak points are (1) the ×4 current mirror, which is an unverified non-linear element in the one quantity the result rests on, (2) no pointing check before 16 pairs although the firmware drives the servo 1:1 with a linkage measured at 2.7:1, (3) partly filled pairs silently enter the summary, and (4) the single-reading drift reference probably adds more scatter than it removes.

## 1. Issues

Severity: **H** = can produce wrong data or lose marks directly; **M** = should fix before the runs or the hand-in; **L** = tidy-up.

| ID | Sev | Where | What is wrong | Exact fix |
|---|---|---|---|---|
| P1 | H | PDF p.3 table, row "D summer" | Lamp gain printed **+49 %**. Correct value is **+78 %** (recomputed +78.0 %; v1 and v2 Run Guide E28 = 0.7799, Pair D N39, report Table 4.1 all say +78 %). +49 % is the PVGIS figure copied into the wrong column. PDF goes in Appendix G, so a marker will see it disagree with Table 4.1. | Change to +78 %. |
| M1 | H | Mirror (4 Dec) vs PDF §2, §3, pre-check 8; report 4.1.4, Fig 4.2, Table 2.6 F4–F5 | The measurement is no longer "panel on a 15 Ω load". The panel is reverse-biased at about −4.3 V and its current is copied ×4 by five PNP transistors. Constant factors (×4, base-current loss) cancel in Σtrk/Σfix. **Non-linearity does not**: Early effect (output V_EC falls from ~5 V to ~0.3 V as current rises), β changing with current, self-heating of the four output transistors (they dissipate up to ~30 mW each, the reference ~10 mW; an un-degenerated mirror gains roughly 8 % per K of temperature difference), and hard clipping (M2). Fixed readings go down to cos 80° ≈ 0.17 of the 0° reading, so the mirror must be linear over at least 6:1, ideally 30:1. | Run the mirror calibration in Section 3 before any pair. If the transfer is not a straight line within ±2 %, either apply the calibration curve to every reading before summing, or remove the mirror and go back to the 15 Ω load (a 10 s mean of 100 samples already resolves well below the 0.1 mA step). Run at least pair A1 both ways as a cross-check. Rewrite report 4.1.4 / Fig 4.2 to describe what was actually used. |
| M2 | H | Mirror, R1 = 50 Ω | Output clips when 4·I_panel·50 Ω reaches about 4.8 V: INA219 reading cannot exceed **≈ 95 mA** (panel ≈ 24 mA). On 3 Dec the panel gave 3–5 mW in 15 Ω, i.e. 14–18 mA, which would be 57–73 mA after the mirror. The brightest (tracked) readings are the ones that clip, which squashes the gain. | Pre-check: lamp at 0°, panel level: INA reading must be < 70 mA. If higher, move the lamp back or cut R1 to 10–22 Ω. Write R1 and the reading on Pair A1. |
| M3 | H | v2 every pair `B16` `=B14/825`; Summary col K; report 4.1.2 "[TBM] mA against 825 mA" | With the mirror, B14 is ≈ 4× panel current, so light level over-reads ≈ 4× (18 mA panel → shows 8.7 % instead of 2.2 %). | `=IF(B14="","",B14/($B$17*825))` with B17 relabelled "Mirror ratio (INA mA ÷ panel mA), measured" (≈ 4; use 1 if no mirror). Better: use the DMM I_sc from pre-check 7 for the report figure. |
| M4 | H | PDF §3b "Motor/Arduino = P_use"; v2 col N; report E2 | The mirror draws about 5 × I_panel from the 5 V rail (≈ 90 mA, 450 mW at 18 mA panel). If that rail passes through the Nano's INA219 (0x40), "arduino mW" and P_use rise with light and E2 is wrong. | Feed the mirror from a 5 V point that does not pass through 0x40/0x42, or record P_use with the lamp off and the mirror idle. State which in 4.3.2. |
| M5 | H | Final firmware (not available) | The S-line "I … mA" must come from `getCurrent_mA()`. v1 Run Guide B15 describes current as "power ÷ bus voltage"; with bus ≈ 0 V that gives garbage. The example line (4.876 mW, 18.031 mA → 0.270 V = 18.03 mA × 15 Ω) cannot distinguish the two. Also check negative currents are not clamped to 0 (the INA219 offset can be negative; the lamp-off reading must be allowed to go below 0 for the subtraction to work). | Read the final `main.cpp`. On the bench: lamp off, cover the panel: I should read a small steady value, not 0.000, `nan` or `inf`. |
| T1 | H | Firmware `main.cpp` line 213 (`target = sun_angle`), PDF "Known issues" (linkage 2.7° of panel per servo degree), PDF pre-check 5 | The servo is commanded 1:1 with the sensed sun angle while the linkage was measured at 2.7:1, and the sun angle is a 4-sensor centroid (not linear in angle). Pre-check 5 only tests direction. If the panel over-turns, E5 "pointing error ≤ 5°" fails and the gain undershoots (a 20° error costs 6–7 pp; over-turning to the stop at lamp ±23° costs far more). 16 pairs could be spent on a tracker that points wrongly. | New pre-check 5b: `track`, lamp at −58°, −23°, 0°, +23°, +58°; read the inclinometer. Each within ±5° → go. Otherwise fix the mapping first (servo = level + (sun − 90) ÷ ratio) or run and report the error honestly. Record the five angles on Pair A1. |
| S1 | H | v2 pair sheets `M35/M36` (C: M29/M30, D: M39/M40), Summary rows 5–20 | A partly filled pair shows a gain and is counted in the case mean. Test: 5 of 13 positions filled on B1 gave "lamp gain +170 %", n = 1 in the summary. Fixed and tracked sums can also cover different positions. | A-sheets: `M35: =IF(OR(COUNT(H20:H32)<ROWS(H20:H32),COUNT(M20:M32)<ROWS(M20:M32)),"",M33/H33-1)` and `M36:` same test with `M34/H34-1`. C: ranges 20:26, rows 27/28. D: ranges 20:36, rows 37/38. |
| S2 | M | v2 `H34`, `M34` (C: H28/M28, D: H38/M38) | Background is weighted by **all** rows (`SUM(F20:F32)*B13`) but the readings only by filled rows; wrong whenever a row is blank (tested: 72.82 vs correct 74.60). Harmless once S1 is applied, but fix both. | `H34: =IF(COUNT(H20:H32)=0,"",SUMPRODUCT(F20:F32,H20:H32)-SUMPRODUCT(F20:F32,--ISNUMBER(H20:H32))*N($B$13))`; `M34:` same with M, times the existing drift factor. |
| S3 | M | v2 `B14/B15` and the `×B14/B15` factor in M33/M34; report 4.1.5 "panel is level in both runs" | (a) One 10 s reading per run is the whole drift reference. Lamp re-aiming error of 3 % on each reference gives SD ≈ (1+G)·√2·3 % ≈ **8 pp** per pair; real drift after a 10 min warm-up is probably 1–2 %. The correction may add more scatter than it removes. (b) In the tracked run the board is in `track` at lamp 0° (auto switches to track for good, `main.cpp` 209–211), so the panel is at 0° ± pointing error, not held level. 5° off → +0.4 %, 10° → +1.5 % bias on the gain. | Add an uncorrected gain beside the corrected one: `=IF(OR(COUNT(H20:H32)=0,COUNT(M20:M32)=0),"",(SUM(M20:M32)-COUNT(M20:M32)*N($B$13))/H33-1)`. Report the corrected gain only if B14/B15 differs from 1 by more than its repeatability (repeat the 0° reading 3 times, re-aiming each time, once). Check K at the 0° row is within ±5°. Reword 4.1.5: "tracked to 0° ± x°". |
| S4 | M | v2 one cell `B13` per pair; PDF §5 and report 4.1.4 say a lamp-off reading in **each run** | Sheet has one background for both runs. With the mirror the background also carries the panel's reverse leakage and mirror offset, which drift with temperature. | Add a second yellow cell "Background, tracked run" and use it in B15, M33, M34 (or enter the mean of the two in B13 and say so in 4.1.4). |
| S5 | M | Summary `F32:F35` "Drift visible?", `E31` label | Compares the order difference with the SD of all four pairs, which already contains the order effect. With 2 + 2 pairs it says "yes" on pure noise 42 % of the time (200 000-trial simulation; in the synthetic sheet test case D said "yes" with no order effect), and when the difference is real it nearly always fires. Label "Spread within pairs (SD)" is wrong: it is the SD between pairs. | Relabel E31 "SD between pairs (all 4)". Report the difference as a number, not a test (a proper test has 2 df and needs &#124;diff&#124; > 4.3 × pooled within-order SD). Change F32 text to "larger than SD: discuss in §4.7". |
| S6 | M | Summary row 23–27; report line 324 (O3: "predicted **lamp** gain within ±15 pp") vs Table 4.2 E5 ("predicted gain") | SD, t and CI exist only for the clear-day gain; the lamp gain has a mean only. O3 names the lamp gain, the summary header calls clear-day gain "the main result". | Pick one for the pass criterion and say it in O3 and E5 (recommend: both, lamp gain = geometry check, clear-day gain = headline). Add lamp-gain SD and CI columns: copy D24:F24 with `$F` → `$D` and `C24` → `H24`. |
| S7 | L | v2 `B14`, `B15` on all 16 pair sheets | Number format is `0.0%`: 18.0 mA displays as "1800.0%". | Format `0.0`. |
| S8 | L | v2 `N(+range)` in H34, M34, L37, Summary D24:D27 | Works in LibreOffice (tested). Not verified in Excel/Excel Online. Blank cells need no `N()` in SUMPRODUCT. | Use the S2 formula; `L37: =IF(COUNT(L20:L32)=0,"",SUMPRODUCT(--ISNUMBER(L20:L32),ABS(K20:K32-C20:C32))/COUNT(L20:L32))`. Type three fake rows in Excel and check before the lab. |
| S9 | L | Summary col J "Mean P_use" | = motor + arduino, but the motor channel read 0 on 3 Dec. P_use is then the Nano only and understates consumption. | Add the DMM servo holding power (5 V × I) by hand; note it on the summary. |
| M6 | M | v2 `A17/B17` "Load resistor across panel (Ω)", Run Guide A14, A20–A21, header H19/M19; PDF §2 last paragraph, §3 apparatus, pre-check 7–8, "Known issues" rows 1 and 5, §8 error table row "Load resistor too large"; report 4.1.4 "Instruments", Table 2.6 F4–F5 | All written for the 15 Ω load. With the mirror there is no load resistor; R1 = 50 Ω is on the mirror output, not across the panel; "< 400 mA" is no longer the binding limit (M2 is); H/M columns hold mirror output, not panel current. "Power is still logged for reference" is void: panel-channel bus voltage ≈ 0 V, so panel mW ≈ 0. | Reword once the mirror decision (M1) is made. Minimum: relabel H19/M19 "INA219 panel-channel current (mA) (= k × panel current)", B17 as in M3, and delete the panel-power statements. |
| C1 | M | PDF §7 item 5: "December budget of **71 mW**" | Report uses **69 mW** everywhere (lines 327, 446, 481, 547, 1034; 1.66 Wh/day ÷ 24 h = 69.2 mW). | 69 mW. |
| C2 | M | PDF p.3 table and v2 Run Guide A30, Summary A29: PVGIS "+115 % (2 Dec 2021)", "+49 % (20 Jun 2022)" | Report Table 4.1 now gives +90 % (84–96 %) and +47 % (45–49 %) (five clearest days), and its text "within 3 pp in summer and 12 pp in winter" matches those. PDF/sheets carry the old single-day values. | Replace with +90 % and +47 % in PDF and both sheet notes. |
| C3 | M | Report 3.1.2 line 490 and Table 3.1 (b) "As built: awake, radio off, **servo gated**, 2.64 Wh/day, +17.4 %" vs 4.7 line 1147 "as built … servo stays powered … **−1.4 %** a year" | The servo holds only while powered, so as built = MCU 2.5 + servo 2.4 ≈ 4.9 Wh/day (≈ 205 mW), not 2.64. The two sections give opposite signs for the same thing. The PDF's example S line shows the Nano alone at 301 mW. | One definition of "as built" (servo powered). Fix Table 3.1 row (b) label or add a row; make 3.1.3 and 4.7 quote the same number. Expect E2 to fail the 69 mW budget by a wide margin and say so plainly. |
| C4 | L | Report Table 2.6 F2 "5° dead band"; firmware `DEADBAND 3` (sun-angle units); PDF "servo dead band about 1°"; 3.1.2 "5° dead band" | Three different dead-band numbers. | State which is which (tracking dead band 3 units on the 0–180 scale; servo's own ≈ 1°); a 5° dead band cannot meet a ±5° pointing spec with margin. |
| C5 | L | ±45° vs ±60° | No conflict in the bench documents: PDF Fig 1, report Fig 4.1 caption, 3.1.1, 4.1.3 and all sheets (B11 = 60) use ±60° (hard stops ±63°). ±45° appears only as the Design Brief value in Table 2.6 F2/F3 (lines 410, 415) and for a literature tracker (line 247). | None; check the figure images in Word still show ±60°. |
| C6 | L | t value: Run Guide C4 "3.18 (4.30 for 3)"; PDF §7 and report 4.1.5 "3.182"; Summary `TINV(0.05,n−1)` = 3.1824 | Consistent (rounding only). | None. |
| C7 | L | Run Guide B17 "stopwatch until the panel stops"; PDF §5 "no stopwatch is needed"; PDF apparatus lists a stopwatch | Contradiction on how settle time is taken. The `watch`/W lines are not in the firmware snapshot. | If the final firmware has W lines, delete "stopwatch" from B17; otherwise keep the stopwatch. |
| C8 | L | Report 4.1.3 "checked with a 1.2 m measuring tape" vs PDF "knotted string"; report 4.1.5 "each run ≈ 9 minutes" vs Run Guide B4 "pair ≈ 20 min (C 10, D 25)" | Minor wording; times agree (2 runs + changeover). | Align wording. |
| C9 | L | PDF "16 V / 400 mA range … 0.05 mA steps"; report 4.1.4 "0.05 mA resolution" | 0.05 mA is the library's calculation step. The INA219 ADC step is 10 µV across 0.1 Ω = **0.1 mA**. | Say 0.1 mA. |
| C10 | L | PDF header "Nov 25, 2026"; PDF example S line "pos 4 … panel angle 5" (pos 4 of case A is −58°); pair sheets A2 text on tracked-first pairs lists `hold → run 103` first | Stale date; illustrative example that does not match a real position; run order text could mislead on even pairs. | Date 3 Dec; mark the example "illustrative"; on even pairs write "auto → run 104 … then hold → run 103". |
| C11 | L | Position counts and run numbers | Consistent everywhere: A/B 13, C 7, D 17 (PDF p.1, Run Guide D25:D28, Table 4.1); 16 pairs; runs 101–108, 201–208, 301–308, 401–408, odd = fixed, even pairs tracked-first. Lamp angles in PDF §5 = Run Guide rows 34–50 = pair sheets (rounded). Report "no lamp position between 0° and ±15°" holds (smallest is ±15.4°, case D). | None. |

### Formula check, v2 (Pair A1 / C1 / D1 and Summary)

| Item | Cells | Verdict |
|---|---|---|
| Lamp-0° reference rows | A1 `B14=H26`, `B15=M26` (12:00 is row 26); C1 `H23/M23`; D1 `H28/M28` | Right on all 16 sheets; row-3 text names the same row. |
| Background subtraction, unweighted | `H33`, `M33` (C 27, D 37) | Right (COUNT × B13). |
| Background subtraction, weighted | `H34`, `M34` | Right only when every row is filled → S2. |
| Drift correction direction | tracked × `B14/B15` | Right (lamp 3 % brighter in the tracked run was removed exactly in the synthetic test). See S3 for noise and the "level" assumption. |
| Lamp gain, clear-day gain | `M35`, `M36` (C 29/30, D 39/40) | Right arithmetic; reproduced the predictions on synthetic data. Missing completeness guard → S1. |
| Predicted cells | `N35/N36`, C `N29/N30`, D `N39/N40`, Run Guide E25:F28 | Right (hard-coded; match recompute to 0.1 pp). |
| Weights, β, altitude | cols C–F | Right; weights differ from my recompute by ≤ 0.002 (rounding). w = 0 at altitude 0 is fine. |
| Pointing error | `L20…` `=K−C`, blank beyond ±B11 | Right. |
| Mean &#124;error&#124; within limit | `L37` (C 31, D 41) | Right in LibreOffice → S8 for Excel. |
| Max settle | `J38` (C 32, D 42) | Right. |
| Mean P_use | `N33` | Right arithmetic → S9. |
| Light level | `B16` | Right for the 15 Ω load; wrong with the mirror → M3. |
| Summary row links | rows 5–20 | Right: A/B → M35, N35, M36, N36, L37, J38, N33; C → M29…N27; D → M39…N37. |
| n, mean | `B24`, `C24`, `H24:J24` | Right. |
| SD | `D24` | Right (sample SD, n − 1; matched a hand calculation). |
| t, CI | `E24 =TINV(0.05,n−1)`, `F24 = t·SD/√n` | Right (two-tailed; 3.182 for n = 4). |
| Predicted | `G24` INDEX/MATCH | Right. |
| Fixed-first vs tracked-first | `B32:D35` | Means and difference right; the yes/no rule is weak → S5. |

## 2. Recomputed predictions

φ = 51.24°, stop ±60°, Meinel beam with Kasten–Young air mass, hourly solar times. Script: `recompute_predictions.py`.

| Case | n | Lamp gain (mine) | Clear-day gain (mine) | v1 + v2 sheets | PDF p.3 | Report Table 4.1 |
|---|---|---|---|---|---|---|
| A equinox | 13 | +97.1 % | +65.7 % | +97.1 / +65.7 | +97 / +66 | +97 / +66 |
| C winter | 7 | +96.4 % | +102.3 % | +96.4 / +102.3 | +96 / +102 | +96 / +102 |
| D summer | 17 | **+78.0 %** | +49.5 % | +78.0 / +49.5 | **+49** / +50 ✗ | +78 / +50 |

Sensitivity (lamp / clear-day gain, %):

| Case | stop ±45° | ±60° | ±63° | no stop |
|---|---|---|---|---|
| A | +85 / +59 | +97 / +66 | +99 / +66 | +104 / +68 |
| C | +85 / +91 | +96 / +102 | +98 / +104 | +101 / +107 |
| D | +69 / +46 | +78 / +49 | +79 / +50 | +82 / +51 |

Reflection at steep angles (not in the cosine model; Martin–Ruiz loss model, a_r = 0.16–0.20 for a glass-fronted panel, my assumption) raises the expected **measured** gain:

| Case | Lamp gain shift | Clear-day gain shift |
|---|---|---|
| A | +8 to +12 pp | +6 to +9 pp |
| C | +12 to +17 pp | +13 to +19 pp |
| D | +7 to +10 pp | +4 to +6 pp |

So the report's "7–10 pp" (4.1.5) is fair for A and D but too low for winter (C), where reflection alone can use up the whole ±15 pp. The same model gives I₆₀/I₀ = 0.46–0.48, so the 0.45–0.50 linearity window is right.

Pointing error inside the limit costs little: 5° → < 1 pp, 10° → 1–2 pp, 20° → 6–7 pp.

## 3. Current mirror: do this on the bench

Does the current ratio still give the true geometric gain? Yes for anything that multiplies every reading by the same number (×4, base-current loss, a slow temperature change of the ratio, which the I_ref correction also removes). Yes for a constant offset (panel reverse leakage, mirror offset, room light) as long as the lamp-off background is taken through the same circuit. **No** for anything that changes the ratio with current level. That has to be measured.

1. **Bypass diode.** Dark, panel covered: the INA reading must be near zero (under ~1 mA). A large current means a bypass diode is conducting under reverse bias; the mirror cannot be used with this panel.
2. **Clipping.** Lamp at 0°, panel level: INA reading < 70 mA (hard ceiling ≈ 95 mA with R1 = 50 Ω on 5 V). Too high → lamp further away or R1 = 10–22 Ω.
3. **Mirror transfer curve (the key check).** DMM (mA) in series with the panel leg; lamp at 0°; tilt the panel by hand to 0, 30, 45, 60, 70, 80° and with the lamp off. At each, write DMM mA and INA mA (one S line). Plot INA against DMM: must be a straight line; ratio constant within ±2 % from the smallest fixed reading to the 0° reading. Write the ratio on Pair A1 (new B17). Not straight → correct every reading with the curve, or take the mirror out.
4. **Cosine check through the whole chain.** From the same data: reading(60°) ÷ reading(0°), background subtracted, = 0.45–0.50; reading(80°) ÷ reading(0°) ≈ 0.12–0.17. This replaces pre-check 8.
5. **Thermal settling.** Lamp 0°, panel level, `run 900`: watch six S lines (1 min). Change over the minute must be < 1 %. If it creeps, always take the **second** S line after each move, and consider 22–47 Ω in each of the five emitters with the transistors pressed together.
6. **Repeatability of the reference.** Three times: move the lamp away, back to the 0° mark, re-aim, one S line. The spread (max − min) ÷ mean is the noise of I_ref. Under 1 % → use the drift correction. Over 2 % → report the uncorrected gain (S3) and use the mean of three for I_ref.
7. **Background every run.** Lamp off, `pos 0`, one S line at the start of each run, mirror powered. Must not read exactly 0.000 (M5).
8. **Supply.** Check where the mirror's 5 V comes from. If it is behind the 0x40 INA219, P_use is wrong (M4).
9. **Cross-check pair.** Run A1 once with the mirror and once with the plain 15 Ω load. The two lamp gains should agree within ~5 pp. This is the evidence for 4.1.4 that the mirror did not distort the gain.
10. **Pointing check (T1)** at −58°, −23°, 0°, +23°, +58° before pair A1.
11. Keep every log file; write R1, the mirror ratio, the transistor type and the 5 V source on Pair A1. Photograph the circuit for Appendix G.

Report text to change if the mirror stays: 4.1.4 (measured quantity is the panel's photocurrent under ≈ 4 V reverse bias, copied ×k; linearity shown by step 3, not by the 15 Ω load line), Fig 4.2 caption, 4.1.4 "Instruments", Table 2.6 F4–F5, 4.7 (add mirror linearity as a limitation), PDF §2–§4.

## 4. Statistics

- **n = 4 with t(0.975, 3) = 3.182 is the right calculation** for a mean of four independent pair gains. Each pair must be a complete, separately set-up pair (S1). The alternating order puts any order effect into the SD, which makes the CI wider, not biased.
- **Expected CI half-width = 1.59 × SD**: SD 5 pp → **±8 pp**; SD 10 pp → **±16 pp**. With 3 pairs (t = 4.303): ±12 pp and ±25 pp. With 2: useless (t = 12.7). Do not drop to 3 pairs per case; better 4 pairs of A and C than 3 of everything.
- **Option to narrow it:** if the SDs of A, C and D are similar, pool them (9 df, t = 2.262): half-width = 1.13 × pooled SD → ±6 pp / ±11 pp. Say so if used.
- **"Lower 95 % bound > 0"** is nearly automatic (expected gains +50 to +100 %, bound would need SD > 30 pp to fail). Keep it, but it shows only that tracking helps, not that the model is right.
- **"Prediction within ±15 pp of the measured mean"** is a tolerance, not a test, and it ignores the CI: with SD = 10 pp the CI (±16 pp) is wider than the tolerance, so a pass could be luck. Reflection alone is expected to shift A and D by 6–12 pp and C by 12–19 pp (Section 2). Suggested wording, set before the runs: "pass if the prediction lies within ±15 pp of the mean; the 95 % CI is reported beside it, and the result is called inconclusive if the CI half-width exceeds 15 pp". Compare against the cosine prediction and also quote the reflection-corrected one; expect the measured gain to sit **above** the cosine value. A measured gain below it points to pointing error, clipping or a non-linear mirror, not to reflection.
- State which gain the criterion uses (S6).
