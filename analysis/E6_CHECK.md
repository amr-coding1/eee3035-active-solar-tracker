# E6 data-path test: from the evidence to Table 4.a

`analysis/py/e6_check.py` compares the gateway page's CSV with the ThingSpeak export and writes the
numbers of report Table 4.a (section 4.3.6). Python 3 only, nothing to install.

## 1. During and after the run

- On paper, with the phone's clock (UK time is fine): when the page was **disconnected** and **reconnected**,
  when the board was **power-cycled**, and when the **first minute appeared on ThingSpeak**.
- Before closing or reloading the page: read "N damaged lines ignored" under the minutes table
  (no such text = 0). It is on the screen only, not in the CSV. The page does not show the packet size.
- Wait until the page says "Up to date." and every row shows "yes", then press **Download CSV**
  (`G8_ble_<dates>.csv`).
- ThingSpeak > channel 1 > **Data Import / Export** > Export recent data > CSV (`feeds.csv`). Older
  entries on the channel do no harm: anything outside the times of the page CSV is ignored.

## 2. The command (one line, in the repo folder; Windows: `py` instead of `python3`)

    python3 analysis/py/e6_check.py --page-csv G8_ble_20261207-20261207.csv --ts-csv feeds.csv --gap 14:20-14:30 --power-cycle 14:45 --first-seen 14:02:25 --tz Europe/London --damaged 0 --mtu 185 --out e6_out

Leave out what was not done or not noted (`--power-cycle`, `--first-seen`, `--mtu`); that cell becomes `n/a`.
It writes `e6_out/e6_results.md` (Table 4.a, a table per run, a "check these" list), `e6_results.json`
and `e6_tbm.txt` (one `TBM:key=value` line per `[TBM:...]` key of 4.3.6), and prints PASS/FAIL for F7 and F8.

## 3. How each row is computed

| Table 4.a row | In plain words |
|---|---|
| Minutes logged / expected | For each run and each power-on (boot id): expected = every whole minute from its first record to its last; logged = how many of those minutes the CSV has (a minute twice counts once). Summed over runs. **F7 passes if every run has at least 99 %.** |
| Minutes resent after reconnection | The minutes that started between the disconnect and reconnect times: how many of them are in the CSV. The page was not listening then, so they can only have come from the board's store. |
| Damaged lines; packet size | Typed in (`--damaged`, `--mtu`): a line that fails its checksum is counted by the page and never stored. |
| Delivered to ThingSpeak | Of the logged minutes, how many have an entry with the same minute (and sequence number) in the export. |
| Page CSV against ThingSpeak | For each delivered minute, fields 1 to 8 and the status text are compared with the CSV (numbers as numbers, so 5 = 5.000; panel current rounded to 0.1 mA as the page does). The count is the number of values that differ. |
| Minutes lost at power cycle | Minutes between the last record of the old boot id and the first of the new one. It includes the time the board was off. They are reported, not counted against F7. |
| First real record | The earliest minute of this test on ThingSpeak (simulated rows, `sim = 1` or `s=1`, are left out). Latency = `--first-seen` minus that minute. |
| Completeness window (h) | Expected minutes / 60. |

**F8 passes** if every logged minute is on ThingSpeak, none is there twice, and no value differs.
An entry on ThingSpeak that the CSV does not have is listed under "check these" (another gateway?).
Times are matched to the minute, so a gap noted from a watch can be one minute out at each end.

Tests: `python3 -m pytest -q analysis/tests/test_e6_check.py`.
