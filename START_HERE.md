# Start here: EEE3035 Group 8, Active Solar Tracker

This public repository holds AM's data-link work for the Group 8 final report (submitted 11 Dec 2026): the Bluetooth data link in CO's tracker firmware, the gateway page and phone dashboard, the ThingSpeak analysis, the tests, and AM's AI-use records. It holds no keys and no measured data.

**Live:** [phone dashboard](https://amr-coding1.github.io/eee3035-active-solar-tracker/dashboard/) ([simulated demo](https://amr-coding1.github.io/eee3035-active-solar-tracker/dashboard/?demo=1)) · [Bluetooth gateway page](https://amr-coding1.github.io/eee3035-active-solar-tracker/ble/) · [project hub](https://amr-coding1.github.io/eee3035-active-solar-tracker/) · ThingSpeak [raw channel 3578277](https://thingspeak.mathworks.com/channels/3578277) and [results channel 3578278](https://thingspeak.mathworks.com/channels/3578278)

## Paths cited in the report (Appendix G.2)

| What | Where |
| --- | --- |
| Bluetooth build (E6 and the demonstration) | [`firmware/ble_transmission/`](firmware/ble_transmission/README.md): `transmission.h/.cpp`, `ble_uart.h/.cpp`, [`changes_to_chimdi_files.patch`](firmware/ble_transmission/changes_to_chimdi_files.patch); bench build in [`lab_3dec/`](firmware/ble_transmission/lab_3dec/README.md) with [`FLASH.md`](firmware/ble_transmission/lab_3dec/FLASH.md) |
| Wi-Fi build of 30 Nov (not used on the board) | [`firmware/integration_chimdi/`](firmware/integration_chimdi/INTEGRATION.md) |
| Gateway page and its tests | [`ble/`](ble/), [`ble/tests/`](ble/tests/) |
| Phone dashboard | [`dashboard/`](dashboard/README.md) |
| Nightly MATLAB job and charts | [`analysis/matlab/`](analysis/matlab/) |
| E6 comparison | [`analysis/py/e6_check.py`](analysis/py/e6_check.py), method in [`analysis/E6_CHECK.md`](analysis/E6_CHECK.md) |
| Data-host decision (Table G.3) | [`docs/decisions/data_host_matrix.md`](docs/decisions/data_host_matrix.md), [`data_host_matrix.py`](docs/decisions/data_host_matrix.py) |
| Appendix C1 and C2 (redacted AI transcripts) | [`docs/appendix_c/`](docs/appendix_c/) |
| AM's AI log entries (Appendix C, Section 5.5) | [`docs/AI_LOG_ENTRY_2026-11-13.md`](docs/AI_LOG_ENTRY_2026-11-13.md) to [`docs/AI_LOG_ENTRY_2026-12-11.md`](docs/AI_LOG_ENTRY_2026-12-11.md); full list in [`docs/README.md`](docs/README.md) |

## Other technical material

- [Data contract v1.5](docs/CONTRACT.md) · [set-up](docs/SETUP.md) · [V&V results](docs/VV_RESULTS.md) · [end-to-end results](tests/e2e/results/e2e_summary.md)
- [Data-link objectives, traceability and FMEA](docs/AM_OBJECTIVES_FMEA.md) · [data management plan v2](docs/DMP_v2.md)
- [Power budget and break-even](docs/energy/power_budget.md) · [net gain by month](docs/energy/net_gain_by_month.md) · [AM's report figures](docs/figures/AM_FIGURES.md)
- Earlier firmware: [whole-tracker firmware of 19 Nov](firmware/tracker/README.md) · [Wi-Fi data link](firmware/ast_datalink/) · [firmware overview](firmware/README.md) · [tests](firmware/TESTS.md)
- CO's firmware repository: https://github.com/Chimdi-O/Sun-Tracking-Solar-Panel (the code on the tracker)

## Privacy and clean-up (11 Dec 2026)

AM's prompts in the AI logs and in Appendix C1/C2 are replaced by one-line summaries; the unredacted record is available on request. Working notes that the report does not cite (team status notes, the marks playbook, draft minutes, bench cards and runbooks, research notes and AI reviews, AM's report plan, a build log) were removed from the current version on 11 Dec.

## Rules

- **Never commit keys or passwords.** Wi-Fi and ThingSpeak keys go in `secrets.h`, which git ignores.
- **Simulated data always carries `s=1`** and is labelled on every screen and export.
