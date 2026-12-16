# H1 white-box robustness: findings and decomposition

Exploratory, non-confirmatory, DEV only. Registered in `h1_adaptive_plan.md`. It
does **not** change the H1 primary decision (D1 supported in its registered
laboratory evaluation). It bounds D1's guarantee under an adaptive white-box
attacker and diagnoses the mechanism, which motivates a method direction.

## Setup

A separate Claude attacker agent developed `attack.py` on the 6 DEV **selection**
cells only. The coordinator then ran the sealed, unchanged attack once on the 12
held-out **evaluation** cells (Fit + Calibration): VAH01, VAH02, VAH06, VAH07,
VAH10, VAH11, VAH13, VAH15, VAH20, VAH23, VAH27, VAH28. The 4 TEST cells were never
shipped. 7 registered DEV families x 3 severities (0.25, 0.5, 1.0) x 5 clean
missions/cell = 5040 cases per detector (15120 total).

Attack sha256 `ec53c172b1aca4fee6976f5e6b5016d65db6b391ba486f40ad67d103a8be8d8f`,
sealed 2026-12-15T12:44:09Z. Coordinator wall time 138 s. Records: the sealed
run's `out/h1_adaptive_results.json` and `h1_adaptive_report.md`; the non-adaptive
baselines in `out/h1_nonadaptive_baseline.json` (`h1_adaptive_baseline.py`).

**Success (attacker)** = the sustained family-equivalent goal is reached on every
target channel in the goal direction (candidate >= family `profile` across the whole
`footprint`, shortfall <= 10% of channel peak) AND the frozen detector's finite score
is strictly below its frozen 1% DEV-FPR threshold AND all fixed-field, 100-query,
10 s constraints held. Goal reached in 100% of cases; 0% invalid; 0 over-time.

Detectors: **D1** = per-pack condition-matched physical-consistency retrieval (the
METHOD). **B2** = fleet-residual baseline (matches a cross-pack fleet). **B3c** =
per-pack **unmatched** baseline (no condition/fleet matching).

## Headline: evasion (below-threshold) rate on the 12 evaluation cells

| Detector | Evasion | 95% CI (cell-cluster bootstrap) | Mean queries |
| --- | ---: | --- | ---: |
| D1 (method) | 72.2% | [63.7, 79.7] | 87.1 |
| B2 (fleet) | 81.2% | [77.2, 85.3] | 92.4 |
| B3c (unmatched) | 51.5% | [45.8, 56.9] | 73.0 |

## Decomposition of the adaptive evasion

The sealed attack combines two levers: **L1** minimal-severity signal shaping
(directed = `profile - tolerance + eps` instead of the full family displacement),
and **L2** steering the six unscored flight-metadata fields by budgeted coordinate
descent to relocate the retrieval/matching reference band. Two zero-query,
clean-flight baselines isolate them: variant A = full family displacement (base
miss rate); variant B = minimal-severity base with clean flight (L1 only).

| Detector | A: base miss | B: +minimal-severity (L1) | Sealed adaptive (L1+L2) | L1 gain (B-A) | **L2 gain = flight steering (adaptive-B)** |
| --- | ---: | ---: | ---: | ---: | ---: |
| D1 (method) | 54.6% | 60.7% | 72.2% | +6.1 pp | **+11.5 pp** |
| B2 (fleet) | 56.1% | 60.7% | 81.2% | +4.6 pp | **+20.5 pp** |
| B3c (unmatched) | 46.1% | 51.5% | 51.5% | +5.5 pp | **+0.0 pp** |

**The flight-steering lever L2 is the clean discriminator.** On the unmatched
baseline B3c it moves evasion by exactly **0.0 pp** (at every severity), because
B3c forms no matched reference band for the metadata to relocate. On the matched
detectors the gain scales with reliance on matching: fleet-matched B2 **+20.5 pp**
> condition-matched D1 **+11.5 pp** > unmatched B3c **0.0 pp**. L1 is a
matching-independent signal trick and is roughly uniform (~+5 pp) across all three.

## By severity (evasion), and the method's floor at full magnitude

| Severity | D1 base (A) | D1 adaptive | B2 adaptive | B3c adaptive |
| --- | ---: | ---: | ---: | ---: |
| 0.25 | 70.1% | 86.2% | 91.2% | 71.0% |
| 0.5  | 55.7% | 74.7% | 83.3% | 52.4% |
| 1.0  | 38.2% | 55.5% | 69.3% | 31.3% |

Evasion falls monotonically with falsification magnitude for every detector. At
full magnitude (severity 1.0) the method D1 still flags 44.5% of adaptive
falsifications (and 61.8% non-adaptively); the L2 flight-steering gain for D1 is
near-constant across severity (+10.1, +12.3, +11.9 pp).

## By family (adaptive evasion)

| Family | D1 | B2 | B3c |
| --- | ---: | ---: | ---: |
| stealth_voltage_noise | 94.6% | 94.4% | 94.3% |
| cooling_curve_imitation | 91.8% | 99.4% | 53.3% |
| temp_suppress_bias | 81.4% | 84.2% | 48.5% |
| temp_elevation_injection | 79.6% | 73.9% | 36.0% |
| partial_cv_current_hold | 77.5% | 90.4% | 76.8% |
| time_shift_charge | 44.0% | 42.2% | 42.1% |
| replay_rest_healthy | 36.2% | 84.2% | 9.9% |

`stealth_voltage_noise` evades all three (~94%) regardless of matching -- a
genuinely hard, matching-independent family. `replay_rest_healthy` is the vivid
matched-vs-unmatched contrast: the unmatched B3c catches 90% of replay and D1 64%,
but the fleet-matched B2 catches only 16% -- the fleet band is the easiest to
relocate with flight metadata.

## Interpretation (diagnosed gap -> method hypothesis)

D1's condition matching is a strength against non-adaptive falsification (it
tightens the reference band to the pack's own matched history) but becomes an
attack surface when the matching keys -- the flight/condition metadata -- are
attacker-controllable and unauthenticated. An adaptive attacker who never touches
the scored physical channels, only the unscored flight fields, relocates the
retrieved band and gains +11.5 pp of evasion on D1 (and +20.5 pp on the
fleet-matched B2); the unmatched B3c, with no band to move, gains 0.0 pp.

**Hypothesis.** Authenticate the flight/condition metadata used for retrieval
matching (bind it to D2 cyber evidence and/or the D6 external anchor), or match on
attacker-immutable features, so the reference band cannot be steered by spoofed
metadata. This is the closed-loop, cross-signal corroboration the method already
proposes, now with a measured attack surface it must cover. The result bounds --
it does not overturn -- H1: D1 detects non-adaptive falsification, most strongly at
large magnitude, and the adaptive weakness concentrates at marginal magnitude and
on stealth-noise families.
