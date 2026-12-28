# Break-test counterexamples: Aidal PR #38, head a714e75

Found on head `a714e75b5c6ec506fced8788a2c3d2159dc07de8` (28 December 2026). The fixes are on branch
`break-test/2026-12-28-a714e75`, last commit `285ceae`. Each script takes the tree's root:
`python3 -I <script> <tree root>`, run with Python 3.13 without torch, Node 24 first on PATH, `OMP_NUM_THREADS=1`,
`PYTHONDONTWRITEBYTECODE=1` and an empty TMPDIR. None reads a dataset, a private file, an export or an embeddings file:
they make up their own texts and records. Exit 0 and "NOT REPRODUCED" mean the defect is not there.

H1, H5 and H7 need a copy of a Transformers.js 4.3.2 install (with onnxruntime-node 1.30.0) and the
multilingual-e5-small q8 files (weights hash `3efc0b214012`): set `CX_PKG` to the install's `node_modules` and
`CX_MODEL` to the model's folder. They are not committed here (about 480 MB and 130 MB).

`cx/` holds the fresh reviewer's hypotheses' scripts as they ran on a714e75. Four no longer fit the fixed code's
interfaces (H3, H9, H10 and H13: `check_corpus` takes `benchmark_commit` since `11cbd77`, and the Node side names its
runtime since `ae7e026`); `adapted/` holds the copies that do, and `h3_regressions.py`, which covers H3. In the three
scripts that need `CX_PKG` and `CX_MODEL`, the one line naming this session's scratch folder was replaced by one that
reads `CX_S`; nothing else was changed.

| ID | Script | Claim (at a714e75) | On a714e75 | Expected on a fixed head (285ceae) |
|---|---|---|---|---|
| H1 | cx/ce_h1_cached_weights_run.py | the weights recorded are the weights that ran | REPRODUCED | exit 0, NOT REPRODUCED |
| H2 | cx/ce_h2_prompt_only_paraphrase.py | a paraphrase of the export's text is looked for | REPRODUCED | exit 0, NOT REPRODUCED |
| H3 | cx/ce_h3_hash_binding_untested.py | the tests cover the hash binding to Node | REPRODUCED (a false pass) | exit 1, "PROBE DEFECT: the child for HEAD failed" (no longer fits) |
| H3 | adapted/h3_regressions.py | as H3: regressions A and B, each named test run alone | | exit 0; under A all 3 tests fail, under B the command test |
| H4 | cx/ce_h4_bank_hash_not_export.py | embeddings of the export's bank embed that export's texts | REPRODUCED | exit 1 on the fix's stop ("its pin names another benchmark commit than the fingerprint export's pin") |
| H5 | cx/ce_h5_batch_context.py | the counts at the threshold are run-file's | REPRODUCED | exit 0, a score moves by at most 0.00e+00 |
| H6 | cx/ce_h6_queue_written_through_link.py | the queue is private, not written through a link | REPRODUCED | exit 0, NOT REPRODUCED |
| H7 | cx/ce_h7_code_not_pinned.py | a pinned scan scores as the calibration did | REPRODUCED (the cjs edit) | exit 0, NOT REPRODUCED |
| H8 | cx/ce_h8_link_test_unreached.py | the link test guards the calibration's writes | REPRODUCED (a false pass) | exit 0, the test method fails the regression |
| H9 | cx/ce_h9_rounded_vs_raw.py, adapted/ce_h9_adapted2.py | run-file flags what the calibration counted | REPRODUCED | original exit 1 (TypeError, no longer fits); adapted exit 0 |
| H10 | cx/ce_h10_train_fewer_fields.py, adapted/ce_h10_adapted.py | at train time the pin still says what the record says | REPRODUCED | original exit 1 (TypeError); adapted exit 0 |
| H11 | cx/ce_h11_queue_path_after_scans.py | run-file checks its outputs before the work | REPRODUCED | exit 0, the bad queue path refused before the scans |
| H12 | cx/ce_h12_no_space_script.py | the Limits state the semantic layer's misses | REPRODUCED | exit 0, text without spaces windowed and scored |
| H13 | cx/ce_h13_lone_surrogate.py, adapted/ce_h13_adapted2.py | the scan scores every record | REPRODUCED | original exit 1 (TypeError); adapted exit 0 |
| H14 | cx/ce_h14_nan_vector.py, adapted/ce_h14_adapted.py | a scorer failure stops the run | REPRODUCED | exit 1 on the fix's stop (the adapted copy: "a window scored NaN, not a number") |
| H15 | cx/ce_h15_bind_mount_path.py | no private file is written inside this repository | REPRODUCED (a Linux bind mount, in a user and mount namespace) | exit 0, the path through the bind mount refused |
| F16 | cx/ce_f16_pin_order.py | a fingerprint file the tests make with pinned=None is not pinned (found by the random-order environment probe, not by the reviewer) | REPRODUCED (exit 1; also on 285ceae) | exit 0, NOT REPRODUCED (0d8e902) |

`results-322e0dd.tsv` and `results-285ceae.tsv`: each script's exit and last line on those commits (temporary paths shown
as `<tmp>`; 285ceae's has a column for what was left in TMPDIR, 0 for each). On 285ceae all 19 scripts with a record on
322e0dd gave the same exit and last line, and `h3_regressions.py` gave what the report records for 322e0dd.

`results-f16.tsv`: `ce_f16_pin_order.py` on a714e75, 285ceae and 0d8e902 (commit, exit, last line, entries left in TMPDIR, `git status --porcelain --ignored` lines in the tree). The fix is `0d8e902` on `break-test/2026-12-28-a714e75`.
