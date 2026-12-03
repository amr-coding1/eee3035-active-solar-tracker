# Lab card, Thu 3 Dec 2026: one panel, fixed against tracking

Firmware `lab_3dec` (fw=ble3). Page: <https://amr-coding1.github.io/eee3035-active-solar-tracker/ble/> on one laptop, all session (it needs the 3 Dec version with the **Mode** buttons). Write times and oddities by hand.

**Power: the power bank only for every counted run. Never the power bank and laptop USB together (AA).**

## 1. Two-minute check (page connected, lamp on, run 0)

| Do | Expect | OK? |
| --- | --- | --- |
| Status line / page | No "sensor not answering"; all readings positive | |
| Cover the panel with a book | *Tracked panel* (`trk`) drops to near 0, comes back | |
| *Hold fixed at* 83 | Servo goes there and stays; *Fixed panel* (`fix`) now shows the power; motor part of own use steady = standby: ______ mW | |
| Wave a hand over the sensor arc | Sensing (`sen`) hardly changes (about 1 mW or less); sun angle changes; servo does **not** move | |
| *Track the lamp*, move the lamp | Servo follows; motor part jumps while it moves | |
| Watch Arduino part for 30 s | About steady: ______ mW | |
| Laptop USB unplugged, power bank in | Board restarts, page reconnects, a line every second | |

A reading on the wrong tile = swap the addresses in `power_monitor.h` (one table), re-flash.

**Zero check (1 min, run 0):** lamp off and the panel covered (better: panel unplugged from its sensor). Read after 1 min: panel ______ mA (*Supply* tile, "panel … mA") and ______ mW; motor ______ mW; sensing ______ mW; Arduino ______ mW. The panel mA is the INA219's zero offset: give it to the analysis as `--ina-offset-ma`. Motor, sensing and Arduino cannot be unpowered, so theirs are just the dark readings.

## 2. Flat angle

Phone inclinometer on the panel. Try *Hold fixed at* 83, then ±1 until it reads 0.0°. **Flat = servo value ______.** Enter it in the *Hold fixed at* box and under *Settings → servo value when level*. Does a larger value tilt east or west? ______

## 3. Runs

Lamp on the 1.2 m arc, 15° steps (= 1 h of sun). For every run: set the mode → wait for the servo to stop → *Start this run* → wait for **3 minutes logged** → *End run (run 0)* → only then touch anything.

**Do the sweep 3 times (2 if short of time).** Each complete sweep is one repeat: three sweeps give n = 3 for the between-sweep confidence interval that 4.1 asks for; one long sweep gives n = 1. Use the same run ids every time; the analysis tells the sweeps apart by time.

Run id = **1PP** fixed, **2PP** tracking, PP = position number. Alternate the order so lamp drift cancels.

| PP | Lamp at | First | Then | Start | End | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| – | 0° | **900** fixed (lamp reference), before sweep 1 | | | | |
| 01 | −45° | 101 fixed | 201 track | | | |
| 02 | −30° | 202 track | 102 fixed | | | |
| 03 | −15° | 103 fixed | 203 track | | | |
| 04 | 0° | 204 track | 104 fixed | | | |
| 05 | +15° | 105 fixed | 205 track | | | |
| 06 | +30° | 206 track | 106 fixed | | | |
| 07 | +45° | 107 fixed | 207 track | | | |
| – | 0° | **900** fixed again (same id), after the last sweep | | | | |
| 08 | −60° (if time) | 208 track | 108 fixed | | | |
| 09 | +60° (if time) | 109 fixed | 209 track | | | |

Own use by state, 5 min each, lamp at 0° (after the sweeps):

| Run | State | Start | End |
| --- | --- | --- | --- |
| 910 | Fixed, servo powered and idle, page connected (Bluetooth streaming) | | |
| 911 | Same, but press *Disconnect* for the 5 min, then reconnect (minutes come back) | | |
| 912 | Tracking while one person sweeps the lamp slowly end to end (servo moving) | | |

Time: about 6–7 min a position, 45 min a sweep; 3 sweeps + references + states ≈ 2 h 40, so start the first sweep by 10:45. Positions 08/09 only if all three sweeps are done.

## 4. Note and photograph

- Load resistor actually fitted: marked ______ Ω, measured ______ Ω. Panel model / label: ______
- Lamp: type and power ______; distance to panel ______ m; height ______ m. Room lights on/off, blinds: ______
- Largest panel current seen ______ mA (the panel sensor is set for 400 mA at most).
- Servo limits reached at ±60°? ______ Shunt marking (R100?) ______
- Photos: whole rig with the arc, wiring of the four INA219s, load resistor, inclinometer at flat, the page during a run.

## 5. Before leaving

*Download CSV* from the page (the copy of every minute) and check "0 not yet" in *Minutes*. Send the CSV and the photos to the group.

## 6. If there is time (worth marks in 4.5 and 4.7)

- **Servo hold test (2 min, film it):** *Hold fixed at* the ±45° value, then unplug only the servo's power. Does the panel stay put or fall back? This is the test 3.1.2 says is still to be done (CO said on 2 Dec it does not hold).
- **Short-circuit sweep:** with the 15 Ω load replaced by a short across the panel sensor (current stays under 400 mA?), repeat positions 01–07 for 2 min each: run **5PP** fixed, **6PP** tracking. Short-circuit current grows in proportion to the light, so this gain is a cleaner check of the 15 Ω result. The firmware now logs the panel current itself (`ima`, mA; CSV column `i_panel_ma`, live on the *Supply* tile): watch that it stays under 400 mA, where the sensor clips.
