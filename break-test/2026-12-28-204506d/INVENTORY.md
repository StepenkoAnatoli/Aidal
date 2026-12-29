# Break-test counterexamples: Aidal PR #35, head 204506d

Found on head `204506d5dc42f638b1bf9b6c26686d6cbbe74f65` (28 and 29 December 2026), by the break test that replaced the
run on 58ca942. The fixes are on branch `break-test/2026-12-28-204506d`, last fix commit `11be2f7`; the pull request
gets them as `11be2f7`, without the report. Each runs from an empty temporary directory, with HOME and TMPDIR in it, as
`python3 -I <script> <tree root> [args]`, exit 1 when it reproduces: "plain" is Python 3.13 with no third-party
package, "torch" is Python 3.13 with CI's torch job's packages. R5, R8 and R9 read MASSIVE 1.1 and tokenizer models
from a data folder, given as `$CX_HE_DATA` (its layout is in `../2026-12-27-58ca942/INVENTORY.md`). That folder is not
committed anywhere: it holds MASSIVE text, of which the test split is never printed. A "control" row runs the same
mechanism with the condition removed. `R6-facts` is a fact check written at R6's fix, not a hypothesis.

`results-204506d.tsv` and `results-11be2f7.tsv` hold every kept row's outcome on the head and on the last fix commit
(this run's 16 rows and the 38 rows of `../2026-12-27-58ca942/`), with no header. Their columns are id, exit, last
line of stdout, last line of stderr and entries left in TMPDIR; temporary paths are written `<tmp>`.

| ID | Command | Python | Claim (at 204506d) | On 204506d: exit, outcome | On 11be2f7: exit, outcome | Same or changed, and why |
|---|---|---|---|---|---|---|
| R1 | `cx/ce_r1_data_hash_untested.py` <tree> | torch | the tests prove the loaders refuse an unrecorded data file | 1, REPRODUCED: M1, M2 pass every test of the two modules | 0, NOT REPRODUCED: every mutant fails a test | DIFFERS; Yes: 8ef282c (test only), cx 1 to 0 |
| R2 | `cx/ce_r2_counting_unpinned.py` <tree> | torch | the tests pin the counting contract | 1, REPRODUCED: BOS, GE, COST pass every test of the two modules | 0, NOT REPRODUCED: every mutant fails a test | DIFFERS; Yes: c6537e7 (tests only), cx 1 to 0 |
| R3-term | `cx/ce_r3_killed_training.py` <tree> term | torch | the training text never outlives a training | 1, REPRODUCED: the training text outlives a killed run, and the comment says it is removed whatever happens | 0, NOT REPRODUCED: the text is left, as the comment now says it can be | DIFFERS; Yes: 6bb6845 states the limit; the text is still left, as the comment now says |
| R3-kill | `cx/ce_r3_killed_training.py` <tree> kill | torch | the training text never outlives a training | 1, REPRODUCED: the training text outlives a killed run, and the comment says it is removed whatever happens | 0, NOT REPRODUCED: the text is left, as the comment now says it can be | DIFFERS; Yes: 6bb6845 states the limit; the text is still left, as the comment now says |
| R3-control | `cx/ce_r3_killed_training.py` <tree> --control | torch | the training text never outlives a training | 0, NOT REPRODUCED: no training text left | 0, NOT REPRODUCED: no training text left | SAME |
| R4 | `cx/ce_r4_readback.py` <tree> | torch | a record names the text and model of its own training | 1, REPRODUCED: AFTER, BEFORE | 0, NOT REPRODUCED: each record is of A's text and A's model (B stopped) | DIFFERS; Yes: bbf9b15, cx 1 to 0 (the second run is stopped) |
| R4-control | `cx/ce_r4_readback.py` <tree> --control | torch | a record names the text and model of its own training | 0, NOT REPRODUCED: each record is of A's text and A's model | 0, NOT REPRODUCED: each record is of A's text and A's model | SAME |
| R5 | `cx/ce_r5_byte_share_bound.py` <tree> $CX_HE_DATA | torch | at most 0.05% byte fallback on any split | 1, REPRODUCED: the document's own table prints a mix cell above the summary's bound, and the summary does not say why | 0, NOT REPRODUCED: the summary's bound holds and agrees with the tables | DIFFERS; Yes: 36a9c7f (docs), cx 1 to 0 |
| R6 | `cx/ce_r6_table_provenance.py` <tree> | plain | the two tables after the test table are `table`'s | 1, REPRODUCED: a table the sentence names is not made by `table` | 0, NOT REPRODUCED: every table the sentence names is in table()'s output | DIFFERS; Yes: e442038 (docs), cx 1 to 0 |
| R7 | `cx/ce_r7_labels_split_test.py` <tree> | plain | `--split test` is refused | 1, REPRODUCED: --split test is not refused as held; the run went on to the labels step, which stopped for the made-up data's intents | 0, NOT REPRODUCED: --split test is refused | DIFFERS; Yes: 4bc88eb, cx 1 to 0 |
| R7-control | `cx/ce_r7_labels_split_test.py` <tree> --control | plain | `--split test` is refused | 0, NOT REPRODUCED: --split test is refused | 0, NOT REPRODUCED: --split test is refused | SAME |
| R8 | `cx/ce_r8_benchmark_rows.py` <tree> $CX_HE_DATA | torch | each benchmark row is the tool's output for the model it names | 0, NOT REPRODUCED: all 15 rows are the tool's output for the model each names | 0, NOT REPRODUCED: all 15 rows are the tool's output for the model each names | SAME (NO REPRODUCTION on both) |
| R9 | `cx/ce_r9_hebrew_share.py` <tree> $CX_HE_DATA | plain | the mixes are S% Hebrew characters | 1, REPRODUCED: the share is called Hebrew characters; it is the share of characters from he-IL utterances | 0, NOT REPRODUCED: no such phrase | DIFFERS; Yes: 11be2f7 (docs and a comment), cx 1 to 0 |
| R10 | `cx/ce_r10_normalizer_not_hashed.py` <tree> | torch | `vocab_sha256` identifies the model measured | 1, REPRODUCED: a model with A's vocabulary and another normalizer is measured, with other counts, under A's record | 0, NOT REPRODUCED: B is measured under A's record, as the docstring now says it can be | DIFFERS; Yes: b9a27c7 states the limit; B is still measured under A's record, as the docstring now says |
| R10-control | `cx/ce_r10_normalizer_not_hashed.py` <tree> --control | torch | `vocab_sha256` identifies the model measured | 0, NOT REPRODUCED | 0, NOT REPRODUCED | SAME |
| R6-facts | `cx/ce_r6_facts.py` <tree> | plain | which tables are `table`'s output (a fact check, not a hypothesis) | 0, FACTS HOLD: the four MASSIVE tables are table()'s output; the business table agrees with the file | 0, FACTS HOLD: the four MASSIVE tables are table()'s output; the business table agrees with the file | SAME (a fact check written at the fix: 0 before and after) |

Of the 38 rows of `../2026-12-27-58ca942/`, 36 have the same outcome on 11be2f7 as on 204506d. Two differ only in
counts that the fixes moved: H5's "12 commits" became "17 commits", because five fix commits touch the Hebrew scripts,
and H14's "67 Hebrew lines" became "68", with a test line number moved from 102 to 104, because R2's test adds a line
of made-up Hebrew words and R7's adds two lines above it. H14's counts of whole MASSIVE utterances are the same.
