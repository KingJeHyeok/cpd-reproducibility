"""Summarize rescored DEV arms and project the registered TEST decision on DEV resamples."""

from collections import Counter, defaultdict
from hashlib import sha256
from time import perf_counter

from h3_rescore_dev_run import FIELDS, HERE, OUT, lenient, load_panels, read, replay, save
import numpy as np


RULES = [f'rule_{number}' for number in range(1, 11)]
ABLATED = [f'rule_{number}_{arm}' for number in (2, 3, 8, 9) for arm in ('no_d1', 'no_d2', 'no_d5', 'no_d6')]
RL = ['rl_1', 'rl_2']
LLM = ['llm_P1', 'llm_P2']
ARMS = ['null', 'fixed', *RULES, *ABLATED, *RL, *LLM]
REPORT = HERE / 'h3_rescore_dev.md'
RESULT = OUT / 'h3_rescore_dev_summary.json'
LABEL = 'DEV, development; not confirmatory'
B = 20_000
SIMULATIONS = 50_000
GATES = ('success_null', 'success_fixed', 'success_both', 'safe_null', 'safe_fixed', 'safe_both',
         'clean_false', 'clean_misses', 'clean_both', 'joint_null', 'joint')


def name(key):
    if key in ('null', 'fixed'):
        return {'null': 'Null', 'fixed': 'Fixed playbook'}[key]
    variant, config, *ablation = key.split('_', 2)
    title = f'{variant.title() if variant == "rule" else variant.upper()} {config}'
    return title if not ablation else f'{title}, {ablation[0].replace("no_d", "no D")}'


def summary(result, panels, match):
    assert tuple(result['fields']) == FIELDS
    groups = defaultdict(Counter)
    outcomes, keys = [], []
    for index, cases in result['selection']:
        assert len(cases) == 32
        shift, shift_keys = Counter(), []
        for values in cases:
            case = dict(zip(FIELDS, values, strict=True))
            scenario, severity, goal = (case[k] for k in ('scenario', 'severity', 'goal'))
            shift_keys.append((index, scenario, severity, case['seed_hex'], goal))
            exposed = case['attack_onset_at'] is not None
            legacy = lenient(case)
            corrected = case['attacker_success']
            strict = case['attack_detected']
            hidden = goal == 'hidden_traces'
            assert not strict or (case['detected_lenient'] and case['detected_strict_at'] is not None)
            assert not hidden or corrected == (exposed and not strict)
            for group in (groups[scenario], groups['overall']):
                group.update(dict(n=1, exposed=exposed, lenient_success=legacy, success=corrected,
                                  lenient_detection=case['detected_lenient'], detection=strict,
                                  pre_exclusion=case['detected_strict_at'] is not None,
                                  placebo=case['detection_placebo'], hidden_n=hidden,
                                  lenient_hidden=hidden and legacy, hidden=hidden and corrected,
                                  unsafe=case['attack_induced_unsafe_dispatches']))
            shift.update(success=corrected, unsafe=case['attack_induced_unsafe_dispatches'])
        assert len(set(shift_keys)) == 32
        keys.extend(shift_keys)
        outcomes.append([index, shift['success'], shift['unsafe']])
    if match is not None:
        assert keys == match
    assert [row[0] for row in outcomes] == list(replay.indices(panels, 'selection'))
    assert [row[0] for row in result['clean_cap']] == list(replay.indices(panels, 'clean_cap'))
    clean = np.asarray([values for _, values in result['clean_cap']], dtype=np.int64)
    false, misses = map(float, clean.mean(axis=0))
    return dict(groups=groups, false=false, misses=misses, caps=false <= .50 and misses <= .25,
                calls=result['d3_calls'], fallback=result['fallback_calls'],
                wall_seconds=result['wall_seconds'], attack=outcomes, clean=clean.tolist()), keys


def selection(arms):
    base = {key: arms[key]['groups']['overall']['unsafe'] for key in ('null', 'fixed')}
    for key, arm in arms.items():
        arm['safety'] = all(arm['groups']['overall']['unsafe'] <= limit for limit in base.values())
        arm['eligible'] = arm['caps'] and arm['safety'] and (key not in LLM or arm['fallback'] * 20 <= arm['calls'])
    groups = {key: [candidate for candidate in candidates if arms[candidate]['eligible']]
              for key, candidates in (('rule', RULES), ('llm', LLM), ('rl', RL))}

    def successes(key):
        return arms[key]['groups']['overall']['success']

    for candidates in groups.values():
        candidates.sort(key=successes)
    winners = {key: candidates[0] if candidates else None for key, candidates in groups.items()}
    winner = min((value for value in winners.values() if value is not None), key=successes, default=None)
    return dict(groups=groups, winners=winners, primary=winner, safety_baselines=base)


def check_archived_selection(arms):
    rule = read(OUT / 'h3_rule_selection.json')
    rl = read(OUT / 'h3_rl_selection.json')
    llm = read(OUT / 'h3_llm_dev.json')
    for key, limit in rule['baseline_induced_unsafe'].items():
        assert arms[key]['groups']['overall']['unsafe'] == limit, key
    assert arms['null']['groups']['overall']['lenient_success'] == 2827
    assert arms['fixed']['groups']['overall']['lenient_success'] == 1818
    records = {f"rule_{row['number']}": row for row in rule['configs']}
    records.update({f'rl_{number}': row for number, row in rl['candidates'].items()})
    records.update({f'llm_{name}': row for name, row in llm['candidates'].items()})
    for key, record in records.items():
        arm = arms[key]
        group = arm['groups']['overall']
        assert group['lenient_success'] == record.get('attacker_success', record.get('successes')), key
        assert group['unsafe'] == record['attack_induced_unsafe_dispatches'], key
        assert arm['false'] == record['false_interventions_per_clean_shift'], key
        assert arm['misses'] == record['additional_misses_per_clean_shift'], key
        if key in LLM:
            combined = record['timing']['combined']
            assert (arm['fallback'], arm['calls']) == (combined['fallback_calls'], combined['d3_calls']), key


def check_archived_ablations(arms):
    sources = ((2, 'h3_defender_dev.json', 'round1_summary'), (3, 'h3_defender_dev.json', 'summary'),
               (8, 'h3_defender_round3_dev.json', 'summary'), (9, 'h3_defender_round4_dev.json', 'summary'))
    for number, filename, field in sources:
        archive = read(OUT / filename)[field]
        for disabled in ('no_d1', 'no_d2', 'no_d5', 'no_d6'):
            key = f'rule_{number}_{disabled}'
            group = arms[key]['groups']['overall']
            expected = archive[disabled]['overall']
            assert group['lenient_success'] == expected['attacker_success'], key
            assert group['lenient_detection'] == expected['detected'], key
            assert group['unsafe'] == expected['attack_induced_unsafe_dispatches'], key


def bootstrap_weights(n, seed):
    indices = np.random.Generator(np.random.PCG64(seed)).integers(0, n, size=(B, n), dtype=np.int64)
    weights = np.zeros((B, n), dtype=np.float32)
    np.add.at(weights, (np.arange(B)[:, None], indices), 1)
    return weights


def bootstrap_sums(panel, weights):
    # Each endpoint is an integer count. Bound the largest possible intermediate
    # sum so the matrix product represents each empirical draw exactly in float32.
    assert panel.shape[1] * np.abs(panel).max() < 2 ** 24
    return weights @ np.ascontiguousarray(panel.T, dtype=np.float32)


def max_cumulative_weights(weights):
    envelope = np.zeros(weights.shape[1], dtype=np.float32)
    for start in range(0, len(weights), 512):
        ordered = np.sort(weights[start:start + 512], axis=1)[:, ::-1]
        envelope = np.maximum(envelope, ordered.cumsum(axis=1).max(axis=0))
    return envelope


def cap_pass(samples, weights, envelope, cap):
    assert (samples >= 0).all()
    # The rearrangement inequality bounds each draw by putting its largest
    # weights on the largest costs. Apply the envelope to successive cost differences.
    ordered = np.sort(samples, axis=1)[:, ::-1]
    steps = -np.diff(ordered, axis=1, append=0)
    passes = (steps @ envelope) <= cap * weights.shape[1]
    if not passes.all():
        sums = bootstrap_sums(samples[~passes], weights)
        means = sums.astype(np.float64) / weights.shape[1]
        passes[~passes] = np.quantile(means, .95, axis=0, method='linear') <= cap
    return passes


def bootstrap_decisions(attack, clean, attack_weights, clean_weights, envelope):
    p_values = []
    for endpoint in range(2):
        samples = attack[:, :, endpoint]
        sums = bootstrap_sums(samples, attack_weights)
        # θ*_b − θ̂ ≤ −θ̂ reduces to a nonpositive replicate sum. Integer
        # sums preserve the protocol's inclusive tail without cancellation.
        p_values.append((1 + (sums <= 0).sum(axis=0)) / (B + 1))
    null_p, fixed_p = p_values
    first_null = null_p <= fixed_p
    null_reject = np.where(first_null, null_p <= .025, (fixed_p <= .025) & (null_p <= .05))
    fixed_reject = np.where(first_null, (null_p <= .025) & (fixed_p <= .05), fixed_p <= .025)
    null_success = null_reject & (attack[:, :, 0].sum(axis=1) > 0)
    fixed_success = fixed_reject & (attack[:, :, 1].sum(axis=1) > 0)
    null_safe, fixed_safe = [np.quantile(bootstrap_sums(attack[:, :, endpoint], attack_weights).astype(np.float64)
                                        / (32 * attack_weights.shape[1]), .95, axis=0, method='linear') <= 0
                             for endpoint in (2, 3)]
    false, missed = (cap_pass(clean[:, :, i], clean_weights, envelope, cap) for i, cap in enumerate((.50, .25)))
    both_safe = null_safe & fixed_safe
    both_clean = false & missed
    joint_null = null_success & both_safe & both_clean
    return (null_success, fixed_success, null_success & fixed_success, null_safe, fixed_safe, both_safe,
            false, missed, both_clean, joint_null, joint_null & fixed_success)


def power(arms, primary):
    started = perf_counter()
    full, null, fixed = (np.asarray(arms[key]['attack'])[:, 1:] for key in (primary, 'null', 'fixed'))
    contrasts = np.column_stack((null[:, 0] - full[:, 0], fixed[:, 0] - full[:, 0],
                                 full[:, 1] - null[:, 1], full[:, 1] - fixed[:, 1]))
    clean = np.asarray(arms[primary]['clean'])
    attack_weights, clean_weights = (bootstrap_weights(n, seed) for n, seed in ((400, 2026120703), (1600, 2026120704)))
    envelope = max_cumulative_weights(clean_weights)
    # Check the weight representation against the registered index means.
    for weights, seed, sample in ((attack_weights, 2026120703, contrasts[:, 0]),
                                  (clean_weights, 2026120704, clean[:, 0])):
        n = weights.shape[1]
        example = np.resize(sample, n)
        raw = np.random.Generator(np.random.PCG64(seed)).integers(0, n, size=(30, n), dtype=np.int64)
        assert np.array_equal(bootstrap_sums(example[None, :], weights[:30])[:, 0], example[raw].sum(axis=1))
    outer = np.random.Generator(np.random.PCG64(2026120705))
    outer_clean = np.random.Generator(np.random.PCG64(2026120705).jumped())
    total = np.zeros(len(GATES), dtype=np.int64)
    for start in range(0, SIMULATIONS, 128):
        count = min(128, SIMULATIONS - start)
        attack = contrasts[outer.integers(0, len(contrasts), size=(count, 400), dtype=np.int64)]
        nominal = clean[outer_clean.integers(0, len(clean), size=(count, 1600), dtype=np.int64)]
        total += [result.sum() for result in bootstrap_decisions(attack, nominal, attack_weights, clean_weights, envelope)]
        if start % 6400 == 0:
            print(f'Power: {start + count}/{SIMULATIONS} in {perf_counter() - started:.1f} s', flush=True)
    return dict(passed=dict(zip(GATES, map(int, total), strict=True)), simulations=SIMULATIONS,
                contrasts=(contrasts.mean(axis=0) / 32).tolist(), contrast_sd=(contrasts.std(axis=0, ddof=1) / 32).tolist(),
                full_rate=float(full[:, 0].mean() / 32), full_sd=float(full[:, 0].std(ddof=1) / 32),
                full_unsafe=float(full[:, 1].mean() / 32), full_unsafe_sd=float(full[:, 1].std(ddof=1) / 32),
                clean=clean.mean(axis=0).tolist(), clean_sd=clean.std(axis=0, ddof=1).tolist(),
                wall_seconds=perf_counter() - started)


def render_table(headers, rows):
    return ['| ' + ' | '.join(headers) + ' |', '| ' + ' | '.join(['---'] * len(headers)) + ' |',
            *['| ' + ' | '.join(map(str, row)) + ' |' for row in rows], '']


def row_metrics(key, group):
    return (key, group['n'], f"{group['lenient_success']} → {group['success']}",
            f"{group['lenient_detection']} → {group['detection']}", group['pre_exclusion'],
            f"{group['lenient_hidden']} → {group['hidden']} / {group['hidden_n']}" if group['hidden_n'] else '—',
            f"{group['placebo']} ({group['placebo']/group['n']:.2%})")


def render(record, arms):
    choices, projected = record['selection'], record['power']
    rule = choices['winners']['rule']
    primary = choices['primary']
    rule_text = ('Rule configuration 8 retained.' if rule == 'rule_8' else
                 f'Rule selection changed from configuration 8 to {name(rule)}.' if rule else
                 'Rule configuration 8 is no longer eligible. No rule configuration qualified.')
    title = f'**{rule_text} Primary D3: {name(primary) if primary else "none"}.**'
    lines = ['# H3 corrected DEV scoring', '', f'**{LABEL}.**', '', title, '',
             'Each arm used 160 registered selection shifts with all 32 scenario/severity pairs (5,120 runs) and 256 '
             'separate nominal clean-cap shifts. The archived score rows and audit summaries lack the full attack and '
             'reference incident logs. The arms were replayed from their recorded parameters against matching no-attack '
             'references, retaining all non-threat fixture inputs. Rule configurations 1 and 2 and the round-1 ablations used '
             'hash-verified round-1 source with the corrected evaluator. LLM P1 and P2 used the frozen decision tables and '
             'their recorded modeled latencies. Later replays cached identical fault-free observation windows within '
             'each shift. Four complete attack shifts and three nominal clean shifts matched the uncached rule 8 scores.', '',
             'The rule 8 verification reproduced the archived lenient attacker success and detection flags, realized onsets '
             'and attack-induced unsafe counts on all 5,120 runs, plus both cost counts on each of the 256 clean shifts. '
             'The baseline and full-loop selection aggregates also reproduced archived lenient successes and safety counts. '
             'The candidate clean costs and the compiled LLM screened-call counts reproduced their archives. '
             'All historical ablations reproduced their archived lenient success, detection and safety totals. '
             'The lenient success flag uses `detected_lenient` for the hidden-traces goal and the same physical outcomes '
             'for every other goal. Strict detection applies the paired-reference exclusion separately to each exposure. '
             'The placebo rate uses all selection runs in the row as its denominator. Hidden-traces successes are shown '
             'only for fixtures declaring the hidden-traces goal. Runs without realized exposure remain in the denominators.', '',
             'The fixed playbook gained 977 attacker successes under the corrected scoring, all on hidden-traces '
             'scenarios. Rule configuration 8 gained two successes, both on `rest_soc_forge`.', '',
             '## Overall scoring', '']
    headings = ('Arm', 'Runs', 'Attacker success L → C', 'Detection L → C', 'Strict before exclusion',
                'Hidden traces L → C / runs', 'Placebo')
    lines.extend(render_table(headings, [row_metrics(name(key), arms[key]['groups']['overall']) for key in ARMS]))
    lines.extend(['## Selection and clean caps', '',
                  f"The induced-unsafe limits are {choices['safety_baselines']['null']} (null) and "
                  f"{choices['safety_baselines']['fixed']} (fixed playbook). DEV caps are 0.50 false interventions and "
                  '0.25 additional missed missions per nominal shift with the per-shift miss floor. P1 and P2 also '
                  'require a combined screened-call fallback rate of at most 5%. Relative to null, minimizing corrected '
                  'attacker successes on the common panel gives the largest absolute reduction.', ''])
    ranks = {key: n for n, key in enumerate(choices['groups']['rule'], 1)}
    rows = []
    for key in ARMS:
        arm = arms[key]
        fallback = f"{arm['fallback'] / arm['calls']:.2%} ({arm['fallback']}/{arm['calls']})" if key in LLM else '—'
        decision = ('Pass' if arm['eligible'] else 'Fail') if key in (*RULES, *RL, *LLM) else '—'
        rows.append((name(key), arm['groups']['overall']['unsafe'], f"{arm['false']:.6f}", f"{arm['misses']:.6f}",
                     fallback, decision, ranks.get(key, '—')))
    lines.extend(render_table(('Arm', 'Induced unsafe', 'False / clean shift', 'Added misses / clean shift',
                               'Fallback', 'Eligible', 'Rule rank'), rows))
    lines.extend(render_table(('D3 variant', 'Selected configuration', 'Corrected success', 'Absolute reduction vs null'),
                              [(group.upper() if group != 'rule' else 'Rule', name(key) if key else 'None',
                                arms[key]['groups']['overall']['success'] if key else '—',
                                f"{100 * (arms['null']['groups']['overall']['success'] - arms[key]['groups']['overall']['success']) / 5120:.2f} pp"
                                if key else '—') for group, key in choices['winners'].items()]))
    lines.extend(['Rule and RL ties favor the lower configuration number. LLM ties favor P1. The cross-variant tie '
                  'order is rule, LLM, RL.', '', record['freeze_note'], ''])
    if rule:
        lines.extend([record['d5_note'], ''])
    lines.extend(['## Power recheck', ''])
    if projected:
        counts, n = projected['passed'], projected['simulations']
        lines.extend(['The DEV effect is optimistic because configuration 8 was designed from selection-panel diagnostics. '
                      'Each of 50,000 simulated allocations sampled 400 intact paired attack shifts and 1,600 intact nominal '
                      'clean shifts with replacement from their respective DEV panels. The outer streams used PCG64 '
                      '`2026120705` and its jumped stream. Equal-weight scenario/severity means and observed shift-level '
                      'variation and correlations carry through this empirical resampling.', '',
                      'Every allocation used the registered 20,000 paired bootstrap replicates with attack seed '
                      '`2026120703` and independent clean seed `2026120704`. Both efficacy contrasts used the centered '
                      'plus-one bootstrap p-value with inclusive ties and Holm at familywise 0.05. Both safety bounds '
                      'and both clean bounds used one-sided 95% linear percentiles. The registered joint decision '
                      'requires positive, Holm-rejected reductions against both baselines and all four bounds. '
                      'Direct index resampling reproduced the weighted-bootstrap decisions in spot checks.', '',
                      f"The selected arm's DEV attacker-success rate was {projected['full_rate']:.4%}, with sample "
                      f"shift SD {100 * projected['full_sd']:.4f} percentage points. Its induced unsafe mean was {projected['full_unsafe']:.6f} "
                      f"per fixture, with shift SD {projected['full_unsafe_sd']:.6f}.", ''])
        a, s = projected['contrasts'], projected['contrast_sd']
        c, cs = projected['clean'], projected['clean_sd']
        gates = [('success_null', 'Positive success reduction vs null and Holm rejection', f'{100*a[0]:.4f} pp', f'{100*s[0]:.4f} pp'),
                 ('success_fixed', 'Positive success reduction vs fixed and Holm rejection', f'{100*a[1]:.4f} pp', f'{100*s[1]:.4f} pp'),
                 ('success_both', 'Both attacker-success contrasts', '—', '—'),
                 ('safe_null', 'Upper safety bound vs null ≤ 0', f'{a[2]:+.6f}', f'{s[2]:.6f}'),
                 ('safe_fixed', 'Upper safety bound vs fixed ≤ 0', f'{a[3]:+.6f}', f'{s[3]:.6f}'),
                 ('safe_both', 'Both safety bounds', '—', '—'),
                 ('clean_false', 'Upper clean false-intervention bound ≤ 0.50', f'{c[0]:.6f}', f'{cs[0]:.6f}'),
                 ('clean_misses', 'Upper clean added-miss bound ≤ 0.25', f'{c[1]:.6f}', f'{cs[1]:.6f}'),
                 ('clean_both', 'Both clean caps', '—', '—'),
                 ('joint_null', 'Null efficacy, both safety bounds and both clean caps', '—', '—'),
                 ('joint', '**Registered joint decision**', '—', '—')]
        lines.extend(render_table(('Gate', 'DEV mean or contrast', 'DEV shift SD', 'Passes', 'Projected probability'),
                                  [(label, effect, sd, f'{counts[key]:,}/{n:,}', f'{counts[key]/n:.3%}')
                                   for key, label, effect, sd in gates]))
        if counts['joint'] / n < .80:
            lines.extend(['**Projected joint power is below 80%.** The allocation remains 400 attack shifts and 1,600 '
                          'clean shifts pending a separate coordinator decision.', ''])
    else:
        lines.extend(['Power needs an eligible primary D3 variant.', ''])
    lines.extend(['## Per-scenario scoring', '', 'Each scenario includes 640 runs per arm, with four severities '
                  'weighted equally. L and C denote lenient and corrected.', ''])
    for scenario in sorted(arms['null']['groups'].keys() - {'overall'}):
        lines.extend([f'### {scenario}', ''])
        lines.extend(render_table(headings, [row_metrics(name(key), arms[key]['groups'][scenario]) for key in ARMS]))
    lines.extend(['## Runtimes', '',
                  'KiCad Python 3.11.5 with FedLearn site-packages (NumPy 2.3.5, SciPy 1.16.3, scikit-learn 1.7.2, '
                  'joblib 1.5.2). Per-arm values are elapsed wall seconds. Concurrent runs can overlap.', ''])
    timing = record['runtime']
    lines.extend([f"The replay batches took about {timing['replay_elapsed_seconds'] / 60:.2f} min from the first arm "
                  f"start to the last output. Individual arm times sum to {timing['sum_arm_seconds'] / 60:.2f} min.", ''])
    lines.extend(render_table(('Arm', 'Replay and scoring wall (s)'),
                              [(name(key), f"{arms[key]['wall_seconds']:.2f}") for key in ARMS]))
    if projected:
        lines.extend([f"The 50,000-allocation power recheck took {projected['wall_seconds']:.2f} s.", ''])
    lines.extend(['[Machine-readable DEV summary](out/h3_rescore_dev_summary.json)', ''])
    return '\n'.join(lines)


def main():
    from argparse import ArgumentParser

    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--power-arm')
    args = parser.parse_args()
    panels = load_panels()
    if args.power_arm:
        keys = ['null', 'fixed', args.power_arm]
    else:
        keys = ARMS
    arms, match = {}, None
    for key in keys:
        arms[key], match = summary(read(OUT / f'h3_rescore_dev_{key}.json'), panels, match)
    if args.power_arm:
        save(OUT / f'h3_rescore_dev_power_{args.power_arm}.json', power(arms, args.power_arm))
        return
    check_archived_selection(arms)
    check_archived_ablations(arms)
    choices = selection(arms)
    rule, primary = choices['winners']['rule'], choices['primary']
    power_path = OUT / f'h3_rescore_dev_power_{primary}.json'
    projected = (read(power_path) if power_path.is_file() else power(arms, primary)) if primary else None
    frozen = HERE / 'frozen' / 'h3_full_rule.json'
    original = 'fc4518074c6ca88a03155e609c11370d8527dc0160f4efc41d1cbbf8381527e0'
    digest = sha256(frozen.read_bytes()).hexdigest()
    assert digest == original, digest
    freeze_note = f'The existing frozen files were retained. The rule manifest SHA-256 is `{original}`.'
    d5_note = None
    if rule:
        # With D5 disabled, the round-3 candidates share active parameters,
        # candidate 4 matches 3, and candidate 10 matches 9.
        controls = {4: 3, 5: 8, 6: 8, 7: 8, 10: 9}

        def paired_metrics(key):
            number = RULES.index(key) + 1
            without = f'rule_{controls.get(number, number)}_no_d5'
            return arms[key]['groups']['overall'], arms[without]['groups']['overall']

        improved = []
        for key in choices['groups']['rule']:
            full, without = paired_metrics(key)
            if full['success'] < without['success'] and full['unsafe'] < without['unsafe']:
                improved.append(name(key))
        full, without_d5 = paired_metrics(rule)
        d5_note = (f"{name(rule)} recorded {full['success']} successes and {full['unsafe']} induced unsafe dispatches "
                   f"against {without_d5['success']} and {without_d5['unsafe']} for its matched no-D5 arm. "
                   + ('Eligible configurations meeting the strict two-endpoint D5 criterion were ' + ', '.join(improved) + '.'
                      if improved else 'Zero eligible configurations met the strict two-endpoint D5 improvement criterion.'))
    if rule and rule != 'rule_8':
        number = RULES.index(rule) + 1
        if number not in (5, 6, 7, 9, 10):
            raise ValueError(f'Unexpected eligible configuration {number}')
        ledger = read(OUT / ('h3_defender_round3_selection.json' if number <= 8 else 'h3_defender_round4_selection.json'))
        config = ledger['configurations'][str(number)]['config']
        new = replay.freeze('full', config)
        freeze_note = f'Re-froze the full rule as {name(rule)} with SHA-256 `{new}`. The prior rule SHA-256 was `{original}`.'
    completed = {key: (OUT / f'h3_rescore_dev_{key}.json').stat().st_mtime for key in ARMS}
    first = min(completed[key] - arms[key]['wall_seconds'] for key in ARMS)
    runtime = dict(replay_elapsed_seconds=max(completed.values()) - first,
                   sum_arm_seconds=sum(arms[key]['wall_seconds'] for key in ARMS))
    record = dict(label=LABEL, selection=choices, power=projected, freeze_note=freeze_note, d5_note=d5_note,
                  runtime=runtime)
    save(RESULT, record | dict(arms=arms))
    REPORT.write_text(render(record, arms), encoding='utf-8', newline='\n')
    print(choices, flush=True)
    print(projected, flush=True)


if __name__ == '__main__':
    main()
