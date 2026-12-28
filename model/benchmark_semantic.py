#!/usr/bin/env python3
"""The semantic layer of the benchmark fingerprint gate (model/BENCHMARK_FINGERPRINTS.md): a corpus record
close in meaning to an Aidal-Benchmark text (a paraphrase, a negation, a quotation inside other text, a text
split across two fields) goes to the owner's review queue. It does not refuse: an embedding model cannot
tell a leaked item from an ordinary text on the same subject, so a person decides.

The benchmark is private, and this repository may hold none of its text, its paraphrases or their
embeddings. Aidal-Benchmark writes its texts to a private file (`python -m aidalbench fingerprints --out FP
--semantic-texts TEXTS`); `embed` turns them into a private embeddings file, which the owner pins by hash in
benchmark-fingerprints.lock.json with the model, the weights' hash, the counts and the calibrated threshold.
`check_corpus` embeds every window of every corpus record with the same model and lists the records whose best
cosine against any benchmark vector is at or above the pin's threshold, by line number, ID hash, score and the
benchmark text's ID (a hash prefix): no text. policy_gate.py run-file runs it itself (Codex's review of 71ca7bf:
a report file read from disk could be written by hand), and the run file records the threshold, the model and
the count flagged. `scan` writes the same list to a report, for calibration and by hand; run-file reads none.

The model is multilingual-e5-small, int8, through Transformers.js (benchmark_embed.cjs, as
general/bakeoff.cjs ran it), read from a local folder and hashed. Standard library only on this side.

  npm install --no-save @huggingface/transformers@4
  python3 model/benchmark_semantic.py embed --texts TEXTS --models DIR --out EMBEDDINGS
  python3 model/benchmark_semantic.py scan --embeddings EMBEDDINGS --models DIR CORPUS --out REPORT
      [--threshold T] [--scores-out SCORES]
"""
import base64
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import benchmark_fingerprints as bf

HERE = Path(__file__).resolve().parent
EMBEDDINGS_FORMAT = "aidal-benchmark-embeddings/1"
SCAN_FORMAT = "aidal-semantic-scan/1"
TEXTS_FORMAT = "aidal-benchmark-texts/1"
MODEL = "Xenova/multilingual-e5-small"  # ONNX copy of intfloat/multilingual-e5-small, MIT (general/BAKEOFF.md)
DTYPE = "q8"
PREFIX = "query: "  # both sides: the e5 card's prefix for symmetric similarity
POOLING = "mean"
# the files Transformers.js reads for this model and dtype; their hashes are the weights' fingerprint
MODEL_FILES = ("config.json", "tokenizer.json", "tokenizer_config.json", "onnx/model_quantized.onnx")
# the code that turns text into vectors with them: this file's hash, and the versions benchmark_embed.cjs says it
# loaded (break test of a714e75, H7: the weights alone were bound, and an edit to the cjs moved scores unseen)
EMBED_JS = HERE / "benchmark_embed.cjs"
RUNTIME = ("transformers_js_version", "onnxruntime_node_version")
WINDOW = 32  # words (whitespace-separated) a window holds; longer texts are windowed
STRIDE = 16  # words between the starts of two windows, so any 17 consecutive words are whole in one window
MIN_WORDS = 8  # a benchmark text, or a corpus string on its own, of fewer words is not embedded
# a corpus string's whitespace token longer than LONG characters (text written without spaces: Chinese, Japanese,
# Thai) is windowed by characters too, CHAR_WINDOW every CHAR_STRIDE, after the word windows, which stay as they
# were (break test of a714e75, H12: such text had no window and was never scored)
LONG = 24
CHAR_WINDOW = 64
CHAR_STRIDE = 32
BATCH = 64
# a record's score, as the report and the scores file give it and as it is compared with the threshold: the
# calibration counts the scores file's, so the scan flags on the same rounded value (break test of a714e75, H9)
DECIMALS = 4


def spans(n, size=WINDOW, stride=STRIDE):
    """The windows over n words: [(start, end)], the last ending at n."""
    if n <= 0:
        return []
    if n <= size:
        return [(0, n)]
    starts = list(range(0, n - size + 1, stride))
    if starts[-1] + size < n:
        starts.append(n - size)
    return [(a, a + size) for a in starts]


def record_windows(r):
    """The windows of a corpus record, as [(where, text)], distinct: each string of MIN_WORDS words or more on its
    own ("string i", its place among the record's strings), and the record's strings of two words or more joined in
    order, the windows of which span two of them ("joined"), so a text split across two fields (two turns) is
    whole in one window; then the windows of characters of each token longer than LONG ("string i, characters")."""
    toks = [s.split() for s in bf._strings(r)]
    out = {}
    for i, t in enumerate(toks):
        if len(t) >= MIN_WORDS:
            for a, b in spans(len(t)):
                out.setdefault(" ".join(t[a:b]), f"string {i}")
    seq, owner = [], []
    for i, t in enumerate(toks):
        if len(t) >= 2:
            seq += t
            owner += [i] * len(t)
    for a, b in spans(len(seq)):
        if owner[a] != owner[b - 1]:
            out.setdefault(" ".join(seq[a:b]), "joined")
    for i, t in enumerate(toks):
        for w in t:
            if len(w) > LONG:
                for a, b in spans(len(w), CHAR_WINDOW, CHAR_STRIDE):
                    out.setdefault(w[a:b], f"string {i}, characters")
    return [(where, text) for text, where in out.items()]


def benchmark_windows(texts):
    """The windows Aidal embeds of the benchmark's texts file: each text of MIN_WORDS words or more (by the
    fingerprint rules' word count), windowed like a corpus string, named by the text's ID and the window's
    number."""
    out = []
    for t in texts["texts"]:
        if t["words"] < MIN_WORDS:
            continue
        toks = t["text"].split()
        for j, (a, b) in enumerate(spans(len(toks))):
            out.append((f"{t['id']}/{j}", " ".join(toks[a:b])))
    return out


def weights_sha256(models, model=MODEL):
    """The fingerprint of the model's files in the folder `models`: the SHA-256 of each file of MODEL_FILES, by
    its path."""
    root = Path(models) / model
    h = hashlib.sha256()
    for rel in MODEL_FILES:
        p = root / rel
        if not p.is_file():
            raise SystemExit(f"Stop: {p} is missing: the semantic layer reads {model} from a local folder only "
                             "(download it once with Transformers.js; BENCHMARK_FINGERPRINTS.md).")
        h.update(rel.encode("utf-8") + b"\0" + bytes.fromhex(bf.sha256_file(p)) + b"\0")
    return h.hexdigest()


class NodeModel:
    """benchmark_embed.cjs as a child process: embed(texts) gives unit vectors (bytes of float32), best(texts) each
    text's best cosine against an embeddings file's vectors and the index of that vector."""

    def __init__(self, models, embeddings=None, model=MODEL, dtype=DTYPE, threads=None, expect_sha256=None):
        node = shutil.which("node")
        if not node:
            raise SystemExit("Stop: the semantic layer needs Node.js (benchmark_embed.cjs).")
        cmd = [node, str(EMBED_JS), "score" if embeddings else "embed", "--models", str(models),
               "--model", model, "--dtype", dtype] + (["--embeddings", str(embeddings)] if embeddings else []) \
            + (["--threads", str(threads)] if threads else []) \
            + (["--embeddings-sha256", expect_sha256] if expect_sha256 else [])
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        line = self.p.stdout.readline()  # its first line, once the model is loaded: the versions it loaded
        if not line:
            raise SystemExit(f"Stop: benchmark_embed.cjs stopped (exit {self.p.wait()}); its message is above.")
        try:
            got = json.loads(line).get("runtime")
        except (ValueError, AttributeError):
            got = None
        if not (isinstance(got, dict) and all(isinstance(got.get(k), str) and got[k] for k in RUNTIME)):
            self.close()
            raise SystemExit("Stop: benchmark_embed.cjs did not say which Transformers.js and onnxruntime-node it loaded.")
        self.runtime = {k: got[k] for k in RUNTIME}

    def _ask(self, texts):
        # ASCII, with JSON escapes: a lone surrogate, which json.loads accepts in a record and the fingerprint layer
        # reads as a space, cannot be written as UTF-8 and stopped the scan (break test of a714e75, H13); Node parses
        # the escapes back into the same string
        self.p.stdin.write(json.dumps({"texts": texts}, ensure_ascii=True) + "\n")
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line:
            raise SystemExit(f"Stop: benchmark_embed.cjs stopped (exit {self.p.wait()}); its message is above.")
        return json.loads(line)

    def embed(self, texts):
        return [base64.b64decode(v) for i in range(0, len(texts), BATCH) for v in self._ask(texts[i:i + BATCH])["vectors"]]

    def best(self, texts):
        out = []
        for i in range(0, len(texts), BATCH):
            got = self._ask(texts[i:i + BATCH])
            out += list(zip(got["scores"], got["index"]))
        return out

    def close(self):
        self.p.stdin.close()
        self.p.wait()
        self.p.stdout.close()


def _read_private(path, what):
    """The bytes of a private file (bf.require_private), read once."""
    path = bf.require_private(path, what)
    try:
        return path, path.read_bytes()
    except OSError as e:
        raise SystemExit(f"Stop: {what} cannot be read ({e}).")


# a texts file's kinds: a bank string, an item's strings joined, a rendered prompt (break test of a714e75, H2: text
# only a prompt holds was in no layer but the exact one)
KINDS = ("string", "item", "prompt")


def load_texts(path):
    """The benchmark's texts file (aidal-benchmark-texts/1), private: its data and the SHA-256 of its bytes."""
    path, raw = _read_private(path, "the benchmark texts file")
    try:
        data = json.loads(raw.decode("utf-8"))
    except ValueError as e:
        raise SystemExit(f"Stop: the benchmark texts file is not JSON ({e}).")
    ok = (isinstance(data, dict) and data.get("format") == TEXTS_FORMAT and isinstance(data.get("texts"), list)
          and isinstance(data.get("bank_sha256"), str) and bf.HEX.fullmatch(data["bank_sha256"])
          and all(isinstance(t, dict) and isinstance(t.get("id"), str) and isinstance(t.get("text"), str)
                  and type(t.get("words")) is int and t.get("kind") in KINDS for t in data["texts"]))
    if not ok:
        raise SystemExit(f"Stop: {path} is not a benchmark texts file ({TEXTS_FORMAT}).")
    return data, hashlib.sha256(raw).hexdigest()


def embeddings_file(texts, texts_sha256, weights, vectors, ids, dim, code):
    """The embeddings file's object: the vectors of the benchmark's windows and what made them (`code`: the
    embed_cjs_sha256 and RUNTIME fields)."""
    return {"format": EMBEDDINGS_FORMAT, "model": MODEL, "dtype": DTYPE, "prefix": PREFIX, "pooling": POOLING,
            "weights_sha256": weights, "embed_cjs_sha256": code["embed_cjs_sha256"],
            **{k: code[k] for k in RUNTIME}, "dim": dim, "count": len(ids), "window": {"words": WINDOW, "stride": STRIDE},
            "min_words": MIN_WORDS, "bank_sha256": texts["bank_sha256"], "texts_sha256": texts_sha256,
            "splits": texts.get("splits"), "ids": ids, "vectors": base64.b64encode(b"".join(vectors)).decode("ascii")}


# what an embeddings file says of itself, and its pin entry must say too
DESCRIBED = ("model", "dtype", "prefix", "pooling", "weights_sha256", "embed_cjs_sha256", *RUNTIME, "dim", "count",
             "window", "min_words", "bank_sha256", "texts_sha256")


def load_embeddings(path):
    """The embeddings file at `path`, checked: private (outside every repository, one link), of this format, model
    and windowing, its vectors whole and of unit length. Returns (description, vectors as one bytes object,
    file_sha256). Its pin is checked where it is used (scan: the threshold; policy_gate: approved)."""
    path, raw = _read_private(path, "the benchmark embeddings file")
    try:
        data = json.loads(raw.decode("utf-8"))
        vectors = base64.b64decode(data["vectors"], validate=True) if isinstance(data, dict) else b""
    except (ValueError, KeyError, TypeError) as e:
        raise SystemExit(f"Stop: the benchmark embeddings file cannot be read ({e}).")
    want = {"format": EMBEDDINGS_FORMAT, "model": MODEL, "dtype": DTYPE, "prefix": PREFIX, "pooling": POOLING,
            "window": {"words": WINDOW, "stride": STRIDE}, "min_words": MIN_WORDS}
    problems = [k for k, v in want.items() if data.get(k) != v]
    dim, count, ids = data.get("dim"), data.get("count"), data.get("ids")
    if not (type(dim) is int and dim > 0 and type(count) is int and count > 0 and isinstance(ids, list)
            and len(ids) == count and all(isinstance(i, str) and i for i in ids) and len(vectors) == 4 * dim * count):
        problems.append("dim, count, ids and vectors")
    for key in ("weights_sha256", "embed_cjs_sha256", "bank_sha256", "texts_sha256"):
        if not (isinstance(data.get(key), str) and bf.HEX.fullmatch(data[key])):
            problems.append(key)
    problems += [key for key in RUNTIME if not (isinstance(data.get(key), str) and data[key])]
    if not problems:
        import array
        flat = array.array("f")
        flat.frombytes(vectors)
        if sys.byteorder != "little":
            flat.byteswap()
        for j in range(count):
            norm = math.sqrt(sum(x * x for x in flat[j * dim:(j + 1) * dim]))
            if not abs(norm - 1) < 1e-3:
                problems.append(f"vector {j} is not of unit length")
                break
    if problems:
        raise SystemExit(f"Stop: {path} is not a benchmark embeddings file this gate can use ({EMBEDDINGS_FORMAT}, "
                         f"{MODEL} {DTYPE}, windows of {WINDOW} words every {STRIDE}): " + "; ".join(problems) + ".")
    return {k: data[k] for k in DESCRIBED + ("splits", "ids")}, vectors, hashlib.sha256(raw).hexdigest()


def scan(corpus, emb, emb_sha256, scorer, threshold, weights, scores_out=None):
    """The report of a corpus: every record whose best window scores at or above `threshold` against the
    benchmark's vectors (scorer.best), by line, ID hash, score, the benchmark window's ID and where in the record
    the window is. `scores_out` (calibration): a file to write each record's best score to, by line."""
    flagged, records, windows = [], 0, 0
    h = hashlib.sha256()
    pending = []  # (line, id_sha256, [(where, text)])
    out = open(scores_out, "w", encoding="utf-8", newline="\n") if scores_out else None

    def flush():
        nonlocal windows
        texts = [t for _, _, ws in pending for _, t in ws]
        answers = scorer.best(texts) if texts else []
        for score, index in answers:
            # a cosine of unit vectors (to the 1e-3 load_embeddings allows) is from -1 to 1, to rounding, and names a
            # benchmark vector: a failure of the model must stop the scan, not read as no match (break test of
            # a714e75, H14)
            if not (type(score) in (int, float) and math.isfinite(score) and abs(score) <= 1 + 2e-3
                    and type(index) is int and 0 <= index < len(emb["ids"])):
                raise SystemExit(f"Stop: the model scored a window {score!r} against benchmark vector {index!r}, which "
                                 "a cosine of the embeddings file's vectors cannot be; the scan is not complete.")
        got = iter(answers)
        windows += len(texts)
        for line, rid, ws in pending:
            scored = [(next(got), where) for where, _ in ws]
            top = max(scored, key=lambda x: x[0][0], default=None)
            if out and top:
                out.write(json.dumps({"line": line, "score": round(top[0][0], DECIMALS)}) + "\n")
            if top and round(top[0][0], DECIMALS) >= threshold:
                (score, index), where = top
                flagged.append({"line": line, "id_sha256": rid, "score": round(score, DECIMALS),
                                "bench": emb["ids"][index], "where": where,
                                "windows": sum(1 for (s, _), _ in scored if round(s, DECIMALS) >= threshold)})
        pending.clear()

    with open(corpus, "rb") as f:
        for number, raw in enumerate(f, 1):
            h.update(raw)
            line = raw.decode("utf-8")
            if not line.strip():
                continue
            records += 1
            try:
                r = json.loads(line)
            except ValueError:
                r = None
            if not isinstance(r, dict):
                r = {"id": None, "text": line}
            pending.append((number, bf.id_sha256(r.get("id")), record_windows(r)))
            if sum(len(ws) for _, _, ws in pending) >= 4 * BATCH:
                flush()
    flush()
    if out:
        out.close()
    return {"format": SCAN_FORMAT, "corpus_sha256": h.hexdigest(), "records": records, "windows": windows,
            "embeddings_sha256": emb_sha256, "model": emb["model"], "dtype": emb["dtype"], "weights_sha256": weights,
            "window": emb["window"], "min_words": emb["min_words"], "bank_sha256": emb["bank_sha256"],
            "threshold": threshold, "flagged": flagged}


def check_corpus(corpus, embeddings, models, corpus_sha256, bank_sha256, threads=None, *, benchmark_commit):
    """For policy_gate.py run-file: the semantic scan of `corpus`, run here at the threshold of the embeddings
    file's pin, and its review-queue entries; or a stop. The embeddings file must be one the pin approves and
    describes, made from the bank the fingerprint export names, its pin naming the benchmark commit the export's
    pin names (`benchmark_commit`), and the model in `models` the one it was made with; benchmark_embed.cjs checks
    it reads the bytes hashed here."""
    emb, _, emb_sha256 = load_embeddings(embeddings)
    entry = bf.pinned_embeddings(emb_sha256)
    problems = []
    if entry is None:
        problems.append(f"it is not pinned in {bf.PIN_PATH.name}")
    elif entry.get("status") != "approved":
        problems.append(f"its pin in {bf.PIN_PATH.name} is {entry.get('status')!r}, not approved")
    else:
        problems += [f"its pin's {k} is not the file's" for k in DESCRIBED if entry.get(k) != emb[k]]
        t = entry.get("threshold")
        if not (isinstance(t, (int, float)) and not isinstance(t, bool) and 0 < t <= 1):
            problems.append("its pin names no threshold")
        # break test of a714e75, H4: one bank hash names exports of several benchmark commits, whose texts differ
        if entry.get("benchmark_commit") != benchmark_commit:
            problems.append("its pin names another benchmark commit than the fingerprint export's pin")
    if emb["bank_sha256"] != bank_sha256:
        problems.append("it was made from another benchmark bank than the fingerprint export's")
    weights = weights_sha256(models)
    if weights != emb["weights_sha256"]:
        problems.append("the model in the models folder is not the one it was made with (weights hash)")
    if bf.sha256_file(EMBED_JS) != emb["embed_cjs_sha256"]:
        problems.append("benchmark_embed.cjs is not the one it was made with (its hash)")
    if problems:
        raise SystemExit(f"Stop: the benchmark embeddings file {embeddings} cannot be used: " + "; ".join(problems) + ".")
    model = NodeModel(models, embeddings=embeddings, threads=threads, expect_sha256=emb_sha256)
    try:
        if model.runtime != {k: emb[k] for k in RUNTIME}:
            raise SystemExit(f"Stop: the benchmark embeddings file {embeddings} cannot be used: it was made with "
                             f"Transformers.js {emb['transformers_js_version']} and onnxruntime-node "
                             f"{emb['onnxruntime_node_version']}, and benchmark_embed.cjs loaded Transformers.js "
                             f"{model.runtime['transformers_js_version']} and onnxruntime-node "
                             f"{model.runtime['onnxruntime_node_version']}.")
        report = scan(corpus, emb, emb_sha256, model, entry["threshold"], weights)
    finally:
        model.close()
    if report["corpus_sha256"] != corpus_sha256:
        raise SystemExit("Stop: the corpus changed while it was checked; check it again.")
    record = {"embeddings_sha256": emb_sha256,
              **{k: report[k] for k in ("model", "dtype", "weights_sha256", "window", "min_words", "bank_sha256",
                                        "threshold", "corpus_sha256", "records", "windows")},
              # break test of a714e75, H10: every field the pin was compared on here, so train.py compares them too
              **{k: emb[k] for k in DESCRIBED},
              "benchmark_commit": entry["benchmark_commit"], "splits": emb["splits"], "flagged": len(report["flagged"])}
    return record, [{"layer": "semantic", **m} for m in report["flagged"]]


def _write(data, out):
    """Write JSON to a new file beside `out`, then move it into place."""
    fd, tmp = tempfile.mkstemp(prefix=".semantic-", dir=os.path.dirname(os.path.abspath(out)))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write("\n")
        os.replace(tmp, out)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def main():
    import argparse
    ap = argparse.ArgumentParser(description="The semantic layer of the benchmark fingerprint gate.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("embed", help="embed the benchmark's texts file into a private embeddings file")
    e.add_argument("--texts", required=True, help="the file `python -m aidalbench fingerprints --semantic-texts` wrote")
    e.add_argument("--models", required=True, help=f"a folder holding {MODEL}")
    e.add_argument("--out", required=True, help="the embeddings file, outside every repository")
    e.add_argument("--threads", type=int, help="the model's CPU threads (default: the runtime's)")
    s = sub.add_parser("scan", help="score every window of a corpus against the benchmark's embeddings")
    s.add_argument("--embeddings", required=True)
    s.add_argument("--models", required=True)
    s.add_argument("--out", required=True, help="the report (calibration and by hand: run-file scans itself)")
    s.add_argument("--threshold", type=float, help="calibration only (default: the pin's)")
    s.add_argument("--scores-out", help="calibration only: each record's best score, by line")
    s.add_argument("--threads", type=int, help="the model's CPU threads (default: the runtime's)")
    s.add_argument("corpus")
    a = ap.parse_args()
    if a.cmd == "embed":
        bf.require_private(a.out, "the benchmark embeddings file", must_exist=False)
        texts, texts_sha256 = load_texts(a.texts)
        weights = weights_sha256(a.models)
        wins = benchmark_windows(texts)
        if not wins:
            raise SystemExit(f"Stop: no benchmark text has {MIN_WORDS} words or more.")
        code = bf.sha256_file(EMBED_JS)
        model = NodeModel(a.models, threads=a.threads)
        vectors = model.embed([t for _, t in wins])
        model.close()
        dim = len(vectors[0]) // 4
        _write(embeddings_file(texts, texts_sha256, weights, vectors, [i for i, _ in wins], dim,
                               {"embed_cjs_sha256": code, **model.runtime}), a.out)
        print(f"embeddings: {len(wins)} windows of {sum(t['words'] >= MIN_WORDS for t in texts['texts'])} benchmark "
              f"texts, {dim} dimensions, {MODEL} {DTYPE}, weights {weights[:12]}")
        return
    for out, what in ((a.out, "the semantic scan report"), (a.scores_out, "the semantic scores")):
        if out:  # they name the corpus records close to benchmark text
            bf.require_private(out, what, must_exist=False)
    emb, _, emb_sha256 = load_embeddings(a.embeddings)
    weights = weights_sha256(a.models)
    if weights != emb["weights_sha256"]:
        raise SystemExit("Stop: the model in --models is not the one the embeddings were made with (weights hash).")
    threshold = a.threshold
    if threshold is None:
        entry = bf.pinned_embeddings(emb_sha256) or {}
        threshold = entry.get("threshold")
        if not isinstance(threshold, (int, float)):
            raise SystemExit(f"Stop: the embeddings file's pin in {bf.PIN_PATH.name} names no threshold; calibrate "
                             "(BENCHMARK_FINGERPRINTS.md) or pass --threshold for a calibration run.")
    code = bf.sha256_file(EMBED_JS)
    model = NodeModel(a.models, embeddings=a.embeddings, threads=a.threads, expect_sha256=emb_sha256)
    report = scan(a.corpus, emb, emb_sha256, model, threshold, weights, scores_out=a.scores_out)
    model.close()
    report.update({"embed_cjs_sha256": code, **model.runtime})  # what scored it (calibration and by hand: recorded)
    _write(report, a.out)
    print(f"{len(report['flagged'])} of the {report['records']} corpus records for review ({report['windows']} windows, "
          f"threshold {threshold}, embeddings {emb_sha256[:12]})")


if __name__ == "__main__":
    main()
