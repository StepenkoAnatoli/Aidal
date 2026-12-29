# Break-test counterexamples: Aidal PR #35, head b087881

Found on head `b08788101128b252ed9b88338d6464c520cc7347` (29 December 2026), by the break test that replaced the run
on 11be2f7. The fixes are on branch `break-test/2026-12-29-b087881`, last fix commit `35734bc`
(`35734bc2acd2e3ad7de85c5a640596dffc9eb230`). Each runs from an empty temporary directory, with HOME and TMPDIR in it,
as `python3 -I <script> <tree root> [args]`, exit 1 when it reproduces. T1 to T4 need sentencepiece (0.2.1 was used,
with Python 3.13.18 and CI's torch job's other packages); T5 needs no third-party package. No row reads MASSIVE or the
v9 corpus: every input is made up, and T5 reads only `model/HEBREW_FERTILITY.md` and `model/hebrew/fertility.json`.

This run's identifiers repeat the letter of the run on 11be2f7 (`T1` to `T10` there), so in the results files and in a
rerun's spec they are written `b087881-T1` and so on. Each `-control` row is its script's control: the same mechanism
with the condition removed.

`cx/` holds the five scripts as the executor ran them on b087881. `cx/adapted/` holds four copies the fix prep fitted
to the fixes, which the fix runs and the run on 35734bc used:

- ce_t1: the stop message names the text's path, and the copy prints `<tmp>` for the temporary folder; it also takes
  run B's candidate from the text's name, since after T2's fix the original's run B gets the run's own prefix and is
  no longer the same candidate (on 35734bc the original exits 0 with `left=[]`).
- ce_t2: the original writes the other model at `{model_prefix}.model`, which after T2's fix is the run's own private
  file, so it reproduces falsely there (exit 1). The copy writes at the candidate's name, the same path on b087881.
- ce_t4: prints `<tmp>`, as ce_t1 does; the verdict is unchanged.
- ce_t5: the original asserts its b087881 sentences are there, so any rewording fails it (exit 1, `AssertionError`
  on 35734bc). The copy finds the three passages by anchors and requires "target" and, at the two that give the
  mixes' share, the recorded shares.

On b087881 each copy gives its original's result. On b087881, run `cx/`; from 2118c87 on, run `cx/adapted/` for these
four. T3 has no fix and no copy.

`cx/adapted-kept/ce_t1_load_while_held.py` is a copy of `../2026-12-29-11be2f7/cx/adapted/ce_t1_load_while_held.py`
fitted to T2's fix (3ae8eb8). That fix trains, loads and hashes the model under a prefix of the run's own and moves it
into place inside the try, so the lines the 11be2f7 copy moves are gone, and it stops at its assertion
(`AssertionError: the train() text this probe edits is not in the tree`, exit 1, on 35734bc). The fitted copy moves
the same thing on the new code: the load and the record taken from `{prefix}.model` after the finally, as at 204506d.
From 3ae8eb8 on, run it in place of the 11be2f7 copy.

`results-b087881.tsv` and `results-35734bc.tsv` hold every kept row's outcome on the head and on the last fix commit
(the 64 rows of the earlier runs, then this run's 10), with no header. Their columns are id, exit, last line of
stdout, last line of stderr and entries left in TMPDIR; temporary paths are written `<tmp>`, and spaces at the ends
of each stdout and stderr field are dropped, as in `../2026-12-29-11be2f7/`. On b087881, the 64 earlier rows are from
their rerun on the head: 59 from one run of all of them (11:09:39 to 11:10:16 UTC, under the suite lock), and H16, H18, H20, H16a and H20a,
which read the v9 corpus, from their rerun with its path (11:31:47 to 11:31:58 and 13:10:59 to 13:11:00). They are
written exactly as in `../2026-12-29-11be2f7/results-b087881.tsv`. This run's 10 rows on b087881 are the executor's
runs of `cx/` (10:42:22 to 10:42:26): the last line each script printed, and its exit. That run kept stdout and stderr
in one file and did not count TMPDIR entries, so these rows read "not captured" in the last two columns. On 35734bc,
every row is from the run of all 74 rows on that commit (13:24:02 to 13:24:51 UTC, under the suite lock), but the 11be2f7 T1, which is from
the fitted copy's run (13:31:27 UTC, under the suite lock; on 3ae8eb8 at 13:31:31, the same).

| ID | Command | Claim (at b087881) | On b087881: exit, outcome | On 35734bc: exit, outcome | Same or changed, and why |
|---|---|---|---|---|---|
| b087881-T1 | `cx/adapted/ce_t1_removed_text_records_other_model.py` <tree> (b087881: `cx/…`) | a text removed during the training makes the run stop | 1, REPRODUCED: run A returned a record (no stop) with run B's model under run A's text hash | 0, NOT REPRODUCED: run A stopped (`... was removed during the training ...`) | DIFFERS; Yes: 2118c87 (a path that names nothing stops the run), cx 1 to 0 |
| b087881-T1-unlink | the same, `--unlink-only` | the same, with no run B | 1, REPRODUCED: A's text was removed and A returned a record with no stop | 0, NOT REPRODUCED: run A stopped | DIFFERS; Yes: 2118c87, cx 1 to 0 |
| b087881-T1-control | the same, `--control` | (control: nothing removed) | 0, NOT REPRODUCED: run A recorded its own model | 0, the same | SAME |
| b087881-T2 | `cx/adapted/ce_t2_model_overwritten_before_load.py` <tree> (b087881: `cx/…`) | the model recorded is the one this run's trainer wrote | 1, REPRODUCED: run A returned a record with run B's model under A's text hash | 0, NOT REPRODUCED: run A recorded its own model (`overwritten=True`) | DIFFERS; Yes: 3ae8eb8 (own prefix, moved into place while the text is the run's), cx 1 to 0 |
| b087881-T2-control | the same, `--control` | (control: nothing overwritten) | 0, NOT REPRODUCED | 0, the same | SAME |
| b087881-T3 | `cx/ce_t3_unlink_refused_while_open.py` <tree> | the text is removed whether the training succeeds or fails | 1, REPRODUCED under a Linux stand-in: the unlink refused while the file is open, `PermissionError` propagates, the text is left, the next run stops at "exists" | 1, the same; `unlink_calls=3` became `9` | SAME outcome; the count changed because T2's fix makes the finally also unlink the run's own `.model` and `.vocab` (`missing_ok`), which the stand-in lets through (`refused=3` both times). UNVERIFIED on Windows; no fix |
| b087881-T3-control | the same, `--control` | (control: nothing refused) | 0, NOT REPRODUCED: every training returned and removed its text | 0, the same; `unlink_calls=4` became `12` | SAME outcome; the count as for T3 |
| b087881-T4 | `cx/adapted/ce_t4_rewrite_before_trainer_reads.py` <tree> (b087881: `cx/…`) | `training_text_sha256` is the hash of the text the model was trained on | 1, REPRODUCED: the record pairs the written text's hash with a model trained on other bytes | 0, NOT REPRODUCED: the run stopped (`... was rewritten during the training ...`) | DIFFERS; Yes: 81041b5 (the text read back through the handle after the training), cx 1 to 0 |
| b087881-T4-control | the same, `--control` | (control: rewritten with the same bytes) | 0, NOT REPRODUCED | 0, the same | SAME |
| b087881-T5 | `cx/adapted/ce_t5_target_share_stated_as_measured.py` <tree> (b087881: `cx/…`) | each `mix-heS` candidate's training characters are S% he-IL | 1, REPRODUCED: the report states 50% where the record gives 49.7%, at three places | 0, NOT REPRODUCED: every passage calls 10%, 25% and 50% the target, and the two that give the share give 10.0%, 25.0%, 49.7% | DIFFERS; Yes: 35734bc (the document's wording), cx 1 to 0 |

## The 64 earlier rows

The kept rows of `../2026-12-27-58ca942/` (38), `../2026-12-28-204506d/` (16) and `../2026-12-29-11be2f7/` (10) were
rerun on b087881 and on 35734bc. On b087881, 64 of 64 are written exactly as in
`../2026-12-29-11be2f7/results-b087881.tsv`. On 35734bc, 63 of 64 have the same exit, entries left and porcelain as
on b087881. Lines that moved, compared file by file (stdout and stderr, temporary paths and commit ids masked):

- H10, H10-control and R3-control: their tracebacks' line numbers in `hebrew_fertility.py`, and the trainer line
  they quote, which now trains under the run's own prefix (T2's fix). The same errors.
- R1 and R2: `ran=29` became `ran=32`: the three new tests of the fixes. The same failures for each mutant.
- R5: the summary it quotes now calls 10%, 25% and 50% the target and gives the measured shares (T5's fix). Its
  verdict is the same.
- R6 and R6-facts: the document's tables start 3 lines later (T5's fix); the same tables, each still `table()`'s
  output or not as before.
- H5: "(22 commits)" became "(25 commits)": the three code fixes; the same verdict.
- T1 of `../2026-12-29-11be2f7/`: its copy stops at its assertion, as above (exit 0 became 1). The fitted copy
  gives what the copy gave on b087881, on 35734bc and on 3ae8eb8: exit 0, `NOT REPRODUCED: regression breaks the
  guarantee=True; a test detects it=True` (the R4 test fails on the regression; the 5 other train tests pass).
