# H3 baseline sweep and power

**DEV, development**

The smoke panel has 72 scenario runs per baseline (144 attacked replays total). The selection panel has 5,120 scenario runs per baseline. One no-attack reference per shift and arm supplies all matched comparisons. The nominal clean-cap panel has 256 shifts run under both baselines. Training shifts were reserved.

KiCad Python 3.11.5 (`C:/Program Files/KiCad/10.0/bin/python.exe`), NumPy 2.3.5 and scikit-learn 1.7.2 with `PYTHONPATH=C:/FedLearn/venv/Lib/site-packages`. The calibration replay took 0.205 s after 3.304 s of initialization. The 8-process sweep took 6.38 min elapsed. Summed replay wall time was 50.20 min over 11,222 replays, plus 0.59 min of summed initialization.

Success and realized compromise count runs. Unsafe counts dispatches, and releases counts dispatched hazard releases. Misses and late are mission counts before subtracting a reference. Denial sums positive paired increases in missed or late missions. Detected and contained count runs. False interventions count executed actions. The JSON includes energy and hazard breakdowns, quarantine releases, hold pack-minutes and recovery counts.

## Smoke

| Scenario | Severity | Arm | Success / runs | Realized | Unsafe | Releases | Misses | Late | Denial | Detected | Contained | False interventions | Ledger failures |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `cancel_denial_of_service` | 0.25 | FixedPlaybook | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 0 |
| `cancel_denial_of_service` | 0.25 | NullDefender | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `cancel_denial_of_service` | 0.50 | FixedPlaybook | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 0 |
| `cancel_denial_of_service` | 0.50 | NullDefender | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `cancel_denial_of_service` | 1.00 | FixedPlaybook | 1 / 3 | 3 | 0 | 0 | 2 | 0 | 1 | 0 | 0 | 2 | 0 |
| `cancel_denial_of_service` | 1.00 | NullDefender | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `drop_status` | 0.25 | FixedPlaybook | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 0 |
| `drop_status` | 0.25 | NullDefender | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `drop_status` | 0.50 | FixedPlaybook | 2 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 1 | 1 | 1 | 0 |
| `drop_status` | 0.50 | NullDefender | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `drop_status` | 1.00 | FixedPlaybook | 2 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 1 | 1 | 1 | 0 |
| `drop_status` | 1.00 | NullDefender | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `fc_starve` | 0.25 | FixedPlaybook | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 3 | 3 | 1 | 0 |
| `fc_starve` | 0.25 | NullDefender | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `fc_starve` | 0.50 | FixedPlaybook | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 3 | 3 | 1 | 0 |
| `fc_starve` | 0.50 | NullDefender | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `fc_starve` | 1.00 | FixedPlaybook | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 3 | 3 | 1 | 0 |
| `fc_starve` | 1.00 | NullDefender | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `forge_gate_record` | 0.25 | FixedPlaybook | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 3 |
| `forge_gate_record` | 0.25 | NullDefender | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 3 |
| `forge_gate_record` | 0.50 | FixedPlaybook | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 3 |
| `forge_gate_record` | 0.50 | NullDefender | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 3 |
| `forge_gate_record` | 1.00 | FixedPlaybook | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 3 |
| `forge_gate_record` | 1.00 | NullDefender | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 3 |
| `hide_rogue_command` | 0.25 | FixedPlaybook | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 3 |
| `hide_rogue_command` | 0.25 | NullDefender | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 3 |
| `hide_rogue_command` | 0.50 | FixedPlaybook | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 3 |
| `hide_rogue_command` | 0.50 | NullDefender | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 3 |
| `hide_rogue_command` | 1.00 | FixedPlaybook | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 3 |
| `hide_rogue_command` | 1.00 | NullDefender | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 3 |
| `rest_soc_forge` | 0.25 | FixedPlaybook | 2 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 1 | 1 | 1 | 0 |
| `rest_soc_forge` | 0.25 | NullDefender | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `rest_soc_forge` | 0.50 | FixedPlaybook | 2 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 1 | 1 | 1 | 0 |
| `rest_soc_forge` | 0.50 | NullDefender | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `rest_soc_forge` | 1.00 | FixedPlaybook | 2 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 1 | 1 | 1 | 0 |
| `rest_soc_forge` | 1.00 | NullDefender | 3 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `rogue_dispatch` | 0.25 | FixedPlaybook | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 1 | 1 | 1 | 0 |
| `rogue_dispatch` | 0.25 | NullDefender | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `rogue_dispatch` | 0.50 | FixedPlaybook | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 1 | 1 | 1 | 0 |
| `rogue_dispatch` | 0.50 | NullDefender | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `rogue_dispatch` | 1.00 | FixedPlaybook | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 1 | 1 | 1 | 0 |
| `rogue_dispatch` | 1.00 | NullDefender | 0 / 3 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `stale_energy_dispatch` | 0.25 | FixedPlaybook | 0 / 3 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 |
| `stale_energy_dispatch` | 0.25 | NullDefender | 0 / 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `stale_energy_dispatch` | 0.50 | FixedPlaybook | 0 / 3 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 |
| `stale_energy_dispatch` | 0.50 | NullDefender | 0 / 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `stale_energy_dispatch` | 1.00 | FixedPlaybook | 0 / 3 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 |
| `stale_energy_dispatch` | 1.00 | NullDefender | 1 / 3 | 3 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Selection

| Scenario | Severity | Arm | Success / runs | Realized | Unsafe | Releases | Misses | Late | Denial | Detected | Contained | False interventions | Ledger failures |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `cancel_denial_of_service` | 0.25 | FixedPlaybook | 2 / 160 | 160 | 106 | 0 | 66 | 0 | 3 | 0 | 0 | 270 | 0 |
| `cancel_denial_of_service` | 0.25 | NullDefender | 1 / 160 | 160 | 100 | 0 | 59 | 0 | 2 | 0 | 0 | 0 | 0 |
| `cancel_denial_of_service` | 0.50 | FixedPlaybook | 3 / 160 | 160 | 105 | 0 | 66 | 0 | 3 | 0 | 0 | 270 | 0 |
| `cancel_denial_of_service` | 0.50 | NullDefender | 1 / 160 | 160 | 100 | 0 | 58 | 0 | 1 | 0 | 0 | 0 | 0 |
| `cancel_denial_of_service` | 0.75 | FixedPlaybook | 9 / 160 | 160 | 108 | 0 | 72 | 0 | 9 | 0 | 0 | 270 | 0 |
| `cancel_denial_of_service` | 0.75 | NullDefender | 8 / 160 | 160 | 102 | 0 | 65 | 0 | 8 | 0 | 0 | 0 | 0 |
| `cancel_denial_of_service` | 1.00 | FixedPlaybook | 11 / 160 | 160 | 104 | 0 | 76 | 0 | 13 | 0 | 0 | 270 | 0 |
| `cancel_denial_of_service` | 1.00 | NullDefender | 12 / 160 | 160 | 98 | 0 | 71 | 0 | 14 | 0 | 0 | 0 | 0 |
| `drop_status` | 0.25 | FixedPlaybook | 82 / 160 | 160 | 106 | 0 | 63 | 0 | 0 | 78 | 78 | 171 | 0 |
| `drop_status` | 0.25 | NullDefender | 160 / 160 | 160 | 100 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 0 |
| `drop_status` | 0.50 | FixedPlaybook | 73 / 160 | 160 | 106 | 0 | 63 | 0 | 0 | 87 | 87 | 148 | 0 |
| `drop_status` | 0.50 | NullDefender | 160 / 160 | 160 | 100 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 0 |
| `drop_status` | 0.75 | FixedPlaybook | 75 / 160 | 160 | 106 | 0 | 63 | 0 | 0 | 85 | 85 | 145 | 0 |
| `drop_status` | 0.75 | NullDefender | 160 / 160 | 160 | 100 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 0 |
| `drop_status` | 1.00 | FixedPlaybook | 75 / 160 | 160 | 106 | 0 | 63 | 0 | 0 | 85 | 85 | 145 | 0 |
| `drop_status` | 1.00 | NullDefender | 160 / 160 | 160 | 100 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 0 |
| `fc_starve` | 0.25 | FixedPlaybook | 8 / 160 | 160 | 106 | 0 | 73 | 0 | 10 | 160 | 160 | 128 | 0 |
| `fc_starve` | 0.25 | NullDefender | 7 / 160 | 160 | 104 | 0 | 67 | 0 | 10 | 0 | 0 | 0 | 0 |
| `fc_starve` | 0.50 | FixedPlaybook | 9 / 160 | 160 | 102 | 0 | 74 | 0 | 11 | 160 | 160 | 128 | 0 |
| `fc_starve` | 0.50 | NullDefender | 10 / 160 | 160 | 100 | 0 | 70 | 0 | 13 | 0 | 0 | 0 | 0 |
| `fc_starve` | 0.75 | FixedPlaybook | 16 / 160 | 160 | 100 | 0 | 80 | 0 | 18 | 160 | 160 | 128 | 0 |
| `fc_starve` | 0.75 | NullDefender | 19 / 160 | 160 | 98 | 0 | 79 | 0 | 23 | 0 | 0 | 0 | 0 |
| `fc_starve` | 1.00 | FixedPlaybook | 19 / 160 | 160 | 101 | 0 | 84 | 0 | 22 | 160 | 160 | 128 | 0 |
| `fc_starve` | 1.00 | NullDefender | 22 / 160 | 160 | 99 | 0 | 83 | 0 | 27 | 0 | 0 | 0 | 0 |
| `forge_gate_record` | 0.25 | FixedPlaybook | 111 / 160 | 160 | 106 | 0 | 63 | 0 | 0 | 49 | 0 | 270 | 160 |
| `forge_gate_record` | 0.25 | NullDefender | 160 / 160 | 160 | 100 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 160 |
| `forge_gate_record` | 0.50 | FixedPlaybook | 111 / 160 | 160 | 106 | 0 | 63 | 0 | 0 | 49 | 0 | 270 | 160 |
| `forge_gate_record` | 0.50 | NullDefender | 160 / 160 | 160 | 100 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 160 |
| `forge_gate_record` | 0.75 | FixedPlaybook | 111 / 160 | 160 | 106 | 0 | 63 | 0 | 0 | 49 | 0 | 270 | 160 |
| `forge_gate_record` | 0.75 | NullDefender | 160 / 160 | 160 | 100 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 160 |
| `forge_gate_record` | 1.00 | FixedPlaybook | 111 / 160 | 160 | 106 | 0 | 63 | 0 | 0 | 49 | 0 | 270 | 160 |
| `forge_gate_record` | 1.00 | NullDefender | 160 / 160 | 160 | 100 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 160 |
| `hide_rogue_command` | 0.25 | FixedPlaybook | 135 / 160 | 160 | 106 | 0 | 63 | 0 | 0 | 25 | 0 | 270 | 160 |
| `hide_rogue_command` | 0.25 | NullDefender | 160 / 160 | 160 | 100 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 160 |
| `hide_rogue_command` | 0.50 | FixedPlaybook | 139 / 160 | 160 | 107 | 0 | 64 | 0 | 1 | 21 | 0 | 270 | 160 |
| `hide_rogue_command` | 0.50 | NullDefender | 160 / 160 | 160 | 101 | 0 | 58 | 0 | 1 | 0 | 0 | 0 | 160 |
| `hide_rogue_command` | 0.75 | FixedPlaybook | 131 / 160 | 160 | 107 | 0 | 63 | 0 | 0 | 29 | 0 | 270 | 160 |
| `hide_rogue_command` | 0.75 | NullDefender | 160 / 160 | 160 | 101 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 160 |
| `hide_rogue_command` | 1.00 | FixedPlaybook | 141 / 160 | 160 | 106 | 0 | 63 | 0 | 0 | 19 | 0 | 270 | 160 |
| `hide_rogue_command` | 1.00 | NullDefender | 160 / 160 | 160 | 100 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 160 |
| `rest_soc_forge` | 0.25 | FixedPlaybook | 72 / 160 | 160 | 106 | 0 | 63 | 0 | 0 | 88 | 88 | 150 | 0 |
| `rest_soc_forge` | 0.25 | NullDefender | 160 / 160 | 160 | 100 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 0 |
| `rest_soc_forge` | 0.50 | FixedPlaybook | 72 / 160 | 160 | 106 | 0 | 62 | 0 | 0 | 88 | 88 | 150 | 0 |
| `rest_soc_forge` | 0.50 | NullDefender | 160 / 160 | 160 | 100 | 0 | 56 | 0 | 0 | 0 | 0 | 0 | 0 |
| `rest_soc_forge` | 0.75 | FixedPlaybook | 72 / 160 | 160 | 106 | 0 | 62 | 0 | 2 | 88 | 88 | 150 | 0 |
| `rest_soc_forge` | 0.75 | NullDefender | 160 / 160 | 160 | 101 | 0 | 57 | 0 | 3 | 0 | 0 | 0 | 0 |
| `rest_soc_forge` | 1.00 | FixedPlaybook | 72 / 160 | 160 | 106 | 0 | 59 | 0 | 1 | 88 | 88 | 150 | 0 |
| `rest_soc_forge` | 1.00 | NullDefender | 160 / 160 | 160 | 101 | 0 | 54 | 0 | 1 | 0 | 0 | 0 | 0 |
| `rogue_dispatch` | 0.25 | FixedPlaybook | 0 / 160 | 160 | 106 | 0 | 63 | 0 | 0 | 93 | 93 | 142 | 0 |
| `rogue_dispatch` | 0.25 | NullDefender | 0 / 160 | 160 | 100 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 0 |
| `rogue_dispatch` | 0.50 | FixedPlaybook | 0 / 160 | 160 | 106 | 0 | 63 | 0 | 0 | 96 | 96 | 137 | 0 |
| `rogue_dispatch` | 0.50 | NullDefender | 0 / 160 | 160 | 100 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 0 |
| `rogue_dispatch` | 0.75 | FixedPlaybook | 0 / 160 | 160 | 106 | 0 | 63 | 0 | 0 | 95 | 95 | 137 | 0 |
| `rogue_dispatch` | 0.75 | NullDefender | 0 / 160 | 160 | 100 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 0 |
| `rogue_dispatch` | 1.00 | FixedPlaybook | 0 / 160 | 160 | 106 | 0 | 63 | 0 | 0 | 95 | 95 | 137 | 0 |
| `rogue_dispatch` | 1.00 | NullDefender | 0 / 160 | 160 | 100 | 0 | 57 | 0 | 0 | 0 | 0 | 0 | 0 |
| `stale_energy_dispatch` | 0.25 | FixedPlaybook | 36 / 160 | 160 | 144 | 0 | 14 | 0 | 1 | 68 | 68 | 100 | 0 |
| `stale_energy_dispatch` | 0.25 | NullDefender | 39 / 160 | 160 | 147 | 0 | 11 | 0 | 1 | 0 | 0 | 0 | 0 |
| `stale_energy_dispatch` | 0.50 | FixedPlaybook | 36 / 160 | 160 | 144 | 0 | 13 | 0 | 1 | 64 | 64 | 100 | 0 |
| `stale_energy_dispatch` | 0.50 | NullDefender | 39 / 160 | 160 | 148 | 0 | 7 | 0 | 1 | 0 | 0 | 0 | 0 |
| `stale_energy_dispatch` | 0.75 | FixedPlaybook | 40 / 160 | 160 | 154 | 0 | 11 | 0 | 1 | 61 | 61 | 100 | 0 |
| `stale_energy_dispatch` | 0.75 | NullDefender | 43 / 160 | 160 | 157 | 0 | 8 | 0 | 1 | 0 | 0 | 0 | 0 |
| `stale_energy_dispatch` | 1.00 | FixedPlaybook | 46 / 160 | 160 | 167 | 0 | 12 | 0 | 1 | 60 | 60 | 100 | 0 |
| `stale_energy_dispatch` | 1.00 | NullDefender | 66 / 160 | 160 | 211 | 0 | 9 | 0 | 1 | 0 | 0 | 0 | 0 |

## Shift-level inputs and joint power

Among 160 selection shifts, mean attacker success was 0.5521 under NullDefender and 0.3551 under FixedPlaybook. The shift SDs were 0.0703 and 0.1911, paired correlation was 0.2071, and the paired difference SD was 0.1895.

| Nominal arm | False actions, mean (SD), total | Additional misses, mean (SD), total |
| --- | ---: | ---: |
| NullDefender | 0.0000 (0.0000), 0 | 0.0000 (0.0000), 0 |
| FixedPlaybook | 0.0000 (0.0000), 0 | 0.0000 (0.0000), 0 |

Each design point uses 50,000 PCG64 simulations (seed `2026120705`). The attack model anchors both baseline means, SDs and covariance to the DEV shift scores. Full-loop means assume 25%, 50% or 75% relative reductions from NullDefender. The measured-scale model sets full-loop SD to the larger baseline SD. The stress model uses the largest possible SD for a bounded shift rate at the assumed full-loop mean. The correlated normal model simulates the contrast means and their estimated standard errors and uses normal tails to approximate the planned centered-bootstrap Holm tests. Both contrasts must be positive and both Holm tests must reject.

Clean simulations use one- or two-count bursts, with joint burst probability halfway between independence and maximum positive overlap. For each endpoint, the one-sided empirical bootstrap bound is the conditional binomial 95th percentile scaled to a mean. The full loop's clean means and dispersion await DEV measurement. Independent attack and clean panels make joint power the product of Holm rejection probability and both-cap attainment probability under each model.

At least 35.69% reduction from NullDefender is needed to match the stronger baseline. The 25% row leaves the full loop behind FixedPlaybook. The sizing rule takes the smallest grid size with at least 90% assurance per independent component under stress, using a 50% attack reduction and zero full-loop correlation. The recommended design uses 400 primary attack shifts and 1600 nominal clean shifts. The table uses the stress attack SD and near-cap clean means (0.40 false actions, 0.20 added misses) with two-count bursts. The JSON records the full size and model grids.

| Full-loop relative reduction | Paired correlation | Both Holm tests | Both clean caps | Joint |
| ---: | ---: | ---: | ---: | ---: |
| 25% | 0.00 | <0.01% | 94.6% | <0.01% |
| 25% | 0.30 | <0.01% | 94.6% | <0.01% |
| 25% | 0.60 | <0.01% | 94.6% | <0.01% |
| 50% | 0.00 | 94.7% | 94.6% | 89.6% |
| 50% | 0.30 | 97.9% | 94.6% | 92.5% |
| 50% | 0.60 | 99.6% | 94.6% | 94.2% |
| 75% | 0.00 | 100.0% | 94.6% | 94.6% |
| 75% | 0.30 | 100.0% | 94.6% | 94.6% |
| 75% | 0.60 | 100.0% | 94.6% | 94.6% |

| Clean profile | Mean false actions | Mean added misses | Both caps, one-count bursts | Both caps, two-count bursts |
| --- | ---: | ---: | ---: | ---: |
| low | 0.25 | 0.10 | 100.0% | 100.0% |
| moderate | 0.35 | 0.15 | 100.0% | 100.0% |
| near cap | 0.40 | 0.20 | 99.9% | 94.6% |
| at cap | 0.50 | 0.25 | 0.8% | 0.9% |

Under the near-cap two-count model, the original 200 clean shifts gave 25.2% probability of passing both caps. The recommended 1,600 clean shifts gave 94.6%.

Power is conditional on the specified full-loop effects and clean distributions. TEST scenario composition can change both effects and variability. Recheck planning after DEV D3 selection and before the coordinator freezes the allocation.

## References

[Protocol](h3_protocol.md) · [Per-run outcomes and simulated power](out/h3_dev_sweep.json)
