#!/usr/bin/env python3
"""
fill_run_sheets.py - fill the bench run sheets from the PlatformIO serial logs.

Group 8 (Active Solar Tracker), bench tests E1/E2/E5. The board prints one
"S," summary line every 10 s while a run is open. This tool reads those lines
out of the log files and types them into the yellow cells of the pair sheets
(Pair A1 ... D4), so nobody copies numbers by hand.

    python3 fill_run_sheets.py --sheets EPS_Bench_Run_Sheets.xlsx \
        --logs logs/*.log --out EPS_Bench_Run_Sheets_FILLED.xlsx \
        [--csv all_S_lines.csv] [--pairs A1,A2] [--force] [--pick last|first]

What it does, in order:
  1. PARSE    every log line: "S," summaries, "W," watch lines and the
              "# > command" echoes (run / pos / end / hold / auto / track).
  2. MATCH    each pair sheet's run numbers (B4 fixed, B5 tracked) and position
              numbers (column A) to the S lines with the same run and pos.
  3. FILL     the yellow input cells only, never a formula, never a cell that
              already holds something (unless --force). Saves to a NEW file.
  4. REPORT   what was found / missing / doubtful, and the lamp gain and
              clear-day gain worked out in Python with the sheet's own formulas.

Needs Python 3.8+ and openpyxl (pip install openpyxl). Nothing else.
"""
import argparse
import csv
import datetime as dt
import glob
import os
import re
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import openpyxl
from openpyxl.comments import Comment

# ----------------------------------------------------------------------------
# Layout of a pair sheet (EPS_Bench_Run_Sheets v2, 3 Dec 16:48)
# ----------------------------------------------------------------------------
CELL_FIXED_RUN = "B4"      # run number typed on the board for the FIXED run
CELL_TRACKED_RUN = "B5"    # run number for the TRACKED run
CELL_DATE = "B7"
CELL_BACKGROUND = "B13"    # background current (pos 0, lamp off), mA
CELL_IREF_FIXED = "B14"    # formula: =IF(N(H26)=0,"",H26-N($B$13))
FIRST_TABLE_ROW = 20       # first position row; column A holds the pos number
COL_POS, COL_LAMP, COL_WEIGHT = "A", "C", "F"
COL_FIX_CLOCK, COL_FIX_I = "G", "H"
COL_TRK_CLOCK, COL_TRK_SETTLE, COL_TRK_I, COL_TRK_PUSE = "I", "J", "M", "N"
COL_NOTE = "O"
YELLOW = "FFF2CC"          # fill colour of the "type in" cells

WINDOW_S = 10.0            # the firmware averages over 10 s per S line
FULL_WINDOW_N = 50         # fewer samples than this = not a full window
SPREAD_WARN = 0.05         # warn when repeat S lines differ by more than 5 %

# ----------------------------------------------------------------------------
# 1. PARSING THE LOGS
# ----------------------------------------------------------------------------
# PlatformIO's "time" filter puts "HH:MM:SS.mmm > " in front of every line.
RE_PREFIX = re.compile(r"^\s*(\d{1,2}):(\d{2}):(\d{2})(?:[.,](\d+))?\s*>\s?")
# The log2file filter names the file device-monitor-YYMMDD-HHMMSS.log
RE_LOGNAME = re.compile(r"(\d{2})(\d{2})(\d{2})-(\d{2})(\d{2})(\d{2})")
RE_ECHO = re.compile(r"^#\s*>\s*(.*)$")            # "# > pos 4"
RE_DATA = re.compile(r"^([SsWw])\s*,")              # start of an S or W line
NUM = r"[-+]?\d+(?:\.\d+)?"
# One comma-separated field of an S/W line: "words number [unit]"
RE_FIELD = re.compile(r"^([A-Za-z_ ]*?)\s*(" + NUM + r")\s*([A-Za-z%]*)")
# A current written anywhere in a field: "(I 18.031 mA)"
RE_CURRENT = re.compile(r"\bI\s*=?\s*(" + NUM + r")\s*mA", re.IGNORECASE)
MODES = ("hold", "auto", "track", "stop")


@dataclass
class Reading:
    """One S line (10 s mean) or one W line (single reading)."""
    kind: str                       # "S" or "W"
    file: str
    line_no: int
    when: Optional[dt.datetime]     # clock time from the prefix (None if absent)
    run: Optional[int] = None
    pos: Optional[int] = None
    pos_from: str = ""              # "S line" or "echo" (older firmware)
    t_s: Optional[float] = None     # board time since start-up
    mode: str = ""
    sun: Optional[float] = None
    servo: Optional[float] = None
    fw_angle: Optional[float] = None
    panel_mW: Optional[float] = None
    panel_mA: Optional[float] = None
    motor_mW: Optional[float] = None
    tracking_mW: Optional[float] = None
    arduino_mW: Optional[float] = None
    n: Optional[int] = None
    extra: Dict[str, float] = field(default_factory=dict)   # unknown fields

    @property
    def clock(self) -> str:
        return self.when.strftime("%H:%M:%S") if self.when else ""


@dataclass
class PosEcho:
    """A '# > pos n' echo: the moment the tester said the lamp was on mark n."""
    file: str
    when: Optional[dt.datetime]
    run: Optional[int]
    pos: int


@dataclass
class ParsedLogs:
    s_lines: List[Reading] = field(default_factory=list)
    w_lines: List[Reading] = field(default_factory=list)
    pos_echoes: List[PosEcho] = field(default_factory=list)
    file_dates: Dict[str, Optional[dt.date]] = field(default_factory=dict)
    file_counts: Dict[str, Tuple[int, int, int]] = field(default_factory=dict)
    bad_lines: List[str] = field(default_factory=list)


def date_from_log_name(path: str) -> Optional[dt.datetime]:
    """device-monitor-261203-111601.log -> 3 Dec 2026 11:16:01 (None if no match)."""
    m = RE_LOGNAME.search(os.path.basename(path))
    if not m:
        return None
    yy, mo, dd, hh, mi, ss = (int(x) for x in m.groups())
    try:
        return dt.datetime(2000 + yy, mo, dd, hh, mi, ss)
    except ValueError:
        return None


def _as_int(x: float) -> int:
    return int(round(x))


def parse_fields(body: str, kind: str, file: str, line_no: int,
                 when: Optional[dt.datetime]) -> Reading:
    """Turn the text after 'S,' or 'W,' into a Reading.

    The line is split at the commas and each piece is read on its own as
    "name number unit". That makes the parser indifferent to the order of the
    fields, to extra spaces, to a missing field and to fields it does not know
    (they are kept in .extra). Example pieces:
        "run 102"   "t 312.5 s"   "track"   "panel angle 5"
        "panel 4.876 mW (I 18.031 mA)"   "n 100"
    """
    r = Reading(kind=kind, file=file, line_no=line_no, when=when)
    for piece in body.split(","):
        piece = piece.strip()
        if not piece:
            continue
        if piece.lower() in MODES:                      # bare word = the mode
            r.mode = piece.lower()
            continue
        cur = RE_CURRENT.search(piece)                  # "(I 18.031 mA)"
        m = RE_FIELD.match(piece)
        if not m:
            continue                                    # text we cannot read
        name = " ".join(m.group(1).lower().split())     # tidy the spaces
        value = float(m.group(2))
        unit = m.group(3).lower()
        if name == "run":
            r.run = _as_int(value)
        elif name == "pos":
            r.pos, r.pos_from = _as_int(value), "S line"
        elif name == "t":
            r.t_s = value
        elif name in ("sun", "sun angle", "sun_angle"):
            r.sun = value
        elif name == "servo":
            r.servo = value
        elif name in ("panel angle", "angle"):
            r.fw_angle = value
        elif name == "n":
            r.n = _as_int(value)
        elif name in ("panel", "panel i", "panel current", "i"):
            if unit == "ma":                            # "panel current 18.0 mA"
                r.panel_mA = value
            else:
                r.panel_mW = value
            # "panel 4.876 mW (I 18.031 mA)": the current is in the brackets
            if cur and not (unit == "ma" and cur.start() == 0):
                r.panel_mA = float(cur.group(1))
        elif name == "motor":
            r.motor_mW = value
        elif name in ("tracking", "tracking system"):
            r.tracking_mW = value
        elif name == "arduino":
            r.arduino_mW = value
        else:
            r.extra[name or "?"] = value
    return r


def parse_log(path: str, out: ParsedLogs) -> None:
    """Read one log file and add what it holds to `out`."""
    name = os.path.basename(path)
    start = date_from_log_name(path)
    out.file_dates[name] = start.date() if start else None
    day = start.date() if start else dt.date(1900, 1, 1)   # dummy date if unknown
    last_clock = None
    run: Optional[int] = None      # run opened by the last "# > run n"
    pos: Optional[int] = None      # position set by the last "# > pos n"
    n_s = n_w = n_lines = 0

    # errors="replace": a serial glitch must not stop the tool
    with open(path, "r", encoding="utf-8", errors="replace", newline="\n") as fh:
        for line_no, raw in enumerate(fh, start=1):
            n_lines += 1
            text = raw.replace("\r", "").replace("\x00", "").rstrip("\n")
            when = None
            m = RE_PREFIX.match(text)
            if m:
                hh, mi, ss = int(m.group(1)), int(m.group(2)), int(m.group(3))
                micro = int((m.group(4) or "0")[:6].ljust(6, "0"))
                if hh < 24 and mi < 60 and ss < 60:
                    clock = dt.time(hh, mi, ss, micro)
                    # past midnight the clock jumps back: move on one day
                    if last_clock and clock < last_clock and \
                            (dt.datetime.combine(day, last_clock)
                             - dt.datetime.combine(day, clock)).total_seconds() > 12 * 3600:
                        day += dt.timedelta(days=1)
                    last_clock = clock
                    when = dt.datetime.combine(day, clock)
                text = text[m.end():]
            text = text.strip()

            echo = RE_ECHO.match(text)
            if echo:                                    # "# > run 102" etc.
                words = echo.group(1).strip().lower().split()
                if len(words) == 2 and words[0] in ("run", "pos") \
                        and re.fullmatch(r"\d+", words[1]):
                    if words[0] == "run":
                        run, pos = int(words[1]), None
                    else:
                        pos = int(words[1])
                        out.pos_echoes.append(PosEcho(name, when, run, pos))
                elif words == ["end"]:
                    run, pos = None, None
                continue

            data = RE_DATA.match(text)                  # "S, ..." or "W, ..."
            if not data:
                continue                                # raw line, banner, ...
            head = data.group(1).upper()
            try:
                r = parse_fields(text[data.end():], head, name, line_no, when)
            except Exception as exc:                    # never crash on a bad line
                out.bad_lines.append(f"{name}:{line_no}: {exc}")
                continue
            if head == "S":
                if r.run is None:                       # not a usable S line
                    out.bad_lines.append(f"{name}:{line_no}: S line without a run number")
                    continue
                # Older firmware printed no "pos": use the last "# > pos n" echo
                if r.pos is None and pos is not None and r.run == run:
                    r.pos, r.pos_from = pos, "echo"
                out.s_lines.append(r)
                n_s += 1
            else:
                if r.run is None:
                    r.run = run
                out.w_lines.append(r)
                n_w += 1
    out.file_counts[name] = (n_lines, n_s, n_w)


def parse_logs(paths: List[str]) -> ParsedLogs:
    """Parse several logs, oldest first (so 'the last S line' means the newest)."""
    out = ParsedLogs()

    def key(p):
        return (date_from_log_name(p) or dt.datetime.max, os.path.basename(p))
    for p in sorted(paths, key=key):
        parse_log(p, out)
    return out


def expand_log_args(patterns: List[str]) -> List[str]:
    """Windows cmd does not expand logs/*.log, so do it here. Folders work too."""
    paths: List[str] = []
    for pat in patterns:
        if os.path.isdir(pat):
            hits = sorted(glob.glob(os.path.join(pat, "*.log")))
        else:
            hits = sorted(glob.glob(pat)) or ([pat] if os.path.exists(pat) else [])
        if not hits:
            print(f"WARNING: no log file matches {pat!r}")
        for h in hits:
            if h not in paths:
                paths.append(h)
    return paths


# ----------------------------------------------------------------------------
# Settle time from the W lines (tracked runs)
# ----------------------------------------------------------------------------
def servo_changes(logs: ParsedLogs, file: str, t_from: dt.datetime,
                  t_to: dt.datetime) -> Optional[List[dt.datetime]]:
    """Times in [t_from, t_to] at which the servo value in the W lines changed.

    Returns None when there is no W line with a servo value in that span
    (watch was off). The last W line before t_from is the starting value."""
    before = None
    inside: List[Reading] = []
    for w in logs.w_lines:
        if w.file != file or w.when is None or w.servo is None:
            continue
        if w.when < t_from:
            before = w
        elif w.when <= t_to:
            inside.append(w)
    if not inside:
        return None
    changes = []
    prev = before.servo if before else inside[0].servo
    for w in inside:
        if w.servo != prev:
            changes.append(w.when)
        prev = w.servo
    return changes


def position_start(logs: ParsedLogs, s: Reading) -> Optional[dt.datetime]:
    """Clock time of the '# > pos n' echo that started the position of S line s.

    If the tester typed the same pos twice in a row (to restart the 10 s
    window), the FIRST of those echoes is the start."""
    if s.when is None:
        return None
    start = None
    for e in reversed(logs.pos_echoes):
        if e.file != s.file or e.when is None or e.when > s.when:
            continue
        if e.run == s.run and e.pos == s.pos:
            start = e.when          # keep walking back through repeats
        else:
            break                   # an echo for another position: stop
    return start


# ----------------------------------------------------------------------------
# 2 + 3. MATCHING AND FILLING ONE PAIR SHEET
# ----------------------------------------------------------------------------
def is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def is_empty(v) -> bool:
    return v is None or (isinstance(v, str) and v.strip() == "")


def is_formula(v) -> bool:
    return isinstance(v, str) and v.startswith("=")


def is_yellow(cell) -> bool:
    f = cell.fill
    rgb = f.fgColor.rgb if (f is not None and f.fill_type) else None
    return isinstance(rgb, str) and rgb.upper().endswith(YELLOW)


def fmt(x, nd=3) -> str:
    return "-" if x is None else f"{x:.{nd}f}"


def pct(x) -> str:
    return "(blank)" if x is None else f"{x * 100:+.1f} %"


class PairFiller:
    """Fills one pair sheet and collects the lines of its report."""

    def __init__(self, ws, logs: ParsedLogs, force: bool, pick: str):
        self.ws, self.logs, self.force, self.pick = ws, logs, force, pick
        self.report: List[str] = []
        self.flags: List[str] = []
        self.written = self.kept = self.overwritten = 0
        self.fixed_run = ws[CELL_FIXED_RUN].value
        self.tracked_run = ws[CELL_TRACKED_RUN].value
        # table rows: from row 20 down while column A holds a whole number
        self.rows: Dict[int, int] = {}                 # pos number -> sheet row
        row = FIRST_TABLE_ROW
        while is_number(ws[f"{COL_POS}{row}"].value):
            self.rows[int(ws[f"{COL_POS}{row}"].value)] = row
            row += 1
        self.first_row, self.last_row = FIRST_TABLE_ROW, row - 1
        self.ref_row = self._find_ref_row()

    def _find_ref_row(self) -> Optional[int]:
        """Row of the lamp-0 deg position (drift reference). The sheet's own
        B14 formula names it (H26 in case A); fall back to lamp angle = 0."""
        m = re.search(r"H(\d+)", str(self.ws[CELL_IREF_FIXED].value or ""))
        if m and self.first_row <= int(m.group(1)) <= self.last_row:
            return int(m.group(1))
        for row in self.rows.values():
            if self.ws[f"{COL_LAMP}{row}"].value == 0:
                return row
        return None

    # -- writing one cell, with the three safety rules ------------------------
    def put(self, ref: str, value) -> bool:
        cell = self.ws[ref]
        if value is None:
            return False
        if is_formula(cell.value):                      # rule 1: never a formula
            self.flags.append(f"{ref}: holds a formula, not written")
            return False
        if not is_yellow(cell):                         # rule 2: yellow cells only
            self.flags.append(f"{ref}: not a yellow input cell, not written")
            return False
        if not is_empty(cell.value):                    # rule 3: keep typed values
            if cell.value == value:
                return False
            if not self.force:
                self.kept += 1
                self.flags.append(f"{ref}: already holds {cell.value!r}, kept "
                                  f"(log says {value!r}; use --force to replace)")
                return False
            self.overwritten += 1
        cell.value = value                              # the cell's style is untouched
        self.written += 1
        return True

    def put_note(self, ref: str, text: str) -> None:
        """Column O is a free-text note: ADD 'fw angle n' to what is there
        (e.g. 'beyond stop'), replacing only an older 'fw angle' of ours."""
        cell = self.ws[ref]
        if is_formula(cell.value) or not is_yellow(cell):
            return
        old = "" if cell.value is None else str(cell.value)
        parts = [p.strip() for p in old.split(";") if p.strip()
                 and not p.strip().startswith("fw angle")]
        new = "; ".join(parts + [text])
        if new != old:
            cell.value = new
            self.written += 1

    # -- choosing the S line for one (run, pos) -------------------------------
    def choose(self, run, pos) -> Tuple[Optional[Reading], List[Reading]]:
        hits = [s for s in self.logs.s_lines if s.run == run and s.pos == pos]
        if not hits:
            return None, hits
        return (hits[-1] if self.pick == "last" else hits[0]), hits

    def check_reading(self, label: str, s: Reading, hits: List[Reading]) -> str:
        """Flags for one chosen S line; returns a short text for the report."""
        text = ""
        if len(hits) > 1:
            cur = [h.panel_mA for h in hits if h.panel_mA is not None]
            spread = (max(cur) - min(cur)) if cur else None
            text = f" [{len(hits)} S lines, spread {fmt(spread)} mA, used the {self.pick}]"
            big = max(abs(c) for c in cur) if cur else 0
            if spread is not None and big > 0 and spread > SPREAD_WARN * big:
                self.flags.append(
                    f"{label}: {len(hits)} S lines differ by {spread:.3f} mA "
                    f"(> {SPREAD_WARN:.0%}); was the lamp or panel moving? "
                    f"Used the {self.pick} ({s.clock}, {fmt(s.panel_mA)} mA)")
        if s.n is not None and s.n < FULL_WINDOW_N:
            self.flags.append(f"{label}: only n = {s.n} samples (< {FULL_WINDOW_N}), "
                              f"not a full 10 s window")
        if s.panel_mA is None:
            self.flags.append(f"{label}: S line has no '(I .. mA)' current "
                              f"(older firmware?), current cell left blank")
        if s.pos_from == "echo":
            text += " [pos from '# > pos' echo]"
        return text

    # -- the whole sheet ------------------------------------------------------
    def fill(self) -> None:
        ws, name = self.ws, self.ws.title
        used_files = []
        bg: Dict[str, Optional[float]] = {}
        for kind, run in (("FIXED", self.fixed_run), ("TRACKED", self.tracked_run)):
            found, missing = [], []
            # pos 0 = lamp off = background
            s0, hits0 = self.choose(run, 0)
            bg[kind] = s0.panel_mA if s0 else None
            if s0:
                extra = self.check_reading(f"{name} {kind} run {run} pos 0", s0, hits0)
                self.report.append(f"  {kind} run {run}: background (pos 0) "
                                   f"{fmt(s0.panel_mA)} mA at {s0.clock}{extra}")
                used_files.append(s0.file)
            else:
                self.report.append(f"  {kind} run {run}: background (pos 0) NOT in the logs")

            for pos, row in sorted(self.rows.items()):
                s, hits = self.choose(run, pos)
                if s is None:
                    missing.append(pos)
                    continue
                label = f"{name} {kind} run {run} pos {pos}"
                extra = self.check_reading(label, s, hits)
                found.append(f"{pos}{'*' if len(hits) > 1 else ''}")
                used_files.append(s.file)
                clock = s.when.time().replace(microsecond=0) if s.when else None
                if kind == "FIXED":
                    self.put(f"{COL_FIX_CLOCK}{row}", clock)
                    self.put(f"{COL_FIX_I}{row}", s.panel_mA)
                else:
                    self.put(f"{COL_TRK_CLOCK}{row}", clock)
                    self.put(f"{COL_TRK_I}{row}", s.panel_mA)
                    # P_use = motor + arduino (both from the same S line)
                    if s.arduino_mW is not None and s.motor_mW is not None:
                        self.put(f"{COL_TRK_PUSE}{row}",
                                 round(s.motor_mW + s.arduino_mW, 3))
                    else:
                        self.flags.append(f"{label}: motor or arduino mW missing, "
                                          f"P_use left blank")
                    if s.fw_angle is not None:
                        self.put_note(f"{COL_NOTE}{row}", f"fw angle {s.fw_angle:g}")
                    self.fill_settle(label, row, s)
                if extra:
                    self.report.append(f"    pos {pos}: {fmt(s.panel_mA)} mA{extra}")
            self.report.append(
                f"    positions found {len(found)}/{len(self.rows)}: "
                f"{' '.join(found) if found else '-'}   (* = more than one S line)")
            if missing:
                self.report.append(f"    positions MISSING: {' '.join(map(str, missing))}")
            # S lines of this run whose pos is not on the sheet
            odd = sorted({s.pos for s in self.logs.s_lines if s.run == run
                          and s.pos is not None and s.pos != 0 and s.pos not in self.rows})
            if odd:
                self.flags.append(f"{name} {kind} run {run}: S lines for pos "
                                  f"{odd} which this sheet does not have")
            n_nopos = sum(1 for s in self.logs.s_lines if s.run == run and s.pos is None)
            if n_nopos:
                self.flags.append(f"{name} {kind} run {run}: {n_nopos} S lines "
                                  f"without a pos (typed before the first 'pos n'), not used")

        self.fill_background(bg)
        # date from the log file name, only into an empty B7
        if is_empty(ws[CELL_DATE].value):
            dates = [self.logs.file_dates.get(f) for f in used_files]
            dates = [d for d in dates if d]
            if dates:
                self.put(CELL_DATE, dt.datetime.combine(dates[0], dt.time()))
                if len(set(dates)) > 1:
                    self.flags.append(f"{name}: readings come from more than one "
                                      f"date {sorted(set(map(str, dates)))}; B7 holds the first")

    def fill_settle(self, label: str, row: int, s: Reading) -> None:
        """Settle time = last servo change after '# > pos n' minus that echo."""
        start = position_start(self.logs, s)
        if start is None or s.when is None:
            return                                      # no echo or no clock: blank
        changes = servo_changes(self.logs, s.file, start, s.when)
        if changes is None:
            return                                      # no W lines: blank
        settle = round((changes[-1] - start).total_seconds(), 1) if changes else 0.0
        self.put(f"{COL_TRK_SETTLE}{row}", settle)
        # servo still moving inside the 10 s the S line averaged over?
        late = [c for c in changes if (s.when - c).total_seconds() < WINDOW_S]
        if late:
            self.flags.append(
                f"{label}: servo changed {len(late)}x inside the {WINDOW_S:.0f} s "
                f"window of the S line at {s.clock} (last change "
                f"{(s.when - late[-1]).total_seconds():.1f} s before it), so the mean "
                f"includes the panel turning: wait for a second S line, or type "
                f"'pos {s.pos}' again once the servo has stopped")

    def fill_background(self, bg: Dict[str, Optional[float]]) -> None:
        vals = [v for v in bg.values() if v is not None]
        if not vals:
            self.report.append("  background B13: no pos 0 in either run, left as it is")
            return
        mean = round(sum(vals) / len(vals), 4)
        detail = (f"pos 0, lamp off: fixed run {self.fixed_run} = {fmt(bg['FIXED'])} mA, "
                  f"tracked run {self.tracked_run} = {fmt(bg['TRACKED'])} mA; "
                  f"mean {mean:.3f} mA")
        if len(vals) == 1:
            self.flags.append(f"{self.ws.title}: only one run has a pos 0 background; "
                              f"B13 uses that one value")
        if self.put(CELL_BACKGROUND, mean):
            cell = self.ws[CELL_BACKGROUND]             # both values in a cell note
            cell.comment = Comment("Filled from the log (" + detail + ").",
                                   "fill_run_sheets.py", width=260, height=90)
        self.report.append(f"  background B13: {detail}")

    # -- 4. the sheet's own formulas, redone in Python ------------------------
    def gains(self) -> Dict[str, Optional[float]]:
        """Lamp gain and clear-day gain exactly as the sheet works them out.

        Sheet formulas (case A rows; N() turns a blank into 0, COUNT counts
        the cells that hold a number):
          B14 = IF(N(H26)=0,"",H26-N(B13))            I_ref fixed  (lamp 0 deg)
          B15 = IF(N(M26)=0,"",M26-N(B13))            I_ref tracked
          H33 = SUM(H)-COUNT(H)*N(B13)                sum of (I - background)
          M33 = (SUM(M)-COUNT(M)*N(B13)) * drift      drift = B14/B15 if both > 0
          H34 = SUMPRODUCT(F,H)-SUM(F)*N(B13)         weighted with column F
          M34 = (SUMPRODUCT(F,M)-SUM(F)*N(B13)) * drift
          M35 = M33/H33-1   lamp gain        M36 = M34/H34-1   clear-day gain
        Values are read back from the sheet, so numbers typed by hand count too.
        """
        ws = self.ws
        rows = range(self.first_row, self.last_row + 1)

        def num(ref):                                   # Excel's N()
            v = ws[ref].value
            return float(v) if is_number(v) else 0.0

        def column(col):
            return [ws[f"{col}{r}"].value for r in rows]

        def count(vals):                                # Excel's COUNT()
            return sum(1 for v in vals if is_number(v))

        def total(vals):                                # Excel's SUM()
            return sum(float(v) for v in vals if is_number(v))

        bgv = num(CELL_BACKGROUND)
        fix, trk = column(COL_FIX_I), column(COL_TRK_I)
        w = [float(v) if is_number(v) else 0.0 for v in column(COL_WEIGHT)]
        out: Dict[str, Optional[float]] = {k: None for k in (
            "background", "iref_fixed", "iref_tracked", "drift", "sum_fixed",
            "sum_tracked", "wsum_fixed", "wsum_tracked", "lamp_gain", "clear_day_gain")}
        out["background"] = bgv
        ref_f = num(f"{COL_FIX_I}{self.ref_row}") if self.ref_row else 0.0
        ref_t = num(f"{COL_TRK_I}{self.ref_row}") if self.ref_row else 0.0
        b14 = None if ref_f == 0 else ref_f - bgv
        b15 = None if ref_t == 0 else ref_t - bgv
        drift = b14 / b15 if (b14 is not None and b15 is not None
                              and b14 > 0 and b15 > 0) else 1.0
        out.update(iref_fixed=b14, iref_tracked=b15, drift=drift)

        def wsum(vals):                                 # SUMPRODUCT(F, N(+vals))
            return sum(wi * (float(v) if is_number(v) else 0.0)
                       for wi, v in zip(w, vals))
        if count(fix):
            out["sum_fixed"] = total(fix) - count(fix) * bgv
            out["wsum_fixed"] = wsum(fix) - sum(w) * bgv
        if count(trk):
            out["sum_tracked"] = (total(trk) - count(trk) * bgv) * drift
            out["wsum_tracked"] = (wsum(trk) - sum(w) * bgv) * drift

        def gain(a, b):                                 # tracked / fixed - 1
            return (a / b - 1.0) if (a is not None and b is not None
                                     and a > 0 and b > 0) else None
        out["lamp_gain"] = gain(out["sum_tracked"], out["sum_fixed"])
        out["clear_day_gain"] = gain(out["wsum_tracked"], out["wsum_fixed"])
        out["n_fixed"], out["n_tracked"] = count(fix), count(trk)
        return out


def pair_sheets(wb) -> Dict[str, object]:
    """{'A1': worksheet, ...} for every sheet called 'Pair xx'."""
    return {ws.title.split(None, 1)[1].strip().upper(): ws
            for ws in wb.worksheets if ws.title.lower().startswith("pair ")}


# ----------------------------------------------------------------------------
# CSV of every S line
# ----------------------------------------------------------------------------
CSV_COLUMNS = ["file", "clock", "run", "pos", "mode", "sun", "servo", "fw_angle",
               "panel_mW", "panel_mA", "motor_mW", "tracking_mW", "arduino_mW", "n",
               "t_s", "line"]      # the last two are extras for tracing back


def write_csv(path: str, logs: ParsedLogs) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(CSV_COLUMNS)
        for s in logs.s_lines:
            row = [s.file, s.clock, s.run, s.pos, s.mode, s.sun, s.servo, s.fw_angle,
                   s.panel_mW, s.panel_mA, s.motor_mW, s.tracking_mW, s.arduino_mW,
                   s.n, s.t_s, s.line_no]
            # whole numbers (sun 97, servo 96) print as 97, not 97.0
            wr.writerow(["" if v is None else
                         int(v) if isinstance(v, float) and v.is_integer() and i in (5, 6, 7)
                         else v for i, v in enumerate(row)])


# ----------------------------------------------------------------------------
# The whole job
# ----------------------------------------------------------------------------
def run(sheets: str, log_paths: List[str], out: str, csv_path: Optional[str] = None,
        pairs: Optional[List[str]] = None, force: bool = False,
        pick: str = "last", echo=print) -> Dict[str, object]:
    """Do everything; returns {'logs', 'pairs': {name: gains}, 'flags', ...}
    so the tests (and other scripts) can use the numbers without Excel."""
    if os.path.abspath(sheets) == os.path.abspath(out):
        raise ValueError("--out must be a NEW file, not the run sheets themselves")
    logs = parse_logs(log_paths)

    echo("LOGS")
    for name, (n_lines, n_s, n_w) in logs.file_counts.items():
        d = logs.file_dates.get(name)
        echo(f"  {name}: {n_lines} lines, {n_s} S lines, {n_w} W lines, "
             f"date {d if d else 'unknown (file name has no YYMMDD-HHMMSS)'}")
    echo(f"  total: {len(logs.s_lines)} S lines, {len(logs.w_lines)} W lines, "
         f"{len(logs.pos_echoes)} 'pos' echoes")
    for b in logs.bad_lines:
        echo(f"  unreadable: {b}")

    # keep_vba=False, data_only=False: formulas stay formulas
    wb = openpyxl.load_workbook(sheets)
    all_pairs = pair_sheets(wb)
    wanted = [p.strip().upper() for p in pairs] if pairs else list(all_pairs)
    for p in wanted:
        if p not in all_pairs:
            raise ValueError(f"no sheet 'Pair {p}' in {sheets}")

    result = {"logs": logs, "pairs": {}, "flags": [], "written": 0}
    for p in wanted:
        f = PairFiller(all_pairs[p], logs, force, pick)
        runs = {s.run for s in logs.s_lines}
        if f.fixed_run not in runs and f.tracked_run not in runs:
            continue                                    # nothing for this pair
        f.fill()
        g = f.gains()
        echo("")
        echo(f"PAIR {p}  (fixed run {f.fixed_run}, tracked run {f.tracked_run}, "
             f"{len(f.rows)} positions)")
        for line in f.report:
            echo(line)
        echo(f"  cells written {f.written}, kept as typed {f.kept}, "
             f"overwritten (--force) {f.overwritten}")
        echo(f"  I_ref fixed {fmt(g['iref_fixed'])} mA, I_ref tracked "
             f"{fmt(g['iref_tracked'])} mA, drift factor {g['drift']:.4f}")
        echo(f"  sum(I-bg): fixed {fmt(g['sum_fixed'])} mA ({g['n_fixed']} rows), "
             f"tracked x drift {fmt(g['sum_tracked'])} mA ({g['n_tracked']} rows)")
        echo(f"  LAMP GAIN      {pct(g['lamp_gain'])}   (sheet cell M{f.last_row + 3})")
        echo(f"  CLEAR-DAY GAIN {pct(g['clear_day_gain'])}   (sheet cell M{f.last_row + 4})")
        if g["n_fixed"] != len(f.rows) or g["n_tracked"] != len(f.rows):
            f.flags.append(
                f"Pair {p}: not every position is filled, so the gains are NOT final "
                f"(the sheet's weighted sum also subtracts the background for the "
                f"empty rows)")
        for fl in f.flags:
            echo(f"  FLAG: {fl}")
        result["pairs"][p] = g
        result["flags"].extend(f.flags)
        result["written"] += f.written

    # S lines whose run number is on no sheet (or on a sheet left out by --pairs)
    run_owner = {}
    for p, ws in all_pairs.items():
        run_owner[ws[CELL_FIXED_RUN].value] = p
        run_owner[ws[CELL_TRACKED_RUN].value] = p
    orphan: Dict[int, int] = {}
    skipped: Dict[int, int] = {}
    for s in logs.s_lines:
        if s.run not in run_owner:
            orphan[s.run] = orphan.get(s.run, 0) + 1
        elif run_owner[s.run] not in wanted:
            skipped[s.run] = skipped.get(s.run, 0) + 1
    echo("")
    for r, n in sorted(orphan.items()):
        msg = f"run {r}: {n} S lines match NO pair sheet (wrong run number typed?)"
        echo(f"FLAG: {msg}")
        result["flags"].append(msg)
    for r, n in sorted(skipped.items()):
        echo(f"note: run {r}: {n} S lines belong to Pair {run_owner[r]}, "
             f"left out by --pairs")
    result["orphan_runs"] = orphan

    wb.save(out)
    echo(f"SAVED {out}  ({result['written']} cells written; open it in Excel to "
         f"see the sheet's own gains)")
    if csv_path:
        write_csv(csv_path, logs)
        echo(f"SAVED {csv_path}  ({len(logs.s_lines)} S lines)")
    if not logs.s_lines:
        echo("0 S lines found: nothing to fill. (S lines print only while a run "
             "is open: type 'run <n>' on the board. The 3 Dec morning logs are raw "
             "lines only.)")
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Fill the bench run sheets (yellow cells) from PlatformIO serial logs.")
    ap.add_argument("--sheets", required=True, help="the run sheets workbook (.xlsx)")
    ap.add_argument("--logs", required=True, nargs="+",
                    help="log files, a folder, or a pattern such as logs/*.log")
    ap.add_argument("--out", required=True, help="NEW workbook to write")
    ap.add_argument("--csv", help="also write every S line to this CSV file")
    ap.add_argument("--pairs", help="only these pairs, e.g. A1,A2 (default: all)")
    ap.add_argument("--force", action="store_true",
                    help="replace yellow cells that already hold a value")
    ap.add_argument("--pick", choices=("last", "first"), default="last",
                    help="which S line to use when a position has several (default last)")
    a = ap.parse_args(argv)
    paths = expand_log_args(a.logs)
    if not paths:
        print("ERROR: no log files found")
        return 2
    try:
        run(a.sheets, paths, a.out, a.csv,
            a.pairs.split(",") if a.pairs else None, a.force, a.pick)
    except (ValueError, FileNotFoundError, PermissionError) as exc:
        print(f"ERROR: {exc}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
