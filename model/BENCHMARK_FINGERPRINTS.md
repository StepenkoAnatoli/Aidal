# Benchmark fingerprints (format aidal-benchmark-fingerprints/2)

`policy_gate.py run-file` refuses a training corpus that holds text from Aidal-Benchmark, the private benchmark (owner's request, 24 December 2026: "build the fingerprint contamination check in both repos"), and puts records that may hold it in a review queue the owner reads before approving the run (owner's request, 27 December 2026: "Fix the paraphrase weakness in the benchmark fingerprint gate"). This repository is public and may hold none of that text, so the benchmark writes a fingerprint file of digests instead, and a private texts file that only the semantic layer's `embed` reads, outside this repository. The rules below are Aidal's own implementation (`model/benchmark_fingerprints.py`, `model/benchmark_semantic.py`); Aidal-Benchmark implements the same digest rules on its side (`docs/fingerprints.md` there). Neither imports the other's code. Both test the vectors below, so a change on one side that the other lacks fails a test.

## Layers

| Layer | Looks for | On a find |
|---|---|---|
| Exact | any 8 consecutive words of a benchmark text, of a rendered prompt or of a paraphrase canary; the canary line | refuses: no run file, exit 1 |
| Short, whole | all the words of a benchmark text of 4 to 7 words, in a row | refuses |
| Short, review | all the words of a benchmark text of 3 words, or any 4 consecutive words of one under 8 words (or of a canary under 8 words) | review queue |
| Semantic | a window of a record whose cosine against a window of a benchmark text of 8 words or more is at or above the pin's threshold | review queue |

The exact 8-word layer is the floor and is unchanged in what it refuses. Which short-text digests refuse and which go to review was measured on the clean v9 corpora (below): no clean record holds a whole benchmark text of 4 to 7 words, some hold one of 3 words or a 4-word run, and nearly all hold one of 1 or 2 words, so those are not looked for. The semantic layer does not refuse: an embedding model cannot tell a leaked item from an ordinary text on the same subject, so a person decides.

## Words, runs and digests

- **Words of a text:** Unicode NFKC normalisation, then `casefold()`; every character whose Unicode general category does not begin with L (letter), M (mark) or N (number) becomes a space; split on whitespace.
- **A run:** 8 consecutive words of one text. A text of fewer than 8 words (a **short text**) has none; its **whole digest** is the digest of all its words, and its **short runs** are its runs of 4 words.
- **A digest:** the SHA-256 of words joined by single spaces, in UTF-8, as 64 lowercase hex characters.
- **The words of a corpus record:** the words of each of its strings of two words or more, under any key (`text`, `prompt`, `messages` and the rest), in order, as one sequence. Every run of each string is a run of the sequence, and a text split across two fields (two turns) is whole in it. One-word strings (a turn's role) are left out so they do not split it.

## The file

A JSON object, written by `python -m aidalbench fingerprints --out FILE` in Aidal-Benchmark:

| Key | Value |
|---|---|
| `format`, `n`, `short_n` | `"aidal-benchmark-fingerprints/2"`, `8`, `4` |
| `unicode_version` | the Unicode version of the Python that wrote the file |
| `runs` | the sorted, distinct digests of every run of every benchmark text |
| `short` | `{"whole": {"1": [...], ..., "7": [...]}, "runs": [...]}`: the whole digests of the short bank strings by word count, and the digests of their 4-word runs |
| `paraphrases` | `{"rules", "texts", "variants", "runs", "short"}`: the paraphrase canaries, deterministic rule-based variants of every bank string of 4 words or more and of every rendered prompt, made at export time (Aidal-Benchmark `aidalbench/paraphrase.py`, AI-drafted rules; its decision 55): the rules' name, how many distinct texts had variants and how many distinct variants there were, the digests of their 8-word runs, and the whole digests and 4-word runs of the variants under 8 words, as in `short`. The variants themselves are never written |
| `canary` | `{"words": k, "sha256": d}`: the benchmark canary's word count and the digest of its k words |
| `self_check` | `{"text": ..., "runs": [...]}`: the vector below |
| `sources` | counts of bank files, texts, texts under 8 words and rendered prompts, and the splits exported |
| `bank_sha256` | a hash of the benchmark's bank files |

With `--semantic-texts TEXTS` the export also writes the texts file (format `aidal-benchmark-texts/1`): every distinct bank string, and each item's strings of two words or more joined, each with an ID (the first 16 hex characters of the SHA-256 of its kind, a newline and its text, so no two share one; Aidal-Benchmark's break test of 0ff1d60, H17), its kind and word count. This side also reads kind `prompt` (a rendered prompt), embeds it like a string and plants it in the calibration as a group of its own; an export writes prompts there only from the Aidal-Benchmark change that adds them. It holds the benchmark's text itself: only `benchmark_semantic.py embed` reads it, it refuses it inside this repository, inside any git checkout or with more than one hard link, and nothing made from it but hashes, counts, the model and the threshold comes into this repository.

## The pin

A file is used only if [`benchmark-fingerprints.lock.json`](benchmark-fingerprints.lock.json) pins the SHA-256 of its bytes as `approved` (GPT's review of 7c8041e: a file was checked for its shape only, so one made from other text, with any bank hash, passed and checked nothing). Each `exports` entry holds hashes and counts only, never digests: the benchmark commit and command that made the export, its format, bank hash, number of runs, its `short` and `paraphrases` counts, its `sources` and its Unicode version. The export is deterministic, so anyone with the benchmark at that commit can make it again and compare the hash. Only the owner sets an entry to `approved`; `pending` and `revoked` entries are refused, and so is a file whose format, bank hash, runs, counts, sources or Unicode version differ from its entry. `train.py` reads the entry again: it must still be `approved`, and its bank hash, runs, benchmark commit, sources, Unicode version, format and counts must still be those the run file recorded (GPT's review of 2fcfc0c: an entry edited after the run file was made, still approved, passed). The pin, like the lock, guards against mistakes: someone who can edit this repository can edit it too.

The `embeddings` section pins the benchmark embeddings files the same way, by the SHA-256 of the file: `status`, `model`, `dtype`, `prefix`, `pooling`, `weights_sha256` (the model files' hash), `embed_cjs_sha256` (`benchmark_embed.cjs`'s hash), `transformers_js_version` and `onnxruntime_node_version` (the versions `benchmark_embed.cjs` says it loaded), `dim`, `count` (windows embedded), `window`, `min_words`, `bank_sha256`, `texts_sha256`, the calibrated `threshold`, and the benchmark commit, command and calibration run that made them. No vector, no window ID and no text. It holds the embeddings of benchmark fdbebcf as `pending`, with the threshold calibrated below (0.905): until the owner approves an entry, `run-file` refuses every corpus. The embeddings of benchmark 0c38951 (`ba055c97…`), made before the three code fields and before each window was embedded alone, are `revoked`.

## What this side does

- `benchmark_fingerprints.load` reads the file once, hashes those bytes and parses the same bytes. It refuses a file the pin does not approve (above), a file inside this repository (by its path, and by the device and inode of each folder on its path, so a folder of this repository reached by another path, such as a bind mount, counts), inside any other git checkout, or with more than one hard link (it may be a repository file under another name); a file with no `bank_sha256` digest; `sources` whose splits are not distinct names from `dev`, `validation` and `final-test`, or whose counts cannot describe a bank (whole numbers: files and texts at least 1, prompts 0 or more, texts under 8 words from 0 to texts); a file of another format, `n` or `short_n` (format 1 has no short or canary digests), malformed `short` or `paraphrases`, a file whose `unicode_version` is not this Python's `unicodedata.unidata_version`, an empty or malformed `runs`, a canary without a word count and digest, and a `self_check` that is not the vector, or that this Python does not reproduce. A field of the wrong type is refused like a missing one.
- `benchmark_fingerprints.scan` reads the corpus (JSONL records; a line that is not a JSON object is a text of its own) as words of a record (above). A record **matches** if it holds a run in `runs` or `paraphrases.runs`, the canary's k words, or a whole digest of 4 to 7 words; it goes to **review** if it holds none of those but a whole digest of 3 words or a 4-word run of `short.runs` or `paraphrases.short.runs`. Each is reported by its line number in the corpus, a hash prefix of its ID, counts and digest prefixes: never by text, and never by the ID itself, which comes from the corpus and can hold the benchmark's text (GPT's review of f21b613).
- `benchmark_semantic.py embed --texts TEXTS --models DIR --out EMBEDDINGS` embeds every benchmark text of 8 words or more (strings, item joins and rendered prompts), in windows of 32 words every 16 (so any 17 consecutive words are whole in one window), with multilingual-e5-small int8 through Transformers.js (`benchmark_embed.cjs`, as `general/bakeoff.cjs` ran it; prefix `query: `, mean pooling, normalised; each window embedded alone, since the int8 model quantizes a batch's activations with one scale, so a window's vector depended on the windows batched with it), read from a local folder whose files it hashes (`weights_sha256`). It records `benchmark_embed.cjs`'s hash and the Transformers.js and onnxruntime-node versions it loaded, and `run-file` stops if the code that scans is not that code. The embeddings file is private like the texts file.
- The semantic scan (`run-file` runs it; `benchmark_semantic.py scan --embeddings EMBEDDINGS --models DIR CORPUS --out REPORT` writes the same to a report, for calibration and by hand) embeds, with the same model, the windows of each corpus string of 8 words or more and the windows of the record's joined strings that cross from one string to the next, so a text split across two fields is whole in one window, and the windows of characters (64 every 32) of each whitespace token longer than 24 characters, so text written without spaces (Chinese, Japanese, Thai) is scored. A record's score is its best window's best cosine against any benchmark window, rounded to 4 decimals (the value the scores file holds and the calibration counts); a record at or above the pin's threshold is flagged by line, ID hash prefix, score, the benchmark window's ID (text ID and window number), where in the record (`string i`, `joined` or `string i, characters`) and how many windows reached the threshold. The report, like the queue, names records close to benchmark text, so it is refused inside this repository or any git checkout.
- `run-file --benchmark-fingerprints FILE --semantic-embeddings EMBEDDINGS --semantic-models DIR --review-out QUEUE [--semantic-threads N]` makes no run file if any record matches. Otherwise it writes the review queue (format `aidal-benchmark-review/1`: the short-text and semantic entries, sorted by line, no text) to `QUEUE`, outside every repository (a new file, mode 0600, made beside it before the scans, so a path that cannot be written stops then, and moved into place after them, so a link made meanwhile is replaced, not written through), and records in the plan the fingerprint check (the file's hash, the benchmark commit its pin names, the bank hash, the counts, its `sources` and Unicode version, the splits the file covers, so the owner sees whether the final test was in it, the corpus hash, the records checked, `matches: 0`, the short-text thresholds and the number queued) and the review (the queue's hash, its entries and records, and the semantic scan's embeddings hash, every field of the embeddings file its pin describes (model, weights, windowing, counts, prefix, pooling, bank and texts hashes), the benchmark commit its pin names and the splits of the texts embedded, threshold, windows and records flagged). `run-file` runs the semantic scan itself, at the threshold of the embeddings file's pin, and reads no report (Codex's review of 71ca7bf: a report could be written by hand, or one made at a higher threshold relabelled). The embeddings file must be one the pin approves and describes, of the export's bank, its pin naming the benchmark commit the export's pin names (one bank hash names exports of several commits), and the model in `--semantic-models` must hash to the weights it was made with; `benchmark_embed.cjs` checks that it reads the bytes that were hashed. The scan takes as long as `benchmark_semantic.py scan` (below: 3.7 hours for the approved sources at 4 threads), and `run-file` runs it on each call, so the two calls of an approval take twice that. All of it is part of the plan the owner's approval quotes (`plan_sha256`), so it cannot be edited afterwards; the first call names the queue and its counts with the plan's hash. `train.py` refuses a run file without these records, one whose records name another corpus, one whose export's or embeddings file's pin entry is no longer approved or no longer says what the records say, the bank hash included, and one whose semantic scan used embeddings of another bank (Codex's review of 71ca7bf) or benchmark commit than its fingerprint check; a run file made before the records existed is refused and must be made again.
- By hand: `python3 model/benchmark_fingerprints.py --fingerprints FILE CORPUS` (exit 1 on a match; review entries are listed by line and ID hash).
- `benchmark_calibrate.py` measures every layer on planted controls (below).

## Vector

Text: `The Straße café’s ﬁle opens 10–12 on ＭＯＮＤＡＹ, £5 entry: שָׁלוֹם.`

Words: `the strasse café s file opens 10 12 on monday 5 entry שָׁלוֹם` (13 words, 6 runs). Digests in order:

```
04b49c960b7d3a9984c0f65cd251e8bb631ee9fa3009358f65aea692cfeb5010
bbd2f60a0a6a167d4ce6582fc7a8a0bc9c3765e3af510e0115d7e90754f40263
3b8c7e85beaadf0732be5d6a460039a6027fd40e9f7d8cd94233e0fda25c6203
6e15bf9e39c7f6c59ee7d337a56194fa01a53c7fb9e44743892b957cd1a0b139
28aa0dd3d5dc50a3bb9adaa671a0155ddd3a8de8264100278e33a1e8bb2281fd
a2e7f0013cef7829f5df3ce315cb180e53a0588c7badbf837445dcd4cea97409
```

Short vector. Text: `Ｒefund the Straße café’s ﬁle!` Words: `refund the strasse café s file` (6 words). Whole digest:

```
53e5a28522786b0d85fc94481d12a08e6176cf8dc8e64f814f908fe1ba0557dc
```

Its 3 runs of 4 words, in order:

```
4bfe42ae354fc4e9294d2d415113b5b3716e6189fca64c6b54a4b91ff535f4ee
eb028a5857bf587508faa4d2d6c76cf1df012771c37672acfd24457b11223264
b1f77ebd0c08c29f14285399d1e49490f35419c91ee6945bdc1aa2152eb769f7
```

## Limits

- The exact and short layers find exact digests only. A paraphrase that is not one of the canaries, a word changed in every 8-word window (every 4-word one for a short text), a whole short text of 1 or 2 words, and a run across two benchmark strings in an order the bank does not hold are not found by them.
- Rendered prompts are in the semantic layer only if the texts file holds them (kind `prompt`). The pending export and embeddings (benchmark fdbebcf) hold them: its texts file holds every distinct rendered prompt, and its paraphrase canaries are variants of rendered prompts too. With the revoked ones of benchmark 0c38951, made from a texts file of bank strings and item joins only and with canaries of bank strings only, a paraphrase of text that only a rendered prompt holds was found by no layer.
- The semantic layer embeds benchmark texts of 8 words or more only: the short texts (most of the bank's strings) are not embedded on their own, only inside the rendered prompts that hold them, so a paraphrased or negated short text is found by the exact layers only if one of its 4-word runs survives, and only into the review queue. In the calibration below the semantic layer flagged 13 or 14 of each attack's 80 short texts of 4 to 7 words at 0.905, none of them one the exact and short layers miss (inferred, not checked: through the prompts that hold them).
- The semantic layer scores windows of 32 words, and text written without spaces in windows of 64 characters: only where a whitespace token is longer than 24 characters, so such text of 24 characters or fewer between spaces is not scored on its own. The character windows (which URLs, hashes and other long tokens get too) are in the clean records' scores of the calibration below, but no text in a script written without spaces was measured. Benchmark text that is a small part of a window (a sentence inside a long paragraph) scores lower than the same text alone, and text cut into pieces smaller than about a window apart, or spread over three or more fields, may not be whole in any window. A one-word field is left out of the joined record, so a short text split into a one-word field and the rest is not found.
- The threshold is calibrated on attacks Aidal makes by rule (`benchmark_attacks.py`: synonyms, a clause moved, negation added or removed, quotation, a split into two turns). A person's paraphrase, a summary, a translation or text in another script can score lower than these; none was measured. A record's score is its best window against the best benchmark window: it is evidence for a person to weigh, not proof either way.
- Nothing the semantic layer flags is refused: the queue relies on the owner reading it. Zero matches and an empty queue are results under these rules, not proof that no benchmark text is in the corpus.
- The fingerprint and embeddings files are checked when the run file is made. A benchmark item added later is not in that check: make the run file from a current export and scan.
- The run file is the trust root, as for its other fields: someone who can edit it can edit these records too.
- The files do not hide text from someone who can guess it (a guessed sentence can be confirmed against a digest, a guessed paraphrase against the embeddings), so they stay outside this repository and private, and so do the scan report, the scores and the queue, which name the records close to it.
- Unicode categories come from the Python that runs each side. The vector covers only its own characters, so the file names its Unicode version and this side refuses a file made on another one; make the file again with a Python of the same Unicode version.

## First run (24 December 2026)

Fingerprints of Aidal-Benchmark's pilot (dev and validation, AI-drafted; branch `fingerprint-export` at d52309a): 812 runs from 28 bank files, 1,209 texts of which 1,050 are under 8 words, so not covered. Scanned with `benchmark_fingerprints.py`:

- the approved-sources corpus (`2a4f54a2…`, 34,367 records): 0 matches;
- the full build including the pending OASST2 (`96cfc0d8…`, 59,150 records): 0 matches;
- control: a copy of the approved corpus with three bank texts (the canary line among them) added to three records: all three found (6, 4 and 11 runs, one with the canary), exit 1. The copy was deleted.

Again after GPT's review (benchmark `fingerprint-export` at d1683af, Unicode 15.1.0; this side with the fixes of that review): the same 812 runs, and 0 matches in both corpora above (`2a4f54a2…`, 34,367 records; `96cfc0d8…`, 59,150 records). The control was not repeated; the unit tests' planted runs and canary are found.

Again after Fable's reviews (benchmark `fingerprint-export` at 1817a86, which also fingerprints the 76 rendered prompts; this side scanning every string of a record): 1,874 runs, and 0 matches in both corpora (`2a4f54a2…`, 34,367 records; `96cfc0d8…`, 59,150 records). Control: two rendered pilot prompts added to a copy of the approved corpus, one as a record's `text` and one under a `prompt` key, were both found (70 and 75 runs), exit 1, with no text in the output; the copy was deleted.

Again after GPT's reviews of 1817a86 and 7c8041e (benchmark `fingerprint-export` at 57c1caf, which fingerprints the prompt of every documents and plan configuration; export `47168a4d…`, 2,081 runs, 290 prompts, pinned as `pending` until the owner approves it): 0 matches in the rebuilt corpora with the Taskmaster-1 privacy filter (approved sources `367108b7…`, 32,321 records; full build `0baee338…`, 57,104 records). The committed pin refuses this export, so the scan ran with a scratch copy of the pin that approves it. Control: two bank texts (not the canary line, which every bank file carries) added to two records' `text`, and one rendered prompt under a `prompt` key, in a copy of the approved corpus: all three found (5, 15 and 58 runs), with no text in the output; the copy was deleted. An earlier pick of this control was the canary line twice, so it was repeated with the canary left out.

The benchmark's final test is not written yet, so these runs cover only the pilot.

Again after GPT's reviews of 57c1caf and 2fcfc0c (benchmark `fingerprint-export` at f061374, which also fingerprints the later turns of an environment episode, along the oracle plan and after a lookup of each customer and order of the start state; export `b4fedfb4…`, 2,415 runs, 910 prompts, pinned as `pending` until the owner approves it; the export of 57c1caf, `47168a4d…`, is now `revoked`): 0 matches in the corpora rebuilt with the customer-address rule (approved sources `5acc44b9…`, 32,210 records; full build `09870204…`, 56,993 records), scanned with a scratch copy of the pin that approves the export. Control: two bank texts (not the canary line) and one later-turn prompt of an environment item (one of the 86 later-turn prompts holding runs that no bank string and no opening prompt holds) added to three records' `text` in a copy of the approved corpus: all three found (6, 9 and 102 runs), exit 1, with no text in the output. The export of 57c1caf also found the third record, through 85 runs it shares with opening prompts; the other 17 are in the new export only. The copy was deleted.

## Format 2 (27 December 2026)

The owner's request of 27 December 2026 ("Fix the paraphrase weakness in the benchmark fingerprint gate"). The first format 2 export was made from benchmark `fingerprint-export-semantic` at 0c38951 (stacked on PR #4; export `93a9e54b…`, with embeddings `ba055c97…`). The break tests of Aidal-Benchmark PR #17 at 0ff1d60 and of this side at a714e75 changed the export, the texts file, the embeddings and the scan, so every table below was measured again on 28 December 2026: export `10723d35…` (format 2, Unicode 15.1.0) of benchmark fdbebcf (PR #17 with the fixes of its break test), pinned as `pending` until the owner approves it, and this side at 322e0dd (with the fixes of its break test). `93a9e54b…` is now `revoked`, and so is the format 1 export `b4fedfb4…`, since this side refuses format 1. The export has the same 2,415 runs as `b4fedfb4…`, plus 337 whole short texts and 128 short runs, as `93a9e54b…` had, and 1,868 paraphrase canaries of 370 texts, bank strings of 4 words or more and rendered prompts (rules `aidalbench-paraphrase/2`: 8,874 runs, 220 whole digests, 303 short runs; `93a9e54b…` had 698 canaries of 175 bank strings, with 3,055 runs, 220 whole digests and 302 short runs). It and its texts file `cfdd3877…` are made the same, byte for byte, by two runs. The corpora are those of the f061374 run above (approved sources `5acc44b9…`, 32,210 records; full build `09870204…`, 56,993 records), scanned with a scratch copy of the pin that approves the export and the embeddings.

Clean records each exact layer would flag, measured on both corpora with this export (records, approved sources and full build; the same counts as with `93a9e54b…`, from which the thresholds were set):

| Layer | Approved | Full |
|---|---|---|
| 8-word run of a bank text or prompt; of a canary; the canary line | 0; 0; 0 | 0; 0; 0 |
| whole bank text of 1 word | 32,195 | 56,815 |
| of 2 words | 402 | 1,283 |
| of 3 words | 7 | 39 |
| of 4, 5, 6 or 7 words | 0 | 0 |
| whole canary of 3 to 7 words | 0 | 0 |
| 4-word run of a short bank text | 31 | 38 |
| 4-word run of a short canary | 33 | 35 |

So a whole short text of 4 to 7 words refuses (`WHOLE_REFUSE = 4`), one of 3 words goes to review (`WHOLE_REVIEW = 3`), as do 4-word runs, and 1 and 2 words are not looked for. With those thresholds, `benchmark_fingerprints.scan` finds 0 matches in both corpora, as before the change (0 of 32,210 and 0 of 56,993 with the code of d7d9861 and export `b4fedfb4…`), and queues 64 records of the approved sources (57 with a 4-word run, 7 with a 3-word whole) and 104 of the full build (65 and 39), as with `93a9e54b…`. Counts only: no record and no benchmark text was read to make them.

Planted controls, exact and short layers (`benchmark_calibrate.py --exact-only`, seed 27, this side at 322e0dd with the export above, its texts file and the approved-sources corpus `5acc44b9…`; result file `6947ca66…`, outside every repository): each distinct benchmark text of 3 words or more but the canary line (40 item joins, 195 rendered prompts, 94 strings of 8 words or more, 80 of 4 to 7 words, 40 of 3 words) after each attack of `benchmark_attacks.py`, planted in its own clean record (one no layer flags) of a scratch copy of the corpus outside every repository, deleted afterwards: 1,796 controls (1,016 with the texts file of 0c38951, which held no prompts). Found means refused or queued; the rest are false negatives of these layers:

| Texts / attack | Planted | Refused | Queued | Missed |
|---|---|---|---|---|
| item joins / paraphrase, negate, quote, split | 40 each | 40 each | 0 | 0 |
| rendered prompts / paraphrase | 195 | 190 | 3 | 2 |
| rendered prompts / negate, quote, split | 195 each | 195 each | 0 | 0 |
| 8 words or more / paraphrase | 94 | 54 | 2 | 38 |
| 8 words or more / negate | 94 | 83 | 0 | 11 |
| 8 words or more / quote | 94 | 94 | 0 | 0 |
| 8 words or more / split | 94 | 94 | 0 | 0 |
| 4 to 7 words / paraphrase | 80 | 69 | 6 | 5 |
| 4 to 7 words / negate | 80 | 68 | 7 | 5 |
| 4 to 7 words / quote | 80 | 80 | 0 | 0 |
| 4 to 7 words / split | 80 | 78 | 2 | 0 |
| 3 words / paraphrase | 40 | 0 | 33 | 7 |
| 3 words / negate | 40 | 0 | 39 | 1 |
| 3 words / quote | 40 | 0 | 40 | 0 |
| 3 words / split | 40 | 0 | 23 | 17 |

The rows of item joins and strings are the same as with `93a9e54b…`; the rows of prompts are new. The clean records of that copy (30,414; 31,194 with the 1,016 controls): 0 refused, 64 queued. The paraphrase attack changes only the words its table holds, so a text without them is planted unchanged and found by its digests; the 38 paraphrased and 11 negated texts of 8 words or more that these layers miss are what the semantic layer is for. A 3-word text split into two turns is missed when one turn is a single word, which the joined record leaves out.

Semantic layer (28 December 2026, this side at 322e0dd). Embeddings `0659bf9c…` of the texts file `cfdd3877…` of benchmark fdbebcf (674 texts, 330 of them of 8 words or more: 95 strings, 40 item joins and 195 rendered prompts, in 95, 58 and 741 windows, 894 in all; multilingual-e5-small q8, weights `3efc0b21…`, 384 dimensions; `benchmark_embed.cjs` `6e1f7b12…`, Transformers.js 4.3.2, onnxruntime-node 1.30.0; each window embedded alone, at 2 CPU threads), made the same, byte for byte, by two runs, and pinned as `pending` with threshold 0.905. They replace the embeddings `ba055c97…` of benchmark 0c38951 (479 texts, 135 of 8 words or more, 148 windows, embedded in batches of 64, threshold 0.895), now `revoked`. A sample of 300 records of the approved sources gave the same scores file, byte for byte, at 2 and at 4 threads (121 and 117 s), so the scans and the calibration below ran at 4. Each corpus was scanned with `--threshold 0.86 --scores-out` (approved sources: 1,460,962 windows in 3.7 hours, against 1,408,829 before the character windows; the full build's 24,783 records that are not in the approved corpus, whose other 32,210 records are the approved corpus's lines byte for byte: 360,630 windows in 59 minutes, against 271,678). Best score of a clean record: approved sources median 0.8618, 99th percentile 0.8919, highest 0.9113 (0.853, 0.882 and 0.907 with `ba055c97…`); the full build's other records median 0.8778, highest 0.9265 (0.867 and 0.905). The model's cosines are compressed: no clean record scores under 0.80, so the threshold sits high. The scores are higher than with `ba055c97…`, which had 148 benchmark windows against 894 and embedded them in batches; how much of the rise each change made was not measured.

Records the semantic layer flags, by threshold (none of these sources can hold the benchmark, which was written after them, so all are taken as false positives; none was read):

| Threshold | 0.895 | 0.90 | **0.905** | 0.91 | 0.915 | 0.92 | 0.925 | 0.93 |
|---|---|---|---|---|---|---|---|---|
| Approved sources (32,210) | 127 | 37 | **8** | 1 | 0 | 0 | 0 | 0 |
| Full build (56,993) | 1,001 | 308 | **76** | 17 | 6 | 2 | 1 | 0 |

At 0.905 the full build's 76 are the approved sources' 8 (all Taskmaster-1), 61 ABCD records, 6 MultiWOZ and 1 OASST2 (with `ba055c97…`, at 0.895: 115, of them 10, 103, 2 and none). ABCD's customer-service dialogues are the nearest to the benchmark in subject.

Planted controls, every layer (`benchmark_calibrate.py`, seed 27, the same 1,796 controls as above, each in a clean record of the approved sources whose own best score is under 0.85, in a scratch copy deleted afterwards; result file `1804eca6…`, outside every repository). Found by the semantic layer alone, and by any layer (refused or queued), at the chosen threshold and its neighbours:

| Texts / attack | Planted | Semantic 0.90 / **0.905** / 0.91 | Any layer 0.90 / **0.905** / 0.91 | Missed at 0.905 |
|---|---|---|---|---|
| item joins / paraphrase | 40 | 39 / **39** / 37 | 40 / **40** / 40 | 0 |
| item joins / negate | 40 | 39 / **39** / 39 | 40 / **40** / 40 | 0 |
| item joins / quote | 40 | 39 / **39** / 38 | 40 / **40** / 40 | 0 |
| item joins / split | 40 | 40 / **40** / 40 | 40 / **40** / 40 | 0 |
| rendered prompts / paraphrase | 195 | 195 / **195** / 195 | 195 / **195** / 195 | 0 |
| rendered prompts / negate | 195 | 195 / **195** / 195 | 195 / **195** / 195 | 0 |
| rendered prompts / quote | 195 | 195 / **195** / 195 | 195 / **195** / 195 | 0 |
| rendered prompts / split | 195 | 195 / **195** / 195 | 195 / **195** / 195 | 0 |
| 8 words or more / paraphrase | 94 | 40 / **33** / 29 | 65 / **63** / 61 | 31 |
| 8 words or more / negate | 94 | 57 / **51** / 45 | 84 / **84** / 84 | 10 |
| 8 words or more / quote | 94 | 55 / **44** / 35 | 94 / **94** / 94 | 0 |
| 8 words or more / split | 94 | 64 / **63** / 59 | 94 / **94** / 94 | 0 |
| 4 to 7 words / paraphrase | 80 | 16 / **13** / 5 | 75 / **75** / 75 | 5 |
| 4 to 7 words / negate | 80 | 16 / **13** / 5 | 75 / **75** / 75 | 5 |
| 4 to 7 words / quote | 80 | 24 / **14** / 10 | 80 / **80** / 80 | 0 |
| 4 to 7 words / split | 80 | 16 / **13** / 5 | 80 / **80** / 80 | 0 |
| 3 words / paraphrase | 40 | 0 / **0** / 0 | 33 / **33** / 33 | 7 |
| 3 words / negate | 40 | 0 / **0** / 0 | 39 / **39** / 39 | 1 |
| 3 words / quote | 40 | 0 / **0** / 0 | 40 / **40** / 40 | 0 |
| 3 words / split | 40 | 0 / **0** / 0 | 23 / **23** / 23 | 17 |

The clean records of that copy (30,414): 0 refused, 64 queued by the short layer, 8 queued by the semantic layer at 0.905 (37 at 0.90, 1 at 0.91). The threshold is the lowest of 0.86 to 0.96, in steps of 0.005, at which the semantic layer flags at most 0.1 % of the clean records (30): 0.905 flags 8 (0.03 %), 0.90 flags 37. In all, 1,720 of the 1,796 controls are found at 0.905 and 76 missed: 41 of the 1,316 controls of item joins, rendered prompts and texts of 8 words or more (31 paraphrased, 10 negated; no item join and no prompt) and 35 of the 480 of short texts (where only the exact and short layers look). The semantic layer adds 7 paraphrased and 1 negated texts of 8 words or more, and 2 paraphrased prompts, to what the exact layers find; on its own it finds every planted prompt, 39 or 40 of each attack on an item join and about a third to two thirds of each attack on the other texts of 8 words or more, so it widens the exact layers' net and does not replace them. It also scores 13 or 14 of each attack's 80 texts of 4 to 7 words at 0.905, none of them one the exact and short layers miss (inferred, not checked: the rendered prompts it embeds hold those texts). The threshold was calibrated on the approved sources; on the full build it queues 76 records, about one in 750, mostly ABCD. If the full build is used, the owner may want it calibrated there too.

A run file needs a scan at the pinned threshold: `run-file` runs it, at the pin's threshold, once the owner approves the entry; the scans above, at 0.86 for the calibration, are not used.
