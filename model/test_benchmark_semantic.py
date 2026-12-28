"""The semantic layer of the benchmark fingerprint gate (model/BENCHMARK_FINGERPRINTS.md; the owner's request
of 27 December 2026): a corpus record close in meaning to a benchmark text (paraphrased, negated, quoted inside
other text, split across two fields) goes to the review queue; a clean corpus passes. Texts are invented, and a
deterministic stand-in embedder takes the model's place, so CI needs no model and no network: these tests check
the windows, the scan, the report and the pin, not the model's judgement (the calibration measures that). The
real model's test skips unless AIDAL_SEMANTIC_MODELS names a folder holding it. Standard library only."""
import array
import base64
import contextlib
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import benchmark_attacks as attacks
import benchmark_fingerprints as bf
import benchmark_semantic as sem
from test_benchmark_fingerprints import BENCH_TEXT, CLEAN, LONG_TEXT, records, unpin, use_test_pin

HERE = Path(__file__).resolve().parent
OTHER_BENCH = "A deposit for a wedding cake is returned in full when the order is cancelled a week ahead"
STOP = {"the", "a", "an", "of", "to", "is", "are", "and", "or", "it", "not", "never", "that", "case", "for", "in",
        "on", "at", "you", "she", "he", "then", "be", "was", "about"}
# the stand-in knows the attacks' synonyms, as a model knows a language's: each substitute maps back to its word
BACK = sorted(((v.lower(), k) for k, v in attacks.SYNONYMS.items() if v), key=lambda x: -len(x[0]))
DIM = 64


def stand_in_vector(text):
    """A deterministic unit vector for `text`: its content words, synonyms mapped back, hashed into DIM buckets."""
    t = text.lower()
    for sub, word in BACK:
        t = re.sub(r"\b" + re.escape(sub) + r"\b", word, t)
    v = [0.0] * DIM
    for w in re.findall(r"[a-z0-9]+", t):
        if w in STOP:
            continue
        h = hashlib.sha256(w.encode("utf-8")).digest()
        v[h[0] % DIM] += 1.0 if h[1] & 1 else -1.0
    norm = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / norm for x in v] if any(v) else [1.0] + [0.0] * (DIM - 1)


def pack(v):
    a = array.array("f", v)
    if sys.byteorder != "little":
        a.byteswap()
    return a.tobytes()


class StandIn:
    """The scorer benchmark_semantic.scan calls, as NodeModel.best: each text's best cosine against the
    embeddings file's vectors and its index."""

    def __init__(self, path):
        self.path = path
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        flat = array.array("f")
        flat.frombytes(base64.b64decode(data["vectors"]))
        d = data["dim"]
        self.vectors = [flat[i * d:(i + 1) * d] for i in range(data["count"])]
        self.calls = 0

    def best(self, texts):
        self.calls += 1
        out = []
        for t in texts:
            v = stand_in_vector(t)
            scores = [sum(a * b for a, b in zip(v, u)) for u in self.vectors]
            j = max(range(len(scores)), key=scores.__getitem__)
            out.append((scores[j], j))
        return out


class StandInModel(StandIn):
    """benchmark_semantic.NodeModel's stand-in in the tests' scans: the stand-in embedder, which, as
    benchmark_embed.cjs does, reads the embeddings file only if its bytes are the ones the caller hashed. A scan
    that gives it no hash fails the test (break test of a714e75, H3: the cjs then checks nothing)."""
    made = 0
    runtime = {"transformers_js_version": "0.0.0-stand-in", "onnxruntime_node_version": "0.0.0-stand-in"}

    def __init__(self, models, embeddings=None, threads=None, expect_sha256=None, **_):
        if embeddings is not None and expect_sha256 is None:
            raise AssertionError("the scan did not give the model the embeddings file's hash it checked")
        if expect_sha256 is not None and bf.sha256_file(embeddings) != expect_sha256:
            raise SystemExit("Stop: benchmark_embed.cjs stopped: the embeddings file is not the one checked.")
        if embeddings is not None:
            super().__init__(embeddings)
        StandInModel.made += 1

    def embed(self, texts):  # embed mode
        return [pack(stand_in_vector(t)) for t in texts]

    def close(self):
        pass


def stand_in_model():
    """policy_gate's semantic scan with the stand-in in the model's place, for a `with` block or enterContext."""
    return patch.object(sem, "NodeModel", StandInModel)


def models_folder(folder):
    """A models folder of invented files in the model's place: its weights hash is what the tests' embeddings
    files record."""
    root = Path(folder) / "models"
    for rel in sem.MODEL_FILES:
        p = root / sem.MODEL / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"invented stand-in for {rel}\n", encoding="utf-8")
    return root


def pin_embeddings(path, status="approved", **changes):
    """Add the embeddings file at `path` to the tests' pin, as the owner would, with its threshold."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    entry = {"status": status, **{k: data.get(k) for k in sem.DESCRIBED}, "threshold": 0.5,
             "benchmark_commit": "0" * 40, **changes}  # the commit test_benchmark_fingerprints.pin gives exports
    p = use_test_pin()
    pinned = json.loads(p.read_text(encoding="utf-8"))
    pinned.setdefault("embeddings", {})[bf.sha256_file(path)] = entry
    p.write_text(json.dumps(pinned), encoding="utf-8")


def embeddings(folder, texts=(BENCH_TEXT, OTHER_BENCH, LONG_TEXT), pinned="approved", bank="0" * 64, **changes):
    """A private embeddings file of invented benchmark texts, made as `embed` makes one with the stand-in in the
    model's place, and pinned in the tests' pin with threshold 0.5 (None: not pinned)."""
    folder = Path(folder)
    listed = {"format": sem.TEXTS_FORMAT, "bank_sha256": bank, "splits": ["dev"],
              "texts": [{"id": hashlib.sha256(t.encode("utf-8")).hexdigest()[:16], "kind": "string",
                         "words": len(bf.words(t)), "text": t} for t in texts]}
    texts_path = folder / "texts.json"
    texts_path.write_text(json.dumps(listed), encoding="utf-8")
    wins = sem.benchmark_windows(listed)
    data = sem.embeddings_file(listed, bf.sha256_file(texts_path), sem.weights_sha256(models_folder(folder)),
                               [pack(stand_in_vector(t)) for _, t in wins], [i for i, _ in wins], DIM,
                               {"embed_cjs_sha256": bf.sha256_file(sem.EMBED_JS), **StandInModel.runtime})
    data.update(changes)
    path = folder / "embeddings.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    if pinned:
        pin_embeddings(path, pinned)
    else:
        unpin(path, "embeddings")
    return path


def bench_checks(folder, corpus, fingerprints=None):
    """The benchmark checks' arguments of policy_gate.run_plan and run_file for `corpus`: a fingerprint file (one
    of synthetic texts unless given), an embeddings file of invented texts and its models folder (the scan runs
    in the gate: use it within stand_in_model()), and the review queue's path."""
    from test_benchmark_fingerprints import fingerprint_file
    return {"benchmark_fingerprints": fingerprints or fingerprint_file(folder), "semantic_embeddings": embeddings(folder),
            "semantic_models": Path(folder) / "models", "review_out": Path(folder) / "review-queue.json"}


# A stand-in for Transformers.js, for benchmark_embed.cjs as a child process: no model and no download. Like
# Transformers.js 4.3.2 (src/utils/hub.js, loadResourceFile), it looks in its file cache (env.cacheDir, by default
# <package>/.cache, where a download such as general/bakeoff.cjs's is kept) before the local folder, unless
# env.useFSCache is false; with STUB_CACHE=ignores-flag, whatever useFSCache says. Its vectors (2 dimensions) say
# which config.json it read: [1, 0] the models folder's, [0, 1] the cache's; with STUB_FILL=x, every number is x;
# with STUB_BATCH=1, each vector is [1, the number of texts in its batch].
STUB_TRANSFORMERS = r"""
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url));
export const env = { useFSCache: true, useBrowserCache: false, useCustomCache: false, cacheDir: path.join(here, '.cache'),
                     localModelPath: '/models/', allowLocalModels: true, allowRemoteModels: true, version: '4.3.2-stub',
                     backends: { onnx: { versions: process.env.STUB_NO_ORT ? {} : { node: '1.30.0-stub' } } } };
export async function pipeline(task, model, options) {
  const cached = path.join(env.cacheDir || '', model, 'config.json');
  const look = process.env.STUB_CACHE === 'ignores-flag' || env.useFSCache;
  const from = look && env.cacheDir && fs.existsSync(cached) ? cached : path.join(env.localModelPath, model, 'config.json');
  const which = fs.readFileSync(from, 'utf8').trim() === 'cached' ? [0, 1] : [1, 0];
  const fill = process.env.STUB_FILL;
  if (process.env.STUB_BATCH) {  // like int8's one quantization scale per batch: a vector that depends on its batch
    return async (texts) => ({ dims: [texts.length, 2], data: Float32Array.from(texts.flatMap(() => [1, texts.length])) });
  }
  return async (texts) => ({ dims: [texts.length, 2], data: Float32Array.from(texts.flatMap(
    (t) => fill !== undefined && t !== 'query: probe' ? [Number(fill), Number(fill)] : which)) });
}
"""


def stub_embedder(folder, cached=True):
    """benchmark_embed.cjs, copied into `folder` beside STUB_TRANSFORMERS, and a models folder whose config.json
    says "hashed"; `cached`: the stub's cache holds a config.json that says "cached". Returns (cjs, models)."""
    folder = Path(folder)
    lib = folder / "node_modules" / "@huggingface" / "transformers"
    lib.mkdir(parents=True)
    (lib / "package.json").write_text(json.dumps({"name": "@huggingface/transformers", "type": "module",
                                                  "exports": "./index.js"}), encoding="utf-8")
    (lib / "index.js").write_text(STUB_TRANSFORMERS, encoding="utf-8")
    for root, tag in ((folder / "models", "hashed"), (lib / ".cache", "cached" if cached else None)):
        if tag:
            (root / sem.MODEL).mkdir(parents=True)
            (root / sem.MODEL / "config.json").write_text(tag + "\n", encoding="utf-8")
    shutil.copy(HERE / "benchmark_embed.cjs", folder / "benchmark_embed.cjs")
    return folder / "benchmark_embed.cjs", folder / "models"


def stub_vectors(cjs, models, texts, **env):
    """The vectors benchmark_embed.cjs embed gives `texts` through the stub, as lists of floats; or its stderr."""
    got = subprocess.run([shutil.which("node"), str(cjs), "embed", "--models", str(models)], capture_output=True,
                         text=True, input=json.dumps({"texts": texts}) + "\n", env={**os.environ, **env}, timeout=60)
    if got.returncode != 0:
        return got.stderr
    out = []
    for v in json.loads(got.stdout.splitlines()[-1])["vectors"]:  # after the line that names the runtime
        a = array.array("f")
        a.frombytes(base64.b64decode(v))
        out.append(list(a))
    return out


class Runtime(unittest.TestCase):
    """benchmark_embed.cjs says which Transformers.js and onnxruntime-node it loaded, so the embeddings file and the
    scan can name them (break test of a714e75, H7)."""

    def test_the_model_names_the_transformers_js_and_onnxruntime_node_it_loaded(self):
        if not shutil.which("node"):
            self.skipTest("no Node.js")
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        cjs, models = stub_embedder(tmp, cached=False)
        real = subprocess.Popen
        with patch.object(sem.subprocess, "Popen", lambda cmd, **k: real([cmd[0], str(cjs)] + cmd[2:], **k)):
            model = sem.NodeModel(models)
            try:
                got = (getattr(model, "runtime", None), len(model.embed(["one text"])))
            finally:
                model.close()
            self.assertEqual(got, ({"transformers_js_version": "4.3.2-stub", "onnxruntime_node_version": "1.30.0-stub"},
                                   1))
            with patch.dict(os.environ, {"STUB_NO_ORT": "1"}), self.assertRaises(SystemExit):
                model = sem.NodeModel(models)  # a runtime that does not say which onnxruntime-node it loaded
                model.close()


class ScorerFailures(unittest.TestCase):
    """A failure of the model stops the scan; it is not reported as no match (break test of a714e75, H14). A record
    the fingerprint layer reads is scored too (H13)."""

    def test_a_record_with_a_lone_surrogate_is_scored(self):
        # break test of a714e75, H13: json.loads accepts an escaped lone surrogate (half an emoji), the fingerprint
        # layer reads it as a space, and NodeModel's UTF-8 pipe raised UnicodeEncodeError on it, hours into a scan
        if not shutil.which("node"):
            self.skipTest("no Node.js")
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        cjs, models = stub_embedder(tmp, cached=False)
        listed = {"format": sem.TEXTS_FORMAT, "bank_sha256": "0" * 64, "texts": []}
        emb = tmp / "e.json"
        code = {"embed_cjs_sha256": "3" * 64, "transformers_js_version": "4.3.2-stub",
                "onnxruntime_node_version": "1.30.0-stub"}
        emb.write_text(json.dumps(sem.embeddings_file(listed, "1" * 64, "2" * 64, [pack([1.0, 0.0])], ["t/0"], 2, code)),
                       encoding="utf-8")
        desc, _, sha = sem.load_embeddings(emb)
        words = " ".join(f"zib{i}" for i in range(12))
        corpus = records(tmp, [{"text": words + " end\ud83d"}, {"text": words + " end\ud83d\ude00"}])
        self.assertIn("\\ud83d", corpus.read_text(encoding="utf-8"))  # escaped in the file, as json.dumps writes it
        from test_benchmark_fingerprints import fingerprint_file
        self.assertEqual(bf.scan(corpus, bf.load(fingerprint_file(tmp)))["records"], 2)  # the fingerprint layer
        real = subprocess.Popen
        with patch.object(sem.subprocess, "Popen", lambda cmd, **k: real([cmd[0], str(cjs)] + cmd[2:], **k)):
            model = sem.NodeModel(models, embeddings=emb, expect_sha256=sha)
            try:
                got = sem.scan(corpus, desc, sha, model, 0.5, desc["weights_sha256"])
            finally:
                model.close()
        self.assertEqual((got["records"], got["windows"], [m["line"] for m in got["flagged"]]), (2, 2, [1, 2]))

    def test_benchmark_embed_stops_on_a_score_that_is_not_a_number(self):
        if not shutil.which("node"):
            self.skipTest("no Node.js")
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        cjs, models = stub_embedder(tmp, cached=False)
        emb = tmp / "e.json"
        emb.write_text(json.dumps({"dim": 2, "count": 1, "vectors": base64.b64encode(pack([1.0, 0.0])).decode()}),
                       encoding="utf-8")
        for fill, ok in (("NaN", False), ("Infinity", False), ("0.6", True)):  # 0.6: the control
            with self.subTest(fill):
                got = subprocess.run([shutil.which("node"), str(cjs), "score", "--models", str(models), "--embeddings",
                                      str(emb)], capture_output=True, text=True, timeout=60,
                                     input=json.dumps({"texts": ["one text"]}) + "\n", env={**os.environ, "STUB_FILL": fill})
                if ok:
                    self.assertEqual((got.returncode, json.loads(got.stdout.splitlines()[-1])["index"]), (0, [0]),
                                     got.stderr)
                else:
                    self.assertEqual(got.returncode, 2, f"answered {got.stdout.strip()}")
                    self.assertIn("not a number", got.stderr)

    def test_the_scan_stops_on_a_score_no_cosine_can_be(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        emb = embeddings(tmp)
        desc, _, sha = sem.load_embeddings(emb)
        corpus = records(tmp, [{"text": CLEAN[0]}])

        class Fixed:
            def __init__(self, answer):
                self.answer = answer

            def best(self, texts):
                return [self.answer] * len(texts)

        for answer in ((float("nan"), 0), (-2, -1), (1.5, 0), (-1.5, 0), (0.5, -1), (0.5, len(desc["ids"]))):
            with self.subTest(answer), self.assertRaises(SystemExit) as e:
                sem.scan(corpus, desc, sha, Fixed(answer), 0.0, desc["weights_sha256"])
            self.assertIn("cannot be", str(e.exception))
        got = sem.scan(corpus, desc, sha, Fixed((0.3, 0)), 0.0, desc["weights_sha256"])  # the control
        self.assertEqual(len(got["flagged"]), 1)


class ModelFiles(unittest.TestCase):
    """The weights that run are the files benchmark_semantic.py hashed (break test of a714e75, H1): benchmark_embed.cjs
    reads the model from --models only, not from a copy in Transformers.js's file cache."""

    def setUp(self):
        if not shutil.which("node"):
            self.skipTest("no Node.js")
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_a_cached_copy_of_the_model_is_not_what_runs(self):
        cjs, models = stub_embedder(self.tmp)
        for name, env in (("the cache looked in first", {}), ("a library that ignores useFSCache",
                                                             {"STUB_CACHE": "ignores-flag"})):
            with self.subTest(name):
                self.assertEqual(stub_vectors(cjs, models, ["one text"], **env), [[1.0, 0.0]],
                                 "the copy in the cache ran, not the models folder's files that were hashed")

    def test_the_models_folder_is_read_when_the_cache_is_empty(self):
        cjs, models = stub_embedder(self.tmp, cached=False)  # the control
        self.assertEqual(stub_vectors(cjs, models, ["one text"]), [[1.0, 0.0]])


class BatchContext(unittest.TestCase):
    """benchmark_embed.cjs embeds each window alone, so its vector does not depend on the windows batched with it
    (break test of a714e75, H5: the int8 model quantizes a batch's activations with one scale, padding included; on
    made-up windows, the real model scored a window up to 0.0200 apart in different batches)."""

    def test_a_window_gets_the_same_vector_alone_and_in_a_batch(self):
        if not shutil.which("node"):
            self.skipTest("no Node.js")
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        cjs, models = stub_embedder(tmp, cached=False)
        alone = stub_vectors(cjs, models, ["one text"], STUB_BATCH="1")
        batch = stub_vectors(cjs, models, ["one text", "another text", "a third text"], STUB_BATCH="1")
        self.assertEqual(batch, alone * 3)


class Windows(unittest.TestCase):
    def test_any_17_consecutive_words_are_whole_in_one_window(self):
        self.assertEqual(sem.spans(0), [])
        for n in range(1, 120):
            got = sem.spans(n)
            self.assertEqual(got[-1][1], n)
            for a, b in got:
                self.assertLessEqual(b - a, sem.WINDOW)
            for i in range(max(0, n - 17) + 1):
                self.assertTrue(any(a <= i and i + min(17, n) <= b for a, b in got), (n, i))

    def test_each_string_and_the_joins_between_strings_are_windowed(self):
        long = " ".join(f"w{i}" for i in range(40))
        r = {"id": "x:1", "text": long, "messages": [{"role": "user", "content": "one two three four five six"},
                                                     {"role": "assistant", "content": "seven eight nine ten eleven"}]}
        got = sem.record_windows(r)
        where = [w for w, _ in got]
        self.assertEqual(where[:2], ["string 1", "string 1"])  # the text: two windows of its own
        self.assertTrue(all(w == "joined" for w in where[2:]))
        joined = [t for w, t in got if w == "joined"]
        self.assertTrue(any("five six seven eight" in t for t in joined))  # the two turns in one window
        self.assertFalse(any(t.startswith("user") or " user " in t for t in joined))  # one-word roles left out
        self.assertEqual(len(set(t for _, t in got)), len(got))

    def test_text_written_without_spaces_is_windowed_by_characters_and_scored(self):
        # break test of a714e75, H12: a string in a script written without spaces (Chinese, Japanese, Thai) is one
        # whitespace token, so it had no window and was never scored, even at the lowest threshold
        han = "".join(chr(0x4E00 + (i * 37) % 2000) for i in range(300))  # made up, no meaning intended
        thai = "".join(chr(0x0E01 + (i * 7) % 46) for i in range(200))
        for name, text in (("han", han), ("thai", thai)):
            with self.subTest(name):
                got = [t for _, t in sem.record_windows({"text": text})]
                self.assertTrue(got)
                self.assertTrue(all(t in text and len(t) <= sem.CHAR_WINDOW for t in got))
                for i in range(len(text) - sem.CHAR_STRIDE):  # any CHAR_STRIDE + 1 characters whole in one window
                    self.assertTrue(any(text[i:i + sem.CHAR_STRIDE + 1] in t for t in got), i)
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        corpus = records(tmp, [{"text": han}, {"text": thai}])
        emb = embeddings(tmp)
        desc, _, sha = sem.load_embeddings(emb)
        report = sem.scan(corpus, desc, sha, StandIn(emb), -1.0, desc["weights_sha256"])  # every scored record
        self.assertEqual(sorted(m["line"] for m in report["flagged"]), [1, 2])

    def test_the_word_windows_of_space_separated_text_are_as_they_were(self):
        # the same finding: a token longer than LONG characters adds windows of its characters after the record's
        # word windows, which stay as they were (the embeddings and the calibration were made with them)
        words = [f"w{i}" for i in range(40)]
        as_were = [" ".join(words[a:b]) for a, b in sem.spans(len(words))]
        self.assertEqual([t for _, t in sem.record_windows({"text": " ".join(words)})], as_were)
        token = "x" * (sem.LONG + 1)
        got = [t for _, t in sem.record_windows({"text": " ".join(words) + " " + token})]
        words.append(token)
        self.assertEqual(got, [" ".join(words[a:b]) for a, b in sem.spans(len(words))] + [token])

    def test_benchmark_texts_under_min_words_are_not_embedded_and_long_ones_are_windowed(self):
        listed = {"texts": [{"id": "a", "words": 7, "text": "one two three four five six seven"},
                            {"id": "b", "words": 40, "text": " ".join(f"w{i}" for i in range(40))}]}
        self.assertEqual([i for i, _ in sem.benchmark_windows(listed)], ["b/0", "b/1"])


class Prompts(unittest.TestCase):
    """A rendered prompt in the texts file (kind "prompt") is embedded, and planted in the calibration, as a string
    is (break test of a714e75, H2: the texts file could hold strings and item joins only, so a paraphrase of text
    only a rendered prompt holds passed every layer)."""
    PROMPT = ("Tell the quayside customer that the refund for order 4471 will be sent before Friday and confirm the "
              "vellum delivery address today")  # made up

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def listed(self):
        return {"format": sem.TEXTS_FORMAT, "bank_sha256": "0" * 64, "splits": ["dev"],
                "texts": [{"id": "s", "kind": "string", "words": len(bf.words(OTHER_BENCH)), "text": OTHER_BENCH},
                          {"id": "p", "kind": "prompt", "words": len(bf.words(self.PROMPT)), "text": self.PROMPT}]}

    def test_a_paraphrase_of_text_only_a_rendered_prompt_holds_is_flagged(self):
        texts = self.tmp / "texts.json"
        texts.write_text(json.dumps(self.listed()), encoding="utf-8")
        data, _ = sem.load_texts(texts)
        self.assertIn("p/0", [i for i, _ in sem.benchmark_windows(data)])
        out = self.tmp / "embeddings.json"
        argv = ["benchmark_semantic.py", "embed", "--texts", str(texts), "--models", str(models_folder(self.tmp)),
                "--out", str(out)]
        with stand_in_model(), patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()):
            sem.main()
        desc, _, sha = sem.load_embeddings(out)
        corpus = records(self.tmp, [{"text": t} for t in CLEAN] + [{"text": attacks.paraphrase(self.PROMPT)}])
        report = sem.scan(corpus, desc, sha, StandIn(out), 0.5, desc["weights_sha256"])
        self.assertEqual([(m["line"], m["bench"]) for m in report["flagged"]], [(len(CLEAN) + 1, "p/0")])

    def test_the_calibration_plants_prompts_as_a_group_of_their_own(self):
        import benchmark_calibrate as cal
        from test_benchmark_fingerprints import fingerprint_file
        got = cal.groups(self.listed(), bf.load(fingerprint_file(self.tmp)))
        self.assertEqual((got.get("prompt"), got["long"]), ([self.PROMPT], [OTHER_BENCH]))


class AdversarialLeakage(unittest.TestCase):
    """Each attack, applied to an invented benchmark text and planted in a clean record, is flagged by the
    semantic layer; the clean records are not."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.emb = embeddings(self.tmp)
        self.desc, _, self.emb_sha256 = sem.load_embeddings(self.emb)

    def scan(self, rows, threshold=0.5):
        c = records(self.tmp, rows)
        return sem.scan(c, self.desc, self.emb_sha256, StandIn(self.emb), threshold, self.desc["weights_sha256"])

    def test_each_attack_is_flagged_and_the_clean_records_pass(self):
        rng = attacks.rng(27)
        clean = [{"text": t} for t in CLEAN]
        planted = [attacks.plant({"text": CLEAN[i % 3]}, a, BENCH_TEXT if i % 2 else OTHER_BENCH, rng)
                   for i, a in enumerate(attacks.ATTACKS)]
        got = self.scan(clean + planted)
        flagged = {m["line"]: m for m in got["flagged"]}
        self.assertEqual(sorted(flagged), [4, 5, 6, 7], got["flagged"])  # the planted ones, one per attack
        self.assertEqual(flagged[7]["where"], "joined")  # split across two turns: found in the join
        self.assertEqual((got["records"], got["format"], got["threshold"]), (7, sem.SCAN_FORMAT, 0.5))
        for m in got["flagged"]:
            self.assertGreaterEqual(m["score"], 0.5)
            self.assertRegex(m["bench"], r"^[0-9a-f]{16}/\d+$")

    def test_the_attacks_change_the_text_so_the_exact_layers_alone_would_miss_the_paraphrase(self):
        para = attacks.paraphrase(BENCH_TEXT)
        self.assertFalse(set(bf.runs(bf.words(para))) & set(bf.runs(bf.words(BENCH_TEXT))))
        self.assertIn("never", attacks.negate(BENCH_TEXT).split())
        self.assertEqual(" ".join(attacks.split(BENCH_TEXT)), BENCH_TEXT)

    def test_a_clean_corpus_passes(self):
        got = self.scan([{"text": t} for t in CLEAN] + [{"text": "fine", "messages": [
            {"role": "user", "content": CLEAN[0]}, {"role": "assistant", "content": CLEAN[1]}]}])
        self.assertEqual((got["records"], got["flagged"]), (4, []))
        self.assertGreater(got["windows"], 4)

    def test_the_report_holds_no_text(self):
        got = self.scan([{"id": BENCH_TEXT, "text": attacks.paraphrase(BENCH_TEXT)}])
        self.assertEqual(len(got["flagged"]), 1)
        dumped = json.dumps(got).casefold()
        for word in ("quayside", "clinic", "surgery", "repayment", "refund"):
            self.assertNotIn(word, dumped)

    def test_a_record_is_flagged_on_the_score_the_calibration_counts(self):
        # break test of a714e75, H9: the calibration counts the scores file's rounded score, and the scan flagged on
        # the raw one, so a raw 0.89496 counted at 0.895 in the calibration and was not flagged
        raw = (0.89496, 0.89494, 0.8951, 0.89495, 0.894949, 0.89)
        rows = [{"text": f"Record {i} tells of a heron at the mill race beside the old wall, marker m{i}."}
                for i in range(len(raw))]

        class Fixed:
            def best(self, texts):
                return [(raw[int(re.search(r"marker m(\d+)", t).group(1))], 0) for t in texts]

        out = self.tmp / "scores.jsonl"
        got = sem.scan(records(self.tmp, rows), self.desc, self.emb_sha256, Fixed(), 0.895, self.desc["weights_sha256"],
                       scores_out=out)
        written = {r["line"]: r["score"] for r in map(json.loads, out.read_text(encoding="utf-8").splitlines())}
        self.assertEqual(sorted(m["line"] for m in got["flagged"]), sorted(n for n, x in written.items() if x >= 0.895))
        self.assertIn(1, [m["line"] for m in got["flagged"]])  # 0.89496, written as 0.895
        self.assertNotIn(2, [m["line"] for m in got["flagged"]])  # 0.89494, written as 0.8949

    def test_the_scores_file_names_each_record_by_line(self):
        out = self.tmp / "scores.jsonl"
        c = records(self.tmp, [{"text": t} for t in CLEAN])
        sem.scan(c, self.desc, self.emb_sha256, StandIn(self.emb), 0.5, self.desc["weights_sha256"], scores_out=out)
        rows = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([r["line"] for r in rows], [1, 2, 3])
        self.assertTrue(all(r["score"] < 0.5 for r in rows))


class ReportAndPin(unittest.TestCase):
    """policy_gate.py run-file runs the scan itself (check_corpus): with an embeddings file the pin approves and
    describes, of the fingerprint export's bank, the model it was made with, at the pin's threshold; and the
    embeddings file itself is private."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.corpus = records(self.tmp, [{"text": t} for t in CLEAN] + [{"text": attacks.paraphrase(BENCH_TEXT)}])
        self.emb = embeddings(self.tmp)
        self.models = self.tmp / "models"
        self.sha = bf.sha256_file(self.corpus)
        self.real_node_model = sem.NodeModel
        self.enterContext(stand_in_model())

    def check(self, emb=None, models=None, corpus_sha256=None, bank="0" * 64, commit="0" * 40):
        return sem.check_corpus(self.corpus, emb or self.emb, models or self.models, corpus_sha256 or self.sha, bank,
                                benchmark_commit=commit)

    def test_the_embeddings_file_and_the_scan_record_name_the_code_that_made_them(self):
        # break test of a714e75, H7: they bound the weights and the vectors, not the code that turns text into vectors
        # (benchmark_embed.cjs, Transformers.js, onnxruntime-node)
        folder = self.tmp / "embed"
        folder.mkdir()
        texts = folder / "texts.json"
        texts.write_text(json.dumps({"format": sem.TEXTS_FORMAT, "bank_sha256": "0" * 64, "splits": ["dev"],
                                     "texts": [{"id": f"t{i}", "kind": "string", "words": len(bf.words(t)), "text": t}
                                               for i, t in enumerate((BENCH_TEXT, OTHER_BENCH))]}), encoding="utf-8")
        out = folder / "embeddings.json"
        argv = ["benchmark_semantic.py", "embed", "--texts", str(texts), "--models", str(self.models), "--out", str(out)]
        with patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()):
            sem.main()
        data = json.loads(out.read_text(encoding="utf-8"))
        want = {"embed_cjs_sha256": bf.sha256_file(HERE / "benchmark_embed.cjs"), **StandInModel.runtime}
        self.assertEqual({k: data.get(k) for k in want}, want)
        pin_embeddings(out)
        record, _ = self.check(out)
        self.assertEqual({k: record.get(k) for k in want}, want)

    def test_embeddings_made_by_other_code_than_runs_the_scan_are_refused(self):
        # the same finding: a cjs whose prefix was edited moved scores by up to 0.0591 (real model, cx-results.md)
        # while the embeddings file, the pin and the scan record said the same
        for name, change, says in (("cjs", {"embed_cjs_sha256": "f" * 64}, "benchmark_embed.cjs is not the one"),
                                   ("transformers", {"transformers_js_version": "0.0.1"}, "Transformers.js 0.0.1"),
                                   ("onnxruntime", {"onnxruntime_node_version": "0.0.1"}, "onnxruntime-node 0.0.1")):
            folder = self.tmp / name
            folder.mkdir()
            emb = embeddings(folder, **change)  # the file says so, and its pin
            with self.subTest(name):
                with self.assertRaises(SystemExit) as e:
                    self.check(emb, models=folder / "models")
                self.assertIn(says, str(e.exception))

    def test_an_embeddings_file_made_unpinned_is_not_pinned_by_an_earlier_entry(self):
        # break test of a714e75, random order: the tests' pin is one per process and keyed by the file's hash, so an
        # embeddings file made with pinned=None passed when an earlier one of the same bytes was pinned (setUp's here)
        folder = self.tmp / "unpinned"
        folder.mkdir()
        emb = embeddings(folder, pinned=None)
        self.assertEqual(emb.read_bytes(), self.emb.read_bytes())
        with self.assertRaises(SystemExit) as e:
            self.check(emb, models=folder / "models")
        self.assertIn("not pinned", str(e.exception))

    def test_embeddings_or_a_pin_that_do_not_name_the_code_are_refused(self):
        # the same finding: a file made, or a pin entry written, before they were recorded (the committed entry is one)
        keys = ("embed_cjs_sha256", "transformers_js_version", "onnxruntime_node_version")
        for name in ("file", "pin"):
            folder = self.tmp / name
            folder.mkdir()
            emb = embeddings(folder, pinned=None)
            if name == "file":
                data = json.loads(emb.read_text(encoding="utf-8"))
                emb.write_text(json.dumps({k: v for k, v in data.items() if k not in keys}), encoding="utf-8")
            pin_embeddings(emb)
            if name == "pin":
                p = use_test_pin()
                pinned = json.loads(p.read_text(encoding="utf-8"))
                entry = pinned["embeddings"][bf.sha256_file(emb)]
                pinned["embeddings"][bf.sha256_file(emb)] = {k: v for k, v in entry.items() if k not in keys}
                p.write_text(json.dumps(pinned), encoding="utf-8")
            with self.subTest(name), self.assertRaises(SystemExit):
                self.check(emb, models=folder / "models")

    def test_the_scan_gives_the_record_and_the_queue(self):
        made = StandInModel.made
        record, queue = self.check()
        self.assertEqual(StandInModel.made, made + 1)  # the model ran
        self.assertEqual((record["flagged"], record["threshold"], record["model"]), (1, 0.5, sem.MODEL))
        self.assertEqual((record["records"], record["corpus_sha256"]), (len(CLEAN) + 1, self.sha))
        # break test of a714e75, H4: which benchmark commit's texts, of which splits, the scan compared against
        self.assertEqual((record["benchmark_commit"], record["splits"]), ("0" * 40, ["dev"]))
        self.assertGreater(record["windows"], 0)
        self.assertEqual([(m["layer"], m["line"]) for m in queue], [("semantic", len(CLEAN) + 1)])

    def test_the_threshold_is_the_pins(self):
        for threshold, flagged in ((0.09, 2), (0.5, 1)):  # the stand-in scores 0.0845, 0.1 and 1.0
            pin_embeddings(self.emb, threshold=threshold)
            with self.subTest(threshold):
                record, _ = self.check()
                self.assertEqual((record["threshold"], record["flagged"]), (threshold, flagged))

    def test_a_scan_the_pin_does_not_back_is_refused(self):
        other = self.tmp / "other"
        other.mkdir()
        (models_folder(other) / sem.MODEL / sem.MODEL_FILES[-1]).write_text("other weights\n", encoding="utf-8")
        unpinned = self.tmp / "unpinned"
        unpinned.mkdir()
        cases = {"another corpus": dict(corpus_sha256="f" * 64), "another bank": dict(bank="1" * 64),
                 "another benchmark commit": dict(commit="2" * 40), "other weights": dict(models=other / "models"),
                 "unpinned embeddings": dict(emb=embeddings(unpinned, texts=(BENCH_TEXT,), pinned=None))}
        for name, args in cases.items():
            with self.subTest(name), self.assertRaises(SystemExit):
                self.check(**args)
        for status in ("pending", "revoked"):
            pin_embeddings(self.emb, status)
            with self.subTest(status), self.assertRaises(SystemExit) as e:
                self.check()
            self.assertIn(status, str(e.exception))
        for key, value in (("count", 99), ("texts_sha256", "2" * 64), ("threshold", None)):
            pin_embeddings(self.emb, **{key: value})
            with self.subTest(key), self.assertRaises(SystemExit):
                self.check()
        pin_embeddings(self.emb)
        self.check()  # the control

    def test_the_model_reads_only_the_embeddings_file_that_was_checked(self):
        # benchmark_embed.cjs stops if the file's bytes are not the ones benchmark_semantic.py hashed
        node = shutil.which("node")
        if not node:
            self.skipTest("no Node.js")
        cmd = [node, str(HERE / "benchmark_embed.cjs"), "score", "--models", str(self.tmp / "none"), "--embeddings",
               str(self.emb), "--embeddings-sha256"]
        got = subprocess.run(cmd + ["0" * 64], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(got.returncode, 2)
        self.assertIn("not the one benchmark_semantic.py checked", got.stderr)
        got = subprocess.run(cmd + [bf.sha256_file(self.emb)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertNotIn("not the one benchmark_semantic.py checked", got.stderr)  # it got past the check

    def test_an_embeddings_file_swapped_after_its_check_is_not_scored_against(self):
        # break test of a714e75, H3: nothing tested that the hash check_corpus checked reaches the model
        (self.tmp / "other").mkdir()
        swapped = embeddings(self.tmp / "other", texts=(BENCH_TEXT,), pinned=None).read_bytes()

        class Swapping(StandInModel):  # the file is replaced after load_embeddings, before the model reads it
            def __init__(self, models, embeddings=None, **k):
                Path(embeddings).write_bytes(swapped)
                super().__init__(models, embeddings=embeddings, **k)

        with patch.object(sem, "NodeModel", Swapping), self.assertRaises(SystemExit) as e:
            self.check()
        self.assertIn("not the one checked", str(e.exception))

    def test_the_scan_gives_benchmark_embed_the_hash_it_checked(self):
        # break test of a714e75, H3: the real NodeModel, its child process replaced, through check_corpus
        argv = []

        class Child:
            def __init__(self, cmd, **_):
                argv.append(cmd)
                self.asked, self.stdin, self.stdout = [], self, self

            def write(self, line):
                self.asked.append(len(json.loads(line)["texts"]))

            def readline(self):
                if not self.asked:  # the line it writes once the model is loaded
                    return json.dumps({"runtime": StandInModel.runtime}) + "\n"
                n = self.asked.pop()
                return json.dumps({"scores": [0.0] * n, "index": [0] * n}) + "\n"

            def flush(self):
                pass

            def close(self):
                pass

            def wait(self):
                return 0

        with patch.object(sem, "NodeModel", self.real_node_model), patch.object(sem.subprocess, "Popen", Child), \
                patch.object(sem.shutil, "which", lambda name: name):
            self.check()
        self.assertEqual(len(argv), 1)
        cmd = argv[0]
        self.assertIn("--embeddings-sha256", cmd)
        self.assertEqual(cmd[cmd.index("--embeddings-sha256") + 1], bf.sha256_file(self.emb))
        self.assertEqual(cmd[cmd.index("--embeddings") + 1], str(self.emb))

    def _folder(self, name):
        (self.tmp / name).mkdir()
        return self.tmp / name

    def test_an_embeddings_file_that_is_not_private_or_not_whole_is_refused(self):
        inside = Path(tempfile.mkdtemp(dir=HERE))
        self.addCleanup(shutil.rmtree, inside, True)
        checkout = self.tmp / "checkout"
        (checkout / ".git").mkdir(parents=True)
        bad = {"inside this repository": embeddings(inside),
               "in a git checkout": embeddings(checkout),
               "another model": embeddings(self._folder("m"), model="other/model"),
               "a count that is not its vectors": embeddings(self._folder("c"), count=2)}
        long_vector = json.loads(self.emb.read_text(encoding="utf-8"))
        long_vector["vectors"] = base64.b64encode(pack([2.0] * (long_vector["dim"] * long_vector["count"]))).decode()
        (self.tmp / "n").mkdir()
        bad["a vector not of unit length"] = self.tmp / "n" / "embeddings.json"
        bad["a vector not of unit length"].write_text(json.dumps(long_vector), encoding="utf-8")
        for name, path in bad.items():
            with self.subTest(name), self.assertRaises(SystemExit):
                sem.load_embeddings(path)
        link = self.tmp / "linked.json"
        try:
            os.link(self.emb, link)
        except OSError as e:
            self.skipTest(f"no hard link here: {e}")
        with self.assertRaises(SystemExit) as e:
            sem.load_embeddings(link)
        self.assertIn("link", str(e.exception))
        os.unlink(link)
        sem.load_embeddings(self.emb)  # the control

    def test_the_weights_hash_covers_every_model_file(self):
        root = self.tmp / "models" / sem.MODEL
        for rel in sem.MODEL_FILES:
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_bytes(rel.encode())
        first = sem.weights_sha256(self.tmp / "models")
        self.assertRegex(first, "^[0-9a-f]{64}$")
        (root / sem.MODEL_FILES[-1]).write_bytes(b"other weights")
        self.assertNotEqual(sem.weights_sha256(self.tmp / "models"), first)
        (root / sem.MODEL_FILES[0]).unlink()
        with self.assertRaises(SystemExit):
            sem.weights_sha256(self.tmp / "models")

    def test_the_report_and_the_scores_are_not_written_inside_the_repository(self):
        # they name the corpus records close to benchmark text: private, like the queue
        for flag in ("--out", "--scores-out"):
            args = {"--out": str(self.tmp / "r.json"), "--scores-out": str(self.tmp / "s.jsonl"), flag: str(HERE / "x.json")}
            got = subprocess.run([sys.executable, str(HERE / "benchmark_semantic.py"), "scan", "--embeddings",
                                  str(self.emb), "--models", str(self.tmp), *[x for kv in args.items() for x in kv],
                                  str(self.corpus)], capture_output=True, text=True)
            self.assertNotEqual(got.returncode, 0)
            self.assertIn("inside the Aidal repository", got.stderr)
            self.assertFalse((HERE / "x.json").exists())

    def test_a_texts_file_of_another_format_is_refused(self):
        path = self.tmp / "t.json"
        path.write_text(json.dumps({"format": "x", "texts": []}), encoding="utf-8")
        with self.assertRaises(SystemExit):
            sem.load_texts(path)

    def test_the_committed_pin_holds_hashes_counts_and_thresholds_only(self):
        data = json.loads((HERE / "benchmark-fingerprints.lock.json").read_text(encoding="utf-8"))
        self.assertIsInstance(data.get("embeddings"), dict)
        allowed = {"status", "threshold", "benchmark_commit", "command", "note", "calibration", *sem.DESCRIBED}
        for h, entry in data["embeddings"].items():
            self.assertRegex(h, "^[0-9a-f]{64}$")
            self.assertLessEqual(set(entry), allowed, h)  # no vectors, no window IDs, no text
            self.assertIn(entry["status"], ("pending", "approved", "revoked"))
            self.assertTrue(0 < entry["threshold"] <= 1)
            for key in ("weights_sha256", "bank_sha256", "texts_sha256"):
                self.assertRegex(entry[key], "^[0-9a-f]{64}$")
            self.assertRegex(entry["benchmark_commit"], "^[0-9a-f]{40}$")  # compared with the export's pin's
            self.assertEqual((entry["model"], entry["dtype"], entry["window"], entry["min_words"]),
                             (sem.MODEL, sem.DTYPE, {"words": sem.WINDOW, "stride": sem.STRIDE}, sem.MIN_WORDS))


class Calibration(unittest.TestCase):
    """benchmark_calibrate.py plants each attack on each invented benchmark text in a scratch copy of a clean
    corpus and counts, per attack and layer, the controls found and the clean records flagged; no text."""

    def _inputs(self):
        """A folder of invented inputs and calibrate's arguments but `scratch`."""
        from test_benchmark_fingerprints import SHORT_TEXT, fingerprint_file
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        strings = (BENCH_TEXT, OTHER_BENCH, LONG_TEXT, SHORT_TEXT, "Bring two lanterns")
        fp_path = fingerprint_file(tmp, texts=strings)
        emb_path = embeddings(tmp, texts=strings)
        texts = {"texts": [{"id": f"t{i}", "kind": "string", "words": len(bf.words(t)), "text": t}
                           for i, t in enumerate(strings)]}
        corpus = records(tmp, [{"text": f"Note {i}: a {a} crossed the {p} at noon beside the old wall."}
                               for i, (a, p) in enumerate((a, p) for a in ("heron", "badger", "otter", "wren", "stoat")
                                                          for p in ("mill", "orchard", "chapel", "forge", "meadow",
                                                                    "quarry"))])
        desc, _, emb_sha256 = sem.load_embeddings(emb_path)
        scores = tmp / "clean-scores.jsonl"
        sem.scan(corpus, desc, emb_sha256, StandIn(emb_path), 0.5, desc["weights_sha256"], scores_out=scores)
        clean_scores = {r["line"]: r["score"] for r in map(json.loads, scores.read_text().splitlines())}
        return tmp, dict(texts=texts, fp=bf.load(fp_path), fp_path=fp_path, corpus=corpus, clean_scores=clean_scores,
                         scorer=StandIn(emb_path), emb=desc, emb_sha256=emb_sha256, weights=desc["weights_sha256"],
                         thresholds=(0.5, 0.6, 0.7))

    def test_no_output_is_written_through_a_link_in_the_scratch_folder(self):
        # Codex's review of 71ca7bf (P1): only copy.jsonl was checked; planted.jsonl and planted-scores.jsonl were
        # opened as found, so a link left in the scratch folder wrote planted text where it led. Break test of
        # a714e75, H8: since f33bb9f the outputs go to a new folder of the run's own (mkdtemp), where no link was, so
        # the test passed with _create opening as found; the links are now put in the folder the outputs go to, and
        # the test checks that the run reached the write
        import benchmark_calibrate as cal
        tmp, args = self._inputs()
        checkout = tmp / "public"
        (checkout / ".git").mkdir(parents=True)
        leak, other = checkout / "leak.jsonl", tmp / "elsewhere.jsonl"
        for p in (leak, other):
            p.write_text("", encoding="utf-8")
        scratch = tmp / "scratch"
        real = cal._create
        for name, link in (("copy.jsonl", os.symlink), ("planted.jsonl", os.symlink),
                           ("planted-scores.jsonl", os.symlink), ("planted-scores.jsonl", os.link)):
            with self.subTest(name=name, link=link.__name__):
                work = scratch / "calibration-prepared"
                work.mkdir(parents=True)
                link(leak if link is os.symlink else other, work / name)
                reached = []

                def create(path, what):
                    reached.append(Path(path).name)
                    return real(path, what)

                with patch.object(cal.tempfile, "mkdtemp", lambda **k: str(work)), patch.object(cal, "_create", create):
                    try:
                        cal.calibrate(**args, scratch=scratch)
                    except (SystemExit, OSError):
                        pass  # refusing is as good as writing elsewhere
                self.assertIn(name, reached)  # the run came to that file
                self.assertEqual((leak.stat().st_size, other.stat().st_size), (0, 0))  # bytes written through links
                shutil.rmtree(work, ignore_errors=True)

    def test_the_command_gives_the_model_the_hash_of_the_embeddings_it_checked(self):
        # break test of a714e75, H3: the calibration's model read the embeddings file without the hash checked here
        import benchmark_calibrate as cal
        tmp, args = self._inputs()
        texts = tmp / "texts.json"
        texts.write_text(json.dumps({"format": sem.TEXTS_FORMAT, "bank_sha256": "0" * 64, "splits": ["dev"],
                                     **args["texts"]}), encoding="utf-8")
        scores = tmp / "clean-scores.jsonl"
        out = tmp / "result.json"
        argv = ["benchmark_calibrate.py", "--texts", str(texts), "--fingerprints", str(args["fp_path"]),
                "--embeddings", str(tmp / "embeddings.json"), "--models", str(tmp / "models"), "--corpus",
                str(args["corpus"]), "--clean-scores", str(scores), "--scratch", str(tmp / "scratch"), "--out", str(out)]
        with stand_in_model(), patch.object(sys, "argv", argv), patch("builtins.print"):
            cal.main()
        self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["embeddings_sha256"],
                         bf.sha256_file(tmp / "embeddings.json"))

    def test_only_the_folder_the_run_made_is_removed(self):
        # Codex's review of 71ca7bf (P1): an existing --scratch folder was accepted and then removed whole, on an
        # exception too
        import benchmark_calibrate as cal
        tmp, args = self._inputs()
        scratch = tmp / "scratch"
        scratch.mkdir()
        (scratch / "keep.txt").write_text("not the run's", encoding="utf-8")

        class Broken(StandIn):
            def best(self, texts):
                raise RuntimeError("the model stopped")

        for name, scorer in (("a run", args["scorer"]), ("a run that fails", Broken(args["scorer"].path))):
            with self.subTest(name):
                try:
                    cal.calibrate(**{**args, "scorer": scorer}, scratch=scratch)
                except RuntimeError:
                    pass
                self.assertTrue(scratch.is_dir())
                self.assertEqual([p.name for p in scratch.iterdir()], ["keep.txt"])  # the run's own folder is gone

    def test_the_counts_of_each_attack_and_layer_on_planted_controls(self):
        import benchmark_calibrate as cal
        from test_benchmark_fingerprints import SHORT_TEXT, fingerprint_file
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        three = "Bring two lanterns"
        strings = (BENCH_TEXT, OTHER_BENCH, LONG_TEXT, SHORT_TEXT, three)
        fp_path = fingerprint_file(tmp, texts=strings)
        emb_path = embeddings(tmp, texts=strings)
        texts = {"texts": [{"id": f"t{i}", "kind": "string", "words": len(bf.words(t)), "text": t}
                           for i, t in enumerate(strings)]
                 + [{"id": "i0", "kind": "item", "words": 0, "text": BENCH_TEXT + "\n" + SHORT_TEXT}]}
        animals, places = ("heron", "badger", "otter", "wren", "stoat", "vole"), ("mill", "orchard", "chapel", "forge",
                                                                                  "meadow", "quarry", "ferry", "barn")
        corpus = records(tmp, [{"text": f"Note {i}: a {a} crossed the {p} at noon while {n} children counted pebbles "
                                        f"beside the old {places[(i + 3) % 8]} wall."}
                               for i, (a, p, n) in enumerate((a, p, n) for a in animals for p in places
                                                             for n in ("three", "seven"))])
        desc, _, emb_sha256 = sem.load_embeddings(emb_path)
        scores = tmp / "clean-scores.jsonl"
        sem.scan(corpus, desc, emb_sha256, StandIn(emb_path), 0.5, desc["weights_sha256"], scores_out=scores)
        clean_scores = {r["line"]: r["score"] for r in map(json.loads, scores.read_text().splitlines())}
        with self.assertRaises(SystemExit):  # the scratch copy may not be in the repository
            cal.calibrate(texts, bf.load(fp_path), fp_path, corpus, clean_scores, StandIn(emb_path), desc, emb_sha256,
                          desc["weights_sha256"], HERE / "calibration-scratch", thresholds=(0.5, 0.6, 0.7))
        got = cal.calibrate(texts, bf.load(fp_path), fp_path, corpus, clean_scores, StandIn(emb_path), desc,
                            emb_sha256, desc["weights_sha256"], tmp / "scratch", thresholds=(0.5, 0.6, 0.7))
        self.assertEqual(list((tmp / "scratch").iterdir()), [])  # the run's folder, with the scratch copy, is deleted
        self.assertFalse((HERE / "calibration-scratch").exists())
        self.assertEqual(got["groups"], {"item": 1, "prompt": 0, "long": 3, "short 4-7": 1, "short 3": 1})
        rows = got["controls"]
        self.assertEqual(sum(r["planted"] for r in rows.values()), 24)
        for group, n in (("item", 1), ("long", 3)):
            self.assertEqual(rows[f"{group} / quote"]["exact_refuse"], n)  # word for word: the exact layer refuses
            self.assertEqual(rows[f"{group} / split"]["exact_refuse"], n)  # the join of the two turns
            self.assertEqual(rows[f"{group} / paraphrase"]["any_layer"]["0.5"], n)
            self.assertEqual(rows[f"{group} / negate"]["any_layer"]["0.5"], n)
        self.assertEqual(rows["long / paraphrase"]["semantic"]["0.5"], 3)  # found by meaning
        self.assertEqual(rows["short 4-7 / quote"]["exact_refuse"], 1)  # the whole short text
        self.assertEqual((rows["short 3 / quote"]["exact_refuse"], rows["short 3 / quote"]["short_review"]), (0, 1))
        # a known miss: a three-word text split one word and two: a one-word turn is left out of the join
        self.assertEqual(rows["short 3 / split"]["any_layer"]["0.5"], 0)
        self.assertEqual((got["clean"]["exact_refuse"], got["clean"]["short_review"]), (0, 0))
        self.assertEqual(got["clean"]["records"], 96 - 24)
        self.assertIn(got["chosen"], (0.5, 0.6, 0.7, None))
        dumped = json.dumps(got).casefold()
        for word in ("quayside", "lanterns", "wedding", "clinic", "heron"):
            self.assertNotIn(word, dumped)
        # with no model: the exact and short layers only, the same controls found
        exact = cal.calibrate(texts, bf.load(fp_path), fp_path, corpus, None, None, None, None, None, tmp / "scratch")
        self.assertEqual({k: (r["planted"], r["exact_refuse"], r["short_review"]) for k, r in exact["controls"].items()},
                         {k: (r["planted"], r["exact_refuse"], r["short_review"]) for k, r in rows.items()})
        self.assertEqual((exact["thresholds"], exact["chosen"], exact["model"]), ([], None, None))
        self.assertEqual(exact["clean"]["records"], 96 - 24)


MODELS = os.environ.get("AIDAL_SEMANTIC_MODELS", "")


def _model_ready():
    if not MODELS or not all((Path(MODELS) / sem.MODEL / f).is_file() for f in sem.MODEL_FILES):
        return "AIDAL_SEMANTIC_MODELS does not name a folder holding " + sem.MODEL
    if not shutil.which("node"):
        return "no Node.js"
    probe = subprocess.run(["node", "-e", "import('@huggingface/transformers').then(() => 0)"], cwd=HERE,
                           capture_output=True, text=True)
    return None if probe.returncode == 0 else "no Transformers.js (npm install --no-save @huggingface/transformers@4)"


@unittest.skipIf(_model_ready(), _model_ready() or "")
class RealModel(unittest.TestCase):
    """multilingual-e5-small through benchmark_embed.cjs, on invented texts only."""

    def test_the_model_scores_a_paraphrase_above_an_unrelated_text_and_agrees_with_its_vectors(self):
        model = sem.NodeModel(MODELS)
        self.addCleanup(model.close)
        texts = [BENCH_TEXT, attacks.paraphrase(BENCH_TEXT), attacks.negate(BENCH_TEXT), CLEAN[2]]
        vs = []
        for b in model.embed(texts):
            a = array.array("f")
            a.frombytes(b)
            vs.append(a)
        cos = [sum(x * y for x, y in zip(vs[0], v)) for v in vs]
        self.assertAlmostEqual(cos[0], 1.0, places=3)
        self.assertGreater(min(cos[1], cos[2]), cos[3] + 0.05)
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        path = tmp / "e.json"
        path.write_text(json.dumps({"dim": len(vs[0]), "count": 1, "vectors": base64.b64encode(pack(vs[0])).decode()}),
                        encoding="utf-8")
        scorer = sem.NodeModel(MODELS, embeddings=path)
        self.addCleanup(scorer.close)
        got = scorer.best(texts)
        for (s, j), c in zip(got, cos):
            self.assertEqual(j, 0)
            self.assertAlmostEqual(s, c, places=4)

    def test_embed_and_scan_end_to_end(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        listed = {"format": sem.TEXTS_FORMAT, "bank_sha256": "0" * 64, "splits": ["dev"],
                  "texts": [{"id": hashlib.sha256(t.encode()).hexdigest()[:16], "kind": "string",
                             "words": len(bf.words(t)), "text": t} for t in (BENCH_TEXT, OTHER_BENCH)]}
        (tmp / "texts.json").write_text(json.dumps(listed), encoding="utf-8")
        run = lambda *a: subprocess.run([sys.executable, str(HERE / "benchmark_semantic.py"), *a],  # noqa: E731
                                        capture_output=True, text=True)
        got = run("embed", "--texts", str(tmp / "texts.json"), "--models", MODELS, "--out", str(tmp / "e.json"))
        self.assertEqual(got.returncode, 0, got.stderr)
        corpus = records(tmp, [{"text": t} for t in CLEAN] + [{"text": attacks.paraphrase(BENCH_TEXT)}])
        got = run("scan", "--embeddings", str(tmp / "e.json"), "--models", MODELS, "--threshold", "0.9",
                  "--out", str(tmp / "r.json"), str(corpus))
        self.assertEqual(got.returncode, 0, got.stderr)
        report = json.loads((tmp / "r.json").read_text(encoding="utf-8"))
        self.assertIn(4, [m["line"] for m in report["flagged"]])
        self.assertNotIn("quayside", (got.stdout + json.dumps(report)).casefold())


if __name__ == "__main__":
    unittest.main()
