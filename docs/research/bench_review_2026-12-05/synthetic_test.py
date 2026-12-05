"""Fill a COPY of the v2 run sheets with synthetic cosine-model data, recalc in LibreOffice, read back.
Usage: python3 -I synthetic_test.py <v2.xlsx> <workdir>"""
import sys, math, subprocess, openpyxl, os, random
src, wd = sys.argv[1], sys.argv[2]
r = math.radians
wb = openpyxl.load_workbook(src)
random.seed(1)
BG, I0 = 0.5, 18.0
truth = {}
for c in "ACD":
    for k in range(1, 5):
        ws = wb[f"Pair {c}{k}"]
        drift = 1.03 if k % 2 else 0.97     # lamp brighter/dimmer in tracked run
        bias = random.gauss(0, 0.03)        # pair-to-pair multiplicative noise on tracked
        ws["B13"] = BG; ws["B17"] = 15
        row = 20
        while isinstance(ws.cell(row, 1).value, int):
            rho = ws.cell(row, 3).value
            th = max(-60, min(60, rho))
            ws.cell(row, 8).value = BG + I0 * max(0, math.cos(r(rho)))
            ws.cell(row, 13).value = BG + I0 * drift * math.cos(r(rho - th)) * (1 + bias if abs(rho) > 1 else 1)
            ws.cell(row, 11).value = th + 2
            ws.cell(row, 10).value = 3 + (row % 4)
            ws.cell(row, 14).value = 300 + row
            row += 1
        truth[f"{c}{k}"] = bias
# partial-fill test on B1: only first 5 fixed + tracked positions
ws = wb["Pair B1"]; ws["B13"] = BG
for row in range(20, 25):
    rho = ws.cell(row, 3).value; th = max(-60, min(60, rho))
    ws.cell(row, 8).value = BG + I0 * max(0, math.cos(r(rho)))
    ws.cell(row, 13).value = BG + I0 * math.cos(r(rho - th))
out = os.path.join(wd, "synth.xlsx"); wb.save(out)
subprocess.run(["soffice", "--headless", "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", os.path.join(wd, "calc"), out],
               check=True, capture_output=True, timeout=180)
wv = openpyxl.load_workbook(os.path.join(wd, "calc", "synth.xlsx"), data_only=True)
s = wv["Bench Run Summary"]
for rr in list(range(4, 21)) + list(range(23, 28)) + list(range(31, 36)):
    print([(round(v, 4) if isinstance(v, float) else v) for v in (s.cell(rr, cc).value for cc in range(1, 13))])
for n in ("Pair A1", "Pair C1", "Pair D1", "Pair B1"):
    w = wv[n]
    print(n, {c.coordinate: (round(c.value, 4) if isinstance(c.value, float) else c.value)
              for row in w.iter_rows(min_row=14, max_row=16, max_col=2, min_col=2) for c in row},
          {c.coordinate: (round(c.value, 4) if isinstance(c.value, float) else c.value)
           for row in w.iter_rows(min_row=w.max_row - 6) for c in row if c.value is not None and c.column in (8, 10, 12, 13, 14)})
print("true pair biases:", {k: round(v, 4) for k, v in truth.items()})
