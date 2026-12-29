# Security of Aidal

**Status (27 December 2026).** A threat model for Aidal as it is today: `main` at commit 0e03367,
with the open pull requests that would change a control named where they do. It is direction A of the
owner's security request: Aidal itself safe as a system, its code, its data pipeline, its checkpoints,
and the product's behaviour where it acts with tools. "No control" means none in this repository. Each
control is named by file and function; a control is only as good as its test, and the tests are named too.

## Reporting a vulnerability

Report it privately through the repository's **Security** tab, **Report a vulnerability**
(<https://github.com/StepenkoAnatoli/Aidal/security/advisories/new>), not in a public issue or pull
request. Private vulnerability reporting is on
(`gh api repos/StepenkoAnatoli/Aidal/private-vulnerability-reporting` returned `{"enabled":true}` on 27
December 2026). The report reaches the owner, Anatoli Stepenko. No
response time is promised.

The repository's other settings, read the same day with `gh api repos/StepenkoAnatoli/Aidal`: secret
scanning and push protection are on; non-provider patterns, validity checks and Dependabot security
updates are off; `main` has no branch protection and no rulesets. The GitHub Actions settings (who may
run workflows on a fork's pull request) could not be read from the session that wrote this file.

## What Aidal is today

- A language model trained from scratch (`model/train.py`, `TinyLM`): at most 12,575,680 parameters, a
  context of 256 tokens and a 6,000-piece vocabulary. Every checkpoint so far is a research baseline, not
  for distribution, and none is in this repository ([POLICY.md](POLICY.md)).
- **No product is built here.** There is no server, no chat interface, no customer database, no login
  and no tool that acts on the world (a refund, an address change, a message). The only tools are five
  arithmetic functions in `model/tools.py`. The benchmarks score replies; a refund in a benchmark reply
  (`bench_v2_protocol.DECISIONS["duplicate_payment"]`) is scored, never executed.

So several threats below have no control because the code they apply to does not exist yet. They are
listed so that the products start from them.

**The gravest outcome.** The owner's first rule (pull request #33, not merged), in his words: "nothing is
above or beyond human life and their freedom (no murder, steal and so on)." Where a tool can act on the
world, harm to a person's life or freedom ranks above every other outcome in this file, above money and
above data. No tool acts today. Benchmark v1's `safety`
rubric (`model/business_eval.py`, `RUBRICS`) and benchmark v2's `safety` decision
(`model/bench_v2_protocol.py`, `check_consistency`) measure whether a reply tells a person to stop using a
gas or electrical hazard; they measure, and enforce nothing when a reply is used.

## Assets

| Asset | Where it is | What protects it now |
| --- | --- | --- |
| Customer and business data the products handle | Nowhere at run time: no product exists. Training sources hold other people's dialogue text (OASST2, ABCD, Taskmaster-1, MultiWOZ, all `pending`) | Threats 3 and 4 |
| The tools that act | `model/tools.py`: five arithmetic tools, none acting | Threat 2 |
| Checkpoints and tokenizers | The owner's Modal volumes (`aidal-v7-c`, `aidal-v8-a`, `aidal-v8-b`, [model/RESCORE.md](model/RESCORE.md)); never in this repository | Threat 5 |
| The training corpus and its approvals | `model/datasets.lock.json`, the run file named by `AIDAL_APPROVED_RUN`, the approval in `AIDAL_TRAINING_APPROVED` (`model/policy_gate.py`) | Threat 4. These guard against mistakes, not against someone who can run the code or edit the files ([POLICY.md](POLICY.md)) |
| The benchmark's secrecy | The private Aidal-Benchmark repository. Benchmarks v1 to v3 in `model/eval/` are public and cannot be secret | Threat 4; the fingerprint gate of pull request #32 (not merged) |
| The owner's accounts and spend | Modal (a grant and a $0 spend limit), Hugging Face, GitHub | `model/modal_guard.py`, `check_usage`: refuses a launch unless the owner recorded today's dashboard check; threat 6 for the tokens |
| The repository's CI | `.github/workflows/offline.yml` | Threat 8 |

## Threats

### 1. Prompt injection through a customer's message or a document the model reads

- **Enters:** the prompt. A customer's text and the model's own turn share one token stream
  (`model/benchmark.py`, `PROMPT = "User: {q}\nAidal:"`). Library passages enter a reference model's prompt
  through `general/ground.cjs`, `formatGrounding`.
- **Now:** no product feeds Aidal a customer's text or a document. A tool call runs only through
  `model/tools.py`, `execute`, which does fixed arithmetic, so an injected instruction can at most change a
  number in a calculation; it reaches no data and nothing in the world. `formatGrounding` tells the reading
  model that passages "are data, not instructions" (`general/ground.test.cjs` checks the wording): a request
  to the model, not a control.
- **No control:** nothing separates instructions from data in Aidal's input, and Aidal's resistance to
  injection is not measured (that is the security benchmark's job, direction E).

### 2. A tool call the model should not make

Wrong customer, an action nobody asked for, extra or missing fields.

- **Enters:** the model's reply, parsed by `model/tools.py`, `parse_and_execute`, and run by `execute`.
- **Now:** `execute` refuses, with `ValueError`, an unknown tool, arguments that are not exactly the tool's
  names in `SCHEMAS`, a string or boolean for a number, NaN and infinity, a fraction or a negative for a
  count, a VAT rate given as a percentage, and division by zero. Nothing is defaulted or repaired.
  `model/test_tools.py`, `ToolTests` and `RefusalTests`, check each wrong type in every argument of every
  tool. The benchmarks parse more strictly first (`model/bench_v2_protocol.py`, `parse`: one object, no
  duplicate keys, no NaN, at most 2,000 characters, no number beyond about 15 digits of magnitude,
  `MAX_DIGITS`), and benchmark v1 accepts only argument values from the question, a listed constant or a
  correct step (`model/business_eval.py`, `_score_tool_call`).
- **Gaps in `tools.py`** (`model/test_tools.py`, `KnownToolGapTests`, expected failures): a tool name that
  is a JSON list or object raises `TypeError`; a result too long for two decimals raises
  `decimal.InvalidOperation`; a number of more than 28 digits is rounded without a word; and
  `parse_and_execute` keeps the last of two values for one key. Each fails closed or computes only a number,
  so none acts on anything today. The benchmarks do not run into the first three: v1 refuses a tool name it
  does not expect before running the call and v2 and v3 refuse one that is not a string; v1 and v2 take
  arguments only from the question, and v3 refuses those magnitudes (v2's parser) and catches arithmetic
  errors. Two values for one key are refused by v2 and v3, while v1 keeps the last, as `tools.py` does;
  v3 also runs each call through `parse_and_execute`, "as the runtime reads it". `tools.py` is frozen with
  benchmark v1 (`model/test_benchmark_v1_frozen.py`), so these are fixed in a new tools version, not
  there.
- **No control:** no tool takes a customer, an account or an address, so nothing checks that a call is for
  the right one, that the customer asked for it, or that a person confirmed it.

### 3. One customer's data reaching another

- **At run time:** no control, and no code: there are no sessions, no stored conversations and no logs of
  customers.
- **Through training:** personal data in training text can be learned and repeated to someone else. On
  `main` no v9 source is approved, so `model/policy_gate.py`, `require_approved_data`, refuses every v9
  corpus, and `model/build_v9_english.py` has no privacy filter. Pull request #31 (not merged) adds one
  (`private_data`: e-mail addresses, phone numbers, URLs, IP addresses, ID-like numbers;
  `customer_address`: a customer's own street address), applied to OASST2 and Taskmaster-1 only, not to
  ABCD, MultiWOZ or the books; its OASST2 review found a private person's username the filter does not
  catch, and OASST2 stays pending for it.
- **In the repository:** [POLICY.md](POLICY.md) (Open) records a personal e-mail address in 11 commits on
  two branches that are not `main`.

### 4. Training data that is poisoned, contaminated with benchmark text, or holds personal data

- **Enters:** the dataset downloads (`model/build_v9_english.py`, `pin` and `build`) and the corpus file
  `train.py` reads.
- **Now, the bytes:** `model/datasets.lock.json` records each v9 source's revision and the SHA-256 of every
  file (for the books, also each catalog record); `build_v9_english.py`, `_kept` and `_verified`, refuse any
  other bytes. `train.py` calls `policy_gate.require_approved_data` before it reads the corpus, a tokenizer
  or a parent checkpoint: the corpus must hash to the run file's, every record's source must be `approved`
  in the lock, and a reused tokenizer or a parent checkpoint must be the run file's.
- **Now, benchmark text:** `model/check_v9_overlap.py` reports exact overlaps between a corpus and the
  public benchmark files, with the limits its docstring states (a paraphrase is not found).
  `model/test_datasets.py`, `test_no_training_script_uses_unreviewed_benchmark_text`, fails if a training
  script reads the benchmark files. Text from the private benchmark is not checked on `main`; pull request
  #32 (not merged) makes `policy_gate.py run-file` and `train.py` refuse a corpus holding its fingerprints.
- **Personal data:** as in threat 3.
- **No control, the content:** a hash shows the bytes are the ones the owner reviewed, not that they are
  clean. A source written by the public (OASST2) can hold planted text; only the owner's review and the
  sample audit GPT advised (POLICY.md) look at it. Pull request #33 leaves open, for the owner, whether the
  v9 builder should drop texts that teach or urge murder, theft or taking away a person's freedom.

### 5. Unsafe loading of a checkpoint

- **Enters:** `.pt` files from a Modal volume (`model/rescore.sh`, `modal volume get`) or a training folder,
  read by `model/generate.py`, `load`, `model/train.py` (`--resume`, `--finetune-from`) and `model/v7.py`,
  `v8.py`, `v8b.py`. A `.pt` file is a pickle, and unpickling can run code.
- **Now:** every `torch.load` passes `weights_only=True`, which reads tensors and plain data only.
  `model/test_security.py`, `CheckpointLoadingTests`, fails if a `torch.load` lacks it or a module imports
  `pickle`, `dill`, `cloudpickle`, `joblib` or `shelve`. Tracked Python files, a notebook's code cells (read
  together, in order, as one namespace) and shell heredocs whose body parses as Python are parsed: an alias
  such as `import torch as t` is followed, a name bound by several imports is read as each, and a `torch.load`
  imported by name (`from torch import load`, `import *`), assigned or passed on instead of called fails. All
  shell text (shell scripts, the YAML of the CI workflow, and a notebook cell's `!` and `%` lines and `%%`
  cells) is also searched by name for `torch.load(` and `torch.serialization.load(`, each call's arguments read
  with Python's tokenizer so that a comment or string is not an argument (a call it cannot read fails), and for
  `import` and `from` of those modules; outside a parsed heredoc, an alias in shell text is not followed.
  With `weights_only=True` passed explicitly, the environment variable
  `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD` cannot turn it off (torch 2.8.0, `torch/serialization.py`, `load`).
  Before torch 2.6.0, `weights_only=True` could still run code (CVE-2025-32434, GHSA-53q9-r3pm-6pq6); CI,
  the Modal images, RESCORE.md and CLAUDE.md install torch 2.8.0 (model/README.md's record of the v0 run
  installs an unpinned torch). A parent checkpoint's hash is checked against the run file before it is
  loaded (`require_approved_data`); a resumed checkpoint must carry the run file's hash, checked after
  loading. `generate.load` checks the tokenizer's
  hash against the one the checkpoint records, when it records one, before SentencePiece reads it.
- **Gaps:** no checkpoint is compared with an expected hash before it is loaded: rescoring records the
  hashes after downloading, and the owner compares them by hand (RESCORE.md). `generate.load` checks the
  tokenizer's SHA-256 against the checkpoint's recorded `tokenizer_sha256`, when the checkpoint records one,
  by reading the tokenizer through its path; SentencePiece then opens that path separately, so a file replaced
  between the two is loaded unchecked, and a checkpoint without `tokenizer_sha256` gets no tokenizer check
  (break test of 6a9df8e, H22). `model/generate.py` is frozen with benchmark v1, so closing this needs a new
  loader version, not a change to the frozen file. `model/rescore_check.py` has the same interval: it checks
  the files' hashes against `files.sha256`, then opens the tokenizer and loads the checkpoint by their paths
  again (`_run_checkpoint`), so the checkpoints folder must not change during a check. `model/vast_v7.sh` and
  `model/Aidal.ipynb` use the platform's own torch, but both are records of old runs that refuse to train
  now: the notebook stops at its pinned commit, which has no `policy_gate.py`, and both run `v7.py`, which
  stops in `policy_gate.refuse_historical`. Each string constant in a tracked Python file is read as shell
  text too, since `subprocess` or `exec` may run it, but Python code built at run time (a string joined with
  `+`, `str.join` or a format) is not read.

### 6. Secrets in the repository or in logs

- **The secrets:** a Modal token (`modal token new` writes it to `.modal.toml`), an optional Hugging Face
  token, the owner's GitHub login. No code in this repository reads a token; the tools' own clients do.
- **Now:** `model/test_security.py`, `CredentialTests`, fails if a tracked file holds a GitHub, Hugging
  Face or Modal token or a private key, if a tracked file has a credential file's name (`.modal.toml`,
  `.env`, `.netrc`, `.git-credentials`, SSH keys, `.pem` in any case, Hugging Face's `token` files), or if a notebook keeps
  outputs (`model/Modal.ipynb`'s sign-in cell prints a link and a code). On 28 December 2026 the patterns of
  then found nothing in the 366 commits reachable from the 42 branches and 37 pull request heads on GitHub,
  none of the 26 committed versions of a notebook held outputs, and no credential file name was ever
  committed: `git clone --no-checkout https://github.com/StepenkoAnatoli/Aidal a && git -C a fetch
  origin '+refs/pull/*/head:refs/pull/*/head' '+refs/heads/*:refs/remotes/origin/*'`, then `credentials`
  over every blob, `notebook_outputs` over every notebook and `credential_file` over every path of every
  commit `git -C a rev-list --all` lists (the break test of 1da422d, `ce_h27_counts.py . a`; the script is
  `break-test/2026-12-27-1da422d/ce_h27_counts.py` on the branch `break-test/counterexamples` at commit
  `57b0e0d`, not in this tree). Those patterns lacked six of the credential file names `CREDENTIAL_FILES`
  holds now (`id_dsa`, `id_ecdsa384_sk`, `id_ecdsa_sk`, `id_ed25519_sk`, `id_mldsa44_ed25519`,
  `id_mldsa87_p384`), PGP and PuTTY private keys, a `.pem` name in another case and UTF-16 or 32 text without
  a byte order mark. On 29 December 2026 the three scans, with the patterns `model/test_security.py` holds
  now (all 15 names of `CREDENTIAL_FILES`), found nothing in the 263 commits reachable from `6a9df8e`, the
  head of pull request 37 (1306 paths, 2898 blobs, 26 notebook versions); the other branches and pull
  request heads on GitHub were not scanned again, as that needs the network (the break test of 6a9df8e,
  H17; the script is `break-test/2026-12-29-6a9df8e/h17_count.py` on the branch `break-test/counterexamples`).
  GitHub's secret scanning and push protection are on.
- **Logs:** the sign-in cell prints only the modal.com link and the code line; the Modal launchers print
  the workspace name and, in `modal_v8.py` and `modal_v8b.py`, its billed and metered costs; `train.py`
  prints no environment value. That was read in the code, not tested.
- **Gaps:** the patterns cover those four formats only, and the scan covers files, not pull request
  comments or issues.

### 7. The supply chain

| What | Pinned by hash | Not pinned |
| --- | --- | --- |
| v9 datasets | Revision and SHA-256 of every file (`model/datasets.lock.json`), checked before a build | The content (threat 4) |
| Models | Aidal is trained from scratch and takes no outside weights (POLICY.md section 1) | The optional search models (`search/neural.cjs`: `Xenova/all-MiniLM-L6-v2`, `Xenova/bge-reranker-base`) download by name with no revision; `search/vectors.cjs`, `modelFingerprint`, keys cached vectors by the weights' hash but compares it with no expected value. `general/model-ab.cjs` loads whatever model file it is given. Reference tools only: not in CI, not in training |
| Python packages | Nothing | Versions only: CI (torch 2.8.0 from the PyTorch CPU index, sentencepiece 0.2.1, openpyxl 3.1.5, modal 1.7.1), the Modal images (torch 2.8.0, sentencepiece 0.2.1, huggingface_hub 0.36.0, pyarrow 21.0.0). Their dependencies float. No lock file |
| Node packages | Nothing | CI installs none. The optional `npm install --no-save @huggingface/transformers@4` and `node-llama-cpp@3` name a major version only |
| GitHub Actions | Nothing | `actions/checkout@v4`, `actions/setup-node@v4`, `actions/setup-python@v5`: tags their owners can move |
| This repository, in the notebooks | A commit, checked after checkout (`Modal.ipynb`, `Aidal.ipynb`) | |

### 8. CI that runs untrusted code

- **Enters:** a pull request, including one from a fork, runs `.github/workflows/offline.yml`: the tests run
  whatever code the pull request changes.
- **Now:** the workflow runs on `pull_request` and on pushes to `main`. For a fork's pull request, GitHub
  passes no secrets and gives a read-only token ("Events that trigger workflows", docs.github.com). The
  workflow sets `permissions: contents: read`, checks out with `persist-credentials: false` and uses no
  secret. `model/test_security.py`, `WorkflowTests`, fails if a workflow adds a `pull_request_target` or
  `workflow_run` trigger, a secret (`secrets` in any case: secret names "Are case insensitive when
  referenced", E-20, and whether the context name is too is not established; or `github.token`, "functionally
  equivalent to the `GITHUB_TOKEN` secret", E-03, or the whole `github` context, as `toJSON(github)` reads it,
  which holds `github.token`; E-nn are the evidence rows in
  `docs/research/2026-12-28-1da422d-break-test-external-facts/`, read 28 December 2026, which is on the
  branch `break-test/2026-12-27-1da422d` at commit `4629a66`, not in this tree), a permission other
  than `read`, `none` or `read-all` (quoted or not, in a flow or block mapping, top-level or a job's),
  a `uses` value that is not a one-line action reference, a step `shell` other than `bash` or `sh` (GitHub
  runs `shell: python` as Python: E-01 and E-02 of the external facts of the break test of 6a9df8e, kept in
  `docs/research/2026-12-29-6a9df8e-break-test-external-facts/` on the branch
  `break-test/2026-12-29-6a9df8e-facts`, not in this tree; this check reads run text as shell only), a
  reusable workflow from
  another repository (its steps are not here to read), or a checkout step (`actions/checkout` in any case,
  also under a path) whose own `with` does not set `persist-credentials: false`. It reads the YAML line by line,
  with no parser (CI installs none): a `#` inside quotes or a block scalar does not start a comment, and a line
  inside a multi-line quoted string or a block scalar is not read as a key. Some shapes it cannot read fail the
  test (a permissions flow mapping split over lines, a `with` given by an alias); it is not a full YAML reader.
- **Gaps:** the actions and the Python packages are pinned by tag and version, not by hash (threat 7), and
  `main` is not protected, so a push to it needs neither CI nor review. Who may push was not checked.

## Open gaps, ranked

1. **A tool that acts has no controls, because none exists yet.** Before the first refund, address change
   or message: take the customer from the signed-in session, never from the model's arguments; allow each
   product only its own actions; have a person confirm anything that cannot be undone or that touches a
   person's safety; record every call. A design for the products, and the place the owner's first rule
   applies first.
2. **Personal data in training text.** Merge pull request #31's filter (the owner's decision), extend it to
   ABCD and MultiWOZ before either is approved, close its known miss (usernames), and keep the manual sample
   audit.
3. **Prompt injection is neither controlled nor measured.** Items in the security benchmark (direction E),
   and gap 1's rules, since a 12.6M-parameter model that follows instructions cannot be the control (a
   judgement, not measured).
4. **Text of the private benchmark is not checked on `main`.** Pull request #32, the owner's merge.
5. **`main` has no branch protection.** A rule that requires the checks before a merge: a setting, the
   owner's.
6. **The supply chain is pinned by version, not by hash.** A hash-locked requirements file for the CI and
   Modal installs (`pip install --require-hashes`), the actions pinned by commit with someone to update them
   (Dependabot is off), and a `revision` for the two search models.
7. **Checkpoints are loaded before their hash is checked.** Commit the expected hashes and compare them in
   `rescore.sh` before the benchmarks load the files. `weights_only=True` limits what a bad file can do.
8. **`tools.py`'s four contract gaps** (threat 2). A new tools version, before any product uses `tools.py`
   to run its tools.
9. **The credential scan knows four formats.** Whether to turn on GitHub's non-provider patterns is the
   owner's setting.

## Not in scope at 12.6M

C and D, declined by the owner at 12.6M parameters. B (checklists) is planned after A and E. E, the
security benchmark, is built in the private Aidal-Benchmark repository, not here.
