# Break-test counterexamples: Aidal PR #31, head 9c9c127

Found on head `9c9c12770da7b31ebda9213ecd57e172b75539e1` (28 December 2026). The fixes are on branch
`break-test/2026-12-28-9c9c127`, last commit `4c24dda`. Each script runs from an empty temporary directory, with HOME and
TMPDIR in it: `python3 -I <script> <tree root>`, with Python 3.13 without torch; `ce_h14_reproduce_exclusions.py` with
CI's torch stack, under `ulimit -t 150`. `ce_h12_scan.py` also takes a folder of arms rebuilt from the raw data
(`verify_v9_evidence.py --raw RAW --work W` leaves one) and prints counts only. The others make up their own dialogue
text; none reads a dataset. Exit 1 and "REPRODUCED" mean the defect is there; exit 0 and "NOT REPRODUCED" mean it is not.
H7, H10 and H11 still reproduce on the fixed head: 17b431b, aa8e059 and 4c24dda state those limits instead (H10: the one
form without a street type). H12's committed check exits 3, UNVERIFIED, by design. H14's probe expects four tests;
on the fixed tree five ran under its mutant, so it exits 2 there (a probe defect, kept as it ran).

| ID | Script | Claim (at 9c9c127) | On 9c9c127: exit, outcome | On 4c24dda: exit, last line |
|---|---|---|---|---|
| H1 | ce_h1_place_asked.py | an address answering where to deliver is found | 1, REPRODUCED: 5 of 5 delivery-address asks not read | 0, NOT REPRODUCED: every ask was read and the dialogue dropped |
| H2 | ce_h2_own_place.py | the customer's own address after an own-place cue is found | 1, REPRODUCED: 10 of 10 forms not found | 0, NOT REPRODUCED |
| H3 | ce_h3_phone_asked.py | a number answering a phone ask is a phone | 1, REPRODUCED: 4 of 4 asks | 0, NOT REPRODUCED |
| H4 | ce_h4_your_place.py | the agent giving the address back is found | 1, REPRODUCED: 7 of 7 read-back forms | 0, NOT REPRODUCED |
| H5 | ce_h5_previous_turn.py | the answer is read with its ask | 1, REPRODUCED: 6 of 6 answers kept | 0, NOT REPRODUCED |
| H6 | ce_h6_family_copy.py | personal data in any kept turn is left out | 1, REPRODUCED: the numbered copy is kept | 0, NOT REPRODUCED |
| H7 | ce_h7_stock_pair.py | the holdout rule fails only for more than 100 near-copies | 1, REPRODUCED: two near-copies (80%) not joined; at seed 1 one is held out, the other trains in 60-40 | 1, REPRODUCED, the same line (family of 2, 330 background records, seed 1) |
| H8 | ce_h8_arm_records_only.py | an arm's model learned from that arm's records only | 1, REPRODUCED: DATA_NOTICE's "that arm's records only" | 0, NOT REPRODUCED |
| H9 | ce_h9_dotted_phone.py | a 7-digit number after a cue or an ask is a phone | 1, REPRODUCED: the dotted 7-digit form gives no kind | 0, NOT REPRODUCED |
| H10 | ce_h10_street_forms.py | a street is a number, one to three words and a type | 1, REPRODUCED: 8 of 8 street forms not found | 1, REPRODUCED: 1 of 8 not found (the form with no street type) |
| H11 | ce_h11_split_siblings.py | each arm validates on its own split, duplicate-safe | 1, REPRODUCED: with variant 4, copies #1..#6 split between train and validation | 1, REPRODUCED, the same line |
| H12 (committed) | ce_h12_scan_committed.py | a scan of both arms found 0 (HANDOFF.md) | 3, UNVERIFIED: no committed scan reproduces the 0 | 3, UNVERIFIED, the same line |
| H12 (scan) | ce_h12_scan.py, given `$S/tmp/rebuild-vxO1qg/arms` | as H12, measured on a rebuilt pair of arms | not run on real arms at the head (queued; it ran only on a made-up folder, with no exit recorded) | 0: 80-20 holdout 2,189, arm dialogues 4,272, over half 0 by either measure; 60-40 arm dialogues 8,601, 0 and 0 |
| H13 | ce_h13_fd_writes.py | the stand-in covers text writes under its root | 1, REPRODUCED: the mkstemp/fdopen mutant passes the LF test | 0, NOT REPRODUCED |
| H14 | ce_h14_reproduce_exclusions.py (torch, ulimit -t 150) | ReproduceTests run the pipeline as the verifier does | 1, REPRODUCED: all 4 ReproduceTests pass without excluded.json | 2, PROBE DEFECT: the probe expects 4 tests; under the mutant it ran 5, with 1 failure (14 build calls lost their excluded.json) |
| H15 | ce_h15_line_break.py | each turn is read as it trains | 1, REPRODUCED: the turn is kept | 0, NOT REPRODUCED |

`results-9c9c127.tsv` and `results-4c24dda.tsv`: the same outcomes as tables (4c24dda's: id, exit, last line, what was
left in the temporary directory). The kept scripts of the earlier runs (2026-12-24-d7ba0a9, 2026-12-27-4fe9b44) gave on
4c24dda, row for row, what they gave on 9c9c127 and on e515134.
