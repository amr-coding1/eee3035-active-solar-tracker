# Current mode: channel 1 carries the panel current (5 Dec 2026)

**What changed.** The Bluetooth page has a new setting in "Forward to ThingSpeak":
*Panel quantity sent to ThingSpeak: current (mA) | power (mW)*.

| | field 1 | field 2 | field 3 |
|---|---|---|---|
| current (new default) | `ima` while tracking (`m=T`), mA | `ima` while fixed (`m=F`), mA | own use `use`, mW (unchanged) |
| power (as before) | `trk`, mW | `fix`, mW | own use `use`, mW |

Fields 4, 5, 7, 8 and the status text are the same in both. In current mode:

- The live tiles, the 10-minute chart and the minutes table show mA. The gain tile shows the
  **current gain = mean I tracked / mean I fixed − 1** over the last 10 minutes. The energy "net gain"
  is marked not applicable: a current is not an energy, and the own use (mW) cannot be taken off it.
- A minute is "dark" (state IDL) below 1 mA of panel current (Settings > Dark), not below 5 mW.
- A line with no `ima=`, or no `m=`, sends no field 1 or 2 (never the power in its place) and carries
  fault 1 or 2. The page shows a warning.
- The CSV keeps every column it had: `p_trk_mw`, `p_fix_mw` are always the power and `i_panel_ma`
  the current. One column is added at the end, `ts_panel_quantity` (`current_mA` or `power_mW`):
  what that minute was, or will be, sent as.
- The dashboard (`dashboard/config.js`, `PANEL_QUANTITY = 'current'`) labels fields 1–2 as mean panel
  current in mA, shows the current gain, and shows "n/a in current mode" for everything that needs
  panel energy (Wh, net gain, energy charts, energy-budget CSV, MATLAB check, panel A against B).

**Why.** Since 3 Dec the group takes the tracking gain from the panel current (about I_sc, linear in
light). The panel power is not linear in light under the lamp (15 Ω load: power goes with light
squared, so a power ratio squares the gain) and the INA219 power register steps in whole mW. On 4 Dec
a ×4 current mirror was put in front of the panel INA219: its bus voltage is now about 0 V, so its
"power" (bus V × I) reads about 0, and in power mode every minute would be sent as 0 mW and "dark".
Note: `ima` is what the INA219 reads, so about 4 × the panel current. A ratio of two such currents is
not changed by the ×4.

**Default.** If nobody has chosen: current when the board's lines carry `ima=`, power when they do not
(two-panel firmware, the demo). A choice made in the page is kept in that browser (localStorage); if
the browser refuses, it is used until the page is closed and the page says so.

**How to switch back.** Bluetooth page: choose "power (mW)". Dashboard: set `PANEL_QUANTITY = 'power'`
in `dashboard/config.js`, or open it with `?quantity=power` for one visit. Both must say the same.
Switch between runs, not during one: minutes already on ThingSpeak keep the unit they were sent with
(the CSV column says which), and the channel cannot tell mA from mW.

**To do by hand on ThingSpeak, channel 1 (3578277) > Channel Settings** (not done by this change):

- Field 1 name: `Panel current, tracking (mA)`
- Field 2 name: `Panel current, fixed (mA)`
- Field 3 stays the own use in mW.

Entries before the switch are powers in mW. Note the time of the switch (or clear the channel) before
any analysis of fields 1–2, and do not run the nightly MATLAB energy job or the energy
visualizations on current-mode data: they would add mA up as mW.

**Tests.** `node --test ble/tests/*.test.mjs` (new: `tests/quantity.test.mjs`),
`node ble/tests/browser_check.mjs` (Chrome + Playwright; has a single-panel board with `ima=`),
and in `dashboard/`: `node --test tests/metrics.test.mjs tests/api_config_exports.test.mjs` and
`node --test tests/browser.test.mjs`.
