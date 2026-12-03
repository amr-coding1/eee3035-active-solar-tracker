#!/usr/bin/env python3
"""Data path as built for the single-panel lab of 3 Dec 2026 (Bluetooth LE
gateway), with what each failure loses. For AM's Section 3.6.

Run:  python3 docs/figures/make_am_datapath_ble.py
Out:  docs/figures/fig_am_datapath_ble.png (300 dpi) and .svg, 16 cm wide.

Uses the helpers of make_am_figures.py, so the same checks run: no text under
10 pt at 16 cm, nothing outside the figure, no overlapping text.

Where each fact comes from (checked 3 Dec 2026):
  - four INA219s and their roles: firmware/ble_transmission/lab_3dec/README.md,
    "The channel table" (from the labels in CO's b60595e, not from the wiring);
  - Transmission task every 97 ms, one-minute means, a fresh minute at a mode
    change, MinuteStore of 1440 records in RAM: tracker_lab/include/transmission.h
    and src/transmission.cpp;
  - live line about once a second, checksummed minute records, the commands:
    lab_3dec/README.md, "Lines (fw=ble3)" and "Modes";
  - the page: reconnect every 5 s, "since" for missing minutes, about 10 days
    (15000 minutes) kept, upload every 20 s, retry after 40 s doubling to 600 s,
    forwarding switched off on HTTP 401/403/404: ble/app.js (onClosed,
    syncMissing, MAX_RECORDS, forwardTick);
  - ThingSpeak channels and the nightly job at 00:20 UTC: docs/CONTRACT.md.
"""
import sys
from pathlib import Path

from matplotlib.patches import Circle

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_am_figures as base  # noqa: E402

W, FS, INK, MUTED = base.W, base.FS, base.INK, base.MUTED
box, arrow, canvas, owner_legend, save = base.box, base.arrow, base.canvas, base.owner_legend, base.save

LEFT_W = 3.62          # width of the diagram column (inches)
NOTE_X = 3.9           # left edge of the failure notes


def marker(ax, x, y, n):
    """Numbered dot that ties a point on the diagram to a failure note."""
    ax.add_patch(Circle((x, y), 0.105, facecolor=INK, edgecolor="white", linewidth=0.8, zorder=6))
    ax.text(x, y - 0.004, str(n), ha="center", va="center", color="white", fontsize=FS,
            fontweight="bold", zorder=7)


def note(ax, y_top, n, title, text):
    """Failure note in the right-hand column, top aligned at y_top."""
    marker(ax, NOTE_X + 0.11, y_top - 0.09, n)
    ax.text(NOTE_X + 0.28, y_top - 0.09, title, ha="left", va="center", fontweight="bold")
    ax.text(NOTE_X + 0.28, y_top - 0.25, text, ha="left", va="top", linespacing=1.28)


def fig_datapath_ble():
    H = 6.05
    fig, ax = canvas(H)

    # ---- inputs (top)
    box(ax, 0.08, 5.27, 1.72, 0.7, "hw", "4 × INA219 (I²C)\npanel, servo,\nsensing, Nano", bold_first=True)
    box(ax, 1.98, 5.27, 1.72, 0.7, "co", "CO's tracking code\nsun angle,\nservo position", bold_first=True)

    # ---- the board: CO's firmware with AM's Transmission inside
    box(ax, 0.08, 3.93, LEFT_W, 1.06, "co", container=True, zorder=1)
    box(ax, 0.2, 4.25, LEFT_W - 0.24, 0.64, "am",
        "AM's Transmission task, every 97 ms\n1-min means + mode; last 24 h in RAM", bold_first=True)
    ax.text(0.2, 4.08, "Nano ESP32 running CO's firmware", ha="left", va="center", fontweight="bold")
    arrow(ax, [(0.94, 5.27), (0.94, 4.89)])
    arrow(ax, [(2.84, 5.27), (2.84, 4.89)])
    marker(ax, 3.52, 4.08, 1)

    # ---- Bluetooth LE link
    arrow(ax, [(0.3, 3.93), (0.3, 3.27)])              # data down
    arrow(ax, [(0.74, 3.27), (0.74, 3.93)])            # commands up
    marker(ax, 0.52, 3.6, 2)
    ax.text(0.9, 3.77, "Bluetooth LE (Nordic UART service)", ha="left", va="center", fontweight="bold")
    ax.text(0.9, 3.57, "↓ live line ≈1/s, checksummed minutes", ha="left", va="center")
    ax.text(0.9, 3.38, "↑ mode track / fixed, run, since <seq>", ha="left", va="center")

    # ---- gateway page
    box(ax, 0.08, 2.55, LEFT_W, 0.72, "am",
        "Gateway page (Chrome, laptop or phone)\nlive view, ≈10 days kept, CSV export", bold_first=True)

    # ---- upload to ThingSpeak
    arrow(ax, [(0.42, 2.55), (0.42, 1.97)])
    ax.text(0.56, 2.37, "HTTPS bulk upload every 20 s", ha="left", va="center")
    ax.text(0.56, 2.17, "(write key typed in by AM)", ha="left", va="center", color=MUTED)
    marker(ax, 2.92, 2.37, 3)

    # ---- CSV branch for the lab (lane right of the ThingSpeak box)
    arrow(ax, [(3.42, 2.55), (3.42, 0.79)])
    ax.text(3.5, 2.2, "CSV", ha="left", va="center", color=MUTED)

    # ---- ThingSpeak
    box(ax, 0.08, 0.98, 3.12, 0.99, "ts", container=True, zorder=1)
    ax.text(0.2, 1.83, "ThingSpeak", ha="left", va="center", fontweight="bold", zorder=5)
    box(ax, 0.16, 1.06, 0.92, 0.6, "ts", "Ch 1\nminutes", bold_first=True)
    box(ax, 1.18, 1.06, 0.92, 0.6, "am", "MATLAB\n00:20 UTC", bold_first=True)
    box(ax, 2.2, 1.06, 0.92, 0.6, "ts", "Ch 2\ndaily", bold_first=True)
    arrow(ax, [(1.08, 1.36), (1.18, 1.36)])
    arrow(ax, [(2.1, 1.36), (2.2, 1.36)])
    marker(ax, 2.15, 1.77, 4)

    # ---- outputs
    box(ax, 0.08, 0.36, 2.05, 0.43, "am", "Phone dashboard")
    arrow(ax, [(0.62, 1.06), (0.62, 0.79)])
    arrow(ax, [(2.32, 1.06), (2.32, 0.58), (2.13, 0.58)])
    box(ax, 2.5, 0.36, 1.2, 0.43, "am", "Results, Ch 4")

    # ---- failure notes (right-hand column)
    ax.text(NOTE_X, 5.9, "What each failure loses", ha="left", va="center", fontweight="bold")
    note(ax, 5.66, 1, "Board loses power",
         "Minutes not yet fetched\nby the page (≤ 24 h). It\nrestarts in track mode;\nthe page resends the mode.")
    note(ax, 4.42, 2, "Link drops, bad line",
         "Nothing within 24 h: the\npage reconnects every 5 s\nand asks for the missing\nminutes (since <seq>).")
    note(ax, 3.18, 3, "Upload fails",
         "Nothing: minutes wait on\nthe page; retried after\n40 s, doubling to 10 min.\nA wrong key stops it;\nnothing is lost.")
    note(ax, 1.76, 4, "Nightly job fails",
         "Channel 2 misses a day;\nthe dashboard still\nrecomputes from ch 1.")

    owner_legend(ax, 0.13, ["am", "co", "ts", "hw"], x0=0.08)
    return save(fig, "fig_am_datapath_ble")


if __name__ == "__main__":
    sys.exit(0 if fig_datapath_ble() else 1)
