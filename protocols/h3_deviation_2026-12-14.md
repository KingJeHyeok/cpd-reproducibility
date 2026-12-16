# H3 protocol deviation 2026-12-14

This record sits beside [h3_protocol.md](h3_protocol.md) because the protocol is a frozen pin. The TEST gate refuses to run if the protocol changes after the `h3-freeze` tag. Disclose this deviation with any H3 result.

## What happened

The user launched the H3 TEST on 2026-12-07 at commit `ce6a3dc`. The DEV preflight matched the frozen scores. The gate then stopped in `verify_committed_outputs`:

```text
H3 stopped: Committed output contains a TEST interval index: analysis/cpd/out/h3_dev_sweep.json
```

The stop came before the ledger claim. `out/test_ledger.jsonl` has no H3 event. No input inventory, primary decision or result file was written. No TEST shift was materialized, the sealed suite was not loaded, and no TEST outcome was computed.

| Log of the stopped launch | SHA-256 |
| --- | --- |
| `out/h3_test.stderr.log` | `fa5d85b8325ecbc1a918c78ad696c0d985dad7ffd4a588efe60f9a61d23f3b4d` |
| `out/h3_test.stdout.log` | `a7d106f1bc41a76140095ba80186360a31a8becb12d4780b1c87b22dffba9ca4` |

## Cause

The scan looks for TEST shift indices in committed outputs. `h3_dev_sweep.json`, committed in `84fa234` before the freeze, records the TEST interval commitment as a string. The string contains the interval boundaries 3800000000000 and 3800000000400, which are also the first attack index and the first clean index. The scan reported the commitment text as a leaked index.

With that one string removed, the file contains no TEST index. The same scan finds no match in any other committed output, including the UTF-16 logs. The defect escaped the DEV preflights and the rehearsal because only the `test` mode runs this scan.

## Change

Protocol item 6 covers aborts after a ledger claim. It has no rule for a stop before the claim, so the user's approval on 2026-12-14 authorizes this change.

- `h3_harness.py`: the scan ignores the complete JSON string literal of the exact commitment payload. This is the same text whose SHA-256 the gate checks against the frozen commitment. A TEST index anywhere else, including a lone boundary value, still stops the run.
- `h3_freeze.json`: the pin of `h3_harness.py` changes from `d4ec37b8f565f4c56e4fee19c763b5d81dcf3b2db6f9690e1604799a5024d15b` to `ab92c1609eb7c7dca6a7645b2bb232f479144aa7608809cb73b3eb1bc7089d69`. The other 120 pins are unchanged.
- `tests/test_h3_harness_commitment_scan.py`: new tests for the exemption and for the cases that must still be blocked.

The defender, ablations, simulator, evaluator, analysis, TEST intervals, seeds, sealed suites and decision rules are unchanged. The `h3-freeze` tag stays at `52d96c4`.

## Effect on the run allowance

The stopped launch claimed nothing, so the next launch claims ledger attempt 1. Protocol item 6 applies to it in full.

## Launch

The user launches the TEST. New log names preserve the logs of the stopped launch.

~~~powershell
Set-Location -LiteralPath 'C:\BMS\autoresearch'
$env:PYTHONPATH='C:/FedLearn/venv/Lib/site-packages'
& 'C:/Program Files/KiCad/10.0/bin/python.exe' -B -u analysis/cpd/h3_harness.py test --workers 16 1> 'analysis/cpd/out/h3_test_launch2.stdout.log' 2> 'analysis/cpd/out/h3_test_launch2.stderr.log'
~~~
