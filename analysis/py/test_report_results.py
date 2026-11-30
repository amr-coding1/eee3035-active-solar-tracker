"""
pytest for report_results.py (Chapter 4 numbers) and lab_sim.py.

Expected values in the first tests are worked out by hand in the comments, not
by calling the code under test. Run:  python3 -m pytest -q analysis/py
"""
import json
import math
import os
import random
import struct
import subprocess
import sys
import urllib.request

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import ast_metrics as am  # noqa: E402
import lab_sim  # noqa: E402
import report_results as rr  # noqa: E402

WH = 1 / 60000            # Wh per one-minute sample of 1 mW
T0 = am.day_start_ms("2026-12-03") + 10 * 3600 * 1000      # 10:00 UTC
NO_NOISE_INA = dict(rr.INA, offset_ma=0.0, lsb_ma=0.0)


def entry(minute, run, panel, trk, fix, use, state="TRK", sun=10.0, ang=8.0, sim=False, v=5.0, seq=None):
    return {"t": T0 + minute * am.MIN_MS, "entry_id": minute + 1, "p_trk": trk, "p_fix": fix, "p_use": use,
            "ang_panel": ang, "ang_sun": sun, "temp": None, "v_supply": v, "seq": seq if seq is not None else minute,
            "state": state, "run": run, "panel": panel, "fault": 0, "sim": sim, "status": None}


def hand_set():
    """Calibration run 900 (A on the mount): 10 min of trk 105 / fix 100 -> k = 1.05 exactly.
    Tracking run 1 (A on the tracker): 10 min of trk 126, fix 100, use 10 mW."""
    es = [entry(m, 900, "A", 105.0, 100.0, 10.0) for m in range(10)]
    es += [entry(20 + m, 1, "A", 126.0, 100.0, 10.0) for m in range(10)]
    return es


# ------------------------------------------------------------- by hand

def test_hand_computed_energies_and_gains():
    res = rr.compute(hand_set(), ina=NO_NOISE_INA)
    run = res["runs"][0]
    # E_trk = 10 min x 126 mW = 1260 mW.min = 1260/60000 Wh = 0.021 Wh
    assert run["E_trk_Wh"] == pytest.approx(0.021)
    assert run["E_fix_Wh"] == pytest.approx(1000 * WH)
    assert run["E_use_Wh"] == pytest.approx(100 * WH)
    assert res["calibration"]["A"]["k_cal"] == pytest.approx(1.05)
    # G = (126/1.05)/100 - 1 = 0.20 ; F = 10/100 = 0.10 ; N = 0.10
    assert run["gross_pct"] == pytest.approx(20.0)
    assert run["net_pct"] == pytest.approx(10.0)
    # MAE: sun 10, panel 8 in every tracking minute -> 2 deg
    assert run["mae_deg"] == pytest.approx(2.0)
    # gross: k constant over both 5-min blocks -> u = 0 ; net: INA gain term only
    # per channel sqrt(0.5^2 + 0.5^2 + 1^2) % / sqrt(3) = sqrt(0.5) % ; use against fixed: x sqrt(2) = 1.0 %
    # u_net = F x 1 % = 0.001 = 0.1 pp ; Type B only -> nu_eff infinite, k = 1.96 -> U = 0.196 pp
    assert run["gross_u95"] == pytest.approx(0.0, abs=1e-12)
    assert run["net_u95"] == pytest.approx(0.196)
    # u = 0 for the gross gain: one decimal; U = 0.20 for the net gain: value to the same 2 decimals
    assert res["keys"]["gross_pct"] == "20.0" and res["keys"]["gross_u95"] == "n/a"
    assert (res["keys"]["net_pct"], res["keys"]["net_u95"]) == ("10.00", "0.20")


def test_hand_computed_offset_and_resolution_terms():
    res = rr.compute(hand_set())            # datasheet defaults: 2 mA offset, 0.1 mA LSB
    terms = {t["source"].split(" (")[0]: t for t in res["runs"][0]["budget"]["terms"]}
    off = terms["INA219 offset on P_use"]
    # sqrt(2) x 2 mA x 5 V / sqrt(3) = 8.1650 mW against P_fix = 100 mW -> 0.081650
    assert off["u_net"] == pytest.approx(math.sqrt(2) * 2 * 5 / math.sqrt(3) / 100)
    assert off["u_gross"] == 0.0
    pan = terms["INA219 offset on the panel channels, left after k_cal"]
    # S/E = sqrt(R/P) for a constant power: tracked channel sqrt(15/0.105) in calibration, sqrt(15/0.126) in the
    # run -> difference -1.04140 per A; fixed channel 100 mW in both -> 0. u = (1+G) x 2 mA/sqrt(3) x 1.04140
    assert pan["u_gross"] == pytest.approx(1.2 * 0.002 / math.sqrt(3) * (math.sqrt(15 / 0.105) - math.sqrt(15 / 0.126)))
    assert pan["u_net"] == pan["u_gross"]
    res_t = terms["resolution"]
    # 0.1 mA x 5 V / sqrt(12) = 0.14434 mW per minute; x sqrt(10 min) / (10 x 100 mW) = 4.5644e-4
    u1 = 0.1 * 5 / math.sqrt(12) * math.sqrt(10) / 1000
    assert res_t["u_gross"] == pytest.approx(math.sqrt(2) * u1)
    assert res_t["u_net"] == pytest.approx(math.sqrt(3) * u1)


def test_calibration_block_standard_error():
    # 20 min, blocks of 5 min with fix 100 and trk 100 / 102 / 104 / 106 -> ratios 1.00 1.02 1.04 1.06
    es = []
    for m in range(20):
        es.append(entry(m, 900, "A", [100.0, 102.0, 104.0, 106.0][m // 5], 100.0, 10.0))
    c = rr.calibration(es, block_min=5)["A"]
    # k = 5 x (100+102+104+106) / (20 x 100) = 2060/2000 = 1.03
    assert c["k_cal"] == pytest.approx(1.03)
    # stdev = sqrt((0.03^2 + 0.01^2 + 0.01^2 + 0.03^2)/3) = sqrt(0.002/3) = 0.025820 ; SE = /2 = 0.012910
    assert c["n_blocks"] == 4 and c["dof"] == 3
    assert c["u_rel"] == pytest.approx(math.sqrt(0.002 / 3) / 2 / 1.03)


def test_calibration_skips_dark_and_short_blocks():
    es = [entry(m, 900, "A", 103.0, 100.0, 10.0) for m in range(15)]
    es += [entry(15 + m, 900, "A", 1.0, 1.5, 10.0) for m in range(5)]      # lamp off: 1.5 % of the light
    es += [entry(20 + m, 900, "A", 103.0, 100.0, 10.0) for m in range(2)]  # 2-min tail block
    c = rr.calibration(es, block_min=5)["A"]
    assert c["n_blocks"] == 3                       # the dark block and the short tail are left out
    assert all(b["ratio"] == pytest.approx(1.03) for b in c["blocks"])


def test_no_calibration_falls_back_to_type_b():
    es = [entry(m, 1, "A", 126.0, 100.0, 10.0) for m in range(10)]
    res = rr.compute(es, ina=NO_NOISE_INA)
    run = res["runs"][0]
    assert run["k_cal"] == 1.0 and not run["calibrated"]
    # gross 26 % ; k term = 1.26 x 5 % / sqrt(3) = 0.036373 -> U = 1.96 x 3.6373 = 7.13 pp
    assert run["gross_pct"] == pytest.approx(26.0)
    assert run["gross_u95"] == pytest.approx(196 * 1.26 * 0.05 / math.sqrt(3))
    assert any("No calibration run" in n for n in res["notes"])


def test_decompose_panel_and_channel():
    sp = rr.decompose({"A": {"k_cal": 1.03 * 1.01}, "B": {"k_cal": 1.01 / 1.03}})
    assert sp["panel_ratio_A_over_B"] == pytest.approx(1.03)
    assert sp["channel_ratio"] == pytest.approx(1.01)


def test_load_model_reads_the_cases_and_the_monthly_budget():
    m = rr.load_model()
    assert m["a"]["mW"] == 299 and m["b"]["mW"] == 120
    assert m["monthly_budget_mW"]["Dec"] == 29 and m["monthly_budget_mW"]["Jun"] == 317


def test_t95_table():
    assert rr.t95(1) == pytest.approx(12.706)
    assert rr.t95(10) == pytest.approx(2.228)
    assert rr.t95(math.inf) == pytest.approx(1.96)
    assert 2.228 > rr.t95(11) > 2.179


def test_formatting_rules():
    assert rr.fmt_unc(13.4523, 0.4987) == ("13.45", "0.50")
    assert rr.fmt_unc(-60.67, 6.61) == ("\u221260.7", "6.6")
    assert rr.fmt_unc(-150.6, 12.3) == ("\u2212151", "12")
    # u is rounded first (review L1): 0.996 -> 1.0, 9.96 -> 10, 0.0996 -> 0.10, 123.4 -> 120; no "-0.0"
    assert rr.fmt_unc(5, 0.996) == ("5.0", "1.0")
    assert rr.fmt_unc(5, 9.96) == ("5", "10")
    assert rr.fmt_unc(5, 0.0996) == ("5.00", "0.10")
    assert rr.fmt_unc(1234.5, 123.4) == ("1230", "120")
    assert rr.fmt_unc(-0.04, 1.2) == ("0.0", "1.2")
    assert rr.fmt_unc(3.2, 0.095) == ("3.200", "0.095")
    assert rr.fmt_sig(0.021234) == "0.0212" and rr.fmt_sig(1.8349) == "1.83" and rr.fmt_sig(1234.5) == "1230"


# ------------------------------------------------- simulated session

@pytest.fixture(scope="module")
def session():
    ups, truth = lab_sim.simulate_session()
    entries = am.parse_feeds(lab_sim.to_feeds(ups))
    res = rr.compute(entries, truth["labels"], model=rr.load_model(), not_pooled={11})
    return entries, truth, res


def test_simulated_session_recovers_k_and_its_split(session):
    _, truth, res = session
    for p in ("A", "B"):
        c = res["calibration"][p]
        assert abs(c["k_cal"] - truth["k"][p]) <= 2 * c["k_cal"] * c["u_rel"]
    sp = res["calibration_split"]
    assert sp["panel_ratio_A_over_B"] == pytest.approx(truth["panel_ratio"], rel=0.003)
    assert sp["channel_ratio"] == pytest.approx(truth["channel_ratio"], rel=0.003)


def test_simulated_session_recovers_true_gains(session):
    _, truth, res = session
    for run in res["runs"]:
        if run["dark"]:
            continue
        true = 100 * truth["true_gain"][run["run"]]
        assert abs(run["gross_pct"] - true) <= run["gross_u95"] + 0.3, run["run"]
    pooled = [r["run"] for r in res["runs"] if r["pooled"]]
    n = {r["run"]: r["n_minutes"] for r in res["runs"]}
    true_pooled = sum(100 * truth["true_gain"][r] * n[r] for r in pooled) / sum(n[r] for r in pooled)
    assert abs(res["values"]["gross_pct"] - true_pooled) <= res["values"]["gross_u95"]


def test_simulated_session_consumption_and_d9(session):
    _, truth, res = session
    p = truth["p_use"]
    st = res["p_use_by_state"]
    on = p["base_wifi_on"] + p["upload_wifi_on"] / lab_sim.UPLOAD_EVERY_MIN        # 290 mW
    assert st["TRK"]["mean_mW"] == pytest.approx(on, rel=0.02)
    # lamp steps every 5 min and uploads every 5 min coincide, so a MOV minute may carry the upload too
    assert on + p["moving"] - 5 <= st["MOV"]["mean_mW"] <= on + p["moving"] + p["upload_wifi_on"] + 5
    off = res["p_use_by_run_state"][11]["TRK"]["mean_mW"]
    assert off == pytest.approx(p["base_wifi_off"] + p["upload_wifi_off"] / lab_sim.UPLOAD_EVERY_MIN, rel=0.03)
    assert st["IDL"]["mean_mW"] == pytest.approx(on, rel=0.03)        # run 12: lamp off, Wi-Fi on
    assert res["model"]["within_tolerance"]                           # about 297 / 299
    # power_budget.md section 5: only May (306), June (317) and July (322 mW) allow about 297 mW
    assert res["keys"]["breakeven_months"] == "May, June and July"
    assert float(res["keys"]["dec_budget_ratio"]) == pytest.approx(res["p_use_mean_mW"] / 29, abs=0.06)
    assert 0 < res["movement_share_pct"] < 10            # includes the upload minutes that coincide with moves
    by_run = {r["run"]: r for r in res["runs"]}
    assert not by_run[11]["pooled"] and not by_run[11]["dark"]
    assert by_run[12]["dark"] and not by_run[12]["pooled"]
    assert res["overall"]["n_runs"] == 3


def test_monte_carlo_agrees_with_the_analytic_budget(session):
    """Simulate the measurement chain (channel gains, calibration noise, offsets) and compare the
    spread of the errors in G and N with the analytic u_c without the repeatability term."""
    _, _, res = session
    o = res["overall"]
    cal = res["calibration"]
    ina = res["ina"]
    v = res["v_supply_mean_V"]
    e_trk_true = {p: 0.0 for p in o["k_by_panel"]}
    for r in res["runs"]:
        if r["pooled"]:
            e_trk_true[r["panel"]] += r["E_trk_Wh"] / r["k_cal"]      # in "fixed-channel units"
    e_fix, e_use, n = o["E_fix"], o["E_use"], o["n_minutes"]
    rnd = random.Random(7)

    def gain_err():
        return sum(rnd.uniform(-a, a) for a in (ina["i_pct"] / 100, ina["v_pct"] / 100, ina["shunt_pct"] / 100))

    dg, dn = [], []
    g_true = sum(e_trk_true.values()) / e_fix - 1
    f_true = e_use / e_fix
    for _ in range(40000):
        c_t, c_f, c_u = 1 + gain_err(), 1 + gain_err(), 1 + gain_err()
        k_meas = {p: (c_t / c_f) * (1 + rnd.gauss(0, cal[p]["u_rel"])) for p in e_trk_true}
        off = sum(rnd.uniform(-ina["offset_ma"], ina["offset_ma"]) for _ in range(ina["use_channels"])) * v
        e_trk_m = {p: e * c_t for p, e in e_trk_true.items()}
        e_fix_m = e_fix * c_f
        e_use_m = e_use * c_u + off * n * WH
        g = sum(e_trk_m[p] / k_meas[p] for p in e_trk_m) / e_fix_m - 1
        dg.append(g - g_true)
        dn.append(g - e_use_m / e_fix_m - (g_true - f_true))
    sd = lambda xs: math.sqrt(sum((x - sum(xs) / len(xs)) ** 2 for x in xs) / (len(xs) - 1))  # noqa: E731
    terms = [t for t in o["terms"] if not t["source"].startswith(
        ("repeatability", "resolution", "INA219 offset on the panel", "k_cal against light level"))]
    u_g = math.sqrt(sum(t["u_gross"] ** 2 for t in terms))
    u_n = math.sqrt(sum(t["u_net"] ** 2 for t in terms))
    assert sd(dg) == pytest.approx(u_g, rel=0.03)
    assert sd(dn) == pytest.approx(u_n, rel=0.03)


# ------------------------------------------------------------- fill

def test_fill_expands_the_run_row_and_fills_the_rest(session):
    _, _, res = session
    draft = ("Gains after k_cal = `[TBM:k_cal]`; gross `[TBM:gross_pct]` ± `[TBM:gross_u95]` %, net "
             "[TBM:net_pct] ± [TBM:net_u95] %. Unknown `[TBM:nonsense]`. Legend `[TBM:key]`.\n"
             "| Run | Minutes | E_trk | Gross |\n|---|---|---|---|\n"
             "| `[AM: run no., lamp positions]` | `[TBM:n_minutes]` | `[TBM:E_trk_Wh]` | "
             "`[TBM:gross_pct]` ± `[TBM:gross_u95]` |\n"
             "| All tracking runs | `[TBM:n_minutes]` | `[TBM:E_trk_Wh]` | `[TBM:gross_pct]` ± `[TBM:gross_u95]` |\n")
    out, filled, left = rr.fill_draft(draft, res)
    lines = out.splitlines()
    run_rows = [ln for ln in lines if ln.startswith("| Run ") and "panel" in ln]
    assert len(run_rows) == len(res["runs"])                      # one row per tracking run (pooled or not)
    assert run_rows[0].startswith("| Run 1 (panel A, A, 7 lamp positions) | 35 | %s |" % rr.fmt_sig(
        res["runs"][0]["E_trk_Wh"]))
    all_row = next(ln for ln in lines if ln.startswith("| All tracking runs"))
    assert "| %s |" % res["keys"]["n_minutes"] in all_row and res["keys"]["gross_pct"] in all_row
    assert "`" not in lines[0].replace("`[TBM:nonsense]`", "").replace("`[TBM:key]`", "")
    assert left == {"nonsense": 1, "key": 1}
    assert filled["gross_pct"] == 1 + len(res["runs"]) + 1


# -------------------------------------------------------- serial log

LOG = """\
10:01:02.123 -> [tx] time from NTP: 2026-12-03 10:01:02 +0000; logging starts now
10:06:21.500 -> [tx] uploaded 5 records (HTTP 202, 2310 ms); waiting 0
10:11:21.000 -> [tx] upload failed (no Wi-Fi, HTTP -1); retry in 1 min
10:12:30.000 -> [tx] uploaded 6 records (HTTP 202, 1890 ms); waiting 0
10:13:00.000 -> [tx] batch rejected (HTTP 400): retrying with 3 records
10:13:20.000 -> [tx] dropped record seq 17: rejected by ThingSpeak (HTTP 400)
CO's own line: setup
"""


def test_serial_log_counts_and_first_upload():
    s = rr.parse_serial_log(LOG)
    assert (s["uploads_ok"], s["records_uploaded"], s["uploads_failed"]) == (2, 11, 1)
    assert s["fail_reasons"] == {"no Wi-Fi": 1}
    assert (s["batches_rejected"], s["records_dropped"]) == (1, 1)
    assert s["first_upload_utc"] == "2026-12-03 10:06 UTC"        # GMT = UTC in December
    assert s["upload_ms_median"] == 2100


def test_serial_log_summer_time_and_no_timestamps():
    summer = LOG.replace("2026-12-03", "2026-07-01")
    assert rr.parse_serial_log(summer)["first_upload_utc"] == "2026-07-01 09:06 UTC"    # BST = UTC+1
    bare = "\n".join(ln.split("-> ", 1)[1] for ln in LOG.splitlines() if "-> " in ln)
    s = rr.parse_serial_log(bare)
    assert s["uploads_ok"] == 2 and s["first_upload_utc"] is None and not s["timestamps"]


# ------------------------------------------------- mock ThingSpeak

@pytest.fixture()
def mock_server():
    p = subprocess.Popen([sys.executable, os.path.join(REPO, "tools", "mock_thingspeak.py"), "--port", "0",
                          "--channel", "1001:WKEY1001:"], stdout=subprocess.PIPE, text=True)
    line = p.stdout.readline().strip()
    assert line.startswith("LISTENING "), line
    yield line.split(" ", 1)[1]
    p.terminate()
    p.wait(timeout=5)


def test_fetch_through_the_mock_gives_the_same_results(mock_server):
    ups, truth = lab_sim.simulate_session()
    sim_s = 1_800_000_000
    for i in range(0, len(ups), 200):                       # two bulk updates, 16 s apart (15 s rule)
        body = json.dumps({"write_api_key": "WKEY1001", "updates": ups[i:i + 200]}).encode()
        req = urllib.request.Request(mock_server + "/channels/1001/bulk_update.json", data=body,
                                     headers={"Content-Type": "application/json", "X-Sim-Time": str(sim_s)})
        with urllib.request.urlopen(req) as r:
            assert r.status == 202
        sim_s += 16
    since, until = rr.parse_utc("2026-12-03"), rr.parse_utc("2026-12-04")
    # cap 100 forces the window splitting: 370 records in one day
    feeds = rr.fetch_channel("1001", since, until, mock_server, cap=100, window_ms=am.DAY_MS)
    assert len(feeds) == len(ups)
    got = rr.compute(am.parse_feeds(feeds), truth["labels"], not_pooled={11})
    ref = rr.compute(am.parse_feeds(lab_sim.to_feeds(ups)), truth["labels"], not_pooled={11})
    assert got["keys"] == ref["keys"]


def test_private_channel_message(mock_server):
    p = subprocess.Popen([sys.executable, os.path.join(REPO, "tools", "mock_thingspeak.py"), "--port", "0",
                          "--channel", "1002:W:SECRETREAD"], stdout=subprocess.PIPE, text=True)
    try:
        url = p.stdout.readline().strip().split(" ", 1)[1]
        with pytest.raises(rr.ChannelError, match="TS_READ_KEY"):
            rr.fetch_window(url, "1002", rr.parse_utc("2026-12-03"), rr.parse_utc("2026-12-04"))
    finally:
        p.terminate()
        p.wait(timeout=5)


# --------------------------------------------------------------- CLI

def _png_dpi(path):
    with open(path, "rb") as fh:
        data = fh.read()
    i = data.index(b"pHYs")
    x, y, unit = struct.unpack(">IIB", data[i + 4:i + 13])
    return round(x * 0.0254), round(y * 0.0254), unit


def test_cli_demo_writes_everything(tmp_path):
    draft = tmp_path / "draft.md"
    draft.write_text("Net `[TBM:net_pct]` ± `[TBM:net_u95]` %.\n", encoding="utf-8")
    out = tmp_path / "out"
    assert rr.main(["--demo", "--out", str(out), "--deadband", "3", "--fill", str(draft)]) == 0   # 0 = no small text
    names = {p.name for p in out.iterdir()}
    for stem in ("fig_r1_gain_by_run", "fig_r2_puse_by_state", "fig_r3_timeseries_run1", "fig_r4_following_error",
                 "fig_r5_calibration"):
        assert {stem + ".png", stem + ".svg"} <= names
        assert _png_dpi(out / (stem + ".png")) == (300, 300, 1)
    data = json.loads((out / "results.json").read_text())
    assert data["simulated"] and set(rr.TBM_KEYS) - {"uploads_ok"} <= set(data["keys"])
    assert "SIMULATED" in (out / "results.md").read_text()
    filled = (out / "draft_FILLED.md").read_text()
    assert filled.startswith("> **SIMULATED") and "[TBM:" not in filled
    assert draft.read_text() == "Net `[TBM:net_pct]` ± `[TBM:net_u95]` %.\n"     # the draft itself is untouched


def test_cli_refuses_simulated_records_without_the_flag(tmp_path):
    ups, _ = lab_sim.simulate_session()
    path = tmp_path / "feeds.json"
    path.write_text(json.dumps({"feeds": lab_sim.to_feeds(ups)}))
    assert rr.main(["--json", str(path), "--out", str(tmp_path / "o"), "--no-figures"]) == 1
    assert rr.main(["--json", str(path), "--include-sim", "--out", str(tmp_path / "o"), "--no-figures"]) == 0


# ------------------------------------------- review of 30 Nov (H1-M6, lows)

def test_t_factor_sets_the_pooled_u(session):
    _, _, res = session
    for key in ("gross", "net"):
        b = res["overall"][key]
        assert b["U"] == pytest.approx(rr.t95(b["nu_eff"]) * b["u_c"])
        assert b["U2"] == pytest.approx(2 * b["u_c"])


def _session_entries(edit=None):
    ups, truth = lab_sim.simulate_session()
    es = am.parse_feeds(lab_sim.to_feeds(ups))
    return (edit(es) if edit else es), truth


def test_handling_minutes_are_flagged_and_trim_removes_them():
    """H1: four partly shaded handling minutes left in run 900 after the lamp sequence."""
    def add_handling(es):
        last = max(e["t"] for e in es if e["run"] == 900)
        extra = []
        for i in range(1, 5):
            e = dict(next(e for e in es if e["run"] == 900), t=last + i * am.MIN_MS, entry_id=10_000 + i,
                     seq=10_000 + i, p_trk=30.0, p_fix=300.0)
            extra.append(e)
        return es + extra
    es, truth = _session_entries(add_handling)
    res = rr.compute(es, truth["labels"], not_pooled={11})
    assert any("Handling minutes" in w for w in res["warnings"])
    assert abs(res["calibration"]["A"]["k_cal"] - truth["k"]["A"]) > 0.02          # k is pulled away
    first = min(e["t"] for e in es if e["run"] == 900)
    last = max(e["t"] for e in es if e["run"] == 900) - 4 * am.MIN_MS
    trims = rr.parse_trims(["900=%s-%s" % (rr.utc_text(first, "%H:%M"), rr.utc_text(last + am.MIN_MS, "%H:%M"))], es)
    res2 = rr.compute(rr.apply_trim(es, trims), truth["labels"], not_pooled={11}, trims=trims)
    c = res2["calibration"]["A"]
    assert abs(c["k_cal"] - truth["k"]["A"]) <= 2 * c["k_cal"] * c["u_rel"]
    assert not any("Handling minutes" in w for w in res2["warnings"])


def test_usb_minutes_with_low_p_use_are_flagged():
    def usb(es):
        run1 = sorted((e for e in es if e["run"] == 1), key=lambda e: e["t"])
        for e in run1[-3:]:
            e["p_use"] = 60.0
        return es
    es, truth = _session_entries(usb)
    res = rr.compute(es, truth["labels"], not_pooled={11})
    assert any(w.startswith("Run 1: 3 minute(s) with P_use under half") for w in res["warnings"])


def test_minutes_without_a_power_are_left_out_not_zero():
    """M1: three null P_trk minutes in run 1 must not drag its gain down."""
    def nulls(es):
        run1 = sorted((e for e in es if e["run"] == 1), key=lambda e: e["t"])
        for e in run1[10:13]:
            e["p_trk"] = None
        return es
    es, truth = _session_entries(nulls)
    res = rr.compute(es, truth["labels"], not_pooled={11})
    run1 = next(r for r in res["runs"] if r["run"] == 1)
    assert run1["n_missing_power"] == 3 and run1["n_minutes"] == 32 and run1["n_records"] == 35
    assert abs(run1["gross_pct"] - 100 * truth["true_gain"][1]) <= run1["gross_u95"] + 0.3
    assert any("Run 1: 3 minute(s) without one of the three powers" in n for n in res["notes"])


def test_measured_offsets_are_subtracted():
    """M2: +1 mA on both own-use channels reads 2 x 1 mA x V more; --zero use=2 takes it back out."""
    def offset(es):
        for e in es:
            e["p_use"] += 2.0 * e["v_supply"]
        return es
    es, truth = _session_entries(offset)
    ref = rr.compute(_session_entries()[0], truth["labels"], not_pooled={11})
    biased = rr.compute(es, truth["labels"], not_pooled={11})
    fixed = rr.compute(rr.apply_zero(es, rr.parse_zero("use=2"), rr.LOAD_OHM), truth["labels"], not_pooled={11})
    assert biased["values"]["net_pct"] < ref["values"]["net_pct"] - 2.0
    assert fixed["values"]["net_pct"] == pytest.approx(ref["values"]["net_pct"], abs=0.01)


def test_p_use_statistics_ignore_run_0():
    """M3: 60 handling minutes in run 0 at 120 mW (USB plugged in) must not move the consumption figures."""
    def handling(es):
        t0 = max(e["t"] for e in es)
        base = dict(es[-1])
        return es + [dict(base, t=t0 + (i + 1) * am.MIN_MS, entry_id=20_000 + i, seq=20_000 + i, run=0,
                          state="IDL", p_use=120.0) for i in range(60)]
    es, truth = _session_entries(handling)
    ref = rr.compute(_session_entries()[0], truth["labels"], model=rr.load_model(), not_pooled={11})
    res = rr.compute(es, truth["labels"], model=rr.load_model(), not_pooled={11})
    assert res["p_use_mean_mW"] == pytest.approx(ref["p_use_mean_mW"])
    assert res["keys"]["model_ratio"] == ref["keys"]["model_ratio"]


def test_forgotten_panel_letter_is_reported():
    """M4: `tx panel B` forgotten after the swap: runs 900 and 901 both say A."""
    def forget(es):
        for e in es:
            if e["panel"] == "B":
                e["panel"] = "A"
        return es
    es, truth = _session_entries(forget)
    res = rr.compute(es, truth["labels"], not_pooled={11})
    assert any("disagree" in w and "tx panel" in w for w in res["warnings"])


def test_k_cal_key_shows_only_what_the_gains_used():
    """M4: a calibration without a panel letter is not applied to panel A runs, and the key says so."""
    es = [entry(m, 900, None, 105.0, 100.0, 10.0) for m in range(10)]
    es += [entry(20 + m, 1, "A", 126.0, 100.0, 10.0) for m in range(10)]
    res = rr.compute(es, ina=NO_NOISE_INA)
    assert res["keys"]["k_cal"] == "1 (no calibration run)"
    assert any("no panel letter" in w for w in res["warnings"])


def test_light_level_slope_enters_the_budget():
    """M6: a calibration ratio that rises with the light shows up as a Type B term."""
    es = []
    for m in range(40):
        fix = 200.0 + 10 * (m // 5)                      # brighter block by block
        es.append(entry(m, 900, "A", fix * (1.0 + 0.0002 * fix), fix, 10.0))
    es += [entry(60 + m, 1, "A", 500.0, 380.0, 10.0) for m in range(20)]
    res = rr.compute(es, ina=NO_NOISE_INA)
    c = res["calibration"]["A"]
    assert c["slope_per_mW"] == pytest.approx(0.0002, rel=0.02)
    term = next(t for t in res["overall"]["terms"] if t["source"].startswith("k_cal against light level"))
    assert term["u_gross"] > 0


def test_dark_run_is_used_for_consumption_only():
    es = [entry(m, 900, "A", 105.0, 100.0, 10.0) for m in range(10)]
    es += [entry(20 + m, 1, "A", 126.0, 100.0, 300.0) for m in range(10)]
    es += [entry(40 + m, 12, "A", 2.0, 2.1, 290.0, state="IDL", sun=None) for m in range(10)]
    res = rr.compute(es, ina=NO_NOISE_INA)
    dark = next(r for r in res["runs"] if r["run"] == 12)
    assert dark["dark"] and not dark["pooled"] and dark["gross_pct"] is None
    assert res["overall"]["n_runs"] == 1
    assert res["p_use_by_state"]["IDL"]["n_minutes"] == 10
    assert any("Run 12 has the lamp off" in n for n in res["notes"])


def test_unknown_not_pooled_run_is_reported():
    res = rr.compute(hand_set(), ina=NO_NOISE_INA, not_pooled={77})
    assert any("no records: 77" in w for w in res["warnings"])


def test_fill_handles_code_spans_and_capital_run(session):
    _, _, res = session
    out, _, _ = rr.fill_draft("`x [TBM:gross_pct]` and `[TBM:net_pct]`\n"
                              "| `[AM: Run no.]` | `[TBM:n_minutes]` |\n", res)
    first, *rows = out.splitlines()
    assert first == "`x %s` and %s" % (res["keys"]["gross_pct"], res["keys"]["net_pct"])
    assert len(rows) == len(res["runs"]) and rows[0].startswith("| Run 1 (panel A")


def test_non_json_answer_is_a_channel_error(monkeypatch):
    class Fake:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b"<html>Service Unavailable</html>"
    monkeypatch.setattr(rr.urllib.request, "urlopen", lambda *a, **k: Fake())
    with pytest.raises(rr.ChannelError, match="not JSON"):
        rr.fetch_window("http://example.test", "1", 0, 60_000)


def test_serial_status_counters_and_dates(tmp_path):
    """H2 and L5: counters from `tx status`, the date from the file name, midnight rollover."""
    wed = tmp_path / "bench_2026-12-02.txt"
    wed.write_text(LOG.replace("2026-12-03", "2026-12-02"), encoding="utf-8")
    thu = tmp_path / "bench_2026-12-03.txt"
    thu.write_text("23:58:00.000 -> [tx] uploaded 4 records (HTTP 202, 2000 ms); waiting 0\n"
                   "00:03:00.000 -> [tx] uploaded 5 records (HTTP 202, 2000 ms); waiting 0\n"
                   "00:05:00.000 -> [tx] uploads since boot: 37 ok (180 records), 2 failed\n", encoding="utf-8")
    s = rr.parse_serial_logs([str(wed), str(thu)])
    assert s["first_upload_utc"] == "2026-12-02 10:06 UTC"                # the Wednesday upload, D6
    assert s["status"] == {"uploads_ok": 37, "records_ok": 180, "uploads_failed": 2,
                           "at_utc": "2026-12-04 00:05 UTC"}                # rolled over midnight
    assert s["uploads_ok"] == 4 and "tx status" in s["uploads_source"]
    one = rr.parse_serial_log(thu.read_text(), date_hint="2026-12-03")
    assert one["first_upload_utc"] == "2026-12-03 23:58 UTC"


def test_uploads_key_from_status_or_lower_bound(session):
    _, truth, _ = session
    es = am.parse_feeds(lab_sim.to_feeds(lab_sim.simulate_session()[0]))
    lines = rr.parse_serial_log(LOG)
    res = rr.compute(es, truth["labels"], serial=lines, not_pooled={11})
    assert res["keys"]["uploads_ok"] == "at least 2"
    lines["status"] = {"uploads_ok": 40, "records_ok": 370, "uploads_failed": 1, "at_utc": None}
    res = rr.compute(es, truth["labels"], serial=lines, not_pooled={11})
    assert res["keys"]["uploads_ok"] == "40"
    nolog = rr.compute(es, truth["labels"], not_pooled={11})
    assert nolog["keys"]["first_upload_utc"].endswith("(time stamp of the first stored record)")
