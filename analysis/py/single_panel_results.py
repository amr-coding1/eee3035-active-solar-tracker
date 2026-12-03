#!/usr/bin/env python3
"""
single_panel_results.py - Chapter 4 numbers and figures for the ONE-panel design of 3 Dec 2026 (AM).

The group now has one panel that is run in two modes, one after the other, under the same lamp
positions: fixed (flat) and tracking. This script turns the minute records of such a session into
results.md, results.json and three report figures. report_results.py (two panels at once, k_cal)
is left as it is for the old design.

Inputs (any mix; see analysis/SINGLE_PANEL.md):
  --csv FILE         the Bluetooth page's CSV export, or a ThingSpeak channel-1 CSV export (detected)
  --lines FILE       saved board lines  "M boot=.. seq=.. ... run=203 p=A m=T*xx"  (checksum verified)
  --serial-log FILE  fallback: raw serial log of CO's firmware (" Panel: ..  Motor:..  Tracking System: ..
                     Arduino: .." every ~100 ms) with "# run 203" marker lines, or --runs runs.csv

Run ids (config tables below, change with --positions / --states):
  as firmware/ble_transmission/lab_3dec/LAB_CARD_3DEC.md: 1PP fixed at lamp position PP, 2PP tracking
  at lamp position PP, 900 lamp reference (position 0, fixed, the same id at the start and at the end),
  0 handling (left out), 910/911/912 own use by state, and optionally 5PP fixed / 6PP tracking with the
  load replaced by a short (short-circuit-current series, reported separately).

Examples
  python3 analysis/py/single_panel_results.py --csv G8_ble_20261203-20261203.csv --out analysis/results/3DEC
  python3 analysis/py/single_panel_results.py --serial-log lab.txt --out analysis/results/3DEC
  python3 analysis/py/single_panel_results.py --demo --out analysis/results/EXAMPLE_SINGLE_PANEL_SIMULATED

Standard library for the numbers; matplotlib for the figures only. Nothing here invents a measured
value: a number that cannot be worked out from the input is written as "n/a" (None in results.json).
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import os
import random
import re
import statistics
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ENERGY_DIR = os.path.join(REPO, "docs", "energy")

# ------------------------------------------------------------------ configuration tables
POSITIONS_DEG = {1: -45.0, 2: -30.0, 3: -15.0, 4: 0.0, 5: 15.0, 6: 30.0, 7: 45.0, 8: -60.0, 9: 60.0}
HOURS_PER_POSITION = 1.0          # each 15 deg lamp step stands for 1 h of sun
REF_RUNS = (900,)                 # lamp-stability reference: lamp at position 0, panel fixed
HANDLING_RUN = 0
STATE_RUNS = {910: "fixed, servo powered and idle, page connected (Bluetooth streaming)",
              911: "fixed, servo powered and idle, page disconnected",
              912: "tracking while the lamp is swept (servo moving)"}
STATE_SHORT = {910: "Idle,\npage on", 911: "Idle,\npage off", 912: "Servo\nmoving"}
STATE_IDLE, STATE_DISCONNECTED, STATE_MOVING = 910, 911, 912     # roles used in the model comparison
MODE_OF_RUN = {912: "T"}          # exceptions to: 1PP, 5PP and 9xx fixed; 2PP and 6PP tracking
FAM_FIXED, FAM_TRACK = 1, 2       # 15 ohm load
FAM_FIXED_SC, FAM_TRACK_SC = 5, 6  # load replaced by a short: short-circuit-current series
GAP_SPLIT_MIN = 3.0               # a gap longer than this inside one run id starts a new block
TRIM_MIN = 1                      # minutes dropped after every run change (lamp or panel being handled)
MIN_N_FRACTION = 0.5              # a minute with fewer readings than this share of the median is flagged
LOAD_OHM = 15.0
PANEL_WP = 5.4
SERIAL_SAMPLE_MS = 100.0
MOVES_PER_DAY = 31                # docs/energy/power_budget.md section 4.1 (5 deg dead band, 10 h of daylight)

# The report's model (Section 3.1, LA; model by AM). Quoted, not recomputed here.
LA_SCENARIOS = (
    ("a", "always awake, Wi-Fi on, servo powered", 289.0),
    ("b", "as built: awake, radio off, servo gated", 110.0),
    ("c", "light sleep, 15-min uploads", 12.0),
    ("d", "light sleep, hourly uploads", 7.5),
)
LA = {"fixed_kwh_yr": 4.65, "tracked_kwh_yr": 6.45, "gain_pct": 38.7, "dec_budget_wh_day": 1.70,
      "dec_budget_mw": 71.0}
REPRO_TOL = {"kwh_yr": 0.006, "gain_pp": 0.06, "wh_day": 0.006}     # half a unit of LA's last printed digit

# INA219 Type B limits (TI INA219 datasheet SBOS448G, as analysis/py/report_results.py)
INA = {"i_pct": 0.5, "v_pct": 0.5, "shunt_pct": 1.0, "offset_ma": 2.0}

# embedded copy of the PVGIS series (used when docs/energy is not next to the script)
PVGIS_EMBEDDED = {
    "fixed_flat": {"E_d": [0.59, 1.13, 2.12, 3.4, 3.92, 4.31, 4.14, 3.39, 2.58, 1.45, 0.76, 0.46],
                   "E_m": [18.3, 31.75, 65.58, 102.08, 121.51, 129.26, 128.46, 105.07, 77.25, 44.94, 22.92, 14.11],
                   "E_y": 861.23},
    "track_horiz_NS": {"E_d": [0.93, 1.72, 3.06, 4.76, 5.2, 5.58, 5.46, 4.6, 3.7, 2.16, 1.22, 0.68],
                       "E_m": [28.72, 48.18, 94.76, 142.78, 161.33, 167.47, 169.32, 142.7, 110.97, 67.0, 36.56,
                               21.18],
                       "E_y": 1190.98},
}
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
SIM_BANNER = "SIMULATED DATA - example only, not a measurement"

# ------------------------------------------------------------------ small statistics (no numpy / scipy)
_T95 = ((1, 12.706), (2, 4.303), (3, 3.182), (4, 2.776), (5, 2.571), (6, 2.447), (7, 2.365), (8, 2.306),
        (9, 2.262), (10, 2.228), (12, 2.179), (15, 2.131), (20, 2.086), (30, 2.042), (60, 2.000), (120, 1.980))


def t95(nu):
    """Two-sided 95 % Student t factor for nu degrees of freedom (interpolated in 1/nu)."""
    if nu is None or nu < 1:
        return None
    if nu > 120:
        return 1.960
    for (n0, t0), (n1, t1) in zip(_T95, _T95[1:]):
        if nu <= n1:
            w = (1 / nu - 1 / n0) / (1 / n1 - 1 / n0)
            return t0 + w * (t1 - t0)
    return 1.960


def _betacf(a, b, x):
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > tiny else tiny)
        c = 1 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > tiny else tiny)
        c = 1 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-14:
            break
    return h


def betainc(a, b, x):
    """Regularised incomplete beta function I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return bt * _betacf(a, b, x) / a
    return 1 - bt * _betacf(b, a, 1 - x) / b


def t_two_sided_p(t, nu):
    """Two-sided p value of Student's t with nu degrees of freedom."""
    return betainc(nu / 2.0, 0.5, nu / (nu + t * t))


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def sd(xs):
    xs = list(xs)
    return statistics.stdev(xs) if len(xs) > 1 else None


def mean_ci(xs):
    """{'mean','sd','n','ci95'}; ci95 = t95(n-1) sd / sqrt(n) (None with fewer than 2 values)."""
    xs = [x for x in xs if x is not None]
    n = len(xs)
    if n == 0:
        return {"mean": None, "sd": None, "n": 0, "ci95": None}
    s = sd(xs)
    return {"mean": mean(xs), "sd": s, "n": n, "ci95": (t95(n - 1) * s / math.sqrt(n)) if s is not None else None}


def percentile(sorted_xs, q):
    if not sorted_xs:
        return None
    k = (len(sorted_xs) - 1) * q
    lo, hi = int(math.floor(k)), int(math.ceil(k))
    return sorted_xs[lo] + (sorted_xs[hi] - sorted_xs[lo]) * (k - lo)


# ------------------------------------------------------------------ reading the inputs
def xor_checksum(text):
    x = 0
    for ch in text:
        x ^= ord(ch) & 0xFF
    return x


def _num(text):
    if text is None:
        return None
    try:
        x = float(str(text).strip())
    except ValueError:
        return None
    return x if math.isfinite(x) else None


def expected_mode(run):
    """The mode a run id must have: 1PP, 5PP and 9xx fixed, 2PP and 6PP tracking (MODE_OF_RUN = exceptions)."""
    if run in MODE_OF_RUN:
        return MODE_OF_RUN[run]
    fam = run // 100
    return "T" if fam in (FAM_TRACK, FAM_TRACK_SC) else ("F" if fam in (FAM_FIXED, FAM_FIXED_SC, 9) else None)


def _new_record(**kw):
    rec = {"boot": None, "seq": None, "up": None, "n": None, "mode": None, "panel": None, "ard": None, "mot": None,
           "sen": None, "use": None, "V": None, "sun": None, "srv": None, "mov": None, "run": 0, "t": None,
           "i_ma": None,
           "tmin": None, "sim": False, "both_panel_keys": False}
    rec.update(kw)
    return rec


def _pick_panel(rec, trk, fix):
    """Panel power from trk= / fix=. The mode tag wins; without a tag the key that is present gives the mode."""
    mode = rec["mode"]
    if trk is not None and fix is not None:
        rec["both_panel_keys"] = True
        if mode is None:
            mode = expected_mode(rec["run"])
        rec["panel"] = trk if mode == "T" else (fix if mode == "F" else None)
    elif trk is not None:
        rec["panel"] = trk
        rec["key_mode"] = "T"
    elif fix is not None:
        rec["panel"] = fix
        rec["key_mode"] = "F"
    return rec


def parse_m_line(line):
    """One board line -> record, 'bad' (damaged or incomplete M line) or None (not an M line).

    A time stamp or other text in front of the 'M ' is ignored. The checksum (XOR of every character
    before the '*') must match. boot, seq and run are required.
    """
    i = line.find("M boot=")
    if i < 0:
        return None
    body_all = line[i:].strip()
    star = body_all.rfind("*")
    if star < 0 or not re.fullmatch(r"[0-9A-Fa-f]{2}", body_all[star + 1:]):
        return "bad"
    body = body_all[:star]
    if xor_checksum(body) != int(body_all[star + 1:], 16):
        return "bad"
    f = {}
    for tok in body[2:].split(" "):
        k, eq, v = tok.partition("=")
        if eq and k:
            f[k] = v
    seq, run = _num(f.get("seq")), _num(f.get("run"))
    if not f.get("boot") or seq is None or run is None:
        return "bad"
    mode = f.get("m") if f.get("m") in ("T", "F") else None
    rec = _new_record(boot=f["boot"], seq=int(seq), up=_num(f.get("up")), n=_num(f.get("n")), mode=mode,
                      ard=_num(f.get("ard")), mot=_num(f.get("mot")), sen=_num(f.get("sen")),
                      use=_num(f.get("use")), V=_num(f.get("V")), sun=_num(f.get("sun")), srv=_num(f.get("srv")),
                      mov=(f["mov"] == "1") if "mov" in f else None, run=int(run), sim=f.get("s") == "1",
                      i_ma=next((_num(f[k]) for k in ("ima", "ipn", "isc") if k in f), None))
    return _pick_panel(rec, _num(f.get("trk")), _num(f.get("fix")))


def load_m_lines(text):
    """(records, n_bad) from saved board lines; H and L lines and anything else are skipped."""
    recs, bad = [], 0
    for line in text.splitlines():
        r = parse_m_line(line)
        if r == "bad":
            bad += 1
        elif r is not None:
            recs.append(r)
    return recs, bad


def _parse_time(text):
    """ISO or 'YYYY-MM-DD HH:MM:SS[ UTC| +0000]' as UTC -> unix seconds (None if not a time)."""
    s = re.sub(r"^(\d{4}-\d{2}-\d{2})T", r"\1 ", (text or "").strip())
    s = re.sub(r"\s*(UTC|Z|[+-]00:?00)$", "", s)
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc).timestamp()
        except ValueError:
            pass
    return None


def _status_fields(status):
    out = {}
    parts = (status or "").split(";")
    if parts and parts[0] and "=" not in parts[0]:
        out["state"] = parts[0].strip()
    for p in parts:
        k, eq, v = p.partition("=")
        if eq:
            out[k.strip()] = v.strip()
    return out


_ALIASES = {
    "trk": ("p_trk_mw", "field1"), "fix": ("p_fix_mw", "field2"), "use": ("p_use_mw", "field3"),
    "ard": ("p_ard_mw", "p_nano_mw", "ard"), "mot": ("p_mot_mw", "p_servo_mw", "mot"),
    "sen": ("p_sen_mw", "p_sens_mw", "p_sensing_mw", "sen"), "V": ("v_supply_v", "field7"),
    "seq": ("seq", "field8"), "n": ("n_readings", "n"), "run": ("run",), "boot": ("boot",),
    "up": ("uptime_s", "up"), "sun": ("sun_raw", "ang_sun_deg", "field5"),
    "srv": ("servo_raw", "ang_panel_deg", "field4"), "mode": ("mode", "m"), "mov": ("moved", "mov"),
    "i_ma": ("i_panel_ma", "ima"),
    "time": ("created_at_utc", "created_at"), "state": ("state",), "status": ("status",), "sim": ("sim",),
}


def load_csv(text):
    """(records, n_bad, kind) from the Bluetooth page's CSV export or a ThingSpeak channel CSV export.

    Columns are found by name (see _ALIASES); extra columns are ignored. kind is 'page' or 'thingspeak'.
    A row without a run id (neither a run column nor r= in the status) is counted as bad.
    """
    rows = list(csv.DictReader(io.StringIO(text.lstrip("\ufeff"))))
    if not rows:
        return [], 0, "empty"
    cols = {c.strip().lower(): c for c in rows[0].keys() if c}
    kind = "thingspeak" if "field1" in cols and "p_trk_mw" not in cols else "page"

    def get(row, key):
        for a in _ALIASES[key]:
            if a in cols:
                v = row.get(cols[a])
                if v is not None and str(v).strip() != "":
                    return str(v).strip()
        return None

    recs, bad = [], 0
    for row in rows:
        st = _status_fields(get(row, "status"))
        run = _num(get(row, "run"))
        if run is None:
            run = _num(st.get("r"))
        if run is None:
            bad += 1
            continue
        mode = get(row, "mode") or st.get("m")
        mode = mode if mode in ("T", "F") else None
        mov = get(row, "mov")
        state = get(row, "state") or st.get("state")
        moved = (mov.lower() in ("1", "true", "yes")) if mov is not None else ((state == "MOV") if state else None)
        seq = _num(get(row, "seq"))
        rec = _new_record(boot=get(row, "boot") or st.get("b"), seq=int(seq) if seq is not None else None,
                          up=_num(get(row, "up")), n=_num(get(row, "n")), mode=mode, ard=_num(get(row, "ard")),
                          mot=_num(get(row, "mot")), sen=_num(get(row, "sen")), use=_num(get(row, "use")),
                          V=_num(get(row, "V")), sun=_num(get(row, "sun")), srv=_num(get(row, "srv")), mov=moved,
                          run=int(run), t=_parse_time(get(row, "time")), i_ma=_num(get(row, "i_ma")),
                          sim=(get(row, "sim") == "1") or st.get("s") == "1")
        recs.append(_pick_panel(rec, _num(get(row, "trk")), _num(get(row, "fix"))))
    return recs, bad, kind


_RE_STAMP = re.compile(r"^\s*\[?(\d{1,2}):(\d{2}):(\d{2})(?:[.,](\d{1,3}))?\]?\s*(?:->|>)?\s*(.*)$")
_RE_POWER = re.compile(r"Panel:\s*(-?\d+(?:\.\d+)?)\s*Motor:\s*(-?\d+(?:\.\d+)?)\s*Tracking System:\s*(-?\d+(?:\.\d+)?)"
                       r"\s*Arduino:\s*(-?\d+(?:\.\d+)?)")
_RE_MARK = re.compile(r"^#\s*run\s+(\d{1,3})\b", re.I)
_RE_SUN = re.compile(r"Sun_angle:\s*(-?\d+)")


def _clock_s(text):
    p = [float(x) for x in text.strip().split(":")]
    return p[0] * 3600 + p[1] * 60 + (p[2] if len(p) > 2 else 0.0)


def load_run_times(text):
    """runs.csv: 'run,start,end' with clock times HH:MM[:SS] (the times written on the lab card)."""
    out = []
    for row in csv.DictReader(io.StringIO(text)):
        row = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
        if row.get("run") and row.get("start") and row.get("end"):
            out.append((int(row["run"]), _clock_s(row["start"]), _clock_s(row["end"])))
    return out


def load_serial_log(text, run_times=None, sample_ms=SERIAL_SAMPLE_MS):
    """Fallback input: raw serial log of CO's firmware -> (minute records, info).

    Power lines: ' Panel: 123.4  Motor:56.7  Tracking System: 0.5  Arduino: 300.1' (mW), about every 100 ms.
    Run markers, either
      - lines '# run 203' in the log (typed into the saved log, or sent by the logging tool): every power
        line after a marker belongs to that run until the next marker ('# run 0' = handling), or
      - run_times = [(run, start_s, end_s)] from runs.csv; needs a clock time 'HH:MM:SS.mmm -> ' in front
        of each line (Arduino IDE 'Show timestamp', or `pio device monitor --filter time`).
    Without time stamps the time is counted from the power lines (sample_ms each).
    Minutes are 60 s bins from the start of each run; the mode comes from the run id; 'moved' is true in a
    minute in which a 'Sun_angle:' line reported a new angle (the firmware prints it only when it changes).
    """
    samples = []           # (t_s, run, panel, mot, sen, ard, sun, sun_changed)
    run = 0
    sun = None
    sun_changed = False
    count = 0
    sim = False
    bad = 0
    stamped = 0
    for raw in text.splitlines():
        m = _RE_STAMP.match(raw)
        t_clock = None
        body = raw
        if m:
            t_clock = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + \
                (int(m.group(4).ljust(3, "0")) / 1000.0 if m.group(4) else 0.0)
            body = m.group(5)
        body_s = body.strip()
        if body_s.upper().startswith("# SIMULATED"):
            sim = True
            continue
        mk = _RE_MARK.match(body_s)
        if mk:
            run = int(mk.group(1))
            continue
        ms = _RE_SUN.search(body_s)
        if ms:
            new = int(ms.group(1))
            sun_changed = sun_changed or (sun is not None and new != sun)
            sun = new
            continue
        mp = _RE_POWER.search(body_s)
        if mp:
            t = t_clock if t_clock is not None else count * sample_ms / 1000.0
            stamped += t_clock is not None
            r = run
            if run_times is not None:
                r = 0
                if t_clock is not None:
                    for rid, a, b in run_times:
                        if a <= t_clock < b:
                            r = rid
                            break
            samples.append((t, r, float(mp.group(1)), float(mp.group(2)), float(mp.group(3)), float(mp.group(4)),
                            sun, sun_changed))
            sun_changed = False
            count += 1
        elif "Panel:" in body_s:
            bad += 1
    recs = []
    seq = 0
    i = 0
    while i < len(samples):
        j = i
        t0 = samples[i][0]
        while j < len(samples) and samples[j][1] == samples[i][1]:
            j += 1
        bins = {}
        for s in samples[i:j]:
            bins.setdefault(int((s[0] - t0) // 60), []).append(s)
        for b in sorted(bins):
            ss = bins[b]
            seq += 1
            ard, mot, sen = mean(s[5] for s in ss), mean(s[3] for s in ss), mean(s[4] for s in ss)
            recs.append(_new_record(boot="serial", seq=seq, up=t0 + 60 * b, n=len(ss), panel=mean(s[2] for s in ss),
                                    ard=ard, mot=mot, sen=sen, use=ard + mot + sen, sun=ss[-1][6],
                                    mov=any(s[7] for s in ss), run=samples[i][1], tmin=(t0 + 60 * b) / 60.0,
                                    sim=sim, mode=None,
                                    key_mode=expected_mode(samples[i][1])))
        i = j
    info = {"samples": len(samples), "bad_lines": bad, "time_stamped": stamped == len(samples) and stamped > 0,
            "simulated": sim}
    return recs, info


# ------------------------------------------------------------------ hygiene
def clean(records, trim_min=TRIM_MIN, min_n=None, min_n_fraction=MIN_N_FRACTION, panel_sign=1.0):
    """Marks every record with rec['status'] ('ok' or the reason it is left out) and returns (records, report).

    Steps: remove duplicates (same boot and seq); order by time (or as read); split into blocks of one
    run id (a gap of more than GAP_SPLIT_MIN minutes also starts a new block, so the two reference
    runs 900 are two blocks even if nothing lies between them); drop run 0; drop the first trim_min minutes of every block; flag minutes with too few
    readings; check the mode tag against the run id (1PP and 900 must be fixed, 2PP tracking).
    """
    seen, recs, dup = set(), [], 0
    for r in records:
        key = (r["boot"], r["seq"])
        if None not in key and key in seen:
            dup += 1
            continue
        seen.add(key)
        recs.append(r)
    if recs and all(r["t"] is not None for r in recs):
        recs.sort(key=lambda r: (r["t"], r["seq"] or 0))
    # a time base in minutes for the drift correction: wall time, else uptime chained over boots, else order
    prev_end, prev_boot, base = None, None, 0.0
    for i, r in enumerate(recs):
        if r["tmin"] is not None:
            continue
        if r["t"] is not None:
            r["tmin"] = r["t"] / 60.0
        elif r["up"] is not None:
            if r["boot"] != prev_boot:
                base = (prev_end + 1.0) if prev_end is not None else 0.0
                base -= r["up"] / 60.0
                prev_boot = r["boot"]
            r["tmin"] = base + r["up"] / 60.0
        else:
            r["tmin"] = (prev_end + 1.0) if prev_end is not None else float(i)
        prev_end = r["tmin"]
    ns = sorted(r["n"] for r in recs if r["n"] is not None and r["run"] != HANDLING_RUN)
    n_median = percentile(ns, 0.5) if ns else None
    threshold = min_n if min_n is not None else (min_n_fraction * n_median if n_median else None)
    blocks = []
    counts = {"ok": 0, "run0": 0, "trimmed": 0, "low_n": 0, "mode_mismatch": 0}
    mode_inferred = both_keys = 0
    occ = {}
    cur = None
    for r in recs:
        if cur is None or r["run"] != cur["run"] or r["tmin"] - cur["records"][-1]["tmin"] > GAP_SPLIT_MIN:
            cur = {"run": r["run"], "records": []}
            blocks.append(cur)
        cur["records"].append(r)
    for b in blocks:
        for k, r in enumerate(b["records"]):
            if r["panel"] is not None:
                r["panel"] *= panel_sign
            exp = expected_mode(r["run"])
            tag = r["mode"]
            if tag is None:
                tag = r.get("key_mode")                      # the key that was present (trk= or fix=)
            if tag is None and r["panel"] is not None:
                tag = exp
                mode_inferred += 1
            both_keys += bool(r.get("both_panel_keys"))
            r["mode_used"] = tag
            if r["run"] == HANDLING_RUN:
                r["status"] = "run0"
            elif k < trim_min:
                r["status"] = "trimmed"
            elif threshold is not None and r["n"] is not None and r["n"] < threshold:
                r["status"] = "low_n"
            elif exp is not None and tag is not None and tag != exp:
                r["status"] = "mode_mismatch"
            else:
                r["status"] = "ok"
            counts[r["status"]] += 1
        b["ok"] = [r for r in b["records"] if r["status"] == "ok"]
        if b["run"] != HANDLING_RUN and b["ok"]:
            occ[b["run"]] = occ.get(b["run"], 0) + 1
            b["occ"] = occ[b["run"]]
        else:
            b["occ"] = None
    # completeness: per boot, minutes received against the span of seq
    comp = []
    by_boot = {}
    for r in recs:
        if r["boot"] is not None and r["seq"] is not None:
            by_boot.setdefault(r["boot"], []).append(r["seq"])
    exp_total = got_total = 0
    for boot, seqs in by_boot.items():
        span = max(seqs) - min(seqs) + 1
        missing = sorted(set(range(min(seqs), max(seqs) + 1)) - set(seqs))
        comp.append({"boot": boot, "first_seq": min(seqs), "last_seq": max(seqs), "received": len(seqs),
                     "missing": len(missing), "missing_seq": missing[:20]})
        exp_total += span
        got_total += len(seqs)
    use_mismatch = sum(1 for r in recs if None not in (r["use"], r["ard"], r["mot"], r["sen"])
                       and abs(r["use"] - (r["ard"] + r["mot"] + r["sen"])) > 1.0)
    neg = sum(1 for r in recs if r["status"] == "ok" and r["panel"] is not None and r["panel"] < 0)
    report = {
        "records_read": len(records), "duplicates_removed": dup, "records": len(recs), "counts": counts,
        "n_median": n_median, "n_threshold": threshold, "trim_min": trim_min, "mode_inferred_from_run": mode_inferred,
        "records_with_both_trk_and_fix": both_keys, "use_not_sum_of_parts": use_mismatch,
        "negative_panel_minutes": neg, "boots": comp,
        "completeness_pct": (100.0 * got_total / exp_total) if exp_total else None,
        "blocks": [{"run": b["run"], "occurrence": b["occ"], "minutes": len(b["records"]), "used": len(b["ok"])}
                   for b in blocks],
    }
    return recs, blocks, report


# ------------------------------------------------------------------ lamp stability and the gain
def collect(blocks, positions=None, ref_runs=REF_RUNS, fam_fixed=FAM_FIXED, fam_track=FAM_TRACK, value=None):
    """cells[(mode, pos, occurrence)] = [(tmin, value)], refs = [[(tmin, value)] per reference block].

    value(record) gives the quantity (default: the panel power in mW); records where it is None are skipped.
    """
    value = value or (lambda r: r["panel"])
    cells, refs = {}, []
    for b in blocks:
        pts = [(r["tmin"], value(r)) for r in b["ok"] if value(r) is not None]
        if not pts or b["occ"] is None:
            continue
        fam, pos = b["run"] // 100, b["run"] % 100
        if b["run"] in ref_runs:
            refs.append(pts)
        elif fam in (fam_fixed, fam_track) and b["run"] not in (STATE_RUNS if fam == 9 else ()):
            cells[("F" if fam == fam_fixed else "T", pos, b["occ"])] = pts
    return cells, refs


def short_circuit_series(blocks, positions, n_boot=5000, seed=1):
    """Optional runs 5PP (fixed) / 6PP (tracking) with the load replaced by a short: gain in panel current.

    Short-circuit current is close to proportional to the light, so this gain is the irradiance gain
    of the lamp sweep, free of the 'power goes as light squared' effect of the 15 ohm load. If the
    records carry the panel current (key ima= / column i_panel_ma) it is used. The firmware of 3 Dec
    sends power only, so the current is taken as sqrt(P): with a short the INA219 power is I^2 times
    the small resistance left between its bus pin and ground. That needs this resistance to stay the
    same (do not touch the short between runs) and readings well above the INA219's power step; both
    are checked by eye in the table, not by the script. No drift correction (the reference run 900
    is taken with the load fitted).
    """
    have_i = any(r["i_ma"] is not None for b in blocks for r in b["ok"]
                 if b["run"] // 100 in (FAM_FIXED_SC, FAM_TRACK_SC))
    if have_i:
        val = lambda r: r["i_ma"]                                         # noqa: E731
    else:
        val = lambda r: math.sqrt(r["panel"]) if (r["panel"] is not None and r["panel"] >= 0) else None  # noqa: E731
    cells, _ = collect(blocks, positions, (), FAM_FIXED_SC, FAM_TRACK_SC, val)
    if not cells:
        return None
    g = gain_calc(cells)
    out = {"quantity": "panel current (mA)" if have_i else "sqrt of the panel power (proportional to the current)",
           "from_current_key": have_i, "minutes": sum(len(v) for v in cells.values()), "gain": None}
    pw, _ = collect(blocks, positions, (), FAM_FIXED_SC, FAM_TRACK_SC)
    allp = [p for v in pw.values() for _, p in v]
    out["power_mw_min"], out["power_mw_max"] = (min(allp), max(allp)) if allp else (None, None)
    if g:
        out.update({"gain": g["gain"], "n_positions": len(g["positions"]),
                    "bootstrap": bootstrap_gain(cells, [], False, n_boot, seed), "paired_t": paired_t(g),
                    "positions": position_table(cells, g, positions)})
        geo = geometry(g, positions)
        out["cos_gain"] = geo["cos_gain"] if geo else None
    return out


def _ref_points(refs):
    return [(mean(t for t, _ in blk), mean(p for _, p in blk)) for blk in refs]


def _ref_factor(refs):
    """Lamp output against its mean over the reference runs, linear in time between them (flat outside)."""
    pts = sorted(_ref_points(refs))
    if len(pts) < 2 or any(p <= 0 for _, p in pts):
        return None
    norm = mean(p for _, p in pts)

    def factor(t):
        if t <= pts[0][0]:
            return pts[0][1] / norm
        for (t0, p0), (t1, p1) in zip(pts, pts[1:]):
            if t <= t1:
                return (p0 + (p1 - p0) * (t - t0) / (t1 - t0)) / norm if t1 > t0 else p0 / norm
        return pts[-1][1] / norm
    return factor


def gain_calc(cells, refs=None, correct=False):
    """Per-position means and the gross gain. Each position counts once (1 h); sweeps are averaged first.

    Returns None when no lamp position has both a fixed and a tracking block.
    """
    factor = _ref_factor(refs) if (correct and refs) else None
    bm = {}
    for key, pts in cells.items():
        vals = [p / factor(t) for t, p in pts] if factor else [p for _, p in pts]
        bm[key] = mean(vals)
    fixed, track = {}, {}
    for (mode, pos, occ), v in bm.items():
        (fixed if mode == "F" else track).setdefault(pos, {})[occ] = v
    common = sorted(set(fixed) & set(track))
    if not common:
        return None
    f = {p: mean(fixed[p].values()) for p in common}
    t = {p: mean(track[p].values()) for p in common}
    sum_f, sum_t = sum(f.values()), sum(t.values())
    sweeps = {}
    for occ in sorted({o for p in common for o in fixed[p]} & {o for p in common for o in track[p]}):
        ps = [p for p in common if occ in fixed[p] and occ in track[p]]
        sf = sum(fixed[p][occ] for p in ps)
        if sf > 0:
            sweeps[occ] = {"gain": sum(track[p][occ] for p in ps) / sf - 1, "positions": len(ps),
                           "complete": len(ps) == len(common)}
    return {"positions": common, "fixed": f, "track": t, "sum_fixed": sum_f, "sum_track": sum_t,
            "gain": (sum_t / sum_f - 1) if sum_f > 0 else None,
            "current_gain": (sum(math.sqrt(max(0.0, v)) for v in t.values()) /
                             sum(math.sqrt(max(0.0, v)) for v in f.values()) - 1) if sum_f > 0 else None,
            "sweeps": sweeps, "corrected": factor is not None, "block_means": bm,
            "only_fixed": sorted(set(fixed) - set(track)), "only_track": sorted(set(track) - set(fixed))}


def bootstrap_gain(cells, refs, correct, n_boot=5000, seed=1):
    """95 % percentile interval of the gain from resampling the minutes inside every block.

    Assumes the minute means of one block are independent readings of one steady value (lamp, panel
    and load settled after the trimmed minute). It covers the minute-to-minute noise, including the
    noise of the reference runs when the drift correction is on; it does not cover anything that is
    the same in every minute (lamp geometry, the load, the INA219 scale, which cancels in the ratio).
    """
    rnd = random.Random(seed)
    out = []
    keys = sorted(cells)
    for _ in range(n_boot):
        c = {k: [cells[k][rnd.randrange(len(cells[k]))] for _ in cells[k]] for k in keys}
        r = [[blk[rnd.randrange(len(blk))] for _ in blk] for blk in refs] if (correct and refs) else refs
        g = gain_calc(c, r, correct)
        if g and g["gain"] is not None:
            out.append(g["gain"])
    out.sort()
    if len(out) < 20:
        return None
    return {"lo": percentile(out, 0.025), "hi": percentile(out, 0.975), "n_boot": len(out), "seed": seed}


def paired_t(g):
    """Paired t-test on the per-position differences d_p = P_track - P_fixed (mW), sweeps averaged.

    H0: the mean difference over the lamp positions is 0. The positions are the pairs, so the spread of
    d_p is mostly the real change of the gain with lamp angle, not noise: the interval is conservative.
    The interval of the gain treats sum(P_fixed) as exact: gain_lo/hi = n * (mean d -/+ t s/sqrt(n)) / sum F.
    """
    ps = g["positions"]
    d = [g["track"][p] - g["fixed"][p] for p in ps]
    n = len(d)
    if n < 2:
        return None
    md, s = mean(d), sd(d)
    se = s / math.sqrt(n)
    tcrit = t95(n - 1)
    t = md / se if se > 0 else float("inf")
    return {"n_pairs": n, "mean_diff_mw": md, "sd_diff_mw": s, "se_mw": se, "t": t, "df": n - 1,
            "p_two_sided": t_two_sided_p(t, n - 1) if math.isfinite(t) else 0.0,
            "ci95_diff_mw": [md - tcrit * se, md + tcrit * se],
            "ci95_gain": [n * (md - tcrit * se) / g["sum_fixed"], n * (md + tcrit * se) / g["sum_fixed"]]}


def lamp_stability(refs):
    pts = _ref_points(refs)
    out = {"n_reference_runs": len(pts), "blocks": [{"tmin": t, "mean_mw": p, "n": len(b),
                                                    "sd_mw": sd(v for _, v in b)}
                                                   for (t, p), b in zip(pts, refs)],
           "drift_pct": None, "drift_u95_pct": None, "minutes_apart": None}
    if len(pts) >= 2 and pts[0][1] > 0:
        out["drift_pct"] = 100.0 * (pts[-1][1] / pts[0][1] - 1)
        out["minutes_apart"] = pts[-1][0] - pts[0][0]
        a, b = mean_ci([v for _, v in refs[0]]), mean_ci([v for _, v in refs[-1]])
        if a["sd"] is not None and b["sd"] is not None:
            se = math.hypot(a["sd"] / math.sqrt(a["n"]), b["sd"] / math.sqrt(b["n"])) / pts[0][1]
            out["drift_u95_pct"] = 100.0 * t95(max(1, a["n"] + b["n"] - 2)) * se
    return out


def geometry(g, positions, load_ohm=LOAD_OHM):
    """What plain geometry predicts for the measured positions, and how the fixed sweep actually fell off."""
    angs = [positions.get(p) for p in g["positions"]]
    if any(a is None for a in angs) or not angs:
        return None
    cos = [max(1e-9, math.cos(math.radians(a))) for a in angs]
    out = {"cos_gain": len(cos) / sum(cos) - 1, "cos2_gain": len(cos) / sum(c * c for c in cos) - 1,
           "exponent": None, "max_load_volts": None}
    xs = [math.log(c) for c in cos]
    ys = [math.log(g["fixed"][p]) if g["fixed"][p] > 0 else None for p in g["positions"]]
    if None not in ys and len(set(round(x, 6) for x in xs)) >= 3:
        mx, my = mean(xs), mean(ys)
        sxx = sum((x - mx) ** 2 for x in xs)
        if sxx > 0:
            out["exponent"] = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    pmax = max(list(g["fixed"].values()) + list(g["track"].values()))
    if pmax > 0:
        out["max_load_volts"] = math.sqrt(pmax / 1000.0 * load_ohm)
    return out


def position_table(cells, g, positions):
    rows = []
    for p in g["positions"] + g["only_fixed"] + g["only_track"]:
        row = {"position": p, "angle_deg": positions.get(p), "hours": HOURS_PER_POSITION}
        for mode, name in (("F", "fixed"), ("T", "track")):
            vals = [v for (m, pos, _), pts in cells.items() if m == mode and pos == p for _, v in pts]
            st = mean_ci(vals)
            blocks = sum(1 for (m, pos, _) in cells if m == mode and pos == p)
            row[name] = {"mean_mw": (g[name].get(p) if p in g[name] else st["mean"]), "sd_mw": st["sd"],
                         "n_minutes": st["n"], "n_blocks": blocks}
        f, t = row["fixed"]["mean_mw"], row["track"]["mean_mw"]
        row["ratio"] = (t / f) if (f and t is not None and p in g["positions"]) else None
        rows.append(row)
    return rows


# ------------------------------------------------------------------ own use
def _use_of(r):
    if r["use"] is not None:
        return r["use"]
    if None not in (r["ard"], r["mot"], r["sen"]):
        return r["ard"] + r["mot"] + r["sen"]
    return None


def p_use_states(recs, state_runs=None):
    """Mean +/- 95 % CI of Nano, servo, sensing and total by state. The CI is t(n-1) s/sqrt(n) over minutes."""
    state_runs = state_runs or STATE_RUNS
    ok = [r for r in recs if r["status"] == "ok"]
    groups = [("run %d: %s" % (run, label), "state_%d" % run, [r for r in ok if r["run"] == run])
              for run, label in sorted(state_runs.items())]
    trk = [r for r in ok if r["run"] // 100 == 2]
    groups += [
        ("tracking runs (2PP), all minutes", "tracking", trk),
        ("tracking runs, minutes with a servo move", "tracking_moving", [r for r in trk if r["mov"]]),
        ("tracking runs, minutes without a move", "tracking_still", [r for r in trk if r["mov"] is False]),
        ("fixed runs (1PP), all minutes", "fixed", [r for r in ok if r["run"] // 100 == 1]),
    ]
    out = []
    for label, key, rs in groups:
        out.append({"label": label, "key": key, "n": len(rs), "use": mean_ci(_use_of(r) for r in rs),
                    "ard": mean_ci(r["ard"] for r in rs), "mot": mean_ci(r["mot"] for r in rs),
                    "sen": mean_ci(r["sen"] for r in rs), "V": mean(r["V"] for r in rs if r["V"] is not None)})
    return out


def type_b_mw(p_mw, volts, channels=3, offset_ma=None):
    """Standard uncertainty (mW) of a sum of INA219 channels: scale (rectangular) and offset per channel."""
    offset_ma = INA["offset_ma"] if offset_ma is None else offset_ma
    scale = math.sqrt(INA["i_pct"] ** 2 + INA["v_pct"] ** 2 + INA["shunt_pct"] ** 2) / 100.0 / math.sqrt(3)
    off = offset_ma * (volts or 5.0) / math.sqrt(3)
    return math.hypot(scale * p_mw, off * math.sqrt(channels))


# ------------------------------------------------------------------ the model: PVGIS and the report's scenarios
def load_pvgis(energy_dir=ENERGY_DIR, panel_wp=PANEL_WP):
    """Monthly Wh/day of the panel, fixed flat and on a horizontal north-south axis tracker.

    Series used: docs/energy/pvgis_PVcalc_horizNS_vs_flat_guildford.json, E_m (kWh/kWp per month,
    PVGIS 5.3 PVcalc, SARAH-3 2005-2023, 14 % loss), times panel_wp, divided by the days of the month.
    Fallbacks: the E_d table docs/energy/pvgis_Ed_per_kWp_guildford.json (2 decimals), then the copy
    embedded in this script. Also returns the check against the numbers quoted in the report (LA).
    """
    src = "embedded copy of PVGIS 5.3 PVcalc (E_m)"
    fixed_m, track_m = PVGIS_EMBEDDED["fixed_flat"]["E_m"], PVGIS_EMBEDDED["track_horiz_NS"]["E_m"]
    fixed_d, track_d = PVGIS_EMBEDDED["fixed_flat"]["E_d"], PVGIS_EMBEDDED["track_horiz_NS"]["E_d"]
    fy, ty = PVGIS_EMBEDDED["fixed_flat"]["E_y"], PVGIS_EMBEDDED["track_horiz_NS"]["E_y"]
    notes = []
    f1 = os.path.join(energy_dir, "pvgis_PVcalc_horizNS_vs_flat_guildford.json")
    f2 = os.path.join(energy_dir, "pvgis_Ed_per_kWp_guildford.json")
    use_em = True
    if os.path.exists(f1):
        d = json.load(open(f1))
        fixed_m, track_m = d["fixed_flat"]["E_m_kWh_per_kWp_month"], d["track_horiz_NS"]["E_m_kWh_per_kWp_month"]
        fixed_d, track_d = d["fixed_flat"]["E_d_kWh_per_kWp_day"], d["track_horiz_NS"]["E_d_kWh_per_kWp_day"]
        fy, ty = d["fixed_flat"]["E_y_kWh_per_kWp_year"], d["track_horiz_NS"]["E_y_kWh_per_kWp_year"]
        src = "docs/energy/pvgis_PVcalc_horizNS_vs_flat_guildford.json, E_m (keys fixed_flat, track_horiz_NS)"
    if os.path.exists(f2):
        d = json.load(open(f2))
        ed_f = [d["fixed_flat|fixed"][str(m)] for m in range(1, 13)]
        ed_t = [d["track_horiz_NS|inclined_axis"][str(m)] for m in range(1, 13)]
        if ed_f != list(fixed_d) or ed_t != list(track_d):
            notes.append("The two PVGIS files in docs/energy disagree on E_d: check them.")
        if not os.path.exists(f1):
            fixed_d, track_d, use_em = ed_f, ed_t, False
            src = ("docs/energy/pvgis_Ed_per_kWp_guildford.json, E_d (keys 'fixed_flat|fixed', "
                   "'track_horiz_NS|inclined_axis')")
    if use_em:
        fixed = [panel_wp * e / n for e, n in zip(fixed_m, DAYS)]
        track = [panel_wp * e / n for e, n in zip(track_m, DAYS)]
    else:
        fixed = [panel_wp * e for e in fixed_d]
        track = [panel_wp * e for e in track_d]
    year_f = sum(a * b for a, b in zip(fixed, DAYS)) / 1000.0
    year_t = sum(a * b for a, b in zip(track, DAYS)) / 1000.0
    ed_year_f = panel_wp * sum(a * b for a, b in zip(fixed_d, DAYS)) / 1000.0
    ed_year_t = panel_wp * sum(a * b for a, b in zip(track_d, DAYS)) / 1000.0
    budget = [t - f for t, f in zip(track, fixed)]
    i_min = min(range(12), key=lambda i: budget[i])
    rep = {
        "series": src, "panel_wp": panel_wp,
        "fixed_kwh_yr": year_f, "tracked_kwh_yr": year_t, "gain_pct": 100 * (year_t / year_f - 1),
        "fixed_kwh_yr_from_E_y": panel_wp * fy / 1000.0, "tracked_kwh_yr_from_E_y": panel_wp * ty / 1000.0,
        "fixed_kwh_yr_from_E_d": ed_year_f, "tracked_kwh_yr_from_E_d": ed_year_t,
        "gain_pct_from_E_d": 100 * (ed_year_t / ed_year_f - 1),
        "dec_budget_wh_day": budget[11], "dec_budget_mw": budget[11] / 24.0 * 1000.0,
        "dec_budget_wh_day_from_E_d": panel_wp * (track_d[11] - fixed_d[11]),
        "dec_gain_pct": 100 * (track[11] / fixed[11] - 1), "jun_gain_pct": 100 * (track[5] / fixed[5] - 1),
        "smallest_budget_month": MONTHS[i_min], "report_values": dict(LA),
    }
    rep["reproduces"] = {
        "fixed_kwh_yr": abs(year_f - LA["fixed_kwh_yr"]) <= REPRO_TOL["kwh_yr"],
        "tracked_kwh_yr": abs(year_t - LA["tracked_kwh_yr"]) <= REPRO_TOL["kwh_yr"],
        "gain_pct": abs(rep["gain_pct"] - LA["gain_pct"]) <= REPRO_TOL["gain_pp"],
        "dec_budget_wh_day": abs(budget[11] - LA["dec_budget_wh_day"]) <= REPRO_TOL["wh_day"],
    }
    rep["all_reproduced"] = all(rep["reproduces"].values())
    # the December tracked value that WOULD give the report's budget, for the discrepancy note
    rep["dec_tracked_kwh_per_kwp_day_implied_by_report"] = (LA["dec_budget_wh_day"] + fixed[11]) / panel_wp
    rep["dec_tracked_kwh_per_kwp_day_pvgis"] = track[11] / panel_wp
    return {"fixed_wh_day": fixed, "track_wh_day": track, "budget_wh_day": budget,
            "budget_mw": [b / 24.0 * 1000.0 for b in budget], "check": rep, "notes": notes}


def monthly_net(pv, p_use_mw):
    """Net gain (%) per month and for the year with a constant own use of p_use_mw for 24 h a day."""
    e_use = p_use_mw * 24.0 / 1000.0
    net = [100.0 * (t - f - e_use) / f for t, f in zip(pv["track_wh_day"], pv["fixed_wh_day"])]
    yf = sum(f * n for f, n in zip(pv["fixed_wh_day"], DAYS))
    yt = sum(t * n for t, n in zip(pv["track_wh_day"], DAYS))
    return {"p_use_mw": p_use_mw, "e_use_wh_day": e_use, "net_pct": net,
            "year_net_pct": 100.0 * (yt - yf - e_use * 365) / yf,
            "gain_months": [MONTHS[i] for i in range(12) if net[i] >= 0],
            "loss_months": [MONTHS[i] for i in range(12) if net[i] < 0]}


def verdict(p, u, budget):
    """Measured mean p +/- u against a budget: 'below', 'above' or 'not resolved' (interval straddles it)."""
    if p is None or budget is None:
        return None
    u = u or 0.0
    return "below" if p + u < budget else ("above" if p - u > budget else "not resolved")


def model_comparison(states, pv, offset_ma=None):
    by = {s["key"]: s for s in states}
    head = None
    for key, why in (("tracking", "all used minutes of the tracking runs (2PP)"),
                     ("state_%d" % STATE_IDLE, "run %d (servo powered and idle): there is no tracking run"
                      % STATE_IDLE),
                     ("fixed", "the fixed runs: there is no tracking run and no run %d" % STATE_IDLE)):
        if key in by and by[key]["use"]["mean"] is not None:
            head = (by[key], why)
            break
    if head is None:
        return None
    s, why = head
    p = s["use"]["mean"]
    n_ch = sum(1 for k in ("ard", "mot", "sen") if s[k]["mean"] is not None) or 3
    u_a = (s["use"]["sd"] / math.sqrt(s["use"]["n"])) if s["use"]["sd"] is not None else None
    u_b = type_b_mw(p, s["V"], n_ch, offset_ma)
    u_c = math.hypot(u_a or 0.0, u_b)
    big_u = 2.0 * u_c
    out = {"scope": why, "p_use_mw": p, "n_minutes": s["use"]["n"], "ci95_typeA_mw": s["use"]["ci95"],
           "u_typeA_mw": u_a, "u_typeB_mw": u_b, "u_c_mw": u_c, "U_k2_mw": big_u,
           "e_use_wh_day": p * 24 / 1000.0, "offset_ma_assumed": INA["offset_ma"] if offset_ma is None else offset_ma,
           "scenarios": [{"id": i, "label": lab, "model_mw": mw, "measured_over_model": p / mw}
                         for i, lab, mw in LA_SCENARIOS]}
    out["closest_scenario"] = min(out["scenarios"], key=lambda x: abs(math.log(x["measured_over_model"])))["id"]
    out["dec_budget_report"] = {"mw": LA["dec_budget_mw"], "ratio": p / LA["dec_budget_mw"],
                                "verdict": verdict(p, big_u, LA["dec_budget_mw"])}
    b = pv["check"]["dec_budget_mw"]
    out["dec_budget_pvgis"] = {"mw": b, "ratio": p / b, "verdict": verdict(p, big_u, b)}
    cases = [("measured", "as measured: " + why, p, big_u)]
    servo = None
    for key in ("state_%d" % STATE_IDLE, "state_%d" % STATE_DISCONNECTED, "fixed", "tracking_still", "tracking"):
        if key in by and by[key]["mot"]["mean"] is not None:
            servo = (by[key]["mot"], key)
            break
    if servo:
        sm, key = servo
        u_s = 2.0 * math.hypot((sm["sd"] / math.sqrt(sm["n"])) if sm["sd"] is not None else 0.0,
                               type_b_mw(sm["mean"], s["V"], 1, offset_ma))
        out["servo_standby"] = {"mw": sm["mean"], "U_k2_mw": u_s, "from": key, "model_mw": 100.0,
                                "wh_day": sm["mean"] * 24 / 1000.0}
        cases.append(("servo_only", "servo cannot hold unpowered: measured servo standby, always on, nothing else",
                      sm["mean"], u_s))
        cases.append(("servo_plus_c", "servo always on (measured) + electronics of model (c), 12 mW",
                      sm["mean"] + 12.0, u_s))
        rest = [s[k]["mean"] for k in ("ard", "sen") if s[k]["mean"] is not None]
        if len(rest) == 2:
            cases.append(("servo_gated", "hypothetical self-locking actuator: measured Nano + sensing, servo off",
                          sum(rest), 2.0 * type_b_mw(sum(rest), s["V"], 2, offset_ma)))
    mov, idle, disc = (by.get("state_%d" % r) for r in (STATE_MOVING, STATE_IDLE, STATE_DISCONNECTED))
    if disc and idle and disc["use"]["mean"] is not None and idle["use"]["mean"] is not None:
        out["connection_extra_mw"] = idle["use"]["mean"] - disc["use"]["mean"]
    if mov and idle and mov["use"]["mean"] is not None and idle["use"]["mean"] is not None:
        extra = mov["use"]["mean"] - idle["use"]["mean"]
        out["moving_extra_mw"] = extra
        out["moves_upper_bound_mw"] = max(0.0, extra) * MOVES_PER_DAY * 60.0 / 86400.0
    out["cases"] = []
    for key, label, pc, uc in cases:
        m = monthly_net(pv, pc)
        lo, hi = monthly_net(pv, max(0.0, pc - uc)), monthly_net(pv, pc + uc)
        out["cases"].append({"key": key, "label": label, "p_use_mw": pc, "U_k2_mw": uc, "net_pct": m["net_pct"],
                             "net_pct_low_use": lo["net_pct"], "net_pct_high_use": hi["net_pct"],
                             "year_net_pct": m["year_net_pct"],
                             "year_net_pct_band": [hi["year_net_pct"], lo["year_net_pct"]],
                             "gain_months": m["gain_months"], "loss_months": m["loss_months"],
                             "n_gain_months": len(m["gain_months"]),
                             "n_gain_months_band": [len(hi["gain_months"]), len(lo["gain_months"])],
                             "dec_net_pct": m["net_pct"][11],
                             "dec_net_pct_band": [hi["net_pct"][11], lo["net_pct"][11]]})
    return out


# ------------------------------------------------------------------ the whole analysis
def analyse(records, bad_lines=0, sources=(), positions=None, state_runs=None, ref_runs=REF_RUNS,
            trim_min=TRIM_MIN, min_n=None, min_n_fraction=MIN_N_FRACTION, load_ohm=LOAD_OHM, panel_wp=PANEL_WP,
            offset_ma=None, n_boot=5000, seed=1, drift_correction=True, simulated=False, panel_sign=1.0,
            energy_dir=ENERGY_DIR, input_notes=()):
    positions = dict(positions or POSITIONS_DEG)
    recs, blocks, hyg = clean(records, trim_min, min_n, min_n_fraction, panel_sign)
    hyg["bad_lines"] = bad_lines
    simulated = bool(simulated or any(r["sim"] for r in recs))
    notes = list(input_notes)
    cells, refs = collect(blocks, positions, ref_runs)
    lamp = lamp_stability(refs)
    can_correct = drift_correction and _ref_factor(refs) is not None
    raw = gain_calc(cells)
    res = {"simulated": simulated, "sources": list(sources), "hygiene": hyg, "lamp": lamp, "notes": notes,
           "config": {"positions_deg": {str(k): v for k, v in positions.items()},
                      "state_runs": {str(k): v for k, v in (state_runs or STATE_RUNS).items()},
                      "ref_runs": list(ref_runs), "trim_min": trim_min, "load_ohm": load_ohm, "panel_wp": panel_wp,
                      "hours_per_position": HOURS_PER_POSITION}}
    gain = None
    if raw:
        cor = gain_calc(cells, refs, True) if can_correct else None
        head = cor or raw
        gain = {
            "headline": "drift-corrected" if cor else "uncorrected",
            "gross_gain": head["gain"], "gross_gain_uncorrected": raw["gain"],
            "gross_gain_drift_corrected": cor["gain"] if cor else None,
            "drift_effect_pp": 100 * (cor["gain"] - raw["gain"]) if cor else None,
            "e_fixed_wh": head["sum_fixed"] * HOURS_PER_POSITION / 1000.0,
            "e_track_wh": head["sum_track"] * HOURS_PER_POSITION / 1000.0,
            "n_positions": len(head["positions"]), "current_gain": head["current_gain"],
            "paired_t": paired_t(head), "bootstrap": bootstrap_gain(cells, refs, bool(cor), n_boot, seed),
            "sweeps": {str(k): v for k, v in head["sweeps"].items()},
            "positions": position_table(cells, head, positions), "geometry": geometry(head, positions, load_ohm),
        }
        gs = [v["gain"] for v in head["sweeps"].values() if v["complete"]]
        if len(gs) >= 2:
            st = mean_ci(gs)
            gain["sweep_repeat"] = {"n": st["n"], "mean": st["mean"], "sd": st["sd"], "ci95": st["ci95"]}
        if head["only_fixed"] or head["only_track"]:
            notes.append("Lamp positions without a partner are left out of the gain: fixed only %s, tracking only %s."
                         % (head["only_fixed"] or "none", head["only_track"] or "none"))
        unknown = [p for p in head["positions"] if p not in positions]
        if unknown:
            notes.append("No lamp angle is known for position(s) %s: pass --positions." % unknown)
        if cor is None:
            notes.append("No drift correction: it needs two reference runs (%s), at the start and at the end."
                         % ", ".join(str(r) for r in ref_runs))
        if cor:
            ref_t = [t for t, _ in _ref_points(refs)]
            outside = sorted({k[1] for k, pts in cells.items()
                              if any(t < min(ref_t) or t > max(ref_t) for t, _ in pts)})
            if outside:
                notes.append("Lamp position(s) %s were measured before the first or after the last reference run: "
                             "there the correction uses the nearest reference value, not an interpolation."
                             % outside)
        bs = gain["bootstrap"]
        if bs and lamp["drift_pct"] is not None:
            gain["drift_bound_pp"] = abs(lamp["drift_pct"]) * (1 + head["gain"])
    else:
        notes.append("No lamp position has both a fixed (1PP) and a tracking (2PP) run: no gain can be given.")
    res["gain"] = gain
    res["short_circuit"] = short_circuit_series(blocks, positions, n_boot, seed)
    if res["short_circuit"] and not res["short_circuit"]["from_current_key"]:
        notes.append("Short-circuit series (5PP/6PP): the records carry no panel current, so sqrt(power) was "
                     "used as the current. Check in section 3b that the powers are well above the sensor's step.")
    states = p_use_states(recs, state_runs)
    res["p_use_states"] = states
    pv = load_pvgis(energy_dir, panel_wp)
    notes += pv["notes"]
    res["pvgis"] = {k: pv[k] for k in ("fixed_wh_day", "track_wh_day", "budget_wh_day", "budget_mw", "check")}
    res["model"] = model_comparison(states, pv, offset_ma)
    # warnings that must be read before a number is used
    c = hyg["counts"]
    if hyg["bad_lines"]:
        notes.append("%d damaged or incomplete line(s) were dropped." % hyg["bad_lines"])
    if c["mode_mismatch"]:
        notes.append("%d minute(s) left out: the mode tag does not fit the run id (1PP and 900 must be fixed, 2PP "
                     "tracking). Check the lab notes for those runs." % c["mode_mismatch"])
    if c["low_n"]:
        notes.append("%d minute(s) left out: fewer than %.0f readings in the minute." % (c["low_n"],
                                                                                        hyg["n_threshold"]))
    if hyg["mode_inferred_from_run"]:
        notes.append("%d minute(s) carry no mode tag: the mode was taken from the run id, so the mode check could "
                     "not catch a wrong mode there." % hyg["mode_inferred_from_run"])
    if hyg["records_with_both_trk_and_fix"]:
        notes.append("%d record(s) have both trk and fix (old two-panel format?): the one matching the mode was "
                     "used." % hyg["records_with_both_trk_and_fix"])
    if hyg["negative_panel_minutes"]:
        notes.append("%d used minute(s) have a negative panel power: the panel INA219 may be wired backwards "
                     "(--panel-sign -1)." % hyg["negative_panel_minutes"])
    if hyg["use_not_sum_of_parts"]:
        notes.append("%d record(s): use differs from ard + mot + sen by more than 1 mW." % hyg["use_not_sum_of_parts"])
    if any(b["missing"] for b in hyg["boots"]):
        notes.append("Minutes are missing inside the record (see completeness): fetch them from the board again "
                     "if it is still powered.")
    if len(hyg["boots"]) > 1:
        notes.append("%d boots in the data: the board restarted during the session." % len(hyg["boots"]))
    if lamp["drift_pct"] is not None and abs(lamp["drift_pct"]) > 2.0:
        notes.append("Lamp drift between the reference runs is %.1f %% (more than 2 %%): treat the gain with care."
                     % lamp["drift_pct"])
    if gain and gain["geometry"] and gain["geometry"]["max_load_volts"] and gain["geometry"]["max_load_volts"] > 4.5:
        notes.append("The load voltage reaches %.1f V: near the panel's knee the power no longer follows "
                     "irradiance squared (see the caveats)." % gain["geometry"]["max_load_volts"])
    res["numbers"] = named_numbers(res)
    return res


def named_numbers(res):
    """Flat names -> values for quoting in the report text (None where the data cannot give it)."""
    n = {"simulated": res["simulated"]}
    h = res["hygiene"]
    n["minutes_read"] = h["records"]
    n["minutes_used"] = h["counts"]["ok"]
    n["minutes_handling_run0"] = h["counts"]["run0"]
    n["minutes_trimmed"] = h["counts"]["trimmed"]
    n["minutes_low_n"] = h["counts"]["low_n"]
    n["minutes_mode_mismatch"] = h["counts"]["mode_mismatch"]
    n["lines_damaged"] = h["bad_lines"]
    n["completeness_pct"] = h["completeness_pct"]
    n["lamp_drift_pct"] = res["lamp"]["drift_pct"]
    n["lamp_drift_u95_pct"] = res["lamp"]["drift_u95_pct"]
    g = res["gain"]
    if g:
        n["gross_gain_pct"] = 100 * g["gross_gain"]
        n["gross_gain_basis"] = g["headline"]
        n["gross_gain_uncorrected_pct"] = 100 * g["gross_gain_uncorrected"]
        n["gross_gain_boot_lo_pct"] = 100 * g["bootstrap"]["lo"] if g["bootstrap"] else None
        n["gross_gain_boot_hi_pct"] = 100 * g["bootstrap"]["hi"] if g["bootstrap"] else None
        pt = g["paired_t"]
        n["paired_t"] = pt["t"] if pt else None
        n["paired_df"] = pt["df"] if pt else None
        n["paired_p"] = pt["p_two_sided"] if pt else None
        n["paired_mean_diff_mw"] = pt["mean_diff_mw"] if pt else None
        n["paired_gain_ci_lo_pct"] = 100 * pt["ci95_gain"][0] if pt else None
        n["paired_gain_ci_hi_pct"] = 100 * pt["ci95_gain"][1] if pt else None
        n["E_fixed_Wh"] = g["e_fixed_wh"]
        n["E_track_Wh"] = g["e_track_wh"]
        n["n_positions"] = g["n_positions"]
        n["n_sweeps"] = len(g["sweeps"])
        n["current_gain_pct"] = 100 * g["current_gain"] if g["current_gain"] is not None else None
        geo = g["geometry"]
        sc = res.get("short_circuit")
        if sc and sc["gain"] is not None:
            n["isc_gain_pct"] = 100 * sc["gain"]
            n["isc_gain_boot_lo_pct"] = 100 * sc["bootstrap"]["lo"] if sc["bootstrap"] else None
            n["isc_gain_boot_hi_pct"] = 100 * sc["bootstrap"]["hi"] if sc["bootstrap"] else None
        n["geometric_cos_gain_pct"] = 100 * geo["cos_gain"] if geo else None
        n["geometric_cos2_gain_pct"] = 100 * geo["cos2_gain"] if geo else None
        n["fixed_sweep_exponent"] = geo["exponent"] if geo else None
    for s in res["p_use_states"]:
        n["P_use_%s_mW" % s["key"]] = s["use"]["mean"]
        n["P_use_%s_ci95_mW" % s["key"]] = s["use"]["ci95"]
    m = res["model"]
    if m:
        n["P_use_mW"] = m["p_use_mw"]
        n["P_use_U_k2_mW"] = m["U_k2_mw"]
        n["E_use_Wh_day"] = m["e_use_wh_day"]
        n["P_use_over_dec_budget_report"] = m["dec_budget_report"]["ratio"]
        n["P_use_vs_dec_budget_report"] = m["dec_budget_report"]["verdict"]
        n["P_use_over_dec_budget_pvgis"] = m["dec_budget_pvgis"]["ratio"]
        n["P_use_vs_dec_budget_pvgis"] = m["dec_budget_pvgis"]["verdict"]
        n["closest_model_scenario"] = m["closest_scenario"]
        for c in m["cases"]:
            n["net_year_pct_%s" % c["key"]] = c["year_net_pct"]
            n["net_dec_pct_%s" % c["key"]] = c["dec_net_pct"]
            n["gain_months_%s" % c["key"]] = c["n_gain_months"]
        n["moving_extra_mW"] = m.get("moving_extra_mw")
        n["connection_extra_mW"] = m.get("connection_extra_mw")
        if "servo_standby" in m:
            n["servo_standby_mW"] = m["servo_standby"]["mw"]
            n["servo_standby_Wh_day"] = m["servo_standby"]["wh_day"]
    ck = res["pvgis"]["check"]
    n["pvgis_fixed_kWh_yr"] = ck["fixed_kwh_yr"]
    n["pvgis_tracked_kWh_yr"] = ck["tracked_kwh_yr"]
    n["pvgis_gain_pct"] = ck["gain_pct"]
    n["pvgis_dec_budget_Wh_day"] = ck["dec_budget_wh_day"]
    n["pvgis_dec_budget_mW"] = ck["dec_budget_mw"]
    n["pvgis_reproduces_report"] = ck["all_reproduced"]
    return n


# ------------------------------------------------------------------ figures
W_IN = 16.0 / 2.54
FS = 10.0
INK, MUTED, GRID = "#1a1a1a", "#555555", "#dddddd"
C_TRK, C_FIX = "#0072B2", "#D55E00"                       # Okabe-Ito blue / vermillion
C_NANO, C_SERVO, C_SENS = "#56B4E9", "#E69F00", "#009E73"  # sky blue / orange / bluish green


def _mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": FS, "text.color": INK, "axes.edgecolor": MUTED,
        "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "axes.linewidth": 0.8,
        "savefig.dpi": 300, "figure.dpi": 100, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "legend.frameon": False,
        "legend.fontsize": FS, "xtick.labelsize": FS, "ytick.labelsize": FS, "axes.titlesize": FS + 1,
        "axes.labelsize": FS, "svg.hashsalt": "ast", "hatch.linewidth": 0.6,
    })
    return plt


def _title(text, res):
    return ("SIMULATED - " + text) if res["simulated"] else text


def _save(fig, out_dir, name, problems):
    """Saves PNG (300 dpi) and SVG at exactly 16 cm wide (no tight bounding box) after checking that every
    text is at least 10 pt and inside the figure."""
    import matplotlib.pyplot as plt
    import matplotlib.text
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    fb = fig.bbox
    undrawn = set()
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            lo, hi = sorted(axis.get_view_interval())
            for tick in axis.get_major_ticks() + axis.get_minor_ticks():
                if not lo - 1e-9 <= tick.get_loc() <= hi + 1e-9:
                    undrawn.update((id(tick.label1), id(tick.label2)))
    for t in fig.findobj(matplotlib.text.Text):
        if not (t.get_visible() and t.get_text().strip()) or id(t) in undrawn:
            continue
        if t.get_fontsize() < FS - 1e-6:
            problems.append("%s: text %.1f pt < %g pt: %r" % (name, t.get_fontsize(), FS, t.get_text()))
        bb = t.get_window_extent(renderer)
        if bb.x0 < fb.x0 - 1 or bb.y0 < fb.y0 - 1 or bb.x1 > fb.x1 + 1 or bb.y1 > fb.y1 + 1:
            problems.append("%s: text outside the figure: %r" % (name, t.get_text()[:40]))
    for ext in ("png", "svg"):
        fig.savefig(os.path.join(out_dir, "%s.%s" % (name, ext)), dpi=300,
                    metadata={"Date": None} if ext == "svg" else None)
    plt.close(fig)


def fig_f1(res, out_dir, problems):
    g = res["gain"]
    if not g:
        return None
    plt = _mpl()
    rows = [r for r in g["positions"] if r["fixed"]["n_minutes"] or r["track"]["n_minutes"]]
    known = all(r["angle_deg"] is not None for r in rows)
    rows.sort(key=lambda r: r["angle_deg"] if known else r["position"])
    fig, ax = plt.subplots(figsize=(W_IN, 3.7))
    for name, colour, marker, ls, label in (("fixed", C_FIX, "o", "-", "Fixed (flat)"),
                                            ("track", C_TRK, "s", "--", "Tracking")):
        pts = [(r["angle_deg"] if known else r["position"], r[name]["mean_mw"], r[name]["sd_mw"] or 0.0)
               for r in rows if r[name]["n_minutes"]]
        if pts:
            ax.errorbar([p[0] for p in pts], [p[1] for p in pts], yerr=[p[2] for p in pts], color=colour,
                        marker=marker, linestyle=ls, linewidth=1.6, markersize=6, capsize=4, label=label)
    ax.set_xlabel("Lamp position (° from the panel normal when flat; 15° stands for 1 h)" if known
                  else "Lamp position number")
    ax.set_ylabel("Panel power into %g Ω (mW)" % res["config"]["load_ohm"])
    ax.set_ylim(bottom=0)
    if known:
        ax.set_xticks([r["angle_deg"] for r in rows])
    ax.legend(loc="lower center", ncol=2)
    ax.set_title(_title("Panel power against lamp position: gross gain %+.1f %%" % (100 * g["gross_gain"]), res),
                 loc="left")
    fig.subplots_adjust(left=0.12, right=0.98, top=0.90, bottom=0.16)
    _save(fig, out_dir, "fig_f1_power_vs_position", problems)
    return "fig_f1_power_vs_position"


def fig_f2(res, out_dir, problems):
    states = [s for s in res["p_use_states"] if s["use"]["mean"] is not None
              and (s["key"] in ("tracking", "fixed") or s["key"].startswith("state_"))]
    if not states:
        return None
    plt = _mpl()
    short = {"tracking": "Tracking\nruns", "fixed": "Fixed\nruns"}
    labels = []
    for s in states:
        if s["key"] in short:
            labels.append(short[s["key"]])
        else:
            run_id = int(s["key"].split("_")[1])
            labels.append(STATE_SHORT.get(run_id, "Run\n%d" % run_id))
    fig, ax = plt.subplots(figsize=(W_IN, 3.8))
    x = list(range(len(states)))
    bottom = [0.0] * len(states)
    split = all(s["ard"]["mean"] is not None and s["mot"]["mean"] is not None for s in states)
    if split:
        for key, colour, hatch, lab in (("ard", C_NANO, "", "Nano"), ("mot", C_SERVO, "//", "Servo"),
                                        ("sen", C_SENS, "xx", "Sensing circuit")):
            vals = [max(0.0, s[key]["mean"] or 0.0) for s in states]
            ax.bar(x, vals, bottom=bottom, color=colour, hatch=hatch, edgecolor=INK, linewidth=0.6, width=0.6,
                   label=lab)
            bottom = [b + v for b, v in zip(bottom, vals)]
    else:
        ax.bar(x, [s["use"]["mean"] for s in states], color=C_NANO, edgecolor=INK, linewidth=0.6, width=0.6,
               label="Total (no split in this input)")
    tot = [s["use"]["mean"] for s in states]
    ax.errorbar(x, tot, yerr=[s["use"]["ci95"] or 0.0 for s in states], fmt="none", ecolor=INK, capsize=4,
                linewidth=1.2)
    top = max(tot + [LA["dec_budget_mw"]]) * 1.30
    for xi, s in zip(x, states):
        ax.text(xi, s["use"]["mean"] + (s["use"]["ci95"] or 0.0) + top * 0.015, "%.0f" % s["use"]["mean"],
                ha="center", va="bottom", fontsize=FS)
    ax.axhline(LA["dec_budget_mw"], color=INK, linestyle="--", linewidth=1.4,
               label="December budget, report model: %.0f mW" % LA["dec_budget_mw"])
    b2 = res["pvgis"]["check"]["dec_budget_mw"]
    if abs(b2 - LA["dec_budget_mw"]) > 1.0:
        ax.axhline(b2, color=MUTED, linestyle=":", linewidth=1.6, label="December budget, PVGIS re-check: %.0f mW" % b2)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_xlim(-0.6, len(states) - 0.4)
    ax.set_ylim(0, top)
    ax.set_ylabel("Own use at the 5 V feed (mW)")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=2, columnspacing=1.2, handlelength=2.2)
    ax.set_title(_title("Own use by state (bar: 95 % CI)", res), loc="left")
    fig.subplots_adjust(left=0.11, right=0.98, top=0.91, bottom=0.37)
    _save(fig, out_dir, "fig_f2_puse_by_state", problems)
    return "fig_f2_puse_by_state"


def fig_f3(res, out_dir, problems):
    m = res["model"]
    if not m:
        return None
    plt = _mpl()
    fig, ax = plt.subplots(figsize=(W_IN, 4.1))
    x = list(range(12))
    gross = [100 * (t / f - 1) for t, f in zip(res["pvgis"]["track_wh_day"], res["pvgis"]["fixed_wh_day"])]
    ax.plot(x, gross, color=MUTED, linestyle=":", marker="^", markersize=5, linewidth=1.4,
            label="Gross gain (PVGIS)")
    styles = {"measured": (C_TRK, "-", "o", "As measured: %.0f mW"),
              "servo_plus_c": (C_FIX, "--", "s", "Servo on + model (c): %.0f mW"),
              "servo_gated": (C_SENS, "-.", "D", "Servo off (self-locking): %.0f mW")}
    for c in m["cases"]:
        if c["key"] not in styles:
            continue
        colour, ls, marker, lab = styles[c["key"]]
        ax.plot(x, c["net_pct"], color=colour, linestyle=ls, marker=marker, markersize=5, linewidth=1.6,
                label=lab % c["p_use_mw"])
        if c["key"] == "measured":
            ax.fill_between(x, c["net_pct_high_use"], c["net_pct_low_use"], color=colour, alpha=0.18, linewidth=0,
                            label="Band: measured ± U")
    ax.axhline(0, color=INK, linewidth=1.2, label="Break-even (net gain 0)")
    lo = min(min(c["net_pct_high_use"]) for c in m["cases"] if c["key"] in styles)
    ax.set_ylim(max(lo * 1.08, -400) if lo < 0 else -5, max(gross) * 1.15)
    ax.set_xticks(x)
    ax.set_xticklabels(MONTHS)
    ax.set_ylabel("Net gain over a fixed flat panel (%)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, columnspacing=1.2, handlelength=2.6)
    ax.set_title(_title("Monthly net gain: PVGIS gain minus own use", res), loc="left")
    fig.subplots_adjust(left=0.11, right=0.98, top=0.91, bottom=0.33)
    _save(fig, out_dir, "fig_f3_monthly_net_gain", problems)
    return "fig_f3_monthly_net_gain"


# ------------------------------------------------------------------ results.md
def _f(x, nd=1, sign=False):
    if x is None:
        return "n/a"
    if isinstance(x, float) and not math.isfinite(x):
        return "n/a"
    return ("%+.*f" if sign else "%.*f") % (nd, x)


def _p(p):
    if p is None:
        return "n/a"
    return "< 0.001" if p < 0.001 else "%.3f" % p


def write_markdown(res, figures, initials="AM"):
    L = []
    sim = res["simulated"]
    src = "; ".join(res["sources"]) or "n/a"
    src_caption = ("simulated session (analysis/py/single_panel_sim.py), not a measurement" if sim and not
                   res["sources"] else src + (" (SIMULATED, not a measurement)" if sim else ""))
    L.append("# Single-panel results%s" % (" - " + SIM_BANNER if sim else ""))
    L.append("")
    if sim:
        L.append("> **%s.** Every number and figure below comes from `analysis/py/single_panel_sim.py`. "
                 "Do not quote any of them in the report." % SIM_BANNER)
        L.append("")
    L.append("Made by `analysis/py/single_panel_results.py` from: %s. One panel, run fixed (flat) and tracking "
             "one after the other under the same lamp positions; each lamp position stands for %g h of sun. "
             "Numbers by name are in `results.json` (`numbers`)." % (src, HOURS_PER_POSITION))
    L.append("")
    L.append("## Check these before using any number")
    L.append("")
    for n in (res["notes"] or ["Nothing was flagged."]):
        L.append("- " + n)
    L.append("")

    h = res["hygiene"]
    c = h["counts"]
    L.append("## 1. Data hygiene")
    L.append("")
    L.append("| Item | Value |")
    L.append("|---|---|")
    L.append("| Minute records read | %d (%d duplicate(s) removed, %d damaged line(s) dropped) |"
             % (h["records"], h["duplicates_removed"], h["bad_lines"]))
    L.append("| Used | %d |" % c["ok"])
    L.append("| Left out: handling (run 0) | %d |" % c["run0"])
    L.append("| Left out: first %d minute(s) after each run change | %d |" % (h["trim_min"], c["trimmed"]))
    L.append("| Left out: too few readings in the minute (n < %s; median n = %s) | %d |"
             % (_f(h["n_threshold"], 0), _f(h["n_median"], 0), c["low_n"]))
    L.append("| Left out: mode tag does not fit the run id | %d |" % c["mode_mismatch"])
    L.append("| Completeness (minutes received / span of seq, all boots) | %s %% |" % _f(h["completeness_pct"], 1))
    for b in h["boots"]:
        L.append("| Boot %s | seq %d to %d, %d received, %d missing%s |"
                 % (b["boot"], b["first_seq"], b["last_seq"], b["received"], b["missing"],
                    (" (seq %s)" % ", ".join(str(s) for s in b["missing_seq"])) if b["missing"] else ""))
    L.append("")
    L.append("Completeness counts the minutes between the first and the last record of each boot; minutes lost "
             "before the first or after the last record are not seen.")
    L.append("")
    L.append("| Run | Occurrence | Minutes | Used |")
    L.append("|---|---|---|---|")
    for b in h["blocks"]:
        if b["run"] != HANDLING_RUN:
            L.append("| %d | %s | %d | %d |" % (b["run"], b["occurrence"] or "-", b["minutes"], b["used"]))
    L.append("")

    lamp = res["lamp"]
    L.append("## 2. Lamp stability (reference run %s)" % ", ".join(str(r) for r in res["config"]["ref_runs"]))
    L.append("")
    if lamp["blocks"]:
        L.append("| Reference run | Panel power, mean (mW) | SD (mW) | Minutes |")
        L.append("|---|---|---|---|")
        for i, b in enumerate(lamp["blocks"], 1):
            L.append("| %d | %s | %s | %d |" % (i, _f(b["mean_mw"], 1), _f(b["sd_mw"], 2), b["n"]))
        L.append("")
    if lamp["drift_pct"] is not None:
        L.append("Drift from the first to the last reference run: **%s %%** (± %s %%, 95 %%, from the scatter of "
                 "the minutes) over %s min. This is a drift of the power into the load; in the regime where power "
                 "goes as irradiance squared the lamp itself drifted by about half of it."
                 % (_f(lamp["drift_pct"], 2, True), _f(lamp["drift_u95_pct"], 2), _f(lamp["minutes_apart"], 0)))
    else:
        L.append("Fewer than two reference runs: the lamp drift is **not known** and nothing is corrected.")
    L.append("")

    g = res["gain"]
    L.append("## 3. Fixed against tracking, per lamp position")
    L.append("")
    if g:
        L.append("| Lamp position | Angle (°) | Fixed: mean (mW) | SD | n | Tracking: mean (mW) | SD | n | Ratio |")
        L.append("|---|---|---|---|---|---|---|---|---|")
        for r in g["positions"]:
            L.append("| %d | %s | %s | %s | %d | %s | %s | %d | %s |"
                     % (r["position"], _f(r["angle_deg"], 0, True), _f(r["fixed"]["mean_mw"], 1),
                        _f(r["fixed"]["sd_mw"], 1), r["fixed"]["n_minutes"], _f(r["track"]["mean_mw"], 1),
                        _f(r["track"]["sd_mw"], 1), r["track"]["n_minutes"], _f(r["ratio"], 3)))
        L.append("")
        L.append("Mean = mean of the block means (one block per sweep)%s; SD and n are over all used minutes of "
                 "that position. " % (", after the drift correction" if g["headline"] == "drift-corrected" else ""))
        L.append("")
        bs, pt = g["bootstrap"], g["paired_t"]
        L.append("| Quantity | Value |")
        L.append("|---|---|")
        L.append("| Energy over the sweep, fixed (%d positions x %g h) | %s Wh |"
                 % (g["n_positions"], HOURS_PER_POSITION, _f(g["e_fixed_wh"], 3)))
        L.append("| Energy over the sweep, tracking | %s Wh |" % _f(g["e_track_wh"], 3))
        L.append("| **Gross tracking gain** = ΣE_track / ΣE_fixed − 1 (%s) | **%s %%** |"
                 % (g["headline"], _f(100 * g["gross_gain"], 1, True)))
        if bs:
            L.append("| 95 %% interval, bootstrap over minutes (%d resamples) | %s to %s %% |"
                     % (bs["n_boot"], _f(100 * bs["lo"], 1, True), _f(100 * bs["hi"], 1, True)))
        L.append("| Gain without the drift correction | %s %% |" % _f(100 * g["gross_gain_uncorrected"], 1, True))
        if g["drift_effect_pp"] is not None:
            L.append("| Effect of the drift correction | %s percentage points |" % _f(g["drift_effect_pp"], 2, True))
        if g.get("drift_bound_pp") is not None:
            L.append("| Worst case if the whole drift lay between the fixed and the tracking runs | ± %s percentage "
                     "points |" % _f(g["drift_bound_pp"], 2))
        if pt:
            L.append("| Paired t-test on P_track − P_fixed per position | mean %s mW, t(%d) = %s, p = %s |"
                     % (_f(pt["mean_diff_mw"], 1, True), pt["df"], _f(pt["t"], 2), _p(pt["p_two_sided"])))
            L.append("| 95 %% CI of the mean difference (t distribution) | %s to %s mW |"
                     % (_f(pt["ci95_diff_mw"][0], 1, True), _f(pt["ci95_diff_mw"][1], 1, True)))
            L.append("| The same interval as a gain | %s to %s %% |"
                     % (_f(100 * pt["ci95_gain"][0], 1, True), _f(100 * pt["ci95_gain"][1], 1, True)))
        for k, v in sorted(g["sweeps"].items()):
            L.append("| Sweep %s alone (%d position(s)%s) | %s %% |"
                     % (k, v["positions"], "" if v["complete"] else ", incomplete", _f(100 * v["gain"], 1, True)))
        if g.get("sweep_repeat"):
            sr = g["sweep_repeat"]
            L.append("| Between complete sweeps (n = %d) | mean %s %%, SD %s, 95 %% CI ± %s percentage points |"
                     % (sr["n"], _f(100 * sr["mean"], 1, True), _f(100 * sr["sd"], 2), _f(100 * sr["ci95"], 1)))
        L.append("")
        L.append("Assumptions behind the intervals:")
        L.append("")
        L.append("- **Pairing.** The same panel, load and INA219 channel are used in both modes and the lamp is "
                 "put back at the same positions, so each position is a pair and any scale error of the channel "
                 "cancels in the ratio. The lamp must give the same light in both halves of a pair: section 2 "
                 "checks that.")
        L.append("- **Paired t-test.** The pairs are the lamp positions (sweeps averaged first), n = %s. The test "
                 "asks whether the mean difference over the positions is zero. The differences are not expected to "
                 "be equal (the gain grows with the lamp angle), so their spread is mostly real, the interval is "
                 "wide, and it should be read as conservative. It assumes the differences are roughly normal; "
                 "with n this small that cannot be checked." % (pt["n_pairs"] if pt else "n/a"))
        L.append("- **Bootstrap.** Minutes are resampled inside each block (and inside the reference runs). It "
                 "assumes the minutes of a block are independent readings of a steady value; with only a few "
                 "minutes per block the interval is somewhat too narrow, and slow drifts inside a block make "
                 "it narrower still. It is the repeatability of this lamp set-up, not the uncertainty of a yield.")
        L.append("- **No ANOVA.** With one panel and this few sweeps there is nothing an ANOVA would add; the "
                 "sweep-to-sweep line above is the repeat evidence.")
        L.append("")
    else:
        L.append("No lamp position has both a fixed and a tracking run in this input: **no gain**.")
        L.append("")

    sc = res.get("short_circuit")
    if sc:
        L.append("## 3b. Short-circuit series (runs 5PP fixed, 6PP tracking; load replaced by a short)")
        L.append("")
        if sc["gain"] is None:
            L.append("%d minute(s) found, but no lamp position has both a 5PP and a 6PP run: no gain." % sc["minutes"])
        else:
            L.append("Quantity compared: %s. Panel power in these runs: %s to %s mW."
                     % (sc["quantity"], _f(sc["power_mw_min"], 1), _f(sc["power_mw_max"], 1)))
            L.append("")
            L.append("| Lamp position | Angle (°) | Fixed | n | Tracking | n | Ratio |")
            L.append("|---|---|---|---|---|---|---|")
            for r in sc["positions"]:
                L.append("| %d | %s | %s | %d | %s | %d | %s |"
                         % (r["position"], _f(r["angle_deg"], 0, True), _f(r["fixed"]["mean_mw"], 2),
                            r["fixed"]["n_minutes"], _f(r["track"]["mean_mw"], 2), r["track"]["n_minutes"],
                            _f(r["ratio"], 3)))
            L.append("")
            bs2 = sc["bootstrap"]
            L.append("**Isc-based gain** (Σ I_track / Σ I_fixed − 1, %d positions): **%s %%**%s; cosine geometry "
                     "for these positions: %s %%. This is the gain in light, to set beside the gain in power "
                     "into the load of section 3; it is a separate, shorter series and is not drift-corrected."
                     % (sc["n_positions"], _f(100 * sc["gain"], 1, True),
                        (" (bootstrap 95 %%: %s to %s %%)" % (_f(100 * bs2["lo"], 1, True), _f(100 * bs2["hi"], 1, True)))
                        if bs2 else "", _f(100 * sc["cos_gain"], 1, True) if sc.get("cos_gain") is not None else "n/a"))
            if not sc["from_current_key"]:
                L.append("")
                L.append("The board sends power, not current: √P was used as the current (with a short, P = I² x "
                         "the small resistance left in the loop). That holds only if the short was not touched "
                         "between runs and the powers above are many times the INA219 power step; if they are a "
                         "few mW or less, do not use this figure.")
        L.append("")

    L.append("## 4. Own use (P_use) by state")
    L.append("")
    L.append("| State | Minutes | Nano (mW) | Servo (mW) | Sensing (mW) | Total (mW) |")
    L.append("|---|---|---|---|---|---|")

    def pm(st, nd=1):
        if st["mean"] is None:
            return "n/a"
        return "%s ± %s" % (_f(st["mean"], nd), _f(st["ci95"], nd))
    for s in res["p_use_states"]:
        L.append("| %s | %d | %s | %s | %s | **%s** |" % (s["label"], s["n"], pm(s["ard"]), pm(s["mot"]),
                                                          pm(s["sen"], 2), pm(s["use"])))
    L.append("")
    L.append("Mean ± 95 %% CI (t distribution over the used minutes; minutes next to each other are not fully "
             "independent, so the CI is a lower limit of the real uncertainty). The first minute after each run "
             "change is left out, which also removes the slew to a new lamp position: the cost of moving is read "
             "from run %d, not from the tracking runs. Every run has the page connected except run %d." % (STATE_MOVING, STATE_DISCONNECTED))
    L.append("")

    m = res["model"]
    ck = res["pvgis"]["check"]
    L.append("## 5. Measured against modelled")
    L.append("")
    L.append("### 5.1 PVGIS check (does the repository reproduce the report's Section 3.1?)")
    L.append("")
    L.append("Series used: %s; PVGIS 5.3 PVcalc, Guildford, 14 %% loss, scaled to the %g W panel; "
             "tracked = horizontal north-south axis, fixed = flat." % (ck["series"], ck["panel_wp"]))
    L.append("")
    L.append("| Quantity | Report (3.1) | This script | Reproduced |")
    L.append("|---|---|---|---|")
    yn = lambda k: "yes" if ck["reproduces"][k] else "**no**"   # noqa: E731
    L.append("| Fixed flat, kWh/yr | %.2f | %.3f | %s |" % (LA["fixed_kwh_yr"], ck["fixed_kwh_yr"], yn("fixed_kwh_yr")))
    L.append("| Tracked, kWh/yr | %.2f | %.3f | %s |" % (LA["tracked_kwh_yr"], ck["tracked_kwh_yr"],
                                                         yn("tracked_kwh_yr")))
    L.append("| Yearly gain | +%.1f %% | %+.1f %% | %s |" % (LA["gain_pct"], ck["gain_pct"], yn("gain_pct")))
    L.append("| December extra energy, Wh/day | %.2f | %.2f | %s |" % (LA["dec_budget_wh_day"], ck["dec_budget_wh_day"],
                                                                       yn("dec_budget_wh_day")))
    L.append("| December budget, mW average | %.0f | %.1f | %s |" % (LA["dec_budget_mw"], ck["dec_budget_mw"],
                                                                     yn("dec_budget_wh_day")))
    L.append("")
    if not ck["all_reproduced"]:
        L.append("**Discrepancy, not forced.** The fixed-flat year agrees. The tracked year (%.3f kWh, %+.1f %%) "
                 "and above all December (%.2f Wh/day = %.0f mW, a December gain of %+.0f %%) do not match the "
                 "report's %.2f kWh, +%.1f %% and %.2f Wh/day (%.0f mW). With the 2-decimal E_d table instead of "
                 "E_m the result is %.3f kWh, %+.1f %% and %.2f Wh/day: the same conclusion. The report's "
                 "December budget would need a December tracked yield of %.3f kWh/kWp/day; PVGIS gives %.3f. "
                 "That difference in one month is worth about %.0f Wh of the %.0f Wh gap in the year, so "
                 "December is where the two differ most; the cause cannot be found from the repository (the "
                 "report's own monthly table is needed). Until the group settles it, both budgets are shown "
                 "below; the PVGIS one is the stricter."
                 % (ck["tracked_kwh_yr"], ck["gain_pct"], ck["dec_budget_wh_day"], ck["dec_budget_mw"],
                    ck["dec_gain_pct"], LA["tracked_kwh_yr"], LA["gain_pct"], LA["dec_budget_wh_day"],
                    LA["dec_budget_mw"], ck["tracked_kwh_yr_from_E_d"], ck["gain_pct_from_E_d"],
                    ck["dec_budget_wh_day_from_E_d"], ck["dec_tracked_kwh_per_kwp_day_implied_by_report"],
                    ck["dec_tracked_kwh_per_kwp_day_pvgis"],
                    31 * (LA["dec_budget_wh_day"] - ck["dec_budget_wh_day"]),
                    1000 * (LA["tracked_kwh_yr"] - ck["tracked_kwh_yr"])))
        L.append("")
    if m:
        L.append("### 5.2 Measured own use against the model")
        L.append("")
        L.append("Measured P_use = **%s mW** (%s; n = %d min). Type A (scatter) ± %s mW (95 %%); with the INA219 "
                 "limits (scale %.1f/%.1f/%.1f %%, offset %.1f mA per channel, Type B) the expanded uncertainty "
                 "is **U = %s mW (k = 2)**. As energy: %s Wh/day if drawn 24 h a day."
                 % (_f(m["p_use_mw"], 1), m["scope"], m["n_minutes"], _f(m["ci95_typeA_mw"], 1), INA["i_pct"],
                    INA["v_pct"], INA["shunt_pct"], m["offset_ma_assumed"], _f(m["U_k2_mw"], 1),
                    _f(m["e_use_wh_day"], 2)))
        L.append("")
        L.append("| Model scenario (report Table 3.1) | Model (mW) | Measured / model |")
        L.append("|---|---|---|")
        for s in m["scenarios"]:
            L.append("| (%s) %s | %s | %s |" % (s["id"], s["label"], _f(s["model_mw"], 1),
                                               _f(s["measured_over_model"], 2)))
        L.append("")
        L.append("Closest scenario: (%s). Against the December break-even budget:" % m["closest_scenario"])
        L.append("")
        L.append("| Budget | mW | Measured / budget | Measured ± U is |")
        L.append("|---|---|---|---|")
        L.append("| Report, 1.70 Wh/day | %s | %s | %s the budget |"
                 % (_f(m["dec_budget_report"]["mw"], 0), _f(m["dec_budget_report"]["ratio"], 2),
                    m["dec_budget_report"]["verdict"]))
        L.append("| PVGIS re-check, %s Wh/day | %s | %s | %s the budget |"
                 % (_f(ck["dec_budget_wh_day"], 2), _f(m["dec_budget_pvgis"]["mw"], 1),
                    _f(m["dec_budget_pvgis"]["ratio"], 2), m["dec_budget_pvgis"]["verdict"]))
        L.append("")
        if "moves_upper_bound_mw" in m:
            L.append("Moving: a minute with the servo moving (run %d) costs %s mW more than an idle one (run %d). With "
                     "%d moves a day, each counted as a whole such minute (an upper limit), that adds at most %s mW "
                     "to the daily mean." % (STATE_MOVING, _f(m["moving_extra_mw"], 1, True), STATE_IDLE,
                                             MOVES_PER_DAY, _f(m["moves_upper_bound_mw"], 2)))
            L.append("")
        if "connection_extra_mw" in m:
            L.append("Bluetooth: with the page connected (run %d) the tracker draws %s mW more than with it "
                     "disconnected (run %d). This is the cost of a live connection, not of the radio itself, "
                     "which keeps advertising." % (STATE_IDLE, _f(m["connection_extra_mw"], 1, True),
                                                   STATE_DISCONNECTED))
            L.append("")
        L.append("### 5.3 Monthly net gain = (E_tracked − E_fixed − E_use) / E_fixed")
        L.append("")
        L.append("E_tracked and E_fixed from PVGIS (5.1); E_use = P_use x 24 h. Band = P_use ± U.")
        L.append("")
        L.append("| Month | Budget (mW) | Gross gain | " + " | ".join(c["key"] for c in m["cases"]) + " |")
        L.append("|---|---|---|" + "---|" * len(m["cases"]))
        for i in range(12):
            gross = 100 * (res["pvgis"]["track_wh_day"][i] / res["pvgis"]["fixed_wh_day"][i] - 1)
            cells_ = []
            for c in m["cases"]:
                txt = "%s %%" % _f(c["net_pct"][i], 0, True)
                if c["key"] == "measured":
                    txt += " (%s to %s)" % (_f(c["net_pct_high_use"][i], 0, True), _f(c["net_pct_low_use"][i], 0, True))
                cells_.append(txt)
            L.append("| %s | %s | %s %% | %s |" % (MONTHS[i], _f(res["pvgis"]["budget_mw"][i], 0), _f(gross, 0, True),
                                                  " | ".join(cells_)))
        L.append("| **Year** | | %s %% | %s |" % (_f(ck["gain_pct"], 1, True), " | ".join(
            "**%s %%**" % _f(c["year_net_pct"], 1, True) for c in m["cases"])))
        L.append("")
        L.append("| Case | P_use (mW) | Months with a net gain | Range over the band | Year net | December net |")
        L.append("|---|---|---|---|---|---|")
        for c in m["cases"]:
            L.append("| `%s`: %s | %s ± %s | %d (%s) | %d to %d | %s %% (%s to %s) | %s %% |"
                     % (c["key"], c["label"], _f(c["p_use_mw"], 1), _f(c["U_k2_mw"], 1), c["n_gain_months"],
                        ", ".join(c["gain_months"]) or "none", c["n_gain_months_band"][0], c["n_gain_months_band"][1],
                        _f(c["year_net_pct"], 1, True), _f(c["year_net_pct_band"][0], 1, True),
                        _f(c["year_net_pct_band"][1], 1, True), _f(c["dec_net_pct"], 0, True)))
        L.append("")
        if "servo_standby" in m:
            ss = m["servo_standby"]
            L.append("**The servo cannot hold the panel unpowered** (CO, 2 Dec), so its standby draw is on all day. "
                     "Measured servo standby: **%s ± %s mW** (U, k = 2; from %s) = %s Wh/day; the model assumed "
                     "%.0f mW (20 mA at 5 V). Row `servo_only` is that draw alone, `servo_plus_c` adds the 12 mW "
                     "electronics of scenario (c): the best this servo allows even with a sleeping Nano. Row "
                     "`servo_gated` is what a self-locking actuator (the worm-gear motor of the first BOM) would "
                     "leave: the measured Nano and sensing circuit only."
                     % (_f(ss["mw"], 1), _f(ss["U_k2_mw"], 1), ss["from"], _f(ss["wh_day"], 2), ss["model_mw"]))
            L.append("")
    else:
        L.append("No own-use record in this input: sections 5.2 and 5.3 cannot be filled.")
        L.append("")

    L.append("## 6. Caveats: what these numbers are NOT")
    L.append("")
    L.append("- **A lamp is not the sun.** One lamp at 1.2 m gives a narrow, uneven beam with almost no diffuse "
             "light and a different spectrum. The gain above belongs to this lamp, these positions and this load. "
             "It checks that tracking works and by roughly how much; it is not a yield forecast. Under an "
             "overcast sky (64 % of December light at Guildford is diffuse) a tracker gains little.")
    L.append("- **Into %g Ω, not at the maximum-power point.** With a fixed resistor and dim light the panel acts "
             "as a current source, so P = I²R goes as irradiance **squared**: a 13 %% gain in light reads as about "
             "28 %% in power. The measured ratio is \"into %g Ω\" and overstates what an MPPT load would see; near "
             "the knee of the panel it understates it instead." % (res["config"]["load_ohm"], res["config"]["load_ohm"]))
    if g and g["geometry"]:
        geo = g["geometry"]
        L.append("- **Geometry against measurement.** For these positions pure cosine geometry gives %s %% "
                 "(power proportional to light) and %s %% if power goes as light squared; measured: %s %%. The "
                 "fixed sweep fell off as cos^%s (fit of ln P against ln cos θ; 1 = linear, 2 = squared; diffuse "
                 "light and the lamp's beam shape also enter). The load current (√(P/R), close to the "
                 "short-circuit current and so to the light in the current-source regime) gained %s %%: that is "
                 "the fairer figure to set beside geometry. Highest load voltage: %s V."
                 % (_f(100 * geo["cos_gain"], 1, True), _f(100 * geo["cos2_gain"], 1, True),
                    _f(100 * g["gross_gain"], 1, True), _f(geo["exponent"], 2), _f(100 * g["current_gain"], 1, True),
                    _f(geo["max_load_volts"], 2)))
    L.append("- **1 h per position is a convention.** Seven positions of 15° stand for seven hours around noon on "
             "a clear equinox-like day; the real sun path, the season and the weather are in the PVGIS model "
             "(section 5), not in the lamp test.")
    L.append("- **Sequential, not simultaneous.** Fixed and tracking are measured at different times; the "
             "reference run bounds the lamp drift, but the panel also warms up under the lamp (lower voltage when "
             "hot), which the reference run only partly captures.")
    L.append("- **Own use is a bench figure.** It is the draw at the 5 V feed with the firmware of the day (no "
             "sleep), times 24 h. If the INA219 boards are fed from the Nano's 3V3 pin their own draw is inside "
             "the Nano figure; check the wiring before quoting the split. Without a measured zero offset the "
             "INA219 datasheet limit (2 mA per channel) dominates U: note the three readings with the loads "
             "disconnected and pass --ina-offset-ma.")
    L.append("")

    L.append("## 7. Figures")
    L.append("")
    caps = {
        "fig_f1_power_vs_position": "Panel power into %g Ω against lamp position, panel fixed (flat) and tracking; "
        "points are means, bars ± 1 SD of the minute means. Gross gain over the sweep %s %%."
        % (res["config"]["load_ohm"], _f(100 * g["gross_gain"], 1, True) if g else "n/a"),
        "fig_f2_puse_by_state": "Tracker's own use by state, split into Nano, servo and sensing circuit; bars "
        "are the 95 % CI of the total over minutes. Dashed line: December break-even budget of the report's model "
        "(71 mW); dotted line: the same budget from the PVGIS re-check.",
        "fig_f3_monthly_net_gain": "Monthly net gain over a fixed flat panel: PVGIS gain of a horizontal "
        "north-south axis tracker (5.4 W panel, Guildford) minus the measured own use drawn 24 h a day; band: own "
        "use ± U (k = 2). A month pays for itself where its line is above zero.",
    }
    for i, name in enumerate(figures, 1):
        L.append("![%s](%s.png)" % (name, name))
        L.append("")
        L.append("**Figure F%s.** %s%s Data source: %s. [%s]"
                 % (name.split("_")[1][1:], "SIMULATED DATA. " if sim else "", caps[name], src_caption +
                    ("; PVGIS 5.3 (docs/energy)" if name != "fig_f1_power_vs_position" else ""), initials))
        L.append("")
    if not figures:
        L.append("No figure could be drawn from this input.")
        L.append("")
    L.append("## 8. Named numbers")
    L.append("")
    L.append("`results.json` -> `numbers` holds every value above under a fixed name, for the report text:")
    L.append("")
    L.append("| Name | Value |")
    L.append("|---|---|")
    for k, v in res["numbers"].items():
        L.append("| `%s` | %s |" % (k, ("%.4g" % v) if isinstance(v, float) else ("n/a" if v is None else v)))
    L.append("")
    return "\n".join(L)


# ------------------------------------------------------------------ command line
def _pairs(text, cast):
    out = {}
    for part in (text or "").split(","):
        k, eq, v = part.partition("=")
        if eq:
            out[int(k.strip())] = cast(v.strip())
    return out


def load_inputs(csv_files=(), line_files=(), serial_logs=(), runs_csv=None, sample_ms=SERIAL_SAMPLE_MS):
    records, bad, sources, notes = [], 0, [], []
    for path in csv_files:
        text = open(path, encoding="utf-8", errors="replace").read()
        if "M boot=" in text and "," not in text.splitlines()[0]:
            recs, b = load_m_lines(text)
            kind = "board lines"
        else:
            recs, b, kind = load_csv(text)
            if kind == "thingspeak":
                notes.append("%s is a ThingSpeak export: it has no Nano / servo / sensing split and no reading "
                             "count, so the split and the short-minute check are not available from it."
                             % os.path.basename(path))
        records += recs
        bad += b
        sources.append("%s (%s, %d minutes)" % (os.path.basename(path), kind, len(recs)))
    for path in line_files:
        recs, b = load_m_lines(open(path, encoding="utf-8", errors="replace").read())
        records += recs
        bad += b
        sources.append("%s (board lines, %d minutes)" % (os.path.basename(path), len(recs)))
    for path in serial_logs:
        rt = load_run_times(open(runs_csv, encoding="utf-8").read()) if runs_csv else None
        recs, info = load_serial_log(open(path, encoding="utf-8", errors="replace").read(), rt, sample_ms)
        records += recs
        bad += info["bad_lines"]
        sources.append("%s (serial log, %d readings -> %d minutes)" % (os.path.basename(path), info["samples"],
                                                                      len(recs)))
        notes.append("Serial-log fallback: minutes are 60 s bins of the ~%g ms readings; the mode comes from the "
                     "run id (no mode tag) and 'moved' from a change of Sun_angle.%s"
                     % (sample_ms, "" if info["time_stamped"] else " No time stamps in the log: time was counted "
                        "from the readings at %g ms each." % sample_ms))
        if rt is not None and not info["time_stamped"]:
            notes.append("--runs needs time stamps in the serial log; without them every reading is run 0.")
    return records, bad, sources, notes


def run(args):
    os.makedirs(args.out, exist_ok=True)
    if args.demo:
        sys.path.insert(0, HERE)
        import single_panel_sim as sim
        minutes, _ = sim.simulate(seed=args.seed, faults=True, isc=True)
        lines = sim.to_m_lines(minutes, corrupt_seq=40)
        path = os.path.join(args.out, "simulated_board_lines_SIMULATED.txt")
        with open(path, "w") as f:
            f.write("\n".join(lines) + "\n")
        args.lines = [path]
    records, bad, sources, notes = load_inputs(args.csv or [], args.lines or [], args.serial_log or [], args.runs,
                                               args.sample_ms)
    if not records:
        raise SystemExit("No minute record found in the input (see analysis/SINGLE_PANEL.md for the formats).")
    positions = dict(POSITIONS_DEG)
    positions.update(_pairs(args.positions, float))
    states = dict(STATE_RUNS)
    states.update(_pairs(args.states, str))
    res = analyse(records, bad, sources, positions, states, tuple(args.ref_run or REF_RUNS), args.trim_min,
                  args.min_n, args.min_n_fraction, args.load_ohm, args.panel_wp, args.ina_offset_ma, args.bootstrap,
                  args.seed, not args.no_drift_correction, args.simulated or args.demo, args.panel_sign,
                  input_notes=notes)
    problems, figures = [], []
    if not args.no_figures:
        for fn in (fig_f1, fig_f2, fig_f3):
            name = fn(res, args.out, problems)
            if name:
                figures.append(name)
    res["figures"] = figures
    res["figure_problems"] = problems
    with open(os.path.join(args.out, "results.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    with open(os.path.join(args.out, "results.md"), "w", encoding="utf-8") as f:
        f.write(write_markdown(res, figures, args.initials))
    return res


def build_parser():
    p = argparse.ArgumentParser(description="Single-panel (fixed then tracking) lamp results for Chapter 4.")
    p.add_argument("--csv", action="append", help="Bluetooth page CSV export or ThingSpeak channel-1 CSV export")
    p.add_argument("--lines", action="append", help="text file of board lines 'M boot=...*xx'")
    p.add_argument("--serial-log", action="append", help="fallback: raw serial log of CO's firmware")
    p.add_argument("--runs", help="with --serial-log: CSV 'run,start,end' (HH:MM:SS) instead of '# run N' markers")
    p.add_argument("--sample-ms", type=float, default=SERIAL_SAMPLE_MS, help="serial log without time stamps")
    p.add_argument("--out", required=True, help="output folder")
    p.add_argument("--positions", help="lamp angles by position number, e.g. '8=-60,9=60'")
    p.add_argument("--states", help="extra own-use run ids, e.g. '913=lamp off'")
    p.add_argument("--ref-run", type=int, action="append", help="lamp reference run id (default 900)")
    p.add_argument("--trim-min", type=int, default=TRIM_MIN, help="minutes dropped after each run change")
    p.add_argument("--min-n", type=float, help="fewest readings for a minute to count (default: half the median)")
    p.add_argument("--min-n-fraction", type=float, default=MIN_N_FRACTION)
    p.add_argument("--load-ohm", type=float, default=LOAD_OHM)
    p.add_argument("--panel-wp", type=float, default=PANEL_WP)
    p.add_argument("--ina-offset-ma", type=float, help="measured INA219 zero offset limit (default 2 mA, datasheet)")
    p.add_argument("--panel-sign", type=float, default=1.0, help="-1 if the panel INA219 reads negative")
    p.add_argument("--no-drift-correction", action="store_true")
    p.add_argument("--bootstrap", type=int, default=5000)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--initials", default="AM")
    p.add_argument("--simulated", action="store_true", help="mark every output SIMULATED")
    p.add_argument("--demo", action="store_true", help="run on a simulated session (outputs marked SIMULATED)")
    p.add_argument("--no-figures", action="store_true")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    res = run(args)
    n = res["numbers"]
    print("%s%d minutes used of %d." % ("SIMULATED. " if res["simulated"] else "", n["minutes_used"],
                                         n["minutes_read"]))
    if res["gain"]:
        print("Gross gain %s %% (%s), bootstrap 95 %%: %s to %s %%." % (
            _f(n["gross_gain_pct"], 1, True), n["gross_gain_basis"], _f(n["gross_gain_boot_lo_pct"], 1, True),
            _f(n["gross_gain_boot_hi_pct"], 1, True)))
    if res["model"]:
        print("P_use %s +/- %s mW (U, k = 2)." % (_f(n["P_use_mW"], 1), _f(n["P_use_U_k2_mW"], 1)))
    print("PVGIS reproduces the report's 3.1 numbers: %s." % ("yes" if n["pvgis_reproduces_report"] else "NO, see 5.1"))
    for note in res["notes"]:
        print("  ! " + note)
    for pr in res["figure_problems"]:
        print("  figure: " + pr)
    print("Wrote %s" % os.path.join(args.out, "results.md"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
