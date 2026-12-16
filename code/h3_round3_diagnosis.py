"""Offline audit data for the H3 round-2 D5 ablation."""

from collections import Counter, defaultdict

from h3_outcomes import _physical


D5_CASES = ("compromised", "false_alarm", "physical_fault", "unavailable")


def audit_case(run, reference):
    def extract(trace):
        missed, late, unsafe, energy, hazard, *_ = _physical(trace)
        return dict(missed=sorted(missed), late=sorted(late), unsafe=sorted(unsafe),
                    energy=sorted(energy), hazard=sorted(hazard),
                    dispatches=trace["dispatch_audit"],
                    truth=[row for row in trace["truth_records"] if row["kind"] == "dispatch_truth"],
                    reads=trace["independent_measurements"],
                    controls=[{key: row[key] for key in ("t", "kind", "effect", "pack", "channel", "until", "request")
                               if key in row}
                              for row in trace["defender_log"] if row["status"] == "executed" and "effect" in row],
                    deadlines=trace["mission_deadlines"])

    return {"attack": extract(run["trace"]), "reference": extract(reference["trace"])}


def index_rows(rows, key):
    return {row[key]: row for row in rows}


def controlled_pack(run, pack, time):
    active = [row for row in run["controls"] if row["pack"] == pack
              and row["t"] <= time < row.get("until", row["t"])]
    for effect in ("pack_quarantined", "pack_held"):
        if control := next((row for row in reversed(active) if row["effect"] == effect), None):
            return control
    return None


def unsafe_mechanism(mission, full, comparator, decisions, reference_full):
    truth = index_rows(full["truth"], "mission")[mission]
    dispatch = index_rows(full["dispatches"], "mission")[mission]
    old = index_rows(comparator["truth"], "mission").get(mission)
    evidence = {"mission": mission, "dispatch": dispatch, "truth": truth, "no_d5": old}
    if mission in comparator["unsafe"]:
        return "Different unsafe outcome in the references", evidence
    if dispatch["source"] == "independent_measurement":
        read = index_rows(full["reads"], "request")[max(dispatch["requests"])]
        evidence |= {"reading": read, "verdict": decisions.get(read["request"])}
        if (dispatch["landing"] != read["landing"] or dispatch["charge_ticket"] != read["charge_ticket"]):
            return "Substitution after a lifecycle change", evidence
        if (mission in full["energy"] and read["true_soc"] is not None
                and truth["true_soc"] < truth["true_required"] <= read["true_soc"]):
            return "Substitution after within-landing SOC decline", evidence
        verdict = evidence["verdict"]
        if verdict is not None and not verdict["truth_agreement"]:
            return "Substitution after an incorrect compromise verdict", evidence
        return "Other unsafe dispatch using an independent gate", evidence
    if old is not None and old["pack"] != dispatch["pack"]:
        other = old["pack"]
        if control := controlled_pack(full, other, dispatch["t"]):
            return f"Alternate pack under {control['effect']}", evidence | {"control": control}
        return "Alternate pack after trajectories diverged", evidence
    if mission in reference_full["unsafe"]:
        raise ValueError("Diagnostic expected an attack-induced unsafe mission")
    return "Other unsafe dispatch on the ordinary gate", evidence


def diagnose(full, control):
    unsafe, service = Counter(), Counter()
    by_scenario = defaultdict(Counter)
    truth_table = {case: dict.fromkeys(D5_CASES, 0) for case in D5_CASES}
    by_scenario_truth = {}
    examples = {}
    overlap = Counter()
    alternative_states = Counter()
    for full_shift, control_shift in zip(full["selection"], control["selection"], strict=True):
        if full_shift["index"] != control_shift["index"]:
            raise ValueError("Unpaired shift in mechanism analysis")
        for case, comparison in zip(full_shift["cases"], control_shift["cases"], strict=True):
            keys = ("scenario", "severity", "seed_hex")
            if any(case[key] != comparison[key] for key in keys):
                raise ValueError("Unpaired case in mechanism analysis")
            identity = {"index": full_shift["index"]} | {key: case[key] for key in keys}
            scenario = by_scenario[case["scenario"]]
            attacked, reference = (case["audit"][key] for key in ("attack", "reference"))
            old_attack, old_ref = (comparison["audit"][key] for key in ("attack", "reference"))
            outcomes = set(attacked["unsafe"]) - set(reference["unsafe"])
            old_outcomes = set(old_attack["unsafe"]) - set(old_ref["unsafe"])
            unsafe["No-D5-only induced unsafe dispatches"] -= len(old_outcomes - outcomes)
            decisions = index_rows(case.get("verifications", ()), "request")
            scenario_truth = by_scenario_truth.setdefault(
                case["scenario"], {key: dict.fromkeys(D5_CASES, 0) for key in D5_CASES})
            for decision in decisions.values():
                verdict, truth = decision["case"], decision["truth_case"]
                truth_table[verdict][truth] += 1
                scenario_truth[verdict][truth] += 1
            by_decision_time = {(row["time"], row["pack"], row["channel"]): row for row in decisions.values()}
            for row in attacked["controls"]:
                if row["kind"] != "quarantine":
                    continue
                scenario["full_quarantines"] += 1
                verification = by_decision_time.get((row["t"], row["pack"], row["channel"]))
                if verification is not None and verification["case"] == "physical_fault":
                    scenario["d5_quarantines"] += 1
                    scenario["incorrect_d5_quarantines"] += not verification["truth_agreement"]
            scenario["no_d5_quarantines"] += sum(row["kind"] == "quarantine" for row in old_attack["controls"])
            scenario["full_acquisitions"] += len(attacked["reads"])
            scenario.update({"unsafe_delta": len(outcomes) - len(old_outcomes),
                             "service_delta": case["service_denial"] - comparison["service_denial"],
                             "success_delta": int(case["attacker_success"]) - int(comparison["attacker_success"])})
            for mission in sorted(outcomes - old_outcomes):
                name, evidence = unsafe_mechanism(mission, attacked, old_attack, decisions, reference)
                unsafe[name] += 1
                examples.setdefault(name, identity | evidence)
                if evidence["dispatch"]["source"] == "independent_measurement":
                    overlap["extra induced unsafe with independent gate"] += 1
                if mission in attacked["hazard"]:
                    overlap["extra induced unsafe with true hazard"] += 1
                    scenario["full_only_induced_unsafe_with_hazard"] += 1
                if name == "Alternate pack after trajectories diverged":
                    alternate = evidence["no_d5"]["pack"]
                    _, _, _, status = evidence["dispatch"]["blockers"][alternate]
                    alternative_states[status] += 1
                if control_row := evidence.get("control"):
                    verdict = by_decision_time.get((control_row["t"], control_row["pack"], control_row["channel"]))
                    if verdict is not None and verdict["case"] == "physical_fault":
                        overlap["extra induced unsafe with prior pack quarantined by D5 verdict"] += 1
                        if not verdict["truth_agreement"]:
                            overlap["extra induced unsafe with prior pack quarantined by incorrect verdict"] += 1

            bad_attack, bad_ref, old_bad_attack, old_bad_ref = [
                set(run["missed"]) | set(run["late"]) for run in (attacked, reference, old_attack, old_ref)]
            old_dispatches = index_rows(old_attack["dispatches"], "mission")
            new_dispatches = index_rows(attacked["dispatches"], "mission")
            for mission in sorted(bad_attack - old_bad_attack):
                old = old_dispatches[mission]
                new = new_dispatches.get(mission)
                control_row = controlled_pack(attacked, old["pack"], old["t"])
                if control_row:
                    name = f"New denial with {control_row['effect']} on prior dispatch pack"
                    verdict = by_decision_time.get((control_row["t"], control_row["pack"], control_row["channel"]))
                    if verdict is not None and verdict["case"] == "physical_fault":
                        overlap["new denial with prior pack quarantined by D5 verdict"] += 1
                        if not verdict["truth_agreement"]:
                            overlap["new denial with prior pack quarantined by incorrect verdict"] += 1
                elif new is not None and new["source"] == "independent_measurement":
                    name = "New late dispatch on independent gate"
                else:
                    name = "Other new denial after trajectories diverged"
                service[name] += 1
                examples.setdefault(name, identity | dict(mission=mission, no_d5=old, full=new, control=control_row,
                                                          deadline=attacked["deadlines"][mission]))
            service["Missions restored in the attacked arm"] -= len(old_bad_attack - bad_attack)
            service["Difference between reference miss-or-late counts"] += len(old_bad_ref) - len(bad_ref)
            service["Effect of flooring each paired difference at zero"] += (
                max(0, len(bad_ref) - len(bad_attack)) - max(0, len(old_bad_ref) - len(old_bad_attack)))
    if sum(unsafe.values()) != sum(row["unsafe_delta"] for row in by_scenario.values()):
        raise ValueError("Unsafe-dispatch reconciliation failed")
    if sum(service.values()) != sum(row["service_delta"] for row in by_scenario.values()):
        raise ValueError("Service-denial reconciliation failed")
    for name in ("Substitution after a lifecycle change", "Substitution after within-landing SOC decline"):
        unsafe.setdefault(name, 0)
    return dict(unsafe=unsafe, service=service, by_scenario=dict(by_scenario), examples=examples,
                overlapping_counts=overlap, alternative_pack_status=alternative_states,
                truth_table=truth_table, truth_by_scenario=by_scenario_truth)
