# A Hebrew (he-IL) intent router for Aidal: design

Design only, 27 December 2026, for the owner's request "MASSIVE he-IL intent router design" (item 3). No router,
classifier or embedding index was built or trained, and no embedding of MASSIVE's utterances was run. The measured
figures come from three named runs: the tokenizer measurement ([HEBREW_FERTILITY.md](HEBREW_FERTILITY.md)), a
zero-training keyword baseline on MASSIVE he-IL's dev split (`hebrew_router_baseline.py`, below), and the embedding
bake-off of 20 December ([`../general/BAKEOFF.md`](../general/BAKEOFF.md), not re-run). Everything else is proposal,
and each proposed number is marked as one for the owner to set.

## 1. What the router does

A Hebrew request comes in as text. The router returns one intent from a fixed list, with a score, or **abstains**.
Each intent leads to one fixed action: a deterministic tool (`tools.py`'s `calculate` for `qa_maths`; calendar,
e-mail or list tools that do not exist yet), a fixed Hebrew reply checked by a native speaker, a hand-over to a
person, or "not offered in Hebrew yet". An abstention gets the fall-back: ask the person to rephrase, or hand over.

It does not:

- write Hebrew text: every Hebrew word the user sees is a fixed, reviewed template;
- fill slots (dates, names, amounts). MASSIVE has slot annotations (`annot_utt`) for a later slot step; until then an
  action that needs a slot asks for it in a template, or hands over;
- answer questions or decide anything on its own: an action that changes something (`automation-agent` below) is
  shown to the user and done only after they confirm;
- replace Aidal's principles: a request the rules would refuse is never routed to an action because it resembles one.

Which language a request is in is decided before the router, by its letters: if at least half the letters are Hebrew
(U+05D0 to U+05EA), it is Hebrew. That rule is a proposal and has not been measured.

## 2. Where it sits

Proposal: **in place of the model for Hebrew, in front of the tools, until the Hebrew phase.** The 12.6M model should
not read Hebrew now. It was trained on English only (POLICY.md), and an English-trained tokenizer cannot hold Hebrew:
the tokenizer v9 counts with spells MASSIVE he-IL test at 7.015 tokens per word, 53.0% of them byte fallback, and leaves
83 of business benchmark v1's 156 Hebrew items with prompt and reference answer over the 256-token context
([HEBREW_FERTILITY.md](HEBREW_FERTILITY.md); the trained checkpoints' own tokenizer was not measured). So a Hebrew
request goes to the router, and the router's answer goes to a tool, a template or a person, never to the model.
English requests are not changed.

After the Hebrew phase the model can join as option D below, judged on the same splits; the router stays in front of
the tools either way, as the part that is measured and can abstain.

## 3. Labels: MASSIVE's intents mapped to Aidal's products

MASSIVE 1.1 he-IL has 60 intents in 18 scenarios: 11,514 train, 2,033 dev and 2,974 test utterances. Two intents are
missing from one split each: `audio_volume_other` has no dev utterance and `cooking_query` no test utterance
([`hebrew/labels.json`](hebrew/labels.json), from `hebrew_router_baseline.py --labels`). The intents are the starting
label set; [`hebrew/product_map.json`](hebrew/product_map.json) proposes which product acts on each:

- **customer-service** (a business's customer talking to it): `general_greet`, `social_post` (it includes users
  posting complaints about a company, 5 of the 8 `social` train utterances read for the keyword rules: the nearest
  MASSIVE has to a complaint, seen from the other side), `takeaway_order`, `takeaway_query` (for example delivery
  options and order status).
- **business-assistant** (answers for the owner or staff): `alarm_query`, `calendar_query`, `datetime_convert`,
  `datetime_query`, `email_query`, `email_querycontact`, `lists_query`, `qa_currency`, `qa_maths`, `qa_stock`,
  `transport_query`, `transport_traffic`.
- **automation-agent** (does something, after confirmation): `alarm_remove`, `alarm_set`, `calendar_remove`,
  `calendar_set`, `email_addcontact`, `email_sendemail`, `lists_createoradd`, `lists_remove`, `transport_taxi`,
  `transport_ticket`.
- **out-of-scope** (a consumer voice-assistant request no product serves): the other 34, every intent of `audio`,
  `cooking`, `iot`, `music`, `news`, `play`, `recommendation` and `weather`, `general_joke`, `general_quirky`,
  `qa_definition`, `qa_factoid` and `social_query`.

| Product | Intents | Train | Dev | Test |
| --- | ---: | ---: | ---: | ---: |
| customer-service | 4 | 565 | 96 | 139 |
| business-assistant | 12 | 2,557 | 460 | 615 |
| automation-agent | 10 | 2,358 | 405 | 613 |
| out-of-scope | 34 | 6,034 | 1,072 | 1,607 |

So 47% of the dev utterances and 46% of the test utterances are in scope for a product, and customer service, the
first product, has 96 dev utterances in 4 intents, all of them asked of a personal assistant, not of the business
(section 6).

## 4. Options that fit a 12.6M model, 256 context and no GPU

### A. Rules and keywords

What it needs: keyword lists per intent written by a Hebrew speaker, Hebrew prefix handling (ו ה ב ל מ ש כ attach to
the word), both genders of each imperative (תדליק / תדליקי), a tie rule, and an abstain rule (no match or a tie).
Nothing to download, no training, microseconds per request, and every decision can be explained.

**Measured** (zero training): [`hebrew/keyword_rules.json`](hebrew/keyword_rules.json) holds keywords for the 18
scenarios (not the 60 intents), written by Claude from its own Hebrew and 8 train utterances per scenario, and
committed (ee4ccfc) before the dev result (3814488). The 8 were drawn outside the repository: no committed code draws
the "seed 1" sample the rules file names, and their ids are not recorded. The most matching keywords win; a tie or no
match abstains. Keywords match by code point, with no folding: two keywords (one of `iot`'s, one of `music`'s) hold an
apostrophe written as U+0027, which does not match a geresh written as U+05F3 or U+2019. Folding those forms (and
U+2018, U+0060, U+00B4, U+02BC) to U+0027 would match 2 more train utterances (both `iot`) and no more dev utterances,
and would change no dev route (counted for the break test of 58ca942). The result's `rules_sha256` names the rules
file, not the scorer: that is `hebrew_router_baseline.py`'s `PREFIXES`, `stems`, `matches`, `route` and `evaluate` as
committed in ee4ccfc, unchanged since. On he-IL dev
([`hebrew/keyword_baseline_dev.json`](hebrew/keyword_baseline_dev.json); how it was made is in section 5):

| Measure, 2,033 dev utterances, 18 scenarios | Value |
| --- | ---: |
| answered (not abstained) | 1,362 (67.0%) |
| correct when answering | 1,251 (91.9%) |
| accuracy, abstentions counted wrong | 61.5% |
| scenario macro-F1 | 0.701 |
| majority floor: always `calendar` (scenario) / always `calendar_set` (intent) | 13.8% / 6.4% |

Where it fails: `general` (recall 0.098) and `music` (recall 0.089: 27 of its 56 dev utterances went to `play`, the
largest confusion), then `qa` (0.416), `recommendation` (0.449) and `datetime` (0.466). Where it is strong: `iot`
(precision 0.990, recall 0.831), `lists` (0.959, 0.830), `email` (0.976, 0.771), `weather` (0.935, 0.802).

Risks: the rules were not written or checked by a native speaker; they only name scenarios, and splitting them into
60 intents (set against remove against query) is where keywords get hard; negation ("אל תמחק") and questions about an
action read as the action; every new phrasing needs a new rule. Use: a first stage for a few high-precision business
intents and a guard in front of actions, not the whole router.

### B. Nearest neighbour or centroid over a frozen multilingual embedder

What it needs: embed MASSIVE he-IL's train utterances once with a frozen embedder; at request time embed the request
and take the intent of the nearest train utterances (k-nearest-neighbour vote) or the nearest intent centroid (the mean
of its train vectors). Abstain when the best cosine, or the margin between the two best intents, is below a threshold
chosen on dev. No gradient training, but it does use train's labels, so it is evaluated like a trained classifier.

What the bake-off measured (20 December 2026, int8 ONNX on CPU, 17 Hebrew questions retrieving English library
passages, which is cross-lingual retrieval, not intent classification):

| Embedder | Size (int8) | Licence | HE R@1 | HE R@3 | HE R@5 | Query time | Abstain threshold chosen there |
| --- | ---: | --- | ---: | ---: | ---: | ---: | --- |
| multilingual-e5-small | 118 MB | MIT | 0.47 | 0.59 | 0.65 | ~26 ms | 0.82 (phone candidate) |
| BGE-M3 | 569 MB | MIT | 0.65 | 0.77 | 0.77 | ~77 ms | 0.52 (desktop) |

There, e5-small scored known gaps 0.72 to 0.83 against a covered 10th percentile of 0.80, and BGE-M3 scored gaps
0.40 to 0.51 against 0.54: BGE-M3 separated what it knew from what it did not far better. These figures show both
embedders read Hebrew; they do not predict intent accuracy, and their thresholds do not carry over: here the support
set is Hebrew, so the task is Hebrew to Hebrew, and the threshold must be chosen again on MASSIVE dev.

Storage, computed, not measured: 11,514 vectors of 384 floats (e5-small) are 17.7 MB in float32; of 1,024 floats
(BGE-M3), 47.2 MB; 60 centroids are under 0.3 MB either way. The bake-off embedded 2,039 library passages with e5-small
in 383 s on its CPU; MASSIVE's utterances are much shorter, but the time to embed them has not been measured.

Risks: the embedder is 118 MB or 569 MB beside a 12.6M model; nearest neighbours copy MASSIVE's voice-assistant
phrasing; an utterance that resembles an action but negates it can land next to the action; centroids blur intents
that share words (`calendar_set` and `calendar_remove`). Before it ships, check the ONNX copy's card and licence
(BAKEOFF.md says the same).

### C. A small classifier head

What it needs: a linear layer or a small MLP trained on frozen embeddings from B (384 by 60 is 23,040 weights for
e5-small), or a linear model on character n-grams with no embedder at all. Seconds of CPU. It is **training**, so it
waits for the owner's word as every training run does (POLICY.md); nothing here starts it.

Risks: it learns MASSIVE's phrasing; its probabilities need checking on dev before an abstain threshold means
anything; and tuning on dev and reporting on dev is the easy leak (section 5).

### D. The Aidal model itself, after the Hebrew phase

What it needs: a Hebrew tokenizer (on MASSIVE, 8,000 pieces trained on text that is 25% he-IL utterances spell
he-IL test at 1.349 tokens per word against 7.015 now, and cost English 4.2% more tokens; HEBREW_FERTILITY.md),
Hebrew pretraining data whose source POLICY.md leaves open, a v9-style run the owner approves, then a fine-tuned
label output or head.
Context is not the limit: under that candidate tokenizer the longest he-IL test utterance is 116 tokens and the 95th
percentile 15.

Risks: 12.6M parameters is small for 60 labels plus slots; until it is measured on these splits it is not an option
for production. A 12.6M model asked to classify with no fine-tuning is not expected to work (inferred, not tested).

### Reference: what MASSIVE's authors measured

For he-IL test, MASSIVE's paper (FitzGerald et al., arXiv:2204.08582v2, Table 8) reports intent accuracy of 84.6% ±
1.3 (mT5 text-to-text, 580M parameters), 86.2% ± 1.2 (mT5 encoder, 258M) and 85.9% ± 1.3 (XLM-R, 270M) for models
fine-tuned on MASSIVE's training data, and 64.7%, 64.0% and 73.2% for the same models trained on en-US only. These are
models 20 to 46 times Aidal's size: a reference point for a CPU router, not a target.

## 5. Evaluation

**Splits.** MASSIVE's official he-IL splits, unchanged, with the file hashes `hebrew_fertility.py` checks.

- train (11,514): everything the router is built from: keywords, the nearest-neighbour support set, centroids, a head.
- dev (2,033): every choice: k, centroid or vote, thresholds, keyword edits, the product map.
- test (2,974): once per frozen candidate, with the commit that froze it in the report. A candidate changed after a
  test run gets a new commit and a new test run, and the old figure stays in the record. `hebrew_router_baseline.py`
  refuses `--split test`, and its loader, `load_rows`, keeps no test utterance text: it hashes the whole of
  `he-IL.jsonl` and parses every line to read its split, and drops a test line's text there. Before Codex's review of
  #35 its runs loaded every split's text, test included, and scored only the split asked for: the dev baseline in
  section 4 was made by `main()` as committed in ee4ccfc and 3814488, which read MASSIVE through
  `hebrew_fertility.load_massive`; that loader keeps every split's text, test included, in memory. At 58ca942 the dev
  baseline was made again through `load_rows` and came out byte for byte the same, so dev has been scored at least
  twice, not once. The rules file's own description, frozen with it, still says "the one run on the dev split" and
  "the test split is not read"; it is left as it is, since a change would change its hash. The fertility measurement
  reads the test split on purpose, through `hebrew_fertility.load_massive`, which the router does not use.

**Measures.** All on the 60 intents, with abstentions counted wrong unless stated:

- intent accuracy (the paper's measure, so it compares with section 4's reference);
- intent macro-F1 over the intents present in the split's gold labels (59 on dev, 59 on test): precision and recall
  per intent, F1 = 0 for a gold intent never predicted correctly, the unweighted mean. A prediction of an intent that
  is absent from the split is a miss for the utterance's own intent, and the absent intent is left out of the mean
  (as scikit-learn's `f1_score` does with `average="macro"` and `labels=` the gold intents);
- answered share (coverage) and accuracy when answering, at the chosen threshold, and the whole coverage against
  accuracy curve on dev;
- the same, by product: whether the request reached the right action, and whether an out-of-scope request triggered
  any action;
- scenario accuracy and macro-F1, to compare with the keyword baseline above.

Small intents are reported as counts, not only rates (dev has 2 `general_greet`, 2 `music_dislikeness` and 5
`iot_hue_lighton` utterances).

**Confusion analysis.** A 60 by 60 confusion matrix on dev; the 20 most frequent confused pairs, split into
within-scenario (set, remove and query of one thing: the costly ones, since they are different actions) and
across-scenario. Pairs to look at first: `music_*` against `play_music` (the keyword baseline's largest confusion),
`calendar_set` against `alarm_set`, `email_query` against `email_querycontact`, the lights intents against each other,
`transport_query` against `transport_ticket`, `recommendation_locations` against `takeaway_query`, `qa_factoid`
against `general_quirky`. For each pair, read 10 dev examples to tell label noise from router error.

**Abstain and fall-back rule.** The score is the best cosine (B), the best class probability (C) or the winning
keyword count (A); the margin is the gap to the second-best intent. The router abstains when the score is below τ or
the margin below μ. τ and μ are chosen on dev only: the pair with the largest in-scope coverage whose dev accuracy when
answering is at least the target plus one point (dev flatters what was tuned on it); then frozen and run on test once.
An abstention gets the fall-back reply (rephrase, or a person); it never falls to the English model.

There is no out-of-domain set in MASSIVE, so the rule is also tested by leaving whole scenarios out: remove one or
two scenarios from the support set, and measure on their dev utterances how many abstain rather than land on an
action. Business benchmark v1's Hebrew items must not be used for this or for anything else in the router: they are
benchmark text (`test_datasets.py`).

**What counts as a pass** (proposed; the owner sets the numbers). On test, at the thresholds frozen on dev:

1. accuracy when answering at least 95% on in-scope intents, and at least 98% on `automation-agent` intents, which
   act (each still asks for confirmation);
2. at most 2% of out-of-scope utterances trigger an in-scope action;
3. at least 70% of in-scope utterances answered with the right intent;
4. better than the keyword baseline on scenario accuracy, both on dev;
5. intent accuracy and macro-F1 reported beside the paper's 84.6% to 86.2%, as context, not as a bar.

A candidate that meets 1 and 2 but not 3 is safe but not yet useful; one that fails 1 or 2 does not ship.

## 6. MASSIVE's limits for this use, and adding business intents

MASSIVE localizes SLURP, a home voice-assistant collection: alarms, music, weather, lights, radio, trivia. Its he-IL
text is lower case with no digits and almost no punctuation (HEBREW_FERTILITY.md), short (5.7 words a line in train),
one turn, and localized from English, so it is closer to English in content than native Hebrew requests may be.
Little of it is business: 4 of its 60 intents are customer-service-like, and all of them are asked of a personal
assistant, not of the business. It has no refund, return, order status (except a takeaway's), opening hours, booking with a business, price
quote, invoice, VAT, payment, complaint received, or "let me talk to a person".

Business intents come later, and must not mix train and test:

1. Write the intents first (for example `order_status`, `refund_request`, `opening_hours`, `book_appointment`,
   `cancel_appointment`, `price_quote`, `invoice_request`, `talk_to_person`, `complaint`), each with its action and
   product, and add them to `product_map.json`.
2. Hebrew utterances written by people, recorded with author and licence (POLICY.md: no model-written or
   machine-translated text in training, and a support set or a head's data is training data). Not business benchmark
   v1's items.
3. Split by group before anything is built: an utterance and every paraphrase or variant of it, and every utterance
   by one author for one intent, go to one split (`corpus_split.py` binds groups to a partition the same way). Freeze
   the business test split first, by hash, as the benchmarks are frozen.
4. Check the support and training utterances against the test split for exact and near copies before each test run
   (the benchmark-overlap check `check_v9_overlap.py` and the fingerprint work of PR #32 do this for the model's
   corpus; a router needs the same).
5. Keep MASSIVE's official splits as they are. Report MASSIVE and the business set apart, then together.

## 7. Licence and attribution

MASSIVE is CC BY 4.0, which allows commercial use with attribution; the source record with file hashes is in
[HEBREW_FERTILITY.md](HEBREW_FERTILITY.md#source-record-massive-11). This task used it for measurement only. If its
utterances, or vectors or centroids made from them, ever ship as a router's support set or train a head, they are
material adapted from MASSIVE (inferred; not legal advice), and this notice goes into `DATA_NOTICE.md` and
`DATA_MANIFEST.md`, with an entry in `datasets.lock.json` for the owner's approval, in the form those files use:

> ## MASSIVE 1.1 (`massive-1.1`)
>
> - Source: MASSIVE 1.1, https://github.com/alexa/massive, archive
>   https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz (sha256
>   `4cba5faa11c71437928e17cb1b9b3d8b8e727e7ea363a3a9a8045e19c0491577`), file `1.1/data/he-IL.jsonl` (sha256
>   `21190f24f5f067f11a33fc23d5cd524ae5df6443255252365fb19e74e4a00e13`).
> - Credit: MASSIVE by Jack FitzGerald, Christopher Hench, Charith Peris, Scott Mackie, Kay Rottmann, Ana Sanchez,
>   Aaron Nash, Liam Urbach, Vishesh Kakarala, Richa Singh, Swetha Ranganath, Laurie Crist, Misha Britan, Wouter
>   Leeuwis, Gokhan Tur and Prem Natarajan. Copyright Amazon.com Inc. or its affiliates. CC BY 4.0.
> - Licence: Creative Commons Attribution 4.0 International, https://creativecommons.org/licenses/by/4.0/ (the
>   archive's `LICENSE`).
> - Notice (the archive's `NOTICE.md`): MASSIVE was created by translating and localizing the English text data from
>   SLURP into 50 languages, and includes some of SLURP's text. SLURP is licensed under CC BY 4.0:
>   https://github.com/pswietojanski/slurp/blob/master/LICENSE.txt.
> - Papers: FitzGerald et al., "MASSIVE: A 1M-Example Multilingual Natural Language Understanding Dataset with 51
>   Typologically-Diverse Languages", arXiv:2204.08582, 2022. Bastianelli, Vanzo, Swietojanski and Rieser, "SLURP: A
>   Spoken Language Understanding Resource Package", EMNLP 2020.
> - Changes made: only the he-IL utterances, their split and their intent labels are used; [what the router keeps of
>   them: utterances, vectors or centroids, and which embedder made them].

## 8. Next steps, each needing the owner

1. Settle the product map (section 3) and the pass numbers (section 5).
2. Allow option B's measurement: embed MASSIVE he-IL train and dev with e5-small, and BGE-M3 if time allows, on CPU,
   with nothing trained and nothing spent; choose k and the thresholds on dev; one test run per frozen candidate.
3. A native speaker reviews and extends the keyword rules, split into intents, for the business intents that act.
4. Decide whether a classifier head (C) may be trained, if B misses the bar.
5. Write the business intents and their Hebrew utterances (section 6) before customer service in Hebrew is offered.
