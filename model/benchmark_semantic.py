#!/usr/bin/env python3
"""The semantic layer of the benchmark fingerprint gate (model/BENCHMARK_FINGERPRINTS.md): a corpus record
close in meaning to an Aidal-Benchmark text (a paraphrase, a negation, a quotation inside other text, a text
split across two fields) goes to the owner's review queue. It does not refuse: an embedding model cannot
tell a leaked item from an ordinary text on the same subject, so a person decides.

The benchmark is private, and this repository may hold none of its text, its paraphrases or their
embeddings. Aidal-Benchmark writes its texts to a private file (`python -m aidalbench fingerprints --out FP
--semantic-texts TEXTS`); `embed` turns them into a private embeddings file, which the owner pins by hash in
benchmark-fingerprints.lock.json with the model, the weights' hash, the counts and the calibrated threshold.
`scan` embeds every window of every corpus record with the same model and writes a report: the records whose
best cosine against any benchmark vector is at or above the threshold, by line number, ID hash, score and the
benchmark text's ID (a hash prefix): no text. policy_gate.py run-file reads the report, and the run file records
its hash, the threshold, the model and the count flagged.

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
WINDOW = 32  # words (whitespace-separated) a window holds; longer texts are windowed
STRIDE = 16  # words between the starts of two windows, so any 17 consecutive words are whole in one window
MIN_WORDS = 8  # a benchmark text, or a corpus string on its own, of fewer words is not embedded
BATCH = 64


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
    whole in one window."""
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

    def __init__(self, models, embeddings=None, model=MODEL, dtype=DTYPE, threads=None):
        node = shutil.which("node")
        if not node:
            raise SystemExit("Stop: the semantic layer needs Node.js (benchmark_embed.cjs).")
        cmd = [node, str(HERE / "benchmark_embed.cjs"), "score" if embeddings else "embed", "--models", str(models),
               "--model", model, "--dtype", dtype] + (["--embeddings", str(embeddings)] if embeddings else []) \
            + (["--threads", str(threads)] if threads else [])
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")

    def _ask(self, texts):
        self.p.stdin.write(json.dumps({"texts": texts}, ensure_ascii=False) + "\n")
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
                  and type(t.get("words")) is int and t.get("kind") in ("string", "item") for t in data["texts"]))
    if not ok:
        raise SystemExit(f"Stop: {path} is not a benchmark texts file ({TEXTS_FORMAT}).")
    return data, hashlib.sha256(raw).hexdigest()


def embeddings_file(texts, texts_sha256, weights, vectors, ids, dim):
    """The embeddings file's object: the vectors of the benchmark's windows and what made them."""
    return {"format": EMBEDDINGS_FORMAT, "model": MODEL, "dtype": DTYPE, "prefix": PREFIX, "pooling": POOLING,
            "weights_sha256": weights, "dim": dim, "count": len(ids), "window": {"words": WINDOW, "stride": STRIDE},
            "min_words": MIN_WORDS, "bank_sha256": texts["bank_sha256"], "texts_sha256": texts_sha256,
            "splits": texts.get("splits"), "ids": ids, "vectors": base64.b64encode(b"".join(vectors)).decode("ascii")}


# what an embeddings file says of itself, and its pin entry must say too
DESCRIBED = ("model", "dtype", "prefix", "pooling", "weights_sha256", "dim", "count", "window", "min_words",
             "bank_sha256", "texts_sha256")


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
    for key in ("weights_sha256", "bank_sha256", "texts_sha256"):
        if not (isinstance(data.get(key), str) and bf.HEX.fullmatch(data[key])):
            problems.append(key)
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
        got = iter(scorer.best(texts) if texts else [])
        windows += len(texts)
        for line, rid, ws in pending:
            scored = [(next(got), where) for where, _ in ws]
            top = max(scored, key=lambda x: x[0][0], default=None)
            if out and top:
                out.write(json.dumps({"line": line, "score": round(top[0][0], 4)}) + "\n")
            if top and top[0][0] >= threshold:
                (score, index), where = top
                flagged.append({"line": line, "id_sha256": rid, "score": round(score, 4), "bench": emb["ids"][index],
                                "where": where, "windows": sum(1 for (s, _), _ in scored if s >= threshold)})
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


def check_report(path, corpus_sha256, bank_sha256):
    """For policy_gate.py run-file: the run file's record of the semantic scan at `path` and its review-queue
    entries, or a stop. The report must be of this corpus, made with an embeddings file the pin approves, of the
    benchmark bank the fingerprint export names, with the pin's model, weights, windowing and threshold."""
    try:
        raw = Path(path).read_bytes()
        report = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError) as e:
        raise SystemExit(f"Stop: the semantic scan report cannot be read ({e}).")
    problems = []
    if not isinstance(report, dict) or report.get("format") != SCAN_FORMAT:
        raise SystemExit(f"Stop: {path} is not a semantic scan report ({SCAN_FORMAT}).")
    if report.get("corpus_sha256") != corpus_sha256:
        problems.append("it is the scan of another corpus (its corpus hash is not this corpus's)")
    entry = bf.pinned_embeddings(report.get("embeddings_sha256"))
    if entry is None:
        problems.append(f"its embeddings file is not pinned in {bf.PIN_PATH.name}")
    elif entry.get("status") != "approved":
        problems.append(f"its embeddings file's pin in {bf.PIN_PATH.name} is {entry.get('status')!r}, not approved")
    else:
        for key in ("model", "dtype", "weights_sha256", "window", "min_words", "bank_sha256", "threshold"):
            if report.get(key) != entry.get(key):
                problems.append(f"its {key} is not its embeddings pin's")
        if not (isinstance(entry.get("threshold"), (int, float)) and 0 < entry["threshold"] <= 1):
            problems.append("its embeddings pin names no threshold")
    if report.get("bank_sha256") != bank_sha256:
        problems.append("its embeddings were made from another benchmark bank than the fingerprint export's")
    flagged = report.get("flagged")
    shape = {"line": int, "id_sha256": str, "score": (int, float), "bench": str, "where": str, "windows": int}
    if not (isinstance(flagged, list) and all(isinstance(m, dict) and set(m) == set(shape)
                                              and all(isinstance(m[k], t) for k, t in shape.items()) for m in flagged)):
        problems.append("its flagged records are not line, ID hash, score, benchmark ID, where and windows")
    elif any(m["score"] < (report.get("threshold") or 0) for m in flagged):
        problems.append("it flags a record below its threshold")
    if not (type(report.get("records")) is int and type(report.get("windows")) is int and report["records"] > 0):
        problems.append("its counts of records and windows")
    if problems:
        raise SystemExit(f"Stop: the semantic scan report {path} cannot be used: " + "; ".join(problems) + ".")
    record = {"report_sha256": hashlib.sha256(raw).hexdigest(), "embeddings_sha256": report["embeddings_sha256"],
              **{k: report[k] for k in ("model", "dtype", "weights_sha256", "window", "min_words", "threshold",
                                        "corpus_sha256", "records", "windows")},
              "flagged": len(flagged)}
    return record, [{"layer": "semantic", **m} for m in flagged]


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
    s.add_argument("--out", required=True, help="the report run-file --semantic-scan reads")
    s.add_argument("--threshold", type=float, help="calibration only: not the pin's, so run-file refuses the report")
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
        model = NodeModel(a.models, threads=a.threads)
        vectors = model.embed([t for _, t in wins])
        model.close()
        dim = len(vectors[0]) // 4
        _write(embeddings_file(texts, texts_sha256, weights, vectors, [i for i, _ in wins], dim), a.out)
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
    model = NodeModel(a.models, embeddings=a.embeddings, threads=a.threads)
    report = scan(a.corpus, emb, emb_sha256, model, threshold, weights, scores_out=a.scores_out)
    model.close()
    _write(report, a.out)
    print(f"{len(report['flagged'])} of the {report['records']} corpus records for review ({report['windows']} windows, "
          f"threshold {threshold}, embeddings {emb_sha256[:12]})")


if __name__ == "__main__":
    main()
