# Break-test counterexamples: Aidal PR #37, head 1da422d

Found on head `1da422d2747b87c76d537f306af6347c7d31ac60` (27 and 28 December 2026). The fixes are on branch `break-test/2026-12-27-1da422d`, last fix
commit `62ded94` (its tip, `4629a66`, adds only a research corpus). Each script runs from an empty temporary directory,
with HOME and TMPDIR in it: `python3 -I <script> <tree root>`, with Python 3.13. `ce_h27_counts.py` also
takes a clone of the repository with its history (it counts commits). Each prints one line: REPRODUCED (exit 1) or NOT
REPRODUCED (exit 0); their inputs are made up in a temporary directory that is removed, and nothing is written in the
tree. Where a fix fails closed (H4, H6, H10), the script still exits 1 on the fixed head, since it looks for the old
rule's message. `adapted/ce_h20_unplanted_branches.py` is H20 for the heredoc reader of `3626d50`.

| ID | Script | Claim (at 1da422d) | On 1da422d: exit, outcome | On 62ded94: exit, last line |
|---|---|---|---|---|
| H1 | ce_h1_phantom_quote.py | lines are read as keys as YAML has them | 1, REPRODUCED 2/2 | 0, NOT REPRODUCED 0/2 |
| H2 | ce_h2_flow_comma.py | each checkout sets `persist-credentials: false` | 1, REPRODUCED 2/2; flow_values gives ['false'] | 0, NOT REPRODUCED 0/2; flow_values gives None |
| H3 | ce_h3_brace_secret.py | any secret in `${{ }}` is found | 1, REPRODUCED 2/2 | 0, NOT REPRODUCED 0/2 |
| H4 | ce_h4_dq_escapes.py | the rules read what GitHub reads | 1, REPRODUCED 5/5 (0 problems per case) | 1, REPRODUCED 5/5, the same line; each case now gets 1 problem |
| H5 | ce_h5_anchor_tag.py | a `#` inside a string is kept | 1, REPRODUCED 5/5 | 0, NOT REPRODUCED 0/5 |
| H6 | ce_h6_explicit_key.py | every `uses` key is found | 1, REPRODUCED (0 problems) | 1, REPRODUCED, the same line; the case now gets 2 problems |
| H7 | ce_h7_composite_action.py | an unsafe checkout fails the test | 1, REPRODUCED | 0, NOT REPRODUCED: the test fails with the composite checkout (ran 1) |
| H8 | ce_h8_github_token.py | a secret fails the test | 1, REPRODUCED (local half), UNVERIFIED | 0, NOT REPRODUCED: github.token and Secrets.X are flagged |
| H9 | ce_h9_case_variants.py | every checkout and its `with` are read | 1, REPRODUCED (local half), UNVERIFIED | 0, NOT REPRODUCED: both forms are flagged |
| H10 | ce_h10_yaml11_breaks.py | lines are YAML's lines | 1, REPRODUCED (local half): U+2028 and U+0085 (0 problems) | 1, REPRODUCED, the same line; each case now gets 1 problem |
| H11 | ce_h11_string_code.py | every `torch.load` is read | 1, REPRODUCED 4/4 | 0, NOT REPRODUCED 0/4 (1 problem each) |
| H12 | ce_h12_module_alias.py | an alias is followed | 1, REPRODUCED 10/10 | 0, NOT REPRODUCED 0/10 |
| H13 | ce_h13_other_unpicklers.py | no loader that runs code is imported | 1, REPRODUCED 8/8 (3 ran the payload) | 0, NOT REPRODUCED 0/8 (the same 3 still run the payload under torch) |
| H14 | ce_h14_safe_globals.py | `weights_only=True` reads plain data only | 1, REPRODUCED | 0, NOT REPRODUCED: the check misses 0/2 |
| H15 | ce_h15_heredoc_bash.py | a Python heredoc is checked as Python | 1, REPRODUCED 5/5 | 0, NOT REPRODUCED 0/5 |
| H16 | ce_h16_split_names.py | shell text is searched by name | 1, REPRODUCED 3/3 | 0, NOT REPRODUCED 0/3 |
| H17 | ce_h17_magic_cell.py | a notebook's code cells are read | 1, REPRODUCED (local half), UNVERIFIED | 0, NOT REPRODUCED: 1 problem in each %%capture case |
| H18 | ce_h18_yaml_run_escape.py | run text is read for loads | 1, REPRODUCED 2/2 | 0, NOT REPRODUCED 0/2 |
| H19 | ce_h19_markdown_shell.py | all shell text is read | 1, REPRODUCED | 0, NOT REPRODUCED: 1 problem with the line in RESCORE.md |
| H20 | ce_h20_unplanted_branches.py | each check has a planted case | 1, REPRODUCED: 6/6 live mutants pass all 17 tests | 1, no result line. On stderr: `NOT REPRODUCED: probe defect, 'body = re.sub(r"(?m)^\\t+", "", m.group(4)) if m.group(1) else m.group(4)' is not in the source exactly once`. Before stopping: unmutated 43 tests, 0 failing; the control mutant fails 2; the SHELL_SUFFIXES mutant fails 3 |
| H21 | ce_h21_sentinel.py | the scan reached the loaders | 1, REPRODUCED | 0, NOT REPRODUCED: the test fails on a scan of test_security.py alone, on nothing, and on tools.py alone |
| H22 | ce_h22_unreadable_message.py | the message says what was seen | 1, REPRODUCED | 0, NOT REPRODUCED: reported as "a torch.load call this check cannot read" |
| H23 | ce_h23_credential_scan.py | tokens and SSH keys are found | 1, REPRODUCED | 0, NOT REPRODUCED: the UTF-16 test fails, the underscore forms match, and id_dsa, id_ecdsa_sk and id_ed25519_sk are credential files |
| H24 | ce_h24_gap_pins.py | the expected failures pin the gaps | 0, NOT REPRODUCED: 3/3 gaps pass test_tools.py, but tools.py is pinned | 0, the same line |
| H25 | ce_h25_ignored_dirs.py | IGNORED is the `.gitignore` folders | 1, REPRODUCED: IGNORED leaves out ['cache'] | 0, NOT REPRODUCED: leaves out [] |
| H26 | ce_h26_check_then_load.py | the parent checked is the one loaded | 1, REPRODUCED | 0, NOT REPRODUCED: no `torch.load(args.finetune_from)` left in train.main (the script's own swap demonstration still loads the swapped file) |
| H27b | ce_h27b_commit_counts.py | the commit messages' counts | 1, REPRODUCED 1/2 (['5d1439f']) | 1, the same line |
| H27 | ce_h27_counts.py, with `$S/clone` | the history counts | 0: 39 branches, 0 pull request refs, 323 commits, 26 notebook blobs; 0 credentials, 0 notebooks with outputs, 0 credential file names; not 321/36/33/68 | 0, the same line and counts |
| H28 | ce_h28_torch_facts.py | torch 2.8.0's `weights_only` facts | 0, NOT REPRODUCED (torch 2.8.0+cpu facts) | 0, the same line |

`results-1da422d.tsv` and `results-62ded94.tsv`: the same outcomes as tables (62ded94's: id, exit, last line, what was
left in the temporary directory).
