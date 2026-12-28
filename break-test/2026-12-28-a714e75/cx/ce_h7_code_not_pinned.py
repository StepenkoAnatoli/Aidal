"""H7: the pin and the run file bind the weights and the vectors, not the code that turns text into vectors. The prefix
and pooling recorded are benchmark_semantic.py's constants; benchmark_embed.cjs applies its own. Probe: an embeddings
file made with the tree's cjs; a corpus scanned (benchmark_semantic.py scan, real model, one thread) with the tree's cjs
and with a scratch copy whose PREFIX is edited ('passage: '); compare what the reports record and the scores. Then the
one test method CI runs on the cjs, on a scratch copy of the tree with that edit. Needs CX_PKG and CX_MODEL.
Usage: python3 -I ce_h7_code_not_pinned.py <tree root>"""
import hashlib, io, json, os, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
from pathlib import Path
tree = Path(sys.argv[1]).resolve()
S = Path(os.environ.get("CX_S", Path(__file__).resolve().parent))  # kept copy: set CX_PKG and CX_MODEL
PKG = Path(os.environ.get("CX_PKG", S / "cx-work/pkg/node_modules"))
MODEL = Path(os.environ.get("CX_MODEL", S / "cx-work/realmodel"))
BENCH = ["The ferry to the island leaves twice a day and the last boat returns at six in the evening",
         "Ask the front desk for a spare key if the room card stops working after midnight"]
CORPUS = ["The island ferry runs two times daily and the final boat comes back at six each evening",
          "If your room card fails late at night the front desk can hand you a spare key",
          "Apples, pears and plums were sold at the county market on a dry and windy Tuesday morning"]
OLD = "const PREFIX = 'query: ';"
NEW = "const PREFIX = 'passage: ';"


def tree_copy(root, edit):
    model_dir = root / "model"
    shutil.copytree(tree / "model", model_dir, ignore=shutil.ignore_patterns("__pycache__", "*.ipynb", "v9-english",
                                                                             "eval", "review"))
    if edit:
        cjs = model_dir / "benchmark_embed.cjs"
        s = cjs.read_text(encoding="utf-8")
        assert s.count(OLD) == 1, "the cjs's prefix line is not where the probe expects it"
        cjs.write_text(s.replace(OLD, NEW), encoding="utf-8")
    return model_dir


def py(model_dir, *args):  # run as a script is run (its folder on sys.path), environment's PYTHON* ignored
    return subprocess.run(["nice", "-n", "19", sys.executable, "-E", "-s", str(model_dir / "benchmark_semantic.py"), *args],
                          capture_output=True, text=True, timeout=240)


tmp = Path(tempfile.mkdtemp(prefix="cx-h7-"))
try:
    os.environ.update(HOME=str(tmp), TMPDIR=str(tmp))
    data = tmp / "data"
    data.mkdir()
    texts = data / "texts.json"
    texts.write_text(json.dumps({"format": "aidal-benchmark-texts/1", "bank_sha256": "0" * 64, "splits": ["dev"],
                                 "texts": [{"id": hashlib.sha256(t.encode()).hexdigest()[:16], "kind": "string",
                                            "words": len(t.split()), "text": t} for t in BENCH]}), encoding="utf-8")
    corpus = data / "corpus.records.jsonl"
    corpus.write_text("".join(json.dumps({"id": f"c:{i}", "text": t}) + "\n" for i, t in enumerate(CORPUS)), encoding="utf-8")
    reports = {}
    for name, edit in (("tree", False), ("edited", True)):
        root = tmp / name
        model_dir = tree_copy(root, edit)
        os.symlink(PKG, root / "node_modules")
        if name == "tree":
            got = py(model_dir, "embed", "--texts", str(texts), "--models", str(MODEL), "--out", str(data / "e.json"),
                     "--threads", "1")
            assert got.returncode == 0, got.stderr[-400:]
        got = py(model_dir, "scan", "--embeddings", str(data / "e.json"), "--models", str(MODEL), "--threshold", "0.5",
                 "--threads", "1", "--out", str(data / f"r-{name}.json"), "--scores-out", str(data / f"s-{name}.jsonl"),
                 str(corpus))
        assert got.returncode == 0, got.stderr[-400:]
        r = json.loads((data / f"r-{name}.json").read_text(encoding="utf-8"))
        scores = [json.loads(x)["score"] for x in (data / f"s-{name}.jsonl").read_text().splitlines()]
        reports[name] = ({k: r[k] for k in ("embeddings_sha256", "model", "dtype", "weights_sha256", "window",
                                            "min_words", "threshold")}, scores, r["windows"])
    emb = json.loads((data / "e.json").read_text(encoding="utf-8"))
    same_record = reports["tree"][0] == reports["edited"][0]
    delta = max(abs(a - b) for a, b in zip(reports["tree"][1], reports["edited"][1]))
    print(f"embeddings file records prefix {emb['prefix']!r}, pooling {emb['pooling']!r}; scan records identical with the "
          f"tree's cjs and the edited one: {same_record}; scores tree {reports['tree'][1]}, edited {reports['edited'][1]} "
          f"(largest change {delta:.4f}); windows {reports['tree'][2]}/{reports['edited'][2]}")
    # the one test method CI runs on the cjs, against a scratch tree with the edit
    child = ("import io, sys, unittest; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); "
             "import test_benchmark_semantic as t; "
             "r = unittest.TextTestRunner(stream=io.StringIO()).run(unittest.TestSuite([t.ReportAndPin("
             "'test_the_model_reads_only_the_embeddings_file_that_was_checked')])); "
             "print('skip' if r.skipped else 'pass' if r.wasSuccessful() else 'fail')")
    ci = {}
    for name in ("tree", "edited"):
        ci_model = tree_copy(tmp / f"ci-{name}", name == "edited")  # no node_modules beside it, as in CI
        got = subprocess.run([sys.executable, "-I", "-c", child, str(ci_model)], capture_output=True, text=True,
                             timeout=120)
        ci[name] = got.stdout.strip().splitlines()[-1] if got.stdout.strip() else "error: " + got.stderr[-200:]
    fields = set(emb) | set(json.loads((tree / "model" / "benchmark-fingerprints.lock.json").read_text())["embeddings"]
                            .popitem()[1])
    code_fields = sorted(f for f in fields if any(w in f for w in ("cjs", "code", "version", "runtime", "package")))
    print(f"CI's cjs test: tree {ci['tree']}, edited {ci['edited']}; fields naming the code or runtime in the embeddings "
          f"file and pin: {code_fields or 'none'}")
    assert ci["tree"] == "pass"
    if same_record and delta >= 0.01 and ci["edited"] == "pass" and not code_fields:
        print(f"REPRODUCED: an edit to the cjs's prefix changes the scores by up to {delta:.4f} while the embeddings file, "
              "the scan record and the pin say the same, and the test CI runs on the cjs still passes")
        sys.exit(1)
    print("NOT REPRODUCED")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
    assert not (PKG / "@huggingface/transformers/.cache").exists(), "the package copy gained a cache"
