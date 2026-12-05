#!/usr/bin/env python3
"""
e6_check.py - the numbers of Table 4.a (report section 4.3.6, data-path test E6)
from the evidence of the test. Standard library only.

    python3 analysis/py/e6_check.py --page-csv G8_ble_20261207-20261207.csv \
        --ts-csv feeds.csv --gap 14:20-14:30 --power-cycle 14:45 --tz Europe/London \
        --damaged 0 --mtu 185 --out e6_out

Inputs
  --page-csv   one or more CSV exports of the gateway page (ble/, "Download CSV").
               Columns are found by NAME (ble/protocol.js CSV_HEADER), so an export
               with or without the last column ts_panel_quantity works.
  --ts-csv     ThingSpeak channel-1 export (created_at, entry_id, field1..field8,
               latitude, longitude, elevation, status). One or more files.
  --gap        START-END, the time the page was disconnected (repeat for more gaps).
  --power-cycle TIME, when the board was power-cycled.
  --first-seen TIME, when the first record was seen on ThingSpeak (for the latency).
  --tz         time zone of the times typed above: UTC (default) or Europe/London.
  --damaged N  "N damaged lines ignored", read off the page's screen.
  --mtu N      negotiated packet size in bytes (not shown by the page: from the phone/board).
  --out DIR    e6_results.md, e6_results.json, e6_tbm.txt are written here.

How each number is computed is described in analysis/E6_CHECK.md.

The page's rules mirrored here (ble/protocol.js): a record is filed under a whole
UTC minute; ThingSpeak field1/2 are the panel power (p_trk_mw / p_fix_mw) or, when
ts_panel_quantity = current_mA, the panel current i_panel_ma rounded to 0.1 under
field1 in mode T and field2 in mode F; field3 = p_use_mw, field4 = ang_panel_deg,
field5 = ang_sun_deg, field7 = v_supply_v, field8 = seq, status = status.
"""
import argparse
import csv
import datetime as dt
import json
import math
import os
import re
import sys

UTC = dt.timezone.utc
PAGE_REQUIRED = ("created_at_utc", "seq", "run", "boot")
TS_FIELDS = ("field1", "field2", "field3", "field4", "field5", "field6", "field7", "field8", "status")
NEGATIVE_MA = -5.0          # protocol.js NEGATIVE_MA
TOL = 1e-6                  # numbers are compared as numbers ("5" = "5.000")
F7_MIN_PCT = 99.0


# ------------------------------------------------------------------ times
def _london_offset(t_utc):
    """UTC offset of Europe/London at a UTC time, without tz data (Windows has none)."""
    def last_sunday(year, month):
        d = dt.datetime(year, month, 31, 1, 0, tzinfo=UTC)
        return d - dt.timedelta(days=(d.weekday() + 1) % 7)
    y = t_utc.year
    bst = last_sunday(y, 3) <= t_utc < last_sunday(y, 10)
    return dt.timedelta(hours=1 if bst else 0)


def local_to_utc(naive, tz):
    """A naive wall-clock datetime in tz ('UTC' or 'Europe/London') -> aware UTC."""
    if tz.upper() in ("UTC", "GMT", "Z", "ETC/UTC"):
        return naive.replace(tzinfo=UTC)
    if tz == "Europe/London":
        guess = naive.replace(tzinfo=UTC)
        return guess - _london_offset(guess - _london_offset(guess))
    try:
        import zoneinfo
        return naive.replace(tzinfo=zoneinfo.ZoneInfo(tz)).astimezone(UTC)
    except Exception as e:  # noqa: BLE001
        raise SystemExit(f"--tz {tz}: unknown time zone on this computer ({e}); use UTC or Europe/London")


_CLOCK = re.compile(r"^(\d{1,2}):(\d{2})(?::(\d{2}))?$")


def parse_stamp(text):
    """A timestamp of the page CSV or the ThingSpeak export -> aware UTC datetime, or None."""
    s = (text or "").strip().strip('"')
    if not s:
        return None
    s = re.sub(r"\s+UTC$", "+00:00", s)
    s = re.sub(r"Z$", "+00:00", s)
    s = re.sub(r"\s*([+-]\d{2})(\d{2})$", r"\1:\2", s)          # +0000 -> +00:00
    s = re.sub(r"^(\d{4}-\d{2}-\d{2})\s+", r"\1T", s)
    s = re.sub(r"\.\d+", "", s)
    try:
        d = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=UTC)
    return d.astimezone(UTC)


def parse_user_time(text, tz, ref_utc):
    """
    A time typed by the user -> aware UTC. 'HH:MM[:SS]' takes the date (in tz) that
    puts it nearest ref_utc (a time inside the test); anything else is ISO, in tz
    unless it carries its own offset or Z.
    """
    s = text.strip()
    m = _CLOCK.match(s)
    if m:
        if ref_utc is None:
            raise SystemExit(f"time '{text}': a clock time needs the page CSV for its date; give a full date")
        h, mi, se = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
        if h > 23 or mi > 59 or se > 59:
            raise SystemExit(f"time '{text}' is not a clock time")
        best = None
        for off in (-1, 0, 1):
            day = (ref_utc + dt.timedelta(days=off)).date()
            cand = local_to_utc(dt.datetime(day.year, day.month, day.day, h, mi, se), tz)
            if best is None or abs(cand - ref_utc) < abs(best - ref_utc):
                best = cand
        return best
    has_zone = bool(re.search(r"(Z|UTC|[+-]\d{2}:?\d{2})$", s))
    if has_zone:
        d = parse_stamp(s)
    else:
        try:
            d = local_to_utc(dt.datetime.fromisoformat(re.sub(r"^(\d{4}-\d{2}-\d{2})\s+", r"\1T", s)), tz)
        except ValueError:
            d = None
    if d is None:
        raise SystemExit(f"time '{text}' not understood: use HH:MM or YYYY-MM-DDTHH:MM")
    return d


def split_gap(text):
    """'14:20-14:30', 'A/B', 'A..B' or '2026-12-07T14:20-2026-12-07T14:30' -> (start, end) texts."""
    s = text.strip()
    for sep in ("/", "..", " to "):
        if sep in s:
            a, b = s.split(sep, 1)
            return a.strip(), b.strip()
    m = re.match(r"^(\d{1,2}:\d{2}(?::\d{2})?)\s*-\s*(\d{1,2}:\d{2}(?::\d{2})?)$", s)
    if m:
        return m.group(1), m.group(2)
    for i, ch in enumerate(s):                  # ISO-ISO: the '-' between a time and the next date or time
        if ch != "-":
            continue
        left, right = s[:i].strip(), s[i + 1:].strip()
        if (re.search(r"\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:?\d{2})?$", left)
                and re.match(r"^(\d{4}-\d{2}-\d{2}[T ]\d|\d{1,2}:\d{2}(?::\d{2})?$)", right)):
            return left, right
    raise SystemExit(f"--gap '{text}' not understood: use START-END, e.g. 14:20-14:30")


def floor_min(d):
    return d.replace(second=0, microsecond=0)


def ceil_min(d):
    f = floor_min(d)
    return f if f == d else f + dt.timedelta(minutes=1)


def iso(d):
    return d.strftime("%Y-%m-%dT%H:%M:%SZ") if d else None


def hhmm(d):
    return d.strftime("%H:%M") if d else "-"


# --------------------------------------------------------------- reading
def _num(text):
    s = (text or "").strip()
    if s == "":
        return None
    try:
        x = float(s)
    except ValueError:
        return None
    return x if math.isfinite(x) else None


def _int(text):
    x = _num(text)
    return int(x) if x is not None and x == int(x) else None


def _read_rows(path):
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        return list(csv.reader(f))


def read_page_csv(path):
    """
    -> (rows, info). Each row: dict of the named columns (text) plus minute (UTC
    datetime), seq, run (int), boot, sim (bool), src (file), line (number).
    Lines that are not records are counted in info['garbage'] (with examples).
    """
    info = {"file": os.path.basename(path), "garbage": 0, "garbage_examples": [], "header": None, "rows": 0}
    rows, header = [], None
    for n, cells in enumerate(_read_rows(path), 1):
        if not any(c.strip() for c in cells):
            continue
        names = [c.strip() for c in cells]
        if all(k in names for k in PAGE_REQUIRED):
            if header is None:
                header = names
                info["header"] = names
            continue                      # a repeated header (two exports pasted together) is not data
        if header is None:
            info["garbage"] += 1
            continue
        d = dict(zip(header, (c.strip() for c in cells)))
        minute, seq, run = parse_stamp(d.get("created_at_utc")), _int(d.get("seq")), _int(d.get("run"))
        boot = d.get("boot", "")
        ok = (len(cells) == len(header) and minute is not None and seq is not None and seq >= 0
              and run is not None and boot != "" and minute.second == 0)
        if not ok:
            info["garbage"] += 1
            if len(info["garbage_examples"]) < 5:
                info["garbage_examples"].append(f"{info['file']} line {n}: {','.join(cells)[:70]}")
            continue
        d.update(minute=minute, seq_i=seq, run_i=run, boot=boot, is_sim=d.get("sim", "0") not in ("", "0"),
                 src=info["file"], line=n)
        rows.append(d)
    if header is None:
        raise SystemExit(f"{path}: no header with the columns {', '.join(PAGE_REQUIRED)} - is this the page's CSV?")
    info["rows"] = len(rows)
    return rows, info


def read_ts_csv(path):
    """-> (rows, info). Each row: minute, stamp (exact created_at), entry_id, field1..8 + status (text), sim."""
    info = {"file": os.path.basename(path), "garbage": 0, "rows": 0}
    rows, header = [], None
    for n, cells in enumerate(_read_rows(path), 1):
        if not any(c.strip() for c in cells):
            continue
        names = [c.strip().lower() for c in cells]
        if "created_at" in names and any(x.startswith("field") for x in names):
            if header is None:
                header = names
            continue
        if header is None:
            info["garbage"] += 1
            continue
        d = dict(zip(header, (c.strip() for c in cells)))
        stamp = parse_stamp(d.get("created_at"))
        if stamp is None:
            info["garbage"] += 1
            continue
        row = {k: d.get(k, "") for k in TS_FIELDS}
        row.update(stamp=stamp, minute=floor_min(stamp), entry_id=_int(d.get("entry_id")),
                   src=info["file"], line=n)
        st = status_keys(row["status"])
        row["boot"] = st.get("b")
        row["sim"] = st.get("s") == "1"
        rows.append(row)
    if header is None:
        raise SystemExit(f"{path}: no header with created_at and field1.. - is this a ThingSpeak export?")
    info["rows"] = len(rows)
    return rows, info


def status_keys(status):
    """'TRK;r=104;p=A;e=0;b=3F2A91C0;m=F' -> {'state': 'TRK', 'r': '104', ...}."""
    out = {}
    for i, part in enumerate((status or "").split(";")):
        part = part.strip()
        if "=" in part:
            k, v = part.split("=", 1)
            out[k] = v
        elif i == 0 and part:
            out["state"] = part
    return out


# ------------------------------------------------------------ the checks
def js_round1(x):
    """protocol.js r1: Math.round(x * 10) / 10 (halves go up)."""
    return math.floor(x * 10 + 0.5) / 10


def expected_entry(row):
    """What the page sent to ThingSpeak for this CSV row: {field: text or number or ''}."""
    q = row.get("ts_panel_quantity", "") or "power_mW"
    f1, f2 = row.get("p_trk_mw", ""), row.get("p_fix_mw", "")
    if q == "current_mA":
        i = _num(row.get("i_panel_ma"))
        v = "" if i is None or not i > NEGATIVE_MA else js_round1(max(0.0, i))
        mode = row.get("mode", "")
        f1, f2 = (v if mode == "T" else ""), (v if mode == "F" else "")
    return {"field1": f1, "field2": f2, "field3": row.get("p_use_mw", ""), "field4": row.get("ang_panel_deg", ""),
            "field5": row.get("ang_sun_deg", ""), "field6": row.get("temp_c", ""), "field7": row.get("v_supply_v", ""),
            "field8": row.get("seq", ""), "status": row.get("status", "")}


def same_value(a, b, text=False):
    a = "" if a is None else a
    b = "" if b is None else b
    if text:
        return str(a).strip() == str(b).strip()
    x = a if isinstance(a, float) else _num(str(a))
    y = b if isinstance(b, float) else _num(str(b))
    if x is None or y is None:
        return str(a).strip() == str(b).strip()
    return abs(x - y) <= TOL


def compare_entry(row, ts):
    """-> list of (field, csv value, ThingSpeak value) that differ."""
    exp, diffs = expected_entry(row), []
    for k in TS_FIELDS:
        if not same_value(exp[k], ts.get(k, ""), text=(k == "status")):
            diffs.append((k, str(exp[k]), str(ts.get(k, ""))))
    return diffs


def pct(a, b):
    return None if not b else 100.0 * a / b


def analyse(page_files, ts_files=(), gaps=(), power_cycle=None, first_seen=None, tz="UTC",
            damaged=None, mtu=None):
    """All the numbers, as one dict (the JSON output). Times typed by the user are texts."""
    checks = []                                   # the "check these" list
    files, raw = [], []
    for p in page_files:
        rows, info = read_page_csv(p)
        files.append(info)
        raw.extend(rows)
        if info["garbage"]:
            checks.append(f"{info['file']}: {info['garbage']} line(s) were not records and were ignored"
                          + (f" (e.g. {info['garbage_examples'][0]})" if info["garbage_examples"] else "") + ".")
    headers = {tuple(i["header"]) for i in files}
    has_quantity = all("ts_panel_quantity" in i["header"] for i in files)

    # --- simulated rows out, then one row per (boot, seq) and per (run, minute)
    sim_rows = [r for r in raw if r["is_sim"]]
    real = [r for r in raw if not r["is_sim"]]
    if sim_rows:
        checks.append(f"{len(sim_rows)} row(s) of the page CSV are simulated (sim = 1, demo mode): left out of every count.")
    by_key, overlap, dup_rows = {}, 0, []
    for r in real:
        k = (r["boot"], r["seq_i"])
        o = by_key.get(k)
        if o is None:
            by_key[k] = r
        elif o["src"] != r["src"] and o["minute"] == r["minute"]:
            overlap += 1                           # the same minute in two exports: not a duplicate
            if r.get("forwarded") == "1" and o.get("forwarded") != "1":
                by_key[k] = r
        else:
            dup_rows.append(r)
    by_minute, kept = {}, []
    for r in sorted(by_key.values(), key=lambda r: (r["minute"], r["seq_i"])):
        k = (r["run_i"], r["minute"])
        if k in by_minute:
            dup_rows.append(r)
        else:
            by_minute[k] = r
            kept.append(r)
    for r in dup_rows[:5]:
        checks.append(f"Duplicate in the page CSV: run {r['run_i']}, {iso(r['minute'])}, boot {r['boot']}, seq {r['seq_i']} "
                      f"({r['src']} line {r['line']}): counted once.")

    t_first = kept[0]["minute"] if kept else None
    t_last = kept[-1]["minute"] if kept else None
    one = dt.timedelta(minutes=1)

    # --- F7: per run, per boot: expected = every whole minute from first to last record
    runs = {}
    for r in kept:
        runs.setdefault(r["run_i"], {}).setdefault(r["boot"], []).append(r)
    run_rows, missing_all = [], []
    for run in sorted(runs):
        exp = log = 0
        segs, miss = [], []
        for boot, rs in sorted(runs[run].items(), key=lambda kv: kv[1][0]["minute"]):
            a, b = rs[0]["minute"], rs[-1]["minute"]
            n_exp = int((b - a) / one) + 1
            have = {x["minute"] for x in rs}
            m = [a + i * one for i in range(n_exp) if a + i * one not in have]
            seqs = sorted(x["seq_i"] for x in rs)
            seq_missing = (seqs[-1] - seqs[0] + 1) - len(set(seqs))
            segs.append({"boot": boot, "first_utc": iso(a), "last_utc": iso(b), "expected": n_exp, "logged": len(have),
                         "first_seq": seqs[0], "last_seq": seqs[-1], "seq_missing": seq_missing})
            exp += n_exp
            log += len(have)
            miss += m
            if seq_missing != len(m):
                checks.append(f"Run {run}, boot {boot}: {len(m)} minute(s) missing by the clock but {seq_missing} by the "
                              "sequence numbers (a minute filed under a neighbouring clock minute?).")
        missing_all += [(run, x) for x in miss]
        run_rows.append({"run": run, "boots": len(segs), "segments": segs, "expected": exp, "logged": log,
                         "logged_pct": pct(log, exp), "missing_minutes": [iso(x) for x in miss],
                         "duplicates": sum(1 for d in dup_rows if d["run_i"] == run)})
    expected = sum(r["expected"] for r in run_rows)
    logged = sum(r["logged"] for r in run_rows)
    logged_pct = pct(logged, expected)

    ref = t_first + (t_last - t_first) / 2 if kept else None
    minutes_have = {r["minute"] for r in kept}

    # --- gap(s): minutes that started while the page was disconnected
    gap_rows = []
    for g in gaps:
        a_txt, b_txt = split_gap(g)
        a = parse_user_time(a_txt, tz, ref)
        b = parse_user_time(b_txt, tz, a if ref is None else ref)
        if b <= a and _CLOCK.match(b_txt.strip()):
            b += dt.timedelta(days=1)             # a gap over midnight
        if b <= a:
            raise SystemExit(f"--gap {g}: the end is not after the start")
        mins = []
        m = ceil_min(a)
        while m < b:
            mins.append(m)
            m += one
        present = [m for m in mins if m in minutes_have]
        absent = [m for m in mins if m not in minutes_have]
        gap_rows.append({"typed": g, "start_utc": iso(a), "end_utc": iso(b), "minutes": len(mins),
                         "resent": len(present), "not_resent": [iso(x) for x in absent]})
        if kept and (b <= t_first or a > t_last):
            checks.append(f"Gap {g} ({iso(a)} to {iso(b)}) is outside the page CSV ({iso(t_first)} to {iso(t_last)}): "
                          "check the times and --tz.")
        if absent:
            checks.append(f"Gap {g}: {len(absent)} minute(s) were not resent: " + ", ".join(hhmm(x) for x in absent[:10])
                          + (" ..." if len(absent) > 10 else "") + " UTC.")
    gap_minutes = sum(g["minutes"] for g in gap_rows) if gap_rows else None
    resent = sum(g["resent"] for g in gap_rows) if gap_rows else None

    # --- power cycle: missing minutes between the last record of a boot and the first of the next
    boots = {}
    for r in kept:
        boots.setdefault(r["boot"], []).append(r)
    order = sorted(boots.items(), key=lambda kv: kv[1][0]["minute"])
    transitions = []
    for (b0, r0), (b1, r1) in zip(order, order[1:]):
        last_old, first_new = r0[-1]["minute"], r1[0]["minute"]
        lost = max(0, int((first_new - last_old) / one) - 1)
        transitions.append({"old_boot": b0, "new_boot": b1, "last_old_utc": iso(last_old), "first_new_utc": iso(first_new),
                            "lost_minutes": lost, "new_boot_first_seq": r1[0]["seq_i"], "_a": last_old, "_b": first_new})
        if r1[0]["seq_i"] > 1:
            checks.append(f"Boot {b1} starts at seq {r1[0]['seq_i']} in the CSV, not 1: its first "
                          f"{r1[0]['seq_i'] - 1} minute(s) were never fetched.")
        if first_new <= last_old:
            checks.append(f"Boots {b0} and {b1} overlap in time: two boards, or a clock offset problem.")
    pc_utc, pc_lost = None, None
    if power_cycle:
        pc_utc = parse_user_time(power_cycle, tz, ref)
        near = [t for t in transitions if t["_a"] - one <= pc_utc <= t["_b"] + one]
        if near:
            pc_lost = near[0]["lost_minutes"]
            near[0]["matches_power_cycle"] = True
            others = [t for t in transitions if t is not near[0]]
            if others:
                checks.append(f"{len(others)} more change(s) of boot id in the CSV besides the power cycle at {power_cycle}: "
                              "an unplanned restart?")
        else:
            checks.append(f"No change of boot id around the power cycle at {power_cycle} ({iso(pc_utc)}): "
                          "check the time and --tz, or the board did not restart.")
    elif transitions:
        pc_lost = sum(t["lost_minutes"] for t in transitions)
        checks.append(f"{len(transitions)} change(s) of boot id in the CSV and no --power-cycle time given: "
                      "all were counted as power cycles.")
    for t in transitions:
        del t["_a"], t["_b"]

    # --- F8: ThingSpeak
    ts = None
    delivered = delivered_pct = None
    mism_fields = mism_rows = compared = None
    first_record = first_latency = None
    if ts_files:
        ts_rows, ts_info = [], []
        for p in ts_files:
            rows, info = read_ts_csv(p)
            ts_info.append(info)
            if info["garbage"]:
                checks.append(f"{info['file']}: {info['garbage']} line(s) were not entries and were ignored.")
            ts_rows.extend(rows)
        seen_ids, uniq = set(), []
        for r in ts_rows:                          # the same entry in two exports is one entry
            k = (r["entry_id"], r["stamp"]) if r["entry_id"] is not None else None
            if k is not None and k in seen_ids:
                continue
            if k is not None:
                seen_ids.add(k)
            uniq.append(r)
        in_win = [r for r in uniq if kept and t_first <= r["minute"] <= t_last]
        outside = len(uniq) - len(in_win)
        ts_sim = [r for r in in_win if r["sim"]]
        cand = [r for r in in_win if not r["sim"]]
        by_min = {}
        for r in cand:
            by_min.setdefault(r["minute"], []).append(r)
        csv_min = {}
        for r in kept:
            csv_min.setdefault(r["minute"], []).append(r)
        matched, missing, mismatches, used = [], [], [], set()
        for r in kept:
            opts = [t for t in by_min.get(r["minute"], []) if id(t) not in used]
            exact = [t for t in opts if _int(t["field8"]) == r["seq_i"] and t["boot"] in (None, r["boot"])]
            pick = (exact or opts or [None])[0]
            if pick is None:
                missing.append(r)
                continue
            used.add(id(pick))
            matched.append((r, pick))
            for f, a, b in compare_entry(r, pick):
                mismatches.append({"minute_utc": iso(r["minute"]), "run": r["run_i"], "seq": r["seq_i"], "field": f,
                                   "csv": a, "thingspeak": b, "entry_id": pick["entry_id"]})
        left = [t for t in cand if id(t) not in used]
        dups = [t for t in left if t["minute"] in csv_min]
        extras = [t for t in left if t["minute"] not in csv_min]
        delivered = len(matched)
        delivered_pct = pct(delivered, len(kept))
        compared = len(matched)
        mism_fields = len(mismatches)
        mism_rows = len({(m["minute_utc"], m["seq"]) for m in mismatches})
        if matched:
            fr = min(matched, key=lambda p: p[1]["minute"])[1]
            first_record = fr["minute"]
        fwd_not_ts = [r for r in missing if r.get("forwarded") == "1"]
        ts_not_fwd = [r for r, _ in matched if r.get("forwarded") == "0"]
        if missing:
            checks.append(f"{len(missing)} logged minute(s) are not on ThingSpeak: "
                          + ", ".join(f"{hhmm(r['minute'])} (run {r['run_i']}, seq {r['seq_i']})" for r in missing[:8])
                          + (" ..." if len(missing) > 8 else "") + " UTC. Was the export taken before forwarding finished?")
        if fwd_not_ts:
            checks.append(f"{len(fwd_not_ts)} minute(s) are marked forwarded = 1 in the CSV but are not in the ThingSpeak export "
                          "(export too short? ThingSpeak exports the most recent entries only).")
        if ts_not_fwd:
            checks.append(f"{len(ts_not_fwd)} minute(s) are on ThingSpeak but marked forwarded = 0 in the CSV: "
                          "the CSV was downloaded before the page finished forwarding. Download it again.")
        if dups:
            checks.append(f"{len(dups)} duplicate entr{'y' if len(dups) == 1 else 'ies'} on ThingSpeak (same minute twice): "
                          + ", ".join(f"{hhmm(t['minute'])} (entry {t['entry_id']})" for t in dups[:8]) + " UTC.")
        if extras:
            checks.append(f"{len(extras)} entr{'y' if len(extras) == 1 else 'ies'} on ThingSpeak inside the test window with no "
                          "row in the page CSV (another gateway, or a CSV from another device?): "
                          + ", ".join(f"{hhmm(t['minute'])} (entry {t['entry_id']})" for t in extras[:8]) + " UTC.")
        if ts_sim:
            checks.append(f"{len(ts_sim)} ThingSpeak entr{'y is' if len(ts_sim) == 1 else 'ies are'} marked simulated (s=1) "
                          "inside the test window: left out.")
        for m in mismatches[:8]:
            checks.append(f"Difference at {m['minute_utc']} (seq {m['seq']}), {m['field']}: CSV {m['csv'] or '(empty)'} "
                          f"but ThingSpeak {m['thingspeak'] or '(empty)'}.")
        if not has_quantity and any(m["field"] in ("field1", "field2") for m in mismatches):
            checks.append("The page CSV has no ts_panel_quantity column, so fields 1-2 were compared as power (mW). "
                          "If the page was forwarding current (mA), export the CSV again with the current page.")
        if first_seen and first_record is not None:
            seen = parse_user_time(first_seen, tz, first_record)
            first_latency = int(round((seen - first_record).total_seconds()))
            if first_latency < 0:
                checks.append("--first-seen is before the first record's minute: check the time and --tz.")
        ts = {"files": ts_info, "entries": len(uniq), "outside_window_ignored": outside, "in_window": len(in_win),
              "simulated": len(ts_sim), "matched": len(matched),
              "missing": [{"minute_utc": iso(r["minute"]), "run": r["run_i"], "seq": r["seq_i"], "boot": r["boot"]} for r in missing],
              "duplicates": [{"minute_utc": iso(t["minute"]), "entry_id": t["entry_id"]} for t in dups],
              "extras": [{"minute_utc": iso(t["minute"]), "entry_id": t["entry_id"], "status": t["status"]} for t in extras],
              "mismatches": mismatches, "mismatch_rows": mism_rows,
              "forwarded_flag_but_missing": len(fwd_not_ts), "on_thingspeak_but_flag_0": len(ts_not_fwd)}
    else:
        checks.append("No ThingSpeak export given (--ts-csv): F8 could not be checked.")

    if damaged is None:
        checks.append("Damaged lines: not in the CSV. Read 'N damaged lines ignored' off the page (no such text = 0) "
                      "BEFORE reloading it, and pass --damaged N.")
    if mtu is None:
        checks.append("Packet size: the page does not show it. Read it on the phone (e.g. nRF Connect) or from the board, "
                      "and pass --mtu N; otherwise delete it from the table.")
    if ts_files and first_record is not None and first_latency is None:
        checks.append("Latency of the first record: an export cannot give it (created_at is the minute itself, set by the "
                      "page). Pass --first-seen TIME (when it appeared on ThingSpeak) or delete it from the table.")
    if not gaps:
        checks.append("No --gap given: 'minutes resent' not computed.")
    if len(headers) > 1:
        checks.append("The page CSV files have different headers (exports of different page versions).")

    # --- verdicts
    bad_runs = [r for r in run_rows if r["logged_pct"] is None or r["logged_pct"] < F7_MIN_PCT]
    if not kept:
        f7 = ("NOT DETERMINED", "no real (non-simulated) minutes in the page CSV")
    elif bad_runs:
        f7 = ("FAIL", "; ".join(f"run {r['run']}: {r['logged']} of {r['expected']} minutes = {fmt_pct(r['logged_pct'])} %"
                                for r in bad_runs) + f" (criterion: at least {F7_MIN_PCT:g} % in each run)")
    else:
        f7 = ("PASS", f"every run has at least {F7_MIN_PCT:g} % of its minutes logged (lowest: "
              + fmt_pct(min(r["logged_pct"] for r in run_rows)) + f" %; overall {logged} of {expected})")
    if ts is None or not kept:
        f8 = ("NOT DETERMINED", "no ThingSpeak export" if ts is None else "no real minutes in the page CSV")
    else:
        why = []
        if ts["missing"]:
            why.append(f"{len(ts['missing'])} logged minute(s) not on ThingSpeak")
        if ts["duplicates"]:
            why.append(f"{len(ts['duplicates'])} minute(s) on ThingSpeak twice")
        if mism_fields:
            why.append(f"{mism_fields} value(s) differ from the CSV in {mism_rows} row(s)")
        f8 = ("FAIL", "; ".join(why)) if why else (
            "PASS", f"all {len(kept)} logged minutes are on ThingSpeak once, with the same values as the CSV")
    if gap_rows and resent != gap_minutes:
        checks.append("Not every gap minute was resent; F7 still counts them through 'minutes logged / expected'.")

    span_h = (t_last - t_first + one).total_seconds() / 3600 if kept else None
    res = {
        "tool": "e6_check.py", "tz_of_typed_times": tz,
        "page_files": [{k: v for k, v in i.items() if k != "header"} | {"columns": len(i["header"]),
                       "has_ts_panel_quantity": "ts_panel_quantity" in i["header"]} for i in files],
        "page": {"rows_read": len(raw), "simulated_rows": len(sim_rows), "overlap_rows_between_files": overlap,
                 "duplicate_rows": len(dup_rows), "garbage_lines": sum(i["garbage"] for i in files),
                 "first_utc": iso(t_first), "last_utc": iso(t_last), "boots": [b for b, _ in order]},
        "overall": {"minutes_expected": expected, "minutes_logged": logged, "logged_pct": logged_pct,
                    "hours": None if not kept else expected / 60.0, "span_hours": span_h,
                    "missing_minutes": [{"run": r, "minute_utc": iso(m)} for r, m in missing_all]},
        "runs": run_rows, "gaps": gap_rows, "gap_minutes": gap_minutes, "resent_minutes": resent,
        "power_cycle": {"typed": power_cycle, "utc": iso(pc_utc), "lost_minutes": pc_lost, "boot_changes": transitions},
        "thingspeak": ts, "delivered": delivered, "delivered_pct": delivered_pct,
        "csv_rows_compared": compared, "csv_ts_mismatches": mism_fields,
        "first_record_utc": iso(first_record), "first_record_latency_s": first_latency,
        "damaged_lines": damaged, "mtu_bytes": mtu,
        "F7": {"verdict": f7[0], "reason": f7[1]}, "F8": {"verdict": f8[0], "reason": f8[1]},
        "check_these": checks,
    }
    res["tbm"] = tbm_values(res)
    return res


# ---------------------------------------------------------------- output
def fmt_pct(x):
    """One decimal, never rounded up to 100.0 or 99.0 across the pass line (99.96 % prints 99.9)."""
    return "n/a" if x is None else f"{math.floor(x * 10 + 1e-9) / 10:.1f}"


NA = "n/a"


def tbm_values(r):
    def v(x, f=str):
        return NA if x is None else f(x)
    o = r["overall"]
    fr = r["first_record_utc"]
    return {
        "e6_minutes_logged": v(o["minutes_logged"]), "e6_minutes_expected": v(o["minutes_expected"]),
        "e6_logged_pct": fmt_pct(o["logged_pct"]),
        "e6_resent_minutes": v(r["resent_minutes"]), "e6_gap_minutes": v(r["gap_minutes"]),
        "e6_damaged_lines": v(r["damaged_lines"]), "e6_mtu_bytes": v(r["mtu_bytes"]),
        "e6_delivered_pct": fmt_pct(r["delivered_pct"]),
        "e6_csv_rows": v(r["csv_rows_compared"]), "e6_csv_ts_mismatches": v(r["csv_ts_mismatches"]),
        "e6_powercycle_lost_minutes": v(r["power_cycle"]["lost_minutes"]),
        "first_record_utc": NA if fr is None else fr[:16].replace("T", " ") + " UTC",
        "first_record_latency_s": v(r["first_record_latency_s"]),
        "e6_hours": v(o["hours"], lambda x: f"{x:.1f}"),
    }


def render_md(r):
    t = r["tbm"]
    L = ["# E6 data-path test: results (e6_check.py)", ""]
    L.append("Page CSV: " + ", ".join(f"{f['file']} ({f['rows']} rows)" for f in r["page_files"])
             + f"; {r['page']['first_utc']} to {r['page']['last_utc']}; boot ids: {', '.join(r['page']['boots']) or '-'}.")
    if r["thingspeak"]:
        s = r["thingspeak"]
        L.append("ThingSpeak export: " + ", ".join(f"{f['file']} ({f['rows']} entries)" for f in s["files"])
                 + f"; {s['in_window']} inside the test window, {s['outside_window_ignored']} outside it (ignored).")
    L += ["", f"**F7: {r['F7']['verdict']}** - {r['F7']['reason']}.", f"**F8: {r['F8']['verdict']}** - {r['F8']['reason']}.", ""]
    L += ["## Table 4.a: E6 results on the board", "", "| Check | Criterion | Result |", "|---|---|---|"]
    L.append(f"| Minutes logged / expected | >= 99 % | {t['e6_minutes_logged']} / {t['e6_minutes_expected']} = {t['e6_logged_pct']} % |")
    L.append(f"| Minutes resent after reconnection | all | {t['e6_resent_minutes']} of {t['e6_gap_minutes']} |")
    L.append(f"| Damaged lines; negotiated packet size | none kept | {t['e6_damaged_lines']}; {t['e6_mtu_bytes']} bytes |")
    L.append(f"| Delivered to ThingSpeak | 100 % | {t['e6_delivered_pct']} % |")
    L.append(f"| Page CSV against ThingSpeak export | 0 differences | {t['e6_csv_rows']} rows, {t['e6_csv_ts_mismatches']} differences |")
    L.append(f"| Minutes lost at power cycle | reported | {t['e6_powercycle_lost_minutes']} |")
    L.append(f"| First real record on ThingSpeak | - | {t['first_record_utc']}, {t['first_record_latency_s']} s after its minute |")
    L += ["", f"Completeness was measured over {t['e6_hours']} h (expected minutes / 60).", ""]
    L += ["## Per run", "", "| Run | Boot id | First (UTC) | Last (UTC) | Expected | Logged | Logged % | Seq | Duplicates |",
          "|---|---|---|---|---|---|---|---|---|"]
    for run in r["runs"]:
        for s in run["segments"]:
            L.append(f"| {run['run']} | {s['boot']} | {s['first_utc']} | {s['last_utc']} | {s['expected']} | {s['logged']} | "
                     f"{fmt_pct(pct(s['logged'], s['expected']))} | {s['first_seq']}-{s['last_seq']} | |")
        if len(run["segments"]) > 1 or run["duplicates"]:
            L.append(f"| {run['run']} | all | | | {run['expected']} | {run['logged']} | {fmt_pct(run['logged_pct'])} | | {run['duplicates']} |")
    o = r["overall"]
    L.append(f"| all | | | | {o['minutes_expected']} | {o['minutes_logged']} | {fmt_pct(o['logged_pct'])} | | {r['page']['duplicate_rows']} |")
    if o["missing_minutes"]:
        L += ["", "Minutes missing inside a run: " + ", ".join(f"{m['minute_utc']} (run {m['run']})" for m in o["missing_minutes"][:30])
              + (" ..." if len(o["missing_minutes"]) > 30 else "")]
    if r["gaps"]:
        L += ["", "## Gaps (page disconnected)", "", "| Typed | Start (UTC) | End (UTC) | Minutes | In the CSV (resent) | Not resent |", "|---|---|---|---|---|---|"]
        for g in r["gaps"]:
            L.append(f"| {g['typed']} | {g['start_utc']} | {g['end_utc']} | {g['minutes']} | {g['resent']} | "
                     f"{', '.join(x[11:16] for x in g['not_resent']) or '-'} |")
    if r["power_cycle"]["boot_changes"]:
        L += ["", "## Changes of boot id (power cycles)", "", "| Old boot | Last record (UTC) | New boot | First record (UTC) | Minutes lost |", "|---|---|---|---|---|"]
        for c in r["power_cycle"]["boot_changes"]:
            L.append(f"| {c['old_boot']} | {c['last_old_utc']} | {c['new_boot']} | {c['first_new_utc']} | {c['lost_minutes']} |")
    if r["thingspeak"]:
        s = r["thingspeak"]
        L += ["", "## ThingSpeak", "",
              f"- Logged minutes found on ThingSpeak: {s['matched']} of {o['minutes_logged']}.",
              f"- Missing on ThingSpeak: {len(s['missing'])}. Duplicates (same minute twice): {len(s['duplicates'])}. "
              f"Extras (on ThingSpeak, not in the CSV): {len(s['extras'])}. Simulated entries left out: {s['simulated']}.",
              f"- Values that differ: {len(s['mismatches'])} in {s['mismatch_rows']} row(s)."]
    L += ["", "## Check these", ""]
    L += [f"- {c}" for c in r["check_these"]] or ["- Nothing to check."]
    return "\n".join(L) + "\n"


def write_outputs(res, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    paths = {k: os.path.join(out_dir, n) for k, n in
             (("md", "e6_results.md"), ("json", "e6_results.json"), ("tbm", "e6_tbm.txt"))}
    with open(paths["md"], "w", encoding="utf-8") as f:
        f.write(render_md(res))
    with open(paths["json"], "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)
        f.write("\n")
    with open(paths["tbm"], "w", encoding="utf-8") as f:
        for k, v in res["tbm"].items():
            f.write(f"TBM:{k}={v}\n")
    return paths


def main(argv=None):
    ap = argparse.ArgumentParser(description="Numbers of report Table 4.a (E6 data-path test) from the page CSV and the ThingSpeak export.")
    ap.add_argument("--page-csv", nargs="+", required=True, help="CSV export(s) of the gateway page")
    ap.add_argument("--ts-csv", nargs="+", default=[], help="ThingSpeak channel-1 export(s)")
    ap.add_argument("--gap", action="append", default=[], metavar="START-END", help="page disconnected, e.g. 14:20-14:30 (repeatable)")
    ap.add_argument("--power-cycle", metavar="TIME", help="when the board was power-cycled, e.g. 14:45")
    ap.add_argument("--first-seen", metavar="TIME", help="when the first record was seen on ThingSpeak, e.g. 14:02:25")
    ap.add_argument("--tz", default="UTC", help="zone of the typed times: UTC (default) or Europe/London")
    ap.add_argument("--damaged", type=int, help="damaged lines shown by the page")
    ap.add_argument("--mtu", type=int, help="negotiated packet size, bytes")
    ap.add_argument("--out", default="e6_out", help="output folder (default e6_out)")
    a = ap.parse_args(argv)
    res = analyse(a.page_csv, a.ts_csv, a.gap, a.power_cycle, a.first_seen, a.tz, a.damaged, a.mtu)
    paths = write_outputs(res, a.out)
    print(f"F7: {res['F7']['verdict']} - {res['F7']['reason']}")
    print(f"F8: {res['F8']['verdict']} - {res['F8']['reason']}")
    for k, v in res["tbm"].items():
        print(f"TBM:{k}={v}")
    if res["check_these"]:
        print(f"{len(res['check_these'])} thing(s) to check: see {paths['md']}")
    print("Written: " + ", ".join(paths.values()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
