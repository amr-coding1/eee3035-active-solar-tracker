# Run sheets from the serial logs (no typing of numbers)

`analysis/py/fill_run_sheets.py` reads the board's log files and fills the yellow cells of
`EPS_Bench_Run_Sheets.xlsx` (Pair A1 … D4). It writes a **new** workbook; the original is not changed.

## 1. On the bench

- PlatformIO Serial Monitor open, then `quiet`. Every session is saved by itself to
  `<project folder>/logs/device-monitor-YYMMDD-HHMMSS.log` (the project folder is the one with
  `platformio.ini`; the monitor's first line, `--- Logging an output to …`, gives the full path).
- FIXED run: `hold` → `run 101` → lamp off, `pos 0` → lamp to mark 1, `pos 1` → wait for an `S,` line → … → `end`.
- TRACKED run: `watch fast` → `auto` → `run 102` → `pos 0` → for each mark: `pos n`, **wait until the
  servo has stopped, type `pos n` again**, wait for one `S,` line → `end`. (Or simply wait for a second
  `S,` line.) The first `S,` line after a move includes the panel turning; the tool flags it.
- Use the run numbers printed on the pair sheet (B4, B5). A wrong run number is reported, not lost.
- By hand on the sheet: **operator (B8), load resistor (B17), true panel angle from the inclinometer
  (column K, tracked run), orientation/notes**. Check the date (B7).

## 2. Run the tool

Once: `pip install openpyxl` (Windows: `py -m pip install openpyxl`).

Mac / Linux (Terminal, in the repo folder):

    python3 analysis/py/fill_run_sheets.py --sheets EPS_Bench_Run_Sheets.xlsx --logs "logs/*.log" --out EPS_Bench_Run_Sheets_FILLED.xlsx --csv all_S_lines.csv

Windows (PowerShell or cmd, in the repo folder; one line):

    py analysis\py\fill_run_sheets.py --sheets EPS_Bench_Run_Sheets.xlsx --logs "C:\Users\YOU\Downloads\Sun-Tracking-Solar-Panel-main\Sun-Tracking-Solar-Panel\logs\*.log" --out EPS_Bench_Run_Sheets_FILLED.xlsx --csv all_S_lines.csv

`--logs` takes files, a folder, or a `*.log` pattern. Close the workbook in Excel first.
Options: `--pairs A1,A2` (only these sheets) · `--force` (replace yellow cells that already hold a
value; without it they are kept and listed) · `--pick first` (use the first `S,` line of a position
instead of the last).

## 3. What gets filled

| Cell | From | 
|---|---|
| G, I (clock time) | clock time of the `S,` line used |
| H, M (panel current, mA) | `I … mA` of the last `S,` line with that run and pos |
| J (settle, s) | `W,` lines: last servo change after the first `# > pos n`, minus the time of that echo. Blank without `watch` |
| N (P_use, mW) | motor + arduino of the same `S,` line |
| O (note) | adds `fw angle n` (the firmware's servo − level; **not** the true angle) |
| B13 (background) | mean of the two runs' `pos 0` currents; both values in the cell's note |
| B7 (date) | from the log file name, only if empty |

Never touched: formulas, non-yellow cells, column K, B8, B17. Running it again on the filled file changes nothing.

## 4. Read the report it prints

Per pair: positions found / missing, positions with more than one `S,` line (and their spread in mA),
backgrounds, I_ref and drift factor, and **lamp gain and clear-day gain** computed with the sheet's own
formulas (they match M35/M36 in Excel for case A; checked against LibreOffice in the tests).
`FLAG:` lines need a look: run number on no sheet · fewer than 50 samples (not a full 10 s window) ·
servo still moving inside the window · repeat `S,` lines that differ by more than 5 % · missing positions
(gains are then not final). `all_S_lines.csv` holds every `S,` line for graphs.

## 5. Known caveats

- **×4 current mirror (4 Dec, CO):** the panel INA219 now reads about 4 × the panel's own current.
  The gain is a ratio, so it is **unaffected**; but B16 "light level (fraction of 1 Sun)" over-reads
  about 4× (divide by the measured mirror ratio before quoting it), and the panel `mW` in the log is
  meaningless (bus voltage ≈ 0 V). Background and I_ref are in the same ×4 units, so they stay consistent.
- "Last `S,` line" can be the wrong one if the lamp was already being moved to the next mark when it
  printed. Type `pos n+1` soon after moving, and check any position flagged for spread.
- Motor channel (0x42) read 0 on 3 Dec (servo supply not through it): P_use is then the Nano alone.
- The `W,` format was not published; the tool reads any `W, …, servo N, …` line. If settle stays blank
  with `watch fast` on, send one `W,` line to AM.

Tests: `python3 -m pytest -q analysis/tests/test_fill_run_sheets.py` (needs the v2 run sheets; set
`EPS_SHARED` to the folder that holds `EPS_Bench_Run_Sheets_v2_3dec1648.xlsx`).
