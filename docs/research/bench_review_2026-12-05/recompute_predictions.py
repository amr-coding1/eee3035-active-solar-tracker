#!/usr/bin/env python3
"""Independent recompute of the Group 8 bench-test predictions (review, 5 Dec 2026).

Usage: python3 -I recompute_predictions.py [path/to/EPS_Bench_Run_Sheets_v2.xlsx]

Model (from Bench_Test_Procedure Section 2):
  tan(rho)  = cos d sin h / (sin phi sin d + cos phi cos d cos h)   lamp angle, 0 = overhead
  sin(beta) = cos phi sin d - sin phi cos d cos h                   out-of-plane angle
  flat panel   : cos(rho)
  tracked panel: cos(rho - clamp(rho, +/-limit))
  weight w     : Meinel beam 1353*0.7^(AM^0.678), AM = Kasten-Young(altitude), times cos(beta)
  lamp gain      = sum(trk)/sum(fix) - 1
  clear-day gain = sum(w trk)/sum(w fix) - 1
"""
import math, sys

PHI = 51.24
CASES = {  # name: (declination deg, first solar hour, last solar hour)
    "A": (0.0, 6, 18),
    "C": (-23.44, 9, 15),
    "D": (+23.44, 4, 20),
}
r, d2 = math.radians, math.degrees


def geometry(decl, hour):
    h, d, p = r(15.0 * (hour - 12)), r(decl), r(PHI)
    den = math.sin(p) * math.sin(d) + math.cos(p) * math.cos(d) * math.cos(h)   # = sin(altitude)
    rho = d2(math.atan2(math.cos(d) * math.sin(h), den))
    beta = d2(math.asin(math.cos(p) * math.sin(d) - math.sin(p) * math.cos(d) * math.cos(h)))
    alt = d2(math.asin(max(-1.0, min(1.0, den))))
    return rho, beta, alt


def beam(alt):
    """Meinel clear-sky direct beam (W/m2) with Kasten-Young air mass; 0 at/below horizon."""
    if alt <= 0.05:
        return 0.0
    am = 1.0 / (math.sin(r(alt)) + 0.50572 * (alt + 6.07995) ** -1.6364)
    return 1353.0 * 0.7 ** (am ** 0.678)


def table(case, limit=60.0):
    decl, h0, h1 = CASES[case]
    rows = []
    for hr in range(h0, h1 + 1):
        rho, beta, alt = geometry(decl, hr)
        w = beam(alt) * math.cos(r(beta))
        fix = max(0.0, math.cos(r(rho)))
        theta = max(-limit, min(limit, rho))
        trk = max(0.0, math.cos(r(rho - theta)))
        rows.append(dict(hr=hr, rho=rho, beta=beta, alt=alt, w=w, fix=fix, trk=trk))
    wmax = max(x["w"] for x in rows)
    for x in rows:
        x["wn"] = x["w"] / wmax
    return rows


def gains(rows, wkey="wn"):
    lamp = sum(x["trk"] for x in rows) / sum(x["fix"] for x in rows) - 1
    clear = sum(x[wkey] * x["trk"] for x in rows) / sum(x[wkey] * x["fix"] for x in rows) - 1
    return lamp, clear


def main():
    print("=== First-principles predictions (phi = 51.24, limit +/-60) ===")
    res = {}
    for c in CASES:
        rows = table(c)
        res[c] = gains(rows)
        print(f"\nCase {c}: n = {len(rows)}  lamp gain = {res[c][0]*100:+.1f} %  clear-day gain = {res[c][1]*100:+.1f} %")
        print("  time   rho     beta    alt     w     fix    trk")
        for x in rows:
            print(f"  {x['hr']:02d}:00 {x['rho']:+7.1f} {x['beta']:+7.1f} {x['alt']:6.1f} {x['wn']:6.3f} {x['fix']:6.3f} {x['trk']:6.3f}")
    print("\n=== Sensitivity ===")
    for c in CASES:
        out = []
        for lim in (45, 60, 63, 90):
            l, g = gains(table(c, lim))
            out.append(f"+/-{lim}: lamp {l*100:+.0f} % clear {g*100:+.0f} %")
        print(f"Case {c}: " + " | ".join(out))
    # D with the daylight-only middle 13 positions (06:00-18:00), to trace the PDF's +49 %
    rows = [x for x in table("D") if 6 <= x["hr"] <= 18]
    print("D, 06:00-18:00 only: lamp %+.1f %% clear %+.1f %%" % tuple(100 * v for v in gains(rows)))
    rows = [x for x in table("D") if 5 <= x["hr"] <= 19]
    print("D, 05:00-19:00 only: lamp %+.1f %% clear %+.1f %%" % tuple(100 * v for v in gains(rows)))

    if len(sys.argv) > 1:
        import openpyxl
        wb = openpyxl.load_workbook(sys.argv[1])
        print("\n=== Compare with workbook", sys.argv[1], "===")
        for c in CASES:
            for k in range(1, 5):
                ws = wb[f"Pair {c}{k}"]
                rows = table(c)
                bad = []
                for i, x in enumerate(rows):
                    rr = 20 + i
                    vals = [ws.cell(rr, col).value for col in (3, 4, 5, 6)]
                    exp = [x["rho"], x["beta"], x["alt"], x["wn"]]
                    tol = [0.06, 0.06, 0.06, 0.0006]
                    for nm, v, e, t in zip("rho beta alt w".split(), vals, exp, tol):
                        if v is None or abs(v - e) > t:
                            bad.append(f"row {rr} {nm}: sheet {v} vs {e:.3f}")
                # predicted cells: search column N for the two constants
                consts = [(ws.cell(rw, 14).coordinate, ws.cell(rw, 14).value) for rw in range(20, ws.max_row + 1)
                          if isinstance(ws.cell(rw, 14).value, float)]
                # gains using the sheet's own (rounded) angles and weights
                rs = [dict(fix=max(0, math.cos(r(ws.cell(20 + i, 3).value))),
                           trk=math.cos(r(ws.cell(20 + i, 3).value - max(-60, min(60, ws.cell(20 + i, 3).value)))),
                           wn=ws.cell(20 + i, 6).value) for i in range(len(rows))]
                gl, gc = gains(rs)
                print(f"Pair {c}{k}: per-row mismatches {len(bad)}; predicted cells {consts}; "
                      f"from sheet's rounded rows: lamp {gl*100:+.2f} % clear {gc*100:+.2f} %; "
                      f"exact: lamp {res[c][0]*100:+.2f} % clear {res[c][1]*100:+.2f} %")
                for b in bad:
                    print("    ", b)


if __name__ == "__main__":
    main()
