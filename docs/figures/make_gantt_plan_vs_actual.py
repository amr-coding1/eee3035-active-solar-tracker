#!/usr/bin/env python3
"""Plan-vs-actual Gantt, EEE3035 Group 8 "Active Solar Tracker" (report Section 5.2).

AI-assisted DRAFT for AM / LA to check against the minutes. Format follows the
example Dr Stolojan posted on 20 Nov 2026: objectives as work packages (WP1-WP5),
numbered tasks, milestones (M), deliverables (D), dependencies, critical path.

Each task row has two bars:
  thin grey bar  = PLAN (baseline: the 19 Nov status/playbook plan; rows marked
                   in the report table "30 Nov" use the 30 Nov re-plan)
  coloured bar   = ACTUAL to TODAY (solid) and FORECAST after TODAY (hatched)

Sized for the report: 16 cm wide, every text item >= 10 pt at 100 % scale.
The axis shows 28 Oct - 13 Dec (the build/test/report window); bars that start
before or end after it carry an arrow and a date.

Run:  python3 make_gantt_v2.py
Out:  figures/gantt_plan_vs_actual.png (300 dpi) and .svg, next to this script.

To update after a lab: change TODAY and the act/forecast dates in TASKS.
FIXED dates (from the group chat, Notion and SurreyLearn): brief 3 Nov, dashboard
13 Nov, order 17 Nov, parts 19 Nov, criteria 23 Nov, build 25 Nov, shaking 27 Nov,
BLE link 1 Dec, single-panel decision 2 Dec, labs 26 Nov / 3 Dec / 10 Dec,
freeze 8 Dec, submission 11 Dec. Dates between them are ESTIMATES.
"""
from datetime import date, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

TODAY = date(2026, 12, 3)
START, END = date(2026, 10, 28), date(2026, 12, 14)
FS = 10          # minimum font size, pt
CM = 1 / 2.54

WP = {
    "WP1": ("WP1 Definition, energy model", "#257de0"),
    "WP2": ("WP2 Design and build", "#f47230"),
    "WP3": ("WP3 Bench tests", "#00a383"),
    "WP4": ("WP4 Data path, analysis", "#6a4ce2"),
    "WP5": ("WP5 Management, report", "#d6589a"),
}
INK, MUTED, GRID, PLAN = "#1f1f1f", "#5f5f5f", "#e4e4e4", "#8c8c8c"

# id, WP, label, plan (start, end) or None, actual segments [(start, end)],
# forecast (start, end) or None, critical?
TASKS = [
    ("T1.1", "WP1", "T1.1 Idea, design brief", ("2026-10-01", "2026-11-03"), [("2026-10-01", "2026-11-03")], None, True),
    ("T1.2", "WP1", "T1.2 Energy model (E0)", ("2026-11-05", "2026-11-19"), [("2026-11-05", "2026-12-02")], None, False),
    ("T1.3", "WP1", "T1.3 Model vs measured", ("2026-12-04", "2026-12-08"), [], ("2026-12-04", "2026-12-08"), False),
    ("T2.1", "WP2", "T2.1 BOM, order, delivery", ("2026-11-03", "2026-11-19"), [("2026-11-03", "2026-11-19")], None, True),
    ("T2.2", "WP2", "T2.2 Frame, mount, prints", ("2026-11-19", "2026-11-25"), [("2026-11-19", "2026-11-29")], None, False),
    ("T2.3", "WP2", "T2.3 Tracking firmware", ("2026-11-19", "2026-11-25"), [("2026-11-19", "2026-12-03")], ("2026-12-04", "2026-12-04"), True),
    ("T2.4", "WP2", "T2.4 Prototype assembly", ("2026-11-25", "2026-11-25"), [("2026-11-25", "2026-11-26")], None, True),
    ("T2.5", "WP2", "T2.5 Fix shaking (unplanned)", None, [("2026-11-27", "2026-12-03")], ("2026-12-04", "2026-12-04"), True),
    ("T2.6", "WP2", "T2.6 PCB v1 to v3", ("2026-11-26", "2026-12-10"), [("2026-11-26", "2026-12-03")], None, False),
    ("T3.1", "WP3", "T3.1 Test method, lamp rig", ("2026-11-23", "2026-11-26"), [("2026-11-26", "2026-12-03")], None, False),
    ("T3.2", "WP3", "T3.2 Power by state (E2)", ("2026-11-25", "2026-11-26"), [], ("2026-12-03", "2026-12-04"), True),
    ("T3.3", "WP3", "T3.3 Tracked vs fixed (E5)", ("2026-11-26", "2026-12-03"), [], ("2026-12-03", "2026-12-08"), True),
    ("T3.4", "WP3", "T3.4 Data path test (E6)", ("2026-11-26", "2026-12-03"), [], ("2026-12-03", "2026-12-08"), False),
    ("T4.1", "WP4", "T4.1 Data host, dashboard", ("2026-11-05", "2026-11-13"), [("2026-11-05", "2026-11-13")], None, False),
    ("T4.2", "WP4", "T4.2 Data link (Wi-Fi, BLE)", ("2026-11-19", "2026-11-25"), [("2026-11-19", "2026-12-01")], ("2026-12-03", "2026-12-04"), False),
    ("T4.3", "WP4", "T4.3 Results and net gain", ("2026-12-07", "2026-12-08"), [("2026-11-30", "2026-11-30")], ("2026-12-04", "2026-12-08"), True),
    ("T5.1", "WP5", "T5.1 Minutes, risk, Gantt", ("2026-10-01", "2027-01-25"), [("2026-10-01", "2026-12-03")], ("2026-12-04", "2027-01-25"), False),
    ("T5.2", "WP5", "T5.2 Report drafting", ("2026-11-23", "2026-12-04"), [("2026-11-26", "2026-12-03")], ("2026-12-04", "2026-12-08"), False),
    ("T5.3", "WP5", "T5.3 Review, edit, submit", ("2026-12-05", "2026-12-11"), [], ("2026-12-05", "2026-12-11"), True),
]

# ref, kind, task row, actual/forecast date, planned date (None = same), label side, done?
MARKS = [
    ("D1", "D", "T1.1", "2026-11-03", None, "R", True),
    ("D2", "D", "T4.1", "2026-11-13", None, "R", True),
    ("M2", "M", "T2.1", "2026-11-19", None, "R", True),
    ("D3", "D", "T1.2", "2026-11-19", None, "A", True),
    ("M3", "M", "T2.4", "2026-11-25", None, "R", True),
    ("M4", "M", "T4.2", "2026-12-01", "2026-11-25", "A", True),
    ("M5", "M", "T3.2", "2026-12-03", "2026-11-26", "R", False),
    ("M6", "M", "T2.6", "2026-12-03", None, "A", False),
    ("M7", "M", "T4.3", "2026-12-08", None, "R", False),
    ("D4", "D", "T5.3", "2026-12-11", None, "R", False),
]

# finish-to-start dependencies (from, to)
DEPS = [
    ("T1.1", "T2.1"), ("T2.1", "T2.3"), ("T2.4", "T2.5"), ("T2.5", "T3.2"),
    ("T3.3", "T4.3"), ("T4.3", "T5.3"), ("T4.2", "T3.4"), ("T2.1", "T2.2"),
]

EARLY_PARTIAL = {"T4.3"}   # tasks whose early bar is preparatory work, not the dependent start
LABS = ["2026-11-26", "2026-12-03", "2026-12-10"]
# numbered change events shown in the strip above the chart (see change log in the report)
CHANGES = [("C1", "2026-11-19"), ("C2", "2026-11-23"), ("C3", "2026-11-27"),
           ("C4", "2026-12-01"), ("C5", "2026-12-02")]


def d(s):
    return date.fromisoformat(s)


def lighten(hex_colour, f=0.6):
    r, g, b = (int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(int(c + (255 - c) * f) for c in (r, g, b))


def clip(s, e):
    """Clip an inclusive [s, e] span to the axis; return (s, e_exclusive, cut_left, cut_right)."""
    e1 = e + timedelta(days=1)
    return max(s, START), min(e1, END), s < START, e1 > END


def main():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": FS,
                         "svg.fonttype": "none", "hatch.linewidth": 0.6})
    rows, ypos, y = [], {}, 0.0
    for wp in WP:
        rows.append(("wp", wp, y)); y += 0.9
        for t in TASKS:
            if t[1] == wp:
                rows.append(("task", t, y)); ypos[t[0]] = y; y += 1
        y += 0.15
    n = y
    info = {t[0]: t for t in TASKS}

    fig, ax = plt.subplots(figsize=(16 * CM, 21.5 * CM))
    ax.set_xlim(START, END); ax.set_ylim(n - 0.3, -3.1)
    hp, ha = 0.16, 0.38            # bar heights: plan, actual
    op, oa = -0.27, 0.10           # y offsets: plan above, actual below

    wk = START
    while wk <= END:
        ax.axvline(wk, color=GRID, lw=0.7, zorder=0); wk += timedelta(days=7)
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    def week_label(x, pos):
        dt = mdates.num2date(x).date()
        return dt.strftime("%-d %b") if dt.day <= 7 else dt.strftime("%-d")
    ax.xaxis.set_major_formatter(week_label)
    ax.tick_params(axis="x", labelsize=FS, length=3, colors=INK)
    ax.xaxis.tick_top()

    for s in LABS:
        ax.axvline(d(s) + timedelta(hours=12), color=MUTED, lw=0.9, ls=(0, (2, 2)), zorder=1)
        ax.text(d(s) + timedelta(hours=12), -0.75, "lab", ha="center", va="center", fontsize=FS,
                color=MUTED, bbox=dict(fc="white", ec="none", pad=0.6))
    ax.axvline(TODAY + timedelta(hours=12), color=INK, lw=1.5, zorder=2)
    ax.text(TODAY + timedelta(hours=18), -2.75, TODAY.strftime("%-d %b: actual | forecast"), ha="center",
            va="center", fontsize=FS, color=INK, bbox=dict(fc="white", ec="none", pad=0.6))
    for i, (ref, s) in enumerate(CHANGES):
        yy = -1.45
        x = d(s) + timedelta(hours=12)
        ax.plot(x, yy, marker="v", ms=7, mfc=INK, mec=INK, ls="none", zorder=5)
        # C4 and C5 are one day apart: C5 is labelled to the right; the others above
        off, ha_ = {"C5": ((6, 0), "left")}.get(ref, ((0, 9), "center"))
        ax.annotate(ref, xy=(x, yy), xytext=off, textcoords="offset points", ha=ha_, va="center",
                    fontsize=FS, color=INK, bbox=dict(fc="white", ec="none", pad=0.3))

    yticks, ylabels, crit_rows = [], [], []
    for kind, item, yy in rows:
        if kind == "wp":
            name, col = WP[item]
            ax.axhspan(yy - 0.40, yy + 0.40, color=lighten(col, 0.80), zorder=0)
            yticks.append(yy); ylabels.append(name); crit_rows.append("wp")
            continue
        tid, wp, label, plan, acts, fc, crit = item
        col = WP[wp][1]
        if plan:
            s, e, cl, cr = clip(d(plan[0]), d(plan[1]))
            ax.barh(yy + op, (e - s).days, left=s, height=hp, color=PLAN, zorder=3, linewidth=0)
        edge = dict(edgecolor=INK, linewidth=1.6) if crit else dict(edgecolor="white", linewidth=0.6)
        for a in acts:
            s, e, cl, cr = clip(d(a[0]), d(a[1]))
            ax.barh(yy + oa, (e - s).days, left=s, height=ha, color=col, zorder=3, **edge)
            if cl and (e - s).days > 10:
                ax.text(START + timedelta(hours=10), yy + oa, "◄ 1 Oct", ha="left", va="center",
                        fontsize=FS, color="white", zorder=6, fontweight="bold")
        if fc:
            s, e, cl, cr = clip(d(fc[0]), d(fc[1]))
            ax.barh(yy + oa, (e - s).days, left=s, height=ha, color=lighten(col, 0.62),
                    hatch="////", zorder=3, **edge)
            if cr:
                ax.text(END - timedelta(hours=10), yy + oa, "25 Jan ►", ha="right", va="center",
                        fontsize=FS, color=INK, zorder=6, fontweight="bold",
                        bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.9))
        yticks.append(yy); ylabels.append(label); crit_rows.append(crit)

    def span(tid):
        t = info[tid]
        ends = [d(a[1]) for a in t[4]] + ([d(t[5][1])] if t[5] else [])
        # a successor starts at its forecast part if it has one (early partial work is not the start)
        starts = [d(t[5][0])] if (t[5] and (tid in EARLY_PARTIAL or not t[4])) else [d(a[0]) for a in t[4]]
        return max(min(starts), START), min(max(ends) + timedelta(days=1), END)

    for a, b in DEPS:
        ea, sb = span(a)[1], span(b)[0]
        crit = info[a][6] and info[b][6]
        ya, yb = ypos[a] + oa, ypos[b] + oa
        ytip = yb - ha / 2 if yb > ya else yb + ha / 2
        ax.annotate("", xy=(mdates.date2num(sb) + 0.35, ytip), xytext=(mdates.date2num(ea), ya),
                    arrowprops=dict(arrowstyle="-|>", mutation_scale=8,
                                    color=INK if crit else MUTED, lw=1.4 if crit else 0.9,
                                    connectionstyle="angle,angleA=0,angleB=90,rad=2",
                                    shrinkA=0, shrinkB=0), zorder=4)

    for ref, kind, row, s, planned, side, done in MARKS:
        yy = ypos[row] + oa
        x = d(s) + timedelta(hours=12)
        if planned:   # hollow grey marker at the planned date, joined to the actual one
            xp = d(planned) + timedelta(hours=12)
            ax.plot([xp, x], [ypos[row] + op, ypos[row] + op], color=PLAN, lw=1.0, ls=":", zorder=4)
            ax.plot(xp, ypos[row] + op, marker="D", ms=6, mfc="white", mec=PLAN, mew=1.3, zorder=6, ls="none")
        ax.plot(x, yy, marker="D" if kind == "M" else "*", ms=8 if kind == "M" else 14,
                mfc=("#ffd23f" if kind == "D" else INK) if done else "white",
                mec=INK, mew=1.3, zorder=7, ls="none")
        off = {"R": (8, 0), "L": (-8, 0), "A": (0, 10)}[side]
        ax.annotate(ref, xy=(x, yy), xytext=off, textcoords="offset points", va="center",
                    ha={"R": "left", "L": "right", "A": "center"}[side], fontsize=FS, color=INK,
                    fontweight="bold", zorder=8, bbox=dict(fc="white", ec="none", pad=0.3, alpha=0.9))

    ax.set_yticks(yticks); ax.set_yticklabels(ylabels, fontsize=FS, color=INK)
    for lab, c in zip(ax.get_yticklabels(), crit_rows):
        if c == "wp":
            lab.set_fontweight("bold")
    ax.tick_params(axis="y", length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)

    legend = [
        Patch(fc=PLAN, ec="none", label="plan (baseline)"),
        Patch(fc="#3a3a3a", ec="white", label="actual (WP colour)"),
        Patch(fc="#d9d9d9", ec="white", hatch="////", label="forecast"),
        Patch(fc="white", ec=INK, lw=1.6, label="critical path"),
        Line2D([], [], marker="D", ls="none", mfc=INK, mec=INK, ms=7, label="milestone met"),
        Line2D([], [], marker="D", ls="none", mfc="white", mec=INK, mew=1.3, ms=7, label="milestone due"),
        Line2D([], [], marker="D", ls="none", mfc="white", mec=PLAN, mew=1.3, ms=6, label="planned date"),
        Line2D([], [], marker="*", ls="none", mfc="#ffd23f", mec=INK, mew=1.1, ms=13, label="deliverable"),
        Line2D([], [], marker="v", ls="none", mfc=INK, mec=INK, ms=7, label="change C1 to C5"),
        Line2D([], [], color=INK, lw=1.4, label="dependency"),
    ]
    fig.legend(handles=legend, loc="lower center", bbox_to_anchor=(0.5, 0.005), ncol=3,
               frameon=False, fontsize=FS, handlelength=1.6, columnspacing=1.2, labelspacing=0.35)
    fig.subplots_adjust(left=0.395, right=0.955, top=0.955, bottom=0.115)

    out = Path(__file__).resolve().parent / "figures"
    out.mkdir(exist_ok=True)
    fig.savefig(out / "gantt_plan_vs_actual.png", dpi=300)
    fig.savefig(out / "gantt_plan_vs_actual.svg")
    small = [t.get_text() for t in fig.findobj(matplotlib.text.Text)
             if t.get_text().strip() and t.get_visible() and t.get_fontsize() < 10]
    w, h = fig.get_size_inches()
    print(f"wrote {out}/gantt_plan_vs_actual.png and .svg; {w*2.54:.1f} x {h*2.54:.1f} cm; "
          f"text under 10 pt: {small or 'none'}")


if __name__ == "__main__":
    main()
