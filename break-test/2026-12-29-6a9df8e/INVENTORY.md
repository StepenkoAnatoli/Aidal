# Break-test counterexamples: Aidal PR #37, head 6a9df8e

Found on head `6a9df8e48922ed6f94ebbd116f487a232ebb6550` (29 December 2026), by the break test that replaced the run
on 1da422d. The fixes are on branch `break-test/2026-12-29-6a9df8e`, last commit `ded8aa6`
(`ded8aa61abc9de239b00149146fb7ea5c613315e`). Each runs from an empty temporary directory, with HOME and TMPDIR in it,
as `python3 -I <script> <tree root> [args]`, and exits 1 when it reproduces. They ran with Python 3.13.18 and the
packages of CI's torch job (torch 2.8.0+cpu, numpy 2.5.3, sentencepiece 0.2.1). Every input is made up, but for what
they read of the tree (`model/`, `SECURITY.md`, `.github/workflows/`) and, for H17, the tree's own git history.

This run's identifiers repeat those of the run on 1da422d (`H1` to `H27` there), so in the results files and in a
rerun's spec they are written `6a9df8e-H1` and so on.

`cx/` holds the 25 scripts as the executors ran them on 6a9df8e: one for each of the 24 hypotheses, and for H12 also
`ce_h12_static_coverage.py`, its static half. `cx/adapted/` holds five copies the fix prep fitted to the fixes, which
the fix loop and the run on ded8aa6 used:

- ce_h5: the `%%timeit` setup case is restated without `-s`, which `%%timeit` does not have and IPython refuses (the
  external facts' E-09 to E-11); its setup code is the rest of the first line after the options (E-09).
- ce_h12_mutation_later: its member list also holds `pkgutil.resolve_name`, which F14's fix (2da583b) adds to
  `DYNAMIC`.
- ce_h15: X is set by a double-quoted string that holds a real newline, not by `$'...'`, since F17's fix (3e49c43)
  makes a `$'...'` string with an escape a problem, which broke the no-expansion control; bash gives X the same value
  either way.
- ce_h17: when the count's lines are not committed yet (the fix loop runs its after-probe before the commit), it
  reads the rules from the tree; and a re-run is the recorded command (`ce_h27_counts.py . a`) or its result, not the
  script's bare name, which F9's fix (fb3e7fe) adds to SECURITY.md.
- ce_h22: `model/generate.py` is frozen with benchmark v1, so its half is a stated limit (the owner's decision on
  H22): the copy reproduces when train.py trains with bytes no check compared with the run file's hash, or when
  `generate.load` reads the swapped tokenizer and SECURITY.md does not state that limit.

On 6a9df8e each copy exits 1, as its original does (the `-adapted` rows of `results-6a9df8e.tsv`). On 6a9df8e run
`cx/`; from the fix named above on, run `cx/adapted/` for these five.

`ce_h12_static_coverage.py` was run on 6a9df8e only, where it gives its original result. On ded8aa6 it stops at its
own assertion (`AssertionError`, exit 1): its name list lacks `pkgutil.resolve_name`, which `DYNAMIC` holds from
2da583b (F14) on. Its method also sees only names a test writes whole, while F11's tests (ca4ca5d) build some from
loop variables. H12's rerun row is therefore the
mutation run, `cx/adapted/ce_h12_mutation_later.py <tree> --run`, not the static count.

`cx/adapted-kept/ce_h20_unplanted_branches.py` is a copy of `../2026-12-27-1da422d/adapted/ce_h20_unplanted_branches.py`
fitted to F7's fix (96f5df9), which widened the private-key pattern to
`-----BEGIN (?:[A-Z0-9 ]*PRIVATE KEY|PGP (?:PRIVATE|SECRET) KEY BLOCK)-----|PuTTY-User-Key-File-\d+:`. The 1da422d copy's
private-key mutant edits the old pattern whole, so from 96f5df9 on it stops with `NOT REPRODUCED: probe defect,
'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----' is not in the source exactly once` (exit 1). The fitted copy edits the first
alternative in the same way. On ed9b70e and on 96f5df9 (13:50:20 and 13:51:01 UTC, each in a new clone under the
suite lock), and on ded8aa6, it gives `NOT REPRODUCED: 0/6 live mutants pass all 65 tests of test_security.py ()`
(61 tests on 96f5df9), the verdict of the 1da422d copy on 6a9df8e (46 tests). From 96f5df9 on, run it in place of the
1da422d copy.

`h17_count.py` is not a counterexample: it is the history count SECURITY.md threat 6 cites (F10, ed9b70e).
`python3 -I h17_count.py <tree root> <rev>` prints counts, and for a hit only its path, line and kind; exit 0 when
nothing is found. On 29 December 2026 over 6a9df8e it found nothing, as threat 6 says.

`results-6a9df8e.tsv` and `results-ded8aa6.tsv` hold every row's outcome on the head and on the last commit, with no
header. Their columns are id, exit, last line of stdout, last line of stderr and entries left in TMPDIR; temporary
paths are written `<tmp>`, and spaces at the ends of each stdout and stderr field are dropped. On 6a9df8e: the 30
rows of the run on 1da422d, from their rerun on the head (01:42:02 to 01:43:12 UTC, under the suite lock), then this
run's 30 rows (the 24 originals, the static count and the five fitted copies as `-adapted`), from one run on the head
(14:04:17 to 14:06:14 UTC, under the suite lock). On ded8aa6: the 54 rows of one run on that commit (14:01:06 to
14:04:00 UTC, under the suite lock), with the fitted H20a and the fitted copies, then the static count (14:06:15).

The 30 rows of the run on 1da422d have the same exit on ded8aa6 as on 6a9df8e: 25 exit 0, and H4, H6, H10, H20 and
H27B exit 1, for the reasons the 1da422d report gives. H20a does so through the fitted copy.

| ID | Command | Claim (at 6a9df8e) | On 6a9df8e: exit, outcome | On ded8aa6: exit, outcome | Same or changed, and why |
|---|---|---|---|---|---|
| 6a9df8e-H1 | `cx/ce_h1_heredoc_double_count.py <tree>` | a split name beside a whole one is reported | 1, REPRODUCED: 2/2 bash-changed bodies cancel the split name on row 2 (controls report it; bash hands python3 an unsafe tor … | 0, NOT REPRODUCED: every case reports the split name. real heredoc, body bash changes: split reported=True problems=1 bash … | DIFFERS; Yes: 3a28c33, exit 1 to 0 |
| 6a9df8e-H2 | `cx/ce_h2_shell_python_step.py <tree>` | the workflow's run text is shell text | 1, REPRODUCED: 2/2 shell: python steps give no problem. alias: loading_problems=0 workflow_problems=0 same code as .py=1; l … | 0, NOT REPRODUCED: each shell: python step is reported. alias: loading_problems=0 workflow_problems=1 same code as .py=1; l … | DIFFERS; Yes: efa4d3d, exit 1 to 0 |
| 6a9df8e-H3 | `cx/ce_h3_github_context_whole.py <tree>` | a secret in an expression is found | 1, REPRODUCED: 4/4 whole-context forms give no 'uses a secret'. ${{ toJson(github) }}: 0 problems; ${{ toJSON(github) }}: 0 … | 0, NOT REPRODUCED: each whole-context form is a secret. ${{ toJson(github) }}: 1 problems; ${{ toJSON(github) }}: 1 problem … | DIFFERS; Yes: 9956888, exit 1 to 0 |
| 6a9df8e-H4 | `cx/ce_h4_cross_module_alias.py <tree>` | an alias is followed | 1, REPRODUCED: cross-module aliases give no problem while 4 unsafe loads run. loading_problems over util.py, b.py, c.py: 0; … | 0, NOT REPRODUCED: loading_problems over util.py, b.py, c.py: 4; one-file control: 2; util2.torch.load control: 1; stand-in … | DIFFERS; Yes: 9fef7ba, exit 1 to 0 |
| 6a9df8e-H5 | `cx/adapted/ce_h5_line_magic_python.py <tree>` (6a9df8e: `cx/ce_h5_line_magic_python.py`) | a notebook's magics are read | 1, REPRODUCED: 6/6 magic forms give no problem. %time with an alias: 0; %timeit with an alias: 0; %time with a loader as a … | 0, NOT REPRODUCED: each magic form is reported. %time with an alias: 1; %timeit with an alias: 1; %time with a loader as a … | DIFFERS; Yes: d7a6227, exit 1 to 0 |
| 6a9df8e-H6 | `cx/ce_h6_heredoc_cr_terminator.py <tree>` | a heredoc ends as bash ends it | 1, REPRODUCED: file with pass\r line: 0 problems; control without it: ['y.sh:3: torch.load without weights_only=True']; sam … | 0, NOT REPRODUCED: file with pass\r line: 1 problems; control without it: ['y.sh:3: torch.load without weights_only=True']; … | DIFFERS; Yes: 0cef24d, exit 1 to 0 |
| 6a9df8e-H7 | `cx/ce_h7_expansion_in_name.py <tree>` | an expansion in a name is unreadable | 1, REPRODUCED: 7/7 expanded names give no problem. tor${X}ch.load [inside the name]: 0; torch${X}.load [inside the name]: 0 … | 0, NOT REPRODUCED: each expanded name is reported. tor${X}ch.load [inside the name]: 1; torch${X}.load [inside the name]: 1 … | DIFFERS; Yes: c0f4d3c, exit 1 to 0 |
| 6a9df8e-H8 | `cx/ce_h8_ansi_c_quoting.py <tree>` | shell text is read as bash joins it | 1, REPRODUCED: 4/4 $'...' escapes give no problem. hex \x61: 0; octal \141: 0; unicode \u0061: 0; pickle, hex \x6b: 0; cont … | 0, NOT REPRODUCED: each $'...' escape is reported. hex \x61: 1; octal \141: 1; unicode \u0061: 1; pickle, hex \x6b: 1; cont … | DIFFERS; Yes: 3e49c43, exit 1 to 0 |
| 6a9df8e-H9 | `cx/ce_h9_bang_continuation.py <tree>` | a `!` line is shell text | 1, REPRODUCED: cell with a continued ! line: 0 problems; one-line ! control: 1; the joined line runs python3 -c with torch. … | 0, NOT REPRODUCED: cell with a continued ! line: 1 problems; one-line ! control: 1; the joined line runs python3 -c with to … | DIFFERS; Yes: 2441626, exit 1 to 0 |
| 6a9df8e-H10 | `cx/ce_h10_row_identity.py <tree>` | names are matched as bash joins them | 1, REPRODUCED: with the my prefix: 0 problems; control without it: 1 split problem on row 1; bash hands python3 'mytorch.lo … | 0, NOT REPRODUCED: with the my prefix: 1 problems; control without it: 1 split problem on row 1; bash hands python3 'mytorc … | DIFFERS; Yes: 04ae3f6, exit 1 to 0 |
| 6a9df8e-H11 | `cx/ce_h11_lookup_base_exempt.py <tree>` | a module used as a value is a problem | 1, REPRODUCED: 4/4 lookups give no problem. torch.serialization.pickle.load: 0; torch.__dict__['load']: 0; torch.__getattri … | 0, NOT REPRODUCED: torch.serialization.pickle.load: 1; torch.__dict__['load']: 1; torch.__getattribute__('load'): 1; pkguti … | DIFFERS; Yes: 2da583b, exit 1 to 0 |
| 6a9df8e-H12 | `cx/adapted/ce_h12_mutation_later.py <tree> --run` (6a9df8e: `cx/ce_h12_mutation_later.py`) | each member has a planted case | 1, REPRODUCED: 14/14 mutants pass every test of test_security: ['_pickle', 'cPickle', 'cloudpickle', 'joblib', 'shelve', 'b … | 0, NOT REPRODUCED: every mutant fails a test: ['_pickle', 'cPickle', 'cloudpickle', 'joblib', 'shelve', 'builtins.__import_ … | DIFFERS; Yes: ca4ca5d, exit 1 to 0 |
| 6a9df8e-H13 | `cx/ce_h13_parent_swap_mutant.py <tree>` | the parent loaded is the parent checked | 1, REPRODUCED: the test passes M1, which loads an unchecked parent: unchanged: test pass, swap at load -> trained, loaded p … | 0, NOT REPRODUCED: unchanged: test pass, swap at load -> trained, loaded parent is the checked one True (1 load); M1 re-has … | DIFFERS; Yes: 6a0ed97, exit 1 to 0 |
| 6a9df8e-H14 | `cx/ce_h14_pgp_private_key.py <tree>` | private keys are found | 1, REPRODUCED: PGP private key block -> [], PuTTY private key file -> []; control PEM RSA -> ['private key'], OpenSSH -> [' … | 0, NOT REPRODUCED: PGP -> ['private key'], PuTTY -> ['private key'] | DIFFERS; Yes: 96f5df9, exit 1 to 0 |
| 6a9df8e-H15 | `cx/adapted/ce_h15_expansion_in_comment.py <tree>` (6a9df8e: `cx/ce_h15_expansion_in_comment.py`) | a call's arguments are read safely | 1, REPRODUCED: shell check -> [], but python3 is handed code whose Python check is ['received:1: torch.load without weights … | 0, NOT REPRODUCED: shell check -> ['comment.sh:3: a torch.load call this check cannot read']; python3 handed -> ['received: … | DIFFERS; Yes: 5d0720f, exit 1 to 0 |
| 6a9df8e-H16 | `cx/ce_h16_cited_evidence.py <tree>` | the cited evidence is reachable | 1, REPRODUCED: directory cited True, present False; ce_h27_counts.py cited True, present 0; ids cited 10 (E-01 E-03 E-04 E- … | 0, NOT REPRODUCED: directory cited True, present False; ce_h27_counts.py cited True, present 0; ids cited 19 (E-01 E-02 E-0 … | DIFFERS; Yes: fb3e7fe, exit 1 to 0 |
| 6a9df8e-H17 | `cx/adapted/ce_h17_history_count_patterns.py <tree>` (6a9df8e: `cx/ce_h17_history_count_patterns.py`) | the history count used the same patterns | 1, REPRODUCED: count's lines last written in 9b409c2; since then CREDENTIAL_FILES gained 6 names (id_dsa id_ecdsa384_sk id_ … | 0, NOT REPRODUCED: count's lines last written in ed9b70e; since then CREDENTIAL_FILES gained 0 names (), other rules change … | DIFFERS; Yes: ed9b70e, exit 1 to 0 |
| 6a9df8e-H18 | `cx/ce_h18_key_case.py <tree>` | keys and events are read in any case GitHub reads | 1, REPRODUCED: checker half only: 6 of 6 other-case forms give no problem (Uses: (block step, no with); USES: (block step, … | 1, REPRODUCED: checker half only: 6 of 6 other-case forms give no problem (Uses: (block step, no with); USES: (block step, … | SAME; not fixed (remaining risk 1) |
| 6a9df8e-H19 | `cx/ce_h19_shebang_scripts.py <tree>` | every script is read | 1, REPRODUCED: bash shebang file without suffix -> 0 problems (as .sh: 1); python3 shebang file without suffix -> 0 (as .py … | 0, NOT REPRODUCED: bash shebang file without suffix -> 1 problems (as .sh: 1); python3 shebang file without suffix -> 1 (as … | DIFFERS; Yes: b8bfdcb, exit 1 to 0 |
| 6a9df8e-H20 | `cx/ce_h20_remote_reusable_workflow.py <tree>` | every checkout is read | 1, REPRODUCED: remote reusable workflow -> []; actions/checkout/.@v4 without with -> []; controls: local reusable workflow … | 0, NOT REPRODUCED: remote reusable workflow -> ['w.yml: uses a reusable workflow from another repository, whose steps this … | DIFFERS; Yes: 9e7f116, exit 1 to 0 |
| 6a9df8e-H21 | `cx/ce_h21_credential_names_bomless.py <tree>` | credential files and tokens are found | 1, REPRODUCED: no BOM: 3 of 3 missed (utf-16-le no BOM, utf-16-be no BOM, utf-32-le no BOM); .pem in another case missed: [ … | 0, NOT REPRODUCED: no BOM: 0 of 3 missed (); .pem in another case missed: []; outside the stated list (not counted): ['.env … | DIFFERS; Yes: 6a1894e, exit 1 to 0 |
| 6a9df8e-H22 | `cx/adapted/ce_h22_tokenizer_swap.py <tree>` (6a9df8e: `cx/ce_h22_tokenizer_swap.py`) | the tokenizer used is the one checked | 1, REPRODUCED: generate.load: hash checked on A (1 call), SentencePiece read B: True; train.py --tokenizer-from swapped aft … | 0, NOT REPRODUCED: generate.load: hash checked on A (1 call), SentencePiece read B: True, SECURITY.md states it: True; trai … | DIFFERS; Yes: cb02284, exit 1 to 0 |
| 6a9df8e-H23 | `cx/ce_h23_other_loaders.py <tree>` | `LOADERS` is complete | 1, REPRODUCED: checker passes: ['numpy.lib.format.read_array', 'from numpy.lib.format import read_array', 'numpy.lib.npyio. … | 0, NOT REPRODUCED: checker passes: ['numpy.lib.npyio.load']; ran code from the file: read_array True, dcp.load True (numpy … | DIFFERS; Yes: 88ac28e, exit 1 to 0 |
| 6a9df8e-H24 | `cx/ce_h24_built_string.py <tree>` | Python strings are read as code | 1, REPRODUCED: missed: ['two constants joined by +', 'str.join', 'exec of a %-format']; control (one constant) -> 1 problem … | 0, NOT REPRODUCED: missed: ['two constants joined by +', 'str.join', 'exec of a %-format']; control (one constant) -> 1 pro … | DIFFERS; Yes: 69fa332, exit 1 to 0 |
