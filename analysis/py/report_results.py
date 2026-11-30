#!/usr/bin/env python3
"""
report_results.py - Chapter 4 numbers, tables and figures from channel 1 (AM).

From the one-minute records (ThingSpeak channel 1, a saved feeds.json, or the
dashboard's raw CSV export) it works out, for the report:

  - per run and over all tracking runs: E_trk, E_fix, E_use [Wh];
  - k_cal: the tracked/fixed ratio measured in the calibration runs (ids 900-999,
    both panels fixed side by side), per panel letter on the tracker mount;
  - gross and net gain after dividing E_trk by k_cal, with an uncertainty budget
    and an expanded uncertainty U = 2 u_c (k = 2);
  - P_use by tracker state (TRK, MOV, IDL, ...) against the energy model of
    docs/energy/power_budget.md (acceptance: within +/-20 % of case (a));
  - following error (sun - panel angle), completeness, uploads (from the serial log);

and writes results.json, results.md (tables ready to paste) and report figures
(300 dpi PNG + SVG, 16 cm wide, no text under 10 pt). --fill replaces the
[TBM:key] placeholders of a report draft and writes a filled copy next to the
results (the draft itself is never changed).

Every energy and gain comes from ast_metrics.py (contract v1.5 section 6), the
same code the dashboard and the nightly MATLAB job are checked against.

Examples
  # Thursday's lab, straight from ThingSpeak (channel 1 is public: no key needed)
  python3 analysis/py/report_results.py --since "2026-12-03 09:00" --until "2026-12-03 18:00" \
      --run-label "1=lamp 5 positions" --serial-log bench_2026-12-03.txt \
      --out analysis/results/2026-12-03 --fill docs/report/AM_REPORT_SECTIONS_DRAFT_v4.md
  # from the dashboard's raw CSV export
  python3 analysis/py/report_results.py --csv export.csv --out analysis/results/2026-12-03
  # worked example on simulated data (every output is marked SIMULATED)
  python3 analysis/py/report_results.py --demo --out analysis/results/EXAMPLE_SIMULATED

Times are UTC (the UK is on GMT = UTC until 29 March). A private channel needs
its read key in the environment variable TS_READ_KEY; it is never taken on the
command line, so it does not end up in the shell history.

Uncertainty model (section "Uncertainty" of results.md shows every term):
  G = (E_trk / k) / E_fix - 1     gross gain      F = E_use / E_fix
  N = G - F                       net gain
  - k_cal (Type A): standard error of the tracked/fixed ratio over blocks of
    the calibration run(s); it absorbs the panel difference AND the difference
    between the two INA219 channels, so no INA219 gain term enters G;
  - INA219 + shunt (Type B, rectangular): current error 0.5 %, bus-voltage
    error 0.5 %, shunt tolerance 1 % per channel (TI INA219 datasheet SBOS448G,
    7.5), use channel against fixed channel; enters N only;
  - INA219 offset on P_use (Type B): 200 uV at PGA /8 (INA219A maximum) over a
    0.1 ohm shunt = 2 mA per channel, two channels; enters N only. Measure it
    (`tx ina` with the loads disconnected) and pass --ina-offset-ma to shrink it;
  - resolution: 0.1 mA current LSB (Adafruit 32 V / 2 A calibration);
  - k_cal against light level: with a fixed load the panel ratio can change
    with the light; the slope of the calibration blocks' ratio against their
    power, applied to the tracked panel's level, is a Type B term;
  - repeatability between runs (Type A) for the pooled result.
  U = k u_c with k = t95(nu_eff) from the Welch-Satterthwaite effective degrees
  of freedom (1.96 for many; larger with few runs); 2 u_c is reported too.

Bench practice the numbers depend on (docs/team/BENCH_CARD_2-3DEC.md): end every
run with `tx run 0` before handling anything, and pass the hand-written start
and end times with --trim; pass the zero-check readings with --zero so the
offsets are subtracted; run on the power bank (USB can bypass the sensor); read
`tx status` at the end so the upload counters since boot reach the serial log.

Standard library for the numbers; matplotlib for the figures only.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import statistics
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ast_metrics as am  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
POWER_BUDGET_MD = os.path.join(REPO, "docs", "energy", "power_budget.md")
DEFAULT_CHANNEL = "3578277"
DEFAULT_BASE_URL = "https://api.thingspeak.com"
FEEDS_CAP = 8000                      # ThingSpeak returns at most 8000 entries per request
WINDOW_MS = 4 * am.DAY_MS             # 4 days = 5760 one-minute records, under the cap
WH = am.WH_PER_MW_SAMPLE              # one one-minute sample of 1 mW in Wh
STATE_ORDER = ("TRK", "MOV", "HLD", "IDL", "STW")
REPORT_STATES = ("TRK", "MOV", "IDL")  # order of P_use_mW_by_state in the report: tracking, moving, idle
MODEL_TOLERANCE = 0.20                 # sub-objective AM-1: measurement within +/-20 % of the model
MISMATCH_TOL_PCT = 5.0                 # assumed panel+channel mismatch where a panel has no calibration run
LOAD_OHM = 15.0                        # panel load resistor: panel bus voltage = sqrt(P x R)
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")
INA = {                                # Type B half-widths, TI INA219 datasheet SBOS448G section 7.5
    "i_pct": 0.5,        # current measurement error, max at 25 C
    "v_pct": 0.5,        # bus voltage measurement error, max
    "shunt_pct": 1.0,    # 0.1 ohm shunt tolerance on the breakout
    "offset_ma": 2.0,    # 200 uV (INA219A max, PGA /8) / 0.1 ohm
    "lsb_ma": 0.1,       # current register LSB with the Adafruit 32 V / 2 A calibration
    "use_channels": 2,   # P_use = motor channel + Arduino channel
}
TBM_KEYS = ("E_trk_Wh", "E_fix_Wh", "E_use_Wh", "k_cal", "gross_pct", "gross_u95", "net_pct", "net_u95",
            "P_use_mW_by_state", "P_use_mean_mW", "P_use_u95_mW", "model_ratio", "dec_budget_ratio",
            "breakeven_months", "movement_share_pct", "mae_deg", "completeness_pct", "n_minutes", "n_records",
            "uploads_ok", "first_upload_utc")
RUN_KEYS = ("n_minutes", "E_trk_Wh", "E_fix_Wh", "E_use_Wh", "gross_pct", "gross_u95", "net_pct", "net_u95",
            "k_cal", "mae_deg", "completeness_pct")
SIM_BANNER = "SIMULATED DATA - example only, not a measurement"

# two-sided 95 % Student t factors; between table points interpolate in 1/nu
_T95 = ((1, 12.706), (2, 4.303), (3, 3.182), (4, 2.776), (5, 2.571), (6, 2.447), (7, 2.365), (8, 2.306),
        (9, 2.262), (10, 2.228), (12, 2.179), (15, 2.131), (20, 2.086), (30, 2.042), (60, 2.000), (120, 1.980))


def t95(nu):
    """Two-sided 95 % coverage factor for nu effective degrees of freedom (None/inf -> 1.96)."""
    if nu is None or not math.isfinite(nu) or nu > 120:
        return 1.960
    nu = max(1.0, nu)
    for (n0, t0), (n1, t1) in zip(_T95, _T95[1:]):
        if nu <= n1:
            w = (1 / nu - 1 / n0) / (1 / n1 - 1 / n0)
            return t0 + w * (t1 - t0)
    return 1.960


# ------------------------------------------------------------------ loading

def parse_utc(text):
    """'YYYY-MM-DD[ HH:MM[:SS]]' or ISO with T/Z, as UTC -> ms."""
    s = text.strip().replace("T", " ").rstrip("Z").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return int(datetime.strptime(s, fmt).replace(tzinfo=timezone.utc).timestamp() * 1000)
        except ValueError:
            pass
    raise argparse.ArgumentTypeError("not a UTC time: %r (use YYYY-MM-DD HH:MM)" % text)


def utc_text(ms, fmt="%Y-%m-%d %H:%M UTC"):
    return None if ms is None else datetime.fromtimestamp(ms / 1000, timezone.utc).strftime(fmt)


class ChannelError(RuntimeError):
    pass


def fetch_window(base_url, channel, start_ms, end_ms, read_key=None, cap=FEEDS_CAP, timeout=60):
    """One feeds.json request for [start, end] (both inclusive, whole seconds). Returns the feed list."""
    q = {"start": utc_text(start_ms, "%Y-%m-%d %H:%M:%S"), "end": utc_text(end_ms, "%Y-%m-%d %H:%M:%S"),
         "timezone": "Etc/UTC", "status": "true", "results": str(cap)}
    if read_key:
        q["api_key"] = read_key
    url = "%s/channels/%s/feeds.json?%s" % (base_url.rstrip("/"), channel, urllib.parse.urlencode(q))
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            body = r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        if body.strip() != "-1":
            raise ChannelError("HTTP %d from %s" % (e.code, base_url)) from e
    if body.strip() == "-1":   # ThingSpeak's answer for a private channel without the right read key
        raise ChannelError("channel %s is private: put its read key in the environment variable TS_READ_KEY"
                           % channel)
    try:
        data = json.loads(body)
    except json.JSONDecodeError as e:
        raise ChannelError("the answer from %s is not JSON (starts %r)" % (base_url, body[:60])) from e
    return data.get("feeds") or []


def fetch_channel(channel, since_ms, until_ms, base_url=DEFAULT_BASE_URL, read_key=None, window_ms=WINDOW_MS,
                  cap=FEEDS_CAP, min_window_ms=3_600_000, log=None):
    """All feeds with since <= created_at < until, in windows small enough to stay under the cap.

    A window that comes back full is split in two and read again (ThingSpeak returns the
    newest `cap` entries of a window, so a full window may have lost its oldest entries).
    Entries are merged by entry_id, so the window edges never double-count.
    """
    found = {}
    todo = []
    a = since_ms
    while a < until_ms:
        b = min(until_ms, a + window_ms)
        todo.append((a, b))
        a = b
    todo.reverse()
    while todo:
        a, b = todo.pop()
        feeds = fetch_window(base_url, channel, a, b - 1000, read_key, cap)
        if len(feeds) >= cap and b - a > min_window_ms:
            mid = a + (b - a) // 2
            todo.extend([(mid, b), (a, mid)])
            continue
        if len(feeds) >= cap and log:
            log("warning: %s to %s still returns %d entries; some may be missing" % (utc_text(a), utc_text(b), cap))
        for f in feeds:
            key = f.get("entry_id")
            if key is None:
                key = (f.get("created_at"), f.get("field8"))
            found[key] = f
    return sorted(found.values(), key=lambda f: (str(f.get("created_at")), f.get("entry_id") or 0))


def load_json_feeds(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return data.get("feeds", []) if isinstance(data, dict) else data


def select(entries, since_ms=None, until_ms=None, include_sim=False, runs=None, exclude_runs=None):
    """Filter parsed entries. Returns (kept, dropped_counts)."""
    kept, dropped = [], Counter()
    for e in entries:
        if e["t"] is None:
            dropped["no time"] += 1
        elif since_ms is not None and e["t"] < since_ms:
            dropped["before --since"] += 1
        elif until_ms is not None and e["t"] >= until_ms:
            dropped["after --until"] += 1
        elif e["sim"] and not include_sim:
            dropped["simulated (use --include-sim)"] += 1
        elif runs and e["run"] not in runs and e["run"] != 0:
            dropped["run not in --runs"] += 1
        elif exclude_runs and e["run"] in exclude_runs:
            dropped["run in --exclude-runs"] += 1
        else:
            kept.append(e)
    return kept, dict(dropped)


def parse_trims(items, entries):
    """--trim RUN=HH:MM-HH:MM (UTC; date of the run's first record) or RUN=YYYY-MM-DD HH:MM-HH:MM.

    Returns {run: (start_ms, end_ms)}: only the minutes from start (inclusive) to end (exclusive)
    count for that run; the rest are handling minutes and go to run 0.
    """
    trims = {}
    for it in items or []:
        if "=" not in it:
            raise SystemExit("--trim wants RUN=HH:MM-HH:MM, got %r" % it)
        run_s, span = it.split("=", 1)
        run = int(run_s)
        m = re.match(r"^\s*(?:(\d{4}-\d{2}-\d{2})\s+)?(\d{1,2}:\d{2})\s*-\s*(\d{1,2}:\d{2})\s*$", span)
        if not m:
            raise SystemExit("--trim wants RUN=HH:MM-HH:MM, got %r" % it)
        day = m.group(1)
        if not day:
            first = min((e["t"] for e in entries if e["run"] == run), default=None)
            if first is None:
                raise SystemExit("--trim %s: no records of run %d to take the date from; give the date" % (it, run))
            day = utc_text(first, "%Y-%m-%d")
        start = parse_utc("%s %s" % (day, m.group(2)))
        end = parse_utc("%s %s" % (day, m.group(3)))
        if end <= start:
            end += am.DAY_MS
        trims[run] = (start, end)
    return trims


def apply_trim(entries, trims):
    """Records of a trimmed run outside its window become run 0 (handling minutes)."""
    out = []
    for e in entries:
        w = trims.get(e["run"])
        out.append(dict(e, run=0) if w and not (w[0] <= e["t"] < w[1]) else e)
    return out


def parse_zero(text):
    """--zero use=MA,trk=MA,fix=MA: INA219 readings with no current (bench card zero check), in mA."""
    zero = {}
    for part in (text or "").split(","):
        if not part.strip():
            continue
        k, _, v = part.partition("=")
        k = k.strip().lower()
        if k not in ("use", "trk", "fix") or not v.strip():
            raise SystemExit("--zero wants use=MA,trk=MA,fix=MA, got %r" % text)
        zero[k] = float(v)
    return zero


def apply_zero(entries, zero, r_load=LOAD_OHM):
    """Subtract measured INA219 offsets: P_use - I_use x V_supply; panel P - I x sqrt(P x R_load)."""
    if not zero:
        return entries
    out = []
    for e in entries:
        e = dict(e)
        if zero.get("use") and e["p_use"] is not None:
            v = e["v_supply"] if e["v_supply"] is not None else 5.0
            e["p_use"] = max(0.0, e["p_use"] - zero["use"] * v)
        for key, ch in (("p_trk", "trk"), ("p_fix", "fix")):
            if zero.get(ch) and e[key] is not None and e[key] > 0:
                e[key] = max(0.0, e[key] - zero[ch] * math.sqrt(e[key] / 1000 * r_load))
        out.append(e)
    return out


# ------------------------------------------------------------ serial log

_TS = re.compile(r"^\s*\[?(?:(\d{4}-\d{2}-\d{2})[ T])?(\d{1,2}:\d{2}:\d{2})(?:[.,]\d+)?\]?\s*(?:->|>|:)?\s*")
_UP = re.compile(r"\[tx\] uploaded (\d+) records \(HTTP (\d+), (\d+) ms\)")
_FAIL = re.compile(r"\[tx\] upload failed \(([^,]+), HTTP (-?\d+)\)")
_NTP = re.compile(r"\[tx\] time from NTP: (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})")
_STATUS = re.compile(r"\[tx\] uploads since boot: (\d+) ok \((\d+) records\), (\d+) failed")


def parse_serial_log(text, log_tz="Europe/London", date_hint=None):
    """Upload statistics from one saved serial-monitor log of the data link ([tx] lines).

    Timestamps added by the serial monitor (Arduino IDE "Show timestamp": 'HH:MM:SS.mmm -> ',
    PlatformIO `--filter time`, or a leading date) are read as `log_tz` wall-clock time. The date of
    an undated line comes from the board's 'time from NTP' line (converted to `log_tz`), otherwise from
    `date_hint` ('YYYY-MM-DD', e.g. from the file name); a time that jumps back by more than 12 h is
    taken as the next day. With the USB unplugged the board prints nothing, so the upload lines
    undercount; `tx status` prints the counters since boot ("uploads since boot: N ok ..."), and the
    last such line is kept.
    """
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(log_tz)
    events = []          # (day_offset, hh:mm:ss or None, kind, match)
    day = 0
    prev_s = None
    for line in text.splitlines():
        m = _TS.match(line)
        rest = line[m.end():] if m else line
        stamp = None
        if m and ("[tx]" in rest or m.group(1)):
            stamp = (m.group(1), m.group(2))
            h, mi, se = (int(x) for x in m.group(2).split(":"))
            secs = 3600 * h + 60 * mi + se
            if m.group(1) is None and prev_s is not None and secs < prev_s - 12 * 3600:
                day += 1
            prev_s = secs
        else:
            rest = line
        for kind, rx in (("ntp", _NTP), ("up", _UP), ("fail", _FAIL), ("status", _STATUS)):
            g = rx.search(rest)
            if g:
                events.append((day, stamp, kind, g))
                break
        else:
            if "[tx] batch rejected" in rest:
                events.append((day, stamp, "rejected", None))
            elif "[tx] dropped record" in rest:
                events.append((day, stamp, "dropped", None))
    base = None          # (date, day offset it belongs to)
    for d, stamp, kind, g in events:
        if kind == "ntp":
            local = datetime.strptime(g.group(1), "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).astimezone(tz)
            base = (local.date(), d)
            break
    if base is None and date_hint:
        base = (datetime.strptime(date_hint, "%Y-%m-%d").date(), 0)

    def utc_of(d, stamp):
        if not stamp:
            return None
        if stamp[0]:
            day_s = stamp[0]
        elif base:
            from datetime import timedelta
            day_s = (base[0] + timedelta(days=d - base[1])).strftime("%Y-%m-%d")
        else:
            return None
        local = datetime.strptime("%s %s" % (day_s, stamp[1]), "%Y-%m-%d %H:%M:%S").replace(tzinfo=tz)
        return local.astimezone(timezone.utc)

    out = {"uploads_ok": 0, "uploads_failed": 0, "records_uploaded": 0, "batches_rejected": 0,
           "records_dropped": 0, "fail_reasons": {}, "first_upload_utc": None, "ntp_utc": None,
           "upload_ms_median": None, "timestamps": False, "status": None}
    reasons = Counter()
    durations = []
    first = None
    for d, stamp, kind, g in events:
        if stamp:
            out["timestamps"] = True
        if kind == "ntp":
            out["ntp_utc"] = out["ntp_utc"] or g.group(1) + " UTC"
        elif kind == "up":
            out["uploads_ok"] += 1
            out["records_uploaded"] += int(g.group(1))
            durations.append(int(g.group(3)))
            t = utc_of(d, stamp)
            if t and (first is None or t < first):
                first = t
        elif kind == "fail":
            out["uploads_failed"] += 1
            reasons[g.group(1).strip()] += 1
        elif kind == "status":
            t = utc_of(d, stamp)
            out["status"] = {"uploads_ok": int(g.group(1)), "records_ok": int(g.group(2)),
                             "uploads_failed": int(g.group(3)),
                             "at_utc": t.strftime("%Y-%m-%d %H:%M UTC") if t else None}
        elif kind == "rejected":
            out["batches_rejected"] += 1
        elif kind == "dropped":
            out["records_dropped"] += 1
    out["fail_reasons"] = dict(reasons)
    if durations:
        out["upload_ms_median"] = statistics.median(durations)
    if first:
        out["first_upload_utc"] = first.strftime("%Y-%m-%d %H:%M UTC")
    return out


def parse_serial_logs(paths, log_tz="Europe/London"):
    """Several serial logs (e.g. Wed and Thu) merged. The date of a log without an NTP line is taken
    from a YYYY-MM-DD in its file name. Returns the merged statistics with `uploads_source`."""
    logs = []
    for p in paths:
        with open(p, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        m = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(p))
        s = parse_serial_log(text, log_tz, m.group(1) if m else None)
        s["file"] = os.path.basename(p)
        logs.append(s)
    out = {"uploads_ok": 0, "uploads_failed": 0, "records_uploaded": 0, "batches_rejected": 0,
           "records_dropped": 0, "fail_reasons": {}, "first_upload_utc": None, "ntp_utc": None,
           "upload_ms_median": None, "timestamps": any(s["timestamps"] for s in logs), "status": None,
           "files": [s["file"] for s in logs]}
    reasons = Counter()
    meds = []
    for s in logs:
        for k in ("uploads_ok", "uploads_failed", "records_uploaded", "batches_rejected", "records_dropped"):
            out[k] += s[k]
        reasons.update(s["fail_reasons"])
        if s["first_upload_utc"] and (out["first_upload_utc"] is None or s["first_upload_utc"] < out["first_upload_utc"]):
            out["first_upload_utc"] = s["first_upload_utc"]
        out["ntp_utc"] = out["ntp_utc"] or s["ntp_utc"]
        if s["upload_ms_median"] is not None:
            meds.append(s["upload_ms_median"])
        st = s["status"]
        if st and (out["status"] is None or (st["at_utc"] or "") >= (out["status"]["at_utc"] or "")):
            out["status"] = st
    out["fail_reasons"] = dict(reasons)
    out["upload_ms_median"] = statistics.median(meds) if meds else None
    if out["status"]:
        out["uploads_source"] = "tx status counters since boot (%s)" % (out["status"]["at_utc"] or "time not known")
    else:
        out["uploads_source"] = "upload lines in the serial log, printed only while the USB was connected"
    return out


# ------------------------------------------------------------------ model

def load_model(path=POWER_BUDGET_MD):
    """Consumption cases from docs/energy/power_budget.md: {'a': (name, mW), 'b': ...} or None."""
    try:
        with open(path, encoding="utf-8") as fh:
            md = fh.read()
    except OSError:
        return None
    cases = {}
    for key in ("a", "b", "c", "d"):
        m = re.search(r"\*\*\(%s\) ([^*]+)\*\*: ([0-9.]+) Wh/day \((\d+) mW\)" % key, md)
        if m:
            cases[key] = {"name": m.group(1).strip(), "wh_day": float(m.group(2)), "mW": float(m.group(3))}
    budget = {}
    for m in re.finditer(r"^\| (%s) \|[^|]*\|[^|]*\| \*\*([0-9.]+)\*\* \| \*\*(\d+)\*\* \|" % "|".join(MONTHS),
                         md, re.M):
        budget[m.group(1)] = float(m.group(3))
    if cases and len(budget) == 12:
        cases["monthly_budget_mW"] = budget
    return cases or None


# ------------------------------------------------------------ calibration

def calibration(unique, block_min=None, dark_frac=0.2, r_load=LOAD_OHM):
    """k_cal per panel letter on the tracker mount, from the calibration runs (900-999).

    k = sum(P_trk) / sum(P_fix) over the calibration minutes of that panel letter that have both
    panel powers (energy-weighted ratio). Its standard uncertainty is the standard error of the ratio
    over consecutive blocks of `block_min` minutes inside each run (default: about 8 blocks, 5 to 30
    min each); blocks shorter than 60 % of a block or darker than `dark_frac` of the brightest block are
    left out. With fewer than 2 blocks the minutes are used. Also returned: k per run, blocks that
    stand out from the others (handling minutes?), and the slope of the block ratio against the
    block's fixed-panel power (a fixed load can make k depend on the light level).
    """
    groups = {}
    for e in unique:
        if am.run_kind(e["run"]) == "calibration" and e["p_trk"] is not None and e["p_fix"] is not None:
            groups.setdefault(e["panel"] or "?", []).append(e)
    out = {}
    for panel in sorted(groups):
        es = sorted(groups[panel], key=lambda e: e["t"])
        trk = sum(e["p_trk"] for e in es)
        fix = sum(e["p_fix"] for e in es)
        runs = sorted({e["run"] for e in es})
        c = {"panel": panel, "runs": runs, "n_minutes": len(es), "E_trk_Wh": trk * WH, "E_fix_Wh": fix * WH,
             "offset_sums": offset_sums(es, r_load), "k_cal": None, "u_rel": None, "dof": None, "block_min": None,
             "n_blocks": 0, "blocks": [], "n_sim": sum(1 for e in es if e["sim"]), "method": None,
             "k_by_run": {}, "outliers": [], "slope_per_mW": None, "slope_se": None, "p_fix_mean_mW": None}
        out[panel] = c
        if fix <= 0:
            continue
        k = trk / fix
        c["k_cal"] = k
        for r in runs:
            f = sum(e["p_fix"] for e in es if e["run"] == r)
            if f > 0:
                c["k_by_run"][r] = sum(e["p_trk"] for e in es if e["run"] == r) / f
        bm = block_min or max(5, min(30, len(es) // 8))
        start = {}
        for e in es:
            start.setdefault(e["run"], e["t"])
        blocks = {}
        for e in es:
            key = (e["run"], (e["t"] - start[e["run"]]) // (bm * am.MIN_MS))
            b = blocks.setdefault(key, {"t": e["t"], "trk": 0.0, "fix": 0.0, "n": 0})
            b["trk"] += e["p_trk"]
            b["fix"] += e["p_fix"]
            b["n"] += 1
        full = [b for b in blocks.values() if b["n"] >= 0.6 * bm and b["fix"] > 0]
        bright = max((b["fix"] / b["n"] for b in full), default=0.0)
        used = [b for b in full if b["fix"] / b["n"] >= dark_frac * bright]
        if len(used) >= 2:
            pts = [{"t": b["t"], "ratio": b["trk"] / b["fix"], "p_fix_mW": b["fix"] / b["n"]} for b in used]
            c.update(block_min=bm, method="standard error over %d blocks of %d min" % (len(used), bm))
        else:
            mins = [e for e in es if e["p_fix"] > 0]
            bright = max((e["p_fix"] for e in mins), default=0.0)
            pts = [{"t": e["t"], "ratio": e["p_trk"] / e["p_fix"], "p_fix_mW": e["p_fix"]}
                   for e in mins if e["p_fix"] >= dark_frac * bright]
            c.update(block_min=1, method="standard error over %d single minutes" % len(pts))
        c["blocks"] = pts
        c["n_blocks"] = len(pts)
        ratios = [p["ratio"] for p in pts]
        if len(ratios) >= 2:
            c["u_rel"] = statistics.stdev(ratios) / math.sqrt(len(ratios)) / k
            c["dof"] = len(ratios) - 1
        if len(ratios) >= 4:
            med = statistics.median(ratios)
            mad = statistics.median([abs(r - med) for r in ratios])
            lim = max(5 * 1.4826 * mad, 0.01 * med)
            c["outliers"] = [p for p in pts if abs(p["ratio"] - med) > lim]
        xs = [p["p_fix_mW"] for p in pts]
        if len(pts) >= 3 and min(xs) > 0 and max(xs) / min(xs) > 1.05:
            xm, ym = statistics.fmean(xs), statistics.fmean(ratios)
            sxx = sum((x - xm) ** 2 for x in xs)
            b = sum((x - xm) * (y - ym) for x, y in zip(xs, ratios)) / sxx
            resid = [y - (ym + b * (x - xm)) for x, y in zip(xs, ratios)]
            c["slope_per_mW"] = b
            c["slope_se"] = math.sqrt(sum(r * r for r in resid) / (len(pts) - 2) / sxx) if len(pts) > 2 else None
            c["p_fix_mean_mW"] = xm
    return out


def offset_sums(es, r_load=LOAD_OHM):
    """(S_trk, E_trk, S_fix, E_fix): sums of the panel bus voltage sqrt(P R) [V] and of the power [W] per minute.

    An INA219 current offset I adds I x V to each reading, so a channel's energy is off by the
    fraction I x S / E. S / E = mean sqrt(R / P): largest in dim light.
    """
    st = et = sf = ef = 0.0
    for e in es:
        pt = max(0.0, (e["p_trk"] or 0.0) / 1000)
        pf = max(0.0, (e["p_fix"] or 0.0) / 1000)
        st += math.sqrt(pt * r_load)
        et += pt
        sf += math.sqrt(pf * r_load)
        ef += pf
    return st, et, sf, ef


def decompose(cal):
    """With k measured both ways round (A on the mount, then B): split it into panel and channel parts.

    k_A = (A/B) * c and k_B = (B/A) * c, c = tracked/fixed channel gain, so
    A/B = sqrt(k_A / k_B) and c = sqrt(k_A * k_B).
    """
    a, b = cal.get("A", {}).get("k_cal"), cal.get("B", {}).get("k_cal")
    if not (a and b):
        return None
    return {"panel_ratio_A_over_B": math.sqrt(a / b), "channel_ratio": math.sqrt(a * b)}


# --------------------------------------------------------------- budgets

def _k_for(panel, cal):
    """(k, u_rel, dof, source, calibrated?) for a panel letter on the tracker mount."""
    c = cal.get(panel or "?")
    if c and c["k_cal"]:
        if c["u_rel"] is not None:
            return c["k_cal"], c["u_rel"], c["dof"], "runs %s" % ", ".join(map(str, c["runs"])), True
        return c["k_cal"], MISMATCH_TOL_PCT / 100 / math.sqrt(3), math.inf, \
            "runs %s (too short for a Type A estimate)" % ", ".join(map(str, c["runs"])), True
    return 1.0, MISMATCH_TOL_PCT / 100 / math.sqrt(3), math.inf, "none (k = 1, +/-%g %% assumed)" % MISMATCH_TOL_PCT, \
        False


def ina_rel_u(ina):
    """Standard relative uncertainty of one channel's power (current, bus voltage, shunt), rectangular."""
    return math.sqrt(ina["i_pct"] ** 2 + ina["v_pct"] ** 2 + ina["shunt_pct"] ** 2) / 100 / math.sqrt(3)


def gains_and_budget(rows, cal, ina=INA, v_use=5.0, r_load=LOAD_OHM):
    """Gross and net gain of a set of tracking runs (one run or several pooled) with their budget.

    rows: run summaries (ast_metrics.run_summaries over minutes with all three powers) of tracking
    runs with E_fix > 0, each with "offset_sums". Returns a dict with G, N (fractions), the terms and,
    for each of gross and net: u_c, nu_eff (Welch-Satterthwaite), k = t95(nu_eff) and U = k u_c
    (about 95 % coverage; U2 = 2 u_c for reference). None without rows.
    """
    rows = [r for r in rows if r["e_fix"] > 0]
    if not rows:
        return None
    e_fix = sum(r["e_fix"] for r in rows)
    e_use = sum(r["e_use"] for r in rows)
    e_trk = sum(r["e_trk"] for r in rows)
    n_min = sum(r["n_unique"] for r in rows)
    by_panel = {}
    for r in rows:
        k, u_rel, dof, src, calibrated = _k_for(r["panel"], cal)
        g = by_panel.setdefault(r["panel"] or "?", {"k": k, "u_rel": u_rel, "dof": dof, "src": src,
                                                    "calibrated": calibrated, "e_trk": 0.0, "e_fix": 0.0,
                                                    "n": 0, "off": [0.0] * 4})
        g["e_trk"] += r["e_trk"]
        g["e_fix"] += r["e_fix"]
        g["n"] += r["n_unique"]
        for i, v in enumerate(r.get("offset_sums") or (0.0,) * 4):
            g["off"][i] += v
    e_corr = sum(g["e_trk"] / g["k"] for g in by_panel.values())
    G = e_corr / e_fix - 1
    F = e_use / e_fix
    N = G - F
    terms = []
    for p, g in sorted(by_panel.items()):
        u = g["e_trk"] / g["k"] / e_fix * g["u_rel"]
        terms.append({"source": "k_cal, panel %s on the tracker (%s)" % (p, g["src"]),
                      "type": "A" if g["calibrated"] and math.isfinite(g["dof"]) else "B",
                      "dist": "normal" if math.isfinite(g["dof"]) else "rectangular",
                      "u_gross": u, "u_net": u, "dof": g["dof"]})
    # k measured at the calibration's light level; with a fixed load the panel ratio can change with the
    # level, and the tracked panel works brighter than the calibration average
    u_lvl2, slopes = 0.0, []
    for p, g in sorted(by_panel.items()):
        c = cal.get(p) if g["calibrated"] else None
        if not c or c.get("slope_per_mW") is None or not g["n"]:
            continue
        level = g["off"][1] * 1000 / g["n"] / g["k"]          # mean tracked power in fixed-panel terms, mW
        dk_rel = c["slope_per_mW"] * (level - c["p_fix_mean_mW"]) / g["k"]
        u_lvl2 += (g["e_trk"] / g["k"] / e_fix * dk_rel / math.sqrt(3)) ** 2
        slopes.append("%s: %+.2g /W" % (p, 1000 * c["slope_per_mW"]))
    if slopes:
        u_lvl = math.sqrt(u_lvl2)
        terms.append({"source": "k_cal against light level (slope of the calibration ratio, %s)" % ", ".join(slopes),
                      "type": "B", "dist": "rectangular", "u_gross": u_lvl, "u_net": u_lvl, "dof": math.inf})
    # INA219 offsets on the two panel channels: the same physical channels in the calibration and the
    # tracking runs, so only the difference in S/E between them is left after dividing by k_cal
    a_t = a_f = 0.0
    for p, g in by_panel.items():
        st, et, sf, ef = g["off"]
        if et <= 0 or ef <= 0:
            continue
        c = cal.get(p) if g["calibrated"] else None
        cst, cet, csf, cef = c["offset_sums"] if c else (0.0, 1.0, 0.0, 1.0)
        a_t += g["e_trk"] / g["k"] / e_corr * (st / et - cst / cet)
        a_f += g["e_fix"] / e_fix * (sf / ef - csf / cef)
    u_off_panels = (1 + G) * ina["offset_ma"] / 1000 / math.sqrt(3) * math.hypot(a_t, a_f)
    terms.append({"source": "INA219 offset on the panel channels, left after k_cal (%g mA, %g ohm loads)"
                  % (ina["offset_ma"], r_load), "type": "B", "dist": "rectangular",
                  "u_gross": u_off_panels, "u_net": u_off_panels, "dof": math.inf})
    u_pair = math.sqrt(2) * ina_rel_u(ina)
    terms.append({"source": "INA219 + shunt gain, use channel against fixed channel (%.1f %% each)"
                  % (100 * ina_rel_u(ina)), "type": "B", "dist": "rectangular",
                  "u_gross": 0.0, "u_net": F * u_pair, "dof": math.inf})
    u_off_mw = math.sqrt(ina["use_channels"]) * ina["offset_ma"] * v_use / math.sqrt(3)
    terms.append({"source": "INA219 offset on P_use (%g mA x %d channels at %.2f V)"
                  % (ina["offset_ma"], ina["use_channels"], v_use), "type": "B", "dist": "rectangular",
                  "u_gross": 0.0, "u_net": u_off_mw * n_min * WH / e_fix, "dof": math.inf})
    u_res_mw = ina["lsb_ma"] * v_use / math.sqrt(12)          # per minute, not reduced by averaging (worst case)
    u_res = u_res_mw * math.sqrt(n_min) * WH / e_fix
    terms.append({"source": "resolution (%g mA current LSB)" % ina["lsb_ma"], "type": "B", "dist": "rectangular",
                  "u_gross": math.sqrt(2) * u_res, "u_net": math.sqrt(3) * u_res, "dof": math.inf})
    if len(rows) >= 2:
        gs, ns = [], []
        for r in rows:
            k = _k_for(r["panel"], cal)[0]
            gs.append(r["e_trk"] / k / r["e_fix"] - 1)
            ns.append(gs[-1] - r["e_use"] / r["e_fix"])
        terms.append({"source": "repeatability between %d runs" % len(rows), "type": "A", "dist": "normal",
                      "u_gross": statistics.stdev(gs) / math.sqrt(len(gs)),
                      "u_net": statistics.stdev(ns) / math.sqrt(len(ns)), "dof": len(rows) - 1})

    def combine(key):
        uc = math.sqrt(sum(t[key] ** 2 for t in terms))
        den = sum(t[key] ** 4 / t["dof"] for t in terms if t[key] > 0 and math.isfinite(t["dof"]) and t["dof"] > 0)
        nu = (uc ** 4 / den) if den > 0 else math.inf
        kt = t95(nu)
        return {"u_c": uc, "nu_eff": nu, "k": kt, "U": kt * uc, "U2": 2 * uc}

    return {"G": G, "F": F, "N": N, "E_trk": e_trk, "E_trk_corr": e_corr, "E_fix": e_fix, "E_use": e_use,
            "n_minutes": n_min, "n_runs": len(rows), "terms": terms, "gross": combine("u_gross"),
            "net": combine("u_net"), "k_by_panel": {p: g["k"] for p, g in by_panel.items()},
            "k_info": {p: {"k": g["k"], "u_rel": g["u_rel"], "dof": g["dof"], "calibrated": g["calibrated"]}
                       for p, g in by_panel.items()},
            "calibrated": all(g["calibrated"] for g in by_panel.values())}


# ---------------------------------------------------------- other metrics

def state_order(states):
    rest = sorted(s for s in states if s not in STATE_ORDER and s is not None)
    return [s for s in STATE_ORDER if s in states] + rest + (["?"] if None in states or "?" in states else [])


def p_use_by_state(unique):
    """Mean, SD and share of P_use per tracker state over the given minutes (each minute weighs the same)."""
    groups = {}
    for e in unique:
        if e["p_use"] is not None:
            groups.setdefault(e["state"] or "?", []).append(e["p_use"])
    total_n = sum(len(v) for v in groups.values())
    total_e = sum(sum(v) for v in groups.values())
    out = {}
    for s in state_order(set(groups)):
        v = groups[s]
        out[s] = {"mean_mW": statistics.fmean(v), "sd_mW": statistics.stdev(v) if len(v) > 1 else 0.0,
                  "n_minutes": len(v), "share_pct": 100 * len(v) / total_n,
                  "energy_share_pct": 100 * sum(v) / total_e if total_e else None}
    return out


def pointing(entries):
    """Following error (sun - panel) over tracking-state minutes: MAE, 95th percentile of |error|, errors."""
    errs = [x for x in (am.pointing_error(e) for e in entries) if x is not None]
    if not errs:
        return {"n": 0, "mae_deg": None, "p95_abs_deg": None, "errors": []}
    a = sorted(abs(x) for x in errs)
    return {"n": len(errs), "mae_deg": statistics.fmean(a), "p95_abs_deg": a[min(len(a) - 1, int(0.95 * len(a)))],
            "errors": errs}


def completeness(run_rows, unique, trims=None):
    """Data-link completeness over every run > 0.

    A run trimmed with --trim expects every minute of its window; any other run expects the minutes
    from its first to its last record, so minutes lost at its edges cannot be seen.
    """
    trims = trims or {}
    rows = [r for r in run_rows if r["expected"]]
    if rows:
        got = exp = 0
        for r in rows:
            w = trims.get(r["run"])
            got += r["n_unique"]
            exp += round((w[1] - w[0]) / am.MIN_MS) if w else r["expected"]
        scope = "inside the %d runs (%s)" % (len(rows), "trimmed runs against their whole window, others first to "
                                             "last record" if trims else "first to last record of each run")
        return 100 * got / exp, got, exp, scope
    s = am.summarise(unique)
    if not s["expected"]:
        return None, 0, 0, "no data"
    return s["complete"], s["n_unique"], s["expected"], "first to last record"


# ------------------------------------------------------------ formatting

def fmt_sig(x, n=3):
    """n significant figures, never in exponent form."""
    if x is None:
        return "n/a"
    if x == 0:
        return "0"
    d = n - 1 - math.floor(math.log10(abs(x)))
    v = round(x, d)
    return "%.*f" % (max(d, 0), v) if d > 0 else "%d" % v


def fmt_unc(value, u):
    """(value, u) as text: u rounded to 2 significant figures, value to the same decimal place (GUM 7.2.6).

    The rounding of u is done first, so 0.996 becomes 1.0 (not 1.00). Above 99 both are rounded to the
    tens or coarser. Negative values get a minus sign (U+2212); a value that rounds to zero gets none.
    """
    if value is None:
        return "n/a", "n/a"
    if u is None or not math.isfinite(u) or u <= 0:
        return _minus("%.1f" % value), "n/a"
    e = math.floor(math.log10(u))
    if round(u, 1 - e) >= 10 ** (e + 1):
        e += 1
    dp = 1 - e
    if dp >= 0:
        return _minus("%.*f" % (dp, value)), "%.*f" % (dp, round(u, dp))
    q = 10 ** (-dp)
    return _minus("%d" % (round(value / q) * q)), "%d" % (round(u / q) * q)


def _minus(text):
    """Typographic minus for a negative number; '-0', '-0.0' lose their sign."""
    if text.startswith("-"):
        return text[1:] if float(text) == 0 else "−" + text[1:]
    return text


def fmt_states(by_state):
    return " / ".join("%.0f" % by_state[s]["mean_mW"] if s in by_state else "n/a" for s in REPORT_STATES)


def _runs_are(runs):
    runs = list(runs)
    return ("Run %d is" % runs[0]) if len(runs) == 1 else "Runs %s are" % ", ".join(map(str, runs))


def jsonable(x):
    if isinstance(x, float) and not math.isfinite(x):
        return None
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    return x


# --------------------------------------------------------------- compute

def compute(entries, run_labels=None, serial=None, model=None, ina=INA, block_min=None, not_pooled=None,
            trims=None, r_load=LOAD_OHM):
    """Everything for Chapter 4 from parsed, selected (and trimmed) entries. Returns the results dict.

    not_pooled: run ids shown per run but left out of every pooled figure (gains, P_use by state,
    model check, following error), e.g. a run in another configuration (Wi-Fi off, D9).
    A tracking run with less than half its minutes in a tracking state (lamp off) is a "dark run":
    it is used for consumption only, never for gains.
    Gains and k_cal use only minutes that carry the powers they need; P_use statistics use the
    minutes inside runs (run 0 holds the handling minutes, often with the laptop USB plugged in).
    """
    run_labels = run_labels or {}
    not_pooled = set(not_pooled or ())
    trims = trims or {}
    unique, dups = am.dedupe(entries)
    full = [e for e in unique if e["p_trk"] is not None and e["p_fix"] is not None and e["p_use"] is not None]
    gaps = Counter((e["run"], e["panel"]) for e in unique
                   if e["run"] > 0 and (e["p_trk"] is None or e["p_fix"] is None or e["p_use"] is None))
    rows_all = am.run_summaries(unique)
    rows = am.run_summaries(full)
    for r in rows:
        es = [e for e in full if e["run"] == r["run"] and e["panel"] == r["panel"]]
        r["offset_sums"] = offset_sums(es, r_load)
        r["tracking_share"] = sum(1 for e in es if e["state"] in am.TRACKING_STATES) / len(es) if es else 0.0
    by_key_all = {(r["run"], r["panel"]): r for r in rows_all}
    cal = calibration(unique, block_min, r_load=r_load)
    tests = [r for r in rows if r["kind"] == "test"]
    dark = {(r["run"], r["panel"]) for r in tests if r["tracking_share"] < 0.5 or r["e_fix"] <= 0}
    v_sup = [e["v_supply"] for e in unique if e["v_supply"] is not None]
    v_use = statistics.fmean(v_sup) if v_sup else 5.0
    test_entries = [e for e in unique if am.run_kind(e["run"]) == "test"]
    runs = []
    for r in tests:
        key = (r["run"], r["panel"])
        ra = by_key_all.get(key, r)
        is_dark = key in dark
        b = None if is_dark else gains_and_budget([r], cal, ina, v_use, r_load)
        pt = pointing([e for e in test_entries if e["run"] == r["run"] and e["panel"] == r["panel"]])
        w = trims.get(r["run"])
        expected = round((w[1] - w[0]) / am.MIN_MS) if w else ra["expected"]
        kk = _k_for(r["panel"], cal)
        run = {"run": r["run"], "panel": r["panel"], "label": run_labels.get(r["run"], ""),
               "pooled": r["run"] not in not_pooled and not is_dark, "dark": is_dark, "trimmed": bool(w),
               "n_minutes": r["n_unique"], "n_records": ra["n_unique"], "n_missing_power": gaps.get(key, 0),
               "expected": expected, "completeness_pct": 100 * ra["n_unique"] / expected if expected else None,
               "E_trk_Wh": r["e_trk"], "E_fix_Wh": r["e_fix"], "E_use_Wh": r["e_use"],
               "k_cal": kk[0], "calibrated": kk[4], "gross_raw_pct": r["g_gross"], "mae_deg": pt["mae_deg"],
               "moves": r["moves"], "first_utc": utc_text(r["first"]), "last_utc": utc_text(r["last"]),
               "n_sim": r["n_sim"], "tracking_share": r["tracking_share"],
               "p_use_mean_mW": r["e_use"] / (r["n_unique"] * WH) if r["n_unique"] else None}
        if b:
            run.update(E_trk_corr_Wh=b["E_trk_corr"], gross_pct=100 * b["G"], gross_u95=100 * b["gross"]["U"],
                       net_pct=100 * b["N"], net_u95=100 * b["net"]["U"], budget=b)
        else:
            run.update(E_trk_corr_Wh=None, gross_pct=None, gross_u95=None, net_pct=None, net_u95=None, budget=None)
        runs.append(run)
    pooled_rows = [r for r in tests if r["run"] not in not_pooled and (r["run"], r["panel"]) not in dark]
    overall = gains_and_budget(pooled_rows, cal, ina, v_use, r_load)
    pooled_ids = {r["run"] for r in pooled_rows}
    pt_all = pointing([e for e in test_entries if e["run"] in pooled_ids])
    comp, got, exp, comp_scope = completeness([r for r in rows_all if r["run"] > 0], unique, trims)
    scope = [e for e in unique if e["run"] > 0 and e["run"] not in not_pooled and e["p_use"] is not None]
    by_state = p_use_by_state(scope)
    by_run_state = {}
    for e in unique:
        if e["p_use"] is not None and e["run"] > 0:
            by_run_state.setdefault(e["run"], {}).setdefault(e["state"] or "?", []).append(e["p_use"])
    by_run_state = {r: {s: {"mean_mW": statistics.fmean(v), "n_minutes": len(v)} for s, v in st.items()}
                    for r, st in sorted(by_run_state.items())}
    use_all = [e["p_use"] for e in scope]
    p_use_mean = statistics.fmean(use_all) if use_all else None
    movement_share = None
    if "MOV" in by_state and "TRK" in by_state and use_all:
        extra = max(0.0, by_state["MOV"]["mean_mW"] - by_state["TRK"]["mean_mW"]) * by_state["MOV"]["n_minutes"]
        movement_share = 100 * extra / sum(use_all)
    u_p_use = None
    if p_use_mean is not None:
        u_p_use = math.sqrt((p_use_mean * ina_rel_u(ina)) ** 2 +
                            (math.sqrt(ina["use_channels"]) * ina["offset_ma"] * v_use / math.sqrt(3)) ** 2)
    model_cmp = None
    if model and "a" in model and p_use_mean is not None:
        a = model["a"]["mW"]
        model_cmp = {"case_a_mW": a, "case_a_name": model["a"]["name"],
                     "case_b_mW": model.get("b", {}).get("mW"), "case_b_name": model.get("b", {}).get("name"),
                     "measured_mean_mW": p_use_mean, "measured_u95_mW": 1.96 * u_p_use,
                     "ratio_to_a": p_use_mean / a, "within_tolerance": abs(p_use_mean / a - 1) <= MODEL_TOLERANCE,
                     "tolerance_pct": 100 * MODEL_TOLERANCE}
        if "b" in model:
            lo, hi = sorted((model["a"]["mW"], model["b"]["mW"]))
            model_cmp["in_range_b_to_a"] = lo <= p_use_mean <= hi
        mb = model.get("monthly_budget_mW")
        if mb:
            model_cmp["dec_budget_mW"] = mb["Dec"]
            model_cmp["dec_budget_ratio"] = p_use_mean / mb["Dec"]
            model_cmp["breakeven_months"] = [MONTH_NAMES[i] for i, m in enumerate(MONTHS) if mb[m] > p_use_mean]
    swap = None
    pa = [r for r in pooled_rows if r["panel"] == "A"]
    pb = [r for r in pooled_rows if r["panel"] == "B"]
    if pa and pb:
        ra_ = sum(r["e_trk"] for r in pa) / sum(r["e_fix"] for r in pa)
        rb_ = sum(r["e_trk"] for r in pb) / sum(r["e_fix"] for r in pb)
        swap = {"R_A": ra_, "R_B": rb_, "gross_swap_pct": 100 * (math.sqrt(ra_ * rb_) - 1),
                "note": "panel swap cancels the difference between the panels, not between the two INA219 "
                        "channels; the calibrated figure removes both"}
    breakeven = None
    if overall and overall["E_trk_corr"] > overall["E_fix"]:
        gain_mw = (overall["E_trk_corr"] - overall["E_fix"]) / (overall["n_minutes"] * WH)
        use_mw = overall["E_use"] / (overall["n_minutes"] * WH)
        breakeven = {"gain_mW": gain_mw, "use_mW": use_mw, "scale": use_mw / gain_mw}

    # ------------------------------------------------------------- checks and notes
    notes, warnings = [], []
    sim_n = sum(1 for e in unique if e["sim"])
    if sim_n:
        notes.append("%d of %d records are SIMULATED (s=1): not a measurement." % (sim_n, len(unique)))
    if not tests:
        notes.append("No tracking runs (ids 1-899) in the selection: no gains.")
    if not cal:
        notes.append("No calibration run (ids 900-999): k = 1 and a +/-%g %% mismatch is assumed (Type B)."
                     % MISMATCH_TOL_PCT)
    for p in sorted({r["panel"] or "?" for r in tests} - set(cal)):
        if cal:
            notes.append("Panel %s was on the tracker without its own calibration run: k = 1, +/-%g %% assumed."
                         % (p, MISMATCH_TOL_PCT))
    if "?" in cal and {r["panel"] for r in tests} - {None, "?"}:
        warnings.append("A calibration run has no panel letter (status without p=): its k is not used for the "
                        "runs with panel %s. Was `tx panel` set?" % "/".join(sorted({r["panel"] for r in tests} -
                                                                                   {None, "?"})))
    for p, c in sorted(cal.items()):
        if c["k_cal"] is None:
            warnings.append("Calibration with panel %s on the mount has no light (E_fixed = 0): no k." % p)
            continue
        kr = c["k_by_run"]
        if len(kr) >= 2:
            lo, hi = min(kr.values()), max(kr.values())
            if (hi - lo) / c["k_cal"] > 0.015:
                warnings.append("Calibration runs %s (panel %s on the mount) disagree: k = %s. A forgotten `tx panel` "
                                "after a swap looks like this." % (", ".join(map(str, sorted(kr))), p,
                                                                   ", ".join("%.4f" % kr[r] for r in sorted(kr))))
        for o in c["outliers"]:
            warnings.append("Calibration (panel %s on the mount): the block starting %s reads %.4f against a median "
                            "of %.4f. Handling minutes inside the run? Trim it with --trim RUN=HH:MM-HH:MM." % (
                                p, utc_text(o["t"], "%H:%M UTC"), o["ratio"],
                                statistics.median(b["ratio"] for b in c["blocks"])))
        if c["slope_per_mW"] is not None and c["slope_se"] and abs(c["slope_per_mW"]) > 2 * c["slope_se"]:
            notes.append("Calibration (panel %s): the tracked/fixed ratio changes with the light level (%+.3g per W, "
                         "%.1f standard errors); its effect is in the budget as a Type B term." % (
                             p, 1000 * c["slope_per_mW"], abs(c["slope_per_mW"]) / c["slope_se"]))
    for e_run in sorted({e["run"] for e in unique if e["run"] > 0}):
        uses = [e["p_use"] for e in unique if e["run"] == e_run and e["p_use"] is not None]
        if len(uses) >= 5:
            med = statistics.median(uses)
            low = sum(1 for u in uses if u < 0.5 * med)
            if low:
                warnings.append("Run %d: %d minute(s) with P_use under half the run's median (%.0f mW): laptop USB "
                                "plugged in, or handling? Trim with --trim." % (e_run, low, med))
    for key, n in sorted(gaps.items()):
        notes.append("Run %d: %d minute(s) without one of the three powers (a sensor missing) are left out of the "
                     "energies and gains." % (key[0], n))
    for key in sorted(dark):
        notes.append("Run %d has the lamp off for most minutes (or no fixed-panel energy): used for consumption only, "
                     "not for gains." % key[0])
    missing_np = sorted(r for r in not_pooled if r not in {e["run"] for e in unique})
    if missing_np:
        warnings.append("--not-pooled names run(s) with no records: %s." % ", ".join(map(str, missing_np)))
    if not_pooled - set(missing_np):
        notes.append("%s listed but not pooled (another configuration): left out of the pooled gains, P_use by "
                     "state, the model check and the following error." % _runs_are(sorted(not_pooled - set(missing_np))))
    if trims:
        notes.append("Trimmed to the hand-written times: %s; minutes outside became run 0." % ", ".join(
            "run %d %s-%s" % (r, utc_text(w[0], "%H:%M"), utc_text(w[1], "%H:%M UTC")) for r, w in sorted(trims.items())))
    if overall and overall["n_runs"] < 2:
        notes.append("Only one pooled tracking run: repeatability between runs is not assessed.")
    if pt_all["n"]:
        notes.append("The following error compares the panel with the tracker's own sun estimate from the "
                     "photodiodes, so it is a control error, not an absolute pointing accuracy.")
    notes.append("Lamp tests: the gain depends on the lamp positions chosen; it is not a field (sun) gain.")
    res = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "contract": am.CONTRACT_VERSION,
        "n_records": len(unique), "duplicates_dropped": dups, "n_sim": sim_n, "simulated": sim_n > 0,
        "first_utc": utc_text(unique[0]["t"]) if unique else None,
        "last_utc": utc_text(unique[-1]["t"]) if unique else None,
        "v_supply_mean_V": v_use if v_sup else None, "load_ohm": r_load,
        "calibration": cal, "calibration_split": decompose(cal),
        "runs": runs, "overall": overall, "swap_check": swap, "breakeven": breakeven,
        "pointing": {k: v for k, v in pt_all.items() if k != "errors"},
        "completeness": {"pct": comp, "received": got, "expected": exp, "scope": comp_scope},
        "p_use_by_state": by_state, "p_use_by_run_state": by_run_state,
        "p_use_scope": "minutes inside runs (run 0 left out), not-pooled runs left out",
        "p_use_mean_mW": p_use_mean, "p_use_u95_mW": 1.96 * u_p_use if u_p_use else None,
        "movement_share_pct": movement_share,
        "model": model_cmp, "uploads": serial, "notes": notes, "warnings": warnings,
        "not_pooled": sorted(not_pooled), "trims": {r: [utc_text(a), utc_text(b)] for r, (a, b) in trims.items()},
        "ina": dict(ina), "mismatch_tol_pct": MISMATCH_TOL_PCT,
    }
    res["keys"], res["values"] = report_keys(res)
    return res


def report_keys(res):
    """Flat {key: text} and {key: number} for the [TBM:key] placeholders of the report draft."""
    o = res["overall"]
    keys, vals = {}, {}
    if o:
        vals.update(E_trk_Wh=o["E_trk"], E_fix_Wh=o["E_fix"], E_use_Wh=o["E_use"], n_minutes=o["n_minutes"],
                    gross_pct=100 * o["G"], gross_u95=100 * o["gross"]["U"], net_pct=100 * o["N"],
                    net_u95=100 * o["net"]["U"])
        keys.update(E_trk_Wh=fmt_sig(o["E_trk"]), E_fix_Wh=fmt_sig(o["E_fix"]), E_use_Wh=fmt_sig(o["E_use"]),
                    n_minutes="%d" % o["n_minutes"])
        keys["gross_pct"], keys["gross_u95"] = fmt_unc(100 * o["G"], 100 * o["gross"]["U"])
        keys["net_pct"], keys["net_u95"] = fmt_unc(100 * o["N"], 100 * o["net"]["U"])
        # k_cal: only the values the pooled gains actually used
        parts, kv = [], {}
        for p, ki in sorted(o["k_info"].items()):
            if ki["calibrated"]:
                u = t95(ki["dof"]) * ki["k"] * ki["u_rel"] if ki["u_rel"] else None
                txt = fmt_unc(ki["k"], u)[0] if u else "%.3f" % ki["k"]
            else:
                txt = "1 (no calibration run)"
            parts.append((p, txt))
            kv[p] = ki["k"]
        keys["k_cal"] = parts[0][1] if len(parts) == 1 else " and ".join(
            "%s (panel %s on the tracker)" % (t, p) for p, t in parts)
        vals["k_cal"] = kv
    if res["p_use_by_state"]:
        keys["P_use_mW_by_state"] = fmt_states(res["p_use_by_state"])
        vals["P_use_mW_by_state"] = {s: v["mean_mW"] for s, v in res["p_use_by_state"].items()}
    if res["p_use_mean_mW"] is not None:
        keys["P_use_mean_mW"], keys["P_use_u95_mW"] = fmt_unc(res["p_use_mean_mW"], res["p_use_u95_mW"])
        vals["P_use_mean_mW"], vals["P_use_u95_mW"] = res["p_use_mean_mW"], res["p_use_u95_mW"]
    m = res["model"]
    if m:
        keys["model_ratio"] = "%.2f" % m["ratio_to_a"]
        vals["model_ratio"] = m["ratio_to_a"]
        if "dec_budget_ratio" in m:
            keys["dec_budget_ratio"] = "%.1f" % m["dec_budget_ratio"]
            vals["dec_budget_ratio"] = m["dec_budget_ratio"]
            months = m["breakeven_months"]
            keys["breakeven_months"] = ("every month" if len(months) == 12 else "none" if not months else
                                        months[0] if len(months) == 1 else
                                        ", ".join(months[:-1]) + " and " + months[-1])
            vals["breakeven_months"] = months
    if res["movement_share_pct"] is not None:
        keys["movement_share_pct"] = "%.1f" % res["movement_share_pct"]
        vals["movement_share_pct"] = res["movement_share_pct"]
    if res["pointing"]["mae_deg"] is not None:
        keys["mae_deg"] = "%.1f" % res["pointing"]["mae_deg"]
        vals["mae_deg"] = res["pointing"]["mae_deg"]
    c = res["completeness"]
    if c["pct"] is not None:
        keys["completeness_pct"] = "%.1f" % c["pct"]
        vals["completeness_pct"] = c["pct"]
    keys["n_records"] = "%d" % res["n_records"]
    vals["n_records"] = res["n_records"]
    up = res["uploads"]
    if up:
        if up.get("status"):
            keys["uploads_ok"] = "%d" % up["status"]["uploads_ok"]
            vals["uploads_ok"] = up["status"]["uploads_ok"]
        else:
            # upload lines are printed only while the USB is connected: a lower bound
            keys["uploads_ok"] = "at least %d" % up["uploads_ok"]
            vals["uploads_ok"] = up["uploads_ok"]
        if up["first_upload_utc"]:
            keys["first_upload_utc"] = up["first_upload_utc"]
            vals["first_upload_utc"] = up["first_upload_utc"]
    if "first_upload_utc" not in keys and res["first_utc"]:
        keys["first_upload_utc"] = "%s (time stamp of the first stored record)" % res["first_utc"]
        vals["first_upload_utc"] = res["first_utc"]
    return keys, vals


def run_keys(run):
    """[TBM:key] values for one row of the per-run table."""
    k = {"n_minutes": "%d" % run["n_minutes"], "E_trk_Wh": fmt_sig(run["E_trk_Wh"]),
         "E_fix_Wh": fmt_sig(run["E_fix_Wh"]), "E_use_Wh": fmt_sig(run["E_use_Wh"]),
         "k_cal": "%.3f" % run["k_cal"] if run["calibrated"] else "1 (none)",
         "mae_deg": "n/a" if run["mae_deg"] is None else "%.1f" % run["mae_deg"],
         "completeness_pct": "n/a" if run["completeness_pct"] is None else "%.1f" % run["completeness_pct"]}
    if run["dark"]:
        k.update(gross_pct="n/a (lamp off)", gross_u95="n/a", net_pct="n/a (lamp off)", net_u95="n/a")
    else:
        k["gross_pct"], k["gross_u95"] = fmt_unc(run["gross_pct"], run["gross_u95"])
        k["net_pct"], k["net_u95"] = fmt_unc(run["net_pct"], run["net_u95"])
    return k


# --------------------------------------------------------------- markdown

def _row(cells):
    return "| " + " | ".join(str(c) for c in cells) + " |"


def write_markdown(res, path, source, command):
    o = res["overall"]
    K = res["keys"]
    L = []
    title = "# Chapter 4 results" + (" - SIMULATED EXAMPLE" if res["simulated"] else "")
    L += [title, "", "Generated %s by `analysis/py/report_results.py` (contract v%s)." % (res["generated_utc"],
                                                                                         res["contract"]), ""]
    if res["simulated"]:
        L += ["> **%s.** %d of %d records carry s=1." % (SIM_BANNER, res["n_sim"], res["n_records"]), ""]
    if res["warnings"]:
        L += ["## Check these before using any number", ""] + ["- **%s**" % w for w in res["warnings"]] + [""]
    L += ["- Source: %s" % source, "- Command: `%s`" % command,
          "- Records: %d unique (%d duplicates dropped), %s to %s" % (res["n_records"], res["duplicates_dropped"],
                                                                      res["first_utc"], res["last_utc"]), ""]
    L += ["## Table 4.1 - energy and gain per tracking run", "",
          "Gains use E_trk / k_cal. ± is the expanded uncertainty U = k u_c at about 95 % coverage, with k from the "
          "t-distribution for the effective degrees of freedom (1.96 for many). Per-run U leaves out the scatter "
          "between runs; the pooled row includes it. Minutes = minutes with all three powers.", ""]
    L.append(_row(["Run", "Panel on tracker", "Label", "Minutes", "Complete %", "E_trk (Wh)", "E_fix (Wh)",
                   "E_use (Wh)", "k_cal", "Gross gain (%)", "Net gain (%)", "Following error (deg)"]))
    L.append(_row(["---"] * 12))
    for r in res["runs"]:
        k = run_keys(r)
        tag = "" if r["pooled"] else (" (lamp off)" if r["dark"] else " (not pooled)")
        L.append(_row(["%d%s" % (r["run"], tag), r["panel"] or "?", r["label"] or "", k["n_minutes"],
                       k["completeness_pct"], k["E_trk_Wh"], k["E_fix_Wh"], k["E_use_Wh"], k["k_cal"],
                       "%s ± %s" % (k["gross_pct"], k["gross_u95"]) if not r["dark"] else k["gross_pct"],
                       "%s ± %s" % (k["net_pct"], k["net_u95"]) if not r["dark"] else k["net_pct"], k["mae_deg"]]))
    if o:
        short_k = ", ".join("%s %.4f" % (p, ki["k"]) if ki["calibrated"] else "%s 1 (none)" % p
                            for p, ki in sorted(o["k_info"].items()))
        L.append(_row(["**All**", "", "%d runs pooled" % o["n_runs"], K["n_minutes"], "", K["E_trk_Wh"],
                       K["E_fix_Wh"], K["E_use_Wh"], short_k, "**%s ± %s**" % (K["gross_pct"], K["gross_u95"]),
                       "**%s ± %s**" % (K["net_pct"], K["net_u95"]), K.get("mae_deg", "")]))
    L.append("")
    if res["not_pooled"]:
        L += ["%s not pooled (another configuration)." % _runs_are(res["not_pooled"]), ""]
    L += ["## Calibration (runs 900-999, both panels fixed side by side)", ""]
    if res["calibration"]:
        L.append(_row(["Panel on mount", "Runs (k each)", "Minutes", "k_cal", "U", "Method", "Slope against light"]))
        L.append(_row(["---"] * 7))
        for p, c in sorted(res["calibration"].items()):
            u = t95(c["dof"]) * c["k_cal"] * c["u_rel"] if c["k_cal"] and c["u_rel"] else None
            kv, uv = fmt_unc(c["k_cal"], u) if c["k_cal"] else ("n/a", "n/a")
            slope = ("%+.3g ± %.2g per W" % (1000 * c["slope_per_mW"], 1000 * c["slope_se"])
                     if c["slope_per_mW"] is not None and c["slope_se"] is not None else "n/a")
            L.append(_row([p, ", ".join("%d (%.4f)" % (r, v) for r, v in sorted(c["k_by_run"].items())) or "none",
                           c["n_minutes"], kv, uv, c["method"] or "no light", slope]))
        sp = res["calibration_split"]
        if sp:
            L += ["", "Measured both ways round, k splits into the two panels' ratio A/B = %.4f and the tracked/fixed "
                  "INA219 channel ratio = %.4f." % (sp["panel_ratio_A_over_B"], sp["channel_ratio"])]
    else:
        L.append("No calibration run in the selection.")
    L.append("")
    if o:
        L += ["## Uncertainty budget - all pooled tracking runs", "",
              _row(["Source", "Type", "Distribution", "u, gross (pp)", "u, net (pp)", "dof"]), _row(["---"] * 6)]
        for t in o["terms"]:
            L.append(_row([t["source"], t["type"], t["dist"], "%.3f" % (100 * t["u_gross"]),
                           "%.3f" % (100 * t["u_net"]), "inf" if not math.isfinite(t["dof"]) else t["dof"]]))
        for name in ("gross", "net"):
            b = o[name]
            nu = "inf" if not math.isfinite(b["nu_eff"]) else "%.1f" % b["nu_eff"]
            L.append(_row(["**combined, %s gain**" % name, "", "", "u_c = %.3f" % (100 * b["u_c"]) if name == "gross"
                           else "", "u_c = %.3f" % (100 * b["u_c"]) if name == "net" else "",
                           "nu_eff = %s, k = %.2f" % (nu, b["k"])]))
        L += ["", "Gross gain %s ± %s %%, net gain %s ± %s %% (U = k u_c; with k = 2 instead: ± %.2f and ± %.2f)." % (
            K["gross_pct"], K["gross_u95"], K["net_pct"], K["net_u95"], 100 * o["gross"]["U2"], 100 * o["net"]["U2"]),
            ""]
        if res["swap_check"]:
            s = res["swap_check"]
            L += ["Cross-check without k_cal: geometric mean of the raw ratios with A and with B on the tracker gives "
                  "a gross gain of %.1f %% (R_A = %.4f, R_B = %.4f); %s." % (s["gross_swap_pct"], s["R_A"], s["R_B"],
                                                                              s["note"]), ""]
        if res["breakeven"]:
            b = res["breakeven"]
            L += ["Break-even: tracking added %.1f mW on average and the tracker used %.1f mW, so the panels would "
                  "have to be %.1f times larger (same consumption) for the net gain to reach zero." % (
                      b["gain_mW"], b["use_mW"], b["scale"]), ""]
    L += ["## Consumption by tracker state (P_use, field 3)", "",
          "Scope: %s." % res["p_use_scope"], "",
          _row(["State", "Mean (mW)", "SD (mW)", "Minutes", "Share of minutes (%)", "Share of energy (%)"]),
          _row(["---"] * 6)]
    for s, v in res["p_use_by_state"].items():
        L.append(_row([s, "%.1f" % v["mean_mW"], "%.1f" % v["sd_mW"], v["n_minutes"], "%.1f" % v["share_pct"],
                       "n/a" if v["energy_share_pct"] is None else "%.1f" % v["energy_share_pct"]]))
    if res["p_use_mean_mW"] is not None:
        L += ["", "Mean over these minutes: %s ± %s mW (U at about 95 %%: INA219 gain, shunt and offset)." % (
            K["P_use_mean_mW"], K["P_use_u95_mW"])]
    m = res["model"]
    if m:
        L += ["", "Model (docs/energy/power_budget.md): case (a) %s = %.0f mW%s. Measured / case (a) = %.2f: %s the "
              "±%.0f %% acceptance of sub-objective AM-1." % (
                  m["case_a_name"], m["case_a_mW"], "; case (b) %s = %.0f mW (the 13 Nov firmware with the servo "
                  "switched off between moves)" % (m["case_b_name"], m["case_b_mW"]) if m.get("case_b_mW") else "",
                  m["ratio_to_a"], "inside" if m["within_tolerance"] else "OUTSIDE", m["tolerance_pct"])]
        if "dec_budget_ratio" in m:
            L += ["", "Against the monthly break-even budgets of power_budget.md section 5: %.1f times the December "
                  "budget (%.0f mW); months whose budget exceeds the measured mean: %s." % (
                      m["dec_budget_ratio"], m["dec_budget_mW"], K.get("breakeven_months", "n/a"))]
    if res["movement_share_pct"] is not None:
        L += ["", "Movement (MOV minus TRK, over the MOV minutes) is %.1f %% of the consumption; the rest is drawn "
              "whether or not the panel moves." % res["movement_share_pct"]]
    if res["p_use_by_run_state"]:
        states = state_order({s for v in res["p_use_by_run_state"].values() for s in v})
        L += ["", "By run (bench step D9: compare the Wi-Fi kept on / off runs):", "",
              _row(["Run", "Label"] + ["%s (mW)" % s for s in states]), _row(["---"] * (2 + len(states)))]
        labels = {r["run"]: r["label"] for r in res["runs"]}
        for run, st in res["p_use_by_run_state"].items():
            L.append(_row([run, labels.get(run, "calibration" if am.run_kind(run) == "calibration" else "")] +
                          ["%.1f" % st[s]["mean_mW"] if s in st else "" for s in states]))
    p = res["pointing"]
    L += ["", "## Following error (pooled tracking runs, states TRK/MOV/HLD)", ""]
    if p["n"]:
        L.append("Mean absolute error %.2f deg, 95th percentile of |error| %.1f deg, over %d minutes." % (
            p["mae_deg"], p["p95_abs_deg"], p["n"]))
    else:
        L.append("No minutes with both angles in a tracking state.")
    c = res["completeness"]
    L += ["", "## Data link", "", "- Records stored: %d" % res["n_records"],
          "- Completeness: %s %% (%d of %d minutes, %s)" % ("n/a" if c["pct"] is None else "%.1f" % c["pct"],
                                                         c["received"], c["expected"], c["scope"])]
    up = res["uploads"]
    if up:
        st = up.get("status")
        L += ["- Serial log(s) %s: %d upload lines (%d records), %d failed %s, %d batches rejected, %d records dropped"
              % (", ".join(up.get("files", [])), up["uploads_ok"], up["records_uploaded"], up["uploads_failed"],
                 up["fail_reasons"] or "", up["batches_rejected"], up["records_dropped"])]
        if st:
            L.append("- `tx status` counters since boot (%s): %d uploads ok (%d records), %d failed" % (
                st["at_utc"] or "time not known", st["uploads_ok"], st["records_ok"], st["uploads_failed"]))
        L += ["- uploads_ok taken from: %s" % up.get("uploads_source", "upload lines"),
              "- First upload: %s" % (up["first_upload_utc"] or "no dated upload line in the log(s)"),
              "- Median upload time: %s ms" % (up["upload_ms_median"] if up["upload_ms_median"] is not None else "n/a")]
    else:
        L.append("- No serial log given (--serial-log): uploads_ok not available; first_upload_utc is the time stamp "
                 "of the first stored record.")
    L += ["", "## Notes", ""] + ["- " + n for n in res["notes"]]
    L += ["", "## Values for the report placeholders", "", _row(["Key", "Value"]), _row(["---", "---"])]
    for k in TBM_KEYS:
        L.append(_row(["`[TBM:%s]`" % k, K.get(k, "n/a")]))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


# --------------------------------------------------------------- figures

W_IN = 16.0 / 2.54     # 16 cm on the page
FS = 10.0              # smallest text (pt) at that width
INK, MUTED, GRID = "#1a1a1a", "#555555", "#dddddd"
C_TRK, C_FIX, C_USE = "#0072B2", "#D55E00", "#009E73"   # Okabe-Ito, as docs/figures/make_am_figures.py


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
        "axes.labelsize": FS, "svg.hashsalt": "ast",
    })
    return plt


def _banner(fig, res):
    text = SIM_BANNER if res["simulated"] else "Measured: %s to %s" % (res["first_utc"], res["last_utc"])
    fig.text(0.01, 0.995, text, ha="left", va="top", fontweight="bold" if res["simulated"] else "normal",
             fontsize=FS)


def _save(fig, out_dir, name, problems):
    """Save at exactly 16 cm wide (no tight bounding box), after checking that every text is at least
    10 pt and lies inside the figure, so the sizes hold when the figure is placed at 16 cm."""
    import matplotlib.pyplot as plt
    import matplotlib.text
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    fb = fig.bbox
    undrawn = set()        # tick labels of ticks outside the axis limits exist but are not drawn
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
    paths = []
    for ext in ("png", "svg"):
        p = os.path.join(out_dir, "%s.%s" % (name, ext))
        fig.savefig(p, dpi=300, metadata={"Date": None} if ext == "svg" else None)
        paths.append(p)
    plt.close(fig)
    return paths


def fig_gain_by_run(res, out_dir, problems):
    plt = _mpl()
    runs = [r for r in res["runs"] if r["gross_pct"] is not None]
    o = res["overall"]
    if not runs or not o:
        return []
    fig, axes = plt.subplots(1, 2, figsize=(W_IN, 3.9), sharex=True)
    labels = ["%d" % r["run"] for r in runs] + ["All"]
    xs = list(range(len(runs))) + [len(runs) + 0.6]
    for ax, key, title in ((axes[0], "gross", "Gross gain (%)"), (axes[1], "net", "Net gain (%)")):
        for p, marker in (("A", "o"), ("B", "s")):
            sel = [(x, r) for x, r in zip(xs, runs) if (r["panel"] or "?") == p and r["pooled"]]
            if sel:
                ax.errorbar([x for x, _ in sel], [r["%s_pct" % key] for _, r in sel],
                            yerr=[r["%s_u95" % key] for _, r in sel], fmt=marker, ms=6, color=INK, mfc="white"
                            if p == "B" else INK, ecolor=MUTED, elinewidth=1.2, capsize=3,
                            label="panel %s on tracker" % p)
        other = [(x, r) for x, r in zip(xs, runs) if (r["panel"] or "?") not in ("A", "B") and r["pooled"]]
        if other:
            ax.errorbar([x for x, _ in other], [r["%s_pct" % key] for _, r in other],
                        yerr=[r["%s_u95" % key] for _, r in other], fmt="^", ms=6, color=INK, ecolor=MUTED,
                        capsize=3, label="panel not set")
        apart = [(x, r) for x, r in zip(xs, runs) if not r["pooled"]]
        if apart:
            ax.errorbar([x for x, _ in apart], [r["%s_pct" % key] for _, r in apart],
                        yerr=[r["%s_u95" % key] for _, r in apart], fmt="v", ms=6, color=MUTED, mfc="white",
                        ecolor=MUTED, capsize=3, label="not pooled (other configuration)")
        val = 100 * (o["G"] if key == "gross" else o["N"])
        ax.errorbar([xs[-1]], [val], yerr=[100 * o[key]["U"]], fmt="D", ms=7, color=C_TRK, ecolor=C_TRK,
                    elinewidth=1.6, capsize=4, label="all runs pooled")
        ax.axhline(0, color=MUTED, lw=0.8)
        ax.set_title(title, loc="left")
        ax.set_xticks(xs)
        ax.set_xticklabels(labels)
        ax.set_xlabel("run")
        ax.grid(axis="x", visible=False)
    handles, names = [], []
    for ax in axes:
        for h, n in zip(*ax.get_legend_handles_labels()):
            if n not in names:
                handles.append(h)
                names.append(n)
    fig.legend(handles, names, loc="lower left", bbox_to_anchor=(0.06, 0.06), ncol=2, borderaxespad=0.2)
    fig.text(0.07, 0.01, "Error bars: U, about 95 % (per run without the scatter between runs).", fontsize=FS,
             ha="left", va="bottom")
    fig.subplots_adjust(left=0.09, right=0.98, wspace=0.32, top=0.82, bottom=0.40)
    _banner(fig, res)
    return _save(fig, out_dir, "fig_r1_gain_by_run", problems)


def fig_puse_by_state(res, out_dir, problems):
    plt = _mpl()
    st = res["p_use_by_state"]
    if not st:
        return []
    fig, ax = plt.subplots(figsize=(W_IN, 3.6))
    names = list(st)
    xs = list(range(len(names)))
    means = [st[s]["mean_mW"] for s in names]
    ax.bar(xs, means, width=0.55, color="#9ecae1", edgecolor=C_TRK, linewidth=1.0, zorder=2)
    ax.errorbar(xs, means, yerr=[st[s]["sd_mW"] for s in names], fmt="none", ecolor=INK, elinewidth=1.0, capsize=3,
                zorder=3)
    for x, s in zip(xs, names):
        ax.text(x, st[s]["mean_mW"] + st[s]["sd_mW"], "%.0f" % st[s]["mean_mW"], ha="center", va="bottom",
                fontsize=FS)
    ax.set_xticks(xs)
    ax.set_xticklabels(["%s\n%.0f %% of min" % (s, st[s]["share_pct"]) for s in names])
    m = res["model"]
    top = max(means) * 1.25
    if m:
        a = m["case_a_mW"]
        ax.axhspan(a * (1 - MODEL_TOLERANCE), a * (1 + MODEL_TOLERANCE), color="#eeeeee", zorder=0)
        ax.axhline(a, color=C_FIX, lw=1.6, zorder=1)
        ax.text(len(names) - 0.45, a, "model (a), always\nawake: %.0f mW\n(band ±20 %%)" % a, ha="left",
                va="center", fontsize=FS)
        if m.get("case_b_mW"):
            ax.axhline(m["case_b_mW"], color=C_FIX, lw=1.2, ls=(0, (5, 2)), zorder=1)
            ax.text(len(names) - 0.45, m["case_b_mW"], "model (b), 13 Nov\nbuild, servo off\nbetween moves: %.0f mW"
                    % m["case_b_mW"], ha="left", va="center", fontsize=FS)
        top = max(top, a * 1.3)
    ax.set_ylim(0, top)
    ax.set_xlim(-0.6, len(names) - 0.5)
    ax.set_ylabel("P_use (mW)")
    ax.grid(axis="x", visible=False)
    fig.text(0.01, 0.01, "Bars: mean of the one-minute means; error bars: ±1 SD of the one-minute means.",
             fontsize=FS, ha="left", va="bottom")
    fig.subplots_adjust(left=0.12, right=0.66, top=0.88, bottom=0.22)
    _banner(fig, res)
    return _save(fig, out_dir, "fig_r2_puse_by_state", problems)


def fig_timeseries(res, entries, run_id, out_dir, problems):
    plt = _mpl()
    run = next((r for r in res["runs"] if r["run"] == run_id), None)
    es = sorted((e for e in entries if e["run"] == run_id), key=lambda e: e["t"])
    if not run or not es:
        return []
    t0 = es[0]["t"]
    tm = [(e["t"] - t0) / am.MIN_MS for e in es]
    k = run["k_cal"]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(W_IN, 4.6), sharex=True, gridspec_kw={"height_ratios": [3, 2]})
    a1.plot(tm, [(e["p_trk"] or 0) / k for e in es], color=C_TRK, lw=1.6, label="tracked panel / k_cal")
    a1.plot(tm, [e["p_fix"] or 0 for e in es], color=C_FIX, lw=1.6, ls=(0, (5, 2)), label="fixed panel")
    a1.plot(tm, [e["p_use"] or 0 for e in es], color=C_USE, lw=1.6, ls=(0, (5, 2, 1, 2)), label="tracker use, P_use")
    a1.set_ylabel("power (mW)")
    a1.set_ylim(bottom=0)
    a1.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3, borderaxespad=0.2, handlelength=2.6)
    a2.step(tm, [e["ang_panel"] if e["ang_panel"] is not None else float("nan") for e in es], where="post",
            color=C_TRK, lw=1.6, label="panel (servo)")
    a2.plot(tm, [e["ang_sun"] if e["ang_sun"] is not None else float("nan") for e in es], color=MUTED, lw=1.2,
            ls=(0, (1, 1.5)), label="sun estimate (photodiodes)")
    a2.set_ylabel("angle (deg)")
    a2.set_xlabel("minutes since %s" % utc_text(t0, "%H:%M UTC, %d %b %Y"))
    from matplotlib.ticker import MultipleLocator
    a2.yaxis.set_major_locator(MultipleLocator(15))
    a2.legend(loc="best", ncol=2, fontsize=FS)
    fig.subplots_adjust(left=0.11, right=0.98, hspace=0.12, top=0.84, bottom=0.1)
    fig.text(0.01, 0.955, "Run %d, panel %s on the tracker%s: one-minute means" % (
        run_id, run["panel"] or "?", ", " + run["label"] if run["label"] else ""), ha="left", va="top", fontsize=FS)
    _banner(fig, res)
    return _save(fig, out_dir, "fig_r3_timeseries_run%d" % run_id, problems)


def fig_pointing(res, entries, out_dir, problems, deadband=None):
    plt = _mpl()
    errs = pointing([e for e in entries if am.run_kind(e["run"]) == "test"])["errors"]
    if not errs:
        return []
    fig, ax = plt.subplots(figsize=(W_IN, 3.0))
    a = sorted(abs(x) for x in errs)
    lim = int(min(30, max(6, math.ceil(a[min(len(a) - 1, int(0.99 * len(a)))]) + 2, (deadband or 0) * 2)))
    step = 0.5 if lim <= 8 else 1.0
    edges = [-lim + i * step for i in range(int(2 * lim / step) + 1)]
    clipped = [min(lim - step / 2, max(-lim + step / 2, x)) for x in errs]
    ax.hist(clipped, bins=edges, color="#9ecae1", edgecolor=C_TRK, linewidth=0.8, zorder=2)
    top = ax.get_ylim()[1]
    if deadband:
        for x in (-deadband, deadband):
            ax.axvline(x, color=C_FIX, lw=1.2, ls=(0, (5, 2)))
        ax.text(-deadband - 0.2, top * 0.95, "dead band\n+/-%g deg" % deadband, fontsize=FS, va="top", ha="right")
    p = res["pointing"]
    beyond = sum(1 for x in errs if abs(x) >= lim)
    ax.text(0.99, 0.95, "MAE %.2f deg\nover %d min%s" % (p["mae_deg"], p["n"], "\n%d min beyond +/-%d deg\nin the end bins"
                                                       % (beyond, lim) if beyond else ""),
            transform=ax.transAxes, ha="right", va="top", fontsize=FS)
    ax.set_xlabel("following error, sun estimate - panel angle (deg)")
    ax.set_ylabel("minutes")
    ax.set_xlim(-lim, lim)
    ax.grid(axis="x", visible=False)
    fig.subplots_adjust(left=0.1, right=0.98, top=0.86, bottom=0.17)
    _banner(fig, res)
    return _save(fig, out_dir, "fig_r4_following_error", problems)


def fig_calibration(res, out_dir, problems):
    plt = _mpl()
    cal = {p: c for p, c in res["calibration"].items() if c["k_cal"] and c["blocks"]}
    if not cal:
        return []
    fig, ax = plt.subplots(figsize=(W_IN, 3.0))
    for p, c in sorted(cal.items()):
        marker = "o" if p != "B" else "s"
        t0 = c["blocks"][0]["t"]
        xs = [(b["t"] - t0) / am.MIN_MS for b in c["blocks"]]
        ax.plot(xs, [b["ratio"] for b in c["blocks"]], marker, ms=6, color=INK, mfc="white" if p == "B" else INK,
                ls="none")
        U = t95(c["dof"]) * c["k_cal"] * c["u_rel"] if c["u_rel"] else 0.0
        ax.axhspan(c["k_cal"] - U, c["k_cal"] + U, color="#dcebf7", zorder=0)
        ax.axhline(c["k_cal"], color=C_TRK, lw=1.4)
        kv, uv = fmt_unc(c["k_cal"], U)
        ax.text(max(xs) + 1.5, c["k_cal"], "panel %s on mount:\nk = %s +/- %s" % (p, kv, uv), va="center",
                fontsize=FS)
    ax.set_xlabel("minutes from the start of the calibration run (block start)")
    ax.set_ylabel("tracked / fixed, per block")
    ax.grid(axis="x", visible=False)
    fig.subplots_adjust(left=0.12, right=0.70, top=0.86, bottom=0.17)
    _banner(fig, res)
    return _save(fig, out_dir, "fig_r5_calibration", problems)


def make_figures(res, entries, out_dir, plot_run=None, deadband=None):
    unique, _ = am.dedupe(entries)
    problems, paths = [], []
    paths += fig_gain_by_run(res, out_dir, problems)
    paths += fig_puse_by_state(res, out_dir, problems)
    tracking = [r for r in res["runs"] if r["gross_pct"] is not None]
    if plot_run is None and tracking:
        plot_run = max(tracking, key=lambda r: (r["n_minutes"], -r["run"]))["run"]
    if plot_run is not None:
        paths += fig_timeseries(res, unique, plot_run, out_dir, problems)
    paths += fig_pointing(res, unique, out_dir, problems, deadband)
    paths += fig_calibration(res, out_dir, problems)
    return paths, problems


# ------------------------------------------------------------------ fill

_TBM = re.compile(r"`\[TBM:([A-Za-z0-9_]+)\]`|\[TBM:([A-Za-z0-9_]+)\]")


def fill_draft(text, res):
    """Replace [TBM:key] (with or without its own backticks) by the result's value.

    A table row that holds both [TBM:...] and an '[AM: run ...' cell (any case) is a template row: it
    is repeated once per tracking run with that run's values. Unknown keys stay as they are.
    Returns (filled text, {key: count filled}, {key: count left}).
    """
    filled, left = Counter(), Counter()

    def sub(line, values):
        def one(m):
            k = m.group(1) or m.group(2)
            if k in values:
                filled[k] += 1
                return values[k]
            left[k] += 1
            return m.group(0)
        return _TBM.sub(one, line)

    out = []
    for line in text.splitlines(keepends=True):
        if "[TBM:" in line and line.lstrip().startswith("|") and re.search(r"\[AM: run", line, re.I):
            runs = [r for r in res["runs"] if r["gross_pct"] is not None or r["dark"]]
            if not runs:
                out.append(line)
                continue
            for r in runs:
                note = "lamp off" if r["dark"] else ("not pooled" if not r["pooled"] else "")
                label = "Run %d (panel %s%s%s)" % (r["run"], r["panel"] or "?", ", " + r["label"] if r["label"] else "",
                                                   "; " + note if note else "")
                ln = re.sub(r"`?\[AM: run[^\]]*\]`?", label, line, count=1, flags=re.I)
                out.append(sub(ln, run_keys(r)))
            continue
        out.append(sub(line, res["keys"]) if "[TBM:" in line else line)
    return "".join(out), dict(filled), dict(left)


# ------------------------------------------------------------------- CLI

def parse_labels(items):
    labels = {}
    for it in items or []:
        if "=" not in it:
            raise SystemExit("--run-label wants RUN=text, got %r" % it)
        run, text = it.split("=", 1)
        labels[int(run)] = text.strip()
    return labels


def parse_int_list(text):
    return {int(x) for x in text.split(",") if x.strip()} if text else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--csv", help="dashboard raw-sample CSV export")
    src.add_argument("--json", help="saved feeds.json (ThingSpeak answer, or a list of feeds)")
    src.add_argument("--demo", action="store_true", help="simulated lamp session (lab_sim.py); output marked SIMULATED")
    ap.add_argument("--channel", default=DEFAULT_CHANNEL, help="ThingSpeak channel id (default %(default)s)")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL, help="ThingSpeak server (a local mock for tests)")
    ap.add_argument("--since", type=parse_utc, help="UTC start, e.g. '2026-12-03 09:00' (default: 14 days ago)")
    ap.add_argument("--until", type=parse_utc, help="UTC end, exclusive (default: now)")
    ap.add_argument("--runs", type=parse_int_list, help="only these run ids, e.g. 1,2,3,900")
    ap.add_argument("--exclude-runs", type=parse_int_list, help="leave these run ids out, e.g. 7")
    ap.add_argument("--include-sim", action="store_true", help="keep records marked simulated (s=1)")
    ap.add_argument("--run-label", action="append", metavar="RUN=TEXT", help="label for a run (repeatable)")
    ap.add_argument("--not-pooled", type=parse_int_list, help="runs listed per run but left out of the pooled "
                    "results (another configuration, e.g. the Wi-Fi-off run of D9)")
    ap.add_argument("--serial-log", action="append", help="saved serial monitor output of the data link ([tx] "
                    "lines); repeat for several days (a YYYY-MM-DD in the file name dates a log without an NTP line)")
    ap.add_argument("--log-tz", default="Europe/London", help="time zone of the serial monitor's timestamps")
    ap.add_argument("--zero", type=parse_zero, help="measured INA219 readings with no current, subtracted: "
                    "use=MA,trk=MA,fix=MA (bench card zero check; use = both own-use channels added)")
    ap.add_argument("--ina-offset-ma", type=float, help="offset limit per channel in mA for the budget (default %g, "
                    "the INA219A datasheet maximum; %g with --zero)" % (INA["offset_ma"], INA["lsb_ma"]))
    ap.add_argument("--trim", action="append", metavar="RUN=HH:MM-HH:MM", help="count only these minutes for a run "
                    "(UTC, from the lab notes); the rest become run 0. Repeatable")
    ap.add_argument("--load-ohm", type=float, default=LOAD_OHM, help="measured panel load in ohm (default %(default)s)")
    ap.add_argument("--block-min", type=int, help="calibration block length in minutes (default: automatic)")
    ap.add_argument("--plot-run", type=int, help="run for the time-series figure (default: the longest)")
    ap.add_argument("--deadband", type=float, help="tracker dead band in degrees, drawn on the error histogram")
    ap.add_argument("--no-figures", action="store_true")
    ap.add_argument("--out", default=os.path.join(REPO, "analysis", "results", "latest"), help="output folder")
    ap.add_argument("--fill", help="report draft with [TBM:key] placeholders; a filled copy goes to --out")
    args = ap.parse_args(argv)

    log = lambda msg: print(msg, file=sys.stderr)  # noqa: E731
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    include_sim = args.include_sim or args.demo
    if args.demo:
        import lab_sim
        ups, _truth = lab_sim.simulate_session()
        entries = am.parse_feeds(lab_sim.to_feeds(ups))
        source = "lab_sim.simulate_session() - SIMULATED lamp session"
        labels = dict(_truth["labels"])
    elif args.csv:
        entries = am.read_raw_csv(args.csv)
        source = "CSV %s" % os.path.basename(args.csv)
        labels = {}
    elif args.json:
        entries = am.parse_feeds(load_json_feeds(args.json))
        source = "feeds.json %s" % os.path.basename(args.json)
        labels = {}
    else:
        since = args.since if args.since is not None else now_ms - 14 * am.DAY_MS
        until = args.until if args.until is not None else now_ms
        try:
            feeds = fetch_channel(args.channel, since, until, args.base_url, os.environ.get("TS_READ_KEY"), log=log)
        except (ChannelError, urllib.error.URLError, OSError) as e:
            log("error: could not read channel %s: %s" % (args.channel, e))
            return 2
        entries = am.parse_feeds(feeds)
        source = "ThingSpeak channel %s (%s), %s to %s" % (args.channel, args.base_url, utc_text(since),
                                                          utc_text(until))
        labels = {}
    labels.update(parse_labels(args.run_label))
    kept, dropped = select(entries, args.since, args.until, include_sim, args.runs, args.exclude_runs)
    if dropped:
        log("left out: %s" % ", ".join("%d %s" % (n, why) for why, n in dropped.items()))
    if not kept:
        log("error: no records left to analyse%s" % (" (all simulated: add --include-sim for a dry run)"
                                                    if dropped.get("simulated (use --include-sim)") else ""))
        return 1
    trims = parse_trims(args.trim, kept)
    kept = apply_zero(apply_trim(kept, trims), args.zero or {}, args.load_ohm)
    ina = dict(INA)
    if args.zero:
        ina["offset_ma"] = INA["lsb_ma"]         # measured offsets subtracted: one LSB left
    if args.ina_offset_ma is not None:
        ina["offset_ma"] = args.ina_offset_ma
    serial = parse_serial_logs(args.serial_log, args.log_tz) if args.serial_log else None
    not_pooled = args.not_pooled
    if not_pooled is None and args.demo:
        not_pooled = {11}                 # the simulated Wi-Fi-off run of D9
    res = compute(kept, labels, serial, load_model(), ina, args.block_min, not_pooled, trims, args.load_ohm)
    for w in res["warnings"]:
        log("CHECK: " + w)
    os.makedirs(args.out, exist_ok=True)
    command = "python3 analysis/py/report_results.py " + " ".join(argv if argv is not None else sys.argv[1:])
    with open(os.path.join(args.out, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(jsonable({k: v for k, v in res.items()}), fh, indent=1, sort_keys=False, default=str)
        fh.write("\n")
    write_markdown(res, os.path.join(args.out, "results.md"), source, command)
    problems = []
    if not args.no_figures:
        _paths, problems = make_figures(res, kept, args.out, args.plot_run, args.deadband)
        for p in problems:
            log("figure check: " + p)
    if args.fill:
        with open(args.fill, encoding="utf-8") as fh:
            text = fh.read()
        filled_text, filled, left = fill_draft(text, res)
        stem = os.path.splitext(os.path.basename(args.fill))[0]
        if res["simulated"]:
            filled_text = "> **%s.** Filled by report_results.py from simulated records: do not submit.\n\n" % \
                SIM_BANNER + filled_text
        dest = os.path.join(args.out, stem + "_FILLED.md")
        with open(dest, "w", encoding="utf-8") as fh:
            fh.write(filled_text)
        log("filled %d placeholders in %s (%s)%s" % (sum(filled.values()), dest, ", ".join(sorted(filled)),
                                                    "; left: %s" % ", ".join(sorted(left)) if left else ""))
    K = res["keys"]
    print("%s%d records; gross %s +/- %s %%, net %s +/- %s %%, P_use by state (TRK/MOV/IDL) %s mW -> %s" % (
        "SIMULATED: " if res["simulated"] else "", res["n_records"], K.get("gross_pct", "n/a"),
        K.get("gross_u95", "n/a"), K.get("net_pct", "n/a"), K.get("net_u95", "n/a"),
        K.get("P_use_mW_by_state", "n/a"), args.out))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
