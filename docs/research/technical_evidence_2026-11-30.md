# Technical evidence base — EEE3035 Group 8 "Active Solar Tracker"

Compiled 30 Nov 2026. Numbers are paraphrased from the cited sources; reference numbers [n] point to the list at the end.
Labels used: **[derived]** = my own arithmetic from cited figures (re-check before quoting); **[unverified]** = bibliographic detail or claim not confirmed on a page I could open; **[grey]** = non-peer-reviewed source, use for illustration only.

---

## Executive summary

- **Literature gains are large but are clear-sky, MPPT, annual figures.** Reviews quote 10–100 % [1] and 22–56 % [3]; European modelling gives 20–25 % for single-axis in the British Isles and 20–35 % for two-axis [4].
- **PVGIS for Guildford (51.24°N, queried today) [20]:** annual gain over a fixed 38° panel is +25 % (vertical axis), +29 % (inclined axis), +33 % (two-axis). In **December** it falls to **+7 % / +13 % / +29 %**.
- **Scaled to 5.4 Wp [derived]:** December fixed yield about 6.3 Wh/day; single-axis tracking adds only **0.4–0.8 Wh/day** (the group's 0.70 Wh/day sits inside this). June adds about 7–8 Wh/day.
- **December light at Guildford is mostly diffuse:** PVGIS diffuse-to-global ratio is **0.64** for December (yearly range 0.54–0.80, 2005–2023) and 0.62 for January, against 0.51–0.53 in April–July [20].
- **Under overcast, tracking the sun loses.** A horizontal panel collected nearly 50 % more than a two-axis tracker in cloudy periods [7]; the annual value of "go flat when overcast" is about 1 % [8], up to 3 % at the most northerly European station studied [9].
- **Self-consumption decides the winter result.** As-built 2.87 Wh/day is about 46 % of the fixed panel's December yield and 4× the December tracking gain; 0.5 Wh/day is about 8 % and leaves a margin of roughly −0.1 to +0.3 Wh/day [derived]. Reviews quote tracker drives at only 2–3 % of the *gain* for large systems, and warn against tracking small panels [1].
- **Where the watts go:** ESP32-S3 modem-sleep is 22–36 mA at 80 MHz (about 1.7–2.9 Wh/day, matching the as-built figure), light sleep 240 µA, deep sleep 7–8 µA [22]. The SER0051 servo idles at up to 10 mA at 6 V, which is 1.4 Wh/day if left powered [28] [derived].
- **Measurement:** INA226 is 0.1 % max gain error, 10 µV max offset, 16-bit [26]; INA219 is 12-bit with 0.5 % (A) or 0.3 % (B) current error and 50–200 µV max offset [27]. The shunt tolerance (typically 1 %) dominates; a tracked-vs-fixed gain cannot be claimed to better than about ±2 percentage points without cross-calibrating the two channels [derived].
- **The 15 Ω load distorts the gain.** With an assumed 6 V / 0.9 A panel, 15 Ω crosses the maximum-power point near 440 W/m²; below that, power scales roughly with irradiance squared, above it power saturates [derived]. Measured gain is therefore not the MPPT gain and must be reported as "into 15 Ω".
- **Small prototypes that report net gain** almost all test on one or two sunny days and subtract motor energy only: 28.83 % gross to 28.31 % net [13]; 27.75 % gross to 26.83 % net [14]. None includes MCU, sensor or radio energy, which is the gap Group 8 can fill.

---

## 1. Published tracking gains vs fixed panels

### Reviews
- Mousazadeh et al. report a 10–100 % range depending on period and location, put tracker consumption at about 2–3 % of the added energy, and advise against tracking small panels because drive losses are high [1].
- Seme et al. give 22–56 % over fixed systems, note that dual-axis is often only a few points better than single-axis, and report tracking error of 0.14° for sensor-based against 0.43° for sensorless systems [3].
- Lee et al. tabulate closed-loop gains of 10–75 % and open-loop gains near 41 %, with pointing errors from 0.0003° to 1° [2].

### Europe and the UK (modelled)
- Huld, Šúri and Cebecauer (PVGIS-based): vertical-axis or inclined-axis single-axis trackers gain 20–25 % in Central Europe and the British Isles, about 30 % in southern Europe, over 50 % in northern Scandinavia. Horizontal N–S axis gives 10–20 %; horizontal E–W axis rarely reaches 10 %. Two-axis beats optimised single-axis by only 1.5–3 % [4].
- Optimised single-axis performs almost as well as two-axis; tracking is especially useful above 60°N [6]. (The widely cited Prog. Photovolt. paper [5] was not opened; cite from the original.)
- UK-specific measured evidence is thin. A current UKRI project states that tracking in high-latitude, overcast climates such as the UK is not well understood [G4].

### PVGIS run for Guildford (retrieved 30 Nov 2026) [20]
PVGIS 5.3, SARAH3, 2005–2023, 1 kWp crystalline silicon, 14 % loss, fixed 38° south; tracker axis/tilt 38°. Daily yield in kWh/kWp:

| Month | Fixed | Vertical axis | Inclined axis | Two-axis |
|---|---|---|---|---|
| Jan | 1.31 | 1.41 (+7.6 %) | 1.49 (+13.7 %) | 1.65 (+26.0 %) |
| Mar | 2.84 | 3.37 (+18.7 %) | 3.58 (+26.1 %) | 3.60 (+26.8 %) |
| Jun | 4.13 | 5.58 (+35.1 %) | 5.57 (+34.9 %) | 5.77 (+39.7 %) |
| Sep | 3.22 | 3.95 (+22.7 %) | 4.18 (+29.8 %) | 4.19 (+30.1 %) |
| Nov | 1.59 | 1.74 (+9.4 %) | 1.85 (+16.4 %) | 2.02 (+27.0 %) |
| **Dec** | **1.16** | **1.24 (+6.9 %)** | **1.31 (+12.9 %)** | **1.50 (+29.3 %)** |
| Year (kWh/kWp) | 1031 | 1287 (+24.8 %) | 1333 (+29.2 %) | 1372 (+33.0 %) |

Scaled to 5.4 Wp [derived]: December fixed 6.26 Wh/day; gain +0.43 Wh/day (vertical axis) or +0.81 Wh/day (inclined axis); June gain about +7.8 Wh/day. PVGIS assumes maximum-power operation, so these are upper bounds for a resistor-loaded panel in weak light (see Section 4).

### Small prototypes reporting net gain
| Study | Scale | Conditions | Gross gain | Consumption counted | Net |
|---|---|---|---|---|---|
| Lazaroiu et al. [12] | 142 Wp, single-axis, PLC + 12 V motor | 30 days May–June, 15 clear / 9 partial / 6 cloudy | 12–20 % daily | 50 W·s per 120° sweep; 100–200 W·s/day (motor only) | "a few percent" of output; on cloudy days movement did not pay back |
| Wang & Lu [13] | panel 835 × 518 mm, dual-axis, LDR | one partly cloudy day, Taiwan | 28.83 % (123.06 vs 95.52 Wh) | motor 0.5 Wh | 28.31 % |
| Fadhil et al. [14] | 35 W, dual-axis, Arduino Uno + LDR + servos | two sunny days, Baghdad | 27.75 % (97.63 vs 76.42 Wh) | motor 0.7 Wh | 26.83 % |
| Hammoumi et al. (conference version) [15] | sub-watt panel, Arduino Uno, 4 LDR, 2 servos | about 11-minute log | up to 44.57 % power | not reported | — |
| Frydrychowicz-Jastrzębska & Bugała [16] | 1 kWp dual-axis, hybrid control, Poznań (52°N) | 24 months | 35.6 % and 44.7 % per year | actuators included | as stated |

Pattern: prototypes count motor energy only, test in good weather, and never include controller or communications energy. At 5.4 Wp, a controller drawing tens of milliwatts is the dominant term, not the motor.

### Why gains collapse under diffuse light
- Tracking only raises the beam component (cosine of incidence). On a sunny day up to about 90 % of energy is direct [7], so tracking pays; under overcast the sky is roughly isotropic and the best orientation is the one that sees most sky.
- Kelly & Gibson: horizontal orientation captured nearly 50 % more than two-axis tracking during cloudy periods [7]; later work gives nearly 40 % on cloudy days and about 50 % on heavily overcast days, but only about 1 % per year [8].
- Mehrtash et al. (Toronto, 43.7°N): on an overcast winter day with albedo 0.2, dual-axis produced 46.9 % less than a latitude-tilted fixed panel while horizontal produced 21.4 % more; an overcast winter day delivers about 10 % of a clear one [11].
- Antonanzas et al. (BSRN stations, 28–60°N): going flat in cloud raised annual irradiation by 3.01 % at the northernmost station and 0.16 % at the sunniest; best single-day gain 19.91 % [9].
- Quesada et al. define a critical hourly global irradiance below which sun-tracking is ineffective; their abstract adds that parking horizontal is not worthwhile on overcast *summer* days in Montreal [10].

---

## 2. UK winter diffuse fraction and what it means for sensing

### Data for Guildford [20]
PVGIS monthly radiation, 2005–2023 means (range across years in brackets):

| Month | Horizontal (kWh/m²/month) | At 38° (kWh/m²/month) | Diffuse/global Kd |
|---|---|---|---|
| Nov | 30.9 | 56.7 | 0.60 (0.50–0.74) |
| **Dec** | **20.4** | **42.3** | **0.64 (0.54–0.80)** |
| Jan | 25.0 | 47.6 | 0.62 (0.56–0.71) |
| Feb | 40.3 | 63.5 | 0.60 (0.48–0.72) |
| Jun | 162.8 | 157.3 | 0.52 (0.41–0.68) |

- December horizontal irradiation is about one-eighth of June's; nearly two-thirds of it is diffuse. In the dullest December on record in this dataset 80 % was diffuse.
- Southern England averages about 114–128 W/m² annual mean horizontal irradiance, the best in the UK [21].
- Monthly means hide a bimodal reality: a few clear days carry most of the beam energy, and many overcast days carry almost none. A short December test will sample one mode or the other.

### Sensor-based vs astronomical vs hybrid
- Closed-loop (sensor) systems correct their own errors but hunt for the brightest patch under overcast, wasting motor energy and wearing the drive [17]; under changing weather they can use more energy than the panel produces, which is the stated reason for hybrids [3].
- Open-loop (ephemeris) systems are cheap and immune to cloud confusion but cannot correct installation or drift errors [2]. Solar position algorithms are far more accurate than a hobby servo needs: 0.0003° to 0.008° [2].
- Astronomical tracking still optimises only the beam; when the disc is hidden it collects less than a horizontal plane [18].
- Hybrid strategies in the literature: (a) ephemeris for pointing plus a sensor to trim error [16]; (b) irradiance threshold or persistence forecast to choose between tracking and parking flat [9], [10]; (c) intermittent stepping, which cuts actuator energy with almost no loss of gain [G1]; one prototype moved only every half hour [13].

### Implication for the BPX65 arc
- Under overcast the differential signal across the arc is small and noisy, so a pure "chase the brightest diode" rule will dither. A dead-band on the difference plus a minimum-sum threshold ("no clear sun, do not move") removes most wasted moves.
- For a single-axis tracker whose fixed twin is at the same tilt, the sensible overcast park position is the centre of travel, where the tracked panel equals the fixed one. The best possible overcast-day result is then gain ≈ 0 and net = −P_use. [derived]

---

## 3. Tracker self-consumption

### Published tracker electronics
- Large systems: drives use about 2–3 % of the gain [1]. A 25 m² open-loop concentrator used 1.16 kWh/day for computer, encoders and driver against 0.10 kWh/day for both motors: the electronics, not the motors, dominated [G1].
- Small prototypes: 0.5–0.7 Wh/day motor energy [13], [14]; 0.03–0.06 Wh/day for a PLC-driven 12 V geared motor [12].

### ESP32-S3 (Espressif datasheet v2.2, 2026) [22]
| Mode | Current | Power at 3.3 V | Energy if held 24 h [derived] |
|---|---|---|---|
| Wi-Fi TX 802.11b 1 Mbps, 21 dBm | 340 mA | 1.12 W | — |
| Wi-Fi TX 802.11n HT20 MCS7 | 283 mA | 0.93 W | — |
| Wi-Fi RX | 88 mA | 0.29 W | — |
| Modem-sleep, 240 MHz, idle (WAITI) | 32.9–47.6 mA | 0.11–0.16 W | 2.6–3.8 Wh |
| Modem-sleep, 80 MHz, idle | 22.0–36.1 mA | 0.07–0.12 W | 1.7–2.9 Wh |
| Modem-sleep, 40 MHz, idle | 13.2–18.8 mA | 0.04–0.06 W | 1.0–1.5 Wh |
| Light-sleep | 240 µA | 0.8 mW | 0.019 Wh |
| Deep-sleep (RTC timer) | 7–8 µA | 25 µW | 0.0006 Wh |

- Espressif's own measurements with Wi-Fi kept associated: modem-sleep 38–40 mA, modem-sleep with dynamic frequency scaling about 20 mA, automatic light-sleep 2.45 / 1.33 / 0.93 mA at DTIM 1 / 3 / 10, deep-sleep 6.8 µA [23]. Auto light-sleep at DTIM 3 is about 0.1 Wh/day [derived].
- Espressif warns that development boards draw more than bare modules because other circuits stay powered; it recommends a Joulescope or Nordic PPK2 for measurement and reports 8.14 µA deep sleep on a bare ESP32-S3-WROOM-1 [24]. The Nano ESP32 datasheet repeats 7 µA / 240 µA for the SoC alone and notes LEDs and other parts add to it; VIN is 6–21 V through an MP2322 buck regulator [25]. **Board-level sleep current must be measured, not assumed.**

### Wi-Fi connect + upload energy per transmission
- No peer-reviewed per-upload figure for the ESP32-S3 was found. One 2026 journal paper measures ESP32 transmission energy over a year but its numbers were not accessible [G2].
- Illustrative engineering budget [grey] for wake → DHCP connect → TLS → publish → sleep on a 60 s cycle: about 3.3 s awake, 120 µAh per cycle, 7.2 mA average. Static IP, cached BSSID/channel and session resumption cut awake time to about 1 s and the average to about 3 mA [G3].
- At 3.3 V that is roughly 0.40 mWh per upload unoptimised and 0.17 mWh optimised; at one upload per minute, **0.57 and 0.24 Wh/day** [derived]. Either figure is a large slice of the December gain, so upload cadence is a design variable, not a detail.
- Two cheaper patterns to test: stay associated with auto light-sleep (about 0.1 Wh/day baseline plus short TX bursts) or sample every minute but upload every 5–15 minutes in one batch.

### Servo and power gating
- DFRobot SER0051 (6 kg 180° clutch servo): 4.8–6 V; static current up to 10 mA at 6 V; no-load 60 mA; stall 1.65 A; cuts its own power after 5 s blocked [28]. Mapping of "DS-R001" to this part is **[unverified]**.
- Left powered, 10 mA × 6 V × 24 h = 1.44 Wh/day [derived], twice the December gain. The MOSFET switch is therefore the single most valuable power feature in the design.
- General servo behaviour: idle draw of tens to a couple of hundred mA while holding; stall around 1 A for standard sizes, scaling with voltage; supply must cover stall current [G5].
- With the servo unpowered the panel is held only by gear friction; wind back-driving is a mechanical risk to mention (clutch servo, plastic gears).

### Minor loads
- INA226 330 µA typical (about 0.026 Wh/day each); INA219 0.7 mA typical (about 0.055 Wh/day) [26], [27] [derived].

---

## 4. Measurement accuracy

### Datasheet figures
| Parameter | INA226 [26] | INA219 [27] |
|---|---|---|
| ADC | 16-bit | 12-bit |
| Shunt range / LSB | ±81.92 mV / 2.5 µV | ±40 to ±320 mV (PGA) / 10 µV |
| Bus range / LSB | 0–36 V / 1.25 mV | 0–26 V / 4 mV |
| Shunt offset | 2.5 µV typ, 10 µV max | 10–40 µV typ; 100–200 µV max (A), 50–100 µV max (B) |
| Gain error | 0.02 % typ, 0.1 % max | current error 0.5 % max (A), 0.3 % max (B) over temperature |
| Conversion time | 140 µs to 8.244 ms | 84–532 µs |
| Averaging | 1 to 1024 samples | 2 to 128 samples |
| Supply current | 330 µA typ | 0.7 mA typ |

### Worked uncertainty for this rig [derived; assumes 0.1 Ω ±1 % shunts, as fitted to common breakout boards — check the actual boards]
- Bright case, about 6 V and 0.4 A into 15 Ω: shunt voltage 40 mV. INA226 offset is 0.025 % of reading, gain 0.1 %; bus offset 7.5 mV is 0.13 %. Shunt tolerance ±1 % dominates.
- Overcast case, about 20 mA: shunt voltage 2 mV. INA226 offset becomes 0.5 %; INA219A offset (100 µV) becomes 5 %. **Use the INA226 on both panels**; an INA219 is not adequate for the low-light data that December will mostly produce.
- GUM method [30]: treat each datasheet limit ±a as a rectangular distribution, u = a/√3; combine independent terms in quadrature; report expanded uncertainty with k = 2 (about 95 %).
  - u(I)/I ≈ √[(1 %/√3)² + (0.1 %/√3)² + (offset/reading/√3)²] ≈ 0.58 % in bright light.
  - u(P)/P ≈ √[u(I)² + u(V)²] ≈ 0.6 %.
  - Energy is a sum of many samples: random noise averages away, systematic gain and shunt errors do not, so u(E)/E ≈ 0.6 %.
- Gain G = E_T/E_F − 1. With independent channels, u(G) ≈ (1 + G)·√[u_T² + u_F²] ≈ 0.85 percentage points, or **±1.7 points at k = 2**.
- Net gain G_net = (E_T − E_use − E_F)/E_F. Add the term u(E_use)/E_F. If E_use is measured to ±5 % and equals 8 % of E_F, that adds only ±0.4 points.
- Timing: energy by trapezoidal sum at 1 sample/min misses fast cloud transients. Use INA226 hardware averaging (for example 1024 samples × 1.1 ms) or accumulate energy on the MCU at 1 Hz and upload the integral.

### Cross-calibrating two "identical" panels
- Even reference-grade c-Si modules disagree by about ±3 % at STC between laboratories, and accredited flash tests carry ±2.2 % (k = 2) [31]. Two hobby panels can easily differ by more than the December tracking gain.
- Procedure that the literature and IEC 61724-1 style practice support [32]:
  1. **Side-by-side fixed day(s):** both panels fixed at the same tilt and azimuth, same loads and monitors. Compute k = E_A/E_B. This lumps panel mismatch, shunt tolerance and load tolerance into one factor.
  2. **Swap test:** exchange which panel is on the tracker (and, separately, which monitor/load is on which panel) and repeat. Averaging the two configurations cancels first-order bias.
  3. Report corrected gain G = (E_T / (k·E_F)) − 1 and the scatter of k across calibration days as its uncertainty.
- Measure the two 15 Ω resistors with a 4-wire meter; a 1 % difference in R is a 1 % difference in power for the same current. Resistance also drifts as the resistor warms.

### Load mismatch: fixed resistor vs MPPT
- A directly coupled load, not the panel, sets the operating point; the maximum-power point moves with irradiance and temperature, so a fixed resistor is matched at one irradiance only [33]. Appelbaum's classic analysis defines matching quality as load power over available maximum power and shows it varies strongly with insolation for an ohmic load [34].
- For an assumed 6 V / 0.9 A panel [derived]: R at MPP under 1000 W/m² is about 6.7 Ω. A 15 Ω load line crosses the MPP locus near 0.4 A, about 440 W/m².
  - Below about 440 W/m² the panel behaves as a current source: P ≈ (I_sc)²·R, proportional to irradiance squared. A 13 % irradiance gain appears as about a 28 % power gain.
  - Above it the panel sits near open-circuit voltage: P ≈ V²/R saturates near 3 W, so extra irradiance from tracking is largely thrown away.
- Consequences: the measured "gain into 15 Ω" over-states the MPPT gain in dim light and under-states it in bright light. State this explicitly; do not compare the raw percentage with literature MPPT figures.
- Fixes, in order of effort: (i) report the **current ratio** in the low-light region as a proxy for the irradiance ratio (current tracks irradiance there); (ii) take an I–V sweep of each panel and convert operating points to MPP-equivalent power; (iii) choose R nearer Vmp/Imp for summer tests.

---

## 5. Standards and context

- **IEC 62817:2014 (+A1:2017, +A2:2026)** — design qualification of PV trackers; defines test procedures and how specification-sheet parameters are to be measured and reported [35]. Use its vocabulary (pointing/tracking error, self-consumption stated on the spec sheet) rather than claiming compliance.
- **IEC 61724-1:2021** — PV performance monitoring: terminology, equipment and methods; defines monitoring classes (Class C removed in this edition) [32]. Use it to justify sampling, energy integration and normalised yield metrics.
- **IEC 60904-9:2020** — classifies solar simulators on spectral match, spatial non-uniformity and temporal instability, classes A+ to C [36]. A desk lamp meets none of these; cite it to bound what the indoor test can claim.
- **BS EN 1991-1-4:2005+A1:2010** — wind actions on structures; current [37]. One sentence is enough: a panel of this size has small wind load, but an unpowered plastic-gear servo has little holding torque.
- **SDG 7** — targets 7.1 (universal access), 7.2 (raise renewable share), 7.3 (double efficiency improvement rate). In 2024, 655 million people lacked electricity; renewables were 18 % of final energy in 2023 [38]. The project's relevance is 7.2 and, through its focus on parasitic load, 7.3.
- **Embodied energy** — PV systems made in Europe pay back their manufacturing energy in about 1.1 years in northern Europe and 0.9 years in the south [39]. A tracker must repay the added servo, MCU and sensors from *net* gain; a tracker with negative winter net gain lengthens payback. No LCA specific to hobby-scale tracker electronics was found.

---

## 6. Indoor lamp testing

### Limitations to state
- **Spectrum.** The BPX65 is a silicon PIN diode responding from 350 to 1100 nm with 1 mm² area and about 80° acceptance; distributors list peak sensitivity at 850 nm [29]. Incandescent and halogen lamps are much richer in near-infrared than sunlight, and white LEDs have almost none, so sensor-to-panel signal ratios indoors do not transfer outdoors. (General physics; no single citation retrieved.)
- **No standard compliance.** Simulators are graded on spectral match, uniformity and stability [36]; even a 2 % non-uniformity can shift a module's measured power by up to 1.7 % [31]. A bench lamp is far outside Class C.
- **Inverse-square and geometry [derived].** With a lamp at 0.5 m, a 5 cm change in distance changes irradiance by about 20 %. If the lamp sweeps a straight line rather than an arc centred on the panel, irradiance varies along the sweep regardless of tracking.
- **Divergent light [derived].** A point source at distance d seen by a sensor offset s from the panel centre gives a parallax error of atan(s/d): 5 cm at 1 m is 2.9°. Sunlight is collimated to about 0.5°, so indoor pointing error over-states outdoor error if the sensor is offset.
- **No diffuse component.** A dark lab is all beam; it flatters sensor-based tracking and says nothing about overcast behaviour. Add a "diffuse" case (lamp bounced off a white ceiling or through a diffuser) to show the dead-band logic.
- **Gain is not transferable.** Indoor tracked-vs-fixed energy ratios depend on the sweep chosen. Use the lamp sweep to validate pointing, step response, dead-band and energy per move — not to claim an energy gain.

### How published work validates pointing
- Gnomon (shadow rod) method: error = arctan(shadow offset / rod height). A 2025 dish tracker using LDR pairs and an Arduino reported mean error of 1.84–2.37° on sunny days and could not measure under cloud [19].
- Reviews compare against computed solar position; reported errors range from 0.0003° (algorithms) to about 1° (early hardware), with 0.14° for sensor-based and 0.43° for sensorless systems [2], [3].
- For Group 8: a digital inclinometer or phone IMU on the panel against the known lamp angle (protractor arc or measured geometry) is adequate. Report mean, maximum and RMS error in degrees, plus the dead-band.
- Tolerance is generous for a flat panel [derived]: cosine loss is 0.4 % at 5°, 1.5 % at 10°, 3.4 % at 15°, 6 % at 20°. A dead-band of 5–10° costs almost nothing and saves servo moves, consistent with findings that stepped tracking retains nearly all the gain [G1].

---

## 7. ThingSpeak

- **Free licence:** up to 3 million messages per year, minimum update interval 15 s, 4 channels, 10 million stored messages. A message is one write of up to 8 fields, at most 3000 bytes. Paid academic/standard units give 33 million messages and 1 s updates [40].
- One upload per minute is 525,600 messages per year — about 18 % of the free allowance [derived]. Put both panels and P_use in one 8-field message.
- When messages run out the channel stops accepting data [40].
- **TimeControl:** runs MATLAB Analysis, ThingHTTP or TalkBack once or on a weekly/daily/hourly/minute schedule; maximum 12 per user; strict 24 h cycle in the profile time zone (no daylight-saving adjustment); free users must log in every 60 days to keep recurring jobs alive; stops after several consecutive errors [41].
- **MATLAB Analysis:** runs MATLAB code on channel data and can write results back; cannot generate figures (use MATLAB Visualizations); subject to the channel write-rate limit [42].

---

## What this means for Group 8

### Design
1. **Budget target.** To break even in an average December the whole tracker must average under about 18–34 mW (0.43–0.81 Wh/day). The as-built 120 mW cannot; the 21 mW light-sleep design is marginal. [derived from 20]
2. **Biggest wins, in order:** stop idling in modem-sleep (saves about 2 Wh/day) [22]; keep the servo MOSFET-gated (saves up to 1.4 Wh/day) [28]; reduce upload energy by batching or by staying associated in auto light-sleep [23], [G3].
3. **Add an overcast rule.** If the photodiode sum is below a threshold or the differential is inside the dead-band, do not move; park at centre. This matches the hybrid strategies in [3], [9], [10], [17].
4. **Consider ephemeris pointing** (time from NTP) with the photodiodes used only to decide "sun visible or not". It removes hunting and needs no extra hardware.
5. **Dead-band of 5–10°** and a minimum interval between moves (15–30 min); the cosine loss is under 1.5 %.
6. **Use INA226 on both panels**, same shunt value, hardware averaging on.

### Test plan
1. **Calibration day first:** both panels fixed side by side; get k and its scatter. Repeat after the tracked runs. Swap panels between mounts at least once.
2. **Measure P_use directly** on the supply rail with the third monitor, broken down by state: sleep, sample, upload, servo move. Report mJ per upload and mJ per move.
3. **Log sky condition** for every outdoor run (photodiode sum, a photo, or Met Office observation) and classify clear / broken / overcast, as in [12].
4. **Indoor sweep:** report pointing error in degrees with an inclinometer, energy per move, and the behaviour under a diffused lamp. Do not report an indoor energy gain as a result.
5. **I–V sweep** of each panel (a decade resistor box is enough) so resistor-load results can be converted to MPP-equivalent.

### Realistic December expectations
- Fixed panel: order of 6 Wh/day at MPP on average, far less into 15 Ω on dull days because power falls with irradiance squared.
- Tracking gain: near zero on overcast days, large (tens of percent) on a clear day; month-average 7–13 % for single-axis [20].
- Net gain: **negative on overcast days by exactly P_use**; positive on clear days if P_use is near 0.5 Wh/day. A two- or three-day test can legitimately show either sign.

### Framing a marginal or negative result
- State the hypothesis as a **break-even condition**, not a promise: net gain > 0 when (tracking gain × fixed yield) > P_use. Then show where December and June fall. A falsifiable criterion that the data answers scores better than an unsupported positive.
- Report three numbers with uncertainty: gross gain, P_use, net gain — each with k = 2 limits and the calibration factor applied [30].
- Separate **measured** (short runs, 15 Ω load, stated sky) from **modelled** (PVGIS monthly, MPPT). Use the model to extrapolate to the year: net positive from roughly March to October even at the as-built consumption, because the summer gain is about 7–8 Wh/day [derived].
- Position against literature: reviews say tracking small panels is not worthwhile [1] and prototypes ignore controller energy [13], [14]. Group 8 quantifies the full parasitic load and shows by how much firmware changes move the break-even month. That is a contribution even if December is negative.
- List limitations plainly: short duration, resistive load, panel mismatch, lamp spectrum, board-level sleep current. Each one should come with the mitigation already taken or proposed.
- Avoid: quoting 30–40 % literature gains as the expected result; comparing resistor-load percentages with MPPT figures; claiming gains smaller than the ±2-point measurement uncertainty.

---

## References (IEEE style)

42 numbered sources plus 5 grey ones. Items marked † were not opened in full or have details recalled rather than read; confirm volume/pages/DOI against the publisher page before submission.
Suggested shortlist of 30 for the report: [1]–[4], [6]–[14], [16], [19]–[23], [25]–[28], [30], [32], [34]–[36], [38]–[40].

[1] H. Mousazadeh, A. Keyhani, A. Javadi, H. Mobli, K. Abrinia, and A. Sharifi, "A review of principle and sun-tracking methods for maximizing solar systems output," *Renew. Sustain. Energy Rev.*, vol. 13, no. 8, pp. 1800–1818, 2009. https://ideas.repec.org/a/eee/rensus/v13y2009i8p1800-1818.html (abstract only read; DOI 10.1016/j.rser.2009.01.022 †)

[2] C.-Y. Lee, P.-C. Chou, C.-M. Chiang, and C.-F. Lin, "Sun tracking systems: a review," *Sensors*, vol. 9, no. 5, pp. 3875–3890, 2009. https://pmc.ncbi.nlm.nih.gov/articles/PMC3297124 (author list and DOI 10.3390/s90503875 †)

[3] S. Seme, B. Štumberger, M. Hadžiselimović, and K. Sredenšek, "Solar photovoltaic tracking systems for electricity generation: a review," *Energies*, vol. 13, no. 16, 4224, 2020. https://doi.org/10.3390/en13164224

[4] T. Huld, M. Šúri, and T. Cebecauer, "Performance of single-axis tracking photovoltaic systems in Europe," *Photovoltaics International*, 6th ed., pp. 155–159 (year not shown; about 2009 †). https://www.pv-tech.org/wp-content/uploads/legacy-publication-pdfs/7d07c0b79c-performance-of-singleaxis-tracking-photovoltaic-systems-in-europe.pdf

[5] T. Huld, M. Šúri, and E. D. Dunlop, "Comparison of potential solar electricity output from fixed-inclined and two-axis tracking photovoltaic modules in Europe," *Prog. Photovolt.: Res. Appl.*, vol. 16, no. 1, pp. 47–59, 2008. https://doi.org/10.1002/pip.773 († not read; listed for completeness)

[6] T. Huld, M. Šúri, T. Cebecauer, and E. Dunlop, "Optimal mounting strategy for single-axis tracking non-concentrating PV in Europe," in *Proc. 23rd EU PVSEC*, 2008. https://publications.jrc.ec.europa.eu/repository/handle/JRC45367 (doi:10.4229/23rdEUPVSEC2008-5AO.7.6)

[7] N. A. Kelly and T. L. Gibson, "Improved photovoltaic energy output for cloudy conditions with a solar tracking system," *Solar Energy*, vol. 83, no. 11, pp. 2092–2102, 2009. https://doi.org/10.1016/j.solener.2009.08.009

[8] N. A. Kelly and T. L. Gibson, "Increasing the solar photovoltaic energy capture on sunny and cloudy days," *Solar Energy*, vol. 85, no. 1, pp. 111–125, 2011. https://manuscript.isc.ac/Inventory/10/940482.htm (abstract; volume and DOI 10.1016/j.solener.2010.10.015 †)

[9] J. Antonanzas, R. Urraca, F. J. Martinez-de-Pison, and F. Antonanzas, "Optimal solar tracking strategy to increase irradiance in the plane of array under cloudy conditions: a study across Europe," *Solar Energy*, vol. 163, pp. 122–130, 2018. https://doi.org/10.1016/j.solener.2018.01.080

[10] G. Quesada, L. Guillon, D. R. Rousse, M. Mehrtash, Y. Dutil, and P.-L. Paradis, "Tracking strategy for photovoltaic solar systems in high latitudes," *Energy Convers. Manage.*, vol. 103, pp. 147–156, 2015. https://doi.org/10.1016/j.enconman.2015.06.041 (abstract only read)

[11] M. Mehrtash, D. R. Rousse, and G. Quesada, "Effects of surroundings snow coverage and solar tracking on photovoltaic systems operating in Canada," *J. Renew. Sustain. Energy*, vol. 5, 2013 (preprint read; article number †). https://chairet3e.etsmtl.ca/pdf/Publications/Preprint/2013-JRSE-solar%20tracking_PREPRINT.pdf

[12] G. C. Lazaroiu, M. Longo, M. Roscia, and M. Pagano, "Comparative analysis of fixed and sun tracking low power PV systems considering energy consumption," *Energy Convers. Manage.*, vol. 92, pp. 143–148, 2015 (volume/pages †). https://re.public.polimi.it/bitstream/11311/983615/4/Comparative%20analysis%20of%20fixed%20and%20sun%20tracking%20low%20power%20PV%20systems_11311-983615_Longo.pdf

[13] J.-M. Wang and C.-L. Lu, "Design and implementation of a sun tracker with a dual-axis single motor for an optical sensor-based photovoltaic system," *Sensors*, vol. 13, no. 3, pp. 3157–3168, 2013 (volume/pages †). https://pmc.ncbi.nlm.nih.gov/articles/PMC3658738

[14] M. J. Fadhil, R. A. Fayadh, and M. K. Wali, "Design and implementation of smart electronic solar tracker based on Arduino," *TELKOMNIKA*, vol. 17, no. 5, pp. 2486–2496, 2019. https://doi.org/10.12928/TELKOMNIKA.v17i5.10912

[15] A. El Hammoumi, S. Motahhir, A. El Ghzizal, A. Chalh, and A. Derouich, "A simple and low-cost active dual-axis solar tracker," *Energy Sci. Eng.*, vol. 6, no. 5, pp. 607–620, 2018. https://doi.org/10.1002/ese3.236 (journal paper not read; figures above are from the 2017 conference version, https://core.ac.uk/download/227329123.pdf)

[16] G. Frydrychowicz-Jastrzębska and A. Bugała, "Solar tracking system with new hybrid control in energy production optimization from photovoltaic conversion for Polish climatic conditions," *Energies*, vol. 14, no. 10, 2938, 2021. https://doi.org/10.3390/en14102938

[17] H. Zsiborács, G. Pintér, A. Vincze, and N. Hegedűsné Baranyai, "A control process for active solar-tracking systems for photovoltaic technology and the circuit layout necessary for the implementation of the method," 2022 (journal, volume † — indexed as PMC9003414). https://pmc.ncbi.nlm.nih.gov/articles/PMC9003414

[18] F. J. Gómez-Uceda, J. Ramirez-Faz, M. Varo-Martinez, and L. M. Fernández-Ahumada, "New omnidirectional sensor based on open-source software and hardware for tracking and backtracking of dual-axis solar trackers in photovoltaic plants," 2021 (journal, volume † — indexed as PMC7865246). https://pmc.ncbi.nlm.nih.gov/articles/PMC7865246

[19] M. D. de Sousa, A. da S. Marques, J. P. C. de Almeida, and L. P. de L. Silva, "Tracking system for a parabolic dish solar concentrator: development and evaluation," in *Proc. ISES Solar World Congress 2025*. https://doi.org/10.18086/swc.2025.06.33

[20] European Commission Joint Research Centre, "Photovoltaic Geographical Information System (PVGIS) 5.3," PVGIS-SARAH3 database, 2005–2023; queried for 51.24°N, 0.59°W on 30 Nov 2026. Tool: https://re.jrc.ec.europa.eu/pvg_tools/en/ ; API calls: https://re.jrc.ec.europa.eu/api/v5_3/MRcalc and https://re.jrc.ec.europa.eu/api/v5_3/PVcalc

[21] D. Burnett, E. Barbour, and G. P. Harrison, "The UK solar energy resource and the impact of climate change," *Renew. Energy*, vol. 71, pp. 333–343, 2014. https://doi.org/10.1016/j.renene.2014.05.034

[22] Espressif Systems, *ESP32-S3 Series Datasheet*, v2.2, 2026, Tables 5-7, 5-9, 5-10. https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf

[23] Espressif Systems, "Introduction to low power mode in Wi-Fi scenarios," *ESP-IDF Programming Guide (ESP32-S3)*. https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/low-power-mode/low-power-mode-wifi.html

[24] Espressif Systems, "Current consumption measurement of modules," *ESP-IDF Programming Guide (ESP32-S3)*. https://docs.espressif.com/projects/esp-idf/en/v6.1/esp32s3/api-guides/current-consumption-measurement-modules.html

[25] Arduino, *Arduino Nano ESP32 Product Reference Manual (ABX00083)*, rev. 12, 2026. https://docs.arduino.cc/resources/datasheets/ABX00083-datasheet.pdf

[26] Texas Instruments, *INA226 36-V, 16-bit, ultra-precise I2C output current, voltage and power monitor with alert*, SBOS547 (Rev. C). https://www.ti.com/lit/ds/symlink/ina226.pdf

[27] Texas Instruments, *INA219 zero-drift, bidirectional current/power monitor with I2C interface*, SBOS448 (Rev. G) (literature number †). https://www.ti.com/lit/ds/symlink/ina219.pdf

[28] DFRobot, "6 kg 180° clutch servo (SER0051)," product specification, reproduced by Core Electronics. https://core-electronics.com.au/6kg-180-clutch-servo.html

[29] ams OSRAM, "OSRAM Metal Can TO18, BPX 65," product page and datasheet. https://ams-osram.com/products/photodetectors/photodiodes/osram-metal-can-to18-bpx-65

[30] Joint Committee for Guides in Metrology, *Evaluation of measurement data — Guide to the expression of uncertainty in measurement*, JCGM 100:2008. https://doi.org/10.59161/JCGM100-2008E

[31] P. Grunow, A. Preiss, M. Schoppa, and S. Krauter, "Actual issues on power measurement of photovoltaic modules," *Photovoltaics International*, 8th ed., pp. 139–145 (year †). https://www.pv-tech.org/wp-content/uploads/legacy-publication-pdfs/6f210a5565-actual-issues-on-power-measurement-of-photovoltaic-modules.pdf

[32] IEC 61724-1:2021, *Photovoltaic system performance — Part 1: Monitoring*, ed. 2.0. https://webstore.iec.ch/en/publication/65561

[33] A. Smets, K. Jäger, O. Isabella, R. van Swaaij, and M. Zeman, *Solar Energy: The Physics and Engineering of Photovoltaic Conversion, Technologies and Systems*, UIT Cambridge, 2016, Sec. 19.1 (author list † — section PDF does not name them). https://ocw.tudelft.nl/wp-content/uploads/solar_energy_section_19_1.pdf

[34] J. Appelbaum, "The quality of load matching in a direct-coupling photovoltaic system," *IEEE Trans. Energy Convers.*, vol. EC-2, no. 4, pp. 534–541, 1987 (author, pages † — abstract read at https://www.osti.gov/biblio/5066847)

[35] IEC 62817:2014 (+AMD1:2017, +AMD2:2026), *Photovoltaic systems — Design qualification of solar trackers*. https://webstore.iec.ch/en/publication/7442

[36] IEC 60904-9:2020, *Photovoltaic devices — Part 9: Classification of solar simulator characteristics*, ed. 3.0. https://webstore.iec.ch/en/publication/28973

[37] BS EN 1991-1-4:2005+A1:2010, *Eurocode 1: Actions on structures — General actions — Wind actions*, BSI. https://knowledge.bsigroup.com/products/eurocode-1-actions-on-structures-general-actions-wind-actions

[38] United Nations, "Goal 7: Ensure access to affordable, reliable, sustainable and modern energy for all," 2026 progress. https://sdgs.un.org/goals/goal7

[39] Fraunhofer ISE, *Photovoltaics Report*, updated 14 July 2026. https://www.ise.fraunhofer.de/content/dam/ise/de/documents/publications/studies/Photovoltaics-Report.pdf

[40] MathWorks, "ThingSpeak licensing FAQ." https://thingspeak.mathworks.com/pages/license_faq

[41] MathWorks, "TimeControl app," ThingSpeak documentation. https://www.mathworks.com/help/thingspeak/timecontrol-app.html

[42] MathWorks, "MATLAB Analysis app," ThingSpeak documentation. https://www.mathworks.com/help/thingspeak/matlab-analysis-app.html

### Supplementary / grey sources (illustrative only)
[G1] K.-K. Chong et al., "Integration of an on-axis general sun-tracking formula in the algorithm of an open-loop sun-tracking system," 2009 (PMC3292086; consumption table) and A. Redekar, D. Deb, and S. Ozana, "Functionality analysis of electric actuators in renewable energy systems — a review," 2022 (PMC9185451; intermittent stepping). https://pmc.ncbi.nlm.nih.gov/articles/PMC3292086 ; https://pmc.ncbi.nlm.nih.gov/articles/PMC9185451 (snippets only)

[G2] J. Tepmanee, D. Wongta, and S. Muangchuen, "A measurement-based study of data transmission energy in long-term IoT environmental [monitoring systems]," *Engineering and Technology Horizons*, vol. 43, no. 2, 430207, 2026. https://doi.org/10.55003/ETH.430207 (numbers not accessible)

[G3] "WiFi power management," *Embedded Systems Development* (applied-ee), web notes. https://applied-ee.github.io/embedded/docs/networking/wifi/wifi-power-management/ (generic ESP32 budget, not S3-specific, not peer reviewed)

[G4] UKRI Gateway to Research, "Bifi UK: Investigation of bifacial and sun-tracking systems for high latitude, and high diffuse climates," University of Southampton. https://gtr.ukri.org/project/A0BDD428-DA07-4115-B1CB-3675F1C1D6D3

[G5] Pololu, "Electrical characteristics of servos and introduction to the servo control interface," blog, 3 Feb 2011. https://www.pololu.com/blog/16/electrical-characteristics-of-servos-and-introduction-to-the-servo-control-interface

### Known gaps
- No peer-reviewed measured tracked-vs-fixed study for the UK was found; UK numbers here are PVGIS model output.
- No peer-reviewed ESP32-S3 energy-per-upload figure was found; measure it.
- "DS-R001" could not be matched to a datasheet; servo figures are for DFRobot SER0051.
- FIT0330 electrical ratings were not checked; the load-mismatch arithmetic assumes Vmp 6 V, Imp 0.9 A.
- Lamp spectrum and ESP32 ADC non-linearity statements are uncited general knowledge.
- Firecrawl credits ran out part-way; several papers were read as abstracts only (marked †).
