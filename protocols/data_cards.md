# P1 data acquisition audit

The audit script reads the three named external sources and generates the full inventory and mission index. Run it with `python -I analysis/cpd/p1_audit.py`. P1 parsed telemetry and decoded CAN rows for DEV only. For proposed TEST, the audit is limited to file integrity checks and publisher metadata. The split proposals remain unfrozen. [Audit script](p1_audit.py) · [Full inventory and mission index](out/p1_audit.json)

## CMU eVTOL Battery Dataset

Alexander Bills, Shashank Sripad, Leif Fredericks, Matthew Guttenberg, Devin Charles, Evan Frank and Venkat Viswanathan. *eVTOL Battery Dataset*, figshare, version 3. DOI 10.1184/R1/14226830.v3. The files are as downloaded. [Dataset](https://doi.org/10.1184/R1/14226830.v3) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

The README dates testing to 2018–2019. The release has 22 Sony-Murata 18650 VTC-6 cells and one life-test trace per cell. Each trace uses experiment-relative seconds and contains repeated simulated flight-duty discharges on a laboratory cycler. There are no published row-level attack or battery-fault labels. The README provides protocol assignments for all cells and narrative exception notes for nine cells. The mission phase and characterisation flags below are P1 inferences from the tester steps and current, with README cycle-number matches kept as a separate flag.

### Files and schema

The acquisition manifest lists 44 files: 22 life-test CSVs, 21 impedance CSVs and one README. All 44 match the listed figshare MD5. The local acquisition manifest itself has no publisher checksum. VAH26 has no impedance file in the manifest or the download.

| Column | Meaning | Unit |
| --- | --- | --- |
| `time_s` | Experiment-relative timestamp | s |
| `Ecell_V` | Cell terminal voltage | V |
| `I_mA` | Cell current, positive during charge and negative during discharge | mA |
| `EnergyCharge_W_h`, `EnergyDischarge_W_h` | Energy supplied or extracted | Wh |
| `QCharge_mA_h`, `QDischarge_mA_h` | Charge supplied or extracted | mAh |
| `Temperature__C` | Cell surface temperature | °C |
| `cycleNumber` | Tester counter, which can restart when source files change | Counter |
| `Ns` | Tester step, whose meaning depends on the protocol block | Code |

The cycler is step-dependent. At the start of VAH01, the mission takeoff/cruise/landing steps have approximately 1-second cadence and a later record uses approximately 10 seconds. The post-landing summaries below show within-cell changes in cadence. Voltage, current and surface temperature share the same row timestamp during rest. The CSV schema has no chamber-temperature time series or ambient sensor. Setpoints are available for four cells via the README. The impedance files are event-indexed, with four columns headed by the 20% and 60% test levels and 1- and 30-second pulse times, plus `cycle numbers`. The release README does not specify impedance units or define the pulse columns.

### Missions, rest and record ends

The README describes the per-cell protocols and identifies `Ns` as a segment field. It does not supply a universal step map. The following operational segmentation was inferred on DEV from the ordered steps, nominal phase lengths and current:

1. Start an attempt at a high-discharge `Ns=4` takeoff following a preflight rest or followed by a recognisable high-load cruise and landing sequence. The nominal takeoff and landing are 75 s and 105 s. Cruise is 800 s unless the cell protocol calls for 400, 600 or 1,000 s.
2. Find the `Ns=5` cruise and `Ns=6` landing in sequence. Collect the immediately following zero-current `Ns=7/8/9` rest runs if their current stays within 1 mA of zero. Consecutive rest runs belong to the same rest event, and their individual durations are retained in JSON. A duration is last minus first observed rest timestamp, so a one-sample run has a zero observed span.
3. Attach the following positive-current `Ns=0/1` constant-current and constant-voltage recovery charge and the succeeding `Ns=2/3` rest. Count an attempt as complete when the phase sequence and nominal discharge lengths are present and the phase boundary clocks pass the continuity rules. A structurally complete attempt can still carry a README or fragmented-charge flag.
4. Index characterisation/RPT candidates using the start of a roughly hour-long, low-current discharge block. Their count includes initial and final tests where observed. A mission can be followed by an RPT candidate. Short or interrupted RPTs can evade this rule, and pulse blocks are not counted as individual tests. A manufacturer fault or attack label cannot be inferred from these procedure flags.

The mission index provides phase starts, landing ends, individual rest-run durations, rest sample counts, median positive sample steps, and reason flags. Rest intervals or charge blocks interrupted by a file boundary can be incomplete or ambiguous. Clock gaps and the first observed rest timestamp limit the cooling-window alignment. No nominal capacity or stopping criterion is declared for each cell in the supplied README. A loaded voltage near 2.5 V is an observed discharge cutoff in many records, with early terminal landings in several cells. The actual reason the whole life test stopped remains unverified per cell. VAH15 ends in charge and VAH16 ends during cruise.

| Cell | README protocol | Record days | Complete / attempted | Rest events / runs | Rest seconds min / median / max | Median rest step min / median / max (s) | RPT starts |
| --- | --- | --- | --- | --- | --- | --- | --- |
| VAH01 | Baseline | 73.7 | 828 / 829 | 829 / 845 | 578.1 / 948.3 / 27,251.7 | 1 / 30 / 30 | 18 |
| VAH02 | Extended cruise (1000 sec) | 61.4 | 610 / 611 | 611 / 623 | 605.4 / 903.1 / 358,321.0 | 1 / 30 / 30 | 14 |
| VAH05 | 10% power reduction during discharge (flight) | 144.6 | 1,514 / 1,515 | 1,515 / 1,544 | 490.8 / 887.8 / 290,247.4 | 30 / 30 / 30 | 30 |
| VAH06 | CC charge current reduced to C/2 | 112.0 | 940 / 941 | 941 / 960 | 672.9 / 1,070.4 / 336,724.1 | 10 / 10 / 30 | 20 |
| VAH07 | CV charge voltage reduced to 4.0V | 22.0 | 266 / 267 | 267 / 272 | 1,033.0 / 1,202.9 / 18,540.5 | 30 / 30 / 30 | 6 |
| VAH09 | Thermal chamber temperature of 20 degrees C | 77.1 | 783 / 784 | 784 / 805 | 680.3 / 890.1 / 40,459.4 | 30 / 30 / 30 | 23 |
| VAH10 | Thermal chamber temperature of 30 degrees C | 136.2 | 1,399 / 1,402 | 1,399 / 1,426 | 984.5 / 1,338.9 / 27,508.0 | 30 / 30 / 30 | 29 |
| VAH11 | 20% power reduction during discharge (flight) | 195.8 | 2,202 / 2,203 | 2,203 / 2,246 | 332.1 / 528.9 / 70,190.0 | 30 / 30 / 30 | 45 |
| VAH12 | Short cruise length (400 sec) | 184.8 | 2,302 / 2,302 | 2,302 / 2,348 | 576.1 / 835.0 / 1,336.8 | 30 / 30 / 30 | 47 |
| VAH13 | Short cruise length (600 sec) | 88.9 | 1,019 / 1,020 | 1,020 / 1,039 | 665.3 / 878.3 / 465,839.0 | 30 / 30 / 30 | 21 |
| VAH15 | Extended cruise (1000 sec) | 49.6 | 541 / 542 | 542 / 552 | 800.8 / 977.5 / 1,253.0 | 30 / 30 / 30 | 11 |
| VAH16 | CC charge current reduced to 1.5C | 43.5 | 547 / 548 | 547 / 557 | 769.5 / 1,028.1 / 1,433.1 | 30 / 30 / 30 | 11 |
| VAH17 | Baseline | TEST metadata only | — | — | — | — | — |
| VAH20 | Charge current reduced to 1.5C | 49.1 | 597 / 598 | 598 / 609 | 863.4 / 1,088.3 / 53,054.1 | 30 / 30 / 30 | 13 |
| VAH22 | Extended cruise (1000 sec) | TEST metadata only | — | — | — | — | — |
| VAH23 | CV charge voltage reduced to 4.1V | 66.0 | 681 / 682 | 682 / 695 | 706.1 / 858.5 / 209,266.1 | 10 / 10 / 30 | 15 |
| VAH24 | CC charge current reduced to C/2 | TEST metadata only | — | — | — | — | — |
| VAH25 | Thermal chamber temperature of 20 degrees C | TEST metadata only | — | — | — | — | — |
| VAH26 | Short cruise length (600 sec) | 93.3 | 1,137 / 1,138 | 1,138 / 1,160 | 471.7 / 704.7 / 80,406.0 | 30 / 30 / 30 | 24 |
| VAH27 | Baseline | 49.7 | 571 / 573 | 573 / 584 | 658.7 / 806.3 / 9,974.2 | 30 / 30 / 30 | 13 |
| VAH28 | 10% power reduction during discharge (flight) | 99.5 | 1,155 / 1,155 | 1,155 / 1,178 | 296.0 / 504.8 / 1,132.2 | 30 / 30 / 30 | 25 |
| VAH30 | Thermal chamber temperature of 35 degrees C | 80.2 | 900 / 900 | 900 / 918 | 90.0 / 1,327.2 / 1,726.4 | 30 / 30 / 30 | 19 |

| Cell | Last recorded state | Last discharge Ns | Last discharge V | Last landing seconds | Last landing V | Terminal observation |
| --- | --- | --- | --- | --- | --- | --- |
| VAH01 | rest (Ns=8) | 7 | 2.500 | 59.5 | 2.500 | Final landing cuts short near 2.5 V |
| VAH02 | rest (Ns=8) | 7 | 2.500 | 58.3 | 2.500 | Final landing cuts short near 2.5 V |
| VAH05 | rest (Ns=8) | 6 | 2.500 | 53.4 | 2.500 | Final landing cuts short near 2.5 V |
| VAH06 | rest (Ns=8) | 6 | 2.500 | 53.8 | 2.500 | Final landing cuts short near 2.5 V |
| VAH07 | rest (Ns=8) | 6 | 2.500 | 104.9 | 2.500 | Final landing reaches about 2.5 V |
| VAH09 | rest (Ns=8) | 6 | 2.500 | 60.0 | 2.500 | Final landing cuts short near 2.5 V |
| VAH10 | rest (Ns=8) | 7 | 2.500 | 104.9 | 2.715 | Final RPT follows a nominal-length landing |
| VAH11 | rest (Ns=8) | 7 | 2.500 | 45.7 | 2.500 | Final landing cuts short near 2.5 V |
| VAH12 | rest (Ns=8) | 7 | 2.500 | 105.0 | 2.861 | Final RPT follows a nominal-length landing |
| VAH13 | rest (Ns=8) | 7 | 2.500 | 55.3 | 2.500 | Final landing cuts short near 2.5 V |
| VAH15 | charge (Ns=1) | 6 | 2.654 | 105.0 | 2.654 | Record stops during CV charge |
| VAH16 | discharge (Ns=5) | 5 | 3.770 | 105.0 | 2.742 | Record stops during cruise |
| VAH17 | TEST metadata only | — | — | — | — | Stop criterion unavailable |
| VAH20 | rest (Ns=9) | 8 | 2.500 | 60.5 | 2.500 | Final landing cuts short near 2.5 V |
| VAH22 | TEST metadata only | — | — | — | — | Stop criterion unavailable |
| VAH23 | rest (Ns=8) | 7 | 2.500 | 75.3 | 2.500 | Final landing cuts short near 2.5 V |
| VAH24 | TEST metadata only | — | — | — | — | Stop criterion unavailable |
| VAH25 | TEST metadata only | — | — | — | — | Stop criterion unavailable |
| VAH26 | rest (Ns=8) | 7 | 2.500 | 49.9 | 2.500 | Final landing cuts short near 2.5 V |
| VAH27 | rest (Ns=8) | 7 | 2.500 | 60.0 | 2.500 | Final landing cuts short near 2.5 V |
| VAH28 | rest (Ns=8) | 7 | 2.500 | 105.0 | 2.861 | Final RPT follows a nominal-length landing |
| VAH30 | rest (Ns=8) | 7 | 2.500 | 105.0 | 2.832 | Final RPT follows a nominal-length landing |

### README exceptions

These are publisher cycle numbers. Tester counters restart and some IDs recur. A raw match can overflag a mission, while a published global cycle can have no raw match. The JSON records those matches and the phase abnormalities separately. The release describes the list as non-exhaustive.

| Cell | Published exception |
| --- | --- |
| VAH05 | Capacity test after cycle 1000 and the preceding rest are missing. |
| VAH09 | Cycle 64 did not charge to 4.2 V. Cycles 92 and 691 have discontinuities. Cycle 154 appears to contain an aborted capacity test. |
| VAH10 | Discharge stops during cycles 248 and 631, with a long break after 631. Data stop and resume after rest during cycles 735 and 1151. |
| VAH11 | Data stop in the capacity test at 817. Data are missing during 1898. |
| VAH13 | Capacity test missing around 816/817. |
| VAH25 | Consecutive capacity tests at 461/462. README evidence only in P1. |
| VAH26 | Apparent loss and restart during the rest around 872/873. |
| VAH27 | Unphysical voltage spike at 20, split CV charge at 256/257 and unusually long rest at 585. |
| VAH28 | Consecutive capacity tests at 256/257. Apparent CV charge interruptions at 619/620 and 1066/1067. |

| DEV mission flag | Count (flags can overlap) |
| --- | --- |
| RPT candidate follows | 364 |
| More than one CC or CV block | 6 |
| Cruise missing or outside nominal duration | 3 |
| Landing missing or outside nominal duration | 15 |
| Recovery CC/CV missing or partial | 6 |
| No post-charge rest | 7 |
| No post-landing rest observed | 4 |
| Takeoff duration outside nominal | 1 |
| At least one raw cycle token matches a README exception | 34 |

The mission flags did not reproduce a raw token match for the README warnings on VAH05, VAH11, VAH13, VAH26, VAH28. The publisher's exceptions remain relevant for these cells. Their effects on the included rest summaries are unresolved.

## ROAD CAN intrusion dataset

Miki E. Verma, Michael D. Iannacone, Robert A. Bridges, Samuel C. Hollifield, Bill Kay and Frank L. Combs. *ROAD: The Real ORNL Automotive Dynamometer Controller Area Network Intrusion Detection Dataset (with a Comprehensive CAN IDS Dataset Survey & Guide)*. The archive README requests the 2020 paper (arXiv:2012.14600). DOI 10.5281/zenodo.10462796. [Dataset](https://doi.org/10.5281/zenodo.10462796) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

`road.zip` is 556,718,276 bytes, with SHA-256 `0e4fe6ed7f99b5cdabf6b772c91a2025c614a071ba8579c532904d0ef7aea5f6`. All 213 ZIP paths passed validation. The JSON records uncompressed size, compressed size and ZIP CRC-32 for every archive file, including macOS sidecars. ZIP CRC-32 comes from the central directory. No publisher archive checksum was supplied. The requested extraction destination is outside the writable workspace, so the script streamed the required members from the validated archive. No archive content was executed.

One vehicle provides 32 original captures, comprising 12 ambient recordings (10 dynamometer and two road), three real fuzzing runs, 13 real targeted fabrication runs and four real runs recording the accelerator-exploit state. The 13 simulated masquerades are offline edits of the corresponding real fabrication recordings. They reuse the original capture, with conflicting ordinary messages removed during manipulation. The original and derivative are one split group. The publisher metadata provides durations in elapsed seconds and dynamometer status. It supplies neither calendar capture dates nor independent vehicles.

Raw `.log` files hold timestamped CAN frames. The CAN-D signal extraction uses the CSV columns `Label`, `Time` (seconds), `ID` (decimal CAN identifier) and `Signal_1_of_ID` through `Signal_22_of_ID`. Rows are message-triggered and irregular. Rate and availability vary by transmitting message. The release gives no fixed sampling rate or calibrated units for the anonymous decoded values. The DBC definitions have empty unit fields and `Unknown_*` names. CAN-D values are sparse (the README uses NaN for missing values). Column positions refer to the row's message, so the same slot can refer to different signals for different messages.

Physical relationships to look for include the four wheel speeds and the speedometer during straight driving with limited slip, with legitimate differences during turns and slip. Gear or reverse state should align with reverse-light state, and pedal input and vehicle-speed response depend on gear, braking and operating conditions. The source's attack families also name speedometer, engine coolant temperature and reverse lights. Those names come from the capture documentation. The supplied DBC and CSV headers do not identify their physical channels or units, so capture-level availability of the named signals cannot be verified for a signal-based comparison.

- Raw label timing comes from `road/ambient/capture_metadata.json` and `road/attacks/capture_metadata.json`. The attack metadata records a relative `injection_interval` for each fuzzing, fabrication and simulated masquerade file. The four accelerator captures have a null interval and record a state already established when capture began.
- Signal extraction has corresponding `metadata.json` files and row-level `Label` values, with 0 for normal and 1 for an attack-labelled row. The README specifies all-zero labels for ambient and accelerator CSVs. An interval annotation and a positive message label represent different units of observation. The ambient recording named `benign_anomaly` still carries ambient labels.
- The release documents 12 unique ambient and 17 unique decoded attack captures. The 17 decoded attack CSVs appear twice, once under each signal-extraction directory. The copies agree by size and ZIP CRC-32. The ambient signal-extraction metadata lists only the 12 original ambient captures. Neither real fabrication nor fuzzing has a decoded CSV in this archive. This blocks a signal-domain test of H2 on the real fabrication captures with the supplied decoding.

| Type | Capture files | Elapsed seconds | Source intervals | DEV decoded 0 rows | DEV decoded 1 rows |
| --- | --- | --- | --- | --- | --- |
| ambient | 12 | 10,727.30 | 0 | 17,646,846 | 0 |
| accelerator exploit | 4 | 350.90 | 0 | — | — |
| targeted fabrication | 13 | 656.44 | 13 | — | — |
| masquerade | 13 | 656.44 | 13 | 888,736 | 18,531 |
| fuzzing | 3 | 39.19 | 3 | — | — |

### All capture files

Capture names are stems for the raw `.log` files. The decoded column gives availability of a released CSV with the same stem. All attack and masquerade captures are dynamometer captures. Durations come directly from publisher metadata.

| Capture | Type | Setting | Seconds | Decoded CSV | Metadata intervals | Proposal |
| --- | --- | --- | --- | --- | --- | --- |
| `ambient_dyno_drive_basic_long` | ambient | Dyno | 1,250.94 | Yes | 0 | DEV |
| `ambient_dyno_drive_basic_short` | ambient | Dyno | 444.75 | Yes | 0 | TEST |
| `ambient_dyno_drive_benign_anomaly` | ambient | Dyno | 456.46 | Yes | 0 | DEV |
| `ambient_dyno_drive_extended_long` | ambient | Dyno | 657.88 | Yes | 0 | TEST |
| `ambient_dyno_drive_extended_short` | ambient | Dyno | 359.81 | Yes | 0 | DEV |
| `ambient_dyno_drive_radio_infotainment` | ambient | Dyno | 390.46 | Yes | 0 | DEV |
| `ambient_dyno_drive_winter` | ambient | Dyno | 47.73 | Yes | 0 | DEV |
| `ambient_dyno_exercise_all_bits` | ambient | Dyno | 2,172.80 | Yes | 0 | DEV |
| `ambient_dyno_idle_radio_infotainment` | ambient | Dyno | 660.78 | Yes | 0 | TEST |
| `ambient_dyno_reverse` | ambient | Dyno | 51.43 | Yes | 0 | TEST |
| `ambient_highway_street_driving_diagnostics` | ambient | Road | 469.94 | Yes | 0 | TEST |
| `ambient_highway_street_driving_long` | ambient | Road | 3,764.32 | Yes | 0 | DEV |
| `accelerator_attack_drive_1` | accelerator exploit | Dyno | 86.46 | Yes | 0 | excluded |
| `accelerator_attack_drive_2` | accelerator exploit | Dyno | 72.87 | Yes | 0 | excluded |
| `accelerator_attack_reverse_1` | accelerator exploit | Dyno | 86.13 | Yes | 0 | excluded |
| `accelerator_attack_reverse_2` | accelerator exploit | Dyno | 105.44 | Yes | 0 | excluded |
| `correlated_signal_attack_1` | targeted fabrication | Dyno | 33.10 | No | 1 | DEV |
| `correlated_signal_attack_1_masquerade` | masquerade | Dyno | 33.10 | Yes | 1 | DEV |
| `correlated_signal_attack_2` | targeted fabrication | Dyno | 28.23 | No | 1 | DEV |
| `correlated_signal_attack_2_masquerade` | masquerade | Dyno | 28.23 | Yes | 1 | DEV |
| `correlated_signal_attack_3` | targeted fabrication | Dyno | 16.96 | No | 1 | TEST |
| `correlated_signal_attack_3_masquerade` | masquerade | Dyno | 16.96 | Yes | 1 | TEST |
| `fuzzing_attack_1` | fuzzing | Dyno | 20.34 | No | 1 | excluded |
| `fuzzing_attack_2` | fuzzing | Dyno | 13.37 | No | 1 | excluded |
| `fuzzing_attack_3` | fuzzing | Dyno | 5.48 | No | 1 | excluded |
| `max_engine_coolant_temp_attack` | targeted fabrication | Dyno | 25.88 | No | 1 | TEST |
| `max_engine_coolant_temp_attack_masquerade` | masquerade | Dyno | 25.88 | Yes | 1 | TEST |
| `max_speedometer_attack_1` | targeted fabrication | Dyno | 88.02 | No | 1 | DEV |
| `max_speedometer_attack_1_masquerade` | masquerade | Dyno | 88.02 | Yes | 1 | DEV |
| `max_speedometer_attack_2` | targeted fabrication | Dyno | 59.70 | No | 1 | DEV |
| `max_speedometer_attack_2_masquerade` | masquerade | Dyno | 59.70 | Yes | 1 | DEV |
| `max_speedometer_attack_3` | targeted fabrication | Dyno | 86.77 | No | 1 | TEST |
| `max_speedometer_attack_3_masquerade` | masquerade | Dyno | 86.77 | Yes | 1 | TEST |
| `reverse_light_off_attack_1` | targeted fabrication | Dyno | 28.11 | No | 1 | DEV |
| `reverse_light_off_attack_1_masquerade` | masquerade | Dyno | 28.11 | Yes | 1 | DEV |
| `reverse_light_off_attack_2` | targeted fabrication | Dyno | 40.67 | No | 1 | DEV |
| `reverse_light_off_attack_2_masquerade` | masquerade | Dyno | 40.67 | Yes | 1 | DEV |
| `reverse_light_off_attack_3` | targeted fabrication | Dyno | 57.88 | No | 1 | TEST |
| `reverse_light_off_attack_3_masquerade` | masquerade | Dyno | 57.88 | Yes | 1 | TEST |
| `reverse_light_on_attack_1` | targeted fabrication | Dyno | 54.85 | No | 1 | DEV |
| `reverse_light_on_attack_1_masquerade` | masquerade | Dyno | 54.85 | Yes | 1 | DEV |
| `reverse_light_on_attack_2` | targeted fabrication | Dyno | 72.02 | No | 1 | DEV |
| `reverse_light_on_attack_2_masquerade` | masquerade | Dyno | 72.02 | Yes | 1 | DEV |
| `reverse_light_on_attack_3` | targeted fabrication | Dyno | 64.26 | No | 1 | TEST |
| `reverse_light_on_attack_3_masquerade` | masquerade | Dyno | 64.26 | Yes | 1 | TEST |

## Selim stealthy FDI noise

Alaa Selim (2024). *Dataset of Noise Signals Generated by Smart Attackers for Disrupting State of Health and State of Charge Estimations of Battery Energy Storage Systems*. Mendeley Data, version 2. DOI 10.17632/f7xyzyrc58.2. [Dataset](https://doi.org/10.17632/f7xyzyrc58.2) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

The publisher metadata describes a MATLAB/Simscape battery-energy-storage simulation and PPO-generated voltage and current perturbations in the millivolt and milliampere ranges. The release lists two case numbers and two variants per case, original and updated. There are no usable units, sessions or sample-level labels in the local payloads. The publisher metadata does not give the numerical ranges, array lengths, sampling clock, simulation coverage, exact case differences, or changes made in the updated versions. Its file dates refer to upload and publication.

| File | Observed bytes | Expected bytes | Publisher SHA-256 | Status |
| --- | --- | --- | --- | --- |
| `Datamodel_with_noises_Case1.mat` | 16 | 30,070,592 | `d0438c28a938d7ce6dfdb25d85277c964b0b5b210c0c92469b1cd5ba4c71d840` | mismatch |
| `Datamodel_with_noises_Case2.mat` | 16 | 30,069,512 | `d1677dfbffe8fe179bea4e88dc77692bd5e284e915bacb44b99313e9c34e3395` | mismatch |
| `Datamodel_with_noises_case1_updated.mat` | 16 | 29,823,262 | `be4e5c08d2e8f2ef1f8b8e4b2435d968dd90af3e49e12b666a8c9be18af5983d` | mismatch |
| `Datamodel_with_noises_case2_updated.mat` | 16 | 31,604,551 | `a04d6e04e99a395b8b7f8e9c5adab58ca394b8282c5464d35243f60a79c82ac4` | mismatch |

All four local files have SHA-256 `bb2fb7b51f18478e3ccde6376dc39285b20472f0394e7034fd2e0bdf6a5716e2`. The JSON also lists byte sizes and observed SHA-256 for `metadata.json` and the local manifest.

Every local MAT file contains `error code: 502`. The audit skipped all four payloads after checksum verification. The metadata identifies voltage and current channels by name, but measured magnitude and units, exact variable shapes, time vectors and case semantics remain unverified. For a future **offline** comparison, verified source units, timestamp units and sampling cadence will be required to establish compatibility with eVTOL's voltage in V, current in mA and variable step timing. A compatible cell-level interpretation, current orientation, synchronisation and case provenance would also need evidence. There is no empirical alignment or scaling result in P1.

## Split proposals

### H1 by cell and by time

Reserve VAH17, VAH22, VAH24 and VAH25 at the unit level. They cover baseline, long cruise, C/2 charge and a 20 °C chamber protocol. The 18 other cells are DEV. Within either partition, propose using the first 20 eligible complete missions of each cell as its early-life reference and the last 20 eligible complete missions for its later evaluation, with a disjoint middle interval available as a buffer. Eligibility requires a structural mission, the valid 600 s window below, a standard recovery charge and no matched README exception. A separately identified RPT is a characterisation record. An RPT following a mission can coexist with a valid mission rest. Early eligible missions are a proxy for healthy operation and the README supplies no independent per-mission health flag. A held-out cell's reference would be built only under the frozen protocol using that cell's designated early window.

| Partition | Cells | Early reference missions | Later evaluation missions | Eligible missions |
| --- | --- | --- | --- | --- |
| DEV | 18 | 360 | 360 | 14,962 |
| TEST (targets) | 4 | 80 | 80 | Unverified |

All 18 DEV cells meet the 40-mission minimum. The held-out mission and rest counts, actual evaluation eligibility and terminal conditions were left unaudited to preserve the proposed held-out cells.

### H2 by capture

Keep the real fabrication capture and corresponding simulated masquerade together. Reserve one repetition from each repeatable targeted family (replicate 3 of the correlated-signal, speedometer, reverse-light-off and reverse-light-on families), plus the only coolant-temperature pair. Coolant-temperature is therefore unseen in DEV. Keep five complete ambient captures for TEST, including a road run and dynamometer runs with several driving conditions. Use ambient runs for the vehicle's reference history and keep simulated masquerades as a secondary evaluation category. Fuzzing and accelerator cases sit outside this H2 proposal because they address a different attack or label regime.

| Partition | Ambient | Real fabrication | Simulated masquerade | Fuzzing | Accelerator | Total captures | Underlying runs | Unique decoded captures |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DEV | 7 | 8 | 8 | 0 | 0 | 23 | 15 | 15 |
| TEST | 5 | 5 | 5 | 0 | 0 | 15 | 10 | 10 |
| excluded | 0 | 0 | 0 | 3 | 4 | 7 | 7 | 4 |

The counts describe files, with the number of underlying recordings shown separately. The released signal-domain counts exclude actual fabrication captures, so these counts alone do not make the primary H2 comparison feasible.

## Descriptive, DEV units only

Start at the first observed post-landing rest sample and measure 600 seconds forward. The initial post-landing lag is typically about 1, 10 or 30 seconds according to the sampling regime. Require continuous coverage through the endpoint, with no time reversal or gap greater than 35 seconds before the endpoint, and interpolate between adjacent timestamped samples when needed. Exclude attempts with suspect discharge phase lengths or timing, delayed rest onset, or matched README cycle tokens. A completed charge is unnecessary for describing an already recorded landing rest. The temperature statistic is start temperature minus the temperature at 600 s. The voltage statistic is the voltage at 600 s minus the initial rest voltage, reported in mV.

| Cell | Rest events | Rest runs | H1 eligible | 10-min windows | Temperature drop P25 / median / P75 (°C) | Voltage rise P25 / median / P75 (mV) |
| --- | --- | --- | --- | --- | --- | --- |
| VAH01 | 829 | 845 | 810 | 810 | 19.2 / 21.3 / 24.6 | 69.2 / 87.2 / 318.8 |
| VAH02 | 611 | 623 | 610 | 610 | 19.5 / 22.9 / 25.8 | 80.1 / 97.1 / 329.7 |
| VAH05 | 1,515 | 1,544 | 1,463 | 1,464 | 13.1 / 16.0 / 18.8 | 95.6 / 107.2 / 111.1 |
| VAH06 | 941 | 960 | 940 | 940 | 17.5 / 20.9 / 25.0 | 159.8 / 172.2 / 177.3 |
| VAH07 | 267 | 272 | 266 | 267 | 22.2 / 22.6 / 24.2 | 62.5 / 63.7 / 66.3 |
| VAH09 | 784 | 805 | 759 | 761 | 18.2 / 21.3 / 24.1 | 78.0 / 94.6 / 108.8 |
| VAH10 | 1,399 | 1,426 | 1,393 | 1,393 | 16.2 / 19.5 / 23.0 | 60.7 / 70.7 / 86.6 |
| VAH11 | 2,203 | 2,246 | 313 | 313 | 8.7 / 10.1 / 16.0 | 97.1 / 110.4 / 114.4 |
| VAH12 | 2,302 | 2,348 | 2,300 | 2,300 | 17.1 / 20.5 / 23.9 | 112.9 / 118.9 / 122.4 |
| VAH13 | 1,020 | 1,039 | 1,018 | 1,019 | 14.6 / 15.7 / 17.5 | 107.3 / 112.9 / 115.3 |
| VAH15 | 542 | 552 | 541 | 542 | 18.8 / 21.6 / 24.6 | 71.2 / 75.1 / 79.3 |
| VAH16 | 547 | 557 | 547 | 547 | 15.5 / 17.4 / 19.9 | 86.1 / 100.7 / 105.7 |
| VAH20 | 598 | 609 | 597 | 597 | 16.9 / 19.3 / 22.9 | 80.4 / 95.7 / 102.9 |
| VAH23 | 682 | 695 | 681 | 681 | 20.0 / 22.9 / 25.1 | 187.8 / 195.2 / 201.8 |
| VAH26 | 1,138 | 1,160 | 1,102 | 1,102 | 15.8 / 18.3 / 21.4 | 109.1 / 115.6 / 118.4 |
| VAH27 | 573 | 584 | 565 | 565 | 17.8 / 20.6 / 23.3 | 86.5 / 103.1 / 108.3 |
| VAH28 | 1,155 | 1,178 | 158 | 159 | 14.7 / 15.3 / 15.8 | 99.6 / 102.3 / 108.9 |
| VAH30 | 900 | 918 | 899 | 899 | 14.3 / 16.7 / 19.3 | 60.6 / 71.0 / 86.1 |

14,969 rest windows qualified across 18 DEV cells. Of the excluded attempts, 2,991 had rests shorter than 600 seconds, 46 had a discharge or README flag, and four had no observed rest.

| Statistic | Observations | Temperature drop min / P25 / median / P75 / max (°C) | Voltage rise min / P25 / median / P75 / max (mV) |
| --- | --- | --- | --- |
| Pooled rest windows | 14,969 | 6.0 / 16.2 / 19.3 / 22.9 / 33.5 | 53.8 / 82.9 / 107.3 / 118.3 / 352.7 |
| Within cell, centred on own median | 14,969 | -8.0 / -2.5 / 0.0 / 3.0 / 13.3 | -45.4 / -9.7 / 0.0 / 4.8 / 255.6 |
| Between cells, cell medians | 18 | 10.1 / 16.9 / 20.0 / 21.3 / 22.9 | 63.7 / 89.1 / 101.5 / 112.2 / 195.2 |

The within-cell distribution pools departures from each cell's own median, so cells with more qualifying rests contribute more observations. The between-cell distribution uses one median per cell and weights all 18 equally. Differences combine protocols, chamber conditions, age, variable sampling and the selection of sufficiently long rests. VAH11 and VAH28 lose most records to the 600 s requirement, so their windows cover selected subsets of those cells' recorded missions.

## CMU checksum inventory

| Manifest file | Bytes | Verified MD5 | Status |
| --- | --- | --- | --- |
| `README.txt` | 5,832 | `d65302bc58a41b5272594ae2f8766525` | ok |
| `VAH01.csv` | 110,884,708 | `5b0ac8963f1d161d4b74c731f8d8640a` | ok |
| `VAH01_impedance.csv` | 1,522 | `02c687dbcfaa1ccc23c66f5ca51a9514` | ok |
| `VAH02.csv` | 102,405,276 | `1e52367cbe1d1c97834ebc406446eb91` | ok |
| `VAH02_impedance.csv` | 1,185 | `983f062e4503a50e7327e2c0bd1e6749` | ok |
| `VAH05.csv` | 101,558,525 | `e656158721e03b68c24c12d167930a29` | ok |
| `VAH05_impedance.csv` | 2,640 | `8e9a0f629409eb0b161ac17b9768d119` | ok |
| `VAH06.csv` | 80,516,636 | `48fe5eed2cb98e3e44852efb8dd6538a` | ok |
| `VAH06_impedance.csv` | 1,774 | `6dba1cfce488983b53cc3cb57089299c` | ok |
| `VAH07.csv` | 20,868,474 | `7ba1092696df05426bee98a40ca5fe22` | ok |
| `VAH07_impedance.csv` | 496 | `c3eb0ca25c7d0a566119fa843ae8892b` | ok |
| `VAH09.csv` | 68,755,848 | `34a2ddb60ea304aecd48b090e3728a58` | ok |
| `VAH09_impedance.csv` | 2,034 | `97f8c94b3cf673eb7e868f9aa964ce2d` | ok |
| `VAH10.csv` | 95,058,678 | `3878134738ac2321474d1e79fbec21f9` | ok |
| `VAH10_impedance.csv` | 2,470 | `10887e5d96a080af61a0405f4170a6ee` | ok |
| `VAH11.csv` | 138,352,138 | `b8c40f60bfcf49e901f598b22fec9ad1` | ok |
| `VAH11_impedance.csv` | 2,381 | `be8ee1f0c68c5fa066a771736421228c` | ok |
| `VAH12.csv` | 133,282,685 | `0e83559d8060526c1c79deb8bb81850a` | ok |
| `VAH12_impedance.csv` | 4,015 | `edd7fea4808b6d1cba0a6260e6ee0ee8` | ok |
| `VAH13.csv` | 65,053,976 | `cf15d329ddbe429ef55256ccb85549e4` | ok |
| `VAH13_impedance.csv` | 1,787 | `ec9ae058b220bc5dafce33be4f94af97` | ok |
| `VAH15.csv` | 36,863,498 | `c0401fbec3e626f0565d86b9630daefd` | ok |
| `VAH15_impedance.csv` | 1,011 | `8c6dc9267cf25257bd1cdd0b278692e4` | ok |
| `VAH16.csv` | 34,711,901 | `b49c28bd6355af9f27a3a59076bebcf5` | ok |
| `VAH16_impedance.csv` | 1,008 | `5859bf1b3b63fbecf2fe22a2a5a1fae4` | ok |
| `VAH17.csv` | 65,550,764 | `30419d4152fd0a1cd00f4725cbdcfc49` | ok |
| `VAH17_impedance.csv` | 1,779 | `afc4c6cb3ce644d8c52d3c0ada82d99a` | ok |
| `VAH20.csv` | 39,716,804 | `4f8f2155724b2485dcc9b26bf9e1018a` | ok |
| `VAH20_impedance.csv` | 1,101 | `48eeea0e0ed1b50f1b3ad627d6d30465` | ok |
| `VAH22.csv` | 38,957,608 | `be391caaf8a06af7e9b4fab0a3d92654` | ok |
| `VAH22_impedance.csv` | 1,008 | `80e2e3ea5677e0f1757a9b1b4c4acb59` | ok |
| `VAH23.csv` | 52,941,535 | `d5f0f9aebb672bec8a59ce517b5da854` | ok |
| `VAH23_impedance.csv` | 1,261 | `ca0b407cb71a516553c444cc52abf01d` | ok |
| `VAH24.csv` | 64,996,701 | `d1205279db4359f7f034148fbdf2fd8e` | ok |
| `VAH24_impedance.csv` | 1,431 | `c24914b70c57cbc8886fc035c12795d8` | ok |
| `VAH25.csv` | 40,334,649 | `ef187dc740443fee6875d8f33246406b` | ok |
| `VAH25_impedance.csv` | 1,010 | `969a8f4ebbe9c840f30d1f77cb7e4485` | ok |
| `VAH26.csv` | 72,084,649 | `7cc437a0c3f49d603c2561c870a8644c` | ok |
| `VAH27.csv` | 39,543,963 | `8512c658d755d456d7c65c68d4f10f49` | ok |
| `VAH27_impedance.csv` | 1,098 | `d899a6ee45a0d295e852fb46fd76aac1` | ok |
| `VAH28.csv` | 77,372,609 | `b5f709421414add938c4124ef975bc76` | ok |
| `VAH28_impedance.csv` | 2,035 | `af18badb2f52ecc03ad30b324946a94b` | ok |
| `VAH30.csv` | 59,542,865 | `5d48dc40b509bf197b45cc0c3d2a9eeb` | ok |
| `VAH30_impedance.csv` | 1,608 | `64d75a388c0ea129b72f32b28417e8dc` | ok |
