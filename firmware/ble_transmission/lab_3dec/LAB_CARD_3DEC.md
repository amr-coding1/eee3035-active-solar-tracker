# Firmware card, Thu 3 Dec 2026: flash, check, tag the runs

> **Today's test method is Lem's.** He modelled the energy and leads "model → prove the model" (LA, group chat, 3 Dec 08:18). Follow his positions, order, run lengths and repeats. This card only covers getting the `lab_3dec` firmware and the page working, and tagging Lem's runs so the CSV can be analysed tonight. (Until 08:20 this card also had a run plan of its own; it was withdrawn in favour of Lem's.)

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

**Zero check (1 min, run 0):** lamp off and the panel covered (better: panel unplugged from its sensor). Read after 1 min: panel ______ mA (*Supply* tile, "panel … mA") and ______ mW; motor ______ mW; sensing ______ mW; Arduino ______ mW. The panel mA is the INA219's zero offset: give it to the analysis as `--ina-offset-ma`.

## 2. Flat angle (if Lem's method uses a flat fixed panel)

Phone inclinometer on the panel. Try *Hold fixed at* 83, then ±1 until it reads 0.0°. **Flat = servo value ______.** Enter it in the *Hold fixed at* box and under *Settings → servo value when level*. Does a larger value tilt east or west? ______

## 3. Tagging Lem's runs in the page

For every run Lem calls: set the mode (*Track the lamp* or *Hold fixed at*) → wait for the servo to stop → type the run id → *Start this run* → at the end *End run (run 0)* → only then touch anything.

Run ids that tonight's script reads (anything else is still saved in the CSV, just not analysed automatically):

| Run id | Meaning |
| --- | --- |
| **1PP** | fixed, lamp at Lem's position PP (01, 02, …) |
| **2PP** | tracking, lamp at the same position PP |
| **900** | lamp reference, if Lem repeats one position to check lamp drift (same id each time) |
| **910–912** | own use by state, if measured: 910 fixed and idle, 911 the same with the page disconnected, 912 tracking while the lamp moves |
| **0** | handling, set-up, anything not to analyse |

Write down which angle each PP was: the script takes it as `--positions "1=-45,2=-30,…"`.

| PP | Lamp angle | Runs (ids) | Start | End | Notes |
| --- | --- | --- | --- | --- | --- |
| | | | | | |
| | | | | | |
| | | | | | |
| | | | | | |
| | | | | | |
| | | | | | |
| | | | | | |

## 4. Before leaving

*Download CSV* from the page (the copy of every minute) and check "0 not yet" in *Minutes*. Send the CSV and the photos to the group. Tonight: `python3 analysis/py/single_panel_results.py --csv <page CSV> --out analysis/results/3DEC` ([how](../../../analysis/SINGLE_PANEL.md)).

## 5. Evidence worth noting (for the data-path sections, 3.6 and 4.3.6)

- Load resistor fitted: marked ______ Ω, measured ______ Ω. Largest panel current seen ______ mA (the panel sensor is set for 400 mA at most).
- Photos: whole rig, wiring of the four INA219s, the page during a run, a ThingSpeak screenshot of real data.
- E6 data path, if there is a quiet moment: press *Disconnect* for 5–10 min during a run, reconnect, and check that the missing minutes come back.

## 6. Ideas to raise with Lem in the lab (his call)

- **Servo hold test (2 min, film it):** hold the panel at the end of its range, then unplug only the servo's power. Does it stay or fall back? Section 3.1.2 says this is still to be tested.
- **Short-circuit sweep:** short-circuit current grows in proportion to the light, so a sweep with the load replaced by a short (current under 400 mA) is a cleaner check of the gain measured into 15 Ω. The firmware logs the panel current (`ima`) for this.
- **Timekeeping:** the board has no clock and no NTP over Bluetooth; the gateway page time-stamps each minute. Section 3.1.2 still mentions NTP.
