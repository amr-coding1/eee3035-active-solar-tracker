# Bench card, Bluetooth version: Wed 2 and Thu 3 Dec

Replaces the Wi-Fi steps of [BENCH_CARD_2-3DEC.md](BENCH_CARD_2-3DEC.md) (1 Dec: the group moved the data link to Bluetooth). The run plan, the lamp positions and the analysis are unchanged. Write times and readings by hand: the lab notes are evidence.

**Bring:** laptop with PlatformIO and Chrome, USB-C cable, power bank, phone (Chrome on Android, or Bluefy on iPhone), inclinometer app, multimeter, this card.

**Page:** <https://amr-coding1.github.io/eee3035-active-solar-tracker/ble/> (keep it open on the bench laptop for the whole session).

## Wed 2 Dec, with CO (about 20 min)

| Step | Do | Check, then note |
| --- | --- | --- |
| B1 | Copy `transmission.h`, `ble_uart.h` to `include/` and `transmission.cpp`, `ble_uart.cpp` to `src/`; make the small changes to `power_monitor`, `servo_driver.h` and `main.cpp` ([README](../../firmware/ble_transmission/README.md); or flash [`tracker_project/`](../../firmware/ble_transmission/tracker_project/) as it is); build and flash | Serial monitor: `[tx] H fw=ble2 boot=… trk=ok fix=ok ard=ok mot=ok`. A `missing` = wiring or address |
| B2 | Page → *Connect to the tracker* → pick **G8-SolarTracker**. Only one device can be connected: close nRF Connect etc. first | Status "Connected"; tiles change every second |
| B3 | Cover the tracked panel; then let the servo move | **All four readings positive** (a red "wired backwards" note = swap that INA219's IN+ and IN−). Tracked drops when covered; the motor part of *own use* jumps when the servo moves. If the roles are swapped, fix the order of the addresses in `power_monitor.h` (`_sensors[]`: Arduino, motor, tracked, fixed) |
| B4 | Level the panel with the inclinometer; note the servo value (CO's code: 83?). Tilt east: does the value go up or down? Enter both under *Settings* | 0 = level, east negative on the dashboard |
| B5 | **AM types** the channel-1 write key in the page; tick *Forward each minute*. **Only this laptop forwards**, all session (two devices could file a minute twice) | "Sent N minutes" within a minute; the dashboard shows the real tracker |
| B6 | Unplug the USB; run from the power bank for 5 min | The page stays connected and the minutes keep coming. If the board never starts: the `while (!Serial)` line needs the 10 s limit (README) |
| B7 | Close the page for 3 min, then reconnect | The page fetches the missed minutes by itself ("not yet" turns to "yes"), and the minutes summary shows **no "damaged lines ignored"** (if it does, the phone kept 20-byte packets: note which phone/browser) |

Also: shunt marking (R100 = 0.1 Ω?) ______ ; both 15 Ω loads measured ______ / ______ Ω ; CO's dead band ______ °.

**Shaking test (1 min, CO's call):** temporarily `executeTask(servo_task, 83);` instead of `sun_angle`. Still shakes → servo or its supply (separate feed, 470–1000 µF capacitor). Stops → hunting: a 2–3° deadband fixes it. Result: ______

## Thu 3 Dec lab: one run id per condition

**Every counted run on the power bank, USB unplugged** (USB can feed the Nano around the INA219, so own use would read low). The bench laptop stays within a few metres with the page open and forwarding on. If the link drops, the page reconnects and fetches the missed minutes; nothing is lost while the board is powered.

**Start a run** with *Run id* + *Start this run*; **end it** with *End run (run 0)* before touching the panels, the lamp or the cables. Each change starts a fresh minute and the part-minute is not logged, so every minute belongs to one run. Move the lamp on the run's own minutes: the page shows "N minutes logged in this run". **End the run just after the last minute appears** (35 for a tracking run, 10 for runs 11 and 12); ending a few seconds early loses that minute. Note the start and end times.

Lamp: 7 positions, −45° to +45° in 15° steps, **5 min each** (35 min a run), the same order every run.

| Priority | Page | Run | What | Start | End | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| Must | panel **A**, run **900** | 900 | Calibration: **both panels fixed side by side**, A on the mount | | | |
| Must | run **1** | 1 | Tracking, panel A on the tracker | | | |
| Must | run **2** | 2 | Tracking, panel A (repeat) | | | |
| Must | run **11**, then disconnect the page | 11 | Lamp off 10 min, **nothing connected** (the radio still advertises): own use while waiting for a phone. Reconnect after; the minutes come back | | | |
| Must | run **12**, page connected | 12 | Lamp off 10 min, **page connected**: own use with a live link. 12 − 11 = the cost of a connection (not of Bluetooth itself) | | | |
| Should | swap panels, panel **B**, run **901** | 901 | Calibration, B on the mount | | | |
| Should | run **3** | 3 | Tracking, panel B on the tracker | | | |
| Could | run **0**, leave it overnight on the power bank | 0 | Soak: reconnect in the morning; all minutes should come back (no reboot: same `boot` in *Settings → Last lines*) | | | |
| Could | multimeter in the 5 V feed, `transmission.begin();` commented out | – | Bluetooth-off baseline (the data link cannot measure itself when it is off): mA ______ with, ______ without | | | |

**Before you leave:** *Download CSV* (the backup copy of every minute) and check "0 not yet" in *Minutes*.

## After the lab (same day)

From ThingSpeak, as before (no serial logs any more):

```
python3 analysis/py/report_results.py --since "2026-12-03 09:00" --until "2026-12-03 18:00" \
  --trim "900=HH:MM-HH:MM" --trim "1=HH:MM-HH:MM" --trim "2=HH:MM-HH:MM" \
  --run-label "1=A, 7 lamp positions" --run-label "2=A, 7 lamp positions" \
  --run-label "11=lamp off, link closed" --run-label "12=lamp off, page connected" --not-pooled 11,12 \
  --load-ohm <measured> --deadband <CO's value> \
  --out analysis/results/2026-12-03 --fill docs/report/AM_REPORT_SECTIONS_DRAFT_v4.md
```

or, if ThingSpeak is missing anything, from the page's CSV: add `--csv G8_ble_20261203-20261203.csv` (checked: the script reads the page's CSV). Read the **"Check these before using any number"** section of `results.md` first. Without a measured zero offset the script uses the INA219A datasheet maximum (Type B), which widens the uncertainty on the net gain but does not bias it.
