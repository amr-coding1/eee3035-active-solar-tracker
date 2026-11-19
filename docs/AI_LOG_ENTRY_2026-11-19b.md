# AI interaction log — 19 Nov 2026, afternoon (AM, Group 8)

*Privacy note (11 Dec 2026): AM's prompts in this public copy are replaced by one-line summaries, his typed answers are paraphrased, and teammates' chat messages are paraphrased. The unredacted record is available on request.*

**Tool.** Claude (Anthropic), claude.ai with agent tools. Lead model Claude Opus 5.5; three background agents on Claude Fable 5.2 (DS-R001 servo research; dashboard, analysis and docs update; independent firmware review). Accessed 19 Nov 2026, about 14:10–18:00 UK time.

**Reference entry (adapt to the report's style).** Anthropic, "Claude" (Opus 5.5 and Fable 5.2), large language model, accessed 19 Nov 2026. [Online]. Available: https://claude.ai

## Prompt (summarised for privacy; it included messages forwarded from LA)

Asked how to explain the work to the team, whether everything built so far targets the Nano ESP32 and whether the BOM covers all the hardware; passed on LA's group-chat message about the Notion block diagram and choosing a subsystem, LA's question on why battery charge is monitored when the design uses a servo (DS-R001), and LA's request for a dedicated data-sending .h/.cpp file before the Wednesday test; then repeated the standing catch-up and build-it-end-to-end request.

The two pasted LA answers are in the WhatsApp chat (LA to AM, 19 Nov 12:10 and 12:40). The lead model's prompts to each agent and the agents' raw outputs are in the session transcript: export it from claude.ai for Appendix E (the module asks for raw outputs, not summaries).

## What the AI did

- Read (no edits): EPS - YR3SEM1 WhatsApp group (13–19 Nov) and AM's chat with LA; Notion (TESTING PHASE incl. block diagram and subsystem breakdowns, Minutes 19/11, Active Solar Tracker incl. the BOM); SurreyLearn home (no new announcements since 12 Nov); the GitHub repository; the earlier session notes and the Marks Playbook.
- Research agent (Fable 5.2): DS-R001 identity and specs from listings (DSpower part, very probably DFRobot SER0051), holding behaviour, Nano ESP32 pin map, LEDC on core 3.x, power-gating circuit.
- Built and tested (branch `servo-transmission-2026-11-19`): the tracker firmware `firmware/tracker` with `transmission.h/.cpp` (LA's request), `sensing`, `servo`, `control`, `main.cpp`, `config.h`; INA226/INA219 auto-detection; optional second consumption branch; portable, unit-tested logic for the sun estimate, servo sequence and tracking decisions; a closed-loop digital-twin test; PlatformIO project; field 7 renamed V_supply across firmware, dashboard, analysis and contract; servo wording for faults 7/8 and MOV; energy model with the servo; bench runbook for 25–26 Nov.
- Did not: type any password or API key, send any message, change the ThingSpeak MATLAB code, or edit teammates' Notion text.

## Challenges and corrections found during the session

1. The Notion block diagram (servo, power bank, four-channel INA219 board, no clock) does not match the BOM ordered on 17 Nov (worm gear + DRV8833, Waveshare manager + 18650, 3× INA226, DS3231). The servo, power bank and INA219 board are not on the BOM. The firmware was written to work with either sensor chip; the group must still say which parts are on the bench.
2. DS-R001 listings disagree (standby ≤ 10, ≤ 20 or ≤ 40 mA; stall torque 6, 8 or 9 kgf·cm; 180° or 300°). LA's figures "≤ 20 mA" and "1.25 kgf·cm" were not found on any page the agent could open. Treated as ranges until measured (M6–M8).
3. The servo has plastic spur gears and a slip clutch, so it probably does not hold the panel unpowered; switching it off between moves (needed for energy) must be tested first (M9).
4. A cosine-fit sun estimate is very sensitive to sensor mismatch at the ends of the arc (3 % mismatch gave up to 14° error in simulation); after flat-field calibration (1 %) it stays under 5°. Hence the `sun cal` commands.
5. Many power banks switch off below 50–100 mA, which clashes with light sleep (M13).
6. With the board awake the modelled consumption is 2.87 Wh/day, above the winter tracking gain: the sleep change is still needed for the energy result.

## Independent review of the firmware (agent on Claude Fable 5.2, not involved in writing it)

Eleven findings, ranked; what was done:

1. HIGH: diffuse light gave random "valid" directions (44 % of tries), so the panel would hunt about 350 times an hour. Fixed: a direction needs a beam above 30 mV and a contrast of 0.15 against the ambient level; a short gap no longer restarts the smoothing.
2. HIGH: the stall guard could not trip at the shipped 30°/s (moves are shorter than its 2.5 s window). Fixed: it now counts the energy above the pre-move level over each move and 1.5 s after, against 1.5 J + 0.06 J per degree; tested with the shipped settings for 5–90° jams.
3. HIGH (bench safety): the firmware started tracking at boot. Fixed: the servo stays off after every boot until `servo <deg>` or `servo auto` (`kStartTracking`).
4. MEDIUM/HIGH: stopping the PWM could cut the last pulse short. Fixed: duty 0, wait 25 ms, then release the pin; the supply stays on for 40 ms after the pulses stop.
5. MEDIUM: the trim could push past the ±50° limit. Fixed: the limit applies after the trim; the trim is limited to ±10°.
6. MEDIUM: a dead or stuck photodiode gave wrong "valid" angles. Fixed: the fit flags a poor match (misfit, negative ambient, direction far from the brightest sensor); fault 5 after 30 s. The estimator was rewritten as a fit over every direction, which also handles a narrower response (`kSunResponsePower`).
7. MEDIUM: the saved angle went stale after a stop or a reset mid-move. Fixed: a flag in flash says whether the last move ended cleanly; if not, the first move goes straight to its target.
8. MEDIUM: the wiring drawing charged a 1000 µF capacitor through the hard-switched MOSFET (inrush, possible reset). Fixed in the README: capacitor before the switch, slowed gate.
9. LOW/MEDIUM: a race when summing two consumption branches. Fixed: published once under one lock; the second branch no longer adds the calibration offset twice.
10. LOW: an INA260 or other TI die could be taken for an INA226. Fixed (die id 0x226x only). Not changed: `ina219_overflow()` stays unused (the firmware computes current from the shunt register), and a failed ID read on an INA226 resets it once (harmless, it is set up again).
11. LOW: `servo test` timing after 24.8 days, silent manual commands during a latched fault, a late loop making the ramp jump, STW never reported with the pot fitted. All fixed.

After the fixes: 215 host tests pass (4 new), both sketches compile with no warnings.

## Verification

- By the AI: 215 host unit tests (ASan/UBSan) incl. 20 new and a closed-loop twin; TSan; both sketches compile with 0 warnings in our files on core 3.3.12, the tracker also on 4.0.0 and with PlatformIO; end-to-end suite 129/129 with the new core; dashboard 32 + 9 tests; Python 110 tests; the independent review above.
- Not yet verified: anything on hardware (ADC readings, servo PWM and switch, I2C drivers, Wi-Fi/TLS, currents) until the 25–26 Nov bench session.
- By AM personally. Taken from the session record: AM's prompts, his answers to the AI's questions, what he approved, and the messages he sent.
  - Brought LA's 19 Nov messages (the Notion block diagram and the request to understand each part) into the session, and asked whether the build suits the Nano ESP32 and matches the BOM.
  - The branch built here was pushed to GitHub that evening, at AM's request (19 Nov evening entry).

## Adaptation (AM to complete)

For each output: accepted / changed / rejected, and why. Items: module split (transmission/sensing/servo/control); starter code for CO and CH (they own and may replace it); INA219 support; servo power switch; V_supply rename; deadband 5°, range ±45°, stow −45°; runbook W1–W8.
