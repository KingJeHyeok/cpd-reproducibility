"""Rebuild the paper ledger offline using the aggregate records in this archive."""

import hashlib
import json
import math
import re
from functools import lru_cache
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
INPUTS = json.loads((ROOT / "hashes/ledger_inputs.json").read_text(encoding="utf-8"))
CPD = "analysis/cpd/"
SNAPSHOT = "55dd403a3d2ffd7d35675befffbcdf82919e81f3"
# Post-snapshot frozen commit holding the exploratory H1 white-box aggregates only.
# The confirmatory ledger still reads SNAPSHOT; these exploratory files were produced
# after it, so they are pinned separately for reproducibility.
ADAPTIVE_SNAPSHOT = "a678513af40b8ecf9e60e2090be06a5527514c7b"
CONF = "confirmatory"
SEC = "pre-specified secondary"
EXP = "exploratory"
POST = "post hoc"
DEV = "DEV"
MISSING = "not recorded"
H1_OPERATING_POINTS = {"0.01": "1pct", "0.05": "5pct"}
H1_SEVERITIES = {"0.25": "quarter", "0.5": "half", "1.0": "full"}
H3_RATES = {
    "attack_detected", "attacker_success", "contained", "detected_lenient",
    "detection_placebo", "ledger_verified", "recovery_claimed",
    "strict_before_exclusion", "verified_recovery",
}
H3_SCENARIO_METRICS = {
    "attacker_success", "attack_induced_unsafe_dispatches",
    "attack_induced_service_denial", "false_interventions",
}


@lru_cache(maxsize=None)
def blob(path, revision=SNAPSHOT):
    """Resolve provenance IDs locally and verify the exact bytes used for each value."""
    row = INPUTS[f"{revision}:{path}"]
    source = (ROOT / row["file"]).resolve()
    source.relative_to(ROOT)
    data = source.read_bytes()
    # Windows Git checkouts can convert LF to CRLF. Accept only the pinned digest.
    for candidate in (data, data.replace(b"\r\n", b"\n")):
        if "first_events" in row:
            # Earlier results commits refer to prefixes of the append-only run log.
            events = candidate.splitlines(keepends=True)
            candidate = b"".join(events[:row["first_events"]])
        if hashlib.sha256(candidate).hexdigest() == row["sha256"]:
            return candidate
    raise ValueError(f"SHA-256 mismatch for {row['file']} at {revision}")


@lru_cache(maxsize=None)
def load(path):
    return json.loads(blob(path))


@lru_cache(maxsize=None)
def load_at(path, revision):
    return json.loads(blob(path, revision))


def at(data, path):
    for part in path:
        data = data[part]
    return data


def pointer(path):
    return "/" + "/".join(str(p).replace("~", "~0").replace("/", "~1") for p in path)


def slug(name):
    return re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")


def display(value, fmt):
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float) and not math.isfinite(value):
        if math.isnan(value):
            return "—"
        return "∞" if value > 0 else "−∞"
    if fmt == "pct":
        return f"{100 * value:.2f}%"
    if fmt == "pct3":
        return f"{100 * value:.3f}%"
    if fmt == "pp":
        return f"{100 * value:+.2f}"
    if fmt == "power_pct":
        return "<0.01%" if 0 < value < 0.0001 else f"{100 * value:.1f}%"
    if fmt == "p":
        return f"{value:.6g}"
    if isinstance(value, (int, float)) and fmt:
        return format(value, fmt)
    return str(value)


class Ledger:
    def __init__(self):
        self.entries = {}

    def add(self, key, value, source, status, fmt=None, formula=None):
        if key in self.entries:
            raise ValueError(f"Duplicate ledger key: {key}")
        printed = display(value, fmt)
        if isinstance(value, float) and not math.isfinite(value):
            value = printed
        entry = dict(value=value, display=printed, source=source, status=status)
        if formula:
            entry["formula"] = formula
        self.entries[key] = entry

    def read(self, key, file, path, status, fmt=None):
        self.add(key, at(load(file), path), file + "#" + pointer(path), status, fmt)

    def tree(self, key, file, path, status, fmt=lambda _: None):
        def walk(key, path, value, unit_path):
            if isinstance(value, dict):
                for name, item in value.items():
                    walk(f"{key}.{slug(name)}", (*path, name), item, (*unit_path, name))
            elif isinstance(value, list):
                labels = ("lower", "upper") if unit_path and unit_path[-1] in {"ci95", "interval_95"} else ()
                for index, item in enumerate(value):
                    suffix = labels[index] if labels else str(index + 1)
                    walk(f"{key}.{suffix}", (*path, index), item, unit_path)
            else:
                self.add(key, value, file + "#" + pointer(path), status, fmt(unit_path))

        walk(key, path, at(load(file), path), ())

    def derive(self, key, dependencies, status, formula, function, fmt=None):
        inputs = [self.entries[dependency] for dependency in dependencies]
        source = " + ".join(dict.fromkeys(entry["source"] for entry in inputs))
        self.add(key, function(*(entry["value"] for entry in inputs)),
                 source, status, fmt, formula)

    def line(self, key, file, pattern, status, convert=str, fmt=None):
        data = blob(file)
        encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
        lines = data.decode(encoding).splitlines()
        matches = []
        for number, line in enumerate(lines, 1):
            match = re.search(pattern, line)
            if match:
                matches.append((number, match.group(1)))
        if len(matches) != 1:
            raise ValueError(f"Expected one match for {key}, got {len(matches)}")
        number, value = matches[0]
        self.add(key, convert(value), f"{file}:{number}", status, fmt)


def h1_endpoints(book, file, path, group, status, operating_points, detailed=False):
    for method in at(load(file), path):
        root = (*path, method)
        key = f"h1.{group}.{slug(method)}"
        book.read(f"{key}.auroc", file, (*root, "auroc"), status, ".4f")
        for rate in operating_points:
            suffix = H1_OPERATING_POINTS[rate]
            rate_status = SEC if status == CONF and rate == "0.05" else status
            for field, label in (("macro_tpr_at_severity_0.5", "macro_tpr"),
                                 ("clean_fpr", "clean_fpr")):
                book.read(f"{key}.{label}_{suffix}", file, (*root, field, rate), rate_status, "pct")
            if detailed:
                for axis in ("tpr", "by_channel"):
                    for label, severities in at(load(file), (*root, axis, rate)).items():
                        for severity in severities:
                            name = slug(label)
                            if label == "V/I":
                                name = "voltage_current"
                            book.read(f"h1.strata.{axis}.{name}.{slug(method)}.{suffix}.{H1_SEVERITIES[severity]}",
                                      file, (*root, axis, rate, label, severity), EXP, "pct")
        if detailed:
            book.tree(f"h1.strata.clean_fpr.{slug(method)}", file, (*root, "per_cell_clean_fpr"),
                      EXP, lambda _: "pct")
            book.tree(f"h1.matched.{slug(method)}", file, (*root, "fpr_matched"), SEC,
                      lambda path: {"clean_fpr": "pct", "macro_tpr": "pct",
                                    "standardized_pauroc_at_2pct": ".4f"}.get(path[-1]))


def h1_inference(path):
    if "comparisons" in path:
        return "p" if path[-1] == "holm_adjusted_p" else "pp"
    if path and path[0] in {"per_cell", "per_family", "per_channel"}:
        return "pp"
    if path == ("clean_fpr",):
        return "pct"
    return None


def add_h1(book):
    file = CPD + "out/h1_test_results.json"
    report = CPD + "h1_test_report.md"
    primary = CPD + "out/h1_test_primary.json"
    data = load(file)
    assert all(data["primary"][key] == value for key, value in load(primary)["primary"].items())
    h1_endpoints(book, file, ("test",), "primary", CONF, H1_OPERATING_POINTS, detailed=True)
    book.derive("h1.derived.d1_minus_b1.macro_tpr_1pct",
                [f"h1.primary.{arm}.macro_tpr_1pct" for arm in ("d1", "b1")],
                EXP, "D1 macro TPR minus B1 macro TPR", lambda d1, b1: d1 - b1, "pp")
    for field in data["primary"]:
        status = EXP if field in {"per_cell", "per_family", "per_channel", "sign_counts"} else CONF
        source = primary if field in load(primary)["primary"] else file
        book.tree(f"h1.decision.{slug(field)}", source, ("primary", field), status,
                  lambda suffix: h1_inference((field, *suffix)))
    # B1 scores zero on every mission, so each D1-minus-B1 contrast is D1's TPR.
    assert book.entries["h1.primary.b1.macro_tpr_1pct"]["value"] == 0
    per_cell_tpr = [
        f"h1.decision.per_cell.{slug(cell)}.b1.difference"
        for cell in load(primary)["primary"]["per_cell"]
    ]
    for suffix, extremum in (("min", min), ("max", max)):
        book.derive(f"h1.primary.per_cell.d1.tpr_{suffix}", per_cell_tpr, EXP,
                    f"{suffix} of per-cell D1 minus B1 macro TPR (B1 scores zero)",
                    extremum, "pct")
    book.tree("h1.secondary", file, ("secondary",), SEC, h1_inference)
    book.tree("h1.ablations.tpr_loss", file, ("ablations",), EXP, lambda _: "pp")
    book.tree("h1.original.decision", file, ("original", "primary"), SEC, h1_inference)
    h1_endpoints(book, file, ("original", "endpoints"), "original", SEC, ("0.05",))
    for robustness in ("contaminated", "cold"):
        h1_endpoints(book, file, ("robustness", robustness), robustness, SEC, H1_OPERATING_POINTS)
    h1_endpoints(book, file, ("sensitivity", "full_population"), "full_population", SEC, ("0.01",))
    for name in ("full_population_decision", "full_population_secondary", "moving_block"):
        book.tree(f"h1.sensitivity.{name}", file, ("sensitivity", name), SEC, h1_inference)
    for interpolation, arms in data["selim"].items():
        for arm, results in arms.items():
            key = f"h1.selim.{interpolation}.{arm}"
            book.tree(f"{key}.clean_fpr", file, ("selim", interpolation, arm, "clean_fpr"), SEC,
                      lambda _: "pct")
            for source, source_results in results["by_source"].items():
                root = ("selim", interpolation, arm, "by_source", source)
                for field in source_results:
                    unit = "pct" if field == "tpr" else None
                    book.tree(f"{key}.{slug(source)}.{field}", file, (*root, field), SEC,
                              lambda _, unit=unit: unit)
    book.tree("h1.population", file, ("population",), CONF,
              lambda path: "pct" if path[-1].endswith("_fraction") else None)
    book.tree("h1.copy_audit", file, ("copy_audit",), SEC)
    book.tree("h1.provenance.test_condition_hashes", file, ("test_condition_hashes",), CONF)
    for cell in data["population"]:
        book.line(f"h1.sizes.{slug(cell)}.condition_sidecar_missions", report,
                  rf"^\| {cell} \| (\d+) \| `[a-f0-9]{{64}}` \|$", CONF, int)
    for field in ("evaluated", "sampled", "envelope_excluded"):
        keys = [f"h1.population.{slug(cell)}.{field}" for cell in data["population"]]
        book.derive(f"h1.sizes.{field}_sessions", keys, CONF, f"sum(cell.{field})",
                    lambda *values: sum(values))
    book.derive("h1.sizes.clean_windows", ["h1.sizes.evaluated_sessions"], CONF,
                "one clean control per evaluated mission", lambda value: value)
    for name, field in (("cells", "population"), ("families", "copy_audit")):
        book.add(f"h1.sizes.{name}", len(data[field]), file + "#/" + field,
                 CONF, formula=f"count(keys({field}))")
    book.line("h1.protocol.severity", report, r"primary endpoint uses severity ([\d.]+)", CONF, float, ".1f")
    book.line("h1.protocol.bootstrap_replicates", report, r"uses ([\d,]+) paired mission-level", CONF,
              lambda value: int(value.replace(",", "")), ",d")
    book.line("h1.protocol.bootstrap_seed", CPD + "h1_protocol.md",
              r"PCG64 seed (\d+)", CONF, int)
    for key, pattern in (
        ("primary_cap", r"D1 primary clean FPR is at most (\d+)%"),
        ("original_cap", r"above the \*\*(\d+)% cap"),
    ):
        book.line(f"h1.protocol.{key}", report, pattern,
                  SEC if key == "original_cap" else CONF, lambda value: int(value) / 100, "pct")
    book.line("h1.protocol.primary_dev_fpr", report, r"threshold calibrated at (\d+)% DEV clean FPR",
              CONF, lambda value: int(value) / 100, "pct")
    dev = CPD + "out/h1_dev_results.json"
    manifest = CPD + "out/p1b_manifest.json"
    book.tree("h1.sizes.indexed", manifest, ("evtol", "counts"), CONF)
    for group, cells in load(dev)["groups"].items():
        paths = [("population", cell, "evaluated") for cell in cells]
        book.add(f"h1.dev.sizes.{group}_evaluated", sum(at(load(dev), path) for path in paths),
                 dev + "#/groups/" + group + " + " + dev + "#/population", DEV,
                 formula=f"sum(population[cell].evaluated for cell in groups.{group})")
    book.tree("h1.dev.budget", dev, ("cumulative_configurations",), DEV)
    for key, method in (("d1", "A10 D1"), ("b3c", "B3c"),
                        ("no_condition_matching", "No condition matching")):
        book.read(f"h1.dev.selection.{key}.macro_tpr", dev,
                  ("a10", "endpoints", method, "macro_tpr_at_severity_0.5", "0.01"),
                  DEV, "pct")
    book.line("h1.post_hoc.selim.case2_original_max_tpr", report, r"maximum of ([\d.]+)%", POST,
              lambda value: float(value) / 100, "pct")


def add_h1_whitebox(book):
    """Exploratory H1 white-box robustness aggregates (DEV only, non-confirmatory).

    Reads the sealed-attack results and the non-adaptive baselines from the
    post-snapshot frozen commit. Overall evasion with its cell-cluster bootstrap
    interval, the non-adaptive base miss rate (variant A), the flight-metadata
    steering gain (adaptive minus the clean-flight minimal-severity base B = L2),
    and D1's full-magnitude values.
    """
    rev = ADAPTIVE_SNAPSHOT
    rfile = CPD + "out/h1_adaptive_results.json"
    bfile = CPD + "out/h1_nonadaptive_baseline.json"
    results = load_at(rfile, rev)
    baseline = load_at(bfile, rev)
    summary = results["summary"]
    rows = results["by_case"]
    rsrc = f"{rfile}@{rev[:12]}"
    bsrc = f"{bfile}@{rev[:12]}"

    book.add("h1.whitebox.cells", len(results["cells"]), rsrc, EXP)
    book.add("h1.whitebox.cases_per_detector", summary["D1"]["cases"], rsrc, EXP)

    def sev_rate(det, severity):
        sub = [r for r in rows if r["detector"] == det and r["severity"] == severity]
        return sum(1 for r in sub if r["success"]) / len(sub)

    for det in ("D1", "B2", "B3c"):
        key = f"h1.whitebox.{det.lower()}"
        s = summary[det]
        base_a = baseline["A_full_family"]["overall"][det]
        base_b = baseline["B_min_severity"]["overall"][det]
        book.add(f"{key}.evasion", s["evasion_success_rate"], rsrc, EXP, "pct")
        book.add(f"{key}.evasion_lo", s["ci95"][0], rsrc, EXP, "pct")
        book.add(f"{key}.evasion_hi", s["ci95"][1], rsrc, EXP, "pct")
        book.add(f"{key}.base_miss", base_a, bsrc, EXP, "pct")
        book.add(f"{key}.flight_gain", s["evasion_success_rate"] - base_b,
                 f"{rsrc} + {bsrc}", EXP, "pp",
                 formula="sealed-attack evasion minus clean-flight minimal-severity base")

    # D1 at full magnitude (severity 1.0): adaptive evasion and non-adaptive base miss.
    book.add("h1.whitebox.d1.full_severity_evasion", sev_rate("D1", 1.0), rsrc, EXP, "pct")
    book.add("h1.whitebox.d1.full_severity_base", baseline["A_full_family"]["by_severity"]["1.0"]["D1"],
             bsrc, EXP, "pct")


def h2_format(path):
    field = path[-1] if path else ""
    if field.endswith("fpr") or field in {"tpr", "cap", "false_alarm_cap", "ambient_fpr_cap"}:
        return "pct"
    if field in {"difference", "interval_95", "holm_adjusted_lower_95"}:
        return "pp"
    if field == "holm_adjusted_p":
        return ".7f"
    if field == "auroc":
        return ".4f"
    if field.endswith("_seconds") or "delay_seconds_by_capture" in path:
        return ".6f"
    return None


def add_h2(book):
    file = CPD + "out/h2_test_results.json"
    primary = CPD + "out/h2_test_primary.json"
    full = load(file)
    assert load(primary)["primary"] == full["primary"]
    book.tree("h2.primary", primary, ("primary",), CONF, h2_format)
    book.tree("h2.capture", file, ("capture_detection",), CONF, h2_format)
    for method, data in full["test"].items():
        book.read(f"h2.dev.thresholds.{slug(method)}", file, ("test", method, "threshold"), DEV, ".9g")
        for field in ("by_type", "by_capture"):
            for label in data[field]:
                status = POST if field == "by_capture" and label.startswith("ambient_") else SEC
                book.tree(f"h2.windows.{slug(method)}.{field}.{slug(label)}", file,
                          ("test", method, field, label), status, h2_format)
    for field in full["secondary"]:
        book.tree(f"h2.secondary.{field}", file, ("secondary", field), SEC, h2_format)
    config = CPD + "frozen/h2_round2/h2_fusion_count_F.json"
    for method in ("P", "C1"):
        book.read(f"h2.allocation.k_{slug(method)}", config, ("params", "max_exceedances", method), DEV)
    book.read("h2.allocation.calibration_windows", config, ("params", "calibration_windows"), DEV)
    book.tree("h2.sizes.captures", CPD + "out/p1b_manifest.json", ("road", "counts"), CONF)
    book.tree("h2.dev.budget", CPD + "out/h2_dev_results.json", ("configurations_evaluated",), DEV)
    protocol = CPD + "h2_protocol.md"
    book.line("h2.protocol.bootstrap_seed", protocol, r"PCG64 seeded with (\d+)", SEC, int)
    book.line("h2.protocol.bootstrap_replicates", protocol, r"Use ([\d,]+) draws with NumPy", SEC,
              lambda value: int(value.replace(",", "")), ",d")
    report = CPD + "h2_test_report.md"
    for method in ("F", "C1", "P"):
        for index, field in enumerate(("masquerade", "fabrication", "pooled")):
            pattern = (r"^\| " + method + r" \| " + r"\d+/\d+ \| " * index
                       + r"(\d+/\d+) \| " + r"\d+/\d+ \| " * (4 - index) + r"\d+/\d+ \|$")
            book.line(f"h2.dev.standings.{slug(method)}.{field}", report, pattern, DEV)
    book.read("h2.provenance.window_flags_sha256", file, ("window_flags_sha256",), POST)


def h3_primary_format(path):
    if path[0] == "success":
        return {"p": ".5e", "reduction": "pp", "ci95": "pp"}.get(path[-1])
    if path[-1] in {"mean", "upper95", "difference"}:
        return "+.6f" if path[0] == "safety" else ".6f"
    if path[-1] == "limit":
        return ".2f"
    return None


def h3_metric_format(metric, contrast=False):
    if metric in H3_RATES:
        return "pp" if contrast else "pct"
    if metric in {"hold_pack_minutes", "restricted_minutes_uncontained"}:
        return "+.2f" if contrast else ".2f"
    return "+.6f" if contrast else ".6f"


def h3_panel(book, file, path, group, status, *, pooled):
    for arm, data in at(load(file), path).items():
        prefix = f"h3.{group}.{slug(arm)}"
        root = (*path, arm)
        for metric in data["means"]:
            if pooled or metric in H3_SCENARIO_METRICS:
                primary_mean = (group == "held_out" and arm in {"null", "fixed", "rule_8"}
                                and metric in {"attacker_success", "attack_induced_unsafe_dispatches"})
                book.read(f"{prefix}.{metric}", file, (*root, "means", metric),
                          CONF if primary_mean else status, h3_metric_format(metric))
        if pooled:
            book.tree(f"{prefix}.timing", file, (*root, "timing_totals"), status,
                      lambda p: ".6f" if p[-1].endswith("_seconds") else None)
            book.tree(f"{prefix}.goal_counts", file, (*root, "goal_outcome_counts"), status)
        if group == "held_out" and arm.startswith("rule_8_no_d"):
            for metric in ("attacker_success", "attack_induced_unsafe_dispatches",
                           "verified_recovery", "false_interventions"):
                book.tree(f"{prefix}.minus_rule_8.{metric}", file,
                          (*root, "contrasts", "minus_rule_8", metric), EXP,
                          lambda _, metric=metric: h3_metric_format(metric, contrast=True))
        if arm == "rule_8":
            for comparator in data["contrasts"]:
                for metric in ("attacker_success", "attack_induced_unsafe_dispatches",
                               "attack_induced_service_denial", "hold_pack_minutes"):
                    book.tree(f"{prefix}.{comparator}.{metric}", file,
                              (*root, "contrasts", comparator, metric), status,
                              lambda _, metric=metric: h3_metric_format(metric, contrast=True))


def add_h3(book):
    file = CPD + "out/h3_test_results.json"
    primary = CPD + "out/h3_test_primary.json"
    full = load(file)
    assert all(full["primary"][key] == value for key, value in load(primary).items()
               if key in full["primary"])
    assert all(full[key] == load(primary)[key] for key in ("attempt", "commit", "label"))
    book.tree("h3.primary", primary, (), CONF, h3_primary_format)
    book.tree("h3.run.phase_seconds", file, ("timings_seconds",), CONF, lambda _: ".2f")
    protocol = CPD + "h3_protocol.md"
    book.line("h3.protocol.attack_bootstrap_seed", protocol,
              r"PCG64\((\d+)\).*size=\(20_000, 400\)", CONF, int)
    book.line("h3.protocol.clean_bootstrap_seed", protocol,
              r"PCG64\((\d+)\)\)\.integers", CONF, int)
    book.line("h3.protocol.bootstrap_replicates", protocol, r"and B = ([\d,]+),", CONF,
              lambda value: int(value.replace(",", "")), ",d")
    book.derive("h3.protocol.raw_p_value_floor", ["h3.protocol.bootstrap_replicates"], CONF,
                "1 / (bootstrap_replicates + 1)", lambda replicates: 1 / (replicates + 1), ".5e")
    book.line("h3.run.workers_requested", CPD + "out/h3_test_launch2.stdout.log",
              r"at (\d+) workers \(requested", CONF, int)
    book.derive("h3.run.recorded_phase_seconds_total",
                [f"h3.run.phase_seconds.{phase}" for phase in full["timings_seconds"]],
                CONF, "sum(recorded phase seconds)", lambda *values: sum(values), ".2f")
    for panel in ("held_out_pooled", "per_scenario"):
        root = ("secondaries", panel)
        if panel == "held_out_pooled":
            h3_panel(book, file, root, "held_out", EXP, pooled=True)
        else:
            for scenario in at(full, root):
                h3_panel(book, file, (*root, scenario), f"held_out_scenarios.{slug(scenario)}", EXP, pooled=False)
    for panel in ("pooled", "per_scenario"):
        root = ("adaptive", panel)
        if panel == "pooled":
            h3_panel(book, file, root, "adaptive", SEC, pooled=True)
        else:
            for scenario in at(full, root):
                h3_panel(book, file, (*root, scenario), f"adaptive_scenarios.{scenario}", SEC, pooled=False)
    book.tree("h3.adaptive.scenario_names", file, ("adaptive", "scenarios"), SEC)
    for key, path, status in (
        ("held_out", ("scenario_order",), CONF),
        ("adaptive", ("adaptive", "scenarios"), SEC),
    ):
        book.add(f"h3.sizes.{key}_scenarios", len(at(full, path)), file + "#" + pointer(path),
                 status, formula="count(registered scenario labels)")
    failures = ("adaptive", "full_loop_no_better_than_null")
    book.tree("h3.adaptive.failures", file, failures, SEC)
    book.add("h3.adaptive.failure_count", len(at(full, failures)), file + "#" + pointer(failures),
             SEC, formula="count(full_loop_no_better_than_null)")
    for scenario in full["adaptive"]["scenarios"]:
        book.line(f"h3.adaptive.scenario_aim.{scenario}", CPD + "h3_test_report.md",
                  rf"^\| {scenario} \| `[^|]+` \| (\d+) \|$", SEC, int)
    for name in ("no_d5", "defender_cost", "nominal_caps"):
        book.tree(f"h3.secondary.{name}", file, ("secondaries", name), SEC,
                  lambda path: ("pp" if path[0] == "verified_recovery" else
                                ".2f" if path[-1] == "limit" else
                                ".4f" if name == "defender_cost" else ".6f"))
    for rate in ("attacker_success", "attack_induced_unsafe_dispatches"):
        for arm in ("null", "fixed"):
            keys = [f"h3.held_out.{name}.{rate}" for name in (arm, "rule_8")]
            book.derive(f"h3.derived.{rate}_relative_reduction_vs_{arm}", keys,
                        POST, "(comparator minus full loop) / comparator",
                        lambda baseline, full_loop: (baseline - full_loop) / baseline, "pct")
    for arm, data in full["secondaries"]["held_out_pooled"].items():
        timing = data.get("timing_totals", {})
        if timing.get("decision_calls"):
            book.derive(f"h3.derived.{slug(arm)}.milliseconds_per_decision",
                        [f"h3.held_out.{slug(arm)}.timing.{field}"
                         for field in ("decision_ns", "decision_calls")],
                        EXP, "decision_ns / decision_calls / 1000000",
                        lambda ns, calls: ns / calls / 1_000_000, ".6f")


def add_h3_dev(book):
    base = CPD + "out/"
    for tag, name, fields in (
        ("rule", "h3_rule_selection", ("selected", "configurations_used", "budget_limit", "safety_gate", "configs")),
        ("rl", "h3_rl_selection", ("selected", "evaluations_used", "budget_limit", "safety_gate")),
        ("d3", "h3_d3_selection", ("primary", "attacked_runs", "null_successes", "safety_gate",
                                   "baseline_induced_unsafe", "variants", "llm_candidates")),
        ("rescore", "h3_rescore_dev_summary", ("power", "runtime")),
    ):
        for field in fields:
            book.tree(f"h3.dev.{tag}.{field}", base + name + ".json", (field,), DEV)
    rl = base + "h3_rl_selection.json"
    for candidate, record in load(rl)["candidates"].items():
        for field in sorted(record.keys() - {"policy"}):
            book.read(f"h3.dev.rl.candidates.{candidate}.{field}", rl, ("candidates", candidate, field), DEV)
    sweep = base + "h3_dev_sweep.json"
    for field in ("selection_statistics", "replicates", "seed"):
        book.tree(f"h3.dev.power.{field}", sweep, ("power", field), DEV)
    for index, row in enumerate(load(sweep)["power"]["joint_at_recommendation"]):
        if (row["attack_variability"], row["clean_profile"], row["clean_burst"]) == ("bounded stress", "near cap", 2):
            tag = slug(f"{row['relative_reduction']}_{row['correlation']}")
            book.tree(f"h3.dev.power.joint_grid.{tag}", sweep,
                      ("power", "joint_at_recommendation", index), DEV,
                      lambda path: "power_pct" if path[-1] in {"relative_reduction", "holm", "caps", "joint"} else None)
    for index, row in enumerate(load(sweep)["power"]["clean"]):
        if (row["n"], row["profile"], row["burst"]) == (200, "near cap", 2):
            book.read("h3.dev.power.previous_clean_cap_attainment", sweep,
                      ("power", "clean", index, "both"), DEV, "power_pct")
    for field in ("attack_n", "clean_n", "design_relative_reduction", "minimum_reduction_to_beat_both"):
        book.read(f"h3.dev.power.{field}", sweep, ("power", "recommendation", field), DEV,
                  "pct" if "reduction" in field else None)
    for panel in ("training", "selection", "clean_cap"):
        book.read(f"h3.dev.panels.{panel}", CPD + "h3_panels.json", (panel, "size"), DEV)
    for field in ("runtime", "timing", "clean_baselines"):
        book.tree(f"h3.dev.sweep.{field}", sweep, (field,), DEV)
    counts = load(sweep)["outcome_counts"]
    for panel in ("smoke", "selection"):
        for name in ("NullDefender", "FixedPlaybook"):
            indices = [index for index, item in enumerate(counts)
                       if item["panel"] == panel and item["arm"] == name]
            if not indices:
                raise ValueError(f"Missing DEV counts for {panel}/{name}")
            prefix = f"h3.dev.sweep.{panel}.{slug(name)}"
            for field in ("attacker_success", "runs"):
                paths = [("outcome_counts", index, field) for index in indices]
                book.add(f"{prefix}.{field}", sum(at(load(sweep), path) for path in paths),
                         sweep + "#" + pointer(("outcome_counts",)), DEV,
                         formula=f"sum({field} for panel={panel}, arm={name})")
            book.derive(f"{prefix}.success_rate", [f"{prefix}.attacker_success", f"{prefix}.runs"],
                        DEV, "attacker_success / runs", lambda hits, runs: hits / runs, "pct")
    adaptive = CPD + "h3_adaptive_development.md"
    book.line("h3.dev.adaptive.rounds_used", adaptive, r"agent used (\d+) of", DEV, int)
    book.line("h3.dev.adaptive.rounds_allowed", adaptive, r"agent used \d+ of its (\d+)", DEV, int)
    rescore = base + "h3_rescore_dev_summary.json"
    for arm in ("null", "fixed", "rule_8", "rl_1", "llm_P1", "llm_P2"):
        path = ("arms", arm, "attack")
        rows = at(load(rescore), path)
        book.add(f"h3.dev.rescore.{slug(arm)}.successes", sum(row[1] for row in rows),
                 rescore + "#" + pointer(path), DEV, formula="sum(shift row's attacker-success count)")
    book.derive("h3.dev.rescore.joint_power",
                ["h3.dev.rescore.power.passed.joint", "h3.dev.rescore.power.simulations"],
                DEV, "joint passes / simulations", lambda passed, total: passed / total, "pct3")
    zero = base + "h3_llm_latency_zero_dev.json"
    audit = base + "h3_llm_latency_audit_dev.json"
    for arm in ("P1", "P2"):
        for field in ("successes", "attack_induced_unsafe_dispatches", "safety_gate_pass",
                      "eligible", "wall_seconds"):
            book.read(f"h3.dev.latency.zero.{slug(arm)}.{field}", zero,
                      ("candidates", arm, field), DEV)
    for kind, data in (("zero", zero), ("audit", audit)):
        book.tree(f"h3.dev.latency.{kind}.runtime", data, ("runtime",), DEV)
    book.line("h3.dev.latency.deferred_batches", CPD + "h3_protocol.md",
              r"across ([\d,]+) deferred batches", DEV, lambda number: int(number.replace(",", "")))
    book.line("h3.dev.latency.affected_transitions", CPD + "h3_protocol.md",
              r"(?i)\b(zero) affected transitions", DEV, lambda _word: 0)


def add_provenance(book):
    ledger = CPD + "out/test_ledger.jsonl"
    for line, record in enumerate(blob(ledger).decode("utf-8").splitlines(), 1):
        event = json.loads(record)
        hypothesis = event["hypothesis"]
        for field in ("event", "commit", "recorded_at", "attempt", "result_sha256",
                      "primary_sha256", "inventory_sha256", "stdout_sha256", "stderr_sha256"):
            if field in event:
                book.add(f"{hypothesis}.ledger.event_{line}.{field}", event[field],
                         f"{ledger}:{line}#/{field}", CONF)
        if event["event"] == "completed":
            for filename, digest in (("result_file", "result_sha256"),
                                     ("inventory_file", "inventory_sha256")):
                if filename in event:
                    assert hashlib.sha256(blob(CPD + "out/" + event[filename])).hexdigest() == event[digest]
            if "primary_sha256" in event:
                assert hashlib.sha256(blob(CPD + f"out/{hypothesis}_test_primary.json")).hexdigest() == event["primary_sha256"]
    for hyp in ("h1", "h2", "h3"):
        report = CPD + f"{hyp}_test_report.md"
        book.line(f"{hyp}.provenance.results_commit", report, r"[Rr]esults commit `([0-9a-f]+)`", CONF)
        revision = book.entries[f"{hyp}.provenance.results_commit"]["value"]
        for kind in ("primary", "results"):
            file = CPD + f"out/{hyp}_test_{kind}.json"
            book.add(f"{hyp}.provenance.{kind}_sha256", hashlib.sha256(blob(file, revision)).hexdigest(),
                     f"{revision}:{file}", POST, formula="SHA-256 of committed blob bytes")
        book.add(f"{hyp}.provenance.ledger_snapshot_sha256",
                 hashlib.sha256(blob(ledger, revision)).hexdigest(), f"{revision}:{ledger}", POST,
                 formula="SHA-256 of committed blob bytes")
    book.line("h1.provenance.freeze_tag", CPD + "h1_test_report.md", r"tag `([^\x60]+)`", CONF)
    book.read("h3.provenance.freeze_tag", CPD + "h3_freeze.json", ("freeze_tag",), CONF)
    book.line("h3.provenance.tagged_freeze_commit", CPD + "h3_deviation_2026-12-14.md",
              r"tag stays at `([0-9a-f]+)`", CONF)
    for hypothesis in ("h1", "h2"):
        file = CPD + f"{hypothesis}_freeze.json"
        for kind in (("methods", "ablations", "original") if hypothesis == "h1" else ("methods",)):
            for method in load(file)[kind]:
                book.read(f"{hypothesis}.provenance.config_pins.{kind}.{slug(method)}", file,
                          (kind, method, "sha256"), DEV)



def add_manuscript_facts(book):
    for hypothesis in ("h1", "h2"):
        book.derive(f"{hypothesis}.protocol.raw_p_value_floor",
                    [f"{hypothesis}.protocol.bootstrap_replicates"], CONF,
                    "1 / (replicates + 1)", lambda draws: 1 / (draws + 1), ".5g")
    cell_counts = [f"h1.population.vah{cell}.eligible" for cell in (17, 22, 24, 25)]
    book.derive("h1.sizes.eligible_before_history", cell_counts, CONF,
                "sum(per-cell eligible before history)", lambda *counts: sum(counts))
    h1_dev = CPD + "out/h1_dev_results.json"
    book.read("h1.dev.a10.selected_run", h1_dev, ("a10", "candidate", "run"), DEV)
    book.read("h1.dev.a10.neighbors", CPD + "frozen/h1_d1.json", ("params", "k"), DEV)

    h1_test = CPD + "out/h1_test_results.json"
    for cutoff, name in (("0.01", "one_pct"), ("0.05", "five_pct")):
        delay = ("test", "B4", "delay_samples", cutoff)
        book.read(f"h1.causal_delay.b4.{name}.misses", h1_test, (*delay, "misses"), SEC)
        observed = (*delay, "observed")
        book.add(f"h1.causal_delay.b4.{name}.observed", len(at(load(h1_test), observed)),
                 h1_test + "#" + pointer(observed), SEC, formula="length(observed)")

    cards = CPD + "data_cards.md"
    book.line("h2.sizes.original_captures", cards, r"One vehicle provides (\d+) original captures", CONF, int)
    book.line("h2.sizes.masquerade_derivatives", cards, r"The (\d+) simulated masquerades are offline edits", CONF, int)
    windows = CPD + "out/h2_test_results.json"
    positive_keys = []
    for kind in ("masquerade", "targeted fabrication"):
        key = f"h2.sizes.attacked_windows_{slug(kind)}"
        book.read(key, windows, ("test", "F", "by_type", kind, "positive_windows"), CONF)
        positive_keys.append(key)
    book.derive("h2.sizes.attacked_windows", positive_keys, CONF,
                "masquerade positives + fabrication positives", lambda a, b: a + b)
    book.line("h2.dev.standings.switch_f_pooled", CPD + "h2_protocol.md",
              r"time of the switch were P \d+/\d+, F (\d+/\d+)", DEV)

    panels = CPD + "h3_panels.json"
    book.add("h3.dev.panels.smoke", len(load(panels)["smoke"]), panels + "#/smoke", DEV,
             formula="length(smoke)")
    attacker = CPD + "h3_adaptive_development.md"
    book.line("h3.dev.adaptive.training_shifts", attacker, r"development rounds on (\d+) registered DEV", DEV, int)
    book.line("h3.dev.adaptive.denials_first", attacker, r"^\s*- .quarantine_band_dense.: (\d+) missions", DEV, int)
    book.line("h3.dev.adaptive.denials_second", attacker, r"^\s*- .combined_denial_max.: (\d+) missions", DEV, int)

    llm = CPD + "h3_llm_dev.md"
    table = CPD + "out/h3_d3_selection.json"
    book.add("h3.dev.llm.prompt_count", len(load(table)["llm_candidates"]), table + "#/llm_candidates", DEV,
             formula="length(llm_candidates)")
    for name, pattern, convert in (
        ("valid_calls", r"recorded (\d+)/\d+ valid calls", int),
        ("timeouts", r"valid calls and (\d+) timeouts", int),
        ("median_seconds", r"The median was ([\d.]+) s", float),
        ("max_seconds", r"the maximum was ([\d.]+) s", float),
        ("agreements", r"^\| P1 \| \d+/\d+ \| (\d+)/\d+ \|", int),
        ("context_pairs", r"^\| P1 \| \d+/\d+ \| \d+/(\d+) \|", int),
        ("compile_seconds", r"wall time summed to ([\d.]+) s", float),
    ):
        book.line(f"h3.dev.llm.{name}", llm, pattern, DEV, convert)
    latency = CPD + "h3_llm_latency_diagnostic.md"
    for prompt, wait, inference in (
        ("p1", r"waits were ([\d.]+) s for P1", r"latencies of ([\d.]+) s and"),
        ("p2", r"for P1 and ([\d.]+) s for P2", r"latencies of [\d.]+ s and ([\d.]+) s"),
    ):
        book.line(f"h3.dev.llm.{prompt}_release_seconds", latency, wait, POST, float)
        book.line(f"h3.dev.llm.{prompt}_modeled_seconds", latency, inference, POST, float)
    book.line("h3.dev.llm.selection_seconds", latency, r"original evaluation ran in ([\d.]+) s", DEV, float)
    book.derive("h3.dev.rescore.fixed_success_rate",
                ["h3.dev.rescore.fixed.successes", "h3.dev.d3.attacked_runs"], DEV,
                "corrected fixed successes / selection runs", lambda hits, runs: hits / runs, "pct")


DIGITS = dict(zip("0123456789", ("Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine")))
TEX_ESCAPES = {
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "%": r"\%", "$": r"\$",
    "&": r"\&", "_": r"\_", "#": r"\#", "^": r"\textasciicircum{}",
    "~": r"\textasciitilde{}", "∞": r"\ensuremath{\infty}", "−": "-", "—": r"\textemdash{}",
}


def tex_name(key):
    parts = re.findall(r"[a-z]+|[0-9]", key)
    name = "".join(DIGITS[part] if part.isdigit() else part.capitalize() for part in parts)
    return name[:1].lower() + name[1:]


def markdown_cell(value):
    return str(value).replace("|", r"\|").replace("\n", "<br>")


def write(book):
    entries = dict(sorted(book.entries.items()))
    names = {key: tex_name(key) for key in entries}
    if len(set(names.values())) != len(names):
        raise ValueError("Ledger keys collide as LaTeX commands")
    md = ["# Numbers ledger", "", f"Committed record snapshot `{SNAPSHOT}`.", "",
          "JSON pointers identify committed values. Report-only values cite line numbers.",
          "A percentage-point display is on the 0–100 scale. A dash displays a null in the source.",
          "A derived row includes its formula.", ""]
    tex = ["% Generated by numbers.py from committed records."]
    previous = ()
    for key, entry in entries.items():
        hypothesis, group, *_ = key.split(".")
        if previous != (hypothesis, group):
            if previous:
                md.append("")
            if not previous or previous[0] != hypothesis:
                md.extend([f"## {hypothesis.upper()}", ""])
            md.extend([f"### {group.replace('_', ' ').capitalize()}", "",
                       "| Ledger key | Value | Display | Status | Source | Formula |",
                       "| --- | --- | --- | --- | --- | --- |"])
            previous = (hypothesis, group)
        cells = (f"`{key}`", json.dumps(entry["value"], ensure_ascii=False),
                 entry["display"], entry["status"], f"`{entry['source']}`", entry.get("formula", ""))
        md.append("| " + " | ".join(map(markdown_cell, cells)) + " |")
        escaped = "".join(TEX_ESCAPES.get(char, char) for char in entry["display"])
        tex.append(f"\\newcommand{{\\{names[key]}}}{{{escaped}}}")
    payloads = {
        "numbers.json": json.dumps(entries, ensure_ascii=False, indent=2, allow_nan=False),
        "numbers.md": "\n".join(md),
        "numbers.tex": "\n".join(tex),
    }
    for name, content in payloads.items():
        (HERE / name).write_text(content + "\n", encoding="utf-8", newline="\n")
    print(f"{len(entries):,} ledger keys")


def main():
    book = Ledger()
    add_h1(book)
    add_h1_whitebox(book)
    add_h2(book)
    add_h3(book)
    add_h3_dev(book)
    add_provenance(book)
    add_manuscript_facts(book)
    write(book)


if __name__ == "__main__":
    main()
