# Break-test counterexamples: Aidal PR #31, head 4a22ae3

Found on head `4a22ae3436dfe13d685a190eab4537dc11e01e42` (29 December 2026), by the break test that replaced the run
on 9c9c127. The fixes are on branch `break-test/2026-12-29-4a22ae3`, last fix commit `5a6c7e7`
(`5a6c7e7782cfd641a9324a680e8cc25c5c213f62`). Fix commits, oldest first: 80c92b0 (H7), 0e4973d (H5), 456f93f (H9),
947053e (H4), 93a6dcf (H8), 5df78e0 (H1), c168425 (H2), 7c1354b (H3), 5a6c7e7 (H6).

Each script runs from an empty temporary directory, with HOME and TMPDIR in it, as `python3 -I <script> <tree root>`.
`ce_h7_system_turn.py` also takes `RAW`, the pinned raw folder, as a second argument. It then reads
`RAW/taskmaster1/TM-1-2019/self-dialogs.json` and `woz-dialogs.json` and prints counts of their speaker values only;
without `RAW` it skips that count. `ce_h4_uncommitted_manifest.py` (both copies) compares the tree's
`model/v9-english/arms.json` with git's `HEAD` copy, so `<tree root>` must be a clean clone. No other script reads a
dataset: every dialogue, number, address, corpus and manifest is made up. Each checks its controls first. Exit 1 and
"REPRODUCED" mean the defect is there; exit 0 and "NOT REPRODUCED" mean it is not; exit 2 and "PROBE DEFECT" mean a
control failed. All nine ran with the machine's python3, Python 3.13.18 with CI's torch stack ("torch" below). They
import only the standard library and the tree's `model/` modules. None was run with the plain Python, so whether they
need a package is not shown.

`adapted/` holds the three copies the fix prep fitted to the fixes. The fix loop ran them before and after their fixes,
and the run on 5a6c7e7 used them, as the table's commands say. `ce_h4` and `ce_h9`: on a tree with their fix, the
gate's refusal (`SystemExit("Stop: ...")`) escapes the original, which then exits 1, as REPRODUCED does. The copies
catch the refusal and count it as refused. `ce_h5`: the original calls `taskmaster_dialogues` once per file, which is
not how the build reads the two Taskmaster-1 files from 0e4973d on, so on a fixed tree it would still keep dlg-z. The
copy reads both files in one call where the function takes a list, and one by one where it does not. Nothing else is
changed. On 4a22ae3, run the originals: the table's rows there are theirs. The files record no run of the copies on
4a22ae3 itself. Each first ran in the fix loop on the tree just before its own fix (80c92b0 for H5, 0e4973d for H9,
456f93f for H4), where it exited 1 with the original's line on 4a22ae3. The originals of H4, H5 and H9 were not run on
5a6c7e7.

`ce_4fe9b44_h2_adapted.py` is an earlier run's kept script, CE-H2 of `../2026-12-27-4fe9b44/`, fitted in this run to
947053e's rule, with its runs on three commits (the end of this file).

`results-4a22ae3.tsv` and `results-5a6c7e7.tsv` hold every row's outcome on the head and on the last fix commit, with no
header: the 17 kept rows (the 16 of `../2026-12-28-9c9c127/`, then KEPT), then this run's 9, in the order the fix loop
took them. There, this run's H1 to H9 are named new-H1 to new-H9, to keep them apart from the 9c9c127 run's H1 to H15.
The columns are id, exit, last line of stdout, last line of stderr and entries left in TMPDIR, as in
`../2026-12-29-11be2f7/`; `../2026-12-28-9c9c127/results-4c24dda.tsv` has no stderr column. Every stderr line of the 17
rows on 4a22ae3 and of the 26 rows on 5a6c7e7 is empty. The entries-left count is written without the space after it
that the run's summaries have. No line holds a temporary path; where this inventory names one, it writes `<tmp>`.

On 4a22ae3, the 17 kept rows are from their rerun in one new clone of the head. The 9 are the executor's runs of these
scripts in a clone of its own: its exit and the result line it recorded. That source keeps stdout and stderr together
and does not count TMPDIR entries, so these 9 rows read "not captured" in the last two columns. On 5a6c7e7, all 26 rows
are from one run, one at a time, in one new clone of that commit, with the adapted copies for H4, H5 and H9 and `RAW`
for H7. The 16 rows of `../2026-12-28-9c9c127/` ran as its inventory says: the plain Python 3.13, and H14 with CI's
torch stack under `ulimit -t 150`. KEPT is one row for the 16 older rows of `../2026-12-24-d7ba0a9/` and
`../2026-12-27-4fe9b44/`. The run's `run_kept.sh` runs each from those folders with the torch stack, as
`python -I <script> <tree>/model` (`<tree>` for 4fe9b44's CE-H7 and CE-H10), and prints one line per script; KEPT's
line is the last of them. `run_kept.sh` is not kept here, since it names this machine's folders.

H12-scan takes a folder of arms rebuilt from the raw data (`verify_v9_evidence.py --raw RAW --work W` leaves one in
`W/arms`). On 4a22ae3 it was given the arms rebuilt during the run on 9c9c127 (`<tmp>/rebuild-vxO1qg/arms`), whose
manifest has the hash of 4a22ae3's `arms.json` (prefix `96e23102fac11901`). On 5a6c7e7 it was given the arms the
evidence check of 5a6c7e7 rebuilt (`<tmp>/verify-5a6c7e7/work/arms`), whose manifest has the hash of 5a6c7e7's
`arms.json` (prefix `05bc77d351689e14`). Both prefixes are the run's report's. That report's remaining risk 8 still
says this row reads the old arms on 5a6c7e7. Its own paragraph on the run on 5a6c7e7, and the spec the run ran from,
say it read the new ones; this inventory follows them.

| ID | Command | Python | Claim (at 4a22ae3) | On 4a22ae3: exit, outcome | On 5a6c7e7: exit, outcome | Same or changed, and why |
|---|---|---|---|---|---|---|
| new-H1 (F1) | `ce_h1_address_forms.py <tree>` | torch | a customer's own street address, or the agent giving it back, is found (`DATA_NOTICE.md:44`, `README.md:22`) | 1, REPRODUCED: 22 of 22 made-up address forms are kept (controls: 5 of 5 dropped as address) | 0, NOT REPRODUCED: all 22 forms dropped | CHANGED: 5df78e0 (code, test, evidence rebuilt, docs), cx 1 to 0 |
| new-H2 (F2) | `ce_h2_split_turns.py <tree>` | torch | each turn is filtered as it trains (`README.md:22`) | 1, REPRODUCED: 3 of 3 split cue/value dialogues are kept; the same statements in one turn: 3 of 3 dropped | 0, NOT REPRODUCED: all 3 split dialogues dropped | CHANGED: c168425 (code, test, evidence rebuilt, docs), cx 1 to 0 |
| new-H3 (F3) | `ce_h3_filler_turns.py <tree>` | torch | an answer is read with the ask before it (`taskmaster1-privacy-check.md:10`) | 1, REPRODUCED: 2 of 2 answers after an asker's filler turn are kept; without the filler pair, or with only the customer's filler: 4 of 4 dropped | 0, NOT REPRODUCED: all 2 dropped | CHANGED: 7c1354b (code, test, evidence rebuilt, docs), cx 1 to 0 |
| new-H4 (F4) | `adapted/ce_h4_uncommitted_manifest.py <tree>` (4a22ae3: `ce_h4_uncommitted_manifest.py`), a clean clone | torch | only an arm of the committed `arms.json` trains (`POLICY.md:70`) | 1, REPRODUCED: run_plan, run_file and require_approved_data accept arm 80-20 of a manifest that is not the committed one; a rewritten manifest naming the committed holdout's hash as arm 80-20 gives _arm_problems [] | 0, NOT REPRODUCED: accepted=False (forged manifest refused), holdout as an arm refused by _arm | CHANGED: 947053e (code, test, POLICY.md), cx 1 to 0 with the adapted copy. POLICY.md now says a manifest edited by hand to copy the checked fields is not caught where training runs (the owner's decision) |
| new-H5 (F6) | `adapted/ce_h5_copy_across_files.py <tree>` (4a22ae3: `ce_h5_copy_across_files.py`) | torch | a copy of a dropped dialogue is dropped by the holdout's rule (`DATA_NOTICE.md:44`, `README.md:22`) | 1, REPRODUCED: dlg-y dropped (phone) in one Taskmaster-1 file, its near-copy dlg-z kept in the other, though `_holdout_units` over both files makes them one unit; 0 such records in the pinned data | 0, NOT REPRODUCED: dlg-z kept=False joined=True | CHANGED: 0e4973d (`taskmaster_dialogues` takes a list of files; the build reads both in one call), cx 1 to 0 with the adapted copy. No further drop in this build |
| new-H6 (F5) | `ce_h6_phone_forms.py <tree>` | torch | the privacy check lists the forms no rule reads (`taskmaster1-privacy-check.md:10, 12, 44`) | 1, REPRODUCED: 5 of 5 made-up phone forms give private_data [], none in the report's list; the report names 0 of 3 newest rules | 0, NOT REPRODUCED: the 5 forms still unread, missing_from_list=[] | CHANGED: 5a6c7e7 (docs only), cx 1 to 0. The forms are not read; the list now names them (the owner's decision). Its line before the fix differs from 4a22ae3's (below) |
| new-H7 (F7) | `ce_h7_system_turn.py <tree> RAW` | torch | every turn the builder keeps is filtered, SYSTEM turns included (`taskmaster1-privacy-check.md:10`) | 1, REPRODUCED: a SYSTEM turn giving the address back is kept and trains as 'Agent:'; SYSTEM utterances in the pinned files: 0 | 0, NOT REPRODUCED: the SYSTEM turn is dropped as ['address'] | CHANGED: 80c92b0, cx 1 to 0. No record of this build is affected: the pinned files have no SYSTEM speaker, counted again on 5a6c7e7 |
| new-H8 (F8) | `ce_h8_compare_not_bytes.py <tree>` | torch | "5 of 5 files match" means byte-identical (4a22ae3's message) | 1, REPRODUCED: compare gives [] ('5 of 5 files match') with 2 files whose bytes differ; the mechanism only, since at 4a22ae3 the five files are byte-identical (`cmp`) | 0, NOT REPRODUCED: byte-different files ['arms.json', 'counts.json'], compare problems 2 | CHANGED: 93a6dcf (a file whose bytes differ is named), cx 1 to 0 |
| new-H9 (F9) | `adapted/ce_h9_scan_after_hash.py <tree>` (4a22ae3: `ce_h9_scan_after_hash.py`) | torch | the records whose sources the gate checked are the ones that train (`policy_gate.py:261-270`, `train.py:186`) | 1, REPRODUCED: with the corpus swapped between the gate's hash and its source scan, a pending-source corpus is accepted (needs a concurrent writer) | 0, NOT REPRODUCED: hash calls on the corpus 0, prepare hash matches False, refused as pending | CHANGED: 456f93f (the corpus is hashed and scanned from one read), cx 1 to 0 with the adapted copy |

The fix loop's own runs agree with these rows. Each of the 9 lines on 5a6c7e7 is the line its script gave just after
its fix, with the same exit. Each line on 4a22ae3 is the line it gave just before its fix, but for H6: on 7c1354b it
said "report names 1 of 3 newest rules", where 4a22ae3 gave 0. The report infers that the doc edits of F1 to F3 had
named one by then.

## The 17 earlier rows

On 4a22ae3, the 16 rows of `../2026-12-28-9c9c127/` were compared with their record in its `results-4c24dda.tsv`, row
by row: exit, last line of stdout and entries left. That file has no stderr column, and every stderr line here is
empty. 16 of 16 are the same, and written the same. 11 exit 0. H7, H10 and H11 exit 1, as on 4c24dda: they are limits
the 9c9c127 run stated instead of removing them. H7 is its F11, the unit rule's stated limit (runs found in more than
100 records are not counted): two near-copies sharing 80% of their runs are not joined. H10 is F7's one street form
with no type word. H11 is its F12: copies of one Taskmaster-1 id that differ by one word are split between train and
validation.
H12-committed exits 3, UNVERIFIED by design: no committed scan reproduces HANDOFF.md's 0. H14 exits 2, an old probe
defect: the probe expects four ReproduceTests, and there are five since 1d51eac (under its mutant 5 ran, with 1
failure, and 14 build calls lost their excluded.json). KEPT has no row in `results-4c24dda.tsv`. Its 16 inner rows on
4a22ae3 are byte for byte the last run's rerun of them on 4c24dda, a table outside the kept folders: 16 of 16 the same.
Among them CE-H8 and CE-H9 exit 1 with no REPRODUCED line: they stop at the plan-quoting approval, as on 4fe9b44,
and their adapted copies stand in for them.

On 5a6c7e7, the 17 rows were compared with this folder's rows on 4a22ae3 in the same way, stderr included. 15 of 17
are the same, and written the same. Two differ:
- H12-committed: 3, UNVERIFIED, to 0, `NOT REPRODUCED: a committed scan exists`. Its first line now reads `claim
  present: False`. HANDOFF.md no longer has the sentence the script looks for ("a scan of both arms of this build found
  0"): 5df78e0, c168425 and 7c1354b rewrote it to give the one near-copy below. The script prints its last line whenever
  that sentence is missing. Its second line still lists no committed scan output and no scan code. So no committed scan
  exists, and the exit 0 says only that the claim is gone (the report's PD-3). The script is kept as it ran.
- H12-scan: in the 80/20 arm, holdout 2189 and 4272 arm dialogues became 2159 and 4283, still 0 and 0. Its other line,
  for the 60/40 arm, went from 8601 arm dialogues, 0 and 0, to 8560, 1 and 1. It read other arms (above): F1 to F3
  changed them, and one holdout dialogue now shares more than half of its 10-word runs with a 60/40 dialogue, by either
  measure. HANDOFF.md now states it (the report's remaining risk 4).

KEPT's own row is the same, but one of its 16 inner rows changed, as KEPT shows only its last inner line.
`4fe9b44:CE-H2` went from exit 0 (the last line of its NOT REPRODUCED message) to exit 1, with the last line `Stop:
arms.json is not the experiment's manifest: its corpus is not the approved build counts-approved.json reports; ...`.
That is the refusal 947053e (H4's fix) added: CE-H2 points `ARMS_PATH` at a made-up manifest that has arms and files
only, so its setup (`approved_toy_run`, outside the try around `require_approved_data`) stops first, and the stop
escapes. So on 5a6c7e7 the original no longer reaches its own check. The other 15 inner rows are the same.

`ce_4fe9b44_h2_adapted.py` is CE-H2 fitted to that rule: its made-up manifest also has the four fields the gate now
checks (`corpus_sha256`, `count_tokenizer`, `seed`, `holdout_fraction`), with `counts-approved.json` beside it, as
`test_policy_gate.py`'s ArmBindingTests writes them on 5a6c7e7. A tree before 947053e ignores both. Nothing else
changed. The original and the copy were run on three commits, each in a new clone, one at a time under the suite lock:

| Commit | Original: exit, last line | Fitted copy: exit, last line |
|---|---|---|
| 4fe9b44 (before CE-H2's fix) | 1, `REPRODUCED: the holdout is approved as arm 80-20` | 1, the same |
| 4a22ae3 | 0, `- the corpus is the shared holdout, which no arm trains on` | 0, the same |
| 5a6c7e7 | 1, stderr `Stop: arms.json is not the experiment's manifest: ...` | 0, `- the corpus is the shared holdout, which no arm trains on` |

So the copy still finds the defect where it was, and on 5a6c7e7 the hypothesis does not reproduce. From 5a6c7e7 on,
run the copy, as `python3 -I ce_4fe9b44_h2_adapted.py <tree>/model`; KEPT's `run_kept.sh` still runs the original.

On 5a6c7e7, the rows that exit 1 by design are H7, H10 and H11 (the limits above) and, inside KEPT, CE-H8 and CE-H9.
4fe9b44:CE-H2's exit 1 is not by design: it is the setup stop above, and its fitted copy exits 0. H14 still exits 2. The 9 new rows exit 0. On both commits the clone held
`model/__pycache__/` after KEPT, so the 9 rows after it on 5a6c7e7 show it too; after every row before KEPT it was
clean. Every row left 0 entries in its TMPDIR, where that was counted.
