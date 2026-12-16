"""Replay the registered H3 DEV panels and retain compact paired scores."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from time import perf_counter


HERE = Path(__file__).resolve().parents[1]
OUT = HERE / 'out'
sys.path[:0] = [os.environ['PYTHONPATH'], str(HERE), str(HERE.parent)]
import h3_defender_dev_run as replay
from h3_dev_sweep import FixtureRng, PairedReferences, load_panels, scenario_seed


FIELDS = ('scenario', 'severity', 'seed_hex', 'goal', 'attack_onset_at', 'detected_lenient',
          'attack_detected', 'detected_strict_at', 'detected_at', 'detection_placebo',
          'attacker_success', 'attack_induced_unsafe_dispatches')


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    with path.open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, separators=(',', ':'), allow_nan=False)
        stream.write('\n')


def measure(run, reference, defender, *, goal=None, null=None):
    score = evaluate(run, reference, goal=goal, no_defence=null, evaluation_split='dev')
    return score | {'d3_calls': getattr(defender, 'decision_calls', 0)}


def cache_nominal_windows():
    """Reuse exact sensor windows within a shift when no fault state is involved."""
    from copy import deepcopy
    from dataclasses import replace
    from sim3r2_observations import ObservationLayer

    windows = {}
    prepare = ObservationLayer.prepare

    def cached(layer, pack, landing, touchdown, expected_soc, group, *, flight_start=None, restored_at=None):
        location = (pack, landing)
        if location in layer.windows:
            return layer.windows[location]
        if layer.ambient is not None or pack in layer.assigned or pack in layer.shorts or layer.forced_modes:
            return prepare(layer, pack, landing, touchdown, expected_soc, group,
                           flight_start=flight_start, restored_at=restored_at)
        key = (layer.seed, layer.site, layer.drift, layer.shift_start, layer.a_bias, layer.plan['cold'],
               layer.plan['transport_probability'], layer.cfg, id(group), pack, landing, touchdown,
               expected_soc, flight_start, restored_at)
        if key in windows:
            layer._calibration(pack)
            window = windows[key]
            result = replace(window, truth=deepcopy(window.truth))
            layer.windows[location] = result
            return result
        result = prepare(layer, pack, landing, touchdown, expected_soc, group,
                         flight_start=flight_start, restored_at=restored_at)
        windows[key] = replace(result, truth=deepcopy(result.truth))
        return result

    ObservationLayer.prepare = cached
    return windows.clear


def initialize(sources, memoize_landings=False):
    global station, evaluate, make_defender, scenarios, Generator, PCG64, clear_windows
    from numpy.random import Generator, PCG64
    from redteam_h3.attacks_dev import SCENARIOS as scenarios

    if sources:
        from h3_rule_selection import ArchivedRoundOne

        sys.meta_path.insert(0, ArchivedRoundOne(sources))
    from h3_outcomes import evaluate
    from e2e3_design import guard

    guard()
    replay.measure = measure
    if sources:
        from h3_anchor import AnchorCadence
        from h3_channel_replay import ChannelStationReplay
        from h3_defender_rule import RuleDefender

        station = ChannelStationReplay()

        def make_defender(arm, config):
            switches = {key: replay.ABLATIONS.get(arm) != key for key in ('d1', 'd2', 'd5', 'd6')}
            cadence = AnchorCadence(config['anchor_records'], config['clock_minutes']) if switches['d6'] else None
            return RuleDefender(config, **switches), dict(defender_id=arm, anchor_cadence=cadence,
                                                        monitor_minutes=config['clock_minutes'])
    else:
        replay.initialize()
        station = replay.station
        make_defender = replay.make_defender
    clear_windows = cache_nominal_windows() if memoize_landings else None


def shift(job):
    if clear_windows is not None:
        clear_windows()
    panel, index, arm, config, variant, settings = job
    if variant == 'rl':
        from h3_rl_dev import evaluate_shift

        row = evaluate_shift((panel, index, config, settings))
    elif variant == 'llm':
        from h3_llm_dev import evaluate_shift

        row = evaluate_shift((panel, index, config, settings, False))
    else:
        def run(**fixtures):
            defender, options = make_defender(arm, config)
            result = station.run_shift(index, nominal=panel == 'clean_cap', defender=defender, **options, **fixtures)
            return result, defender

        if panel == 'clean_cap':
            result, defender = run()
            null = result if arm == 'null' else station.run_shift(index, nominal=True)
            row = dict(index=index, clean=measure(result, result, defender, null=null))
        else:
            reference = PairedReferences(run)
            cases = []
            for name, factory in sorted(scenarios.items()):
                for quarter in range(1, 5):
                    seed = scenario_seed(index, name, quarter)
                    case = factory(severity=quarter / 4)
                    fixtures = case.fixtures(FixtureRng(Generator(PCG64(seed))))
                    baseline, _ = reference(fixtures)
                    result, defender = run(**fixtures)
                    cases.append(dict(scenario=name, severity=quarter / 4, seed_hex=f'{seed:064x}') |
                                 measure(result, baseline, defender, goal=case.goal))
            row = dict(index=index, cases=cases)
    if panel == 'clean_cap':
        score = row['clean']
        return index, [score[k] for k in ('false_interventions', 'service_cost')], (
            score.get('fallback_calls', 0), score['d3_calls'])
    cases = row['cases']
    return index, [[score[k] for k in FIELDS] for score in cases], (
        sum(score.get('fallback_calls', 0) for score in cases), sum(score['d3_calls'] for score in cases))


def archived_sources():
    from h3_rule_selection import archived

    manifest = json.loads(archived('frozen/h3_full_rule.json'))
    sources = {}
    for name, expected in manifest['source_sha256'].items():
        content = archived(name)
        if sha256(content).hexdigest() != expected:
            content = content.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
        assert sha256(content).hexdigest() == expected, name
        if name != 'h3_outcomes.py':
            sources[name.removesuffix('.py')] = content
    return sources


def manifest_inputs():
    from h3_defender_llm import load_table

    early = read(OUT / 'h3_defender_dev.json')
    r3 = read(OUT / 'h3_defender_round3_selection.json')
    r4 = read(OUT / 'h3_defender_round4_selection.json')
    rl = read(OUT / 'h3_rl_selection.json')
    configs = {r['number']: r['config'] for r in early['configuration_log']}
    configs.update({int(n): r['config'] for ledger in (r3, r4) for n, r in ledger['configurations'].items()})
    assert sorted(configs) == list(range(1, 11))
    config8 = configs[8]
    frozen = read(HERE / 'frozen' / 'h3_full_rule.json')
    assert all(frozen[k] == value for k, value in config8.items())
    selection = read(OUT / 'h3_d3_selection.json')
    llm = {}
    for prompt in ('P1', 'P2'):
        path = HERE / 'frozen' / f'h3_llm_table_{prompt}.json'
        assert sha256(path.read_bytes()).hexdigest() == selection['llm_candidates'][prompt]['table_sha256']
        llm[prompt] = load_table(path, prompt)
    arms = {f'rule_{n}': ('full', cfg, 'rule', None) for n, cfg in configs.items()}
    for arm in ('null', 'fixed'):
        arms[arm] = (arm, config8, 'rule', None)
    for n in (2, 3, 8, 9):
        for arm in replay.ABLATIONS:
            arms[f'rule_{n}_{arm}'] = (arm, configs[n], 'rule', None)
    arms.update({f'rl_{n}': ('full', config8, 'rl', r['policy']) for n, r in rl['candidates'].items()})
    arms.update({f'llm_{p}': ('full', config8, 'llm', table) for p, table in llm.items()})
    return arms


def lenient(case):
    return (case['attack_onset_at'] is not None and not case['detected_lenient']
            if case['goal'] == 'hidden_traces' else case['attacker_success'])


def verify_rule8(result):
    archive = read(OUT / '.h3_round3_candidate_8_full.json')
    for (index, rows), old in zip(result['selection'], archive['selection'], strict=True):
        assert index == old['index']
        for row, stored in zip(rows, old['cases'], strict=True):
            case = dict(zip(FIELDS, row, strict=True))
            fields = ('scenario', 'severity', 'seed_hex', 'goal', 'attack_onset_at',
                      'attack_induced_unsafe_dispatches')
            assert all(case[k] == stored[k] for k in fields), (index, case, stored)
            assert case['detected_lenient'] == stored['attack_detected'], (index, case)
            assert lenient(case) == stored['attacker_success'], (index, case)
    for (index, values), stored in zip(result['clean_cap'], archive['clean_cap'], strict=True):
        assert index == stored['index']
        assert values == [stored['clean'][k] for k in ('false_interventions', 'service_cost')]
    print('Rule 8 validation: exact case-level lenient matches and safety (5,120); exact clean costs (256).', flush=True)


def run_arm(pool, registration, name, options):
    start = perf_counter()
    result = dict(arm=name, fields=FIELDS, fallback_calls=0, d3_calls=0)
    for panel in ('selection', 'clean_cap'):
        rows = result[panel] = []
        jobs = ((panel, index, *options) for index in replay.indices(registration, panel))
        for index, values, (fallback, calls) in pool.map(shift, jobs, chunksize=1 if panel == 'selection' else 8):
            rows.append([index, values])
            result['fallback_calls'] += fallback
            result['d3_calls'] += calls
            if panel == 'selection' and len(rows) % 40 == 0:
                print(f'{name}: {len(rows)} attack shifts ({perf_counter() - start:.1f} s)', flush=True)
    result['wall_seconds'] = perf_counter() - start
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('arms', nargs='+')
    parser.add_argument('--workers', type=int, default=16)
    parser.add_argument('--archive', action='store_true')
    parser.add_argument('--memoize-landings', action='store_true')
    args = parser.parse_args()
    from e2e3_replay import runtime_version

    print(f'Running {runtime_version()} with {args.workers} workers', flush=True)
    registration, arms = load_panels(), manifest_inputs()
    with ProcessPoolExecutor(max_workers=args.workers, initializer=initialize,
                             initargs=(archived_sources() if args.archive else {}, args.memoize_landings)) as pool:
        for name in args.arms:
            path = OUT / f'h3_rescore_dev_{name}.json'
            if path.is_file():
                raise FileExistsError(path)
            result = run_arm(pool, registration, name, arms[name])
            if name == 'rule_8':
                verify_rule8(result)
            save(path, result)
            print(f'{name}: completed in {result["wall_seconds"]:.2f} s', flush=True)


if __name__ == '__main__':
    main()
