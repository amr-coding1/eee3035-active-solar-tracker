"""
Tests of single_panel_results.py (one panel, fixed then tracking). Run: pytest analysis/py/test_single_panel_results.py

Everything here is simulated or hand-made input with known truth; nothing is a measurement.
"""
import json
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import single_panel_results as spr  # noqa: E402
import single_panel_sim as sim  # noqa: E402


# ------------------------------------------------------------------ helpers
def m_line(seq, run, mode=None, panel=None, key=None, n=600, ard=100.0, mot=20.0, sen=0.6, boot="AAAA0001",
           extra="", mov=0):
    """One board line with a correct checksum. key: 'trk'/'fix' (default from mode); None values are left out."""
    parts = ["M boot=%s" % boot, "seq=%d" % seq, "up=%.1f" % (60.0 * seq), "n=%d" % n]
    key = key or ("trk" if mode == "T" else "fix")
    if panel is not None:
        parts.append("%s=%.1f" % (key, panel))
    for k, v in (("ard", ard), ("mot", mot), ("sen", sen)):
        if v is not None:
            parts.append("%s=%.1f" % (k, v))
    if None not in (ard, mot, sen):
        parts.append("use=%.1f" % (ard + mot + sen))
    parts += ["V=5.000", "sun=97", "srv=97", "mov=%d" % mov, "run=%d" % run, "p=A"]
    if mode:
        parts.append("m=%s" % mode)
    if extra:
        parts.append(extra)
    return sim.with_checksum(" ".join(parts))


def session(blocks, **kw):
    """blocks: [(run, mode, [panel per minute])] -> board-line text; seq counts up."""
    lines, seq = [], 0
    for run, mode, vals in blocks:
        for v in vals:
            seq += 1
            lines.append(m_line(seq, run, mode, v, **kw))
    return "\n".join(lines) + "\n"


def analyse_lines(text, **kw):
    recs, bad = spr.load_m_lines(text)
    kw.setdefault("n_boot", 300)
    return spr.analyse(recs, bad, ["test"], **kw)


SPEC_BODY = ("M boot=3F2A91C0 seq=4 up=180.1 n=619 trk=464.0 ard=300.0 mot=150.2 sen=0.6 use=450.8 V=5.000 sun=97 "
             "srv=97 mov=1 run=203 p=A m=T")


# ------------------------------------------------------------------ parsing board lines
def test_spec_line_is_parsed():
    r = spr.parse_m_line(sim.with_checksum(SPEC_BODY))
    assert r["boot"] == "3F2A91C0" and r["seq"] == 4 and r["run"] == 203 and r["mode"] == "T"
    assert r["panel"] == 464.0 and r["ard"] == 300.0 and r["mot"] == 150.2 and r["sen"] == 0.6
    assert r["use"] == 450.8 and r["V"] == 5.0 and r["n"] == 619 and r["mov"] is True and r["sim"] is False


def test_fixed_mode_panel_comes_from_fix_key_and_key_order_is_free():
    body = "M boot=AB seq=9 up=1.0 n=600 fix=210.5 ard=1 mot=2 sen=3 use=6 V=5 sun=83 srv=83 mov=0 m=F run=103 p=A"
    r = spr.parse_m_line(sim.with_checksum(body))
    assert r["mode"] == "F" and r["panel"] == 210.5 and r["run"] == 103 and r["mov"] is False


def test_damaged_and_foreign_lines():
    good = sim.with_checksum(SPEC_BODY)
    assert spr.parse_m_line(good.replace("464.0", "464.1")) == "bad"          # checksum no longer fits
    assert spr.parse_m_line(SPEC_BODY) == "bad"                                # no checksum at all
    assert spr.parse_m_line(good[:-1]) == "bad"                                # cut short
    assert spr.parse_m_line(sim.with_checksum("M boot=AB seq=1 up=1 n=5 trk=1.0 p=A m=T")) == "bad"   # no run
    assert spr.parse_m_line("H fw=ble3 boot=3F2A91C0 up=1.0*00") is None
    assert spr.parse_m_line("L up=189.2 trk=507.3*26") is None
    assert spr.parse_m_line("") is None
    assert spr.parse_m_line("10:02:11.120 -> " + good)["seq"] == 4             # text in front is ignored


def test_missing_keys_become_unknown_not_zero():
    r = spr.parse_m_line(m_line(1, 203, "T", 400.0, sen=None))
    assert r["sen"] is None and r["use"] is None and r["ard"] == 100.0
    r = spr.parse_m_line(m_line(2, 203, "T", None))
    assert r["panel"] is None
    recs, bad = spr.load_m_lines("\n".join([m_line(1, 0, "F", 2.0), "garbage", SPEC_BODY, m_line(2, 101, "F", 5.0)]))
    assert len(recs) == 2 and bad == 1


# ------------------------------------------------------------------ hygiene
def test_run0_trim_low_n_and_mode_check():
    lines = [m_line(1, 0, "F", 2.0), m_line(2, 101, "F", 50.0), m_line(3, 101, "F", 100.0),
             m_line(4, 101, "F", 100.0, n=100), m_line(5, 101, "F", 102.0),
             m_line(6, 201, "T", 150.0), m_line(7, 201, "F", 999.0, key="fix"), m_line(8, 201, "T", 300.0),
             m_line(8, 201, "T", 300.0), m_line(10, 201, "T", 302.0)]
    res = analyse_lines("\n".join(lines))
    c = res["hygiene"]["counts"]
    assert c == {"ok": 4, "run0": 1, "trimmed": 2, "low_n": 1, "mode_mismatch": 1}
    assert res["hygiene"]["duplicates_removed"] == 1
    assert res["hygiene"]["boots"][0]["missing_seq"] == [9]
    assert res["hygiene"]["completeness_pct"] == pytest.approx(90.0)
    g = res["gain"]
    assert g["positions"][0]["fixed"]["mean_mw"] == pytest.approx(101.0)      # 100 and 102 only
    assert g["positions"][0]["track"]["mean_mw"] == pytest.approx(301.0)      # the 999 mW fixed-mode minute is out
    notes = " ".join(res["notes"])
    assert "mode tag does not fit" in notes and "fewer than" in notes and "missing" in notes


def test_trim_can_be_switched_off_and_min_n_set():
    text = session([(101, "F", [100, 100]), (201, "T", [200, 200])])
    assert analyse_lines(text, trim_min=0)["hygiene"]["counts"]["ok"] == 4
    assert analyse_lines(text, trim_min=1)["hygiene"]["counts"]["ok"] == 2
    assert analyse_lines(text, trim_min=0, min_n=700)["hygiene"]["counts"]["low_n"] == 4


def test_missing_mode_tag_uses_the_key_then_the_run_id():
    # no m= tag: trk= in a fixed run is still caught (the key gives the mode)
    lines = [m_line(1, 101, None, 100.0, key="fix"), m_line(2, 101, None, 100.0, key="fix"),
             m_line(3, 101, None, 500.0, key="trk"), m_line(4, 201, None, 200.0, key="trk"),
             m_line(5, 201, None, 200.0, key="trk")]
    res = analyse_lines("\n".join(lines))
    assert res["hygiene"]["counts"]["mode_mismatch"] == 1
    assert res["gain"]["gross_gain"] == pytest.approx(1.0)


def test_record_with_both_panel_keys_takes_the_one_of_its_mode():
    body = "M boot=AB seq=1 up=1 n=600 trk=300.0 fix=100.0 ard=1 mot=1 sen=1 use=3 V=5 run=201 p=A m=T"
    r = spr.parse_m_line(sim.with_checksum(body))
    assert r["panel"] == 300.0 and r["both_panel_keys"]
    body = body.replace("run=201", "run=101").replace(" m=T", "")
    assert spr.parse_m_line(sim.with_checksum(body))["panel"] == 100.0        # no tag: the run id decides


# ------------------------------------------------------------------ the gain, by hand
def test_gain_and_paired_t_by_hand():
    text = session([(101, "F", [0, 100, 100]), (102, "F", [0, 200, 200]),
                    (201, "T", [0, 300, 300]), (202, "T", [0, 300, 300])])
    res = analyse_lines(text)
    g = res["gain"]
    assert g["gross_gain"] == pytest.approx(1.0)                 # (300 + 300) / (100 + 200) - 1
    assert g["e_fixed_wh"] == pytest.approx(0.300) and g["e_track_wh"] == pytest.approx(0.600)
    assert g["headline"] == "uncorrected" and g["gross_gain_drift_corrected"] is None
    pt = g["paired_t"]                                           # d = 200, 100: mean 150, s = 70.71, se = 50
    assert pt["mean_diff_mw"] == pytest.approx(150.0) and pt["se_mw"] == pytest.approx(50.0)
    assert pt["t"] == pytest.approx(3.0) and pt["df"] == 1
    assert pt["p_two_sided"] == pytest.approx(1 - 2 / math.pi * math.atan(3.0), abs=1e-9)
    assert pt["ci95_diff_mw"][0] == pytest.approx(150 - 12.706 * 50)
    assert pt["ci95_gain"][1] == pytest.approx(2 * (150 + 12.706 * 50) / 300.0)
    assert [r["ratio"] for r in g["positions"]] == pytest.approx([3.0, 1.5])
    assert g["current_gain"] == pytest.approx(2 * math.sqrt(300) / (10 + math.sqrt(200)) - 1)
    assert "two reference runs" in " ".join(res["notes"])


def test_sweeps_are_averaged_per_position_and_listed():
    text = session([(101, "F", [0, 100]), (201, "T", [0, 200]), (101, "F", [0, 120]), (201, "T", [0, 260])])
    g = analyse_lines(text)["gain"]
    assert g["positions"][0]["fixed"]["mean_mw"] == pytest.approx(110.0)
    assert g["positions"][0]["fixed"]["n_blocks"] == 2
    assert g["gross_gain"] == pytest.approx(230.0 / 110.0 - 1)
    assert g["sweeps"]["1"]["gain"] == pytest.approx(1.0) and g["sweeps"]["2"]["gain"] == pytest.approx(260 / 120 - 1)
    assert g["paired_t"] is None                                 # one position: no test, no invented interval
    assert g["sweep_repeat"]["n"] == 2


def test_positions_without_a_partner_are_left_out_and_said_so():
    text = session([(101, "F", [0, 100]), (102, "F", [0, 100]), (201, "T", [0, 200])])
    res = analyse_lines(text)
    assert res["gain"]["n_positions"] == 1 and res["gain"]["gross_gain"] == pytest.approx(1.0)
    assert "without a partner" in " ".join(res["notes"])


def test_no_pairs_gives_no_gain_and_no_numbers():
    res = analyse_lines(session([(101, "F", [0, 100, 100])]))
    assert res["gain"] is None and "gross_gain_pct" not in res["numbers"]
    md = spr.write_markdown(res, [])
    assert "**no gain**" in md
    res = analyse_lines(session([(101, "F", [0, 100]), (201, "T", [0, 200])], ard=None, mot=None, sen=None))
    assert res["model"] is None and "P_use_mW" not in res["numbers"]
    assert "cannot be filled" in spr.write_markdown(res, [])


def test_lamp_drift_by_hand_and_correction():
    # reference 400 -> 440 mW (+10 %), linear in time. Fixed measured early, tracking late.
    text = session([(900, "F", [0, 400, 400]), (101, "F", [0, 100, 100]), (201, "T", [0, 200, 200]),
                    (900, "F", [0, 440, 440])])
    res = analyse_lines(text)
    assert res["lamp"]["drift_pct"] == pytest.approx(10.0)
    assert res["lamp"]["minutes_apart"] == pytest.approx(9.0)
    g = res["gain"]
    assert g["headline"] == "drift-corrected" and g["gross_gain_uncorrected"] == pytest.approx(1.0)
    # reference means at t = 2.5 and 11.5 (uptime in min); fixed minutes at 5, 6; tracking at 8, 9
    f = lambda t: (400 + 40 * (t - 2.5) / 9.0) / 420.0                 # noqa: E731
    fixed = (100 / f(5) + 100 / f(6)) / 2
    track = (200 / f(8) + 200 / f(9)) / 2
    assert g["gross_gain"] == pytest.approx(track / fixed - 1)
    assert g["gross_gain"] < 1.0
    assert analyse_lines(text, drift_correction=False)["gain"]["headline"] == "uncorrected"
    assert "more than 2 %" in " ".join(res["notes"])


# ------------------------------------------------------------------ statistics helpers
def test_t_distribution():
    assert spr.t95(6) == pytest.approx(2.447) and spr.t95(1) == pytest.approx(12.706) and spr.t95(1000) == 1.96
    assert spr.t_two_sided_p(2.447, 6) == pytest.approx(0.05, abs=2e-4)
    assert spr.t_two_sided_p(12.706, 1) == pytest.approx(0.05, abs=2e-5)
    assert spr.t_two_sided_p(0.0, 5) == pytest.approx(1.0)
    assert spr.t_two_sided_p(2.086, 20) == pytest.approx(0.05, abs=2e-4)
    st = spr.mean_ci([1.0, 2.0, 3.0])
    assert st["mean"] == 2.0 and st["sd"] == 1.0 and st["ci95"] == pytest.approx(4.303 / math.sqrt(3))
    assert spr.mean_ci([5.0])["ci95"] is None and spr.mean_ci([])["mean"] is None


# ------------------------------------------------------------------ recovery of a known truth
@pytest.fixture(scope="module")
def demo():
    minutes, truth = sim.simulate(seed=1, true_gain=0.30, p_use_mw=120.0, drift=0.01)
    recs, bad = spr.load_m_lines("\n".join(sim.to_m_lines(minutes)))
    return spr.analyse(recs, bad, ["sim"], n_boot=2000), truth, minutes


def test_recovers_gain_within_the_stated_interval(demo):
    res, truth, _ = demo
    g = res["gain"]
    assert res["simulated"] is True
    assert g["bootstrap"]["lo"] <= truth["gain"] <= g["bootstrap"]["hi"]
    assert abs(g["gross_gain"] - truth["gain"]) < 0.005
    assert g["paired_t"]["ci95_gain"][0] <= truth["gain"] <= g["paired_t"]["ci95_gain"][1]
    assert g["paired_t"]["p_two_sided"] < 0.05
    for row in g["positions"]:
        assert row["fixed"]["mean_mw"] == pytest.approx(truth["fixed_mw"][row["angle_deg"]], rel=0.02)
        assert row["track"]["mean_mw"] == pytest.approx(450.0, rel=0.02)
    geo = g["geometry"]                                  # the simulated panel is in the squared regime
    assert 1.8 < geo["exponent"] < 2.1 and geo["cos_gain"] == pytest.approx(0.1517, abs=1e-3)
    assert geo["cos2_gain"] == pytest.approx(0.3045, abs=1e-3)


def test_recovers_drift_and_own_use_within_the_stated_uncertainty(demo):
    res, truth, _ = demo
    lamp = res["lamp"]
    assert abs(lamp["drift_pct"] - 100 * truth["drift"]) <= lamp["drift_u95_pct"]
    m = res["model"]
    assert abs(m["p_use_mw"] - truth["p_use_mw"]["tracking"]) <= m["U_k2_mw"]
    assert abs(m["p_use_mw"] - 120.0) < 1.0                       # and far inside it: only noise is simulated
    by = {s["key"]: s for s in res["p_use_states"]}
    for key, name in (("state_910", "idle"), ("state_911", "disconnected"), ("state_912", "moving")):
        s = by[key]["use"]
        assert abs(s["mean"] - truth["p_use_mw"][name]) <= s["ci95"] + 1.0
    assert by["state_910"]["ard"]["mean"] == pytest.approx(100.0, abs=2.0)
    assert by["state_912"]["mot"]["mean"] == pytest.approx(79.4, abs=2.0)
    assert by["state_910"]["sen"]["mean"] == pytest.approx(0.6, abs=0.1)
    assert by["state_912"]["n"] == 4                              # run 912 is a tracking run: m=T is accepted
    assert m["moving_extra_mw"] == pytest.approx(60.0, abs=4.0)
    assert m["connection_extra_mw"] == pytest.approx(15.0, abs=4.0)
    assert m["servo_standby"]["from"] == "state_910"
    assert m["closest_scenario"] == "b" and m["dec_budget_report"]["verdict"] == "above"


def test_drift_correction_removes_the_bias_of_a_one_way_session():
    minutes, truth = sim.simulate(seed=5, true_gain=0.25, drift=0.06, sweeps=1, order="fixed_first")
    recs, _ = spr.load_m_lines("\n".join(sim.to_m_lines(minutes)))
    res = spr.analyse(recs, n_boot=1000)
    g = res["gain"]
    assert g["gross_gain_uncorrected"] - truth["gain"] > 0.01     # tracking came later under a brighter lamp
    assert abs(g["gross_gain"] - truth["gain"]) < 0.01
    assert g["bootstrap"]["lo"] <= truth["gain"] <= g["bootstrap"]["hi"]
    assert g["drift_bound_pp"] >= 100 * abs(g["gross_gain_uncorrected"] - truth["gain"])


def test_bootstrap_interval_covers_the_truth_most_of_the_time():
    hits = 0
    seeds = range(100, 130)
    for s in seeds:
        minutes, truth = sim.simulate(seed=s, true_gain=0.28, drift=0.01)
        recs, _ = spr.load_m_lines("\n".join(sim.to_m_lines(minutes)))
        b = spr.analyse(recs, n_boot=300, seed=s)["gain"]["bootstrap"]
        hits += b["lo"] <= truth["gain"] <= b["hi"]
    assert hits >= 0.8 * len(seeds)          # nominal 95 %; a little under is expected with 3 minutes a block


def test_faulty_minutes_do_not_move_the_result():
    minutes, truth = sim.simulate(seed=1, faults=True)
    recs, bad = spr.load_m_lines("\n".join(sim.to_m_lines(minutes, corrupt_seq=40)))
    res = spr.analyse(recs, bad, n_boot=500)
    assert bad == 1 and res["hygiene"]["counts"]["low_n"] == 1
    assert abs(res["gain"]["gross_gain"] - truth["gain"]) < 0.005


# ------------------------------------------------------------------ the other input formats
def test_page_csv_gives_the_same_numbers_as_the_board_lines(demo):
    res, _, minutes = demo
    recs, bad, kind = spr.load_csv(sim.to_page_csv(minutes))
    assert kind == "page" and bad == 0 and all(r["sim"] for r in recs)
    r2 = spr.analyse(recs, n_boot=200)
    assert r2["gain"]["gross_gain"] == pytest.approx(res["gain"]["gross_gain"], abs=1e-9)
    assert r2["model"]["p_use_mw"] == pytest.approx(res["model"]["p_use_mw"], abs=1e-6)
    assert r2["hygiene"]["counts"] == res["hygiene"]["counts"] and r2["simulated"]


def test_page_csv_without_the_new_columns_still_works(demo):
    _, _, minutes = demo
    text = sim.to_page_csv(minutes)
    rows = [",".join(line.split(",")[:25]) for line in text.splitlines()]    # the columns of 1 Dec only
    recs, _, kind = spr.load_csv("\n".join(rows))
    res = spr.analyse(recs, n_boot=100)
    assert kind == "page" and abs(res["gain"]["gross_gain"] - 0.30) < 0.005   # mode from p_trk_mw / p_fix_mw
    by = {s["key"]: s for s in res["p_use_states"]}
    assert by["tracking"]["sen"]["mean"] is None and by["tracking"]["use"]["mean"] == pytest.approx(120, abs=1)


def test_thingspeak_csv(demo):
    res, _, minutes = demo
    recs, bad, kind = spr.load_csv(sim.to_thingspeak_csv(minutes))
    assert kind == "thingspeak" and bad == 0
    r2 = spr.analyse(recs, n_boot=200)
    assert r2["gain"]["gross_gain"] == pytest.approx(res["gain"]["gross_gain"], abs=1e-9)
    assert r2["model"]["p_use_mw"] == pytest.approx(res["model"]["p_use_mw"], abs=0.2)
    assert {s["key"]: s for s in r2["p_use_states"]}["tracking"]["ard"]["mean"] is None    # no split there
    assert r2["hygiene"]["n_threshold"] is None
    assert "Total (no split" not in spr.write_markdown(r2, [])


def test_csv_rows_without_a_run_are_counted_as_bad():
    text = "created_at,entry_id,field1,field2,field3,status\n2026-12-03 10:00:00 UTC,1,,100.0,120.0,TRK;p=A\n" \
           "2026-12-03 10:01:00 UTC,2,,100.0,120.0,TRK;r=101;p=A;m=F\n"
    recs, bad, kind = spr.load_csv(text)
    assert kind == "thingspeak" and bad == 1 and len(recs) == 1 and recs[0]["run"] == 101 and recs[0]["mode"] == "F"
    from datetime import datetime, timezone
    assert recs[0]["t"] == datetime(2026, 12, 3, 10, 1, tzinfo=timezone.utc).timestamp()
    assert spr._parse_time("2026-12-03T10:01:00Z") == recs[0]["t"] == spr._parse_time("2026-12-03 10:01:00 +0000")


def _short_session():
    sched = [(0, 1), (900, 3), (101, 3), (104, 3), (107, 3), (201, 3), (204, 3), (207, 3), (910, 3), (912, 3),
             (900, 3), (0, 1)]
    return sim.simulate(seed=2, true_gain=0.30, drift=0.0, sched=sched)


def _expected_gain_short(truth):
    f = [truth["fixed_mw"][a] for a in (-45.0, 0.0, 45.0)]
    return 3 * 450.0 / sum(f) - 1


def test_serial_log_with_markers_and_time_stamps():
    minutes, truth = _short_session()
    recs, info = spr.load_serial_log(sim.to_serial_log(minutes, sample_ms=500))
    assert info["time_stamped"] and info["simulated"] and info["bad_lines"] == 0
    assert info["samples"] == len(minutes) * 120 and len(recs) == len(minutes)
    assert all(r["n"] == 120 for r in recs) and all(r["sim"] for r in recs)
    res = spr.analyse(recs, n_boot=200)
    assert res["simulated"] and res["hygiene"]["counts"]["run0"] == 2
    # the first minute of every block is still trimmed, so the slew and the lamp move are out
    assert abs(res["gain"]["gross_gain"] - _expected_gain_short(truth)) < 0.01
    by = {s["key"]: s for s in res["p_use_states"]}
    assert by["state_910"]["use"]["mean"] == pytest.approx(120.0, abs=2.0)
    assert by["state_912"]["mot"]["mean"] == pytest.approx(79.4, abs=2.0)
    assert by["state_910"]["sen"]["mean"] == pytest.approx(0.6, abs=0.1)


def test_serial_log_without_time_stamps_counts_time_from_the_readings():
    minutes, truth = _short_session()
    text = sim.to_serial_log(minutes, sample_ms=500, timestamps=False)
    recs, info = spr.load_serial_log(text, sample_ms=500)
    assert not info["time_stamped"] and len(recs) == len(minutes)
    assert abs(spr.analyse(recs, n_boot=100)["gain"]["gross_gain"] - _expected_gain_short(truth)) < 0.01


def test_serial_log_with_a_run_times_file_instead_of_markers():
    minutes, truth = _short_session()
    text = "\n".join(line for line in sim.to_serial_log(minutes, sample_ms=500).splitlines() if "# run" not in line)
    rows, t = ["run,start,end"], 10 * 3600
    for run, mins in [(0, 1), (900, 3), (101, 3), (104, 3), (107, 3), (201, 3), (204, 3), (207, 3), (910, 3),
                      (912, 3), (900, 3), (0, 1)]:
        if run:
            rows.append("%d,%02d:%02d:%02d,%02d:%02d:%02d" % (run, t // 3600, t // 60 % 60, t % 60, (t + 60 * mins)
                                                             // 3600, (t + 60 * mins) // 60 % 60, (t + 60 * mins) % 60))
        t += 60 * mins
    recs, info = spr.load_serial_log(text, spr.load_run_times("\n".join(rows)))
    res = spr.analyse(recs, n_boot=100)
    assert abs(res["gain"]["gross_gain"] - _expected_gain_short(truth)) < 0.01
    assert res["lamp"]["n_reference_runs"] == 2


def test_serial_log_bad_lines_partial_minute_and_exact_format():
    lines = ["# run 101"]
    lines += [" Panel: 100.00  Motor:20.00  Tracking System: 0.50  Arduino: 300.10"] * 1200
    lines += ["Sensor Readings: 1 2 3 4", "Sun_angle: 90", " Panel: 12.3  Motor:", "where?", "# run 201"]
    lines += [" Panel: 250.00  Motor:20.00  Tracking System: 0.50  Arduino: 300.10"] * 1200
    lines += [" Panel: 250.00  Motor:20.00  Tracking System: 0.50  Arduino: 300.10"] * 30      # a part minute
    recs, info = spr.load_serial_log("\n".join(lines))
    assert info["bad_lines"] == 1 and info["samples"] == 2430 and [r["n"] for r in recs] == [600, 600, 600, 600, 30]
    assert recs[0]["ard"] == pytest.approx(300.1) and recs[0]["sen"] == pytest.approx(0.5)
    assert recs[0]["use"] == pytest.approx(320.6)
    res = spr.analyse(recs, n_boot=50)
    assert res["hygiene"]["counts"]["low_n"] == 1 and res["gain"]["gross_gain"] == pytest.approx(1.5)
    assert res["simulated"] is False


# ------------------------------------------------------------------ the model
def test_pvgis_series_and_the_check_against_the_report():
    pv = spr.load_pvgis()
    ck = pv["check"]
    assert "pvgis_PVcalc_horizNS_vs_flat_guildford.json" in ck["series"]
    assert ck["fixed_kwh_yr"] == pytest.approx(4.651, abs=0.002) and ck["reproduces"]["fixed_kwh_yr"]
    assert ck["fixed_kwh_yr_from_E_y"] == pytest.approx(4.651, abs=0.001)
    assert ck["tracked_kwh_yr"] == pytest.approx(6.431, abs=0.002)
    assert ck["tracked_kwh_yr_from_E_d"] == pytest.approx(6.430, abs=0.002)
    assert ck["gain_pct"] == pytest.approx(38.3, abs=0.1)
    assert ck["dec_budget_wh_day"] == pytest.approx(5.4 * (21.18 - 14.11) / 31)
    assert ck["dec_budget_wh_day_from_E_d"] == pytest.approx(5.4 * 0.22)
    assert ck["smallest_budget_month"] == "Dec"
    # the report's 6.45 kWh, +38.7 % and 1.70 Wh/day are NOT reproduced: the script must say so, not force it
    assert not ck["reproduces"]["dec_budget_wh_day"] and not ck["reproduces"]["tracked_kwh_yr"]
    assert ck["all_reproduced"] is False


def test_pvgis_falls_back_to_the_embedded_copy(tmp_path):
    pv = spr.load_pvgis(str(tmp_path))
    assert "embedded" in pv["check"]["series"]
    assert pv["budget_wh_day"] == pytest.approx(spr.load_pvgis()["budget_wh_day"])


def test_monthly_net_arithmetic():
    pv = spr.load_pvgis()
    m = spr.monthly_net(pv, pv["budget_mw"][11])                 # exactly the December budget
    assert m["net_pct"][11] == pytest.approx(0.0, abs=1e-9) and "Dec" in m["gain_months"]
    assert len(spr.monthly_net(pv, 0.0)["gain_months"]) == 12
    m = spr.monthly_net(pv, 100.0)
    assert m["e_use_wh_day"] == pytest.approx(2.4)
    assert m["net_pct"][5] == pytest.approx(100 * (pv["track_wh_day"][5] - pv["fixed_wh_day"][5] - 2.4)
                                            / pv["fixed_wh_day"][5])
    assert m["loss_months"] == ["Jan", "Dec"]                    # budgets 76 and 51 mW; November is 102 mW
    assert m["year_net_pct"] == pytest.approx(100 * (6.431 - 4.651 - 0.876) / 4.651, abs=0.05)


def test_verdict_and_type_b():
    assert spr.verdict(50, 10, 71) == "below" and spr.verdict(90, 10, 71) == "above"
    assert spr.verdict(65, 10, 71) == "not resolved" and spr.verdict(None, 1, 71) is None
    # three channels, 2 mA at 5 V each, rectangular: sqrt(3) * 10 / sqrt(3) = 10 mW; scale term 1.225 % / sqrt(3)
    assert spr.type_b_mw(0.0, 5.0, 3) == pytest.approx(10.0)
    assert spr.type_b_mw(100.0, 5.0, 3, offset_ma=0.0) == pytest.approx(100 * math.sqrt(1.5) / 100 / math.sqrt(3))


def test_model_comparison_cases(demo):
    res, _, _ = demo
    m = res["model"]
    ratios = {s["id"]: s["measured_over_model"] for s in m["scenarios"]}
    assert ratios["a"] == pytest.approx(m["p_use_mw"] / 289.0) and ratios["d"] == pytest.approx(m["p_use_mw"] / 7.5)
    assert m["dec_budget_report"]["ratio"] == pytest.approx(m["p_use_mw"] / 71.0)
    cases = {c["key"]: c for c in m["cases"]}
    assert set(cases) == {"measured", "servo_only", "servo_plus_c", "servo_gated"}
    assert cases["servo_plus_c"]["p_use_mw"] == pytest.approx(m["servo_standby"]["mw"] + 12.0)
    assert cases["servo_gated"]["p_use_mw"] < cases["measured"]["p_use_mw"]
    c = cases["measured"]
    assert c["n_gain_months_band"][0] <= c["n_gain_months"] <= c["n_gain_months_band"][1]
    assert c["year_net_pct_band"][0] < c["year_net_pct"] < c["year_net_pct_band"][1]
    assert "Dec" in c["loss_months"]
    assert res["numbers"]["P_use_mW"] == m["p_use_mw"] and res["numbers"]["pvgis_reproduces_report"] is False


# ------------------------------------------------------------------ end to end: files, figures, labels
def test_demo_end_to_end(tmp_path, monkeypatch):
    titles = []
    real_save = spr._save

    def spy(fig, out_dir, name, problems):
        titles.append((name, fig.axes[0].get_title(loc="left")))
        return real_save(fig, out_dir, name, problems)
    monkeypatch.setattr(spr, "_save", spy)
    out = str(tmp_path / "out")
    assert spr.main(["--demo", "--out", out, "--bootstrap", "300"]) == 0
    res = json.load(open(os.path.join(out, "results.json")))
    assert res["simulated"] is True and res["figure_problems"] == []
    assert res["figures"] == ["fig_f1_power_vs_position", "fig_f2_puse_by_state", "fig_f3_monthly_net_gain"]
    assert len(titles) == 3 and all(t.startswith("SIMULATED") for _, t in titles)
    for name in res["figures"]:
        png = open(os.path.join(out, name + ".png"), "rb").read()
        width = int.from_bytes(png[16:20], "big")
        assert abs(width - 16.0 / 2.54 * 300) <= 1                              # 16 cm at 300 dpi
        svg = open(os.path.join(out, name + ".svg")).read()
        assert 'width="453.543307pt"' in svg                                    # 16 cm
    md = open(os.path.join(out, "results.md"), encoding="utf-8").read()
    assert md.splitlines()[0].startswith("# Single-panel results - SIMULATED DATA")
    caps = [line for line in md.splitlines() if line.startswith("**Figure F")]
    assert len(caps) == 3
    for cap in caps:
        assert cap.endswith("[AM]") and "Data source:" in cap and "SIMULATED" in cap
    for heading in ("## 1. Data hygiene", "## 2. Lamp stability", "## 3. Fixed against tracking", "## 3b. Short",
                    "## 4. Own use", "## 5. Measured against modelled", "## 6. Caveats", "## 7. Figures",
                    "## 8. Named numbers"):
        assert heading in md
    assert "Discrepancy, not forced" in md and "irradiance **squared**" in md and "lamp is not the sun" in md
    for key in ("gross_gain_pct", "gross_gain_boot_lo_pct", "paired_p", "lamp_drift_pct", "P_use_mW",
                "P_use_state_910_mW", "P_use_state_911_mW", "P_use_state_912_mW", "P_use_over_dec_budget_report",
                "isc_gain_pct", "moving_extra_mW", "connection_extra_mW",
                "net_year_pct_measured", "gain_months_measured", "servo_standby_mW", "pvgis_dec_budget_mW",
                "completeness_pct"):
        assert key in res["numbers"], key


def test_real_looking_input_is_not_marked_simulated(tmp_path):
    path = tmp_path / "lines.txt"
    path.write_text(session([(900, "F", [0, 400, 401]), (101, "F", [0, 100, 101]), (201, "T", [0, 200, 201]),
                             (910, "F", [0, 400, 400]), (900, "F", [0, 402, 401])]))
    out = str(tmp_path / "o")
    spr.main(["--lines", str(path), "--out", out, "--bootstrap", "100", "--initials", "AM, CO"])
    md = open(os.path.join(out, "results.md"), encoding="utf-8").read()
    assert "SIMULATED" not in md
    assert all(line.endswith("[AM, CO]") for line in md.splitlines() if line.startswith("**Figure F"))
    assert json.load(open(os.path.join(out, "results.json")))["simulated"] is False


def test_positions_and_states_can_be_changed(tmp_path):
    path = tmp_path / "lines.txt"
    path.write_text(session([(108, "F", [0, 100]), (208, "T", [0, 300]), (913, "F", [0, 5, 5])]))
    out = str(tmp_path / "o")
    spr.main(["--csv", str(path), "--out", out, "--bootstrap", "50", "--positions", "8=-75", "--states",
              "913=lamp off", "--no-figures"])
    res = json.load(open(os.path.join(out, "results.json")))
    assert res["gain"]["positions"][0]["angle_deg"] == -75.0
    assert any(s["label"] == "run 913: lamp off" and s["n"] == 2 for s in res["p_use_states"])


def test_empty_input_stops_with_a_message(tmp_path):
    path = tmp_path / "empty.txt"
    path.write_text("nothing here\n")
    with pytest.raises(SystemExit) as e:
        spr.main(["--lines", str(path), "--out", str(tmp_path / "o")])
    assert "No minute record" in str(e.value)


# ------------------------------------------------------------------ the final lab card (fw=ble3)
def test_run_ids_of_the_lab_card():
    assert spr.expected_mode(101) == "F" and spr.expected_mode(209) == "T" and spr.expected_mode(900) == "F"
    assert spr.expected_mode(910) == "F" and spr.expected_mode(911) == "F" and spr.expected_mode(912) == "T"
    assert spr.expected_mode(507) == "F" and spr.expected_mode(601) == "T" and spr.expected_mode(0) is None
    assert spr.POSITIONS_DEG == {1: -45.0, 2: -30.0, 3: -15.0, 4: 0.0, 5: 15.0, 6: 30.0, 7: 45.0, 8: -60.0, 9: 60.0}
    assert set(spr.STATE_RUNS) == {910, 911, 912}
    res = analyse_lines(session([(912, "F", [0, 400, 400]), (910, "T", [0, 400], )]))
    assert res["hygiene"]["counts"]["mode_mismatch"] == 3        # 912 must be tracking, 910 fixed


def test_state_runs_are_not_lamp_references_or_positions():
    text = session([(900, "F", [0, 400, 400]), (910, "F", [0, 300, 300]), (911, "F", [0, 300, 300]),
                    (912, "T", [0, 500, 500]), (101, "F", [0, 100, 100]), (201, "T", [0, 200, 200]),
                    (900, "F", [0, 400, 400])])
    res = analyse_lines(text)
    assert res["lamp"]["n_reference_runs"] == 2 and res["lamp"]["drift_pct"] == pytest.approx(0.0)
    assert res["gain"]["n_positions"] == 1 and res["gain"]["gross_gain"] == pytest.approx(1.0)


def test_two_reference_runs_with_nothing_between_are_split_by_the_time_gap():
    a = [m_line(s, 900, "F", v) for s, v in ((1, 0), (2, 400), (3, 400))]
    b = [m_line(s, 900, "F", v) for s, v in ((60, 0), (61, 420), (62, 420))]      # same id, 57 min later
    res = analyse_lines("\n".join(a + b))
    assert res["lamp"]["n_reference_runs"] == 2 and res["lamp"]["drift_pct"] == pytest.approx(5.0)
    assert res["hygiene"]["counts"]["trimmed"] == 2
    one = analyse_lines("\n".join(m_line(s, 900, "F", 400) for s in (1, 2, 4, 5)))  # one lost minute: one block
    assert one["lamp"]["n_reference_runs"] == 1 and one["lamp"]["drift_pct"] is None


def test_alternating_order_of_the_lab_card_pairs_by_position():
    text = session([(101, "F", [0, 100, 100]), (201, "T", [0, 300, 300]), (202, "T", [0, 300, 300]),
                    (102, "F", [0, 200, 200])])
    assert analyse_lines(text)["gain"]["gross_gain"] == pytest.approx(1.0)


def test_short_circuit_series_from_power_and_from_a_current_key():
    # shorted: P = I^2 R. Fixed 4 and 9 mW (currents 2 : 3), tracking 16 and 16 mW (4 : 4)
    text = session([(501, "F", [0, 4, 4]), (601, "T", [0, 16, 16]), (602, "T", [0, 16, 16]), (502, "F", [0, 9, 9]),
                    (101, "F", [0, 100, 100]), (201, "T", [0, 150, 150])])
    res = analyse_lines(text)
    sc = res["short_circuit"]
    assert sc["from_current_key"] is False and sc["gain"] == pytest.approx(8.0 / 5.0 - 1)
    assert sc["power_mw_min"] == 4.0 and sc["power_mw_max"] == 16.0 and sc["n_positions"] == 2
    assert res["gain"]["gross_gain"] == pytest.approx(0.5)       # the 15 ohm series is untouched by 5PP/6PP
    assert res["numbers"]["isc_gain_pct"] == pytest.approx(60.0)
    assert "sqrt(power)" in " ".join(res["notes"])
    lines = [m_line(1, 501, "F", 1.0, extra="ima=100.0"), m_line(2, 501, "F", 1.0, extra="ima=100.0"),
             m_line(3, 601, "T", 1.0, extra="ima=130.0"), m_line(4, 601, "T", 1.0, extra="ima=130.0")]
    sc = analyse_lines("\n".join(lines))["short_circuit"]
    assert sc["from_current_key"] is True and sc["gain"] == pytest.approx(0.30)
    assert analyse_lines(session([(101, "F", [0, 1]), (201, "T", [0, 2])]))["short_circuit"] is None


def test_simulated_short_circuit_sweep_recovers_the_light_gain():
    minutes, truth = sim.simulate(seed=3, isc=True)
    recs, _ = spr.load_m_lines("\n".join(sim.to_m_lines(minutes)))
    res = spr.analyse(recs, n_boot=300)
    # the line carries the power with one decimal (a few mW here), so allow for that rounding
    assert res["short_circuit"]["gain"] == pytest.approx(truth["isc_gain"], abs=0.01)
    assert abs(res["gain"]["gross_gain"] - truth["gain"]) < 0.005
    assert res["short_circuit"]["gain"] < 0.6 * res["gain"]["gross_gain"]     # light gain << power gain into 15 ohm


def test_page_csv_moved_and_mode_columns_at_the_end(demo):
    _, _, minutes = demo
    text = sim.to_page_csv(minutes)
    assert text.splitlines()[0].endswith("forwarded,p_sen_mw,mode,moved")      # ble/protocol.js CSV_HEADER, 3 Dec
    recs, _, _ = spr.load_csv(text)
    r912 = [r for r in recs if r["run"] == 912]
    assert r912 and all(r["mode"] == "T" and r["mov"] is True and r["sen"] is not None for r in r912)
