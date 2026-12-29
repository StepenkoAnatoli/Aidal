# Break-test counterexamples: Aidal PR #35, head 11be2f7

Found on head `11be2f7bff56526195bdc453acf498b78c330ee9` (29 December 2026), by the break test that replaced the run
on 204506d. The fixes are on branch `break-test/2026-12-29-11be2f7`, last fix commit `b087881`
(`b08788101128b252ed9b88338d6464c520cc7347`). Each runs from an empty temporary directory, with HOME and TMPDIR in it,
as `python3 -I <script> <tree root> [args]`, exit 1 when it reproduces. All ten are "torch" (Python 3.13 with CI's
torch job's packages): each needs sentencepiece, directly, through `hf.train` or through the tests it runs. T6 also
needs protobuf, for `sentencepiece_model_pb2` (not checked against CI's torch job). The run gave T1 to T9 the
machine's python3, which has these packages. T5, T9 and T10 read the data folder `$CX_HE_DATA` (its layout is in
`../2026-12-27-58ca942/INVENTORY.md`): T5 MASSIVE 1.1, T9 MASSIVE 1.1 and the tokenizer models, T10 the tokenizer
models. Give it as the argument shown, or set `CX_HE_DATA`: with no argument, the scripts read the folder that
variable names. That default is the one change from the scripts as they ran: they had the path of that folder on the
machine they were written on, which is replaced here by the variable (the rows on b087881 were run again with the copies
as kept, with the variable set to the same folder: same outcome and lines). That folder is not committed anywhere: it holds MASSIVE text, of which the test split is never printed. No row reads
the v9 corpus. T10 also reads the tree's git history, so `<tree>` must be a clone. `T8-control` is T8's script with no
mode. The fix flow names it so because it exits 0 before and after the fix, not because it removes a condition. It is
the executor's T8 run; there is no separate T8 row.

`cx/` holds the scripts as the executor ran them on 11be2f7. `cx/adapted/` holds the six copies the fix prep fitted to
the fixes. The fix runs and the run on b087881 used them, as the table's commands say. ce_t1: T2's fix (d93d048)
changed the lines it moves, and the original stops at its assertion on them. ce_t2: T2's fix makes run A stop by
design, and the original lets that stop escape (exit 1 after a 60 s wait); the copy catches it, and where A returns it
is the original. ce_t4, ce_t6 and ce_t9: their fixes change only a comment, a docstring or the report, so the copies
also read that wording, as ce_r3 and ce_r10 did. ce_t5: the original asserts the old column header, which T5's fix
replaces. On 11be2f7, run `cx/`. From d93d048 on, run `cx/adapted/` for these six. The fix prep reports that the
originals exit 1 there: T1, T2 and T5 at a step a fix changed (the lines T1 moves, A's stop, the old header), and T4,
T6 and T9 because a wording fix cannot change the behaviour they test. The adapted ce_t1 does not fit 11be2f7 (it
matches T2's code). The adapted ce_t2 gave the original's line on 11be2f7. The adapted ce_t1, ce_t4, ce_t5, ce_t6 and
ce_t9 first ran on the tree just before their own fix, and reproduced there.

`results-11be2f7.tsv` and `results-b087881.tsv` hold every kept row's outcome on the head and on the last fix commit
(the 54 rows of `../2026-12-28-204506d/`, then this run's 10 rows), with no header. Their columns are id, exit, last
line of stdout, last line of stderr and entries left in TMPDIR; temporary paths are written `<tmp>`. They are written
as in `../2026-12-28-204506d/`: spaces at the ends of each stdout and stderr line are dropped, and three rows (H3,
H3-pieces, H19) are written without the CSV quoting those files have. On b087881, every row is from the run of all 64
rows on that commit. On 11be2f7, the 54 earlier rows are from their rerun on the head. T2's row is from the run before
T2's fix, the first fix, which ran on 11be2f7 with the adapted copy. The other nine are the executor's runs of `cx/`
on 11be2f7: the last line each script printed, and its exit. Those two sources keep stdout and stderr in one file and
do not count TMPDIR entries, so these ten rows read "not captured" in the last two columns.

| ID | Command | Python | Claim (at 11be2f7) | On 11be2f7: exit, outcome | On b087881: exit, outcome | Same or changed, and why |
|---|---|---|---|---|---|---|
| T1 | `cx/adapted/ce_t1_load_while_held.py` <tree> (11be2f7: `cx/ce_t1_load_while_held.py`) | torch | the R4 test protects both halves of the R4 fix, the model loaded while the text is held included | 1, REPRODUCED: with the load moved after the finally, a model written at the path after the unlink is recorded as the run's own, and the R4 test and 5 other train tests pass | 0, NOT REPRODUCED: the regression breaks the guarantee, and a test detects it | DIFFERS; Yes: c9f5584 (test only), cx 1 to 0. The adapted copy since d93d048 |
| T2 | `cx/adapted/ce_t2_text_by_path.py` <tree> | torch | `training_text_sha256` is the hash of this run's text, and the `finally` removes this run's text | 1, REPRODUCED: run A recorded run B's text hash, and its finally removed B's text while B was in training; B then ended with OSError (not recorded as failed) | 0, NOT REPRODUCED: A stopped (not the file this run wrote) and recorded nothing; B's text kept; B returned | DIFFERS; Yes: d93d048 (hashes the bytes written, removes the text only if it is still the run's own), cx 1 to 0. A's stop is by design |
| T3 | `cx/ce_t3_leftover_message.py` <tree> | torch | a leftover training text holds MASSIVE he-IL train (the refusal message) | 1, REPRODUCED: the next run stops at en-only-he25-v450.input.txt with a message saying it holds MASSIVE he-IL train; the file (263 lines) holds 0 Hebrew-block characters | 0, NOT REPRODUCED: the same leftover (263 lines, 0 Hebrew-block characters) stops the next run; the message no longer says it holds MASSIVE he-IL train | DIFFERS; Yes: 27e1e12 (the message's wording, and a test), cx 1 to 0 |
| T4 | `cx/adapted/ce_t4_native_end.py` <tree> (11be2f7: `cx/ce_t4_native_end.py`) | torch | the training text is removed whether the training succeeds or fails; only a kill leaves it | 1, REPRODUCED: SentencePiece ended the process natively (SIGABRT) under RLIMIT_AS +8 MB; no Python exception, x.input.txt left, the next run stops at it (5 of 5 limits) | 0, NOT REPRODUCED: the same native end leaves x.input.txt, as the comment now says it can be; the next run stops at it (5 of 5 limits) | DIFFERS; Yes: 2f64e23 states the limit (comment only); the text is still left, as the comment now says. The count of limits varies (4 of 5 at the recheck on 2f64e23) |
| T5 | `cx/adapted/ce_t5_share_label.py` <tree> $CX_HE_DATA/massive/1.1 (11be2f7: `cx/ce_t5_share_label.py`) | torch | the column gives each tokenizer's Hebrew share of its training characters | 1, REPRODUCED: under 'Hebrew share of training characters', en-only rows print 0.0% while their records count Hebrew-block characters (3 of 3 committed controls; made-up: 88 characters, 0.34%) | 0, NOT REPRODUCED: the column is headed 'he-IL utterances' share of training characters' in table() and the report, which is 0.0 for an en-only text by definition | DIFFERS; Yes: 1e6878d (the header, the report's tables and a test), cx 1 to 0. The controls still print 0.0%, which the new header covers |
| T6 | `cx/adapted/ce_t6_model_identity.py` <tree> (11be2f7: `cx/ce_t6_model_identity.py`) | torch | the vocabulary hash leaves out only the normalizer; another model file is refused | 1, REPRODUCED: model files that differ outside the normalizer are measured under the record with other figures (a piece retyped USER_DEFINED: en_tokens 353->587; treat_whitespace_as_suffix: 353->367) | 0, NOT REPRODUCED: the same files are measured under the record, as the docstring now says they can be (the same figures) | DIFFERS; Yes: 1ae357c states the limit (docstring only); the files are still measured under the record, as the docstring now says |
| T7 | `cx/ce_t7_bos_eos_unpinned.py` <tree> | torch | the published token counts add no BOS or EOS, and a test pins it | 1, REPRODUCED: with BOS and EOS added in measure(), the test tokens grow by exactly 2 per utterance, and all 4 tests that call measure() or fertility() pass | 0, NOT REPRODUCED: the published counts change, and a test detects it (test_measure_publishes_the_file_it_measured) | DIFFERS; Yes: 50bd835 (test only), cx 1 to 0 |
| T8-control | `cx/ce_t8_seams_engage.py` <tree> | torch | the read-rewrite and open-guard tests catch what they are named for (their seams engage) | 0, NOT REPRODUCED on 3.13.18: every committed seam catches its pathlib regression; but a no-op seam lets it pass in 5/5, and an os.open read passes the committed seam in 5/5 | 0, NOT REPRODUCED: the same, but a no-op seam lets the regression pass in 0/5; an os.open read still passes in 5/5 | SAME exit; the line changed: 0719173 makes each seam assert that it engaged (5/5 to 0/5), and the guard's comment now says it does not record os.open. The 3.14 part was not run (UNVERIFIED) |
| T9 | `cx/adapted/ce_t9_hebrew_pieces_denominator.py` <tree> $CX_HE_DATA (11be2f7: `cx/ce_t9_hebrew_pieces_denominator.py`) | torch | the byte fallback shares are of the Hebrew pieces | 1, REPRODUCED: the shares called 'of the Hebrew pieces' are over every piece: mixes 4.8-6.1% of prompt pieces, 6.0-8.2% of the prompt's Hebrew pieces; v9-count 53.0% of all pieces, 61.9% of its Hebrew pieces | 0, NOT REPRODUCED: the report no longer calls these shares 'of the Hebrew pieces' (the same figures) | DIFFERS; Yes: b087881 (the report's wording; no number changed), cx 1 to 0 |
| T10 | `cx/ce_t10_business_tokens_reproduce.py` <tree> $CX_HE_DATA | torch | the listed commands make business_benchmark_tokens.json, and each vocab_sha256 is the file run's | 0, NOT REPRODUCED: the listed command plus made_by's transformation gives 15 of 15 entries exactly; tokenizer_report.py's own keys differ, and no committed code does the transformation | 0, NOT REPRODUCED: the same | SAME (NO REPRODUCTION on both); no fix |

## The 54 earlier rows

The kept rows of `../2026-12-27-58ca942/` (38) and `../2026-12-28-204506d/` (16) were rerun from those folders on
11be2f7 and on b087881. On 11be2f7, 54 of 54 have the same outcome as their record in
`../2026-12-28-204506d/results-11be2f7.tsv`. 51 are written the same, and 3 (H3, H3-pieces, H19) differ only in that
file's CSV quoting. On b087881, 54 of 54 have the same outcome as on 11be2f7. Five lines moved. H2, H13 and
H13-control differ only in a temporary folder's name, written `<tmp>` here. H5's "(17 commits)" became "(22
commits)", because five fix commits touch the Hebrew scripts (d93d048, 27e1e12, 2f64e23, 1e6878d and 1ae357c). H14's
two router-test line numbers moved by 5 (68 and 104 to 73 and 109), because 0719173 adds five lines to the
read-rewrite seam above them. H14's counts are the same.
