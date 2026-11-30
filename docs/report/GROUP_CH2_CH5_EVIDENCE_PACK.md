# Group 8 evidence pack: Chapter 2, Chapter 5 and the Gantt

> **AI-assisted evidence pack (Claude, 30 Nov 2026) for the group to rewrite in their own words; log its use in the AI log.**

**What this is.** Facts, numbers, tables and one figure for the group chapters of the final report (due Fri 11 Dec 2026, 4 pm). Chapter 2 carries 60 % of the group report mark and project management and planning 20 % (criteria of 23 Nov). Section numbers follow LA's skeleton.

**How to read the labels.**

| Label | Meaning |
|---|---|
| [n] | External source, listed with its URL in the references at the end |
| [D-n] | The group's own document (list after the references) |
| **[derived]** | Arithmetic done here from cited figures; the working is shown so it can be re-checked |
| **[UNVERIFIED]** | Not confirmed on a page that could be opened; check before it goes in the report |
| **[GROUP]** | A value or decision only the group can supply (measurement, BOM line, minute) |
| **[PROPOSAL]** | Suggested wording, score or threshold for the group to agree |

**Three things to know before using it.**

1. **No bench measurement exists yet.** Every energy figure below is modelled (PVGIS, datasheets). The gain, P_use and pointing-error cells stay empty until the 3 Dec lab.
2. **The as-built firmware is the worst energy case.** CO's code keeps the board awake and the servo powered and stepping every 500 ms [D-1]. The closest modelled case is "always awake, servo powered": 7.18 Wh/day, a net loss over the year [D-3]. Measure it; do not quote 2.87 or 0.49 Wh/day as the built system.
3. **Prices were read on 30 Nov 2026** and several are sale prices or sold-out listings. Each row says which.

---

## 1. Chapter 2.1: State of the art and technical landscape

### 1.1 Single-axis and dual-axis tracking

- A tracker raises only the direct (beam) part of sunlight, by keeping the angle of incidence small. Diffuse light arrives from the whole sky and gains nothing from pointing [5].
- Reviews report gains over fixed panels of 10–100 % [1] and 22–56 % [3], depending on site, season and test length. These are mostly clear-sky results from sunny sites.
- For Europe, PVGIS-based modelling gives 20–25 % for a vertical-axis or inclined-axis tracker in Central Europe and the British Isles, about 30 % in southern Europe, and only 1.5–3 % more for two axes over a well-chosen single axis [4].
- Dual-axis is often only a few points better than single-axis [3], which supports the group's single-axis choice: one actuator, one bearing, about the same energy.
- At utility scale single-axis tracking is now the norm: about 96 % of new US utility-scale PV capacity in 2025 used it, at almost the same installed cost per watt as fixed-tilt ($1.31 against $1.30 per W DC), with a capacity factor about 5 percentage points higher across the sample [17]. Tracking pays where the panels are large, the sun is strong and the drive is a small share of the cost.

### 1.2 Sensor-based, astronomical and hybrid control

| Control | How it works | Strength | Weakness | Source |
|---|---|---|---|---|
| Sensor-based (closed loop) | Light sensors (LDRs, photodiodes) steer towards the brightest direction | Corrects its own mounting and drift errors; reported tracking error 0.14° | Hunts for bright patches under cloud, wasting drive energy | [3], [15] |
| Astronomical (open loop) | Sun position from time, date and location | Immune to cloud; algorithms accurate to 0.0003–0.008° | Cannot correct installation error; needs a clock; reported error 0.43° | [2], [3] |
| Hybrid | Sun-position pointing with a sensor trim, or an irradiance threshold that parks the panel under cloud | Removes hunting; parks flat when there is no beam | More logic to test | [7], [8], [14] |

- **Group 8 as built:** closed loop, four BPX65 photodiodes on an arc at 0/60/120/180°, a weighted-average sun angle, a 6 kg·cm servo, no clock [D-1].
- **Known gap against the state of the art:** the built code has no deadband and no "no clear sun, do not move" rule [D-5]. Both are standard in the hybrid literature [7], [8].

### 1.3 Published gains: UK and northern Europe against sunny climates, winter against summer

PVGIS 5.3 for Guildford (51.24°N, SARAH3 2005–2023, crystalline silicon, 14 % loss, fixed panel at 38° facing south) [16], as retrieved in [D-2]:

| Month | Fixed (kWh/kWp/day) | Vertical axis | Inclined axis | Two-axis |
|---|---|---|---|---|
| January | 1.31 | +7.6 % | +13.7 % | +26.0 % |
| March | 2.84 | +18.7 % | +26.1 % | +26.8 % |
| June | 4.13 | +35.1 % | +34.9 % | +39.7 % |
| September | 3.22 | +22.7 % | +29.8 % | +30.1 % |
| December | 1.16 | +6.9 % | +12.9 % | +29.3 % |
| **Year (kWh/kWp)** | **1031** | **1287 (+24.8 %)** | **1333 (+29.2 %)** | **1372 (+33.0 %)** |

- **Summer against winter:** a single-axis tracker at Guildford gains about 35 % in June and 7–13 % in December [16].
- **Scaled to one 5.4 W panel [derived]:** the December gain is 0.43 Wh/day (vertical axis) to 0.81 Wh/day (inclined axis); the group's own model gives 0.70 Wh/day [D-3]. The June gain is about 7.6–7.8 Wh/day.
- **Our model sits above the literature:** +29 % a year against 20–25 % for the British Isles [4]. Present it as an idealised upper bound (maximum-power operation, no shading, perfect pointing).
- **Sunny-site prototypes report more:** 28.8 % on one partly cloudy day in Taiwan [11], 27.8 % over two sunny days in Baghdad [12], 35.6 % and 44.7 % a year for a 1 kWp dual-axis system at Poznań, 52°N [14].
- **UK measurements are scarce.** No peer-reviewed measured tracked-against-fixed study for the UK was found [D-2], and a current UKRI project states that tracking in high-latitude, high-diffuse climates is not well understood [54]. That is the gap the group's result speaks to.

### 1.4 Why gains collapse in diffuse light

- At Guildford, 64 % of December horizontal irradiation is diffuse (range 54–80 % across 2005–2023), against about 52 % in June [16], [D-2].
- Under overcast skies, pointing at the hidden sun loses: a horizontal panel collected nearly 50 % more than a two-axis tracker in cloudy periods [5].
- On an overcast winter day in Toronto a dual-axis tracker produced 46.9 % less than a fixed panel at latitude tilt [9].
- "Go flat when overcast" is worth about 1 % a year [6], and up to 3.0 % at the most northerly European station studied [7].
- A critical irradiance exists below which sun-tracking is not effective [8].
- **Consequence for a single-axis tracker with a fixed twin at the same tilt [derived]:** the best overcast result is a gain of about zero, so the net result on that day is minus P_use.

### 1.5 Small-scale and DIY prototypes: do they count their own consumption?

| Study | Scale | Test | Gross gain | Consumption counted | Net |
|---|---|---|---|---|---|
| Lazaroiu et al. [10] | 142 Wp, single-axis, PLC + 12 V motor | 30 days, May–June | 12–20 % daily | Motor only, 100–200 W·s/day | A few per cent of output; cloudy days did not pay back |
| Wang and Lu [11] | 835 × 518 mm panel, dual-axis, LDR | One partly cloudy day | 28.83 % | Motor, 0.5 Wh | 28.31 % |
| Fadhil et al. [12] | 35 W, dual-axis, Arduino Uno + LDR + servos | Two sunny days | 27.75 % | Motor, 0.7 Wh | 26.83 % |
| Hammoumi et al. [13] | Sub-watt panel, Arduino Uno, 4 LDR, 2 servos | About 11 minutes | Up to 44.57 % (power) | Not reported | Not reported |

- **Pattern:** prototypes subtract motor energy only, test in good weather for hours or days, and leave out the controller, sensors and radio [D-2].
- **Why that matters at 5 W:** large trackers spend about 2–3 % of their extra energy on the drive, and one review advises against tracking small panels [1]. For a 5.4 W panel the controller dominates: an ESP32-S3 idling awake at 80 MHz draws 22–36 mA [44], about 1.7–2.9 Wh/day [derived], which is two to four times the December gain.
- **The group's contribution:** P_use is defined as everything the tracker draws (agreed 17 Nov [D-4]), and the report states a break-even condition month by month. None of the four prototypes above does this.

### 1.6 Monitoring and IoT practice

- IEC 61724-1:2021 sets the terminology, equipment and methods for PV performance monitoring [30]; IEC 62817 defines how tracker parameters are tested and reported [31]. Use their vocabulary; do not claim compliance.
- Commercial practice is split. The premium residential product ships with an internet-connected app [21]; the small tracker kits found list no monitoring at all [19], [20], [22].
- The group's path: INA219 power monitors, Nano ESP32, ThingSpeak (free licence: 3 million messages a year, 15 s minimum interval [33]), nightly MATLAB analysis and a phone dashboard [D-1], [D-6]. One upload a minute uses about 18 % of the free allowance [D-6].
- A lamp cannot stand in for the sun: IEC 60904-9 grades solar simulators on spectral match, uniformity and stability [32], and a bench lamp meets none of those classes. The BPX65 responds from 350 to 1100 nm [53], so lamp results verify pointing, not yield.

### 1.7 Commercial benchmark table

All prices read on 30 Nov 2026 unless a date is given. "Claimed" means the seller's figure, not a measurement.

| # | Product or approach | Scale | Price | Claimed extra yield | Monitoring included? | Status of the figure | Source |
|---|---|---|---|---|---|---|---|
| 1 | Utility-scale single-axis tracking (industry practice) | MW | $1.31 per W DC installed, against $1.30 fixed-tilt (USA, 2025 average) | About +5 points of capacity factor across the sample; about +3 within a region | Yes, plant SCADA (standard practice) **[UNVERIFIED]** for any one product | Report data, USD, not GBP | [17] |
| 2 | Residential single-axis tracker, UK estimate | 1–4 kWp | £0.85 per W: £850 (1 kWp) to £3,403 (4 kWp) | 30–35 % | Not stated | Comparison-site estimate dated Jan 2023 on a page updated 12 Aug 2026 | [18] |
| 3 | EcoFlow 2-Axis Solar Tracker (Wickes, UK) | One portable panel | £2,399, in stock | 30 % more than a panel laid flat | Not mentioned | Retail listing; VAT status not shown; panel not included **[UNVERIFIED]** | [19] |
| 4 | ECO-WORTHY dual-axis tracker kit (controller, actuators, wind sensor, mount) | A few panels | US$1,399.99 (was $1,599.99), sold out | At least 40 % | Not mentioned | US listing in USD; no UK price found | [20] |
| 5 | Smartflower (dual-axis, folding) | 2.5 kW | US$25,000–30,000 before incentives | About 40 % more than a rooftop of the same size | Yes, app | Review article updated 4 Mar 2026; USD | [21] |
| 6 | Brown Dog Gadgets dual-axis kit (Arduino shield, micro servos, 6 V 200 mA panel) | 1.2 W, educational | £150.83 | None claimed | LED voltmeter only | UK retail listing, tax included | [22] |
| 7 | **Add one more fixed panel** (a) same 5.4 W panel, DFRobot FIT0330 | 5.4 W | £5.00 | +100 % of one panel's output | No | Sale price, sold out on the day | [23] |
| 7b | (b) 100 W rigid panel | 100 W | £64.99 (was £129.99): £0.65 per W | — | No | Sale price | [24] |
| 7c | (c) Plug-in two-panel bundle with micro-inverter | 920 Wp | £650 including VAT and delivery: £0.71 per Wp | — | Not mentioned | Launch price | [25] |
| 7d | (d) Installed domestic PV, UK mean, systems up to 4 kW, 2025/26 | per kW | £1,080 per kW | — | Usually an inverter app **[UNVERIFIED]** | DESNZ figure as reported by Which?, 30 Oct 2026 | [26] |
| 8 | **Group 8 prototype** | 5.4 W tracked + 5.4 W fixed reference | £120.27 ordered of £125 | To be measured **[GROUP]**; modelled +29 % gross a year | Yes: ThingSpeak, nightly analysis, phone dashboard | BOM total from the group's Notion page | [D-4] |

**Reading the table.** Small commercial trackers cost hundreds to thousands of pounds for one to a few panels and none of those found publishes its own consumption. Panels now cost well under £1 per watt. The honest competitor to a small tracker is therefore row 7, another fixed panel.

**Not found:** a current UK price for Heliomotion or Zomeworks trackers (pages did not open or showed no price). Do not quote one from memory.

---

## 2. Chapter 2.2: Economic benefit

### 2.1 Inputs

| Input | Value | Source |
|---|---|---|
| Electricity unit rate, price cap, 1 Oct–31 Dec 2026, Direct Debit, GB average | 26.32 p/kWh (standing charge 54.83 p/day) | [27], [28] |
| Same, 1 Jan–31 Mar 2027 | 32.69 p/kWh (standing charge 54.77 p/day) | [27] |
| VAT note | Ofgem states no VAT on electricity from 1 Oct 2026 to 30 Jun 2027, so these rates cannot be compared directly with earlier periods | [27] |
| Export price (Smart Export Guarantee) | 1p to 25p per kWh across 29 tariffs in April 2026; middle value about 12p **[derived from the table]** | [29] |
| Fixed panel yield, Guildford | 1031 kWh per kWp per year | [16] |
| Inclined-axis tracker yield | 1333 kWh per kWp per year (+302) | [16] |
| Panel price, 5.4 W FIT0330 | £5.00 (sale price) | [23] |
| Tracker own use, modelled | 7.18 / 2.87 / 0.49 Wh/day for always-awake / radio off between uploads / light sleep | [D-3] |
| Remote-monitoring value | About £200 per avoided site visit: **the group's own assumption from the design brief**, not a sourced figure | [D-1] |

### 2.2 The 5.4 W prototype: tracking against a second panel

All rows **[derived]**. Energy value uses 26.32 p/kWh and assumes every kWh displaces grid electricity.

| Quantity | Working | Result |
|---|---|---|
| Fixed 5.4 W panel, yearly energy | 0.0054 kWp × 1031 | 5.57 kWh |
| Gross tracking gain | 0.0054 × (1333 − 1031) | 1.63 kWh/year |
| Value of gross gain | 1.63 × £0.2632 | **£0.43 a year** (£0.53 at the Jan–Mar 2027 rate) |
| Tracker own use, light sleep | 0.49 Wh/day × 365 | 0.18 kWh/year |
| Net gain, light sleep | 1.63 − 0.18 | 1.45 kWh/year = £0.38 a year |
| Net gain, radio off but board awake | 1.63 − 1.05 | 0.58 kWh/year = £0.15 a year |
| Net gain, always awake with servo powered (closest to the build today) | 1.63 − 2.62 | **−0.99 kWh/year: a loss** |
| Second fixed panel | £5.00 for 5.57 kWh/year | £1.47 a year; pays back in 3.4 years |
| Cost per extra kWh a year, second panel | £5.00 ÷ 5.57 | **£0.90** |
| Cost per extra kWh a year, servo alone (£9.10 [D-4]) | £9.10 ÷ 1.63 | £5.58 (gross; no controller, sensors or mount) |
| Cost per extra kWh a year, whole prototype BOM | £120.27 ÷ 1.63 | **£73.75** |
| Simple payback of the whole BOM on gross gain | £120.27 ÷ £0.43 | **about 280 years** |

**What to say.** At this scale tracking never pays. A second panel delivers 3.4 times the energy of perfect tracking for about a twentieth of the BOM. The prototype is a measurement instrument and a demonstrator; its worth is the method and the data, and the report should say so.

**Caveat on the BOM figure.** £120.27 bought two panels, the measurement chain and parts the build no longer uses [D-4]. The tracker-only increment is smaller and is a **[GROUP]** number from the final BOM.

### 2.3 Scaled to a 4 kWp home system

All rows **[derived]** from the benchmark table.

| Quantity | Working | Result |
|---|---|---|
| Fixed 4 kWp, yearly energy | 4 × 1031 | 4,124 kWh |
| Extra from single-axis tracking | 4 × 302 | 1,208 kWh/year |
| Tracker cost | £0.85 per W [18] | £3,403 |
| Value if all extra energy is used at home | 1,208 × £0.2632 | £318 a year: payback 10.7 years |
| Value if all extra energy is exported at 12p | 1,208 × £0.12 | £145 a year: payback 23.5 years |
| Same £3,403 spent on more fixed PV | £3,403 ÷ £1,080 per kW [26] = 3.15 kWp | 3,249 kWh/year: **2.7 times the tracker's extra energy** |
| Cost per extra kWh a year | Tracker £3,403 ÷ 1,208; panels £1,080 ÷ 1,031 | **£2.82 against £1.05** |

- These figures leave out tracker maintenance, tracker self-consumption, ground space and planning, all of which count against tracking. They also use an old (January 2023) tracker cost estimate.
- **Where tracking can still win:** when panel area is capped (a fixed mounting area, a mast, a small off-grid load), when energy late in the day is worth more, or at utility scale, where the cost premium has almost vanished [17].

### 2.4 The value of remote monitoring

- The design-brief marker praised remote checking in place of site visits [D-7].
- **Group assumption:** a site visit costs about £200 [D-1]. No source was found for this figure; label it as an assumption and, if possible, replace it with a quoted call-out rate.
- **Arithmetic [derived]:** one avoided visit a year (£200) is worth about 470 times the yearly gross tracking gain of the 5.4 W panel (£0.43) and about 63 % of the yearly value of tracking a 4 kWp system (£318).
- **Cost of the monitoring itself:** £0 for the data host on the free licence [33]; the energy it draws is already inside P_use.
- **Conclusion to draw:** for small or remote installations the monitoring link is worth more than the tracking. That reorders the product's selling points: verified data first, tracking second.

### 2.5 Where tracking does not pay in the UK (state it plainly)

1. **In winter at small scale.** The December gain of 0.4–0.8 Wh/day [16] is smaller than the draw of an awake controller [44].
2. **On overcast days at any scale.** The gain is about zero or negative [5], [9].
3. **Against cheap panels.** Extra panels give more energy per pound at both 5 W and 4 kW (tables above).
4. **Where it does pay:** large arrays, strong direct sun, area-limited sites, and summer months, when the modelled gain is about 35 % [16].

---

## 3. Chapter 2.3: Systems-engineering approach

Everything in this section is a **[PROPOSAL]** consistent with the build described in [D-1]. Test IDs E0–E6 follow LA's skeleton; the meaning of each ID is assumed from the skeleton's results headings and must be confirmed by LA.

### 3.1 Aim

Show by measurement whether a low-cost single-axis tracker for a 5.4 W panel gains more energy than it uses under UK conditions, and deliver the evidence to a phone dashboard.

### 3.2 SMART objectives (2.3.1)

| # | Objective | Measure and pass criterion | Test | Owner | Due | Status on 30 Nov |
|---|---|---|---|---|---|---|
| O1 | Model the tracked and fixed yield of the panel at Guildford for every month and derive the break-even consumption | 12-month table from PVGIS with a reproducible script; break-even in Wh/day and mW per month | E0 | AM | 19 Nov | **Met:** December break-even 0.70 Wh/day (29 mW) [D-3] |
| O2 | Build a single-axis tracker that follows a lamp moved in 15° steps on a 1.2 m arc | Mean pointing error ≤ 5° and worst case ≤ 10° over ±45°; settles with no visible oscillation within 10 s of each step; holds the panel | E3, E4 | CO, CH | 3 Dec | Tracks but shakes (27 Nov) [D-1] |
| O3 | Measure the gross energy gain of the tracked panel over an identical fixed panel across the −90° to +90° arc | At least 3 repeats per case (A direct, B diffuse); panel-matching factor applied; gain reported with expanded uncertainty of about ±2 points | E1, E5 | AO, CO | 8 Dec | Method agreed 26 Nov; no data |
| O4 | Measure P_use, everything the tracker draws, and state the net gain | P_use to ±5 % per operating state and over a run of at least 1 h; compared with the 0.70 Wh/day December break-even (design target 0.54 Wh/day) | E2 with E0 | CO, AA, AM | 8 Dec | Not measured |
| O5 | Carry every reading from sensor to phone without a laptop | Runs from the power bank alone; ≥ 99 % of samples reach ThingSpeak in a run of at least 3 h; on the dashboard within 17 min; nightly analysis agrees with the dashboard | E6 | AM, CO | 3 Dec | Dashboard live on simulated data since 13 Nov; transmission written for CO's firmware, not yet run on the board |

Notes for the writer:

- O3's pass criterion is a result with a stated uncertainty, not a positive number. A measured zero or negative gain in case B is a valid finding (Section 1.4).
- The ±2-point figure comes from the INA219 current error (0.5 % maximum) and typical 1 % shunts, combined by the GUM method [51], [52], [D-2].
- The 5° and 10° limits cost little: cosine loss is 0.4 % at 5° and 1.5 % at 10° **[derived]**.

### 3.3 Work packages mapped to objectives

| WP | Title | Main tasks | Objectives served | Lead | Output |
|---|---|---|---|---|---|
| WP1 | Definition and energy model (E0) | Idea selection, requirements, MoSCoW, design brief, PVGIS model, break-even | O1; sets the pass levels for O3 and O4 | LA (definition), AM (model) | Design brief; model tables and figure |
| WP2 | Design and build | BOM, mechanical mount and tower, sensing and control firmware, power, PCB | O2 | CH, CO, AA | Working prototype |
| WP3 | Bench tests (E1–E6) | Lamp-arc rig, panel matching, P_use, pointing, holding, tracked against fixed | O2, O3, O4 | AO, CO, LA | Signed result tables |
| WP4 | Data path and analysis | Data host choice, transmission, nightly analysis, dashboard, gross and net gain | O5; reports O3 and O4 | AM | Live dashboard; result figures |
| WP5 | Project management, report and demo | Minutes, risk register, Gantt, costing, report, presentation | All | LA | Report (11 Dec); demo (25 Jan) |

### 3.4 Scope: MoSCoW (2.3.2)

| Class | Item | Reason |
|---|---|---|
| **Must** | Single-axis tracking of a light source over ±45° | Core function (O2) |
| **Must** | Identical fixed reference panel at the same tilt, each panel into its own 15 Ω load | Without it "gain" is mostly tilt [D-7] |
| **Must** | Power measured on both panels and on the tracker's whole supply (P_use) | Net gain (O3, O4) |
| **Must** | Timed data transmission to a free, secure host and display on a phone | Client requirements (ii) and (iii) [D-6] |
| **Must** | Safe low-voltage operation (≤ 9 V panels, 5 V supply) | Lab rules |
| **Should** | Deadband and a "no clear sun, hold" rule | Stops hunting and shaking [D-5] |
| **Should** | Servo switched off between moves; controller sleeping between samples | Needed for a winter net gain [D-3] |
| **Should** | Runs unattended from the power bank | Needed for long runs and the demo [D-5] |
| **Should** | PCB for the sensing and power wiring | Reliability; AA's work package |
| **Could** | Outdoor or window runs in daylight | Validation beyond the lamp |
| **Could** | Astronomical pointing from network time with the sensors as a check | Hybrid control (Section 1.2) |
| **Could** | Park flat under diffuse light | Worth about 1–3 % a year [6], [7] |
| **Won't (this project)** | **Wind stow** and outdoor weatherproofing | Bench prototype; wind load is discussed by calculation only [56] |
| **Won't** | **Roof installation** | No structural, access or electrical-safety case within the module |
| **Won't** | **MPPT or battery charging** from the tracked panel | Fixed 15 Ω loads keep the two panels comparable; results are stated as "into 15 Ω" [D-2] |
| **Won't** | Dual-axis tracking | Only 1.5–3 % more than a good single axis [4] for a second actuator |
| **Won't** | Grid connection or an inverter | Out of scope and budget |

### 3.5 System-level requirements (2.3.3)

- IDs F7–F11 keep the wording used since the design brief [D-8], [D-9].
- **The design-brief wording of F1–F6 was not available here.** Rows F1–F6 are proposed text in the same style; LA must align them with Table 1 of the brief before use. F6 (panel temperature) is a "Should" in the data contract [D-6].
- "Margin" is the gap between the pass level and what the design is expected to achieve.

| ID | Requirement | Pass level and margin | Source need | Verified by |
|---|---|---|---|---|
| F1 | The panel follows the light source about one axis | ±45° of travel used in test; servo travel limited to 20–146° in firmware, so about 18° spare each side | Client: increase PV yield | E3 |
| F2 | Pointing error stays small | Mean ≤ 5°, worst ≤ 10° (cosine loss ≤ 1.5 %); design aim ≤ 5° worst | O2 | E3 (inclinometer against lamp angle) |
| F3 | The panel is held steady at each position | No visible oscillation after 10 s; gravity torque ≤ 50 % of the servo's rated 6 kg·cm [45] | O2; brief comment 10 | E4 |
| F4 | Tracked and fixed panels are measured identically | Same panel type, tilt and 15 Ω load; matching factor k measured before and after; channels within ±2 % of a bench meter | O3 | E1 |
| F5 | Gross energy gain is measured and reported | Result with expanded uncertainty about ±2 points; ≥ 3 repeats per case | O3; brief comments 0, 3 | E5 |
| F6 | Panel temperature is logged (Should) | 1 decimal place, once a minute, if a sensor is fitted | Data contract | E6 |
| F7 | Readings are logged at one-minute intervals and survive loss of Wi-Fi | ≥ 99 % of samples per day; design buffer 8 days against a 7-day target | Client (ii) | E6; simulation done [D-9] |
| F8 | Data are sent at timed intervals over an authenticated, encrypted link | Upload every 15 min; on the host ≤ 16 min after the sample; HTTPS only | Client (ii) | E6; simulation done [D-9] |
| F9 | Results are shown and analysed on a portable device | Power, daily energy, gross and net gain, status; on screen ≤ 17 min; two phones agree | Client (iii) | E6; simulation done [D-9] |
| F10 | The tracker's own energy use is measured and compared with its gain | P_use ≤ 0.70 Wh/day (December break-even); design target 0.54 Wh/day, a 30 % margin | O4; brief comments 9, 15, 19 | E2 with E0 |
| F11 | Faults are reported, never hidden | Sensor, link and actuator faults appear as status codes on the dashboard | Client (iii) | E6 |

### 3.6 V-model and traceability

- **Left side (definition).** The client need becomes objectives O1–O5; each objective becomes numbered requirements F1–F11 with a pass level; each requirement is allocated to a subsystem (mechanics CH, sensing and control CO, power and PCB AA, panels and loads AO, data link AM).
- **Right side (proof).** Each subsystem is checked on its own (unit level), then together on the bench (integration, 25 Nov), then against its requirement (verification, tests E1–E6), and finally against the customer question "does it pay for itself?" (validation, E0 model with E2 and E5 measurements, plus any daylight run).
- **One row, read left to right:** F10 (own use against gain) → design choice (P_use sensed on the whole 5 V feed; sleep and servo switching as options) → test E2 (current per state and over a timed run) → result (**[GROUP]** Wh/day) → verdict against 0.70 Wh/day.
- **Verification is not validation.** Lamp runs verify the mechanism (F1–F5). The yield claim is validated only by the PVGIS model plus measured P_use, because a lamp has the wrong spectrum, no diffuse sky and diverging rays [32], [D-2].
- **Evidence already in place for the data link:** 129 of 129 end-to-end checks in simulation for F7–F9, with four hardware procedures still to run [D-9]. Simulation passes show the logic, not the hardware.
- **Change control.** The actuator changed from a worm-gear motor to a servo after the BOM was ordered, and the block diagram and BOM then disagreed [D-4]. Record the change, its reason and its cost in the report: it is the clearest example of why a requirement-to-design trace matters.

---

## 4. Chapter 2.4: Sustainability within the UN SDG framework

### 4.1 SDG 7: affordable and clean energy (2.4.1)

Official targets, paraphrased from the UN page [34]:

| Target | What it asks for by 2030 (paraphrase) | Official indicator | How the project relates | Honest limit |
|---|---|---|---|---|
| 7.1 | Everyone has access to affordable, reliable, modern energy services | Share of population with electricity; with clean cooking | Small, low-cost PV with remote fault reporting suits sites that are hard to visit | A bench prototype gives nobody access; cost per kWh is far higher than a plain panel (Section 2) |
| 7.2 | A substantially larger share of renewables in the energy mix | Renewable share of final energy use | More energy from the same panel area, where area is the limit | Under UK winter light the gain is small and can be negative |
| 7.3 | Twice the global rate of energy-efficiency improvement | Energy intensity of GDP | The project's main lesson is about parasitic load: sleep and switching cut the tracker's own use from about 7.2 to about 0.5 Wh/day in the model [D-3] | Modelled, not yet measured |
| 7.b | Better infrastructure and technology for modern, sustainable energy in developing countries | Installed renewable capacity per person | Open design, free data host, parts under £125 | Tracking suits sunny, high-beam sites more than the UK; not tested there |

Context figures from the same page [34]: 655 million people (about 8 %) had no electricity in 2024; renewables supplied 18 % of final energy in 2023; energy intensity improved 1.5 % in 2023 against about 2.6 % a year needed.

### 4.2 SDG 12: responsible consumption and production (2.4.2)

- **Target 12.5** asks for much less waste by 2030 through prevention, reduction, recycling and reuse; its indicator is the national recycling rate [35].
- **Scale of the problem:** 62 million tonnes of e-waste in 2022, of which 22.3 % was documented as collected and recycled; waste PV panels are expected to rise from 0.6 to 2.4 million tonnes between 2022 and 2030 [40]. The UN page reports 65 million tonnes (8.1 kg per person) for 2023 [35].
- **What the project does about it [GROUP to confirm each]:** reused an existing Nano ESP32; socketed parts and screw fixings so the board, servo, sensors and panels can be reused; PLA printed parts; unused purchased parts returned to lab stock.
- **What it does badly:** parts were bought and then designed out (worm-gear motor, driver, switches) [D-4]. That is avoidable waste; say so and name the lesson (freeze the design before ordering).

### 4.3 SDG 9 and SDG 13: use only if justified

- **SDG 13 (climate action)** [37] is justified only through SDG 7: more renewable energy displaces grid electricity. The current UK grid factor is in the government's 2026 conversion factors [43]; **the value was not retrieved here**, so look it up in the spreadsheet before stating any CO2 figure. At 1.63 kWh a year the saving is tiny: do not overclaim.
- **SDG 9 (industry, innovation and infrastructure)**: a case can be made under target 9.4 (cleaner, more resource-efficient technology) for the open, low-cost monitoring method [36]. **[UNVERIFIED]** wording: check the target text on the UN page.
- A report that argues two SDGs well (7 and 12) will read better than one that lists five.

### 4.4 UK WEEE Regulations 2013: obligations in one paragraph

The Waste Electrical and Electronic Equipment Regulations 2013 [39] make whoever places electrical equipment on the UK market responsible for its end of life. A producer (a UK maker selling under its own brand, a rebrander, an importer or a distance seller) must register every year: those placing under 5 tonnes a year can register directly with the environmental regulator, larger producers must join a producer compliance scheme, which finances collection, treatment, recovery and sound disposal of household WEEE. Products must carry the crossed-out wheeled-bin symbol, producers must provide information on reuse and treatment for new products, and records must be kept for at least four years. Distributors and retailers must offer free take-back when a like-for-like item is sold. All of this is from the government guidance, last updated 12 Aug 2025 [38]. For the project: as a student prototype it is not placed on the market, so the duties do not apply now; a product version would make the seller a small producer, would need the bin symbol, and its battery would be reported under the separate battery rules [38]. Whether PV panels are a named category: **[UNVERIFIED]**, check Schedules 1–3 of the Regulations [39] before stating it.

### 4.5 Embodied energy and energy payback

- **PV modules:** systems made in Europe repay the energy used to make them in about 1.1 years in northern Europe and 0.9 years in the south [41]. This is for full-size systems, not hobby panels.
- **Electronics:** the production footprint of IoT edge devices varies by a factor of more than 150 between simple and complex hardware [42]. No per-device figure for a board like the Nano ESP32 was retrieved, and no life-cycle study of hobby-scale tracker electronics was found [D-2]. Say this rather than inventing a number.
- **The argument that follows [derived]:** the added tracker hardware (servo, controller, sensors, mount) must repay its embodied energy from *net* gain. The modelled net gain is 0.58–1.45 kWh a year when the electronics are managed and negative when they are not (Section 2.2). A second panel yields 5.57 kWh a year and has a known payback of about a year [41]. On energy payback, as on cost, the second panel wins at this scale.

### 4.6 The honest point: a tracker's own consumption can cancel its winter gain

- Net gain = (tracked energy − fixed energy − P_use) ÷ fixed energy. It is positive only when P_use is below the break-even budget [D-3].
- Break-even for the 5.4 W panel at Guildford: 0.70 Wh/day (29 mW) in December, 1.03 in January, 1.46 in November, 7.61 in June [D-3].
- Modelled consumption: 7.18 Wh/day always awake with the servo powered; 2.87 with the radio off between uploads; 0.49 with light sleep and 15-minute uploads [D-3].
- So the always-awake build loses in nine months and over the year (−18 %); the middle case loses from October to February (+10 % a year); the sleeping case gains in every month (+26 % a year) [D-3].
- **Sustainability reading:** an "efficiency" add-on that is itself inefficient makes things worse. Report the measured P_use beside the gain, link this paragraph to the break-even figure in Chapter 4 (LA's 4.5, "Energy Gained vs Energy Cost"), and state the months in which the built system would lose.

---

## 5. Chapter 5: group material

### 5.1 Risk register update (5.x and Appendix B)

Scales: likelihood L and impact I from 1 (low) to 5 (high); score = L × I; 1–5 low, 6–12 medium, 15–25 high. **All scores are [PROPOSAL]s for the group to agree and minute.** Status is as of 30 Nov [D-1].

**(a) Risks from the design-brief era.** The brief's register held four risks [D-7] and its text was not available here. The rows below are the *likely* ones; LA must replace them with the brief's actual rows and scores so the "then against now" comparison is real.

| ID | Risk (cause → effect) | L | I | Score | Mitigation | Owner | Status now |
|---|---|---|---|---|---|---|---|
| B1 | Parts arrive late → no time to build and test | 2 | 4 | 8 | Order early; fall back to model and simulation | AA | **Closed:** ordered 17 Nov, arrived 19 Nov |
| B2 | Budget of £125 exceeded | 3 | 3 | 9 | BOM tracked against budget | AA | **Raised:** see N7 |
| B3 | A component fails or is damaged | 3 | 3 | 9 | Spares from lab stock; handle at 3.3 V | CO | Open; one printed part fell off on 27 Nov |
| B4 | Members unavailable → work falls on a few people | 3 | 4 | 12 | Named owners; minutes and action log | LA | **Occurred:** absences on 26 Nov; no minutes since 19 Nov |
| B5 | No sun for outdoor tests | 4 | 3 | 12 | Lamp-arc bench method | LA, AO | Mitigated, but creates N8 |
| B6 | Data lost (Wi-Fi, host) | 3 | 3 | 9 | Device buffer, backups, DMP | AM | Reduced in simulation; not yet proven on hardware |

**(b) New or modified risks since the brief.**

| ID | Risk (cause → effect) | L | I | Score | Mitigation | Owner | Status on 30 Nov |
|---|---|---|---|---|---|---|---|
| N1 | Servo cannot hold the panel; it shakes → pointing and energy results invalid, parts break | 5 | 4 | **20** | Servo already at the middle of the panel (CO, 30 Nov). Hold the target constant to separate hunting from supply; then a deadband, or a separate servo feed with a capacitor; only then a stronger servo | CH, CO | **Occurred 27 Nov**; fix in progress |
| N2 | Design not frozen: block diagram differs from the BOM → money spent on unused parts, firmware written for the wrong hardware | 4 | 4 | **16** | One agreed parts list for the bench; change log; update the BOM | AA, LA | **Occurred**; BOM still to update |
| N3 | Two firmware stacks (CO's and AM's) → integration left late, duplicated effort | 4 | 4 | **16** | One code base (CO's) with AM's transmission module; one agreed interface; test on the board at the 3 Dec lab | CO, AM | Open; module written, not yet run on the board |
| N4 | Build breaks on a fresh PlatformIO install → only one laptop can build | 4 | 3 | 12 | Pin the platform version or switch servo library | CO | Open; both fixes compiled by AM [D-5] |
| N5 | `while(!Serial)` blocks start-up without a laptop → no standalone run, no demo | 5 | 4 | **20** | Time out after 2 s | CO, AM | Open; fix written [D-5] |
| N6 | Power bank switches off at low load → run stops silently once the firmware sleeps | 3 | 4 | 12 | Test for 30 min at low load; use a bank with an always-on mode or the purchased power manager | AA | Open; not tested |
| N7 | Budget exhausted (£4.73 left) while a new servo and a PCB are wanted | 4 | 3 | 12 | Ask the technician for a stock servo first; cost every free item; no purchase without an owner | AA | Open; disagreement on 27 Nov |
| N8 | Lamp spectrum, geometry and missing diffuse light differ from the sun → bench gain not transferable | 5 | 3 | **15** | Report lamp results as verification only; use PVGIS for yield; add a diffuse case and, if possible, a daylight run | LA, AO | Open; method agreed 26 Nov |
| N9 | Panel and channel mismatch → a false gain or loss of a few per cent | 4 | 3 | 12 | Both panels fixed side by side first (factor k); swap panels; measure both 15 Ω loads | AO | Open |
| N10 | AI output wrong or badly sourced (hallucination) → errors in design or report | 4 | 4 | **16** | Every AI claim checked against a datasheet, code or measurement; full prompts logged | All | **Occurred** several times (Section 5.3) |
| N11 | Public data and repository contradict the submitted DMP and ethics form | 3 | 3 | 9 | Agree and minute the change; update DMP and ethics answer; keep draft report text out of the public repo | AM, LA | Open; not yet minuted |
| N12 | AI use not logged, minutes missing → marks lost on project management and integrity | 4 | 4 | **16** | Back-fill the AI log and the 25–26 Nov minutes this week | LA, all | **Occurred:** 6 log entries; none for 26–27 Nov |
| N13 | Only one lab (3 Dec) before the results freeze → too few repeats | 4 | 4 | **16** | Book makerspace time on 4–7 Dec; fix the test order in advance | LA | Open |
| N14 | Tracker's own consumption exceeds its gain → negative net result | 5 | 2 | 10 | Present as a break-even finding with the model; measure P_use per state | CO, AM | Expected for the build as it stands |

**(c) 5×5 matrix (position of each risk now).**

| Likelihood ↓ / Impact → | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **5** | | N14 | N8 | N1, N5 | |
| **4** | | | N4, N7, N9, B5 | N2, N3, N10, N12, N13 | |
| **3** | | | B2, B3, B6, N11 | B4, N6 | |
| **2** | | | | B1 (closed) | |
| **1** | | | | | |

Bands: scores 15–25 are the top-right cells (5×3, 5×4, 4×4 here); 6–12 the middle; 1–5 the rest.

**Three sentences the comparison should make.**

1. The brief's risks were external (delivery, budget, weather); the risks that actually hit were internal (design freeze, integration, mechanical holding).
2. The highest scores now are N1 and N5, and both have cheap fixes already identified.
3. Add a residual score after mitigation for each risk once the 3 Dec lab shows which fixes worked.

### 5.2 Final costing template (5.x)

**(a) Budgeted spend.** The only verified total is **£120.27 ordered on 17 Nov against £125, leaving £4.73** [D-4]. The line items below are the ones named in the repository's 19 Nov status; the full list is on the Notion BOM.

| Item | Cost | In the build as it stands? | Source |
|---|---|---|---|
| Worm-gear motor (FIT0489-B) | £18.20 | No | [D-4] |
| Motor driver (DRV8833) | £5.80 | No | [D-4] |
| 2 microswitches | £3.00 | No | [D-4] |
| Solar power manager (Waveshare) | £8.70 | **[GROUP]** (a power bank is used) | [D-4] |
| 18650 cell | £7.00 | **[GROUP]** | [D-4] |
| 3 × INA226 monitors | £16.05 | **[GROUP]** (a 4-channel INA219 board is used) | [D-4] |
| Clock module (DS3231) | £5.00 | No (no clock in the build) | [D-4] |
| 2 × FIT0330 panels, 2 × 15 Ω 10 W loads, 4 × BPX65, holder, fuse, switches, other | **[GROUP]** from Notion | Yes | — |
| **Total ordered** | **£120.27** | | [D-4] |
| Parts bought but apparently unused **[derived]** | £27.00 certain (motor, driver, switches); up to £63.75 if the power manager, cell, INA226s and clock are also unused | | |
| Wanted but unfunded | Stronger servo (Miuzei 2-pack; price **[UNVERIFIED]**); PCB manufacture **[GROUP]** | | [D-1] |

**Questions the costing must answer [GROUP]:** how were the servo, the power bank and the INA219 board obtained (the 19 Nov status says none was on the BOM)? Lab stock, a member's own, or a purchase? Each is a "free" item or a spend.

**(b) "Free" items with approximate market value.**

| Item | Approximate value | Basis | Source |
|---|---|---|---|
| Arduino Nano ESP32 (owned by LA) | £18.10 | Retail price incl. VAT (sold out on the day) | [47] |
| Servo SER0051 / DS-R001 | about £9.10 | Price recorded in the 19 Nov status | [D-4] |
| Power bank | **[GROUP]** | Owner's purchase price | — |
| 4-channel INA219 board | **[GROUP]** | Receipt or listing | — |
| Lab lamp and stand | **[UNVERIFIED]** | Ask the technician for a replacement value | — |
| Digital inclinometer | **[UNVERIFIED]** | Ask the technician, or use a retail listing | — |
| 3D printer filament | mass printed (from the slicer, in g) × price per kg **[UNVERIFIED]**: use the makerspace's own rate | CH's print log | — |
| Makerspace and lab time | Hours used × the university's rate, if one exists **[GROUP]** | Booking records | — |
| ThingSpeak | £0 (free licence, up to 3 million messages a year) | Licence terms | [33] |
| MATLAB (Campus-Wide licence) | US$119 a year per person as a market proxy (student suite, US price before tax) | MathWorks store | [48] |
| GitHub, GitHub Pages, Notion, OneDrive | £0 (free or university-provided) **[UNVERIFIED]** for the plans actually used | — | — |
| AI tools: Claude | US$20 a month (Pro); US$100 a month (Max) | List price; **[GROUP]** state the plan and months actually used | [49] |
| AI tools: ChatGPT | Free tier, or £20 a month for Plus (2025 article) | **[GROUP]** state which was used | [50] |
| University Copilot / myai | £0 to the group | University-provided | — |

**(c) Man-hours template.** Count project work only. **Exclude report writing; include code, minutes, risk register, Gantt, test procedures and AI logs** (criteria of 23 Nov).

| Member | WP1 Definition and model | WP2 Design and build | WP3 Bench tests | WP4 Data path and analysis | WP5 PM documents (minutes, risk, Gantt, logs) | Total |
|---|---|---|---|---|---|---|
| AA | | | | | | |
| AM | | | | | | |
| AO | | | | | | |
| CH | | | | | | |
| CO | | | | | | |
| LA | | | | | | |
| **Total** | | | | | | |

**Method to estimate (state it in the report).**

1. **Timetabled time first.** Labs are 3 h on Thursdays; there are 11 Thursdays from 1 Oct to 10 Dec **[derived from the calendar; GROUP to confirm which were labs]**. Take each member's attended sessions from the minutes: attended labs × 3 h.
2. **Add recorded extra sessions**, such as the 25 Nov makerspace build (3 h; LA, CO, CH, AM briefly) [D-1].
3. **Add own-time work from evidence**, not memory: commit timestamps (CO's and AM's repositories), CAD and print logs (CH), Notion edit history, the action log, dated chat messages.
4. **Each member allocates their hours to work packages** and rounds to the nearest 5 h; a second member sanity-checks the figure against the evidence.
5. **Count AI-assisted work as the human's time only** (prompting, checking, fixing), and report AI tool cost separately in table (b).
6. **Optional:** convert to a labour cost with one stated hourly rate and its source. No rate is suggested here because none was verified.
7. **Give a range**, for example ±20 %, and say which members' figures rest on logs and which on recall.

### 5.3 Critical evaluation of AI use: group framework (at least one page)

Structure: five categories, each with examples that can be checked. Full prompts and outputs go in Appendix C. All examples are from [D-1], [D-5] and the AI logs [D-10].

**Category 1: time saved and ideation.**

- AM used Claude with agents to build the data contract, firmware, analysis job, dashboard and tests in sessions on 13 and 19 Nov; the dashboard was live on real ThingSpeak channels (simulated data) on 13 Nov [D-10].
- LA used Claude on 26 Nov to draw the lamp-arc test method and propose a case table (A direct, B diffuse, C and D solstice offsets) [D-1].
- **Critical point:** speed did not turn into group progress. The group did not adopt AM's AI-built tracker firmware (215 PC tests) and used CO's hand-written code, so two code bases existed and the transmission had to be rewritten for CO's code on 30 Nov [D-1]. AI output that the rest of the team has not read is not a shared asset.

**Category 2: errors, hallucinations and weak assumptions.**

| Example | What the AI said | What was right | What was wrong or unproven | How it was found |
|---|---|---|---|---|
| AA, ChatGPT, photodiode circuit, 27 Nov | Use 3.3 V not 5 V; reverse-bias the diodes; 10 kΩ 1 % resistors; 100 nF capacitors; resistors on the PCB | 3.3 V is right: the board's logic is 3.3 V [46]. Reverse bias is a valid way to use a PIN photodiode [53] | 10 kΩ does not match the working build, which uses 200 kΩ (CO). The right value depends on the light level and must be set by measurement. 100 nF was not tested | Compared with CO's working circuit. Note the human reply "polarity doesn't matter" is also wrong electrically; only the footprint is symmetric [D-1] |
| AA, ChatGPT, review of CO's code, 27 Nov | The servo routine limits the current position, not the target; there is no deadband; the shaking is mostly mechanical or power | **Both code findings are correct, but the first costs at most one degree** | The servo is at the middle of the panel (CO, 30 Nov), so balance along the panel is ruled out | AM read the code at commit 77558f0 on 30 Nov and confirmed both [D-5]. A one-line summary later overstated the first finding, and CO rejected it |
| LA, Claude, test case table, 26 Nov | Four test cases with a cited source | The diffuse case matches the literature (Section 1.4) | **The source cited was a low-quality blog (scienceguru.blog)**, not a standard or a paper | Source check. Replace with IEC 60904-9 [32] and the peer-reviewed diffuse-light studies [5], [7] |
| AM, Claude agent, 19 Nov | Feed 5 V into the Nano ESP32's VBUS pin | — | **Wrong:** VBUS is an output; VIN is rated 6–21 V | Checked against Arduino's documentation the same day [46], [D-10] |
| AM, Claude, energy estimate | Data link uses 2.3 Wh/day (+14 % net a year) | — | **Too low:** it left out converter loss, the power LED, photodiode bias and the driver. Bottom-up model: 3.11 Wh/day, then 2.87 after the actuator change | A second, bottom-up calculation [D-10], [D-3] |
| AM, Claude agents, 19 Nov | Described a firmware command wrongly; swapped two members' initials; misread two marker comments | — | All wrong | Cross-check by a second agent and against the source files [D-10] |
| AM, AI-written firmware, 19 Nov | Tracking logic passed its own tests | — | Under diffuse light it produced random "valid" directions in 44 % of tries | Independent review by a separate agent; 11 findings, all fixed [D-10] |

**Category 3: verification, and what it shows.**

- Checks that worked: reading the code (firmware review), datasheets and vendor documentation (VBUS), a second independent calculation (energy), automated tests (a 7-day against 8-day window defect was found by an end-to-end test, not by the AI that wrote the code [D-10]), and source checks (the blog).
- Checks still missing: **nothing AI-produced has been verified on hardware**. Every current, energy and timing figure is a model until the 3 Dec lab [D-10].
- An AI reviewing AI-written code found real defects, but that is not independent human verification. The "By AM personally" sections of the AI logs are still blank [D-1].

**Category 4: academic integrity and referencing.**

- The Notion AI-usage database holds 6 entries (AM 2, CO 3, AA 1). The 26–27 Nov uses by LA and AA are not logged [D-1]. Back-fill them with the exact prompts and raw outputs.
- The design-brief marker flagged the AI appendix for giving only a subset of the outputs [D-7]; the final report needs full prompts and outputs.
- Draft report text and this pack sit in a public repository; similarity checking may match them. Everything must be rewritten in the authors' own words, and AI tools named in the references.
- An AI-driven session made the data channels and repository public, which contradicts the submitted DMP and ethics form until the change is minuted [D-10].
- This pack is itself AI use: log it (tool, date, prompt, what was checked, what was changed).

**Category 5: cost.**

- Subscription cost: state each tool, plan and number of months (Section 5.2 (b)).
- Human time spent prompting and checking belongs in the man-hours table; time spent correcting AI errors is worth stating separately as a cost of using it.
- Opportunity cost: effort went into a second firmware stack that the group did not use.

**Closing judgement the group could argue (in its own words).** AI was most useful as a fast reviewer and drafter and least reliable as an authority: its component values, sources and energy figures were wrong often enough that every one needed a datasheet, a code reading or a measurement. The group's weakest point was process (logging and shared review), not the tools.

---

## 6. Project management: Gantt chart and milestone table

**Draft for LA (Gantt owner) to adapt.**

![Gantt chart with work packages, milestones, deliverables and critical path](../figures/gantt_wp_milestones.png)

- Figure: `docs/figures/gantt_wp_milestones.png` (300 dpi) and `.svg`. Script: `docs/figures/make_gantt.py` (run `python3 docs/figures/make_gantt.py`; edit the `TASKS`, `MARKS` and `DEPS` lists).
- Format follows the example posted on 20 Nov: objectives as work packages WP1–WP5, tasks under each, milestones (M) and deliverables (D), finish-to-start dependency arrows [D-1].
- **Solid bars** are actual work to 30 Nov; **hatched bars** are planned. **Dark outlines and dark arrows** mark the critical path.
- **Fixed dates are real** (below). **Task start and end dates between them are estimates**; correct them against the minutes before the figure goes in the report.
- Text inside the figure is 9–10 pt at full page width; the criteria ask for at least 10 pt, so print it landscape on a full page or raise the font size in the script.

**Fixed dates used** [D-1], [D-4]: group formed 1 Oct; idea chosen 13 Oct; design brief submitted 3 Nov; brief feedback 12 Nov; dashboard live 13 Nov; BOM finished 16 Nov and ordered 17 Nov; parts arrived 19 Nov; report criteria released 23 Nov; prototype built 25 Nov; labs 26 Nov, 3 Dec, 10 Dec; report due 11 Dec; presentation 25 Jan 2027.

**Critical path.** T1.1 idea → T1.2 design brief → T2.1 BOM → T2.2 delivery → T2.4 firmware → T2.5 assembly → T2.6 fix shaking and standalone start-up → T3.2 P_use and panel matching (3 Dec lab) → T3.3 tracked against fixed runs → T4.3 gain analysis → T5.3 edit and submit (11 Dec) → T5.4 demo preparation → presentation (25 Jan).

- **Float is zero from 30 Nov to 11 Dec.** Only one lab (3 Dec) falls before the proposed results freeze on 8 Dec, so T3.3 needs extra makerspace time on 4–7 Dec (risk N13).
- Not on the critical path: the PCB (T2.7), the data-path test (T3.4) and report drafting of Chapters 1, 2 and 5 (T5.2), which can proceed without results.

**Milestone and deliverable table.** "Cost to milestone" is cumulative spend from the £125 budget; the only spend recorded is the 17 Nov order [D-4].

| Ref | Title | WP | Responsibility | Due date | Status | Cost to milestone (£) |
|---|---|---|---|---|---|---|
| M1 | Project idea chosen | WP1 | All (LA) | 13 Oct 2026 | Met | 0.00 |
| D1 | Outline design brief submitted | WP1 | All (LA) | 3 Nov 2026 | Met (82/100) | 0.00 |
| D3 | Dashboard and data host live (simulated data) | WP4 | AM | 13 Nov 2026 | Met | 0.00 |
| M2 | BOM frozen | WP2 | AA, LA | 16 Nov 2026 | Met (ordered 17 Nov) | 120.27 committed |
| M3 | Parts received | WP2 | AA | 19 Nov 2026 | Met | 120.27 |
| D2 | Energy and break-even model | WP1 | AM | 19 Nov 2026 | Met | 120.27 |
| M4 | Prototype assembled, tracks a lamp | WP2 | LA, CO, CH | 25 Nov 2026 | Met (shaking found 27 Nov) | 120.27 |
| M5 | First real upload from the board to the dashboard | WP3, WP4 | AM, CO | 3 Dec 2026 | Planned | 120.27 + any servo purchase **[GROUP]** |
| M6 | Results freeze: E1–E6 tables signed | WP3, WP4 | CO, AO, AM | 8 Dec 2026 **[PROPOSAL]** | Planned | **[GROUP]** |
| D4 | Final group report submitted by every member | WP5 | All (LA editor) | 11 Dec 2026, 4 pm | Planned | **[GROUP]**, at most 125.00 |
| M7 | Demo ready: tracker, live data, fallback clip | WP5 | All | 22 Jan 2027 **[PROPOSAL]** | Planned | **[GROUP]** |
| D5 | Presentation, live demo and peer marking | WP5 | All | 25 Jan 2027 | Planned | **[GROUP]** |

**For the 20 % project-management mark, also show:** the brief's Gantt beside this one (planned against actual), a short change log (actuator change, firmware decision, results-freeze date), and the weekly meeting summaries in Appendix A. Minutes for 25 and 26 Nov are missing [D-1] and should be written up this week from the chat record.

---

## References (IEEE style)

Web pages were read on 30 Nov 2026 unless stated. Entries marked † were carried over from the group's technical evidence file [D-2], where some were read as abstracts only; confirm volume, pages and DOI on the publisher's page before submission.

[1] H. Mousazadeh, A. Keyhani, A. Javadi, H. Mobli, K. Abrinia, and A. Sharifi, "A review of principle and sun-tracking methods for maximizing solar systems output," *Renew. Sustain. Energy Rev.*, vol. 13, no. 8, pp. 1800–1818, 2009. https://doi.org/10.1016/j.rser.2009.01.022 †

[2] C.-Y. Lee, P.-C. Chou, C.-M. Chiang, and C.-F. Lin, "Sun tracking systems: a review," *Sensors*, vol. 9, no. 5, pp. 3875–3890, 2009. https://pmc.ncbi.nlm.nih.gov/articles/PMC3297124 †

[3] S. Seme, B. Štumberger, M. Hadžiselimović, and K. Sredenšek, "Solar photovoltaic tracking systems for electricity generation: a review," *Energies*, vol. 13, no. 16, 4224, 2020. https://doi.org/10.3390/en13164224 †

[4] T. Huld, M. Šúri, and T. Cebecauer, "Performance of single-axis tracking photovoltaic systems in Europe," *Photovoltaics International*, 6th ed., pp. 155–159. https://www.pv-tech.org/wp-content/uploads/legacy-publication-pdfs/7d07c0b79c-performance-of-singleaxis-tracking-photovoltaic-systems-in-europe.pdf †

[5] N. A. Kelly and T. L. Gibson, "Improved photovoltaic energy output for cloudy conditions with a solar tracking system," *Solar Energy*, vol. 83, no. 11, pp. 2092–2102, 2009. https://doi.org/10.1016/j.solener.2009.08.009 †

[6] N. A. Kelly and T. L. Gibson, "Increasing the solar photovoltaic energy capture on sunny and cloudy days," *Solar Energy*, vol. 85, no. 1, pp. 111–125, 2011. https://doi.org/10.1016/j.solener.2010.10.015 †

[7] J. Antonanzas, R. Urraca, F. J. Martinez-de-Pison, and F. Antonanzas, "Optimal solar tracking strategy to increase irradiance in the plane of array under cloudy conditions: a study across Europe," *Solar Energy*, vol. 163, pp. 122–130, 2018. https://doi.org/10.1016/j.solener.2018.01.080 †

[8] G. Quesada, L. Guillon, D. R. Rousse, M. Mehrtash, Y. Dutil, and P.-L. Paradis, "Tracking strategy for photovoltaic solar systems in high latitudes," *Energy Convers. Manage.*, vol. 103, pp. 147–156, 2015. https://doi.org/10.1016/j.enconman.2015.06.041 †

[9] M. Mehrtash, D. R. Rousse, and G. Quesada, "Effects of surroundings snow coverage and solar tracking on photovoltaic systems operating in Canada," *J. Renew. Sustain. Energy*, vol. 5, 2013. https://chairet3e.etsmtl.ca/pdf/Publications/Preprint/2013-JRSE-solar%20tracking_PREPRINT.pdf †

[10] G. C. Lazaroiu, M. Longo, M. Roscia, and M. Pagano, "Comparative analysis of fixed and sun tracking low power PV systems considering energy consumption," *Energy Convers. Manage.*, vol. 92, pp. 143–148, 2015. https://re.public.polimi.it/bitstream/11311/983615/4/Comparative%20analysis%20of%20fixed%20and%20sun%20tracking%20low%20power%20PV%20systems_11311-983615_Longo.pdf †

[11] J.-M. Wang and C.-L. Lu, "Design and implementation of a sun tracker with a dual-axis single motor for an optical sensor-based photovoltaic system," *Sensors*, vol. 13, no. 3, pp. 3157–3168, 2013. https://pmc.ncbi.nlm.nih.gov/articles/PMC3658738 †

[12] M. J. Fadhil, R. A. Fayadh, and M. K. Wali, "Design and implementation of smart electronic solar tracker based on Arduino," *TELKOMNIKA*, vol. 17, no. 5, pp. 2486–2496, 2019. https://doi.org/10.12928/TELKOMNIKA.v17i5.10912 †

[13] A. El Hammoumi, S. Motahhir, A. El Ghzizal, A. Chalh, and A. Derouich, "A simple and low-cost active dual-axis solar tracker," *Energy Sci. Eng.*, vol. 6, no. 5, pp. 607–620, 2018. https://doi.org/10.1002/ese3.236 (figures quoted are from the 2017 conference version, https://core.ac.uk/download/227329123.pdf) †

[14] G. Frydrychowicz-Jastrzębska and A. Bugała, "Solar tracking system with new hybrid control in energy production optimization from photovoltaic conversion for Polish climatic conditions," *Energies*, vol. 14, no. 10, 2938, 2021. https://doi.org/10.3390/en14102938 †

[15] H. Zsiborács, G. Pintér, A. Vincze, and N. Hegedűsné Baranyai, "A control process for active solar-tracking systems for photovoltaic technology and the circuit layout necessary for the implementation of the method," 2022. https://pmc.ncbi.nlm.nih.gov/articles/PMC9003414 †

[16] European Commission Joint Research Centre, "Photovoltaic Geographical Information System (PVGIS) 5.3," PVGIS-SARAH3, 2005–2023, queried for 51.24°N, 0.59°W. https://re.jrc.ec.europa.eu/pvg_tools/en/

[17] Lawrence Berkeley National Laboratory, "Utility-Scale Solar, 2026 Edition," slide deck, Oct. 2026. https://eta-publications.lbl.gov/sites/default/files/2026-10/utility_scale_solar_2026_edition_slides.pdf

[18] The Eco Experts, "Solar tracker costs," updated 12 Aug. 2026 (price estimates dated Jan. 2023). https://www.theecoexperts.co.uk/solar-panels/tracker-costs

[19] Wickes, "EcoFlow 2 Axis Solar Tracker," product listing. https://www.wickes.co.uk/EcoFlow-2-Axis-Solar-Tracker/p/300474

[20] ECO-WORTHY, "Dual Axis Solar Tracker System," product listing (US store, USD). https://www.eco-worthy.com/collections/mounting-brackets/products/dual-axis-solar-tracking-system-with-remote-controller

[21] Solar.com, "SmartFlower Solar review: the true cost of a solar flower," updated 4 Mar. 2026. https://solar.com/learn/smartflower-solar-comprehensive-review/

[22] RobotShop UK, "Dual Axis Solar Tracker" (Brown Dog Gadgets), product listing. https://uk.robotshop.com/products/dual-axis-solar-tracker

[23] The Pi Hut, "Solar Panel (9V 600mA)," SKU FIT0330, product listing. https://thepihut.com/products/solar-panel-9v-220ma

[24] ECO-WORTHY UK, "100W N-Type Bifacial Solar Panel," product listing. https://uk.eco-worthy.com/products/100w-12v-monocrystalline-solar-panel

[25] Octopus Energy, "Two panel plug-in solar bundle," product page. https://octopus.energy/plug-in-solar/product/two-panel-plug-in-solar-bundle/

[26] Which?, "Solar panel costs," 30 Oct. 2026 (reports DESNZ mean cost per kW for 2025/26). https://www.which.co.uk/reviews/solar-panels/article/solar-panels/solar-panel-costs

[27] Ofgem, "Energy price cap unit rates and standing charges." https://ofgem.gov.uk/your-energy-supply/your-energy-bill/energy-price-cap-unit-rates-and-standing-charges

[28] Ofgem, "Changes to energy price cap between 1 October and 31 December 2026," 26 Aug. 2026. https://ofgem.gov.uk/news/changes-energy-price-cap-between-1-october-and-31-december-2026

[29] Which?, "Smart Export Guarantee rates: the best SEG tariffs for solar panel owners," 24 Apr. 2026. https://www.which.co.uk/news/article/smart-export-guarantee-rates-the-best-and-worst-seg-tariffs-for-solar-panel-owners-azICP0i78MD8

[30] IEC 61724-1:2021, *Photovoltaic system performance — Part 1: Monitoring*. https://webstore.iec.ch/en/publication/65561 †

[31] IEC 62817:2014 (+AMD1:2017), *Photovoltaic systems — Design qualification of solar trackers*. https://webstore.iec.ch/en/publication/7442 †

[32] IEC 60904-9:2020, *Photovoltaic devices — Part 9: Classification of solar simulator characteristics*. https://webstore.iec.ch/en/publication/28973 †

[33] MathWorks, "ThingSpeak licensing FAQ." https://thingspeak.mathworks.com/pages/license_faq †

[34] United Nations, "Goal 7: Ensure access to affordable, reliable, sustainable and modern energy for all," targets, indicators and 2026 progress. https://sdgs.un.org/goals/goal7

[35] United Nations, "Goal 12: Ensure sustainable consumption and production patterns," targets, indicators and progress. https://sdgs.un.org/goals/goal12

[36] United Nations, "Goal 9: Build resilient infrastructure, promote inclusive and sustainable industrialization and foster innovation." https://sdgs.un.org/goals/goal9 (not opened; check target 9.4 wording)

[37] United Nations, "Goal 13: Take urgent action to combat climate change and its impacts." https://sdgs.un.org/goals/goal13 (not opened)

[38] UK Government, "Regulations: waste electrical and electronic equipment (WEEE)," guidance, updated 12 Aug. 2025. https://www.gov.uk/guidance/regulations-waste-electrical-and-electronic-equipment

[39] *The Waste Electrical and Electronic Equipment Regulations 2013*, SI 2013/3113. https://www.legislation.gov.uk/uksi/2013/3113/contents (text not read in full)

[40] International Telecommunication Union and UNITAR, "Global e-Waste Monitor 2024: electronic waste rising five times faster than documented e-waste recycling," press release, 20 Mar. 2024. https://www.itu.int/en/mediacentre/pages/pr-2024-03-20-e-waste-recycling.aspx

[41] Fraunhofer ISE, *Photovoltaics Report*, updated 14 July 2026. https://www.ise.fraunhofer.de/content/dam/ise/de/documents/publications/studies/Photovoltaics-Report.pdf †

[42] T. Pirson and D. Bol, "Assessing the embodied carbon footprint of IoT edge devices with a bottom-up life-cycle approach," *J. Cleaner Production*, vol. 322, 128966, 2021. https://arxiv.org/abs/2105.02082 (abstract read)

[43] Department for Energy Security and Net Zero, "Greenhouse gas reporting: conversion factors 2026," 11 June 2026. https://www.gov.uk/government/publications/greenhouse-gas-reporting-conversion-factors-2026 (factor values are in the spreadsheet; not retrieved)

[44] Espressif Systems, *ESP32-S3 Series Datasheet*, v2.2, 2026. https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf †

[45] DFRobot, "6 kg 180° clutch servo (SER0051)," specification reproduced by Core Electronics. https://core-electronics.com.au/6kg-180-clutch-servo.html †

[46] Arduino, *Arduino Nano ESP32 Product Reference Manual (ABX00083)*. https://docs.arduino.cc/resources/datasheets/ABX00083-datasheet.pdf †

[47] The Pi Hut, "Arduino Nano ESP32 (with headers)," product listing. https://thepihut.com/products/arduino-nano-esp32-with-headers

[48] MathWorks, "MATLAB and Simulink Student Suite," store page (US price). https://www.mathworks.com/store/products/student/new

[49] Anthropic, "Claude pricing." https://claude.com/pricing

[50] Wise, "ChatGPT pricing and plans guide for the UK," 2 Sept. 2025. https://wise.com/gb/blog/chatgpt-pricing

[51] Texas Instruments, *INA219 zero-drift, bidirectional current/power monitor with I2C interface*, datasheet. https://www.ti.com/lit/ds/symlink/ina219.pdf †

[52] Joint Committee for Guides in Metrology, *Evaluation of measurement data — Guide to the expression of uncertainty in measurement*, JCGM 100:2008. https://doi.org/10.59161/JCGM100-2008E †

[53] ams OSRAM, "BPX 65," product page and datasheet. https://ams-osram.com/products/photodetectors/photodiodes/osram-metal-can-to18-bpx-65 †

[54] UKRI Gateway to Research, "Bifi UK: Investigation of bifacial and sun-tracking systems for high latitude, and high diffuse climates." https://gtr.ukri.org/project/A0BDD428-DA07-4115-B1CB-3675F1C1D6D3 †

[55] Anthropic, "Claude" (large language model), used 30 Nov 2026 to compile this pack. https://claude.ai

[56] BS EN 1991-1-4:2005+A1:2010, *Eurocode 1: Actions on structures — General actions — Wind actions*. https://knowledge.bsigroup.com/products/eurocode-1-actions-on-structures-general-actions-wind-actions †

### The group's own documents

[D-1] Group 8 state file, 30 Nov 2026 (chat, Notion, SurreyLearn, repositories): `research/state_2026-11-30.md`.
[D-2] Technical evidence base, 30 Nov 2026: `research/technical_evidence.md`.
[D-3] Power budget and break-even model: `docs/energy/power_budget.md`, `docs/energy/net_gain_by_month.md`.
[D-4] Team status of 19 Nov (BOM against block diagram, £120.27 of £125): `docs/team/STATUS_2026-11-19.md`, `START_HERE.md`.
[D-5] Review of the tracker firmware at commit 77558f0: `firmware/integration_chimdi/REVIEW_77558f0.md`.
[D-6] Data contract, data-host decision matrix, DMP v2: `docs/CONTRACT.md`, `docs/decisions/data_host_matrix.md`, `docs/DMP_v2.md`.
[D-7] Marks playbook and report plan (design-brief feedback mapped to fixes): `docs/team/MARKS_PLAYBOOK.md`, `docs/REPORT_PLAN_AM.md`.
[D-8] Data-link objectives, traceability and FMEA: `docs/AM_OBJECTIVES_FMEA.md`.
[D-9] Verification and validation results for F7–F9: `docs/VV_RESULTS.md`.
[D-10] AI interaction logs of 13 and 19 Nov: `docs/AI_LOG_ENTRY_2026-11-13.md`, `-19.md`, `-19b.md`, `-19c.md`.
[D-11] Report structure and assessment criteria, 23 Nov 2026: `research/surreylearn_report_criteria_2026.md`.

### Known gaps in this pack

- No bench measurement of any kind; every result cell is for the group to fill.
- The design brief's own risk rows and its F1–F6 wording were not available.
- No UK price found for Heliomotion or Zomeworks trackers, the Miuzei servo, PLA filament, the lamp or the inclinometer.
- The £200 site-visit figure has no source.
- The UK grid carbon factor, the WEEE category for PV panels and the SDG 9 and 13 target wording were not read on a primary page.
- BOM line items beyond those in the 19 Nov status were not available; the £120.27 total is taken from the repository, which cites the Notion BOM.
