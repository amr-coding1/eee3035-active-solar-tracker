# Bench card: data link on CO's tracker, Wed 2 and Thu 3 Dec

Print this page. Details behind each step: `firmware/integration_chimdi/INTEGRATION.md` (D1 to D10). Write times and readings by hand as you go: the lab notes are evidence.

**Bring:** laptop with PlatformIO, USB-C cable, power bank, phone hotspot (2.4 GHz), inclinometer app, multimeter, this card.

## Wed 2 Dec, with CO (about 30 min)

| Step | Type at the serial monitor (115200, timestamps ON) | Check, then note |
| --- | --- | --- |
| D1 | flash branch `am/transmission` | `record buffer: 11520 minutes (PSRAM, 8 days)` |
| D2 | `tx wifi "<hotspot>" <password>`, then **AM types** `tx keys 3578277 <write key>` | `time from NTP: ...` |
| D3 | `tx ina`; cover the tracked panel; move the servo; then `tx ina map 41 40 42 43` (or what you found) | tracked line drops, motor line jumps |
| D4 | level the panel, `tx status`, `tx level <servo value>`; tilt east: negative? else `tx sign -1` | 0 = level, east negative |
| D5 | `tx status` lamp off and on, then `tx dark <value between>` | dark minutes show IDL |
| D6 | `tx upload every 1`, `tx upload`; afterwards `tx upload every 5` again (the runs and the model assume 5 min) | `uploaded N records (HTTP 202 ...)`, dashboard shows them |
| Zero | USB powering the Nano, power bank **unplugged**: `tx ina` | own-use mA = offset: ______ mA. Cover both panels: ______ / ______ mA |

Also: shunt marking (R100 = 0.1 Ω?) ______ ; both 15 Ω loads measured ______ / ______ Ω ; CO's dead band ______ °.
Turn on serial-monitor timestamps (Arduino IDE "Show timestamp", or `pio device monitor -f time`) and save the log as `bench_2026-12-02.txt`.

## Thu 3 Dec lab: one run id per condition

**Power the board from the power bank with the laptop USB unplugged for every run below.** USB can feed the Nano around the INA219, so P_use would read low. Plug USB in only to type a command, then unplug. This is D8 at the same time.

Lamp: 7 positions, −45° to +45° in 15° steps, **5 min each** (35 min a run), the same order every run.

| Priority | Command before the run | Run | What | Start | End | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| Must | `tx run 900` `tx panel A` | 900 | Calibration: **both panels fixed side by side**, A on the mount | | | |
| Must | `tx run 1` | 1 | Tracking, panel A on the tracker | | | |
| Must | `tx run 2` | 2 | Tracking, panel A (repeat) | | | |
| Must | `tx run 11` `tx wifi keep off` | 11 | D9: 10 min lamp off, then 20 min of positions; **Wi-Fi off** | | | |
| Must | `tx wifi keep on` `tx run 0` | 0 | Lamp off 10 min (idle with Wi-Fi on) | | | |
| Should | swap panels, `tx panel B`, `tx run 901` | 901 | Calibration, B on the mount | | | |
| Should | `tx run 3` | 3 | Tracking, panel B on the tracker | | | |
| Could | leave it running overnight | — | D10 soak: `tx status` before ______ after ______ | | | |

## After the lab (same day)

```
python3 analysis/py/report_results.py --since "2026-12-03 09:00" --until "2026-12-03 18:00" \
  --serial-log bench_2026-12-03.txt --run-label "1=A, 7 lamp positions" --run-label "2=A, 7 lamp positions" \
  --run-label "11=Wi-Fi off between uploads, D9" --not-pooled 11 --deadband <CO's value> \
  --ina-offset-ma <zero-check mA> --out analysis/results/2026-12-03 \
  --fill docs/report/AM_REPORT_SECTIONS_DRAFT_v4.md
```

Read `results.md` before pasting any number, commit the results folder and your lab notes the same day, and write the "By AM personally" lines in the AI log. Clearing channel 1 first is optional: the script ignores simulated records (s=1) and works by time window. If you clear it, you do it, and write down the date.

The worked example on simulated data is in `analysis/results/EXAMPLE_SIMULATED/`.
