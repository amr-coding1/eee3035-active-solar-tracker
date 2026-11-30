#!/usr/bin/env python3
"""Gantt chart with work packages, tasks, milestones, deliverables, dependencies
and the critical path - EEE3035 Group 8 "Active Solar Tracker".

DRAFT for LA (Gantt owner) to adapt. Format follows the example Dr Stolojan
posted on 20 Nov 2026: objectives as work packages (WP1-WP5), each split into
tasks; milestones (M) and deliverables (D) marked; dependency arrows.

Run:  python3 docs/figures/make_gantt.py
Out:  docs/figures/gantt_wp_milestones.png (300 dpi) and .svg

To adapt: edit TASKS, MARKS and DEPS below. Dates are ISO strings.
  - "FIXED" events (group formed, idea chosen, brief, BOM, order, delivery, build,
    criteria, labs, report, presentation) are from the minutes / group chat.
  - Task start and end dates BETWEEN those events are estimates: correct them
    against the Notion minutes before the figure goes in the report.
  - TODAY splits "actual" (solid) from "planned" (hatched).
"""
from datetime import date, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

TODAY = date(2026, 11, 30)
START, END = date(2026, 9, 28), date(2027, 2, 14)

# Work-package colours (colour-blind-safe categorical set; red is kept free).
WP = {
    "WP1": ("WP1  Definition and energy model (E0)", "#257de0"),
    "WP2": ("WP2  Design and build", "#f47230"),
    "WP3": ("WP3  Bench tests (E1-E6)", "#00b894"),
    "WP4": ("WP4  Data path and analysis", "#6a4ce2"),
    "WP5": ("WP5  Project management, report and demo", "#ee7fac"),
}
INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e4e4e4"

# id, WP, label (with owners), start, end, on critical path?
TASKS = [
    ("T1.1", "WP1", "T1.1 Team formed, idea selected (all)", "2026-10-01", "2026-10-13", True),
    ("T1.2", "WP1", "T1.2 Requirements, MoSCoW, design brief (all)", "2026-10-13", "2026-11-03", True),
    ("T1.3", "WP1", "T1.3 PVGIS energy and break-even model, E0 (AM)", "2026-11-05", "2026-11-19", False),
    ("T1.4", "WP1", "T1.4 Model compared with measurement (AM, CO)", "2026-12-04", "2026-12-08", False),
    ("T2.1", "WP2", "T2.1 Component selection and BOM (AA, LA)", "2026-11-03", "2026-11-16", True),
    ("T2.2", "WP2", "T2.2 Order and delivery (AA; technician)", "2026-11-17", "2026-11-19", True),
    ("T2.3", "WP2", "T2.3 Mount, tower, 3D printing; balance fix (CH)", "2026-11-19", "2026-12-02", False),
    ("T2.4", "WP2", "T2.4 Sensing and tracking firmware, first version (CO)", "2026-11-19", "2026-11-24", True),
    ("T2.5", "WP2", "T2.5 Prototype assembly and integration (LA, CO, CH)", "2026-11-25", "2026-11-27", True),
    ("T2.6", "WP2", "T2.6 Fix shaking: deadband, limits, servo, standalone boot (CO, CH, AM)", "2026-11-28", "2026-12-02", True),
    ("T2.7", "WP2", "T2.7 PCB schematic and layout (AA)", "2026-11-26", "2026-12-10", False),
    ("T3.1", "WP3", "T3.1 Test method and lamp-arc rig (LA, AO)", "2026-11-23", "2026-11-26", False),
    ("T3.2", "WP3", "T3.2 E1 panel matching, E2 tracker draw P_use (AO, CO)", "2026-12-03", "2026-12-03", True),
    ("T3.3", "WP3", "T3.3 E3-E5 pointing, holding, tracked vs fixed (CO, CH, AO)", "2026-12-04", "2026-12-06", True),
    ("T3.4", "WP3", "T3.4 E6 data path on hardware; repeat runs (AM, CO)", "2026-12-03", "2026-12-10", False),
    ("T4.1", "WP4", "T4.1 Data host choice, contract, dashboard (AM)", "2026-11-05", "2026-11-13", False),
    ("T4.2", "WP4", "T4.2 Transmission merged into tracker firmware (AM, CO)", "2026-11-28", "2026-12-02", False),
    ("T4.3", "WP4", "T4.3 Gross and net gain, uncertainty, figures (AM, CO)", "2026-12-07", "2026-12-08", True),
    ("T5.1", "WP5", "T5.1 Weekly meetings, minutes, risk register, Gantt (LA)", "2026-10-01", "2027-01-25", False),
    ("T5.2", "WP5", "T5.2 Report drafting: Ch 1, 2, 5 and own sections (all)", "2026-11-23", "2026-12-04", False),
    ("T5.3", "WP5", "T5.3 Results in, peer review, edit, submit (all; LA editor)", "2026-12-09", "2026-12-11", True),
    ("T5.4", "WP5", "T5.4 Extended logging and demo preparation (all)", "2026-12-14", "2027-01-22", True),
    ("T5.5", "WP5", "T5.5 Slides and rehearsals (all)", "2027-01-04", "2027-01-22", False),
]

# ref, kind (M milestone / D deliverable), task row to sit on, date, short label
MARKS = [
    ("M1", "M", "T1.1", "2026-10-13", "idea chosen", "R"),
    ("D1", "D", "T1.2", "2026-11-03", "design brief", "R"),
    ("D2", "D", "T1.3", "2026-11-19", "energy model", "R"),
    ("M2", "M", "T2.1", "2026-11-16", "BOM frozen", "R"),
    ("M3", "M", "T2.2", "2026-11-19", "parts received", "R"),
    ("M4", "M", "T2.5", "2026-11-25", "prototype built", "L"),
    ("D3", "D", "T4.1", "2026-11-13", "dashboard live", "R"),
    ("M5", "M", "T3.4", "2026-12-03", "first real upload", "L"),
    ("M6", "M", "T4.3", "2026-12-08", "results freeze", "R"),
    ("D4", "D", "T5.3", "2026-12-11", "final report", "R"),
    ("M7", "M", "T5.4", "2027-01-22", "demo ready", "R"),
    ("D5", "D", "T5.1", "2027-01-25", "presentation + demo", "R"),
]

# finish-to-start dependencies (from, to); a dependency between two critical
# tasks is drawn dark
DEPS = [
    ("T1.1", "T1.2"), ("T1.2", "T2.1"), ("T2.1", "T2.2"), ("T2.2", "T2.4"),
    ("T2.4", "T2.5"), ("T2.5", "T2.6"), ("T2.6", "T3.2"), ("T3.2", "T3.3"),
    ("T3.3", "T4.3"), ("T4.3", "T5.3"), ("T5.3", "T5.4"),
    ("T2.2", "T2.3"), ("T2.5", "T4.2"), ("T4.2", "T3.4"), ("T3.1", "T3.2"),
    ("T2.3", "T3.2"), ("T1.3", "T1.4"),
]

LABS = ["2026-11-26", "2026-12-03", "2026-12-10"]
EVENTS = [("2026-11-12", "brief feedback", -0.62), ("2026-11-23", "report criteria released", -1.25)]


def d(s):
    return date.fromisoformat(s)


def lighten(hex_colour, f=0.6):
    r, g, b = (int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(int(c + (255 - c) * f) for c in (r, g, b))


def main():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "svg.fonttype": "none", "hatch.linewidth": 0.6})
    # rows: a header row per WP, then its tasks
    rows, ypos, y = [], {}, 0
    for wp in WP:
        rows.append(("wp", wp, y)); y += 1
        for t in TASKS:
            if t[1] == wp:
                rows.append(("task", t, y)); ypos[t[0]] = y; y += 1
        y += 0.35
    n = y

    fig, ax = plt.subplots(figsize=(16, 10.6))
    ax.set_xlim(START, END); ax.set_ylim(n - 0.2, -2.3)
    h = 0.56
    info = {t[0]: t for t in TASKS}

    # weekly grid and month ticks
    wk = START
    while wk <= END:
        ax.axvline(wk, color=GRID, lw=0.6, zorder=0); wk += timedelta(days=7)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.xaxis.set_minor_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    ax.xaxis.set_minor_formatter(mdates.DateFormatter("%d"))
    ax.tick_params(axis="x", which="minor", labelsize=8, colors=MUTED, length=2)
    ax.tick_params(axis="x", which="major", pad=14, length=0, labelsize=10.5)
    ax.xaxis.tick_top()

    # labs and dated events
    for s in LABS:
        ax.axvline(d(s), color=MUTED, lw=0.9, ls=(0, (2, 2)), zorder=1)
        ax.text(d(s), -0.62, "lab", ha="center", va="center", fontsize=8.5, color=MUTED,
                bbox=dict(fc="white", ec="none", pad=0.8))
    for s, lab, ylab in EVENTS:
        ax.axvline(d(s), color=MUTED, lw=0.7, ls=":", zorder=1)
        ax.text(d(s) - timedelta(hours=8), ylab, lab, ha="right", va="center", fontsize=8.5, color=MUTED,
                bbox=dict(fc="white", ec="none", pad=0.6))
    ax.axvline(TODAY, color=INK, lw=1.4, zorder=2)
    ax.text(TODAY, -1.25, " today, 30 Nov", ha="left", va="center", fontsize=9.5, color=INK)

    yticks, ylabels = [], []
    for kind, item, yy in rows:
        if kind == "wp":
            name, col = WP[item]
            ax.axhspan(yy - 0.42, yy + 0.42, color=lighten(col, 0.82), zorder=0)
            ax.text(START + timedelta(days=1), yy, name, va="center", ha="left",
                    fontsize=10.5, fontweight="bold", color=INK)
            yticks.append(yy); ylabels.append("")
            continue
        tid, wp, label, s, e, crit = item
        col = WP[wp][1]
        s, e = d(s), d(e) + timedelta(days=1)   # end date inclusive
        done_end = min(e, TODAY + timedelta(days=1))
        edge = dict(edgecolor=INK, linewidth=1.8) if crit else dict(edgecolor="white", linewidth=0.8)
        if s < done_end:   # actual part: solid
            ax.barh(yy, (done_end - s).days, left=s, height=h, color=col, zorder=3, **edge)
        if e > done_end:   # planned part: light fill + hatch
            ps = max(s, done_end)
            ax.barh(yy, (e - ps).days, left=ps, height=h, color=lighten(col, 0.62),
                    hatch="////", zorder=3, **edge)
        yticks.append(yy); ylabels.append(label)

    # dependency arrows (finish -> start), elbow style
    for a, b in DEPS:
        ea = d(info[a][4]) + timedelta(days=1)
        sb = d(info[b][3])
        crit = info[a][5] and info[b][5]
        ya, yb = ypos[a], ypos[b]
        ytip = yb - h / 2 if yb > ya else yb + h / 2
        ax.annotate("", xy=(mdates.date2num(sb) + 0.6, ytip), xytext=(mdates.date2num(ea), ya),
                    arrowprops=dict(arrowstyle="-|>", mutation_scale=9,
                                    color=INK if crit else MUTED, lw=1.5 if crit else 0.9,
                                    connectionstyle="angle,angleA=0,angleB=90,rad=2",
                                    shrinkA=0, shrinkB=0), zorder=4)

    # milestones (diamond) and deliverables (star)
    for ref, kind, row, s, lab, side in MARKS:
        yy = ypos[row]
        ax.plot(d(s) + timedelta(hours=12), yy, marker="D" if kind == "M" else "*",
                ms=10 if kind == "M" else 17, mfc="#ffd23f" if kind == "D" else "white",
                mec=INK, mew=1.4, zorder=6, ls="none")
        ax.annotate(f"{ref} {lab}", xy=(d(s), yy), xytext=(10 if side == "R" else -10, 0),
                    textcoords="offset points", va="center", ha="left" if side == "R" else "right", fontsize=9, color=INK, zorder=7,
                    bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.9))

    ax.set_yticks(yticks); ax.set_yticklabels(ylabels, fontsize=9.6, color=INK)
    ax.tick_params(axis="y", length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)

    legend = [
        Patch(fc="#8a8a8a", ec="white", label="actual (to 30 Nov)"),
        Patch(fc="#d9d9d9", ec="white", hatch="////", label="planned"),
        Patch(fc="white", ec=INK, lw=1.8, label="critical path (dark outline, dark arrows)"),
        Line2D([], [], marker="D", ls="none", mfc="white", mec=INK, mew=1.4, ms=9, label="milestone (M)"),
        Line2D([], [], marker="*", ls="none", mfc="#ffd23f", mec=INK, mew=1.2, ms=15, label="deliverable (D)"),
        Line2D([], [], color=MUTED, lw=0.9, label="dependency (finish to start)"),
        Line2D([], [], color=MUTED, lw=0.9, ls=(0, (2, 2)), label="lab session"),
    ]
    ax.legend(handles=legend, loc="upper center", bbox_to_anchor=(0.4, -0.01), ncol=4,
              frameon=False, fontsize=9.3, handlelength=1.8, columnspacing=1.5)
    fig.suptitle("Group 8 Active Solar Tracker: work packages, tasks, milestones and deliverables, "
                 "1 Oct 2026 to 25 Jan 2027", x=0.01, ha="left", fontsize=13, fontweight="bold", y=0.985)
    fig.text(0.01, 0.955, "Draft for LA (Gantt owner) to adapt. Fixed events are from the minutes and group chat; "
             "task dates between them are estimates to correct against the minutes.",
             ha="left", fontsize=9.5, color=MUTED)
    fig.subplots_adjust(left=0.335, right=0.985, top=0.875, bottom=0.085)

    out = Path(__file__).resolve().parent
    fig.savefig(out / "gantt_wp_milestones.png", dpi=300)
    fig.savefig(out / "gantt_wp_milestones.svg")
    print("wrote", out / "gantt_wp_milestones.png", "and .svg")


if __name__ == "__main__":
    main()
