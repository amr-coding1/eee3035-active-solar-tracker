"""Figure 4.x for report section 4.5 (Energy Gained vs Energy Cost) [AM].

Monthly break-even own use P_use (mW) = extra energy from tracking (Wh/day) / 24 h,
against three own-use cases. Model figure: nothing here is a bench measurement.

Sources (repository eee3035-active-solar-tracker, read only):
  * docs/energy/pvgis_PVcalc_horizNS_vs_flat_guildford.json, E_m (PVGIS 5.3 PVcalc,
    Guildford, 1 kWp, 14 % loss): fixed flat panel and horizontal north-south axis
    tracker. Scaled to the 5.4 W panel, divided by the days of the month. Same method
    as analysis/py/single_panel_results.py (section 5.1 / 5.3 of its results.md).
  * Report section 3.1 (LA): December extra energy 1.66 Wh/day = 69 mW; year
    6.45 - 4.65 = 1.80 kWh, i.e. 4.93 Wh/day = 205 mW.
  * Own-use cases: (a) 4.92 Wh/day = 205 mW (docs/team/BENCH_METHOD_REVIEW_5DEC.md C3);
    (b) 2.64 Wh/day = 110 mW (report Table 3.1 row (b)); (c) 0.49 Wh/day = 20 mW
    (docs/energy/power_budget.md scenario (c)).

Run: python3 fig_4_5_energy_balance.py [path to the repository]
Writes fig_4_5_energy_balance.png (16 cm wide, 300 dpi) and fig_4_5_numbers.json
next to this script.
"""
import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = pathlib.Path(__file__).resolve().parent
REPO = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/home/claude/eee3035-active-solar-tracker")
PANEL_WP = 5.4
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

# Embedded copy of the PVGIS series (kWh/kWp per month), checked against the repository file when present.
FIXED_EM = [18.3, 31.75, 65.58, 102.08, 121.51, 129.26, 128.46, 105.07, 77.25, 44.94, 22.92, 14.11]
TRACK_EM = [28.72, 48.18, 94.76, 142.78, 161.33, 167.47, 169.32, 142.7, 110.97, 67.0, 36.56, 21.18]
FIXED_ED_DEC, TRACK_ED_DEC = 0.46, 0.68          # 2-decimal daily values (kWh/kWp/day), December
src = REPO / "docs" / "energy" / "pvgis_PVcalc_horizNS_vs_flat_guildford.json"
if src.exists():
    d = json.load(open(src))
    assert d["fixed_flat"]["E_m_kWh_per_kWp_month"] == FIXED_EM, "fixed series differs from the repository"
    assert d["track_horiz_NS"]["E_m_kWh_per_kWp_month"] == TRACK_EM, "tracked series differs from the repository"
    assert d["fixed_flat"]["E_d_kWh_per_kWp_day"][11] == FIXED_ED_DEC
    assert d["track_horiz_NS"]["E_d_kWh_per_kWp_day"][11] == TRACK_ED_DEC

# Report section 3.1 (LA), quoted
S31_DEC_WH_DAY = 1.66
S31_FIXED_KWH_YR, S31_TRACKED_KWH_YR = 4.65, 6.45

# Own-use cases: label, Wh/day
CASES = [
    ("a", "(a) as built, servo powered", 4.92),      # 205 mW x 24 h; review C3 gives "about 4.9 Wh/day (about 205 mW)"
    ("b", "(b) servo gated between moves", 2.64),
    ("c", "(c) low-power design, light sleep", 0.49),
]

fixed = [PANEL_WP * f / n for f, n in zip(FIXED_EM, DAYS)]          # Wh/day
track = [PANEL_WP * t / n for t, n in zip(TRACK_EM, DAYS)]
extra = [t - f for t, f in zip(track, fixed)]                        # Wh/day
budget = [1000 * e / 24 for e in extra]                              # mW
year_extra_pvgis = sum(e * n for e, n in zip(extra, DAYS)) / 365     # Wh/day
year_extra_s31 = 1000 * (S31_TRACKED_KWH_YR - S31_FIXED_KWH_YR) / 365
dec_ed = PANEL_WP * (TRACK_ED_DEC - FIXED_ED_DEC)                    # Wh/day from the 2-decimal table

numbers = {
    "months": MONTHS,
    "fixed_wh_day": fixed, "tracked_wh_day": track, "extra_wh_day": extra, "break_even_mw": budget,
    "year_pvgis": {"fixed_kwh": PANEL_WP * sum(FIXED_EM) / 1000, "tracked_kwh": PANEL_WP * sum(TRACK_EM) / 1000,
                   "extra_wh_day": year_extra_pvgis, "break_even_mw": 1000 * year_extra_pvgis / 24},
    "year_s31": {"extra_kwh": S31_TRACKED_KWH_YR - S31_FIXED_KWH_YR, "extra_wh_day": year_extra_s31,
                 "break_even_mw": 1000 * year_extra_s31 / 24},
    "dec_s31": {"extra_wh_day": S31_DEC_WH_DAY, "break_even_mw": 1000 * S31_DEC_WH_DAY / 24},
    "dec_pvgis_E_d": {"extra_wh_day": dec_ed, "break_even_mw": 1000 * dec_ed / 24},
    "cases": {},
}
for key, lab, wh in CASES:
    mw = 1000 * wh / 24
    numbers["cases"][key] = {
        "label": lab, "wh_day": wh, "mw": mw,
        "net_wh_day_by_month": [e - wh for e in extra],
        "loss_months": [m for m, e in zip(MONTHS, extra) if e < wh],
        "net_dec_s31_wh_day": S31_DEC_WH_DAY - wh,
        "net_year_s31_wh_day": year_extra_s31 - wh,
        "net_year_s31_pct_of_fixed": 100 * (year_extra_s31 - wh) * 365 / 1000 / S31_FIXED_KWH_YR,
        "net_year_pvgis_wh_day": year_extra_pvgis - wh,
    }
json.dump(numbers, open(HERE / "fig_4_5_numbers.json", "w"), indent=1)

# ---------------------------------------------------------------- figure
CM = 1 / 2.54
plt.rcParams.update({"font.size": 10, "axes.labelsize": 10, "xtick.labelsize": 10, "ytick.labelsize": 10,
                     "legend.fontsize": 10, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(16 * CM, 10.5 * CM))
x = list(range(12))
ax.bar(x, budget, width=0.72, color="#BBBBBB", edgecolor="#333333", linewidth=0.8, zorder=2,
       label="Break-even own use, PVGIS series (extra Wh/day ÷ 24 h)")
# December from section 3.1: a marker beside the PVGIS bar
ax.plot([11], [1000 * S31_DEC_WH_DAY / 24], marker="D", markersize=8, color="#000000", linestyle="none", zorder=5,
        label="December break-even of Section 3.1 (69 mW)")
styles = {"a": ("#D55E00", "-"), "b": ("#0072B2", "--"), "c": ("#009E73", "-.")}      # Okabe-Ito
for key, lab, wh in CASES:
    col, ls = styles[key]
    mw = 1000 * wh / 24
    ax.axhline(mw, color=col, linestyle=ls, linewidth=2.2, zorder=4, label=f"{lab}: {mw:.0f} mW")
ax.set_xticks(x)
ax.set_xticklabels(MONTHS)
ax.set_xlim(-0.6, 11.6)
ax.set_ylim(0, 340)
ax.set_ylabel("Average power (mW)")
ax.set_xlabel("Month (model, 5.4 W panel, Guildford)")
ax.grid(axis="y", color="0.85", zorder=0)
ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
h, l = ax.get_legend_handles_labels()
order = [l.index(x) for x in l if x.startswith("Break-even")] + [l.index(x) for x in l if x.startswith("December")] \
    + [l.index(x) for x in l if x.startswith("(")]
ax.legend([h[i] for i in order], [l[i] for i in order], loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=1,
          frameon=False, handlelength=3.2)
fig.subplots_adjust(left=0.11, right=0.985, top=0.975, bottom=0.475)
out = HERE / "fig_4_5_energy_balance.png"
fig.savefig(out, dpi=300)
print("wrote", out, "size in:", fig.get_size_inches())
for m, e, b in zip(MONTHS, extra, budget):
    print(f"{m}: fixed {fixed[MONTHS.index(m)]:.2f} tracked {track[MONTHS.index(m)]:.2f} extra {e:.2f} Wh/day, break-even {b:.0f} mW; "
          + "; ".join(f"net({k}) {e - wh:+.2f}" for k, _, wh in CASES))
print(json.dumps({k: v for k, v in numbers.items() if k.startswith(("year", "dec"))}, indent=1))
for k, v in numbers["cases"].items():
    print(k, round(v["mw"], 1), "mW; loss months", v["loss_months"], "; Dec s3.1 net %+.2f; year s3.1 net %+.2f Wh/day = %+.1f %% of fixed; year PVGIS net %+.2f"
          % (v["net_dec_s31_wh_day"], v["net_year_s31_wh_day"], v["net_year_s31_pct_of_fixed"], v["net_year_pvgis_wh_day"]))
