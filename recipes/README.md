# Data and verification

Start with the [two build commands](../README.md#rebuild-the-reported-numbers). No external dataset is needed for the numerical rebuild.

## Mapping the study records

Each entry in [ledger_inputs.json](../hashes/ledger_inputs.json) maps an original revision and path to a local file and the SHA-256 digest of the bytes read. The 47 entries use 38 files because some inputs are shared across snapshots. The reader checks the digest before extracting any values. For Git checkouts with Windows line endings, it also tests the LF representation against the same digest.

- The earlier H1 and H2 log snapshots are the first four and six events of the append-only [test ledger](../ledgers/out/test_ledger.jsonl), respectively. The manifest pins both prefixes and the complete log.
- The archived [H3 report](../results/h3_test_report.md) includes a later correction to the discussion of the development comparison. The ledger reads only the results commit from that report. Its line and line number match the original snapshot. H3 numerical estimates come from the archived result files.
- The exploratory cell-level adaptive results use a separate revision. Each ledger entry retains its original source and analysis status.

[make_input_hashes.py](make_input_hashes.py) collects the checksums already recorded in the source audit, preparation manifest, H3 inventory and frozen configurations. [check_outputs.py](check_outputs.py) compares that output with [INPUT_HASHES.sha256](../hashes/INPUT_HASHES.sha256) and verifies the rebuilt files against [outputs.sha256](../hashes/outputs.sha256).

## Source records

| Data | Original source | Where to check the recorded inputs |
| --- | --- | --- |
| CMU eVTOL battery data | [Version 3](https://doi.org/10.1184/R1/14226830.v3) | [Preparation manifest](../results/out/p1b_manifest.json) |
| ROAD vehicle network recordings | [Zenodo](https://doi.org/10.5281/zenodo.10462796) | [Source audit](../results/out/p1_audit.json) |
| Selim offset data | [Version 2](https://doi.org/10.17632/f7xyzyrc58.2) | [Source audit](../results/out/p1_audit.json) |
| Station model | [H3 input inventory](../results/out/h3_input_inventory_attempt_1.json) | [Calibration sources](../LICENSE_MANIFEST.md) |

The source links and recorded checksums document provenance. This archive does not include a downloader, the companion simulation model, a combined calibration file or an end-to-end raw-data workflow. The historical `build_bundle.py` is a maintainer utility for the original study repository. It is not part of the archive rebuild.
