"""
pytest for analysis/py/e6_check.py (Table 4.a of the report, data-path test E6).

Run:  python3 -m pytest -q analysis/tests/test_e6_check.py

The page CSVs and ThingSpeak exports are synthetic. Most are written here, row
by row, in the column order of ble/protocol.js CSV_HEADER (checked against the
file itself in test_header_matches_protocol_js); two tests let Node build the
CSV and the ThingSpeak entries with ble/protocol.js itself (toCsv, toEntry,
planForward), which is the page's own code. Expected numbers are worked out by
hand in each test, not by calling the code under test.
"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "py"))
import e6_check as e6  # noqa: E402

TOOL = os.path.join(HERE, "..", "py", "e6_check.py")
PROTOCOL = os.path.abspath(os.path.join(HERE, "..", "..", "ble", "protocol.js"))
UTC = dt.timezone.utc

HEADER = ["created_at_utc", "time_uk", "entry_id", "seq", "p_trk_mw", "p_fix_mw", "p_use_mw", "ang_panel_deg",
          "ang_sun_deg", "temp_c", "v_supply_v", "state", "run", "panel", "fault", "sim", "status",
          "boot", "uptime_s", "n_readings", "p_ard_mw", "p_mot_mw", "sun_raw", "servo_raw", "forwarded",
          "p_sen_mw", "mode", "moved", "i_panel_ma", "ts_panel_quantity"]
OLD_HEADER = HEADER[:-1]          # exports made before 5 Dec have no ts_panel_quantity
T0 = dt.datetime(2026, 12, 7, 14, 0, tzinfo=UTC)
BOOT_A, BOOT_B = "3F2A91C0", "7B10C4E2"


def row(minute, seq, run=104, boot=BOOT_A, mode="F", sim=0, quantity="power_mW", fault=0, fwd=1):
    """One page-CSV row as a dict (single panel, lab_3dec firmware)."""
    st = f"TRK;r={run};p=A;e={fault};b={boot};m={mode}" + (";s=1" if sim else "")
    return {
        "created_at_utc": minute.strftime("%Y-%m-%dT%H:%M:%SZ"), "time_uk": minute.strftime("%Y-%m-%d %H:%M:%S"),
        "entry_id": "", "seq": seq, "p_trk_mw": 647.8 if mode == "T" else "", "p_fix_mw": 647.8 if mode == "F" else "",
        "p_use_mw": 366.9, "ang_panel_deg": 7, "ang_sun_deg": 41, "temp_c": "", "v_supply_v": 5, "state": "TRK",
        "run": run, "panel": "A", "fault": fault, "sim": sim, "status": st, "boot": boot, "uptime_s": 60.0 * seq + 10.1,
        "n_readings": 619, "p_ard_mw": 300, "p_mot_mw": 66.2, "sun_raw": 124, "servo_raw": 90, "forwarded": fwd,
        "p_sen_mw": 0.75, "mode": mode, "moved": 0, "i_panel_ma": 161.94, "ts_panel_quantity": quantity,
    }


def minutes(n, start=T0, seq0=1, **kw):
    return [row(start + dt.timedelta(minutes=i), seq0 + i, **kw) for i in range(n)]


def write_page(path, rows, header=HEADER, extra_lines=()):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(",".join(header) + "\n")
        for r in rows:
            f.write(",".join(str(r[k]) for k in header) + "\n")
        for x in extra_lines:
            f.write(x + "\n")
    return str(path)


def ts_entry(r, entry_id):
    """The ThingSpeak entry of a row, as the page sends it (protocol.js toEntry), power or current."""
    cur = r["ts_panel_quantity"] == "current_mA"
    v = "161.9" if cur else "647.8"                     # r1(161.94) = 161.9
    return {"created_at": r["created_at_utc"].replace("T", " ").replace("Z", " UTC"), "entry_id": entry_id,
            "field1": v if r["mode"] == "T" else "", "field2": v if r["mode"] == "F" else "", "field3": "366.9",
            "field4": "7", "field5": "41", "field6": "", "field7": "5", "field8": str(r["seq"]),
            "latitude": "", "longitude": "", "elevation": "", "status": r["status"]}


TS_HEADER = ["created_at", "entry_id", "field1", "field2", "field3", "field4", "field5", "field6", "field7", "field8",
             "latitude", "longitude", "elevation", "status"]


def write_ts(path, entries):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(",".join(TS_HEADER) + "\n")
        for e in entries:
            f.write(",".join(str(e[k]) for k in TS_HEADER) + "\n")
    return str(path)


def entries_of(rows, first_id=1001):
    return [ts_entry(r, first_id + i) for i, r in enumerate(rows)]


def run(tmp_path, rows, entries=None, header=HEADER, extra_lines=(), **kw):
    page = write_page(tmp_path / "page.csv", rows, header, extra_lines)
    ts = [write_ts(tmp_path / "feeds.csv", entries_of(rows) if entries is None else entries)]
    return e6.analyse([page], ts, **kw)


# ----------------------------------------------------------------- header
def test_header_matches_protocol_js():
    """The column order used here is the page's (ble/protocol.js CSV_HEADER)."""
    src = open(PROTOCOL, encoding="utf-8").read()
    block = re.search(r"export const CSV_HEADER = \[(.*?)\];", src, re.S).group(1)
    assert re.findall(r"'([a-z0-9_]+)'", block) == HEADER


# ------------------------------------------------------------ the scenarios
def test_perfect_60_minute_run(tmp_path):
    r = run(tmp_path, minutes(60), first_seen="14:01:25", damaged=0, mtu=185)
    assert r["overall"]["minutes_expected"] == 60 and r["overall"]["minutes_logged"] == 60
    assert r["overall"]["logged_pct"] == 100.0
    assert r["delivered"] == 60 and r["delivered_pct"] == 100.0
    assert r["csv_rows_compared"] == 60 and r["csv_ts_mismatches"] == 0     # "5" on ThingSpeak = 5 in the CSV
    assert r["thingspeak"]["duplicates"] == [] and r["thingspeak"]["extras"] == [] and r["thingspeak"]["missing"] == []
    assert r["page"]["duplicate_rows"] == 0 and r["page"]["simulated_rows"] == 0 and r["page"]["garbage_lines"] == 0
    assert r["first_record_utc"] == "2026-12-07T14:00:00Z" and r["first_record_latency_s"] == 85
    assert r["power_cycle"]["lost_minutes"] is None and r["power_cycle"]["boot_changes"] == []
    assert r["gap_minutes"] is None and r["resent_minutes"] is None
    assert r["F7"]["verdict"] == "PASS" and r["F8"]["verdict"] == "PASS"
    assert len(r["runs"]) == 1 and r["runs"][0]["run"] == 104 and r["runs"][0]["boots"] == 1
    assert r["runs"][0]["segments"][0] == {"boot": BOOT_A, "first_utc": "2026-12-07T14:00:00Z", "last_utc": "2026-12-07T14:59:00Z",
                                           "expected": 60, "logged": 60, "first_seq": 1, "last_seq": 60, "seq_missing": 0}
    assert r["tbm"] == {
        "e6_minutes_logged": "60", "e6_minutes_expected": "60", "e6_logged_pct": "100.0",
        "e6_resent_minutes": "n/a", "e6_gap_minutes": "n/a", "e6_damaged_lines": "0", "e6_mtu_bytes": "185",
        "e6_delivered_pct": "100.0", "e6_csv_rows": "60", "e6_csv_ts_mismatches": "0",
        "e6_powercycle_lost_minutes": "n/a", "first_record_utc": "2026-12-07 14:00 UTC",
        "first_record_latency_s": "85", "e6_hours": "1.0"}


def test_gap_of_10_minutes_fully_resent(tmp_path):
    r = run(tmp_path, minutes(60), gaps=["14:20-14:30"])
    assert r["gap_minutes"] == 10 and r["resent_minutes"] == 10
    assert r["gaps"][0]["start_utc"] == "2026-12-07T14:20:00Z" and r["gaps"][0]["end_utc"] == "2026-12-07T14:30:00Z"
    assert r["gaps"][0]["not_resent"] == []
    assert r["overall"]["minutes_logged"] == 60 and r["F7"]["verdict"] == "PASS" and r["F8"]["verdict"] == "PASS"
    assert r["tbm"]["e6_resent_minutes"] == "10" and r["tbm"]["e6_gap_minutes"] == "10"


def test_gap_partly_not_resent(tmp_path):
    rows = [x for x in minutes(60) if x["seq"] not in (24, 25)]          # 14:23 and 14:24 never arrived
    r = run(tmp_path, rows, gaps=["14:20-14:30"])
    assert r["gap_minutes"] == 10 and r["resent_minutes"] == 8
    assert r["gaps"][0]["not_resent"] == ["2026-12-07T14:23:00Z", "2026-12-07T14:24:00Z"]
    assert r["overall"]["minutes_expected"] == 60 and r["overall"]["minutes_logged"] == 58
    assert r["tbm"]["e6_logged_pct"] == "96.6"                              # 58/60 = 96.67, never rounded up
    assert r["runs"][0]["missing_minutes"] == ["2026-12-07T14:23:00Z", "2026-12-07T14:24:00Z"]
    assert r["runs"][0]["segments"][0]["seq_missing"] == 2
    assert r["F7"]["verdict"] == "FAIL" and "58 of 60" in r["F7"]["reason"]
    assert r["delivered_pct"] == 100.0 and r["csv_rows_compared"] == 58 and r["F8"]["verdict"] == "PASS"


def test_power_cycle_losing_3_minutes(tmp_path):
    # boot A: 14:00..14:29; power cycle; boot B: 14:33..15:02 (seq starts again at 1): 14:30, 14:31, 14:32 lost
    rows = minutes(30) + minutes(30, start=T0 + dt.timedelta(minutes=33), boot=BOOT_B)
    rows[30]["status"] = rows[30]["status"].replace("e=0", "e=6")
    rows[30]["fault"] = 6
    r = run(tmp_path, rows, power_cycle="14:31")
    assert r["power_cycle"]["lost_minutes"] == 3 and r["power_cycle"]["utc"] == "2026-12-07T14:31:00Z"
    assert r["power_cycle"]["boot_changes"] == [{
        "old_boot": BOOT_A, "new_boot": BOOT_B, "last_old_utc": "2026-12-07T14:29:00Z", "first_new_utc": "2026-12-07T14:33:00Z",
        "lost_minutes": 3, "new_boot_first_seq": 1, "matches_power_cycle": True}]
    # expected is counted per boot, so the 3 lost minutes are reported, not counted against F7
    assert r["overall"]["minutes_expected"] == 60 and r["overall"]["minutes_logged"] == 60
    assert r["runs"][0]["boots"] == 2 and [s["expected"] for s in r["runs"][0]["segments"]] == [30, 30]
    assert r["page"]["boots"] == [BOOT_A, BOOT_B]
    assert r["F7"]["verdict"] == "PASS" and r["F8"]["verdict"] == "PASS" and r["csv_ts_mismatches"] == 0
    assert r["tbm"]["e6_powercycle_lost_minutes"] == "3" and r["tbm"]["e6_hours"] == "1.0"
    # without the time, every change of boot id counts, and the list says so
    r2 = run(tmp_path, rows)
    assert r2["power_cycle"]["lost_minutes"] == 3
    assert any("no --power-cycle time given" in c for c in r2["check_these"])
    # a time nowhere near the change of boot id: not guessed
    r3 = run(tmp_path, rows, power_cycle="14:10")
    assert r3["power_cycle"]["lost_minutes"] is None
    assert any("No change of boot id around the power cycle" in c for c in r3["check_these"])


def test_minute_missing_on_thingspeak(tmp_path):
    rows = minutes(60)
    entries = [e for e in entries_of(rows) if e["field8"] != "41"]         # 14:40 never reached ThingSpeak
    r = run(tmp_path, rows, entries)
    assert r["delivered"] == 59 and r["tbm"]["e6_delivered_pct"] == "98.3"
    assert r["thingspeak"]["missing"] == [{"minute_utc": "2026-12-07T14:40:00Z", "run": 104, "seq": 41, "boot": BOOT_A}]
    assert r["csv_rows_compared"] == 59 and r["csv_ts_mismatches"] == 0
    assert r["thingspeak"]["forwarded_flag_but_missing"] == 1
    assert r["F7"]["verdict"] == "PASS"
    assert r["F8"]["verdict"] == "FAIL" and "1 logged minute(s) not on ThingSpeak" in r["F8"]["reason"]


def test_duplicate_on_thingspeak(tmp_path):
    rows = minutes(60)
    entries = entries_of(rows)
    entries.append(dict(entries[9], entry_id=2000))                         # 14:09 written twice
    r = run(tmp_path, rows, entries)
    assert r["delivered"] == 60 and r["delivered_pct"] == 100.0 and r["csv_ts_mismatches"] == 0
    assert r["thingspeak"]["duplicates"] == [{"minute_utc": "2026-12-07T14:09:00Z", "entry_id": 2000}]
    assert r["thingspeak"]["extras"] == []
    assert r["F8"]["verdict"] == "FAIL" and "1 minute(s) on ThingSpeak twice" in r["F8"]["reason"]


def test_value_mismatch(tmp_path):
    rows = minutes(60)
    entries = entries_of(rows)
    entries[14]["field2"] = "650.0"                                          # 14:14: 647.8 in the CSV
    entries[20]["status"] = entries[20]["status"].replace("e=0", "e=3")      # 14:20: another fault code
    entries[30]["field5"] = ""                                               # 14:30: sun angle missing
    r = run(tmp_path, rows, entries)
    assert r["csv_rows_compared"] == 60 and r["csv_ts_mismatches"] == 3 and r["thingspeak"]["mismatch_rows"] == 3
    m = r["thingspeak"]["mismatches"]
    assert [(x["minute_utc"][11:16], x["field"], x["csv"], x["thingspeak"]) for x in m] == [
        ("14:14", "field2", "647.8", "650.0"),
        ("14:20", "status", f"TRK;r=104;p=A;e=0;b={BOOT_A};m=F", f"TRK;r=104;p=A;e=3;b={BOOT_A};m=F"),
        ("14:30", "field5", "41", "")]
    assert m[0]["entry_id"] == 1015 and m[0]["seq"] == 15
    assert r["delivered_pct"] == 100.0
    assert r["F8"]["verdict"] == "FAIL" and "3 value(s) differ from the CSV in 3 row(s)" in r["F8"]["reason"]
    assert r["tbm"]["e6_csv_ts_mismatches"] == "3"


def test_seq_mismatch_is_a_difference(tmp_path):
    rows = minutes(10)
    entries = entries_of(rows)
    entries[3]["field8"] = "99"
    r = run(tmp_path, rows, entries)
    assert r["delivered"] == 10 and r["csv_ts_mismatches"] == 1
    assert r["thingspeak"]["mismatches"][0]["field"] == "field8"


def test_two_runs(tmp_path):
    # run 104: 14:00..14:29 (30 of 30); run 105: 14:30..14:49 with 14:40 missing (19 of 20 = 95.0 %)
    rows = minutes(30) + [x for x in minutes(20, start=T0 + dt.timedelta(minutes=30), seq0=31, run=105) if x["seq"] != 41]
    r = run(tmp_path, rows)
    assert [(x["run"], x["expected"], x["logged"]) for x in r["runs"]] == [(104, 30, 30), (105, 20, 19)]
    assert r["runs"][0]["logged_pct"] == 100.0 and r["runs"][1]["logged_pct"] == 95.0
    assert r["runs"][1]["missing_minutes"] == ["2026-12-07T14:40:00Z"]
    assert r["overall"]["minutes_expected"] == 50 and r["overall"]["minutes_logged"] == 49
    assert r["tbm"]["e6_logged_pct"] == "98.0" and r["tbm"]["e6_hours"] == "0.8"      # 50 min = 0.83 h
    assert r["F7"]["verdict"] == "FAIL" and "run 105: 19 of 20" in r["F7"]["reason"] and "run 104" not in r["F7"]["reason"]
    assert r["delivered_pct"] == 100.0 and r["F8"]["verdict"] == "PASS"


def test_one_missing_minute_in_200_still_passes(tmp_path):
    rows = [x for x in minutes(200) if x["seq"] != 77]                       # 199 of 200 = 99.5 %
    r = run(tmp_path, rows)
    assert r["tbm"]["e6_logged_pct"] == "99.5" and r["F7"]["verdict"] == "PASS"
    assert r["tbm"]["e6_hours"] == "3.3"


def test_sim_rows_are_left_out(tmp_path):
    sim = minutes(5, start=T0 + dt.timedelta(minutes=10), boot="SIM00001", run=9, sim=1, fwd=0)   # demo rows, 14:10..14:14
    rows = minutes(60) + sim
    entries = entries_of(minutes(60))
    entries.append(dict(ts_entry(sim[0], 3000), created_at="2026-12-07 14:10:30 UTC"))             # a simulated entry on the channel
    r = run(tmp_path, rows, entries)
    assert r["page"]["rows_read"] == 65 and r["page"]["simulated_rows"] == 5
    assert r["overall"]["minutes_expected"] == 60 and r["overall"]["minutes_logged"] == 60
    assert [x["run"] for x in r["runs"]] == [104] and r["page"]["boots"] == [BOOT_A]
    assert r["thingspeak"]["simulated"] == 1 and r["thingspeak"]["extras"] == [] and r["thingspeak"]["duplicates"] == []
    assert r["first_record_utc"] == "2026-12-07T14:00:00Z"
    assert r["F7"]["verdict"] == "PASS" and r["F8"]["verdict"] == "PASS"
    assert any("5 row(s) of the page CSV are simulated" in c for c in r["check_these"])


def test_only_sim_rows_is_not_a_pass(tmp_path):
    r = run(tmp_path, minutes(5, sim=1), [])
    assert r["F7"]["verdict"] == "NOT DETERMINED" and r["F8"]["verdict"] == "NOT DETERMINED"
    assert r["tbm"]["e6_logged_pct"] == "n/a" and r["tbm"]["first_record_utc"] == "n/a"


def test_both_header_versions(tmp_path):
    new = run(tmp_path, minutes(60))
    old = run(tmp_path, minutes(60), header=OLD_HEADER)
    assert old["page_files"][0]["has_ts_panel_quantity"] is False and old["page_files"][0]["columns"] == 29
    assert new["page_files"][0]["has_ts_panel_quantity"] is True and new["page_files"][0]["columns"] == 30
    assert old["tbm"] == new["tbm"] and old["F8"]["verdict"] == "PASS"
    assert old["csv_ts_mismatches"] == 0


def test_current_quantity_uses_i_panel_ma(tmp_path):
    # ts_panel_quantity = current_mA: fields 1-2 carry i_panel_ma (161.94 -> 161.9), field1 in mode T, field2 in mode F
    rows = minutes(10, quantity="current_mA") + minutes(10, start=T0 + dt.timedelta(minutes=10), seq0=11, mode="T", quantity="current_mA")
    r = run(tmp_path, rows)
    assert r["csv_rows_compared"] == 20 and r["csv_ts_mismatches"] == 0 and r["F8"]["verdict"] == "PASS"
    # the same ThingSpeak data against a CSV without the column: compared as power, 20 differences, and a hint
    old = run(tmp_path, rows, header=OLD_HEADER)
    assert old["csv_ts_mismatches"] == 20 and old["F8"]["verdict"] == "FAIL"
    assert {m["field"] for m in old["thingspeak"]["mismatches"]} == {"field1", "field2"}
    assert any("no ts_panel_quantity column" in c for c in old["check_these"])


def test_current_rounding_and_reversed_sensor():
    r = row(T0, 1, quantity="current_mA")
    r = {k: str(v) for k, v in r.items()}
    assert e6.expected_entry(dict(r, i_panel_ma="161.95"))["field2"] == 162.0       # JS Math.round: halves go up
    assert e6.expected_entry(dict(r, i_panel_ma="-0.4"))["field2"] == 0.0           # clamped at 0
    assert e6.expected_entry(dict(r, i_panel_ma="-7"))["field2"] == ""              # reversed sensor: left out
    assert e6.expected_entry(dict(r, i_panel_ma=""))["field2"] == ""
    assert e6.expected_entry(dict(r, i_panel_ma="12.34"))["field1"] == ""           # mode F: nothing in field1


def test_garbage_lines(tmp_path):
    good = minutes(60)
    junk = ["hello world", "", "2026-12-07T15:00:00Z,2026-12-07 15:00:00,,61,647.8",       # cut-off row
            ",".join(HEADER),                                                              # a second header
            "not-a-time," + ",".join(str(good[0][k]) for k in HEADER[1:]),
            ",".join(str(dict(good[1], seq="abc")[k]) for k in HEADER), "   "]
    r = run(tmp_path, good, extra_lines=junk)
    assert r["page"]["garbage_lines"] == 4 and r["page"]["rows_read"] == 60
    assert r["overall"]["minutes_expected"] == 60 and r["overall"]["minutes_logged"] == 60
    assert r["F7"]["verdict"] == "PASS" and r["F8"]["verdict"] == "PASS"
    assert any("4 line(s) were not records" in c for c in r["check_these"])
    # garbage in the ThingSpeak export, and a byte-order mark
    ts = tmp_path / "feeds_junk.csv"
    write_ts(ts, entries_of(good))
    text = ts.read_text(encoding="utf-8")
    ts.write_text("﻿" + text + "garbage,line\n\nnot a date,1,2,3\n", encoding="utf-8")
    r2 = e6.analyse([write_page(tmp_path / "p2.csv", good)], [str(ts)])
    assert r2["thingspeak"]["files"][0]["garbage"] == 2 and r2["delivered"] == 60 and r2["F8"]["verdict"] == "PASS"


def test_not_a_page_csv(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("a,b,c\n1,2,3\n")
    with pytest.raises(SystemExit):
        e6.read_page_csv(str(p))
    with pytest.raises(SystemExit):
        e6.read_ts_csv(str(p))


# ------------------------------------------------------------- other cases
def test_extras_and_entries_outside_the_window(tmp_path):
    rows = minutes(60)
    entries = entries_of(rows)
    # yesterday's data on the same channel (ignored), and one entry inside the window that the page never logged
    old = [ts_entry(x, 500 + i) for i, x in enumerate(minutes(20, start=T0 - dt.timedelta(days=1), boot="OLDB0001"))]
    gap_rows = [x for x in rows if x["seq"] != 31]
    stray = [e for e in entries if e["field8"] == "31"]
    r = run(tmp_path, gap_rows, old + [e for e in entries if e["field8"] != "31"] + stray)
    assert r["thingspeak"]["entries"] == 80 and r["thingspeak"]["outside_window_ignored"] == 20 and r["thingspeak"]["in_window"] == 60
    assert r["thingspeak"]["extras"] == [{"minute_utc": "2026-12-07T14:30:00Z", "entry_id": 1031,
                                          "status": f"TRK;r=104;p=A;e=0;b={BOOT_A};m=F"}]
    assert r["delivered"] == 59 and r["delivered_pct"] == 100.0             # 59 logged minutes, all 59 delivered
    assert r["F8"]["verdict"] == "PASS"                                      # extras are listed, not a failure of F8
    assert r["first_record_utc"] == "2026-12-07T14:00:00Z"                  # not yesterday's
    assert any("no row in the page CSV" in c for c in r["check_these"])


def test_two_overlapping_page_exports_and_duplicates(tmp_path):
    rows = minutes(60)
    a = write_page(tmp_path / "a.csv", [dict(x, forwarded=0) for x in rows[:40]])
    b = write_page(tmp_path / "b.csv", rows[30:])
    ts = write_ts(tmp_path / "feeds.csv", entries_of(rows))
    r = e6.analyse([a, b], [ts])
    assert r["page"]["rows_read"] == 70 and r["page"]["overlap_rows_between_files"] == 10 and r["page"]["duplicate_rows"] == 0
    assert r["overall"]["minutes_logged"] == 60 and r["F7"]["verdict"] == "PASS" and r["F8"]["verdict"] == "PASS"
    assert r["thingspeak"]["on_thingspeak_but_flag_0"] == 30                 # 14:00..14:29 only in the early export
    # the same ThingSpeak export given twice is not 60 duplicates
    assert e6.analyse([b, a], [ts, ts])["thingspeak"]["duplicates"] == []
    # a true duplicate: the same minute twice in one export (a second seq filed under 14:05)
    dup = rows + [dict(rows[5], seq=200)]
    r2 = run(tmp_path, dup, entries_of(rows))
    assert r2["page"]["duplicate_rows"] == 1 and r2["runs"][0]["duplicates"] == 1
    assert r2["overall"]["minutes_logged"] == 60 and r2["overall"]["minutes_expected"] == 60
    assert any("Duplicate in the page CSV" in c for c in r2["check_these"])


def test_times_typed_in_uk_time_in_summer(tmp_path):
    t0 = dt.datetime(2026, 6, 15, 14, 0, tzinfo=UTC)                         # 15:00 BST
    rows = minutes(60, start=t0)
    r = run(tmp_path, rows, gaps=["15:20-15:30"], tz="Europe/London", first_seen="15:01:10")
    assert r["gaps"][0]["start_utc"] == "2026-06-15T14:20:00Z" and r["resent_minutes"] == 10
    assert r["first_record_latency_s"] == 70
    # the same clock times read as UTC fall after the CSV: nothing resent, and a warning
    r2 = run(tmp_path, rows, gaps=["15:20-15:30"])
    assert r2["resent_minutes"] == 0 and any("outside the page CSV" in c for c in r2["check_these"])


def test_time_parsing():
    ref = dt.datetime(2026, 12, 7, 14, 30, tzinfo=UTC)
    assert e6.split_gap("14:20-14:30") == ("14:20", "14:30")
    assert e6.split_gap("2026-12-07T14:20-2026-12-07T14:30") == ("2026-12-07T14:20", "2026-12-07T14:30")
    assert e6.split_gap("2026-12-07T14:20:00Z/2026-12-07T14:30:00Z") == ("2026-12-07T14:20:00Z", "2026-12-07T14:30:00Z")
    assert e6.parse_user_time("14:20", "UTC", ref) == dt.datetime(2026, 12, 7, 14, 20, tzinfo=UTC)
    assert e6.parse_user_time("2026-12-07 14:20", "Europe/London", None) == dt.datetime(2026, 12, 7, 14, 20, tzinfo=UTC)
    assert e6.parse_user_time("2026-07-01T14:20", "Europe/London", None) == dt.datetime(2026, 7, 1, 13, 20, tzinfo=UTC)
    assert e6.parse_user_time("2026-07-01T14:20:00Z", "Europe/London", None) == dt.datetime(2026, 7, 1, 14, 20, tzinfo=UTC)
    assert e6.parse_user_time("00:05", "UTC", dt.datetime(2026, 12, 7, 23, 50, tzinfo=UTC)) == dt.datetime(2026, 12, 8, 0, 5, tzinfo=UTC)
    for text in ("2026-12-07 14:05:00 UTC", "2026-12-07T14:05:00Z", "2026-12-07T14:05:00+00:00",
                 "2026-12-07 14:05:00 +0000", "2026-12-07T15:05:00+01:00"):
        assert e6.parse_stamp(text) == dt.datetime(2026, 12, 7, 14, 5, tzinfo=UTC), text
    assert e6.parse_stamp("rubbish") is None and e6.parse_stamp("") is None
    with pytest.raises(SystemExit):
        e6.split_gap("half past two")
    assert e6.fmt_pct(99.96) == "99.9" and e6.fmt_pct(100.0) == "100.0" and e6.fmt_pct(98.95) == "98.9"


def test_gap_given_as_iso_and_two_gaps(tmp_path):
    rows = [x for x in minutes(60) if x["seq"] != 46]                        # 14:45 missing
    r = run(tmp_path, rows, gaps=["2026-12-07T14:20-2026-12-07T14:30", "14:44:30-14:47"])
    assert [(g["minutes"], g["resent"]) for g in r["gaps"]] == [(10, 10), (2, 1)]   # second gap: minutes 14:45, 14:46
    assert r["gap_minutes"] == 12 and r["resent_minutes"] == 11


def test_no_thingspeak_export(tmp_path):
    r = e6.analyse([write_page(tmp_path / "p.csv", minutes(60))])
    assert r["F7"]["verdict"] == "PASS" and r["F8"]["verdict"] == "NOT DETERMINED"
    assert r["tbm"]["e6_delivered_pct"] == "n/a" and r["tbm"]["e6_csv_rows"] == "n/a"


# -------------------------------------------------------------- the command
def test_command_writes_the_three_files(tmp_path):
    rows = [x for x in minutes(60) if x["seq"] not in (24, 25)]
    page = write_page(tmp_path / "page.csv", rows, extra_lines=["junk"])
    ts = write_ts(tmp_path / "feeds.csv", entries_of(rows))
    out = tmp_path / "out"
    p = subprocess.run([sys.executable, TOOL, "--page-csv", page, "--ts-csv", ts, "--gap", "14:20-14:30",
                        "--tz", "Europe/London", "--damaged", "2", "--mtu", "185", "--out", str(out)],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    assert "F7: FAIL" in p.stdout and "F8: PASS" in p.stdout
    tbm = dict(line[4:].split("=", 1) for line in (out / "e6_tbm.txt").read_text().splitlines())
    assert tbm == {"e6_minutes_logged": "58", "e6_minutes_expected": "60", "e6_logged_pct": "96.6",
                   "e6_resent_minutes": "8", "e6_gap_minutes": "10", "e6_damaged_lines": "2", "e6_mtu_bytes": "185",
                   "e6_delivered_pct": "100.0", "e6_csv_rows": "58", "e6_csv_ts_mismatches": "0",
                   "e6_powercycle_lost_minutes": "n/a", "first_record_utc": "2026-12-07 14:00 UTC",
                   "first_record_latency_s": "n/a", "e6_hours": "1.0"}
    assert all(line.startswith("TBM:") for line in (out / "e6_tbm.txt").read_text().splitlines())
    j = json.loads((out / "e6_results.json").read_text())
    assert j["tbm"] == tbm and j["F7"]["verdict"] == "FAIL" and j["page"]["garbage_lines"] == 1
    md = (out / "e6_results.md").read_text()
    table = [line for line in md.splitlines() if line.startswith("| ")]
    assert table[1:8] == [                                                  # the report's row order
        "| Minutes logged / expected | >= 99 % | 58 / 60 = 96.6 % |",
        "| Minutes resent after reconnection | all | 8 of 10 |",
        "| Damaged lines; negotiated packet size | none kept | 2; 185 bytes |",
        "| Delivered to ThingSpeak | 100 % | 100.0 % |",
        "| Page CSV against ThingSpeak export | 0 differences | 58 rows, 0 differences |",
        "| Minutes lost at power cycle | reported | n/a |",
        "| First real record on ThingSpeak | - | 2026-12-07 14:00 UTC, n/a s after its minute |"]
    assert "**F7: FAIL**" in md and "**F8: PASS**" in md and "## Per run" in md and "## Check these" in md
    assert "| 104 | 3F2A91C0 | 2026-12-07T14:00:00Z | 2026-12-07T14:59:00Z | 60 | 58 | 96.6 | 1-60 | |" in md


def test_every_report_key_is_written(tmp_path):
    """Each [TBM:e6_*] key of section 4.3.6 (and the two first_record keys of Table 4.a) has a line."""
    report = os.path.join(os.environ.get("EPS_SHARED", "/home/claude/shared"), "report_text_5dec.txt")
    if not os.path.exists(report):
        pytest.skip("report text not found (set EPS_SHARED)")
    keys = set(re.findall(r"\[TBM:(e6_\w+|first_record_\w+)\]", open(report, encoding="utf-8").read()))
    assert keys and keys <= set(run(tmp_path, minutes(5))["tbm"])


# ----------------------------------------------- the page's own code (Node)
NODE_SCRIPT = r"""
import * as P from %(protocol)s;
const quantity = process.argv[2];
const cfg = { ...P.DEFAULT_CFG, quantity };
const store = P.emptyStore();
const line = (boot, seq, mode) => {
  const body = `M boot=${boot} seq=${seq} up=${(60 * seq + 10.1).toFixed(1)} n=619 ${mode === 'T' ? 'trk' : 'fix'}=${(640 + seq * 0.37).toFixed(2)} ima=${(160 + seq * 0.0931).toFixed(3)} ard=300.0 mot=66.2 sen=0.75 use=366.95 V=5.000 sun=${120 + seq} srv=90 mov=${seq %% 7 === 0 ? 1 : 0} m=${mode} run=104 p=A`;
  return `${body}*${P.xorChecksum(body).toString(16).toUpperCase().padStart(2, '0')}`;
};
const t0 = Date.UTC(2026, 11, 7, 14, 0, 0) / 1000;
// boot A heard at 14:00:20 with 80 s of uptime; minutes 1..30, of which 12..19 arrive late (a gap, then resent)
P.noteBoot(store, 'AAAA0001', 80, t0 + 20).keep = 1440;
const order = [...Array(11).keys()].map((i) => i + 1).concat([20, 21, 22], [12, 13, 14, 15, 16, 17, 18, 19], [...Array(8).keys()].map((i) => i + 23));
const sent = [];
const forward = () => { const { batch, cursor } = P.planForward(store); sent.push(...batch.map((r) => P.toEntry(r, cfg))); P.markSent(store, batch, cursor, cfg); };
for (const s of order) {
  const p = P.parseLine(line('AAAA0001', s, s <= 15 ? 'F' : 'T'));
  P.addRecord(store, P.recordFromFields(p.f));
  if (s === 11 || s === 19) forward();
}
forward();
// power cycle: boot B heard 35 min after t0 with 15 s of uptime; minutes 1..20
P.noteBoot(store, 'BBBB0002', 15, t0 + 35 * 60).keep = 1440;
for (let s = 1; s <= 20; s++) P.addRecord(store, P.recordFromFields(P.parseLine(line('BBBB0002', s, 'T')).f));
forward();
console.log(JSON.stringify({ csv: P.toCsv(Object.values(store.records), cfg), entries: sent }));
"""


def node_case(tmp_path, quantity):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    script = tmp_path / "gen.mjs"
    script.write_text(NODE_SCRIPT % {"protocol": json.dumps("file://" + PROTOCOL)})
    p = subprocess.run([node, str(script), quantity], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    d = json.loads(p.stdout)
    page = tmp_path / f"page_{quantity}.csv"
    page.write_text(d["csv"], encoding="utf-8")
    entries = []
    for i, e in enumerate(d["entries"]):
        x = {k: "" for k in TS_HEADER}
        x.update({k: v for k, v in e.items()}, entry_id=7001 + i,
                 created_at=e["created_at"].replace(" +0000", " UTC"))
        entries.append(x)
    return str(page), entries


@pytest.mark.parametrize("quantity", ["power", "current"])
def test_page_code_end_to_end(tmp_path, quantity):
    """CSV by protocol.js toCsv, entries by toEntry after planForward: a gap resent and a power cycle."""
    page, entries = node_case(tmp_path, quantity)
    ts = write_ts(tmp_path / "feeds.csv", entries)
    r = e6.analyse([page], [ts], gaps=["14:11-14:19"], power_cycle="14:32")
    # boot A: offset = 14:00:20 - 80 s; seq s has up = 60 s + 10.1, so minute = round((60 s - 49.9)/60) min = s - 1:
    # seq 1..30 -> 14:00..14:29. Boot B: offset = 14:35:00 - 15 s; seq 1 -> round(2155.1/60) = 36: 14:36..14:55
    seg = r["runs"][0]["segments"]
    assert [(s["boot"], s["first_utc"][11:16], s["last_utc"][11:16], s["expected"], s["logged"]) for s in seg] == [
        ("AAAA0001", "14:00", "14:29", 30, 30), ("BBBB0002", "14:36", "14:55", 20, 20)]
    assert r["overall"]["minutes_expected"] == 50 and r["overall"]["minutes_logged"] == 50
    assert r["gap_minutes"] == 8 and r["resent_minutes"] == 8        # seq 12..19 = 14:11..14:18
    assert r["power_cycle"]["lost_minutes"] == 6                            # 14:30..14:35
    # minutes 12..19 arrived after 20..22: the page's forwarding waits at a minute the board still has,
    # so all 50 go to ThingSpeak, in order, once
    assert len(entries) == 50 and r["delivered"] == 50 and r["tbm"]["e6_delivered_pct"] == "100.0"
    assert [e["field8"] for e in entries] == list(range(1, 31)) + list(range(1, 21))
    assert r["thingspeak"]["missing"] == []
    assert r["csv_rows_compared"] == 50 and r["csv_ts_mismatches"] == 0, r["thingspeak"]["mismatches"][:3]
    assert r["thingspeak"]["duplicates"] == [] and r["thingspeak"]["extras"] == []
    assert r["thingspeak"]["forwarded_flag_but_missing"] == 0 and r["thingspeak"]["on_thingspeak_but_flag_0"] == 0
    assert r["F7"]["verdict"] == "PASS" and r["F8"]["verdict"] == "PASS"
    assert r["first_record_utc"] == "2026-12-07T14:00:00Z"
    assert r["page_files"][0]["has_ts_panel_quantity"] is True
    # a wrong value on ThingSpeak is found in the page's own format too
    k = "field1" if entries[-1]["field1"] != "" else "field2"
    entries[-1][k] = float(entries[-1][k]) + 0.1
    r2 = e6.analyse([page], [write_ts(tmp_path / "feeds2.csv", entries)])
    assert r2["csv_ts_mismatches"] == 1 and r2["thingspeak"]["mismatches"][0]["field"] == k
