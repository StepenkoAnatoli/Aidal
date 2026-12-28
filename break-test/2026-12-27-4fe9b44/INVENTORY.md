# Break-test counterexamples: Aidal PR #31, head 4fe9b44

Found on head `4fe9b4489a6b051ee5633a819e0a3e1cf57f8b91` (2026-12-27 to -28). The fixes are on branch
`break-test/2026-12-27-4fe9b44`, last fix `e515134`. Each script runs from an empty temporary directory, with HOME and
TMPDIR in it: `python3 -I <script> <arg>`, where the argument is the tree's `model` folder or, where the table says
so, the tree's root. Exit 1 and "REPRODUCED" mean the defect is there; exit 0 and "NOT REPRODUCED" mean it is not.
CE-H10 and `ce_d7ba0a9_h8_adapted.py` need sentencepiece (and torch, for the second). The scripts make up their own
records; none reads a dataset.

| ID | Script | Argument | Hypothesis | On 4fe9b44 | Expected on a fixed head |
|---|---|---|---|---|---|
| CE-H1-H3-H4 | ce_h1_h3_h4_filter.py | model | the Taskmaster-1 filter misses a customer's address given in other common ways (H1), a short phone number in answer to a request for one (H3), and text that clean() changes (no-break or double spaces, H4) | REPRODUCED (10 kept) | NOT REPRODUCED |
| CE-LIMITS | ce_limits_h4c_h5_h11.py | model | forms no rule reads (H4(c), H5, H11, H1(f)), and whether taskmaster1-privacy-check.md states each as a limit | REPRODUCED (8 kept, none stated) | NOT REPRODUCED (limits stated); the forms stay kept |
| CE-H2 | ce_h2_arm_from_run_file.py | model | train.py's gate takes the arm's file, holdout and mix from the run file, so an edited run file trains on the holdout | REPRODUCED | NOT REPRODUCED |
| CE-H6 | ce_h6_crlf_writes.py | model | the build writes CRLF on Windows (stood in for by translating "\n" in text writes), so arms.json's hashes differ | REPRODUCED | NOT REPRODUCED |
| CE-H7 | ce_h7_stock_family.py | root | more than 100 near-copies of one text are not joined and fall on both sides, while HANDOFF.md says none do | REPRODUCED (19 of a family of 120) | NOT REPRODUCED (limit stated); the split stays |
| CE-H10 | ce_h10_holdout_tokenizer.py | root | the gate approves a reused tokenizer fitted on the holdout, while README.md advised sharing one without saying so | REPRODUCED | NOT REPRODUCED (stated); the gate still approves it |
| CE-H8 (d7ba0a9), adapted | ce_d7ba0a9_h8_adapted.py | model | d7ba0a9's CE-H8 with an approval that quotes the plan (since d7ba0a9, run_file() refuses one that does not) | NOT REPRODUCED | NOT REPRODUCED |
| CE-H9 (d7ba0a9), adapted | ce_d7ba0a9_h9_adapted.py | model | d7ba0a9's CE-H9 with an approval that quotes the plan | NOT REPRODUCED (plan_sha256 covers token_cap) | NOT REPRODUCED |

Rerun of d7ba0a9's nine on 4fe9b44 and on `e515134`, the same outcome on both: CE-H1, CE-H2-H4, CE-H5, CE-H6, CE-H7 and
CE-H10 exit 0 (NOT REPRODUCED). CE-H8 and CE-H9 exit 1 with no "REPRODUCED" line: they stop at "the approval does not
quote this run's plan", before their hypothesis, so their adapted copies above stand in for them. CE-H9's expected
outcome in d7ba0a9's inventory ("REPRODUCED until the owner decides") no longer holds: the run file's plan_sha256 now
covers token_cap, and an edited cap is refused. Files left in their temporary directory, the same on both trees:
CE-H5 59, CE-H8 4, the adapted CE-H8 9; no process was left running.
