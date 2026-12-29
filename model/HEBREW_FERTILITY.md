# Hebrew tokenizer fertility on MASSIVE he-IL

Measured 27 December 2026 for the owner's request "Hebrew tokenizer fertility measurement" (item 3; the router
design is [HEBREW_ROUTER.md](HEBREW_ROUTER.md)). Nothing here trains a language model: `hebrew_fertility.py` trains
SentencePiece tokenizers to count with, and none of them is used for training (POLICY.md: English first, Hebrew later).
Results: [`hebrew/fertility.json`](hebrew/fertility.json); the commands are under "Reproduce".

## Results in short

On MASSIVE 1.1's he-IL test split (2,974 utterances), with the same utterances in en-US for comparison:

- **The tokenizer v9 counts with** (6,000 pieces, trained on the English v9 corpus) spells Hebrew at **7.015 tokens
  per word** and 0.711 characters per token, and **53.0% of all the pieces it spells he-IL test with are byte
  fallback**. The same utterances in English take 1.334 tokens per word, so Hebrew needs **4.34 times the tokens** of
  English.
- **Every `mix` candidate**, in which the target for he-IL's train split is 10%, 25% or 50% of the training
  characters (measured: 10.0%, 25.0% and 49.7%, the `hebrew_share` in `fertility.json`; break test of b087881, T5), has all 27
  Hebrew letters as pieces and spells he-IL test at **1.16 to 1.62 tokens per word**, with at most 0.05% byte fallback on
  any split (the largest, `mix-he50-v16000` on dev, is 6 byte pieces in 13,290 tokens, 0.045%, counted for the break
  test of 204506d; the dev table prints it as 0.1%: fertility.json keeps the share to four places, 0.0005, and the
  table prints one). 8,000 pieces with 25% Hebrew: 1.349 tokens per word.
- **What Hebrew costs English**, against an English-only tokenizer of the same size trained on the same English text:
  +0.9% to +2.1% more English tokens at 10% Hebrew, +1.8% to +4.7% at 25%, +2.9% to +8.0% at the 50% target (break
  test of b087881, T5). At 25% and 50% the cost falls as the vocabulary grows (at 10% it is uneven). 8,000 pieces with
  25% Hebrew: +4.2%.
- **Appending he-IL train to the whole v9 corpus** (0.2% of the characters) is not enough: with `character_coverage`
  0.9995 three final letters, ך ף ץ, stay out of the vocabulary, and Hebrew costs 3.561 tokens per word with 1.8% byte
  fallback. A Hebrew-phase tokenizer should keep every Hebrew letter whatever its share (for example with
  SentencePiece's `required_chars`; not tried here).
- **These figures bound corpus fertility; they do not predict it.** MASSIVE is short, lower-case voice-assistant
  commands with no digits and almost no punctuation, and the candidates learned their Hebrew pieces from the same
  domain (the train split) that the test split comes from. On the 156 Hebrew prompts of business benchmark v1, which
  are out of that domain, the same candidates leave 4.8% to 6.1% of all the pieces they spell those prompts with as
  byte fallback, the pieces of the English `User: … Aidal:` template included (see "Out of domain" below).

Not measured: **the tokenizer of the trained checkpoints (v7-C, v8-A, v8-B).** It is on the owner's Modal volumes,
which this session cannot reach. The superseded research note's stand-in for it (about 10 Hebrew tokens per word, 88%
byte fallback, on other text) is not a measurement of that tokenizer either.

## What was measured

**MASSIVE 1.1** (Amazon, CC BY 4.0; source record and attribution at the end). he-IL and en-US each have 16,521
utterances, 11,514 train, 2,033 dev and 2,974 test, parallel by `id`: the loader refuses the files unless every id has
the same split and intent in both locales, and unless each file has its recorded sha256.

**Counting** (as in `fertility.json`, field `counting`):

- tokens: `len(sp.encode(utt))`, no BOS or EOS, SentencePiece's dummy prefix included;
- words: `len(utt.split())`, runs of non-whitespace, as `build_v9_english.py` counts words. A run with no Hebrew
  letter counts as a word too: in he-IL, 215 of train's 65,528 runs, 26 of dev's 11,485 and 42 of test's 16,726
  (counted for the break test of 58ca942);
- characters: `len(utt)`, spaces included;
- byte fallback and unknown shares: pieces for which `sp.is_byte` or `sp.is_unknown` is true, over all pieces, as
  `tokenizer_report.py` counts them. Unknown is 0.0% everywhere, since every tokenizer here has byte fallback;
- "HE/EN tokens (same ids)": he-IL tokens over en-US tokens for the same utterances.

Hebrew writes the prefixes ו ה ב ל מ ש כ and some pronouns as part of the word, so a Hebrew word is a longer unit
than an English one (he-IL test has 16,726 words where en-US has 20,287) and tokens per word do not compare directly
across the languages; the same-ids ratio does.

**Tokenizers:**

1. `v9-count`: the tokenizer `build_v9_english.py tokens` trains "for counting only" (sentencepiece 0.2.1, BPE, 6,000
   pieces, `character_coverage` 0.9995, byte fallback, every line in file order, no shuffling). Rebuilt here from the
   rebuilt v9 corpus `corpus.records.jsonl` (sha256 `09870204238a5554a14a826ac6c50ccd79780c0567dde3415d4eec953c628caf`,
   56,993 records) in 113 seconds. Its vocabulary sha256 is
   `5f1e070e5c032cae894b9a18138bd69b84be327dda09fa5aa431d79a035b989a`, and it counts the corpus at 41,988,681 tokens.
   Those three values are the ones recorded in `model/v9-english/counts.json` at commit ff27851 (branch
   `v9c-approvals`), not in this tree's `counts.json`, which records another build: corpus
   `babbc28632e821085332d0bf7f261b5170436a204610407a61944968f550e265` (59,359 records), vocabulary
   `5363f3fab5e74fc287ff406dcbdc3fe556edcbaf782c9d28a4214d29e70cb3c3`, 42,933,769 tokens. That tokenizer was not
   measured. `v9-count` is not v9-C's own tokenizer either, which does not exist yet.
2. Candidates (`hebrew_fertility.py candidates`), each trained with exactly `tokens()`'s settings (a test trains both
   on the same text and compares the vocabulary hashes), vocabulary 6,000, 8,000, 12,000 or 16,000:
   - `mix-heS-vN`: English records of the v9 corpus plus every he-IL train utterance once (326,685 characters,
     spaces included, of which 271,470 are in the Hebrew Unicode block, counted for the break test of 204506d); the
     target for the he-IL utterances is S% of the training characters, and the shares measured are 10.0%, 25.0% and
     49.7% (`hebrew_share` in `fertility.json`; break test of b087881, T5). The English is the corpus's records in sha256-of-id order, as many as reach the
     share: 1,058 records (2,941,680 characters) at 10%, 366 (980,841) at 25%, 115 (330,389) at 50%; each smaller
     sample is the start of the larger.
   - `en-only-heS-vN`: the same English records without the Hebrew, as the control for what Hebrew costs English.
   - `v9-plus-he-train-v6000`: the whole v9 corpus (56,993 records) plus he-IL train, 0.2% Hebrew.
   Training the 25 candidates took 98 and 101 seconds in two runs, and both runs gave the same 25 vocabulary hashes.

The v9 corpus is not free of Hebrew: it holds 42,231 characters of the Hebrew Unicode block (letters, points and
marks), 0.03% of its characters (`hebrew_block_characters_in_english` in `fertility.json`), in 310 Project Gutenberg
records and 5 OASST2 records (counted with the command under "Reproduce"). That is why `v9-count` has 7 Hebrew letters
(א ב ה ו י ל ר) and some vowel points as pieces and spells only part of Hebrew in bytes, and why some English-only
controls have 7 or 14 letters. On he-IL test, 53.0% of `v9-count`'s pieces are byte pieces, and 44.8% of the 69,397
Hebrew letters are spelled in bytes (are not pieces; counted for the break test of 58ca942); the `en-only-he10`
controls, which have no letter as a piece, spell 100% of the letters in bytes, and 89.2% of their pieces are byte
pieces.

## he-IL and en-US test split

Made by `python3 model/hebrew_fertility.py table model/hebrew/fertility.json`, as are the table under "What Hebrew
costs English" and the dev and train tables under "All splits". The business benchmark table under "Out of
domain" comes from `hebrew/business_benchmark_tokens.json`, which `table` does not read.

| Tokenizer | Pieces | he-IL utterances' share of training characters | Hebrew letters as pieces | HE tokens/word | HE chars/token | HE byte fallback | EN tokens/word | EN chars/token | HE/EN tokens (same ids) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v9-count | 6,000 |  | 7/27 | 7.015 | 0.711 | 53.0% | 1.334 | 3.799 | 4.337 |
| mix-he10-v6000 | 6,000 | 10.0% | 27/27 | 1.615 | 3.089 | 0.0% | 1.377 | 3.679 | 0.967 |
| en-only-he10-v6000 | 6,000 | 0.0% | 0/27 | 9.306 | 0.536 | 89.2% | 1.349 | 3.756 | 5.688 |
| mix-he10-v8000 | 8,000 | 10.0% | 27/27 | 1.506 | 3.311 | 0.0% | 1.33 | 3.81 | 0.934 |
| en-only-he10-v8000 | 8,000 | 0.0% | 0/27 | 9.305 | 0.536 | 89.2% | 1.311 | 3.866 | 5.854 |
| mix-he10-v12000 | 12,000 | 10.0% | 27/27 | 1.386 | 3.599 | 0.0% | 1.265 | 4.006 | 0.903 |
| en-only-he10-v12000 | 12,000 | 0.0% | 0/27 | 9.305 | 0.536 | 89.2% | 1.254 | 4.042 | 6.12 |
| mix-he10-v16000 | 16,000 | 10.0% | 27/27 | 1.315 | 3.793 | 0.0% | 1.232 | 4.111 | 0.88 |
| en-only-he10-v16000 | 16,000 | 0.0% | 0/27 | 9.305 | 0.536 | 89.2% | 1.212 | 4.179 | 6.327 |
| mix-he25-v6000 | 6,000 | 25.0% | 27/27 | 1.425 | 3.499 | 0.0% | 1.42 | 3.569 | 0.828 |
| en-only-he25-v6000 | 6,000 | 0.0% | 7/27 | 6.836 | 0.73 | 55.1% | 1.356 | 3.738 | 4.158 |
| mix-he25-v8000 | 8,000 | 25.0% | 27/27 | 1.349 | 3.698 | 0.0% | 1.358 | 3.73 | 0.819 |
| en-only-he25-v8000 | 8,000 | 0.0% | 7/27 | 6.766 | 0.737 | 55.7% | 1.303 | 3.888 | 4.281 |
| mix-he25-v12000 | 12,000 | 25.0% | 27/27 | 1.268 | 3.933 | 0.0% | 1.286 | 3.941 | 0.813 |
| en-only-he25-v12000 | 12,000 | 0.0% | 7/27 | 6.553 | 0.761 | 57.5% | 1.261 | 4.017 | 4.284 |
| mix-he25-v16000 | 16,000 | 25.0% | 27/27 | 1.217 | 4.099 | 0.0% | 1.254 | 4.041 | 0.8 |
| en-only-he25-v16000 | 16,000 | 0.0% | 7/27 | 6.549 | 0.762 | 57.5% | 1.231 | 4.115 | 4.385 |
| mix-he50-v6000 | 6,000 | 49.7% | 27/27 | 1.317 | 3.787 | 0.0% | 1.492 | 3.396 | 0.728 |
| en-only-he50-v6000 | 6,000 | 0.0% | 14/27 | 5.36 | 0.93 | 26.6% | 1.382 | 3.667 | 3.199 |
| mix-he50-v8000 | 8,000 | 49.7% | 27/27 | 1.256 | 3.972 | 0.0% | 1.429 | 3.545 | 0.724 |
| en-only-he50-v8000 | 8,000 | 0.0% | 14/27 | 5.136 | 0.971 | 27.8% | 1.344 | 3.77 | 3.151 |
| mix-he50-v12000 | 12,000 | 49.7% | 27/27 | 1.197 | 4.165 | 0.0% | 1.359 | 3.729 | 0.727 |
| en-only-he50-v12000 | 12,000 | 0.0% | 14/27 | 5.129 | 0.972 | 27.8% | 1.317 | 3.848 | 3.211 |
| mix-he50-v16000 | 16,000 | 49.7% | 27/27 | 1.162 | 4.292 | 0.0% | 1.319 | 3.84 | 0.726 |
| en-only-he50-v16000 | 16,000 | 0.0% | 14/27 | 5.074 | 0.983 | 28.1% | 1.282 | 3.952 | 3.263 |
| v9-plus-he-train-v6000 | 6,000 | 0.2% | 24/27 | 3.561 | 1.401 | 1.8% | 1.335 | 3.796 | 2.2 |

## What Hebrew costs English

en-US test tokens per word, each mix against the English-only tokenizer of the same size trained on the same English
records; the change is in English tokens.

| Pieces | Target he-IL share (the mix's name) | English only | With Hebrew | Change |
| ---: | ---: | ---: | ---: | ---: |
| 6,000 | 10% | 1.349 | 1.377 | +2.1% |
| 8,000 | 10% | 1.311 | 1.33 | +1.5% |
| 12,000 | 10% | 1.254 | 1.265 | +0.9% |
| 16,000 | 10% | 1.212 | 1.232 | +1.7% |
| 6,000 | 25% | 1.356 | 1.42 | +4.7% |
| 8,000 | 25% | 1.303 | 1.358 | +4.2% |
| 12,000 | 25% | 1.261 | 1.286 | +1.9% |
| 16,000 | 25% | 1.231 | 1.254 | +1.8% |
| 6,000 | 50% | 1.382 | 1.492 | +8.0% |
| 8,000 | 50% | 1.344 | 1.429 | +6.3% |
| 12,000 | 50% | 1.317 | 1.359 | +3.2% |
| 16,000 | 50% | 1.282 | 1.319 | +2.9% |

## Out of domain: business benchmark v1's Hebrew prompts

`tokenizer_report.py` already measures what a tokenizer costs on business benchmark v1
(`model/eval/aidal-business-eval-v1.jsonl`, 156 English and 156 Hebrew items: prompt tokens, byte fallback, and how
many prompt-plus-reference-answer pairs exceed the 256-token context). It does not fit MASSIVE as it is: it reads only
the benchmark's items, and a script that imports it reaches benchmark text, which `test_datasets.py` allows only on
the benchmark side. So `hebrew_fertility.py` counts byte fallback and unknown pieces the same way for MASSIVE, and
`tokenizer_report.py` was run unchanged on 15 of the tokenizers above as an out-of-domain check
([`hebrew/business_benchmark_tokens.json`](hebrew/business_benchmark_tokens.json)):

| Tokenizer | EN mean prompt tokens | HE mean prompt tokens | HE max prompt tokens | HE byte fallback | HE reference answers over 80 tokens | HE prompt + answer over 256 | EN prompt + answer over 256 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v9-count | 46.7 | 153.7 | 279 | 54.4% | 90/156 | 83/156 | 0/156 |
| en-only-he25-v8000 | 46.2 | 144.2 | 258 | 54.1% | 89/156 | 80/156 | 0/156 |
| mix-he10-v6000 | 48.5 | 57.5 | 113 | 4.8% | 0/156 | 0/156 | 0/156 |
| mix-he10-v8000 | 46.3 | 54.2 | 110 | 5.1% | 0/156 | 0/156 | 0/156 |
| mix-he10-v12000 | 44.6 | 51.5 | 106 | 5.4% | 0/156 | 0/156 | 0/156 |
| mix-he10-v16000 | 43.3 | 48.8 | 102 | 5.7% | 0/156 | 0/156 | 0/156 |
| mix-he25-v6000 | 49.3 | 52.5 | 108 | 5.3% | 0/156 | 0/156 | 0/156 |
| mix-he25-v8000 | 47.9 | 50.2 | 107 | 5.5% | 0/156 | 0/156 | 0/156 |
| mix-he25-v12000 | 45.8 | 47.2 | 98 | 5.8% | 0/156 | 0/156 | 0/156 |
| mix-he25-v16000 | 44.3 | 46.0 | 97 | 6.0% | 0/156 | 0/156 | 0/156 |
| mix-he50-v6000 | 52.3 | 49.8 | 107 | 5.5% | 0/156 | 0/156 | 0/156 |
| mix-he50-v8000 | 50.8 | 47.9 | 103 | 5.8% | 0/156 | 0/156 | 0/156 |
| mix-he50-v12000 | 47.8 | 46.1 | 100 | 6.0% | 0/156 | 0/156 | 0/156 |
| mix-he50-v16000 | 45.9 | 45.1 | 98 | 6.1% | 0/156 | 0/156 | 0/156 |
| v9-plus-he-train-v6000 | 46.7 | 86.8 | 165 | 4.8% | 37/156 | 0/156 | 0/156 |

With `v9-count`, 83 of the 156 Hebrew items do not fit prompt and reference answer in 256 tokens, and 90 reference
answers exceed generate.py's 80-token reply budget; with any `mix` candidate, none. The candidates' byte fallback on
these prompts is mostly two Hebrew punctuation marks MASSIVE does not use: for `mix-he25-v8000` the characters that
are not pieces are ״ (gershayim, 172 times), ־ (maqaf, 31), % (24) and + (1) (command under "Reproduce"). A
Hebrew-phase tokenizer needs Hebrew text with digits, ״, ׳, ־ and ₪, not only MASSIVE.

## Size

Aidal ties its input and output embeddings (`train.py`, `TinyLM`), so each piece costs 320 parameters: 1,920,000 at
6,000 pieces, 2,560,000 at 8,000, 3,840,000 at 12,000 and 5,120,000 at 16,000. The 12,575,680-parameter model would
become 13,215,680, 14,495,680 or 15,775,680. (Computed from the architecture, not measured.)

## All splits

The dev and train figures follow. For the candidates, he-IL train is in-sample: their Hebrew pieces were learned from
it. The gap between train and test is small (for example 1.307 against 1.349 tokens per word for `mix-he25-v8000`),
which says the test split is close to the train split's vocabulary, not that the figures hold for other Hebrew.

Dev split:

| Tokenizer | Pieces | he-IL utterances' share of training characters | Hebrew letters as pieces | HE tokens/word | HE chars/token | HE byte fallback | EN tokens/word | EN chars/token | HE/EN tokens (same ids) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v9-count | 6,000 |  | 7/27 | 7.002 | 0.712 | 52.8% | 1.334 | 3.797 | 4.317 |
| mix-he10-v6000 | 6,000 | 10.0% | 27/27 | 1.596 | 3.123 | 0.0% | 1.378 | 3.676 | 0.952 |
| en-only-he10-v6000 | 6,000 | 0.0% | 0/27 | 9.296 | 0.536 | 89.2% | 1.349 | 3.757 | 5.67 |
| mix-he10-v8000 | 8,000 | 10.0% | 27/27 | 1.492 | 3.338 | 0.0% | 1.328 | 3.814 | 0.924 |
| en-only-he10-v8000 | 8,000 | 0.0% | 0/27 | 9.296 | 0.536 | 89.2% | 1.31 | 3.866 | 5.835 |
| mix-he10-v12000 | 12,000 | 10.0% | 27/27 | 1.372 | 3.631 | 0.0% | 1.267 | 3.999 | 0.891 |
| en-only-he10-v12000 | 12,000 | 0.0% | 0/27 | 9.296 | 0.536 | 89.2% | 1.257 | 4.03 | 6.083 |
| mix-he10-v16000 | 16,000 | 10.0% | 27/27 | 1.296 | 3.845 | 0.0% | 1.233 | 4.108 | 0.864 |
| en-only-he10-v16000 | 16,000 | 0.0% | 0/27 | 9.295 | 0.536 | 89.2% | 1.214 | 4.174 | 6.301 |
| mix-he25-v6000 | 6,000 | 25.0% | 27/27 | 1.41 | 3.534 | 0.0% | 1.416 | 3.578 | 0.819 |
| en-only-he25-v6000 | 6,000 | 0.0% | 7/27 | 6.819 | 0.731 | 54.8% | 1.351 | 3.749 | 4.151 |
| mix-he25-v8000 | 8,000 | 25.0% | 27/27 | 1.33 | 3.745 | 0.0% | 1.352 | 3.748 | 0.81 |
| en-only-he25-v8000 | 8,000 | 0.0% | 7/27 | 6.753 | 0.738 | 55.4% | 1.302 | 3.892 | 4.267 |
| mix-he25-v12000 | 12,000 | 25.0% | 27/27 | 1.254 | 3.975 | 0.0% | 1.284 | 3.946 | 0.803 |
| en-only-he25-v12000 | 12,000 | 0.0% | 7/27 | 6.536 | 0.762 | 57.2% | 1.26 | 4.021 | 4.267 |
| mix-he25-v16000 | 16,000 | 25.0% | 27/27 | 1.203 | 4.143 | 0.0% | 1.252 | 4.047 | 0.79 |
| en-only-he25-v16000 | 16,000 | 0.0% | 7/27 | 6.532 | 0.763 | 57.2% | 1.232 | 4.113 | 4.362 |
| mix-he50-v6000 | 6,000 | 49.7% | 27/27 | 1.298 | 3.839 | 0.0% | 1.49 | 3.4 | 0.717 |
| en-only-he50-v6000 | 6,000 | 0.0% | 14/27 | 5.343 | 0.933 | 26.1% | 1.382 | 3.666 | 3.18 |
| mix-he50-v8000 | 8,000 | 49.7% | 27/27 | 1.243 | 4.01 | 0.0% | 1.43 | 3.543 | 0.715 |
| en-only-he50-v8000 | 8,000 | 0.0% | 14/27 | 5.113 | 0.974 | 27.3% | 1.343 | 3.772 | 3.132 |
| mix-he50-v12000 | 12,000 | 49.7% | 27/27 | 1.185 | 4.203 | 0.0% | 1.357 | 3.732 | 0.718 |
| en-only-he50-v12000 | 12,000 | 0.0% | 14/27 | 5.107 | 0.976 | 27.3% | 1.316 | 3.849 | 3.192 |
| mix-he50-v16000 | 16,000 | 49.7% | 27/27 | 1.157 | 4.306 | 0.1% | 1.314 | 3.854 | 0.724 |
| en-only-he50-v16000 | 16,000 | 0.0% | 14/27 | 5.055 | 0.986 | 27.6% | 1.279 | 3.962 | 3.252 |
| v9-plus-he-train-v6000 | 6,000 | 0.2% | 24/27 | 3.544 | 1.406 | 1.8% | 1.336 | 3.793 | 2.183 |

Train split:

| Tokenizer | Pieces | he-IL utterances' share of training characters | Hebrew letters as pieces | HE tokens/word | HE chars/token | HE byte fallback | EN tokens/word | EN chars/token | HE/EN tokens (same ids) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v9-count | 6,000 |  | 7/27 | 6.998 | 0.712 | 52.8% | 1.331 | 3.801 | 4.321 |
| mix-he10-v6000 | 6,000 | 10.0% | 27/27 | 1.587 | 3.142 | 0.0% | 1.372 | 3.687 | 0.95 |
| en-only-he10-v6000 | 6,000 | 0.0% | 0/27 | 9.293 | 0.536 | 89.2% | 1.345 | 3.762 | 5.679 |
| mix-he10-v8000 | 8,000 | 10.0% | 27/27 | 1.475 | 3.379 | 0.0% | 1.325 | 3.818 | 0.915 |
| en-only-he10-v8000 | 8,000 | 0.0% | 0/27 | 9.293 | 0.536 | 89.2% | 1.306 | 3.873 | 5.846 |
| mix-he10-v12000 | 12,000 | 10.0% | 27/27 | 1.349 | 3.696 | 0.0% | 1.262 | 4.009 | 0.878 |
| en-only-he10-v12000 | 12,000 | 0.0% | 0/27 | 9.292 | 0.537 | 89.2% | 1.253 | 4.038 | 6.094 |
| mix-he10-v16000 | 16,000 | 10.0% | 27/27 | 1.27 | 3.925 | 0.0% | 1.23 | 4.114 | 0.849 |
| en-only-he10-v16000 | 16,000 | 0.0% | 0/27 | 9.292 | 0.537 | 89.2% | 1.211 | 4.178 | 6.305 |
| mix-he25-v6000 | 6,000 | 25.0% | 27/27 | 1.39 | 3.586 | 0.0% | 1.412 | 3.583 | 0.809 |
| en-only-he25-v6000 | 6,000 | 0.0% | 7/27 | 6.812 | 0.732 | 54.8% | 1.35 | 3.747 | 4.146 |
| mix-he25-v8000 | 8,000 | 25.0% | 27/27 | 1.307 | 3.813 | 0.0% | 1.352 | 3.744 | 0.795 |
| en-only-he25-v8000 | 8,000 | 0.0% | 7/27 | 6.746 | 0.739 | 55.4% | 1.3 | 3.892 | 4.265 |
| mix-he25-v12000 | 12,000 | 25.0% | 27/27 | 1.219 | 4.09 | 0.0% | 1.281 | 3.949 | 0.782 |
| en-only-he25-v12000 | 12,000 | 0.0% | 7/27 | 6.53 | 0.763 | 57.2% | 1.26 | 4.017 | 4.261 |
| mix-he25-v16000 | 16,000 | 25.0% | 27/27 | 1.159 | 4.3 | 0.0% | 1.252 | 4.041 | 0.761 |
| en-only-he25-v16000 | 16,000 | 0.0% | 7/27 | 6.526 | 0.764 | 57.2% | 1.233 | 4.105 | 4.351 |
| mix-he50-v6000 | 6,000 | 49.7% | 27/27 | 1.273 | 3.917 | 0.0% | 1.488 | 3.4 | 0.703 |
| en-only-he50-v6000 | 6,000 | 0.0% | 14/27 | 5.346 | 0.933 | 26.3% | 1.379 | 3.668 | 3.185 |
| mix-he50-v8000 | 8,000 | 49.7% | 27/27 | 1.207 | 4.13 | 0.0% | 1.424 | 3.553 | 0.697 |
| en-only-he50-v8000 | 8,000 | 0.0% | 14/27 | 5.121 | 0.973 | 27.5% | 1.341 | 3.774 | 3.139 |
| mix-he50-v12000 | 12,000 | 49.7% | 27/27 | 1.136 | 4.388 | 0.0% | 1.355 | 3.734 | 0.689 |
| en-only-he50-v12000 | 12,000 | 0.0% | 14/27 | 5.114 | 0.975 | 27.5% | 1.313 | 3.853 | 3.201 |
| mix-he50-v16000 | 16,000 | 49.7% | 27/27 | 1.092 | 4.565 | 0.0% | 1.314 | 3.852 | 0.683 |
| en-only-he50-v16000 | 16,000 | 0.0% | 14/27 | 5.061 | 0.985 | 27.8% | 1.279 | 3.956 | 3.252 |
| v9-plus-he-train-v6000 | 6,000 | 0.2% | 24/27 | 3.552 | 1.404 | 1.9% | 1.332 | 3.798 | 2.191 |

## Limits

- MASSIVE is short single utterances (he-IL train: 65,528 words in 11,514 utterances, 5.7 a line), lower case, with
  no digits; the business benchmark check above shows what that leaves out. Corpus prose will cost more Hebrew tokens
  per word than these figures, by an amount this does not measure.
- The candidates' English samples are 0.2% to 1.9% of the v9 corpus's characters, so their English figures are those
  of small-sample tokenizers: their English-only controls spell en-US test at 1.212 to 1.382 tokens per word, where
  `v9-count`, trained on the whole corpus, gives 1.334. The cost of Hebrew is therefore read against the control of
  the same sample, not against `v9-count`.
- MASSIVE's he-IL text is localized from English SLURP utterances, so it is closer to English in content and order
  than native Hebrew requests may be.
- Fertility is a cost, not a quality: it says how many of the 256 context positions and how much compute Hebrew takes,
  not how well a model would understand it.

## Reproduce

From the repository root, with sentencepiece 0.2.1 (the measurements above ran in a virtualenv with Python 3.13):

```bash
W=/path/outside/the/repository
mkdir -p $W/massive && cd $W/massive
curl -sS -o amazon-massive-dataset-1.1.tar.gz \
  https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz
sha256sum amazon-massive-dataset-1.1.tar.gz   # 4cba5faa11c71437928e17cb1b9b3d8b8e727e7ea363a3a9a8045e19c0491577
tar -xzf amazon-massive-dataset-1.1.tar.gz 1.1/LICENSE 1.1/NOTICE.md 1.1/CITATION.md 1.1/CHANGELOG.md \
  1.1/data/he-IL.jsonl 1.1/data/en-US.jsonl
cd -
# the v9 counting tokenizer: a folder with the rebuilt corpus.records.jsonl and a copy of its counts.json
# (tokens rewrites counts.json there)
python3 model/build_v9_english.py tokens --out $W/v9count
python3 model/hebrew_fertility.py candidates --massive $W/massive/1.1 --corpus $W/v9count/corpus.records.jsonl \
  --out $W/candidates
python3 model/hebrew_fertility.py measure --massive $W/massive/1.1 \
  --tokenizer v9-count=$W/v9count/count-tokenizer.model --candidates $W/candidates > model/hebrew/fertility.json
python3 model/hebrew_fertility.py table model/hebrew/fertility.json
python3 model/tokenizer_report.py $W/candidates/mix-he25-v8000.model   # and so for each tokenizer in the table above
```

`measure` ran twice and wrote the same file both times. The two one-off counts above:

```bash
# Hebrew-block characters in the v9 corpus, and the records that hold them, by source
python3 -c "
import collections, json, re, sys
h, recs, chars = re.compile('[\u0590-\u05ff]'), collections.Counter(), 0
for line in open(sys.argv[1], encoding='utf-8'):
    r = json.loads(line); n = len(h.findall(r['text'])); chars += n; recs[r['source']] += n > 0
print(chars, {k: v for k, v in recs.items() if v})
" $W/v9count/corpus.records.jsonl
# characters of the benchmark's Hebrew prompts that are not pieces of a tokenizer (run from model/)
python3 -c "
import collections, sys
import business_tasks as bt, sentencepiece as spm
sp = spm.SentencePieceProcessor(model_file=sys.argv[1])
c = collections.Counter(ch for x in bt.eval_set() if x['lang'] == 'he' for ch in 'User: ' + x['q'] + '\nAidal:'
                        if not ch.isspace() and sp.piece_to_id(ch) == sp.unk_id())
print(c.most_common())
" $W/candidates/mix-he25-v8000.model
```

## Source record: MASSIVE 1.1

Used for measurement only; not in this repository and not training data. Attribution text:
[HEBREW_ROUTER.md](HEBREW_ROUTER.md#7-licence-and-attribution).

- Where: the "MASSIVE 1.1" link in the README of https://github.com/alexa/massive (`main` at
  `f966f21846043aabef9b0f974fa7970027f43738`), https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz,
  downloaded 27 December 2026: 40,251,390 bytes, sha256 `4cba5faa11c71437928e17cb1b9b3d8b8e727e7ea363a3a9a8045e19c0491577`,
  served with Last-Modified 7 November 2022.
- Files read, with sha256 (also in `hebrew_fertility.py`, which refuses any other):
  - `1.1/LICENSE` `c2e6ea015269147de02117ebdd91f30ef09831251f5345fa8365273b1db1d435`
  - `1.1/NOTICE.md` `b90534ccd20c6f0e1e5239567af0d150496339542b75a15bfbc3e1e737593ddb`
  - `1.1/data/he-IL.jsonl` `21190f24f5f067f11a33fc23d5cd524ae5df6443255252365fb19e74e4a00e13`
  - `1.1/data/en-US.jsonl` `c70f75c6a543a26e249ec383df67733ad9b1066f6c0406c2e04a3f03356e407e`
  - also read: `1.1/CITATION.md` `96d21569b0e2f3b64e7e8a2ff22a5b15570ec3f7f93ffdc26efb01d366fe073f`, `1.1/CHANGELOG.md`
    `cec9628a93c718dbbe44cfd63400b5828fb0200264de4cf9c4d3c434ceb435e9`
- Licence: `LICENSE` reads "Copyright Amazon.com Inc. or its affiliates." followed by the text of Creative Commons
  Attribution 4.0 International (CC BY 4.0), which allows commercial use with attribution. `NOTICE.md`: MASSIVE was made
  by translating and localizing SLURP's English text, and includes some of it; SLURP is CC BY 4.0.
- Version: `CHANGELOG.md` says 1.1 (2022-11-16) added ca-ES; the other locales are as in 1.0.
