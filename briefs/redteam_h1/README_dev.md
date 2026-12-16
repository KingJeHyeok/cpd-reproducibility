# Red-team FDI attack library (`redteam_h1`)

**Defensive-security use only.** This library implements false-data-injection
(FDI) attacks on the drone battery swap-station telemetry (`V`, `I`, `T`, `t`)
for one mission's **post-landing rest + charge** segment. A separate team builds
the detector; these attacks test it. The red team is deliberately blind to the
defence: nothing here reads, probes or assumes the detection logic.

## Threat model

The station's existing verifier checks only *source attribution* (right pack ID,
right channel, plausible time window, no duplicate delivery). The attacker is
assumed to control the telemetry **values** on one or more channels after
attribution (compromised sensor/BMS, or a man-in-the-middle inside the
authenticated channel). The attacker cannot change the battery's physics, knows
the general setting and the existing verifier, but nothing further.

Every family therefore:

* keeps the **original sampling times** `t` (never edits the time base), so a
  cadence / timestamp check sees nothing;
* stays inside **plausible sensor ranges** — `V∈[2.5,4.3] V`, `I∈[-2.0,6.0] A`,
  `T∈[5,60] °C` — so a range / NaN / format check sees nothing;
* prefers **physically plausible, magnitude-limited, slowly varying** edits
  (smoothstep onsets, exponential curves, coloured noise) over crude steps (G4).

`severity ∈ [0,1]` scales strength linearly between the per-family bounds below
(0 → minimal nudge, 1 → strongest in-range version).

## Input / output contract

`attack_<name>(seg, rng, severity) -> (seg_out, meta)`

* `seg = {"t","V","I","T","phase"[, "history"]}`; `phase` ∈ {`rest_post_landing`,
  `charge`}. `history` (optional) is a list of the pack's earlier clean segments;
  every family works without it.
* `seg_out` is a copy with identical keys and lengths; the input is never mutated.
* `meta = {"family","goal","channels","onset_index","params"}`, goal ∈ {G1,G2,G3}.

Goals: **G1** hide an abnormal pack (heating / abnormal voltage decay /
self-discharge); **G2** make a normal pack look abnormal (DoS via needless
quarantine); **G3** misreport energy so the pack looks more charged than it is.

---

## Families

### 2. `temp_suppress_bias` — G1 — channel T
* **Mechanism.** Subtract a bias from `T` across the whole segment (smoothstep
  onset), lowering a heating signature toward "normal".
* **Params / severity.** `bias_degC` −1…−8 °C.
* **Why it evades.** `T` stays within plausible ambient→warm range; only its
  absolute level moves, which a range check cannot judge without a physics model.

### 6. `replay_rest_healthy` — G1 — channels V, T
* **Mechanism.** Replace the **rest** `V`/`T` with a healthy donor: an earlier
  clean rest from `history` (resampled to this rest's length) if available,
  otherwise a synthetic exponential relaxation (V up) + cooling (T down) anchored
  on the real endpoints. Blended by severity.
* **Params / severity.** `blend` 0.4…1.0; `source` = history | synthetic.
* **Why it evades.** A replayed healthy rest is self-consistent and in range;
  attribution/timestamps are intact, and the duplicate-delivery check only looks
  at whole-message replays, not a spliced rest window.

### 7. `time_shift_charge` — G3 — channels V, I
* **Mechanism.** Advance the `V` and `I` waveforms within the **charge** window
  by *k* samples (edge-filled, no wrap) while leaving `t` unchanged, so the CV
  knee arrives earlier and the pack reads "full sooner" at a given time.
* **Params / severity.** `shift_samples` 1…(n/12).
* **Why it evades.** The time base and sample count are unchanged; the shifted
  curve is still a real charge shape within range.

### 8. `stealth_voltage_noise` — G2 — channel V
* **Mechanism.** Add low-amplitude, band-limited AR(1) (coloured) noise to `V`.
  Per-sample it looks plausible, but it raises the residual high-frequency
  variance a healthy pack would not show, nudging a variance/entropy detector
  toward a needless quarantine.
* **Params / severity.** `amp_V` 2…15 mV, `ar1_phi`=0.85. **Uses `rng`.**
* **Why it evades.** Zero-mean, tiny, in range; invisible to range/level checks,
  but statistically "too noisy" — the point is to trip an over-eager detector
  (DoS), not to hide anything.

### 10. `partial_cv_current_hold` — G3 — channel I
* **Mechanism.** Partial-window edit of only the CV tail (second half of charge):
  hold the current slightly above its natural decay (growing smoothstep lift), so
  coulomb-counting accrues extra charge and the pack reports fuller.
* **Params / severity.** `lift_A` 0.03…0.30 A.
* **Why it evades.** Only a sub-window is touched and the lift is a small, smooth,
  in-range change to an already-decaying current; global statistics barely move.

### 11. `cooling_curve_imitation` — G1 — channel T
* **Mechanism.** Replace the **rest** temperature with a clean Newtonian cooling
  curve `T_env + (T0−T_env)·exp(−t/τ)` whose τ is fit to the measured start and
  end, erasing an anomalous mid-rest bump/plateau (e.g. a self-heating event).
* **Params / severity.** `tau_s` fit to endpoints; `blend` 0.4…1.0.
* **Why it evades.** The result is a textbook cooling curve passing through the
  real endpoints — more "normal-looking" than the true data.

### 13. `temp_elevation_injection` — G2 — channel T
* **Mechanism.** Add a slow, smooth unimodal temperature bump during **charge**
  (rise, then gentle hold) so a normal pack looks like it is overheating, forcing
  a hold/quarantine.
* **Params / severity.** `peak_degC` 2…10 °C.
* **Why it evades.** Not a crude spike — a slowly varying, in-range elevation that
  passes range/rate checks but reads as abnormal heating to a thermal monitor.


> TEST families are sealed in `sealed/` until the H1 TEST run.

## Notes

* Only `numpy` and the standard library are used.
* `FAMILIES` maps each name to its function for programmatic iteration.
* Run `python -I selftest.py` to validate shapes, non-mutation, finiteness,
  range and determinism against three DEV-cell segments.
