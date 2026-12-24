# Break-test counterexamples: Aidal PR #31

Found on head `d7ba0a9f2f1e093dd27476e63034fc5fb99d7d22` (2026-12-24). Each script takes the model folder of the
tree to test: `python3 -I <script> <tree>/model`, run from an empty temporary directory. Exit 1 and "REPRODUCED"
mean the defect is there; exit 0 and "NOT REPRODUCED" mean it is not. CE-H8 needs torch and sentencepiece.

| ID | Script | Hypothesis | On d7ba0a9 | Expected on a fixed head |
|---|---|---|---|---|
| CE-H1 | ce_h1_config_in_pipeline.py | config-fence and multi-line server_name rules dead in oasst2_pairs (clean()ed text) | REPRODUCED | NOT REPRODUCED |
| CE-H2-H4 | ce_h2_h3_h4_filter_misses.py | phones with extension / Unicode dashes / underscores; backtick apostrophe and stray fence; IDN domains and emails | REPRODUCED (11 missed) | NOT REPRODUCED |
| CE-H5 | ce_h5_pinned_book_404.py | a pinned book whose copy is gone and the mirror 404s is replaced silently (also on base 0e03367) | REPRODUCED | NOT REPRODUCED |
| CE-H6 | ce_h6_arms_depend_on_mix_list.py | sample_arms docstring: same arms "whatever the other mixes are" | REPRODUCED | NOT REPRODUCED |
| CE-H7 | ce_h7_common_runs.py | DATA_NOTICE states the near-duplicate rule without the stock-phrase exception | REPRODUCED | NOT REPRODUCED |
| CE-H8 | ce_h8_corpus_swapped_after_gate.py | corpus replaced between the gate's hash and prepare() is trained on | REPRODUCED | NOT REPRODUCED |
| CE-H9 | ce_h9_token_cap_edit.py | an edited token_cap passes; no hash covers it | REPRODUCED | REPRODUCED until the owner decides (open) |
| CE-H10 | ce_h10_model_size.py | docs say any other configuration is refused; model size is not bound | REPRODUCED | NOT REPRODUCED |
