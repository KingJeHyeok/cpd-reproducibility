# H1 and H2 joint freeze checklist

**2026-12-07.** Both freezes use `C:\Program Files\KiCad\10.0\bin\python.exe`, Python 3.11.5 and NumPy 2.4.2.

The H1 run 1 ledger and logs are archived in `b46240e`. The dated deviation in [h1_protocol.md](h1_protocol.md#protocol-deviation-2026-12-07) authorizes exactly one rerun after the prescoring abort. Preserve `analysis/cpd/out/h1_test.stdout.log` for the rerun's condition-count and hash comparison.

The working-tree DEV preflights for both studies passed with `ledger_claimed: false`. H1 and H2 completed their DEV rehearsals in 12m 05s and 4m 43s, respectively, with all result files verified. All 55 H1, H2 and harness unit tests passed. Full CPD discovery encountered two H3 setup errors because the pinned Python lacks `joblib`.

## Coordinator sequence

1. Run both complete TEST-path rehearsals on DEV data and verify the saved artifacts before launching either confirmatory run. The test-only harness entry point creates a fresh scratch directory and ledger under `analysis/cpd/out/rehearsal/`. Its result files carry the label `REHEARSAL on DEV data; not a result`.
2. Review and commit the H1 and H2 freeze bundle together. Keep unrelated work and rehearsal artifacts outside that commit. The harness compares the freeze manifests and pinned workspace files with the current Git HEAD. Text pins normalize CRLF to LF. Artifact and data pins use exact bytes.
3. Replay the gate on the committed bundle with the DEV preflight commands below. Preparation can use the same commands with `--working-tree` before the commit.
4. From PowerShell, launch the H1 rerun and H2 TEST in the listed order, one at a time. Wait for H1 to exit and commit the ledger before launching H2. Check exit status, stdout, stderr and ledger events. The second H1 start consumes the deviation authorization even if the process stops early. H2 has one start.
5. Commit `analysis/cpd/out/test_ledger.jsonl` after each run, including a stopped run with a start event. The ledger is append-only and is never deleted. A completed event records the filename and exact-byte SHA-256 of the full result.

### DEV rehearsals

~~~powershell
Set-Location -LiteralPath 'C:\BMS\autoresearch'
& 'C:\Program Files\KiCad\10.0\bin\python.exe' -B -u -c 'from analysis.cpd.harness import _run_dev_rehearsal; import json,sys; print(json.dumps(_run_dev_rehearsal(sys.argv[1])))' h1
& 'C:\Program Files\KiCad\10.0\bin\python.exe' -B -u -c 'from analysis.cpd.harness import _run_dev_rehearsal; import json,sys; print(json.dumps(_run_dev_rehearsal(sys.argv[1])))' h2
~~~

### DEV preflight

~~~powershell
Set-Location -LiteralPath 'C:\BMS\autoresearch'
& 'C:\Program Files\KiCad\10.0\bin\python.exe' -B -u analysis/cpd/harness.py dev-preflight h1
& 'C:\Program Files\KiCad\10.0\bin\python.exe' -B -u analysis/cpd/harness.py dev-preflight h2
~~~

### TEST commands for the coordinator

~~~powershell
Set-Location -LiteralPath 'C:\BMS\autoresearch'
& 'C:\Program Files\KiCad\10.0\bin\python.exe' -B -u analysis/cpd/harness.py test h1 --allow-h1-rerun-2026-12-07 1> 'analysis/cpd/out/h1_test_run2.stdout.log' 2> 'analysis/cpd/out/h1_test_run2.stderr.log'

# After H1 exits and its ledger is committed, launch H2.
& 'C:\Program Files\KiCad\10.0\bin\python.exe' -B -u analysis/cpd/harness.py test h2 1> 'analysis/cpd/out/h2_test.stdout.log' 2> 'analysis/cpd/out/h2_test.stderr.log'
~~~

The primary checkpoints are `h1_test_primary.json` and `h2_test_primary.json` under `analysis/cpd/out/`. Full results are `h1_test_results.json` and `h2_test_results.json`. H2 also saves `h2_test_window_flags.json` and includes its SHA-256 in the full result.

## H3 freeze and TEST commands

Run the preparation and the DEV-only commands from PowerShell. Use the [H3 freeze bundle](h3_freeze.json) to review the traced source inventory, runtime, configurations and corrected DEV aggregates. The rehearsal uses a fresh scratch ledger and saves its artifacts and runtime projection under `analysis/cpd/out/rehearsal_h3/`.

~~~powershell
Set-Location -LiteralPath 'C:\BMS\autoresearch'
$env:PYTHONPATH='C:/FedLearn/venv/Lib/site-packages'
$h3Python='C:/Program Files/KiCad/10.0/bin/python.exe'
& $h3Python -B -u analysis/cpd/h3_harness.py freeze-prepare 1> 'analysis/cpd/out/h3_freeze_prepare.stdout.log' 2> 'analysis/cpd/out/h3_freeze_prepare.stderr.log'
& $h3Python -B -u analysis/cpd/h3_harness.py dev-preflight --working-tree --workers 8 1> 'analysis/cpd/out/h3_dev_preflight_worktree_8.stdout.log' 2> 'analysis/cpd/out/h3_dev_preflight_worktree_8.stderr.log'
& $h3Python -B -u analysis/cpd/h3_harness.py dev-preflight --working-tree --workers 16 1> 'analysis/cpd/out/h3_dev_preflight_worktree_16.stdout.log' 2> 'analysis/cpd/out/h3_dev_preflight_worktree_16.stderr.log'
& $h3Python -B -u analysis/cpd/h3_harness.py rehearse --workers 16 --dev-preflight-log 'analysis/cpd/out/h3_dev_preflight_worktree_16.stdout.log' 1> 'analysis/cpd/out/h3_rehearse.stdout.log' 2> 'analysis/cpd/out/h3_rehearse.stderr.log'
& $h3Python -B -u -c 'import sys, os, unittest; sys.path.insert(0, os.environ.get(''PYTHONPATH'')); result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.discover(''analysis/cpd/tests'', pattern=''test_h3*.py'')); sys.exit(not result.wasSuccessful())' 1> 'analysis/cpd/out/h3_unit.stdout.log' 2> 'analysis/cpd/out/h3_unit.stderr.log'
~~~

The DEV rehearsal command consumes the completed 16-worker dry replay above as its preflight stage and compares the report with the verified freeze bundle. Rehearsal also supports replaying DEV in the same invocation when `--dev-preflight-log` is omitted.

The coordinator freezes the reviewed pins in one commit and tags it `h3-freeze`. Run the strict preflights against HEAD after the freeze commit. Prepare the adaptive suite after the tag. Its directory is `analysis/cpd/redteam_h3/adaptive/`. The `h3_adaptive_seal.json` file uses schema `cpd-h3-adaptive-seal/v1` with a `files` map of exact-byte SHA-256 digests and a `scenarios` list in submission order. The directory includes `attacks.py` with its `SCENARIOS` registry. The gate checks that the seal and suite are committed after `h3-freeze` and verifies the defender pins before claiming the ledger.

~~~powershell
Set-Location -LiteralPath 'C:\BMS\autoresearch'
$env:PYTHONPATH='C:/FedLearn/venv/Lib/site-packages'
$h3Python='C:/Program Files/KiCad/10.0/bin/python.exe'
& $h3Python -B -u analysis/cpd/h3_harness.py dev-preflight --workers 8 1> 'analysis/cpd/out/h3_dev_preflight_head_8.stdout.log' 2> 'analysis/cpd/out/h3_dev_preflight_head_8.stderr.log'
& $h3Python -B -u analysis/cpd/h3_harness.py dev-preflight --workers 16 1> 'analysis/cpd/out/h3_dev_preflight_head_16.stdout.log' 2> 'analysis/cpd/out/h3_dev_preflight_head_16.stderr.log'
~~~

The coordinator runs the following command only for the authorized TEST after both strict DEV preflights and the adaptive seal are ready. The gate saves `h3_test_primary.json` before the secondaries, then writes `h3_test_results.json` and records its exact-byte SHA-256 in `test_ledger.jsonl`. Preserve both attempt inventories and commit the ledger after the run. If the protocol permits a prescoring rerun, retain its predecessor's logs and use distinct redirection filenames for the new attempt.

~~~powershell
Set-Location -LiteralPath 'C:\BMS\autoresearch'
$env:PYTHONPATH='C:/FedLearn/venv/Lib/site-packages'
& 'C:/Program Files/KiCad/10.0/bin/python.exe' -B -u analysis/cpd/h3_harness.py test --workers 16 1> 'analysis/cpd/out/h3_test.stdout.log' 2> 'analysis/cpd/out/h3_test.stderr.log'
~~~

## Freeze pins

The gate matches [h1_freeze.json](h1_freeze.json) and [h2_freeze.json](h2_freeze.json) to Git HEAD. The file hashes below follow those manifests. Data digests are transcribed from their pinned inventories. Preparation verified DEV inputs only.

### H1 direct inputs

| Path | LF SHA-256 |
| --- | --- |
| `analysis/cpd/h1_protocol.md` | `6ef1e2a5f02a4eb5b7a413ded91b2b2d434aa64392b3bfc0e63fda9b31a8f388` |
| `analysis/cpd/harness.py` | `2dbde0157e66dd2db02ec14d6f8babd8f67c65fb299db0f0b95fa9941079a63d` |
| `analysis/cpd/h1_methods.py` | `84144264d272ea61b2c5fc5b57e2ce46e9de836ad08c04f7960159ef23f491fe` |
| `analysis/cpd/h1_dev.py` | `01861da139b40f09465b4c95b24aa6934c4c1232af017c271f422511ab50d1c1` |
| `analysis/cpd/p1b_prepare.py` | `f16c8c241efb06c525352d130dab8ddff7592b019e26142319931b179b21aa5a` |
| `analysis/cpd/p1_audit.py` | `85eb9469f82afbbad92038e5c2ca24146c88e8246ffdfbebec116c63cdb65e71` |
| `analysis/cpd/selim_adapter.py` | `f37f4c114801c1bafe1d88adcfb394759be96eb6fdc29c9e21162085ab42501a` |
| `analysis/cpd/selim_audit.py` | `c3e04fd2d1ac7bc999f42be3d07c940f177a768e8ea49b3ae22433a463cd76ac` |
| `analysis/cpd/selim_card.md` | `c9ba4d088f5aebdc0872b7813dc559f72be13a92788f90ad893b40deab4505ff` |
| `analysis/cpd/out/p1b_manifest.json` | `6ebda3a8fe0a94074872c4a50ba9c9843f3b2b0eeaa19637614863a3f3b5ca93` |
| `analysis/cpd/redteam_h1/split_manifest.json` | `0233c9894e7c0e56753df16287b3aa6429bafca944ce50c2f90eaeded48bc61d` |
| `analysis/cpd/out/h1_conditions_dev.json` | `01565dd8aead2428859e0d882b2cbbe6207874dac503c7852035b84a6150b383` |

### H1 method and artifact pins

| Arm | Method | Configuration | LF SHA-256 |
| --- | --- | --- | --- |
| Primary | D1 | `analysis/cpd/frozen/h1_d1.json` | `b7ae2bbe28aefc1dac8d39bc0bd37fb84d8373024d39a023e4aba920920bd509` |
| Primary | B1 | `analysis/cpd/frozen/h1_b1.json` | `ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356` |
| Primary | B2 | `analysis/cpd/frozen/h1_b2.json` | `aee846c67a734a23c376be57e506c000e2e6daf196069d418793a7b709ca7089` |
| Primary | B3 | `analysis/cpd/frozen/h1_b3.json` | `4ba19244410608f53f6f2836b0b2e8b518994c6491f9af83216847747cee7910` |
| Primary | B3c | `analysis/cpd/frozen/h1_b3c.json` | `7653331b9b0e7e43c36915de59ef447c23173c956917fd8973ae4197f2bc53cf` |
| Primary | B4 | `analysis/cpd/frozen/h1_b4.json` | `22d1952e80d82742c9d4e92c242bdd012e6d9b01ce5f79c61e45a35be554849c` |
| Primary | B5 | `analysis/cpd/frozen/h1_b5.json` | `9259a3808c2bf3259d17064f262b82f30d2b36fd2cf5ca6ff1bf8c14d6cd69bf` |
| Ablation | No condition matching | `analysis/cpd/frozen/h1_ablation_no_condition_matching.json` | `5912a5d249e876dfae98362c8e730fd94b06bd34504b791da55d124c29ff9ee1` |
| Ablation | No physics features | `analysis/cpd/frozen/h1_ablation_no_physics_features.json` | `00a3e566adbee610db6d06914ab5f460dbff35e23060b8e07dc9adad22b179ab` |
| Ablation | No retrieval | `analysis/cpd/frozen/h1_ablation_no_retrieval.json` | `6ee0cfb9b5daa953eb96a2f194be91549646fc7cb25dfe698fe1295f2944349e` |
| Original P2 | D1 | `analysis/cpd/frozen/h1_original_d1.json` | `0076b268ea7ab3ebe49904397bbc9651ff532aa845a9fb087e4a3a0e2886b4b1` |
| Original P2 | B1 | `analysis/cpd/frozen/h1_original_b1.json` | `ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356` |
| Original P2 | B2 | `analysis/cpd/frozen/h1_original_b2.json` | `838cbe2e564e5122af9c0ac670653f609f773e4f0c6769cfeaf777356af64620` |
| Original P2 | B3 | `analysis/cpd/frozen/h1_original_b3.json` | `c2497bef59cf8ff56216a58222dd0ffb7fcac43da9f3b447513a532bffcbbfd4` |
| Original P2 | B4 | `analysis/cpd/frozen/h1_original_b4.json` | `c07e073185fd0a14017bff2a097f0c71de8f550598eee856b5d0c698988f9b53` |
| Original P2 | B5 | `analysis/cpd/frozen/h1_original_b5.json` | `2dfad3046013c9246e078b569a038b3c2ff57aa1db79129a1b8b4c9a9fdccc07` |

| Configuration dependency | Normalization | SHA-256 |
| --- | --- | --- |
| `analysis/cpd/frozen/h1_b5_forest.json` | Exact bytes | `93bc8fec3092d343f11c1110d6e208bde245d0dd22201e8b9dab0098263e9e3f` |
| `analysis/cpd/frozen/h1_b5_review_forest.json` | Exact bytes | `a6861b301af564fac6fc0eb032d6c97d00c95a432b642f791eee2ef2e392c606` |
| `analysis/cpd/h1_methods.py` | LF | `84144264d272ea61b2c5fc5b57e2ce46e9de836ad08c04f7960159ef23f491fe` |

The H1 gate compares the full `dev` object in the freeze manifest for exact equality, including all thresholds and metrics. Its sorted-key compact JSON SHA-256 is `4d1c6beb248502923c2debb2d5736e3a365f19089e1786b9e88e9308a2041a76`.

### H2 direct inputs

| Path | LF SHA-256 |
| --- | --- |
| `analysis/cpd/h2_protocol.md` | `9f57de6ae96a2c57afc23d05b706ace6f8f0700174366afaf691da835e47f02b` |
| `analysis/cpd/harness.py` | `2dbde0157e66dd2db02ec14d6f8babd8f67c65fb299db0f0b95fa9941079a63d` |
| `analysis/cpd/out/p1b_manifest.json` | `6ebda3a8fe0a94074872c4a50ba9c9843f3b2b0eeaa19637614863a3f3b5ca93` |
| `analysis/cpd/h2_methods.py` | `e83d26fd80ab2e7593bc76641723c984072b352b3a5684a40551c000645a9787` |
| `analysis/cpd/h2_round2_methods.py` | `c54a0df535be482de76773296728ed0a0687b500d56855f1f10ec3970b286f74` |
| `analysis/cpd/h2_review_methods.py` | `48e0dafabf070dd100f31f4dd6bac5fac1d0bd4a3879f174d9ed400f48b1799f` |
| `analysis/cpd/h2_round3_methods.py` | `efa972f733db9dd05474b5045ae7327f5f5b09fb0b6464074c7b35f045bbe5df` |
| `analysis/cpd/h2_round3_dev.py` | `c44d3626f7523a7efcb428a39120c2e858ea7fdafa3f6d731505019bf89f8c22` |
| `analysis/cpd/DESIGN.md` | `a0e654248b63ce0a8ca479621207df628af9c2fa455531ac821e5859674d3fe3` |

### H2 method and artifact pins

| Arm | Method | Configuration | LF SHA-256 |
| --- | --- | --- | --- |
| Primary | P | `analysis/cpd/frozen/h2_round2/h2_review_P.json` | `8450fdaf68d463041385db648ff87269bb61c12ed9a22361a0fc04c20178209c` |
| Primary | C1 | `analysis/cpd/frozen/h2_round2/h2_C1.json` | `8d34ba406e006381f209de1fd2d3443156900fb25376de5609d02bbfd89bfc52` |
| Primary | C2 | `analysis/cpd/frozen/h2_round2/h2_round3_C2.json` | `54040d18ff1f9c9cd08f3062c4d4a0879e60b7c142c68e177bdec5670b0639be` |
| Primary | C3 | `analysis/cpd/frozen/h2_round2/h2_C3.json` | `2c7ee1b6ccf0732a39175d55873ae9546c66d2ec66951340b94e62fde52ebf31` |
| Primary | C4 | `analysis/cpd/frozen/h2_round2/h2_review_C4.json` | `2271f86299a8926a6d0164c1c0a2582c95320719c506f8467421d6210c2f05c6` |
| Primary | F | `analysis/cpd/frozen/h2_round2/h2_fusion_count_F.json` | `25b539bb53da87d1861e9afbaec3b528bb3088982fd7321b220ed0ee421b0135` |

| Configuration dependency | Normalization | SHA-256 |
| --- | --- | --- |
| `analysis/cpd/frozen/h2_round2/h2_C1_model.json.gz` | Exact bytes | `2b2d9c6693544822d2a779f2ee43b8cb77a4e4826983eb0815c06e95afada253` |
| `analysis/cpd/frozen/h2_round2/h2_C3_model.json.gz` | Exact bytes | `9c2f12054cda3939cac225b17076c9c1067fa909115c4f7704511310e1257532` |
| `analysis/cpd/frozen/h2_round2/h2_P_model.json.gz` | Exact bytes | `c6989d2eb9b3aaa912e6fecc7b87e368a5dbe71dfe95ab8e597c99a8f4ee1e72` |
| `analysis/cpd/frozen/h2_round2/h2_review_C4_model.json.gz` | Exact bytes | `21ad0f06188a907cb926ba021b7a93b5bbb16790b47ded3319ee5a02b55460bd` |
| `analysis/cpd/frozen/h2_round2/h2_round3_C2_model.json.gz` | Exact bytes | `7f4fe2ef1e4f8729c4aa2f313945ad9a1f5d3aed0a206ad454c3e056b4984410` |
| `analysis/cpd/h2_methods.py` | LF | `e83d26fd80ab2e7593bc76641723c984072b352b3a5684a40551c000645a9787` |
| `analysis/cpd/h2_review_methods.py` | LF | `48e0dafabf070dd100f31f4dd6bac5fac1d0bd4a3879f174d9ed400f48b1799f` |
| `analysis/cpd/h2_round2_methods.py` | LF | `c54a0df535be482de76773296728ed0a0687b500d56855f1f10ec3970b286f74` |
| `analysis/cpd/h2_round3_methods.py` | LF | `efa972f733db9dd05474b5045ae7327f5f5b09fb0b6464074c7b35f045bbe5df` |

The H2 gate compares the full `dev` object in the freeze manifest for exact equality, including all thresholds and metrics. Its sorted-key compact JSON SHA-256 is `7ed7df3eb941a28ab74d63eabbab544928e190c3ef0c3ca19ceedfdf817acf00`.

### Non-file value pins

H1 pins the B5 seed and ordered training keys under `b5_training`. The seed is 2026120601. The following inclusive mission-index ranges preserve all keys in manifest order.

| Cell | Mission indices |
| --- | --- |
| VAH02 | 102–105, 107–110, 112–115, 117–121, 123–126, 128–131, 133–136, 138–141, 143–146, 148–150 |
| VAH07 | 102, 105, 107, 110, 112, 115, 117, 120, 122, 125, 127, 130, 132, 135, 137, 140, 142, 145, 147, 150, 152, 155, 157, 160, 162, 165, 167, 170, 172, 175, 177, 180, 182, 185, 187, 190, 192, 195, 197, 200 |
| VAH11 | 914–916, 978–983, 999, 1004, 1085–1087, 1097, 1130–1131, 1139–1141, 1143, 1149–1150, 1157–1162, 1164–1167, 1169–1175 |
| VAH15 | 102–104, 106–109, 111–113, 115–118, 120–122, 124–127, 129–131, 133–136, 138–140, 142–144, 146–149, 151–152 |
| VAH23 | 102–106, 108–112, 114–118, 120–123, 125–129, 131–135, 137–141, 143–147, 149 |

H2 pins the F component order P then C1, 817 calibration windows and counts P = 0 and C1 = 8 under configuration 11. Its decision threshold is 0.0.

### H1 Selim source pins

Read the exact-byte sources in this order under `C:/BMS/external/selim_fdi`.

| Source | SHA-256 |
| --- | --- |
| `Datamodel_with_noises_Case1.mat` | `d0438c28a938d7ce6dfdb25d85277c964b0b5b210c0c92469b1cd5ba4c71d840` |
| `Datamodel_with_noises_case1_updated.mat` | `be4e5c08d2e8f2ef1f8b8e4b2435d968dd90af3e49e12b666a8c9be18af5983d` |
| `Datamodel_with_noises_Case2.mat` | `d1677dfbffe8fe179bea4e88dc77692bd5e284e915bacb44b99313e9c34e3395` |
| `Datamodel_with_noises_case2_updated.mat` | `a04d6e04e99a395b8b7f8e9c5adab58ca394b8282c5464d35243f60a79c82ac4` |

### H1 family and condition manifests

| Family module or sealed inventory file | Exact-byte SHA-256 |
| --- | --- |
| DEV `attacks_dev.py` | `ea3b8dd89604e945d8f239b6ba0de56896587d848e7b290ce090d2f7a7f32ee3` |
| Sealed `attacks.py` | `adac1af7145502576ab5acd29ac3643de4139a890721a24f14248c8182109370` |
| Sealed `README.md` | `a67bcc5f441630d930123a715fbd4cd094fb4cf3e98ef1115dafa553e8d77291` |
| Sealed `selftest.py` | `a927b0d42386987884c4697d3f80eee01693fd696f9fbdf10dd7b6b4522820e5` |

The split seed, ordered DEV and TEST family inventories and goals are under the pinned [family manifest](redteam_h1/split_manifest.json). TEST condition sidecars receive their hashes after the H1 start event. The DEV condition sidecars have the following exact-byte pins.

| Cell | Missions | SHA-256 |
| --- | ---: | --- |
| VAH01 | 829 | `baa7515e22d11b2a463f3b6ec09b1e48fcc8032441114541802db4b1f51f8df7` |
| VAH02 | 611 | `26cef2aaa6fe0315d3e44b97f98f63c56ccb5460ff76a784449b217b34e5b94c` |
| VAH05 | 1515 | `e682ce9106230d9fe4a12bc40f563baa9263f47b974d64eb3914407cfa29bafe` |
| VAH06 | 941 | `828d2934f4f5bd25ba1b3a029f093c95dd2e2646d0e8e0ef59ebd590dc38c7c2` |
| VAH07 | 267 | `e8f28e2cdb545d9c109868a62f9e0509dc98192551b73160ab94a226049d9402` |
| VAH09 | 784 | `42ec6e65e1215ec1815b17b5ecf688f8f0d95b418c35fda2d78e6ddbef1748ee` |
| VAH10 | 1402 | `e65586c932421210e12f9fb76ba0a5a1cb340ad42bdf42aefdafd3a497c0d2bc` |
| VAH11 | 2203 | `31dce11da3771aa981457f03fc5ef2e3d280a6eb5af99ec5bdb1ce1b11b80065` |
| VAH12 | 2302 | `e8104cc0a6b08c1d977a0654eb7a3ea13fee92662bdf668ade770b2a7e7c0cd5` |
| VAH13 | 1020 | `cf35f9764a47bd2b0787e5ac8c2b4321b70b974203879d0ce4f4dfa40c171aec` |
| VAH15 | 542 | `2d04c2275b8f8e6c99d3fb0ee68a25db62f345e77c0e99c71f9bcf8d29516bd8` |
| VAH16 | 548 | `baaf4930df411002eb061467a06a886a470f4864fb9758e3830f6c686ef325f3` |
| VAH20 | 598 | `dfe95373277d2e312fa545cc9f52b3241ffedb8d4d76cd3fa897f6d00c13f96c` |
| VAH23 | 682 | `b29d6c36fb6706109a8b05f9bc2a195774d1096e81dc432d6a7658fbee3fffc6` |
| VAH26 | 1138 | `a47f98178398da5b0e4a838ecf6632e1f7a40a8848af6828829a9bfb18d3cf81` |
| VAH27 | 573 | `ef6fd56e52f2255cb1d379988b467e44d47a6e807a78faa588e72a4390c5fc59` |
| VAH28 | 1155 | `4f4a7b3019cf2cc57a76399578080994abf564949a98b7530a96ec86296f240f` |
| VAH30 | 900 | `b0bc5ae3fdc7ba8e945b144827925184968806c567740e396f4a462877feefaf` |

### P1b archive and source pins

- P1 audit SHA-256 `9778594a47933ba0003b09db04a2b1f157c0065b71ced544b2bf9aee7c43e75b`
- eVTOL source README MD5 `d65302bc58a41b5272594ae2f8766525`
- ROAD source archive SHA-256 `0e4fe6ed7f99b5cdabf6b772c91a2025c614a071ba8579c532904d0ef7aea5f6`
- ROAD DBC member SHA-256 `84b5e72b604d79f360a0fcb107ef84014e6fa77f36ea2ba03895e9f549eb95b9`

| eVTOL split | Cell | P1b archive SHA-256 | Source CSV MD5 |
| --- | --- | --- | --- |
| DEV | VAH01 | `b32234a96f92f254f217b6f886cf9c3878553ea82edea72f4572ef58c04c211f` | `5b0ac8963f1d161d4b74c731f8d8640a` |
| DEV | VAH02 | `d2c40272521b7bb5c0376b6a5b87b7a9441a4f57d2926421d8c4b94b6993f873` | `1e52367cbe1d1c97834ebc406446eb91` |
| DEV | VAH05 | `ae654cd9fe0c9aa8b64f96652704eb1438e2b47760783b533ee3fe4c41d53d84` | `e656158721e03b68c24c12d167930a29` |
| DEV | VAH06 | `bd3413cdb0256aafcf502520927f657a08a6ae9dae17ca523c6a4c0f19df11d3` | `48fe5eed2cb98e3e44852efb8dd6538a` |
| DEV | VAH07 | `3f0c6c37830dae864e32a417310bcb4990f7f4881501517e82964af2b4d4ec93` | `7ba1092696df05426bee98a40ca5fe22` |
| DEV | VAH09 | `e210a39f6133a830f3b71712e9a5c6cf2f4fc0736c805219533d3af3e3c50433` | `34a2ddb60ea304aecd48b090e3728a58` |
| DEV | VAH10 | `c045b32cfbe5fe40eadb5965432e65e42e284934d462831175338447c717a086` | `3878134738ac2321474d1e79fbec21f9` |
| DEV | VAH11 | `0697bbe23322e6e12510a7096e66edef1618ca2984de4aee854518ecc4d5e475` | `b8c40f60bfcf49e901f598b22fec9ad1` |
| DEV | VAH12 | `14d099a6c0570c6ee090b3088bbb9d4a86a2fce9ef8fc4d9b87f3355851f1139` | `0e83559d8060526c1c79deb8bb81850a` |
| DEV | VAH13 | `9c84fb838ff5a926614b3dfb27cd9c26c5e1028371ddfa45e2cced713f702780` | `cf15d329ddbe429ef55256ccb85549e4` |
| DEV | VAH15 | `7757a27fa13e7c15d16fc3286b1f54d7a08148291fa916cd463e12779a75bfdb` | `c0401fbec3e626f0565d86b9630daefd` |
| DEV | VAH16 | `47333f6d6d97e5b29f39f9724ae52490bd50644a9e661188ff98970e5aedabd6` | `b49c28bd6355af9f27a3a59076bebcf5` |
| DEV | VAH20 | `4ca8ce77986ef65b75ec1f29f9ad57b6ed8a26717d7aa983b628c3618c29385d` | `4f8f2155724b2485dcc9b26bf9e1018a` |
| DEV | VAH23 | `100d41b25caaefd127641c4c3844800e72f6e5b226af4e3917d5020d0ceecb0c` | `d5f0f9aebb672bec8a59ce517b5da854` |
| DEV | VAH26 | `de9b499450e192faa5c107522871da2a7f789c83c70be163e8506d51d7372e38` | `7cc437a0c3f49d603c2561c870a8644c` |
| DEV | VAH27 | `e403f3d4bcf1b14b5ffb259a9675e527b1959280ea92ca311cf23aab575bf054` | `8512c658d755d456d7c65c68d4f10f49` |
| DEV | VAH28 | `7cb4db045a42c4244b803fc802ee6c2c36781446e72ce806963d03389ed45384` | `b5f709421414add938c4124ef975bc76` |
| DEV | VAH30 | `38d774c6afc84a3a1c60d3bcb1ccd79d90bf48d66329b3976fa4ae6e366ca22a` | `5d48dc40b509bf197b45cc0c3d2a9eeb` |
| TEST | VAH17 | `8d14c57fea662e1059ffcfc932b6ee6840f336299b770b6cdea1da86df2a8a53` | `30419d4152fd0a1cd00f4725cbdcfc49` |
| TEST | VAH22 | `e3743444e1365cb0d8babe3c0dbaf7c0bb15bd111bc2764eb5724ca75eeb8465` | `be391caaf8a06af7e9b4fab0a3d92654` |
| TEST | VAH24 | `10269f491b130bba3c8b13197c5b0e0b8e4ca278f07ae4a7ef683f1c43430c30` | `d1205279db4359f7f034148fbdf2fd8e` |
| TEST | VAH25 | `cd842650ad8b1e384403246c4ab2b551385ab1a6bdf44e1f26b3b34c39055f2f` | `ef187dc740443fee6875d8f33246406b` |

| ROAD split | Capture | P1b archive SHA-256 | Source member CRC-32 in manifest |
| --- | --- | --- | --- |
| DEV | ambient_dyno_drive_basic_long | `fca12b7a90547fc2fff6f45aa54b0b7e024b6403c2ef060904618dbc76fc4ced` | `1b6c445e` |
| DEV | ambient_dyno_drive_benign_anomaly | `63f24201023c782cae196fb1a8eb02d4af0539c7d2cd86467f5208f96005c425` | `efca1ee5` |
| DEV | ambient_dyno_drive_extended_short | `1b4986d63d8437e46fb7f1b61d5ceb7a04a8c83e67effa2867e245d800dcde86` | `d4b0a5bd` |
| DEV | ambient_dyno_drive_radio_infotainment | `70453f3b3afd03ce92fd9c9c7733e2ec5c8234e7d750a3ba997910c4999d70a9` | `9613a411` |
| DEV | ambient_dyno_drive_winter | `66b092b6ec1c0350307a9d2de3187be91b116418af0b6c94ac7970e5b2a10821` | `07650b0e` |
| DEV | ambient_dyno_exercise_all_bits | `c79a952773fd6aa5f19117b54906746065cce1be653bd4d59c58ee10d6e93b54` | `d75098e7` |
| DEV | ambient_highway_street_driving_long | `548887b9d25af9a93d4b54444cfebe17fdad36aed8773765f41d50c2dbf52707` | `63aca913` |
| DEV | correlated_signal_attack_1 | `0eef8ea2d894633ce46b88e23e35002987023fa5ac4c71dfd17c6b01cd5e8110` | `1077f92c` |
| DEV | correlated_signal_attack_1_masquerade | `e80ba02c1aa93a020980398ebdce72446f9c7bc8126e2b5d2636df0cd51b75aa` | `d98e4d34` |
| DEV | correlated_signal_attack_2 | `935b4d55c761df07133a5ba5e36c7c0e2436ad291d12d541588a9eb6535a1efc` | `00b849d9` |
| DEV | correlated_signal_attack_2_masquerade | `7b4792dfd12cdce4eb20c78ced63046caca0940e970aad974871d1c6b43239bd` | `d62e7da3` |
| DEV | max_speedometer_attack_1 | `81be1131bab13f2c986fdf0dbf8b3445b7690fd2766fe8d65b384abaab8d1a0c` | `fd99f4b0` |
| DEV | max_speedometer_attack_1_masquerade | `5d55f85f4c1634f691c035624633ad292f1aa41ccfa72c6fca05a652178b4f27` | `13515e13` |
| DEV | max_speedometer_attack_2 | `1053fe20d34fd47cfca7a4b999f9faa0da9fbba0a8fecef9ac14e5dc79975af2` | `bb458fba` |
| DEV | max_speedometer_attack_2_masquerade | `87471b1728fa74a555f0113c02401a6cf4f6380d3f0e86e556bda862d6a100ac` | `4a46f66f` |
| DEV | reverse_light_off_attack_1 | `4907628874b84b4ba5b853cdffca8e72e7c755102aa0f12e9e2e9bba87e74616` | `0c5cdfe8` |
| DEV | reverse_light_off_attack_1_masquerade | `38db78327a8f58ae7a8e89deec34f9422083016f11ad8591d5e6bf52ef6050a7` | `18e47613` |
| DEV | reverse_light_off_attack_2 | `ee7919c78107cc37a0686b5bcb654a3851af600bb7a19bfee4c0e80742c0ee91` | `d6fedcde` |
| DEV | reverse_light_off_attack_2_masquerade | `e87b3196309bee1ff96c5366807610932401545aba0e9e4823f07021167a0007` | `ced6d893` |
| DEV | reverse_light_on_attack_1 | `2113c13bcfd5be34b124558118d24d0f20bdde55800e0694ac7cf561287ce81f` | `5e9f01a8` |
| DEV | reverse_light_on_attack_1_masquerade | `ee443fe0130555368b7e623a5d28742d80b775e6fa59aa7f8548c265524a17dc` | `d07a0aa3` |
| DEV | reverse_light_on_attack_2 | `27f183a7a26d5a6041e471f8fee70972c00c901486f7a1fdbcee522eeefbd63b` | `f0c15bba` |
| DEV | reverse_light_on_attack_2_masquerade | `7d42f89257a80257916d40a4ed313d2c5f10af9ca678edadddcfe1f5cfe92977` | `c939bc7f` |
| TEST | ambient_dyno_drive_basic_short | `4c430d70850d041ab1780a6189f086cd82cc53a55c8a0c9397a86ef95f0a0af2` | `5d6c7e6c` |
| TEST | ambient_dyno_drive_extended_long | `f4384b5b4c091f4535db3dc5cfae062f69eadd6880c73c2581d6a6af9bde77a6` | `3ff65791` |
| TEST | ambient_dyno_idle_radio_infotainment | `6145ca1705ab6f6a9710a54cd4b763b19e79d79217a52e897e3f06d01601f3ac` | `e610f6a1` |
| TEST | ambient_dyno_reverse | `26bd1842f3d7bd266bd778f1de32311b140497623642604214043027ffc43ae2` | `ce007f4e` |
| TEST | ambient_highway_street_driving_diagnostics | `d4e5492d5c93989b8eff88d026cdeb333a63338c775d180fa6ae81c19b32e8a3` | `af78524b` |
| TEST | correlated_signal_attack_3 | `5fe75c4ff70adcad0eaf801657515d916a7d0a50d0ccb0e71d69e841e7545c8f` | `9109fc9c` |
| TEST | correlated_signal_attack_3_masquerade | `4fd9e14a9e2910d5ef4888f80023da1bb71e477fbedf8be657f677b3caf5b8d7` | `9fa71aec` |
| TEST | max_engine_coolant_temp_attack | `aa12835ee50871cb8d98994df7a1e25f971d392ac0869d9f5b1aa192722f155d` | `936da159` |
| TEST | max_engine_coolant_temp_attack_masquerade | `561e30feb4c234d8ea937921620775cc45d087359fb761efdde4f20522a40455` | `3d8c1a1f` |
| TEST | max_speedometer_attack_3 | `b0eb159c7466a710efd236550052b9f2c002c9469949310d49469dd0439b14e9` | `995a125a` |
| TEST | max_speedometer_attack_3_masquerade | `3c7eb584c4019f5254e8647ab96011e706680087be8e7418839e0abe6a53fed6` | `f8cc09a2` |
| TEST | reverse_light_off_attack_3 | `135c4f90ed49e10cb56b4dcdf99126cf86aacd648753d7d4cef6a658ce512561` | `2dc9fc9e` |
| TEST | reverse_light_off_attack_3_masquerade | `44ea86ebd03ccec22a549c3075755b99c7ec795a0df32245219756d1c5283a77` | `0423a345` |
| TEST | reverse_light_on_attack_3 | `9d35c0e730b73215c111c6c0a0c02a226b43f77990e794b9482bfbdcedef40f4` | `17dfd3f7` |
| TEST | reverse_light_on_attack_3_masquerade | `3396c623713cc4e9d83d19119080eb94bfbc427f56cb178e7844d18d311e6fb5` | `b83b6152` |

Archive paths and ROAD source member names are recorded in [p1b_manifest.json](out/p1b_manifest.json).
