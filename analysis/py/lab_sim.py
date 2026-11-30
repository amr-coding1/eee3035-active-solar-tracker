#!/usr/bin/env python3
"""
lab_sim.py - deterministic stand-in for a lamp test session (tests and example figures only).

NOT measured data. Every record is marked simulated (status ";s=1", contract
section 4). It follows the bench card for 3 Dec (docs/team/BENCH_CARD_2-3DEC.md) so
that report_results.py can be run end to end before the real runs exist:

  run 900  calibration, both panels fixed side by side, panel A on the tracker mount
  runs 1-2 tracking, panel A on the tracker
  run 11   bench step D9: Wi-Fi off between uploads, 10 min lamp off, then the lamp positions
  run 12   bench step D9: lamp off, Wi-Fi kept on (consumption only)
  run 901  calibration, panel B on the tracker mount
  run 3    tracking, panel B on the tracker

with handling minutes (run 0) between runs. A lamp steps through
LAMP_POSITIONS during each run. The known "truth" is returned with the records
so the tests can check that the pipeline recovers it:

  - panel A gives PANEL_A times panel B's output;
  - the tracked INA219 channel reads CHANNEL_T times the fixed channel;
  - so a calibration run reads k = PANEL_A * CHANNEL_T with A on the mount and
    k = CHANNEL_T / PANEL_A with B on the mount;
  - true_gain[run] is the tracking gain of the light itself (no mismatch, no noise).

Standard library only.
"""
import math
import random
from datetime import datetime, timezone

LAMP_POSITIONS = (-45.0, -30.0, -15.0, 0.0, 15.0, 30.0, 45.0)   # lamp direction from the fixed panel's normal
P0_MW = 450.0             # panel B at normal incidence under the lamp, 15 ohm load
DIFFUSE = 0.15            # share of the light that does not depend on the angle (room light, reflections)
PANEL_A = 1.03            # panel A output / panel B output
CHANNEL_T = 1.01          # tracked INA219 channel gain / fixed channel gain
DEADBAND_DEG = 3.0        # tracker dead band
SERVO_S_PER_DEG = 0.5     # servo speed: 1 degree per 500 ms
NOISE = 0.004             # independent minute-to-minute noise per power channel
P_USE_MW = {              # consumption model of the simulated board at the 5 V feed
    "base_wifi_on": 285.0,    # awake, Wi-Fi associated, servo powered
    "base_wifi_off": 185.0,   # awake, radio off between uploads, servo powered
    "moving": 60.0,           # extra in a minute with a servo move
    "upload_wifi_on": 25.0,   # extra in an upload minute, radio already connected
    "upload_wifi_off": 140.0, # extra in an upload minute: connect, TLS, POST
    "noise": 3.0,
}
UPLOAD_EVERY_MIN = 5
SESSION = (    # run, panel on the tracker mount, kind, minutes, Wi-Fi kept on, label, lamp-off minutes first
    (900, "A", "cal", 35, True, "calibration, A on mount", 0),
    (1, "A", "track", 35, True, "A, 7 lamp positions", 0),
    (2, "A", "track", 35, True, "A, 7 lamp positions", 0),
    (11, "A", "track", 30, False, "Wi-Fi off between uploads, D9", 10),
    (12, "A", "track", 10, True, "lamp off, Wi-Fi kept on, D9", 10),
    (901, "B", "cal", 35, True, "calibration, B on mount", 0),
    (3, "B", "track", 35, True, "B, 7 lamp positions", 0),
)
IDLE_BETWEEN_MIN = 5
START = "2026-12-03 10:00"


def _start_s(text=START):
    return int(datetime.strptime(text, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).timestamp())


def _created_at(t_s):
    return datetime.fromtimestamp(t_s, timezone.utc).strftime("%Y-%m-%d %H:%M:%S +0000")


def _geo(err_deg):
    """Relative output of a panel whose normal is err_deg away from the lamp."""
    return DIFFUSE + (1 - DIFFUSE) * max(0.0, math.cos(math.radians(err_deg)))


def _mean_geo_during_move(err_start, move_s):
    """Mean relative output over one minute in which the panel closes an error of err_start in move_s seconds."""
    move_s = min(move_s, 60.0)
    n = 12
    ramp = sum(_geo(err_start * (1 - (i + 0.5) / n)) for i in range(n)) / n
    return (ramp * move_s + _geo(0.0) * (60.0 - move_s)) / 60.0


def simulate_session(seed=3, session=SESSION, start=START):
    """Returns (updates, truth).

    updates: bulk_update objects (contract 3.1): created_at 'YYYY-MM-DD HH:MM:SS +0000',
             field1..field8 as text, status. Unknown fields left out.
    truth:   {"k": {"A": .., "B": ..}, "true_gain": {run: fraction}, "labels": {run: text},
              "p_use": P_USE_MW, "panel_ratio": PANEL_A, "channel_ratio": CHANNEL_T}
    """
    rnd = random.Random("lab|%d" % seed)
    t = _start_s(start)
    seq = 1
    out = []
    panel_angle = 0.0
    truth = {"k": {"A": PANEL_A * CHANNEL_T, "B": CHANNEL_T / PANEL_A}, "true_gain": {}, "labels": {},
             "p_use": dict(P_USE_MW), "panel_ratio": PANEL_A, "channel_ratio": CHANNEL_T}
    drift = 1.0

    def record(state, run, panel, p_trk, p_fix, p_use, ang_panel, ang_sun):
        nonlocal seq
        u = {
            "created_at": _created_at(t),
            "field1": "%.1f" % max(0.0, p_trk),
            "field2": "%.1f" % max(0.0, p_fix),
            "field3": "%.1f" % max(0.0, p_use),
            "field4": "%.1f" % ang_panel,
            "field7": "%.3f" % (5.03 - 0.0002 * p_use),
            "field8": "%d" % seq,
            "status": "%s;r=%d;p=%s;e=0;s=1" % (state, run, panel),
        }
        if ang_sun is not None:
            u["field5"] = "%.1f" % ang_sun
        out.append(u)
        seq += 1

    def idle(minutes, panel):
        nonlocal t
        for _ in range(minutes):
            use = P_USE_MW["base_wifi_on"] + rnd.gauss(0, P_USE_MW["noise"])
            if (t // 60) % UPLOAD_EVERY_MIN == 0:
                use += P_USE_MW["upload_wifi_on"]
            room = 2.0 * (1 + rnd.gauss(0, 0.05))
            record("IDL", 0, panel, room * CHANNEL_T, room, use, panel_angle, None)
            t += 60

    for run, panel, kind, minutes, wifi_on, label, dark_min in session:
        truth["labels"][run] = label
        other = "B" if panel == "A" else "A"
        out_mount = P0_MW * (PANEL_A if panel == "A" else 1.0)
        out_other = P0_MW * (PANEL_A if other == "A" else 1.0)
        per_pos = max(1, (minutes - dark_min) // len(LAMP_POSITIONS))
        sum_trk_geo = sum_fix_geo = 0.0
        idle(IDLE_BETWEEN_MIN, panel)
        for _ in range(dark_min):                              # lamp off inside the run: room light only
            base = P_USE_MW["base_wifi_on" if wifi_on else "base_wifi_off"]
            use = base + rnd.gauss(0, P_USE_MW["noise"])
            if (t // 60) % UPLOAD_EVERY_MIN == 0:
                use += P_USE_MW["upload_wifi_on" if wifi_on else "upload_wifi_off"]
            room = 2.0 * (1 + rnd.gauss(0, 0.05))
            record("IDL", run, panel, room * out_mount / P0_MW * CHANNEL_T, room * out_other / P0_MW, use,
                   panel_angle, None)
            t += 60
        for m in range(minutes - dark_min):
            lamp = LAMP_POSITIONS[min(len(LAMP_POSITIONS) - 1, m // per_pos)]
            sun = lamp + rnd.gauss(0, 0.5)                     # the tracker's own estimate from the photodiodes
            drift = min(1.03, max(0.97, drift + rnd.gauss(0, 0.002)))   # lamp brightness, common to both panels
            err0 = lamp - panel_angle
            moved = abs(sun - panel_angle) > DEADBAND_DEG
            if moved:
                target = sun
                geo_trk = _mean_geo_during_move(err0, abs(target - panel_angle) * SERVO_S_PER_DEG)
                panel_angle = round(target)                    # the servo works in whole degrees
            else:
                geo_trk = _geo(err0)
            geo_fix = _geo(lamp)
            if kind == "cal":
                # both panels fixed side by side at 0 deg: same light, slightly different spot under the lamp
                spot = 1 + 0.01 * math.sin(math.radians(lamp))
                p_trk = out_mount * geo_fix * spot * drift * CHANNEL_T
                p_fix = out_other * geo_fix * drift
            else:
                p_trk = out_mount * geo_trk * drift * CHANNEL_T
                p_fix = out_other * geo_fix * drift
                sum_trk_geo += geo_trk
                sum_fix_geo += geo_fix
            p_trk *= 1 + rnd.gauss(0, NOISE)
            p_fix *= 1 + rnd.gauss(0, NOISE)
            base = P_USE_MW["base_wifi_on" if wifi_on else "base_wifi_off"]
            use = base + rnd.gauss(0, P_USE_MW["noise"])
            if moved:
                use += P_USE_MW["moving"]
            if (t // 60) % UPLOAD_EVERY_MIN == 0:
                use += P_USE_MW["upload_wifi_on" if wifi_on else "upload_wifi_off"]
            record("MOV" if moved else "TRK", run, panel, p_trk, p_fix, use, float(panel_angle), sun)
            t += 60
        if kind == "track" and sum_fix_geo > 0:
            truth["true_gain"][run] = sum_trk_geo / sum_fix_geo - 1
    idle(IDLE_BETWEEN_MIN, session[-1][1])
    return out, truth


def to_feeds(updates):
    """bulk_update objects -> feeds.json objects as ThingSpeak returns them (entry_id, ISO 'Z' times)."""
    feeds = []
    for i, u in enumerate(updates, 1):
        dt = datetime.strptime(u["created_at"], "%Y-%m-%d %H:%M:%S +0000")
        f = {"created_at": dt.strftime("%Y-%m-%dT%H:%M:%SZ"), "entry_id": i}
        for n in range(1, 9):
            f["field%d" % n] = u.get("field%d" % n)
        f["status"] = u.get("status")
        feeds.append(f)
    return feeds


if __name__ == "__main__":
    ups, tr = simulate_session()
    print("%d records; true gains: %s" % (len(ups), {r: round(100 * g, 2) for r, g in tr["true_gain"].items()}))
