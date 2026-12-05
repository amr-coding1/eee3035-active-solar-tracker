"""
pytest for analysis/py/fill_run_sheets.py.

Run:  python3 -m pytest -q analysis/tests/test_fill_run_sheets.py

The tests write synthetic serial logs for one full pair of case A (runs 101
and 102, 13 lamp positions each, pos 0 backgrounds, W lines in the tracked
run) from the cosine model, run the tool on a copy of the real run sheets and
check the cells and the gains. Expected numbers are worked out here, not by
calling the code under test.

Cosine model (procedure section 2): fixed panel I = I0 cos(rho); tracked
panel I = I0 cos(rho - theta) with theta = rho limited to +-60 deg.
Predicted for case A: lamp gain +97 %, clear-day gain +66 %.
"""
import csv
import datetime as dt
import math
import os
import shutil
import subprocess
import sys

import openpyxl
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "py"))
import fill_run_sheets as frs  # noqa: E402

TOOL = os.path.join(HERE, "..", "py", "fill_run_sheets.py")
SHARED = os.environ.get("EPS_SHARED", "/home/claude/shared")
SHEETS = os.path.join(SHARED, "EPS_Bench_Run_Sheets_v2_3dec1648.xlsx")
REAL_LOGS = [os.path.join(SHARED, "lem_firmware_3dec1119", "logs", n) for n in
             ("device-monitor-261203-111601.log", "device-monitor-261203-112305.log")]

needs_sheets = pytest.mark.skipif(not os.path.exists(SHEETS),
                                  reason="run sheets workbook not found (set EPS_SHARED)")

I0 = 20.0          # mA at lamp 0 deg, panel facing the lamp
LEVEL = 91         # servo value that holds the panel level
ARDUINO = 301.204  # mW
MOTOR = 12.5       # mW  -> P_use = 313.704 mW


# ----------------------------------------------------------------------------
# helpers: sheet geometry and the synthetic log
# ----------------------------------------------------------------------------
def case_a_table():
    """[(pos, lamp angle, weight)] read from Pair A1 (columns A, C, F)."""
    ws = openpyxl.load_workbook(SHEETS)["Pair A1"]
    return [(ws[f"A{r}"].value, ws[f"C{r}"].value, ws[f"F{r}"].value)
            for r in range(20, 33)]


def model(rho, tracked):
    """Panel current of the cosine model, mA, rounded as the firmware prints."""
    theta = max(-60.0, min(60.0, rho)) if tracked else 0.0
    return round(I0 * max(0.0, math.cos(math.radians(rho - theta))), 3)


class LogWriter:
    """Builds a log exactly as PlatformIO's time + log2file filters write it."""

    def __init__(self, start="10:00:00"):
        h, m, s = (int(x) for x in start.split(":"))
        self.t = dt.datetime(2026, 12, 7, h, m, s)
        self.lines = []

    def add(self, text, dt_s=0.0):
        self.t += dt.timedelta(seconds=dt_s)
        self.lines.append(self.t.strftime("%H:%M:%S.") + f"{self.t.microsecond // 1000:03d}"
                          + " > " + text + "\r\n")

    def cmd(self, text, dt_s=1.0):
        self.add("# > " + text, dt_s)

    def s_line(self, run, pos, mode, servo, i_ma, n=100, dt_s=10.0, with_pos=True):
        p_mw = i_ma * i_ma * 15 / 1000.0
        pos_txt = f"pos {pos}, " if with_pos else ""
        self.add(f"S, run {run}, {pos_txt}t {100.0 + len(self.lines):.1f} s, {mode}, "
                 f"sun {servo}, servo {servo}, panel angle {servo - LEVEL}, "
                 f"panel {p_mw:.3f} mW (I {i_ma:.3f} mA), motor {MOTOR:.3f} mW, "
                 f"tracking 0.000 mW, arduino {ARDUINO:.3f} mW, n {n}", dt_s)

    def w_line(self, servo, dt_s):
        self.add(f"W, track, sun {servo}, servo {servo}, panel angle {servo - LEVEL}, "
                 f"panel 4.9 mW (I 18.0 mA), motor 0.0 mW, tracking 0.0 mW, "
                 f"arduino 301.2 mW", dt_s)

    def save(self, folder, name="device-monitor-261207-100000.log"):
        path = os.path.join(str(folder), name)
        with open(path, "w", newline="") as fh:
            fh.writelines(self.lines)
        return path


def fixed_run(log, run=101, bg=0.0, skip=(), scale=1.0):
    log.cmd("hold")
    log.cmd(f"run {run}")
    log.add(f"# run {run} started")
    log.cmd("pos 0")
    log.s_line(run, 0, "hold", LEVEL, bg)
    for pos, rho, _ in case_a_table():
        if pos in skip:
            continue
        log.cmd(f"pos {pos}", 5.0)
        log.s_line(run, pos, "hold", LEVEL, round(scale * model(rho, False) + bg, 3))
    log.cmd("end")


def tracked_run(log, run=102, bg=0.0, skip=(), scale=1.0, watch=True, moving_at=()):
    """Tracked run. After each 'pos n' the servo steps six times (one step per
    0.33 s W line), so the last servo change is 6 x 0.33 = 1.98 s after the
    echo: the expected settle time is 2.0 s. The S line comes 10 s after 'pos'."""
    log.cmd("watch fast")
    log.cmd("auto")
    log.cmd(f"run {run}")
    log.cmd("pos 0")
    log.s_line(run, 0, "auto", LEVEL, bg)
    servo = LEVEL
    for pos, rho, _ in case_a_table():
        if pos in skip:
            continue
        log.cmd(f"pos {pos}", 5.0)
        target = LEVEL + int(max(-60, min(60, rho)))
        left = 10.0
        if watch:
            for i in range(27):                        # 27 x 0.33 s = 8.91 s
                if i < 6:
                    servo += 1 if i < 5 else 0         # five 1-degree steps ...
                    if i == 5:
                        servo = target if target != servo else servo + 1  # ... then the jump
                elif pos in moving_at and i == 24:     # a late twitch, 2 s before S
                    servo += 1
                log.w_line(servo, 0.33)
                left -= 0.33
        else:
            servo = target
        log.s_line(run, pos, "track", servo, round(scale * model(rho, True) + bg, 3),
                   dt_s=left)
    log.cmd("end")
    log.cmd("watch off")


def full_pair(tmp_path, **kw):
    log = LogWriter()
    fixed_run(log, bg=kw.get("bg_fixed", 0.0), skip=kw.get("skip_fixed", ()))
    tracked_run(log, bg=kw.get("bg_tracked", 0.0), skip=kw.get("skip_tracked", ()),
                scale=kw.get("tracked_scale", 1.0), watch=kw.get("watch", True),
                moving_at=kw.get("moving_at", ()))
    return log


def run_tool(tmp_path, log_paths, sheets=SHEETS, **kw):
    out = os.path.join(str(tmp_path), "FILLED.xlsx")
    said = []
    res = frs.run(sheets, log_paths, out, echo=said.append, **kw)
    return res, openpyxl.load_workbook(out), "\n".join(said), out


def expected_gains(fix, trk, weights, bg, ref_index=6):
    """The sheet's formulas written out long-hand (all 13 rows filled)."""
    drift = (fix[ref_index] - bg) / (trk[ref_index] - bg)
    s_f = sum(fix) - len(fix) * bg
    s_t = (sum(trk) - len(trk) * bg) * drift
    w_f = sum(w * i for w, i in zip(weights, fix)) - sum(weights) * bg
    w_t = (sum(w * i for w, i in zip(weights, trk)) - sum(weights) * bg) * drift
    return s_t / s_f - 1, w_t / w_f - 1


# ----------------------------------------------------------------------------
# 1. the line parser
# ----------------------------------------------------------------------------
EXAMPLE = ("S, run 102, pos 4, t 312.5 s, track, sun 97, servo 96, panel angle 5, "
           "panel 4.876 mW (I 18.031 mA), motor 0.000 mW, tracking 0.000 mW, "
           "arduino 301.204 mW, n 100")


def parse_text(tmp_path, text, name="device-monitor-261204-141500.log"):
    path = os.path.join(str(tmp_path), name)
    with open(path, "w", newline="") as fh:
        fh.write(text)
    return frs.parse_logs([path])


def test_example_line_from_the_procedure(tmp_path):
    logs = parse_text(tmp_path, "14:20:07.123 > " + EXAMPLE + "\r\n")
    (s,) = logs.s_lines
    assert (s.run, s.pos, s.mode, s.n) == (102, 4, "track", 100)
    assert (s.t_s, s.sun, s.servo, s.fw_angle) == (312.5, 97, 96, 5)
    assert (s.panel_mW, s.panel_mA) == (4.876, 18.031)
    assert (s.motor_mW, s.tracking_mW, s.arduino_mW) == (0.0, 0.0, 301.204)
    assert s.clock == "14:20:07"
    assert s.when.date() == dt.date(2026, 12, 4)       # from the file name
    assert logs.file_dates["device-monitor-261204-141500.log"] == dt.date(2026, 12, 4)


def test_tolerant_parsing(tmp_path):
    text = "".join([
        # no time prefix, no pos, no (I .. mA), 1 decimal (3 Dec 11:19 firmware)
        "S, run 7, t 31.5 s, hold, sun 90, servo 91, panel angle 0, panel 4.0 mW, "
        "motor 0.0 mW, tracking 0.0 mW, arduino 300.1 mW, n 98\n",
        # extra spaces, other order, unknown fields, negative values, 2 decimals
        "09:01:02.5 >   S ,  n 100 ,arduino  298.75 mW,  pos  3 , run   8,auto, "
        "temp 23.5 C, vbus 0.27 V, panel angle -12, servo 79, sun 78, "
        "panel   -0.02 mW  ( I  -0.15 mA ), motor 1.25 mW, tracking 0.00 mW\r\n",
        # rubbish that must be ignored, not crash
        "09:01:03.000 > S, hello\n",
        "09:01:04.000 > Sensor Readings: 12 0 3947 20 \r\n",
        "\x00\xff garbage S, \n",
    ])
    logs = parse_text(tmp_path, text)
    a, b = logs.s_lines
    assert (a.run, a.pos, a.panel_mW, a.panel_mA, a.arduino_mW, a.n) == \
        (7, None, 4.0, None, 300.1, 98)
    assert a.when is None and a.clock == ""
    assert (b.run, b.pos, b.mode, b.n, b.fw_angle, b.servo) == (8, 3, "auto", 100, -12, 79)
    assert (b.panel_mW, b.panel_mA, b.motor_mW, b.arduino_mW) == (-0.02, -0.15, 1.25, 298.75)
    assert b.extra == {"temp": 23.5, "vbus": 0.27}
    assert len(logs.bad_lines) == 1                    # "S, hello": no run number


def test_pos_from_command_echo_when_s_line_has_none(tmp_path):
    log = LogWriter()
    log.cmd("run 101")
    log.s_line(101, None, "hold", LEVEL, 1.0, with_pos=False)   # before any 'pos'
    log.cmd("pos 0")
    log.s_line(101, None, "hold", LEVEL, 2.0, with_pos=False)
    log.cmd("pos 7")
    log.s_line(101, None, "hold", LEVEL, 20.0, with_pos=False)
    log.cmd("end")
    logs = frs.parse_logs([log.save(tmp_path)])
    assert [(s.pos, s.pos_from) for s in logs.s_lines] == \
        [(None, ""), (0, "echo"), (7, "echo")]


# ----------------------------------------------------------------------------
# 2. one full pair, ideal model, zero background
# ----------------------------------------------------------------------------
@needs_sheets
def test_full_pair_a1_cells_and_gains(tmp_path):
    log = full_pair(tmp_path)
    res, wb, said, out = run_tool(tmp_path, [log.save(tmp_path)],
                                  csv_path=os.path.join(str(tmp_path), "s.csv"))
    ws = wb["Pair A1"]
    table = case_a_table()
    for pos, rho, _ in table:
        r = 19 + pos
        assert ws[f"H{r}"].value == model(rho, False), f"H{r}"
        assert ws[f"M{r}"].value == model(rho, True), f"M{r}"
        assert ws[f"N{r}"].value == pytest.approx(MOTOR + ARDUINO), f"N{r}"
        assert isinstance(ws[f"G{r}"].value, dt.time) and isinstance(ws[f"I{r}"].value, dt.time)
        assert ws[f"J{r}"].value == 2.0, f"J{r} settle"
        assert ws[f"K{r}"].value is None                # true angle stays manual
        fw = int(max(-60, min(60, rho)))
        assert ws[f"O{r}"].value.endswith(f"fw angle {fw}")
    # spot values: lamp 0 deg (row 26) and the +-58 deg rows
    assert ws["H26"].value == 20.0 and ws["M26"].value == 20.0
    assert ws["H23"].value == pytest.approx(20 * math.cos(math.radians(58)), abs=1e-3)
    assert ws["M23"].value == 20.0
    # the first FIXED S line: hold 1 s, run 1 s, pos0 1 s, S 10 s, pos1 5 s, S 10 s
    assert ws["G20"].value == dt.time(10, 0, 28)
    assert ws["G20"].number_format == "h:mm:ss"
    # notes already on the sheet are kept, not replaced
    assert ws["O20"].value == "beyond stop; fw angle -60"
    assert ws["O26"].value == "fw angle 0"
    # header
    assert ws["B13"].value == 0.0
    assert "fixed run 101 = 0.000 mA" in ws["B13"].comment.text
    assert ws["B7"].value == dt.datetime(2026, 12, 7)
    assert ws["B8"].value is None and ws["B17"].value is None   # operator, load: manual
    # gains: the sheet's own prediction cells N35 / N36 hold the model values
    g = res["pairs"]["A1"]
    assert g["lamp_gain"] == pytest.approx(0.97, abs=0.005)
    assert g["clear_day_gain"] == pytest.approx(0.66, abs=0.005)
    assert g["lamp_gain"] == pytest.approx(ws["N35"].value, abs=2e-4)
    assert g["clear_day_gain"] == pytest.approx(ws["N36"].value, abs=2e-4)
    fix = [model(rho, False) for _, rho, _ in table]
    trk = [model(rho, True) for _, rho, _ in table]
    lamp, clear = expected_gains(fix, trk, [w for _, _, w in table], 0.0)
    assert g["lamp_gain"] == pytest.approx(lamp, abs=1e-12)
    assert g["clear_day_gain"] == pytest.approx(clear, abs=1e-12)
    assert "positions found 13/13" in said and "MISSING" not in said
    assert "LAMP GAIN      +97.1 %" in said and "CLEAR-DAY GAIN +65.7 %" in said
    assert res["orphan_runs"] == {}
    # only Pair A1 was touched
    assert wb["Pair A2"]["H20"].value is None and wb["Pair A2"]["B13"].value is None
    # CSV: 28 S lines (2 x (13 positions + background)), named columns
    with open(os.path.join(str(tmp_path), "s.csv"), newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 28
    assert list(rows[0])[:14] == ["file", "clock", "run", "pos", "mode", "sun", "servo",
                                  "fw_angle", "panel_mW", "panel_mA", "motor_mW",
                                  "tracking_mW", "arduino_mW", "n"]
    last = rows[-1]
    assert (last["run"], last["pos"], last["mode"], last["panel_mA"]) == \
        ("102", "13", "track", "17.321")               # 20 cos(90 - 60)


@needs_sheets
def test_formulas_and_formatting_are_preserved(tmp_path):
    log = full_pair(tmp_path)
    _, wb, _, _ = run_tool(tmp_path, [log.save(tmp_path)])
    src = openpyxl.load_workbook(SHEETS)
    n_formulas = changed = 0
    for ws0 in src.worksheets:
        ws1 = wb[ws0.title]
        assert [str(m) for m in ws0.merged_cells.ranges] == \
            [str(m) for m in ws1.merged_cells.ranges]
        for row in ws0.iter_rows():
            for c0 in row:
                c1 = ws1[c0.coordinate]
                assert c0.number_format == c1.number_format, c0.coordinate
                assert c0.fill.fgColor.rgb == c1.fill.fgColor.rgb, c0.coordinate
                if isinstance(c0.value, str) and c0.value.startswith("="):
                    n_formulas += 1
                    assert c1.value == c0.value, f"{ws0.title}!{c0.coordinate}"
                elif c0.value != c1.value:
                    changed += 1
                    assert ws0.title == "Pair A1"
                    assert frs.is_yellow(c0), f"{c0.coordinate} is not a yellow cell"
    assert n_formulas > 500
    # 13 x (G, H) + 13 x (I, J, M, N, O) + B13 + B7
    assert changed == 13 * 2 + 13 * 5 + 2
    assert wb["Pair A1"]["B16"].comment is not None    # the sheet's own note survives


@needs_sheets
def test_background_and_lamp_drift(tmp_path):
    """Background 1.5 mA (fixed run) and 1.7 mA (tracked run) -> B13 = 1.6;
    the lamp is 5 % brighter in the tracked run -> the drift factor removes it."""
    log = full_pair(tmp_path, bg_fixed=1.5, bg_tracked=1.7, tracked_scale=1.05)
    res, wb, said, _ = run_tool(tmp_path, [log.save(tmp_path)])
    ws = wb["Pair A1"]
    assert ws["B13"].value == pytest.approx(1.6)
    assert "fixed run 101 = 1.500 mA" in ws["B13"].comment.text
    assert "tracked run 102 = 1.700 mA" in ws["B13"].comment.text
    table = case_a_table()
    fix = [round(model(rho, False) + 1.5, 3) for _, rho, _ in table]
    trk = [round(1.05 * model(rho, True) + 1.7, 3) for _, rho, _ in table]
    lamp, clear = expected_gains(fix, trk, [w for _, _, w in table], 1.6)
    g = res["pairs"]["A1"]
    assert g["iref_fixed"] == pytest.approx(21.5 - 1.6)
    assert g["iref_tracked"] == pytest.approx(22.7 - 1.6)
    assert g["drift"] == pytest.approx(19.9 / 21.1)
    assert g["lamp_gain"] == pytest.approx(lamp, abs=1e-12)
    assert g["clear_day_gain"] == pytest.approx(clear, abs=1e-12)
    assert g["lamp_gain"] == pytest.approx(0.97, abs=0.03)   # drift mostly removed


# ----------------------------------------------------------------------------
# 3. duplicates, --force, missing positions, unknown runs, flags
# ----------------------------------------------------------------------------
@needs_sheets
def test_duplicates_use_the_last_s_line(tmp_path):
    log = LogWriter()
    log.cmd("run 101")
    log.cmd("pos 4")
    log.s_line(101, 4, "hold", LEVEL, 9.0)             # lamp not yet on the mark
    log.s_line(101, 4, "hold", LEVEL, 10.4)
    log.s_line(101, 4, "hold", LEVEL, 10.598)          # the one to keep
    log.cmd("pos 7")
    log.s_line(101, 7, "hold", LEVEL, 20.0)
    log.cmd("end")
    path = log.save(tmp_path)
    res, wb, said, _ = run_tool(tmp_path, [path])
    assert wb["Pair A1"]["H23"].value == 10.598
    assert wb["Pair A1"]["G23"].value == dt.time(10, 0, 32)
    assert "3 S lines, spread 1.598 mA, used the last" in said
    assert "4*" in said                                # marked in the found list
    assert any("pos 4" in f and "differ by 1.598 mA" in f for f in res["flags"])
    # --pick first takes the first one instead
    _, wb1, _, _ = run_tool(tmp_path, [path], pick="first")
    assert wb1["Pair A1"]["H23"].value == 9.0


@needs_sheets
def test_force_and_no_overwrite(tmp_path):
    typed = os.path.join(str(tmp_path), "typed.xlsx")
    wb0 = openpyxl.load_workbook(SHEETS)
    ws0 = wb0["Pair A1"]
    ws0["H23"] = 99.9                                  # typed by hand earlier
    ws0["B13"] = 0.4
    ws0["B7"] = dt.datetime(2026, 12, 4)
    ws0["K23"] = -57.5                                 # inclinometer reading
    wb0.save(typed)
    log = full_pair(tmp_path).save(tmp_path)

    res, wb, said, _ = run_tool(tmp_path, [log], sheets=typed)
    ws = wb["Pair A1"]
    assert ws["H23"].value == 99.9 and ws["B13"].value == 0.4
    assert ws["B7"].value == dt.datetime(2026, 12, 4)
    assert ws["K23"].value == -57.5
    assert ws["H24"].value == model(-42.7, False)      # empty cells still filled
    assert any(f.startswith("H23: already holds 99.9, kept") for f in res["flags"])
    assert "kept as typed 2" in said
    # the Python gains use what is really in the sheet (99.9 and bg 0.4)
    assert res["pairs"]["A1"]["background"] == 0.4

    res, wb, said, _ = run_tool(tmp_path, [log], sheets=typed, force=True)
    ws = wb["Pair A1"]
    assert ws["H23"].value == model(-58, False) and ws["B13"].value == 0.0
    assert ws["B7"].value == dt.datetime(2026, 12, 4)  # the date is never replaced
    assert ws["K23"].value == -57.5                    # K is never written
    assert "overwritten (--force) 2" in said


@needs_sheets
def test_running_twice_changes_nothing(tmp_path):
    log = full_pair(tmp_path).save(tmp_path)
    _, _, _, out1 = run_tool(tmp_path, [log])
    again = os.path.join(str(tmp_path), "again.xlsx")
    said = []
    res = frs.run(out1, [log], again, echo=said.append)
    assert res["written"] == 0 and not any("already holds" in f for f in res["flags"])
    assert openpyxl.load_workbook(again)["Pair A1"]["O20"].value == "beyond stop; fw angle -60"


@needs_sheets
def test_missing_positions(tmp_path):
    log = full_pair(tmp_path, skip_tracked=(5, 12))
    res, wb, said, _ = run_tool(tmp_path, [log.save(tmp_path)])
    ws = wb["Pair A1"]
    assert ws["M24"].value is None and ws["I24"].value is None and ws["M31"].value is None
    assert ws["H24"].value is not None                 # the fixed run has it
    assert "positions MISSING: 5 12" in said
    assert "positions found 11/13" in said and "positions found 13/13" in said
    assert any("gains are NOT final" in f for f in res["flags"])
    assert res["pairs"]["A1"]["n_tracked"] == 11


@needs_sheets
def test_only_the_fixed_run_done(tmp_path):
    log = LogWriter()
    fixed_run(log)
    res, wb, said, _ = run_tool(tmp_path, [log.save(tmp_path)])
    assert wb["Pair A1"]["H26"].value == 20.0 and wb["Pair A1"]["M26"].value is None
    assert res["pairs"]["A1"]["lamp_gain"] is None
    assert "TRACKED run 102: background (pos 0) NOT in the logs" in said
    assert "LAMP GAIN      (blank)" in said


@needs_sheets
def test_run_with_no_matching_sheet_and_pairs_option(tmp_path):
    log = full_pair(tmp_path)
    log.cmd("run 999")
    log.cmd("pos 1")
    log.s_line(999, 1, "hold", LEVEL, 5.0)
    log.cmd("end")
    log.cmd("run 103")                                 # belongs to Pair A2
    log.cmd("pos 7")
    log.s_line(103, 7, "hold", LEVEL, 19.0)
    log.cmd("end")
    path = log.save(tmp_path)
    res, wb, said, _ = run_tool(tmp_path, [path], pairs=["A1"])
    assert res["orphan_runs"] == {999: 1}
    assert "run 999: 1 S lines match NO pair sheet" in said
    assert "run 103: 1 S lines belong to Pair A2, left out by --pairs" in said
    assert wb["Pair A2"]["H26"].value is None
    res, wb, _, _ = run_tool(tmp_path, [path])         # all pairs
    assert wb["Pair A2"]["H26"].value == 19.0 and set(res["pairs"]) == {"A1", "A2"}
    with pytest.raises(ValueError):
        run_tool(tmp_path, [path], pairs=["Z9"])


@needs_sheets
def test_flags_short_window_and_servo_still_moving(tmp_path):
    log = LogWriter()
    log.cmd("run 101")
    log.cmd("pos 7")
    log.s_line(101, 7, "hold", LEVEL, 20.0, n=31)      # not a full window
    log.cmd("end")
    log.cmd("auto")
    log.cmd("run 102")

    def watch(servo, seconds):                         # W lines every 0.5 s
        for _ in range(int(seconds * 2)):
            log.w_line(servo, 0.5)

    # pos 8: servo turns for 2 s, then the tester types 'pos 8' AGAIN to restart
    # the window, and waits for one S line: clean reading, settle from 1st echo
    log.cmd("pos 8")
    for servo in (95, 100, 105, 114):
        log.w_line(servo, 0.5)
    log.cmd("pos 8", 0.5)                              # 2.5 s after the first echo
    watch(114, 9.5)
    log.s_line(102, 8, "track", 114, 20.0, dt_s=0.5)
    # pos 9: servo turns for 1.5 s, S line after 10 s (includes the turning),
    # tester waits for a second S line, but the servo twitches 2 s before it
    log.cmd("pos 9")
    for servo in (120, 127, 134):
        log.w_line(servo, 0.5)
    watch(134, 8.0)
    log.s_line(102, 9, "track", 134, 19.0, dt_s=0.5)   # 10 s after the echo
    watch(134, 8.0)
    log.w_line(135, 0.5)                               # twitch, 18.5 s after echo
    watch(135, 1.0)
    log.s_line(102, 9, "track", 135, 20.0, dt_s=0.5)   # 20 s after the echo
    # pos 10: the literal procedure: one S line straight after 'pos'
    log.cmd("pos 10")
    for servo in (140, 145, 149):
        log.w_line(servo, 0.5)
    watch(149, 8.0)
    log.s_line(102, 10, "track", 149, 20.0, dt_s=0.5)
    log.cmd("end")
    res, wb, said, _ = run_tool(tmp_path, [log.save(tmp_path)])
    ws, flags = wb["Pair A1"], res["flags"]
    assert any("FIXED run 101 pos 7: only n = 31 samples" in f for f in flags)
    moving = sorted(f for f in flags if "servo changed" in f)
    assert len(moving) == 2
    assert "TRACKED run 102 pos 10: servo changed 3x" in moving[0]
    assert "TRACKED run 102 pos 9: servo changed 1x inside the 10 s window" in moving[1]
    assert "(last change 1.5 s before it)" in moving[1]
    assert ws["J27"].value == 2.0                      # pos 8: 4 steps x 0.5 s
    assert ws["J28"].value == 18.5                     # pos 9: the twitch
    assert ws["J29"].value == 1.5                      # pos 10
    assert ws["M28"].value == 20.0                     # the last S line of pos 9


@needs_sheets
def test_no_w_lines_leaves_settle_blank(tmp_path):
    log = full_pair(tmp_path, watch=False)
    res, wb, _, _ = run_tool(tmp_path, [log.save(tmp_path)])
    ws = wb["Pair A1"]
    assert all(ws[f"J{r}"].value is None for r in range(20, 33))
    assert ws["M26"].value == 20.0 and ws["N26"].value == pytest.approx(MOTOR + ARDUINO)
    assert not any("servo changed" in f for f in res["flags"])


@needs_sheets
def test_out_must_be_a_new_file(tmp_path):
    copy = os.path.join(str(tmp_path), "copy.xlsx")
    shutil.copy(SHEETS, copy)
    with pytest.raises(ValueError):
        frs.run(copy, [], copy, echo=lambda *_: None)


# ----------------------------------------------------------------------------
# 4. the two real logs of 3 Dec (raw format, before S lines existed)
# ----------------------------------------------------------------------------
@needs_sheets
@pytest.mark.skipif(not all(os.path.exists(p) for p in REAL_LOGS),
                    reason="real 3 Dec logs not found")
def test_real_raw_logs_give_zero_s_lines(tmp_path):
    logs = frs.parse_logs(REAL_LOGS)
    assert len(logs.s_lines) == 0 and len(logs.w_lines) == 0
    assert logs.file_counts["device-monitor-261203-111601.log"][0] == 3930
    assert logs.file_dates["device-monitor-261203-112305.log"] == dt.date(2026, 12, 3)
    # through the command line, with the pattern left for the tool to expand
    out = os.path.join(str(tmp_path), "out.xlsx")
    csv_path = os.path.join(str(tmp_path), "s.csv")
    p = subprocess.run(
        [sys.executable, TOOL, "--sheets", SHEETS, "--logs",
         os.path.join(os.path.dirname(REAL_LOGS[0]), "*.log"),
         "--out", out, "--csv", csv_path],
        capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    assert "0 S lines" in p.stdout and "FLAG" not in p.stdout
    assert openpyxl.load_workbook(out)["Pair A1"]["H20"].value is None
    with open(csv_path) as fh:
        assert len(fh.readlines()) == 1                # header only


def test_command_line_errors(tmp_path):
    p = subprocess.run([sys.executable, TOOL, "--sheets", "nope.xlsx", "--logs",
                        os.path.join(str(tmp_path), "*.log"), "--out", "x.xlsx"],
                       capture_output=True, text=True, timeout=60)
    assert p.returncode == 2 and "no log files found" in p.stdout


# ----------------------------------------------------------------------------
# 5. LibreOffice recalculates the filled workbook: the sheet's own M35 / M36
#    must equal the Python values
# ----------------------------------------------------------------------------
SOFFICE = shutil.which("soffice") or shutil.which("libreoffice")


def recalculated(path, tmp_path):
    """Open + re-save with headless LibreOffice so every formula gets a value."""
    outdir = os.path.join(str(tmp_path), "recalc")
    profile = os.path.join(str(tmp_path), "lo_profile")
    subprocess.run([SOFFICE, f"-env:UserInstallation=file://{profile}", "--headless",
                    "--convert-to", "xlsx", "--outdir", outdir, path],
                   check=True, capture_output=True, timeout=180)
    return openpyxl.load_workbook(os.path.join(outdir, os.path.basename(path)),
                                  data_only=True)


@needs_sheets
@pytest.mark.skipif(SOFFICE is None, reason="LibreOffice (soffice) not installed")
@pytest.mark.parametrize("kw", [
    {},                                                           # ideal model
    {"bg_fixed": 1.5, "bg_tracked": 1.7, "tracked_scale": 1.05},  # background + drift
    {"skip_tracked": (5, 12), "bg_fixed": 0.8, "bg_tracked": 0.8},  # holes in the table
], ids=["ideal", "background+drift", "missing"])
def test_libreoffice_agrees_with_python(tmp_path, kw):
    log = full_pair(tmp_path, **kw)
    res, _, _, out = run_tool(tmp_path, [log.save(tmp_path)])
    g = res["pairs"]["A1"]
    ws = recalculated(out, tmp_path)["Pair A1"]
    assert ws["M35"].value == pytest.approx(g["lamp_gain"], rel=1e-9)
    assert ws["M36"].value == pytest.approx(g["clear_day_gain"], rel=1e-9)
    assert ws["H33"].value == pytest.approx(g["sum_fixed"], rel=1e-9)
    assert ws["M33"].value == pytest.approx(g["sum_tracked"], rel=1e-9)
    assert ws["H34"].value == pytest.approx(g["wsum_fixed"], rel=1e-9)
    assert ws["M34"].value == pytest.approx(g["wsum_tracked"], rel=1e-9)
    assert ws["B14"].value == pytest.approx(g["iref_fixed"], rel=1e-9)
    assert ws["B15"].value == pytest.approx(g["iref_tracked"], rel=1e-9)
    assert ws["N33"].value == pytest.approx(MOTOR + ARDUINO)      # mean P_use
    assert ws["J38"].value == 2.0                                 # max settle
    # the summary sheet picks the pair up
    summary = recalculated(out, tmp_path)["Bench Run Summary"]
    assert summary["D5"].value == pytest.approx(g["lamp_gain"], rel=1e-9)
