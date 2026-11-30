#!/usr/bin/env python3
"""Figures for AM's individual report sections (data link, dashboard, energy model).
EEE3035 Group 8 "Active Solar Tracker".

Run:  python3 docs/figures/make_am_figures.py
Out:  docs/figures/fig_am_datapath, fig_am_tasks, fig_am_energy_breakeven, fig_am_vv
      each as .png (300 dpi) and .svg. Captions: docs/figures/AM_FIGURES.md

Needs matplotlib only. Every figure is drawn 16 cm wide, so placed at 16 cm in
the report no text is smaller than 10 pt. The script checks this, and that no
text leaves the page or overlaps another text, every time it runs.

Where the numbers come from (nothing is typed in twice if a file holds it):
  - monthly tracked and fixed energy: docs/energy/pvgis_Ed_per_kWp_guildford.json
    (PVGIS 5.3, kWh/kWp/day) x the 5.4 W panel, exactly as power_budget.py does;
  - the three consumption cases and their names: section 1 of
    docs/energy/power_budget.md (written by power_budget.py);
  - timings, addresses and limits in the two diagrams: INTEGRATION.md and
    transmission.cpp in firmware/integration_chimdi (see AM_FIGURES.md);
  - verification cells: docs/VV_RESULTS.md and INTEGRATION.md.
"""
import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch, Rectangle

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent

W = 16.0 / 2.54          # figure width in inches = 16 cm on the page
FS = 10.0                # smallest text size (pt) at that width
INK, MUTED, GRID = "#1a1a1a", "#555555", "#dddddd"

# Okabe-Ito colour-blind-safe colours. Ownership is also shown by the outline
# style (solid / dashed / dash-dot / thin), so it survives a greyscale print.
OWN = {
    "am": dict(face="#dcebf7", edge="#0072B2", ls="-", lw=1.8, label="AM"),
    "co": dict(face="#fbe6d8", edge="#D55E00", ls=(0, (5, 2)), lw=1.6, label="CO firmware"),
    "ts": dict(face="#d9f1e8", edge="#009E73", ls=(0, (5, 2, 1, 2)), lw=1.6, label="ThingSpeak / MathWorks"),
    "hw": dict(face="#f1f1f1", edge="#666666", ls="-", lw=1.0, label="other"),
}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": FS, "text.color": INK,
    "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.linewidth": 0.8, "savefig.dpi": 300, "figure.dpi": 100,
})


# --------------------------------------------------------------------------- helpers
def canvas(height):
    """A figure W inches wide whose data units are inches (origin bottom left)."""
    fig = plt.figure(figsize=(W, height))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, height)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, own, text="", bold_first=False, fs=FS, container=False, zorder=2):
    """Rounded box owned by `own`. Returns (cx, cy)."""
    o = OWN[own]
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0,rounding_size=0.07",
        facecolor="white" if container else o["face"], edgecolor=o["edge"],
        linestyle=o["ls"], linewidth=o["lw"], zorder=zorder))
    if text:
        lines = text.split("\n")
        if bold_first and len(lines) > 1:
            step = fs * 1.32 / 72.0
            top = y + h / 2 + step * (len(lines) - 1) / 2
            for i, line in enumerate(lines):
                ax.text(x + w / 2, top - i * step, line, ha="center", va="center", fontsize=fs,
                        fontweight="bold" if i == 0 else "normal", zorder=zorder + 1)
        else:
            ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
                    linespacing=1.32, zorder=zorder + 1)
    return x + w / 2, y + h / 2


def arrow(ax, pts, color=INK, lw=1.3):
    """Arrow along the points `pts` (straight segments), head at the last point."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    if len(pts) > 2:
        ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, solid_capstyle="butt", solid_joinstyle="miter", zorder=4)
    ax.annotate("", xy=pts[-1], xytext=pts[-2], zorder=4,
                arrowprops=dict(arrowstyle="-|>,head_width=0.28,head_length=0.55", color=color, lw=lw,
                                shrinkA=0, shrinkB=0))


def owner_legend(ax, y, keys, x0=0.12):
    """One row of ownership swatches, left to right."""
    x = x0
    for k in keys:
        o = OWN[k]
        ax.add_patch(Rectangle((x, y - 0.075), 0.26, 0.15, facecolor=o["face"], edgecolor=o["edge"],
                               linestyle=o["ls"], linewidth=o["lw"], zorder=3))
        t = ax.text(x + 0.33, y, o["label"], ha="left", va="center", fontsize=FS)
        ax.figure.canvas.draw()
        bb = t.get_window_extent().transformed(ax.transData.inverted())
        x = bb.x1 + 0.22


def check(fig, name):
    """Fails loudly on text below 10 pt, text outside the figure, or overlapping text."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    fb = fig.bbox
    texts = [t for t in fig.findobj(matplotlib.text.Text) if t.get_text().strip() and t.get_visible()]
    problems = []
    boxes = []
    for t in texts:
        if t.get_fontsize() < FS - 1e-6:
            problems.append(f"font {t.get_fontsize():.1f} pt < {FS}: {t.get_text()!r}")
        bb = t.get_window_extent(r)
        if bb.x0 < fb.x0 - 0.5 or bb.x1 > fb.x1 + 0.5 or bb.y0 < fb.y0 - 0.5 or bb.y1 > fb.y1 + 0.5:
            problems.append(f"outside the figure: {t.get_text()!r}")
        boxes.append((bb, t.get_text()))
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i][0], boxes[j][0]
            if min(a.x1, b.x1) - max(a.x0, b.x0) > 1 and min(a.y1, b.y1) - max(a.y0, b.y0) > 1:
                problems.append(f"text overlap: {boxes[i][1]!r} / {boxes[j][1]!r}")
    for p in problems:
        print(f"  CHECK {name}: {p}")
    return not problems


def save(fig, name):
    ok = check(fig, name)
    for ext in ("png", "svg"):
        fig.savefig(HERE / f"{name}.{ext}", facecolor="white")
    plt.close(fig)
    print(f"{'ok  ' if ok else 'WARN'} {name}.png / .svg")
    return ok


# --------------------------------------------------------------------------- 1. data path
def fig_datapath():
    H = 7.2
    fig, ax = canvas(H)

    # inputs
    ax.add_patch(FancyBboxPatch((0.08, 6.02), 3.92, 1.1, boxstyle="round,pad=0,rounding_size=0.07",
                                facecolor=OWN["hw"]["face"], edgecolor=OWN["hw"]["edge"], linewidth=1.0, zorder=2))
    ax.text(2.04, 6.93, "4 × INA219 power sensors on I²C", ha="center", va="center", fontweight="bold")
    ax.text(2.04, 6.69, "0x41 tracked panel  ·  0x40 fixed panel", ha="center", va="center")
    ax.text(2.04, 6.46, "0x42 servo/motor branch  ·  0x43 Arduino branch", ha="center", va="center")
    ax.text(2.04, 6.20, "default map, to confirm on the bench", ha="center", va="center",
            fontstyle="italic", color=MUTED)
    box(ax, 4.3, 6.02, 1.92, 1.1, "co", "CO's tracking code\nservo angle,\nsun angle", bold_first=True)

    # board: CO's firmware with AM's module inside
    box(ax, 0.08, 3.93, 6.14, 1.77, "co", container=True, zorder=1)
    ax.text(0.22, 4.09, "Arduino Nano ESP32 running CO's firmware", ha="left", va="center", fontweight="bold")
    box(ax, 0.22, 4.3, 5.86, 1.27, "am", zorder=2)
    ax.text(0.36, 5.4, "AM's transmission module", ha="left", va="center", fontweight="bold", zorder=5)
    ax.text(5.94, 5.4, "runs every loop() pass", ha="right", va="center", color=MUTED, zorder=5)
    steps = ["sample ≈10 Hz\n(every 97 ms)", "1-min averages\n(one record/min)", "queue: 8 days\nin PSRAM"]
    for i, s in enumerate(steps):
        x = 0.36 + i * 1.93
        ax.add_patch(FancyBboxPatch((x, 4.4), 1.72, 0.78, boxstyle="round,pad=0,rounding_size=0.06",
                                    facecolor="white", edgecolor=OWN["am"]["edge"], linewidth=1.0, zorder=3))
        ax.text(x + 0.86, 4.79, s, ha="center", va="center", linespacing=1.32, zorder=5)
        if i:
            arrow(ax, [(x - 0.21, 4.79), (x, 4.79)])
    arrow(ax, [(2.04, 6.02), (2.04, 5.57)])
    ax.text(2.14, 5.82, "power readings", ha="left", va="center", color=MUTED)
    arrow(ax, [(5.26, 6.02), (5.26, 5.57)])
    ax.text(5.16, 5.82, "angles", ha="right", va="center", color=MUTED)

    # upload
    arrow(ax, [(1.15, 3.93), (1.15, 3.1)])
    ax.text(1.27, 3.69, "HTTPS bulk upload every 5 min (Wi-Fi, phone hotspot)", ha="left", va="center")

    # ThingSpeak
    box(ax, 0.08, 2.17, 6.14, 1.26, "ts", container=True, zorder=1)
    ax.text(6.08, 3.27, "ThingSpeak (MathWorks cloud)", ha="right", va="center", fontweight="bold", zorder=5)
    box(ax, 0.22, 2.3, 1.86, 0.8, "ts", "Channel 1\n“AST raw”\npublic read", bold_first=True)
    box(ax, 2.38, 2.3, 1.56, 0.8, "am", "MATLAB Analysis\nnightly,\n00:20 UTC", bold_first=True)
    box(ax, 4.24, 2.3, 1.84, 0.8, "ts", "Channel 2\n“AST results”\none row per day", bold_first=True)
    arrow(ax, [(2.08, 2.7), (2.38, 2.7)])
    arrow(ax, [(3.94, 2.7), (4.24, 2.7)])

    # dashboard
    box(ax, 0.6, 1.13, 5.1, 0.62, "am",
        "Phone dashboard\nrecomputes from channel 1 and checks against channel 2", bold_first=True)
    arrow(ax, [(1.15, 2.3), (1.15, 1.75)])
    ax.text(1.27, 1.96, "raw minutes", ha="left", va="center", color=MUTED)
    arrow(ax, [(5.16, 2.3), (5.16, 1.75)])
    ax.text(5.06, 1.96, "daily results", ha="right", va="center", color=MUTED)

    # export
    box(ax, 0.9, 0.42, 1.5, 0.38, "am", "CSV export")
    box(ax, 3.3, 0.42, 2.1, 0.38, "hw", "University OneDrive")
    arrow(ax, [(1.65, 1.13), (1.65, 0.8)])
    arrow(ax, [(2.4, 0.61), (3.3, 0.61)])

    owner_legend(ax, 0.14, ["am", "co", "ts", "hw"], x0=0.08)
    return save(fig, "fig_am_datapath")


# --------------------------------------------------------------------------- 2. tasks and timing
def fig_tasks():
    H = 8.4
    fig, ax = canvas(H)

    # core 1
    box(ax, 0.08, 7.02, 6.14, 1.3, "co", container=True, zorder=1)
    ax.text(0.22, 8.15, "Core 1: Arduino loop(), CO's firmware", ha="left", va="center", fontweight="bold")
    box(ax, 0.22, 7.14, 1.7, 0.82, "co", "tracking task\nevery 100 ms", bold_first=True)
    box(ax, 2.12, 7.14, 1.7, 0.82, "co", "servo task\n1° step\nevery 500 ms", bold_first=True)
    box(ax, 4.02, 7.14, 2.06, 0.82, "am", "transmission.loop()\nsample every 97 ms,\n1-min averages", bold_first=True)

    # queue
    box(ax, 2.5, 6.17, 3.58, 0.46, "am", "record queue behind a mutex")
    arrow(ax, [(5.05, 7.14), (5.05, 6.63)])
    ax.text(4.95, 6.82, "one record per minute", ha="right", va="center", color=MUTED)
    arrow(ax, [(5.62, 6.17), (5.62, 5.15)])
    ax.text(5.52, 5.95, "batch out; removed once ThingSpeak accepts it", ha="right", va="center", color=MUTED)

    # core 0
    box(ax, 0.08, 3.57, 6.14, 2.2, "am", container=True, zorder=1)
    ax.text(0.22, 5.60, "Core 0: AM's uploader task", ha="left", va="center", fontweight="bold")
    box(ax, 0.22, 4.37, 1.1, 0.78, "am", "get time\nby NTP")
    box(ax, 1.57, 4.37, 1.25, 0.78, "am", "wait for\nupload slot")
    box(ax, 3.07, 4.37, 1.2, 0.78, "am", "connect\nWi-Fi")
    box(ax, 4.52, 4.37, 1.56, 0.78, "am", "POST batches\n≤120 records,\n16 s apart")
    arrow(ax, [(1.32, 4.76), (1.57, 4.76)])
    arrow(ax, [(2.82, 4.76), (3.07, 4.76)])
    arrow(ax, [(4.27, 4.76), (4.52, 4.76)])
    # success: back to waiting
    arrow(ax, [(4.9, 5.15), (4.9, 5.33), (2.2, 5.33), (2.2, 5.15)])
    ax.text(3.55, 5.45, "all sent: next slot (every 5 min)", ha="center", va="center", color=MUTED)
    # failure: back off, then retry
    box(ax, 3.07, 3.69, 3.01, 0.4, "am", "back off 1, 2, 4, 8, 15 min")
    arrow(ax, [(3.3, 4.37), (3.3, 4.09)])
    arrow(ax, [(5.3, 4.37), (5.3, 4.09)])
    arrow(ax, [(3.95, 4.09), (3.95, 4.37)])
    ax.text(3.22, 4.23, "fails", ha="right", va="center", color=MUTED)
    ax.text(5.38, 4.23, "fails", ha="left", va="center", color=MUTED)
    ax.text(4.03, 4.23, "retry", ha="left", va="center", color=MUTED)

    owner_legend(ax, 3.31, ["am", "co"], x0=0.08)

    # ---- timeline inset (real time axis, 0 to 2 s)
    ta = fig.add_axes([1.42 / W, 1.2 / H, (W - 1.42 - 0.2) / W, 1.5 / H])
    T = 2000
    servo = list(range(0, T + 1, 500))
    move = 150  # ms, illustrative only: the real move time is not measured yet
    C_SERVO, C_FAST, C_SLOW = "#D55E00", "#0072B2", "#555555"
    for s in servo:
        ta.axvspan(s, min(s + move, T + 40), color=C_SERVO, alpha=0.16, lw=0, zorder=1)
        ta.plot([s, s], [-0.45, 2.45], color=C_SERVO, lw=1.6, zorder=2)
    fast = list(range(0, T + 1, 97))
    hit = [t for t in fast if any(0 < t - s <= move for s in servo)]
    miss = [t for t in fast if t not in hit]
    ta.plot(miss, [1] * len(miss), ls="none", marker="o", ms=5.5, mfc="white", mec=C_FAST, mew=1.3, zorder=3)
    ta.plot(hit, [1] * len(hit), ls="none", marker="o", ms=6.5, mfc=C_FAST, mec=C_FAST, zorder=4)
    slow = list(range(0, T + 1, 1000))
    ta.plot(slow, [0] * len(slow), ls="none", marker="s", ms=6.5, mfc="white", mec=C_SLOW, mew=1.5, zorder=4)
    ta.set_xlim(-40, T + 40)
    ta.set_ylim(-0.45, 2.45)
    ta.set_yticks([2, 1, 0])
    ta.set_yticklabels(["servo write\nevery 500 ms", "sample\nevery 97 ms", "read\nevery 1 s"])
    ta.set_xticks(servo)
    ta.set_xlabel("time (ms)")
    ta.tick_params(axis="y", length=0)
    for sp in ("top", "right", "left"):
        ta.spines[sp].set_visible(False)
    notes = [
        ("o", C_FAST, C_FAST, "97 ms sample inside a move: the grid shifts 15 ms per servo step"),
        ("s", "white", C_SLOW, "1 s read: always lands on the write, so the move is never sampled"),
        ("s", "#f6dccb", "#f6dccb", "servo moving after each write (width illustrative, not measured)"),
    ]
    for i, (mk, mfc, mec, txt) in enumerate(notes):
        yy = (0.62 - i * 0.2) / H
        fig.add_artist(Line2D([0.2 / W], [yy], marker=mk, ms=7, mfc=mfc, mec=mec, mew=1.4, ls="none"))
        fig.text(0.36 / W, yy, txt, ha="left", va="center")
    fig.text(0.08 / W, 2.92 / H, "Why 97 ms and not 1 s (schematic)", ha="left", va="center",
             fontweight="bold")
    return save(fig, "fig_am_tasks")


# --------------------------------------------------------------------------- 3. energy break-even
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PANEL_WP = 5.4  # FIT0330 panel, as in power_budget.py


def energy_inputs():
    pv = json.loads((DOCS / "energy" / "pvgis_Ed_per_kWp_guildford.json").read_text())
    trk = [pv["track_incl_opt|inclined_axis"][str(m)] * PANEL_WP for m in range(1, 13)]
    fix = [pv["fixed_opt|fixed"][str(m)] * PANEL_WP for m in range(1, 13)]
    gain = [t - f for t, f in zip(trk, fix)]
    md = (DOCS / "energy" / "power_budget.md").read_text()
    cases = []
    for key in "abc":
        m = re.search(r"\*\*(\(%s\) [^*]+)\*\*: ([0-9.]+) Wh/day \((\d+) mW\)\. (Net [^;]+);" % key, md)
        if not m:
            sys.exit(f"case ({key}) not found in power_budget.md: the figure is not drawn from invented numbers")
        cases.append(dict(key=key, name=m.group(1), wh=float(m.group(2)), mw=int(m.group(3)), verdict=m.group(4)))
    return gain, cases


def fig_energy():
    gain, cases = energy_inputs()
    col = {"a": "#D55E00", "b": "#0072B2", "c": "#009E73"}
    ls = {"a": (0, (6, 2)), "b": (0, (4, 1.5, 1, 1.5)), "c": (0, (1.5, 1.5))}
    x = list(range(1, 13))

    fig = plt.figure(figsize=(W, 5.9))
    ax = fig.add_axes([0.105, 0.365, 0.875, 0.54])
    st = fig.add_axes([0.105, 0.155, 0.875, 0.15], sharex=ax)

    ax.plot(x, gain, color=INK, lw=2.2, marker="o", ms=6.5, mec="white", mew=1.1, zorder=5)
    for c in cases:
        ax.plot([0.5, 12.5], [c["wh"]] * 2, color=col[c["key"]], lw=2.0, ls=ls[c["key"]], zorder=3)
    ax.set_yscale("log")
    ax.set_ylim(0.3, 15)
    ax.set_xlim(0.5, 12.5)
    ax.set_yticks([0.5, 1, 2, 5, 10])
    ax.set_yticklabels(["0.5", "1", "2", "5", "10"])
    ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_ylabel("Energy (Wh/day, log scale)")
    ax.grid(True, which="major", axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    plt.setp(ax.get_xticklabels(), visible=False)
    ax.tick_params(axis="x", length=0)

    # direct labels: each line named as in power_budget.md, plus what the name means here
    lab = {c["key"]: f"{c['name']}: {c['wh']:.2f} Wh/day" for c in cases}
    A, B, C = (c["wh"] for c in cases)
    ax.text(0.62, 10.5, lab["a"], color=col["a"], ha="left", va="bottom", fontweight="bold")
    ax.text(0.62, 8.3, "closest modelled case to the build of 30 Nov", color=col["a"],
            ha="left", va="bottom")
    ax.text(6.0, B * 0.9, lab["b"], color=col["b"], ha="center", va="top", fontweight="bold")
    ax.text(6.0, 1.9, "13 Nov firmware, servo switched off between moves", color=col["b"],
            ha="center", va="top")
    ax.text(6.5, C * 0.89, lab["c"], color=col["c"], ha="center", va="top", fontweight="bold")
    ax.annotate("modelled tracking gain\n(tracked − fixed panel)", xy=(1, gain[0]),
                xytext=(1.55, 0.72), ha="left", va="center", color=INK, linespacing=1.3,
                arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.9, shrinkA=3, shrinkB=7))
    ax.text(11.72, gain[11] * 0.93, f"Dec {gain[11]:.2f}", ha="right", va="top")
    fig.text(0.012, 0.972, "MODEL, not a measurement", ha="left", va="center", fontweight="bold")
    fig.text(0.012, 0.936, "Monthly tracking gain against what the tracker itself draws", ha="left", va="center")

    # break-even strip: one row per case, one cell per month
    for r, c in enumerate(cases):
        y = 2 - r
        wins = [g >= c["wh"] for g in gain]
        for xi, win in zip(x, wins):
            if win:
                st.plot(xi, y, marker="o", ms=10.5, mfc=col[c["key"]], mec=col[c["key"]], zorder=3)
            else:
                st.plot(xi, y, marker="x", ms=7.5, mec=MUTED, mew=1.6, zorder=3)
        # the script must agree with the months power_budget.md lists
        lost = [MONTHS[i] for i, w in enumerate(wins) if not w]
        if "every month" in c["verdict"]:
            assert not lost, (c["key"], lost)
        else:
            assert f"loss in {len(lost)} months ({', '.join(lost)})" in c["verdict"], (c["key"], lost, c["verdict"])
    st.set_ylim(-0.6, 2.6)
    st.set_yticks([2, 1, 0])
    st.set_yticklabels([f"({c['key']})" for c in cases])
    for tick, c in zip(st.get_yticklabels(), cases):
        tick.set_color(col[c["key"]])
        tick.set_fontweight("bold")
    st.set_xticks(x)
    st.set_xticklabels(MONTHS)
    st.tick_params(length=0)
    for sp in st.spines.values():
        sp.set_visible(False)
    for xi in range(1, 12):
        st.axvline(xi + 0.5, color=GRID, lw=0.8, zorder=1)
    handles = [
        Line2D([], [], ls="none", marker="o", ms=10, mfc=MUTED, mec=MUTED, label="gain covers the tracker's use (break-even or better)"),
        Line2D([], [], ls="none", marker="x", ms=7.5, mec=MUTED, mew=1.6, label="net loss"),
    ]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.012, 0.062), ncol=2, frameon=False,
               fontsize=FS, handletextpad=0.3, columnspacing=1.6, borderaxespad=0)
    fig.text(0.012, 0.03, "Inputs: PVGIS 5.3 monthly means, Guildford, one 5.4 W panel; datasheet currents.",
             ha="left", va="center", color=MUTED)
    return save(fig, "fig_am_energy_breakeven")


# --------------------------------------------------------------------------- 4. verification matrix
def fig_vv():
    H = 4.55
    fig, ax = canvas(H)
    PASS = dict(face="#d9f1e8", edge="#009E73", ls="-", lw=1.4)
    PART = dict(face="#eef8f4", edge="#009E73", ls=(0, (5, 2)), lw=1.4)
    TODO = dict(face="#f4f4f4", edge="#888888", ls=(0, (2, 2)), lw=1.2)

    cols_x = [0.08, 1.62, 3.22, 4.72]
    cols_w = [1.48, 1.54, 1.44, 1.5]
    heads = ["Requirement", "Simulation (PC)", "Real ThingSpeak", "On the board"]
    y_head = 4.33
    for x, w, h in zip(cols_x, cols_w, heads):
        ax.text(x + (0.04 if h == "Requirement" else w / 2), y_head, h,
                ha="left" if h == "Requirement" else "center", va="center", fontweight="bold")
    ax.plot([0.08, W - 0.08], [4.13, 4.13], color=INK, lw=1.0)

    board = ("not yet", "D1–D10,\n2–3 Dec")
    rows = [
        ("F7", "1-min logging,\nno loss in > 7\ndays offline",
         (PASS, "✓ pass", "S1–S4, S7–S9,\nS11; module\ntests"),
         (TODO, "not yet", "simulated data\nonly so far"),
         (TODO,) + board),
        ("F8", "timed HTTPS\nuploads within\nThingSpeak limits",
         (PASS, "✓ pass", "S1, S6, S7, S12;\nmodule e2e\n(HTTPS: bench)"),
         (TODO, "not yet", "no upload from\nthe device yet"),
         (TODO,) + board),
        ("F9", "dashboard and\nMATLAB agree;\nCSV export",
         (PASS, "✓ pass", "S10, S3, S12"),
         (PART, "✓ pass", "simulated data:\nnightly dry run,\n9 of 9 rows"),
         (TODO,) + board),
    ]
    rh, gap = 1.0, 0.1
    for i, (rid, rtext, *cells) in enumerate(rows):
        y = 4.03 - (i + 1) * rh - i * gap
        ax.text(cols_x[0] + 0.04, y + rh - 0.15, rid, ha="left", va="center", fontweight="bold", fontsize=FS + 1)
        ax.text(cols_x[0] + 0.04, y + rh - 0.33, rtext, ha="left", va="top", linespacing=1.3)
        for (sty, verdict, evid), x, w in zip(cells, cols_x[1:], cols_w[1:]):
            ax.add_patch(FancyBboxPatch((x, y), w, rh, boxstyle="round,pad=0,rounding_size=0.06",
                                        facecolor=sty["face"], edgecolor=sty["edge"], linestyle=sty["ls"],
                                        linewidth=sty["lw"]))
            ax.text(x + w / 2, y + rh - 0.17, verdict, ha="center", va="center", fontweight="bold",
                    color=INK if sty is not TODO else MUTED)
            ax.text(x + w / 2, y + rh - 0.33, evid, ha="center", va="top", linespacing=1.3)
    yb = 4.03 - 3 * rh - 2 * gap
    ax.plot([0.08, W - 0.08], [yb - 0.1, yb - 0.1], color=INK, lw=1.0)
    ax.text(0.08, yb - 0.2,
            "S = scenario of the 13 Nov end-to-end simulation of the reference data link (129 of 129\n"
            "checks). Module tests, 30 Nov = 176 PC checks and one end-to-end run of the module in\n"
            "CO's firmware. D = bench step.",
            ha="left", va="top", linespacing=1.3, color=INK)
    return save(fig, "fig_am_vv")


if __name__ == "__main__":
    results = [fig_datapath(), fig_tasks(), fig_energy(), fig_vv()]
    sys.exit(0 if all(results) else 1)
