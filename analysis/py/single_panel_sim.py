#!/usr/bin/env python3
"""
single_panel_sim.py - simulated ONE-panel lamp session with known truth (tests and the worked example only).

NOT measured data. Every line carries s=1, every CSV row sim=1 and the serial log starts with
"# SIMULATED", so single_panel_results.py marks every output SIMULATED.

Session (run ids as on the lab card of 3 Dec 2026):
  900            lamp reference: lamp at position 0, panel fixed flat (start and end of the session)
  101..107       panel fixed flat, lamp at -45..+45 deg in 15 deg steps
  201..207       panel tracking, same lamp positions
  910, 911, 912  own use: idle with the page connected / idle, page disconnected / tracking a swept lamp
  501..507, 601..607  optional: fixed / tracking with the load replaced by a short (isc=True)
  0              handling (between phases)
Sweep 1 is fixed then tracking, sweep 2 tracking then fixed.

Model (deliberately the awkward case of a fixed resistor load in dim light):
  relative light on the panel   g = d + (1 - d) cos(angle between lamp and panel normal)
  panel power into the load     P = P0 * g^2 * L(t)          (power ~ irradiance squared)
  lamp output                   L(t) rises linearly by `drift` between the two reference runs
`d` (the share of light that does not depend on the angle) is solved so that the noise-free gain
sum(P_track) / sum(P_fixed) - 1 over the positions equals `true_gain` exactly.

Standard library only.
"""
import math
import random
from datetime import datetime, timezone

POSITIONS = {1: -45.0, 2: -30.0, 3: -15.0, 4: 0.0, 5: 15.0, 6: 30.0, 7: 45.0}
P0_MW = 450.0
LEVEL = 83                 # servo value where the panel is flat (CO's code starts the servo there)
START = "2026-12-03 10:00"
BOOT = "51A0D3C7"
NOISE_PANEL = 0.005        # minute-to-minute, relative
USE_SPLIT = {"ard": 100.0 / 120.0, "mot": 19.4 / 120.0, "sen": 0.6 / 120.0}   # share of the idle own use
EXTRA_MOVING_MW = 60.0     # added to the servo in a minute with a move
SAVED_DISCONNECTED_MW = 15.0   # the Nano draws this much less with the page disconnected (run 911)
ISC_MA = 170.0             # short-circuit current at normal incidence under the lamp
R_RESIDUAL_OHM = 0.25      # resistance left between the INA219 bus pin and ground with the short fitted
NOISE_USE = {"ard": 1.5, "mot": 1.0, "sen": 0.05}


def xor_checksum(text):
    x = 0
    for ch in text:
        x ^= ord(ch) & 0xFF
    return x


def with_checksum(body):
    return "%s*%02X" % (body, xor_checksum(body))


def _solve_diffuse(true_gain, angles):
    def gain(d):
        return len(angles) / sum((d + (1 - d) * math.cos(math.radians(a))) ** 2 for a in angles) - 1
    if not 0 < true_gain <= gain(0.0):
        raise ValueError("true_gain must be in (0, %.4f] for these lamp positions" % gain(0.0))
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if gain(mid) > true_gain:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def schedule(minutes_per_pos=4, ref_min=4, state_min=5, sweeps=2, order="alternate", isc=False):
    """List of (run, minutes). order: 'alternate' = F,T then T,F ...; 'fixed_first' = F,T every sweep."""
    fixed = [(100 + p, minutes_per_pos) for p in sorted(POSITIONS)]
    track = [(200 + p, minutes_per_pos) for p in sorted(POSITIONS)]
    out = [(0, 2), (900, ref_min), (0, 1)]
    for k in range(sweeps):
        first, second = (fixed, track) if (order == "fixed_first" or k % 2 == 0) else (track, fixed)
        out += first + [(0, 1)] + second + [(0, 1)]
        if k == 0:
            out += [(910, state_min), (911, state_min), (912, state_min), (0, 1)]
    out += [(900, ref_min), (0, 1)]
    if isc:
        for p in sorted(POSITIONS):
            out += [(500 + p, 3), (600 + p, 3)]
        out += [(0, 1)]
    return out


def simulate(seed=1, true_gain=0.30, p_use_mw=120.0, drift=0.01, minutes_per_pos=4, sweeps=2, order="alternate",
             faults=False, sched=None, isc=False):
    """Returns (minutes, truth). minutes: list of dicts, one per logged minute (see _minute below)."""
    rnd = random.Random("single|%d" % seed)
    angles = [POSITIONS[p] for p in sorted(POSITIONS)]
    d = _solve_diffuse(true_gain, angles)
    sched = sched or schedule(minutes_per_pos=minutes_per_pos, sweeps=sweeps, order=order, isc=isc)
    # lamp drift: linear in time, 1.0 at the centre of the first reference run, 1 + drift at the centre of the last
    t0 = t1 = None
    t = 0
    for run, mins in sched:
        if run == 900:
            c = t + (mins + 1) / 2.0                 # centre of the minutes that are used (the first is trimmed)
            t0 = c if t0 is None else t0
            t1 = c
        t += mins
    span = (t1 - t0) if (t0 is not None and t1 > t0) else 1.0

    def lamp(tm):
        return 1.0 + drift * (tm + 0.5 - (t0 or 0.0)) / span

    def g(angle):
        return d + (1 - d) * max(0.0, math.cos(math.radians(angle)))

    use0 = {k: p_use_mw * v for k, v in USE_SPLIT.items()}
    out = []
    seq = 0
    tm = 0
    for run, mins in sched:
        fam, pos = run // 100, run % 100
        for i in range(mins):
            seq += 1
            first = i == 0
            mode = "T" if (fam in (2, 6) or run == 912) else "F"
            lamp_angle = POSITIONS.get(pos, 0.0) if fam in (1, 2, 5, 6) else 0.0
            moved = False
            if run == 0:
                panel = 2.0 * (1 + rnd.gauss(0, 0.05))                 # lamp being handled: room light
                mode = "F"
                srv = LEVEL
            elif fam == 2:
                moved = first                                           # the slew to the new lamp position
                rel = (0.5 * g(15.0) ** 2 + 0.5) if first else 1.0      # part of the first minute off the lamp
                panel = P0_MW * rel * lamp(tm) * (1 + rnd.gauss(0, NOISE_PANEL))
                srv = LEVEL + int(round(lamp_angle))
            elif fam in (5, 6):                                         # shorted: P = I^2 R_residual, I ~ light
                rel_i = (1.0 if fam == 6 else g(lamp_angle)) * (0.9 if first else 1.0)
                i_ma = ISC_MA * rel_i * math.sqrt(lamp(tm)) * (1 + rnd.gauss(0, NOISE_PANEL))
                panel = (i_ma / 1000.0) ** 2 * R_RESIDUAL_OHM * 1000.0
                moved = first and fam == 6
                srv = LEVEL + (int(round(lamp_angle)) if fam == 6 else 0)
            elif run in (900, 910, 911) or fam == 1:
                rel = g(lamp_angle) ** 2
                if first:
                    rel *= 0.8                                          # the lamp is still being moved
                panel = P0_MW * rel * lamp(tm) * (1 + rnd.gauss(0, NOISE_PANEL))
                srv = LEVEL
            else:                                                       # 912: tracking a slowly swept lamp
                panel = P0_MW * 0.97 * lamp(tm) * (1 + rnd.gauss(0, 4 * NOISE_PANEL))
                moved = True
                srv = LEVEL + (-40 + 20 * i) % 90 - 45
            use = {k: use0[k] + rnd.gauss(0, NOISE_USE[k]) for k in use0}
            if moved:
                use["mot"] += EXTRA_MOVING_MW
            if run == 911:
                use["ard"] -= SAVED_DISCONNECTED_MW
            out.append({"seq": seq, "up": 60.0 * tm + 0.1, "n": 600 + rnd.randint(-4, 4), "mode": mode,
                        "panel": panel, "ard": use["ard"], "mot": use["mot"], "sen": max(0.0, use["sen"]),
                        "V": 5.0 - 0.0002 * sum(use.values()), "sun": LEVEL + int(round(lamp_angle)), "srv": srv,
                        "mov": 1 if moved else 0, "run": run, "tmin": tm})
            tm += 1
    if faults:                                   # one short minute (few readings): must be flagged, not used
        for m in out:
            if m["run"] == 203 and m["mov"] == 0:
                m["n"] = 140
                m["panel"] *= 0.7
                break
    truth = {
        "gain": true_gain, "drift": drift, "diffuse": d,
        "p_use_mw": {"idle": p_use_mw, "moving": p_use_mw + EXTRA_MOVING_MW,
                     "disconnected": p_use_mw - SAVED_DISCONNECTED_MW, "tracking": p_use_mw},
        "isc_gain": len(angles) / sum(g(a) for a in angles) - 1,
        "split_idle_mw": use0,
        "fixed_mw": {POSITIONS[p]: P0_MW * g(POSITIONS[p]) ** 2 for p in POSITIONS},
        "track_mw": {POSITIONS[p]: P0_MW for p in POSITIONS},
    }
    return out, truth


def to_m_lines(minutes, boot=BOOT, corrupt_seq=None):
    """Board lines as the Bluetooth page receives them (firmware/ble_transmission/lab_3dec), s=1 added."""
    lines = []
    for m in minutes:
        key = "trk" if m["mode"] == "T" else "fix"
        body = ("M boot=%s seq=%d up=%.1f n=%d %s=%.1f ard=%.1f mot=%.1f sen=%.2f use=%.1f V=%.3f sun=%d srv=%d "
                "mov=%d m=%s run=%d p=A s=1" % (boot, m["seq"], m["up"], m["n"], key, m["panel"], m["ard"], m["mot"],
                                               m["sen"], m["ard"] + m["mot"] + m["sen"], m["V"], m["sun"], m["srv"],
                                               m["mov"], m["mode"], m["run"]))
        line = with_checksum(body)
        if corrupt_seq is not None and m["seq"] == corrupt_seq:
            line = line.replace("ard=", "ard=9", 1)                     # a damaged line: the checksum fails
        lines.append(line)
    return lines


def _iso(tmin, start=START):
    t0 = datetime.strptime(start, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).timestamp()
    return datetime.fromtimestamp(t0 + 60 * tmin, timezone.utc)


PAGE_HEADER = ("created_at_utc,time_uk,entry_id,seq,p_trk_mw,p_fix_mw,p_use_mw,ang_panel_deg,ang_sun_deg,temp_c,"
               "v_supply_v,state,run,panel,fault,sim,status,boot,uptime_s,n_readings,p_ard_mw,p_mot_mw,sun_raw,"
               "servo_raw,forwarded,p_sen_mw,mode,moved")


def to_page_csv(minutes, boot=BOOT):
    """The Bluetooth page's CSV export: the columns of ble/protocol.js plus p_sen_mw, mode, moved."""
    rows = [PAGE_HEADER]
    for m in minutes:
        dt = _iso(m["tmin"])
        trk = "%.1f" % m["panel"] if m["mode"] == "T" else ""
        fix = "%.1f" % m["panel"] if m["mode"] == "F" else ""
        use = m["ard"] + m["mot"] + m["sen"]
        state = "MOV" if m["mov"] else "TRK"
        status = "%s;r=%d;p=A;e=0;b=%s;m=%s;s=1" % (state, m["run"], boot, m["mode"])
        rows.append(",".join([dt.strftime("%Y-%m-%dT%H:%M:%SZ"), dt.strftime("%Y-%m-%d %H:%M:%S"), "", str(m["seq"]),
                              trk, fix, "%.1f" % use, "%.1f" % (m["srv"] - LEVEL), "%.1f" % (m["sun"] - LEVEL), "",
                              "%.3f" % m["V"], state, str(m["run"]), "A", "0", "1", status, boot, "%.1f" % m["up"],
                              str(m["n"]), "%.1f" % m["ard"], "%.1f" % m["mot"], str(m["sun"]), str(m["srv"]), "1",
                              "%.2f" % m["sen"], m["mode"], str(m["mov"])]))
    return "\n".join(rows) + "\n"


def to_thingspeak_csv(minutes, boot=BOOT):
    """ThingSpeak channel-1 CSV export (Export recent data): no Nano / servo / sensing split, no n."""
    rows = ["created_at,entry_id,field1,field2,field3,field4,field5,field6,field7,field8,latitude,longitude,"
            "elevation,status"]
    for i, m in enumerate(minutes, 1):
        dt = _iso(m["tmin"])
        trk = "%.1f" % m["panel"] if m["mode"] == "T" else ""
        fix = "%.1f" % m["panel"] if m["mode"] == "F" else ""
        status = "%s;r=%d;p=A;e=0;b=%s;m=%s;s=1" % ("MOV" if m["mov"] else "TRK", m["run"], boot, m["mode"])
        rows.append(",".join([dt.strftime("%Y-%m-%d %H:%M:%S UTC"), str(i), trk, fix,
                              "%.1f" % (m["ard"] + m["mot"] + m["sen"]), "%.1f" % (m["srv"] - LEVEL),
                              "%.1f" % (m["sun"] - LEVEL), "", "%.3f" % m["V"], str(m["seq"]), "", "", "", status]))
    return "\n".join(rows) + "\n"


def to_serial_log(minutes, sample_ms=100, timestamps=True, seed=1, start="10:00:00"):
    """Raw serial log of CO's firmware (PowerMonitor::takeReading every sample_ms), with '# run N' marker lines.

    Each minute's samples scatter around the minute mean; 'Sensor Readings' and 'Sun_angle' lines are interleaved.
    """
    rnd = random.Random("serial|%d" % seed)
    h, mi, s = (int(x) for x in start.split(":"))
    t_ms = ((h * 60 + mi) * 60 + s) * 1000
    per_min = int(60000 / sample_ms)
    out = ["# SIMULATED serial log - not a measurement"]

    def stamp():
        if not timestamps:
            return ""
        sec, ms = divmod(t_ms, 1000)
        return "%02d:%02d:%02d.%03d -> " % (sec // 3600 % 24, sec // 60 % 60, sec % 60, ms)

    last_run = last_sun = None
    for m in minutes:
        if m["run"] != last_run:
            out.append("%s# run %d" % (stamp(), m["run"]))
            last_run = m["run"]
        for i in range(per_min):
            if m["sun"] != last_sun:
                out.append("%sSun_angle: %d" % (stamp(), m["sun"]))
                last_sun = m["sun"]
            if i % 10 == 0:
                out.append("%sSensor Readings: %d %d %d %d" % (stamp(), rnd.randint(100, 900), rnd.randint(100, 900),
                                                              rnd.randint(100, 900), rnd.randint(100, 900)))
            out.append("%s Panel: %.2f  Motor:%.2f  Tracking System: %.2f  Arduino: %.2f" % (
                stamp(), m["panel"] * (1 + rnd.gauss(0, 0.01)), m["mot"] + rnd.gauss(0, 2.0),
                max(0.0, m["sen"] + rnd.gauss(0, 0.1)), m["ard"] + rnd.gauss(0, 3.0)))
            t_ms += sample_ms
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    mins, tr = simulate()
    print("%d minutes; true gain %.1f %%; diffuse share %.4f" % (len(mins), 100 * tr["gain"], tr["diffuse"]))
