"""H3: nothing in the tests checks that the hash benchmark_semantic.py checked reaches benchmark_embed.cjs. Stand-in
probe on scratch copies of the tree's model folder: HEAD, regression A (check_corpus no longer passes
expect_sha256=emb_sha256) and regression B (NodeModel no longer forwards --embeddings-sha256). For each: the guarantee
(the embeddings file swapped after load_embeddings and before the model reads it must stop the run; the command
NodeModel builds; what the real cjs says when given a swapped file), and five named test methods that guard the binding,
each run on its own (not the module or the suite). Usage: python3 -I ce_h3_hash_binding_untested.py <tree root>"""
import json, re, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
from pathlib import Path
tree = Path(sys.argv[1]).resolve()

CHILD = r'''
import io, json, os, shutil, subprocess, sys, tempfile, unittest
sys.dont_write_bytecode = True
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, sys.argv[1])
import benchmark_fingerprints as bf, benchmark_semantic as sem
import test_benchmark_semantic as t
from test_benchmark_fingerprints import BENCH_TEXT, CLEAN, records
out = {}
tmp = Path(tempfile.mkdtemp(prefix="cx-h3c-"))
try:
    corpus = records(tmp, [{"text": c} for c in CLEAN])
    emb = t.embeddings(tmp)
    other = tmp / "other"; other.mkdir()
    swapped_bytes = t.embeddings(other, texts=(BENCH_TEXT,), pinned=None).read_bytes()
    original_sha = bf.sha256_file(emb)

    class Swapping(t.StandInModel):  # the file is replaced between load_embeddings and the model's read
        def __init__(self, models, embeddings=None, **k):
            Path(embeddings).write_bytes(swapped_bytes)
            out["expect_sha256_given"] = k.get("expect_sha256") is not None
            super().__init__(models, embeddings=embeddings, **k)
    with patch.object(sem, "NodeModel", Swapping):
        try:
            sem.check_corpus(corpus, emb, tmp / "models", bf.sha256_file(corpus), "0" * 64)
            out["swap"] = "scored against the swapped file"
        except SystemExit:
            out["swap"] = "stopped"
    # the command NodeModel builds, and what the real cjs says about a swapped file (no model needed: it checks first)
    argv = []
    real = subprocess.Popen
    with patch.object(sem.subprocess, "Popen", lambda cmd, **k: (argv.append(cmd), real(cmd, **k))[1]):
        m = sem.NodeModel(tmp / "none", embeddings=other / "embeddings.json", expect_sha256=original_sha)
        m.p.stdin.close(); m.p.wait()
        err = m.p.stdout.read()
    out["argv_has_flag"] = "--embeddings-sha256" in argv[0]
    p = subprocess.run(argv[0], stdin=subprocess.DEVNULL, capture_output=True, text=True)
    out["cjs_says_hash_differs"] = "not the one benchmark_semantic.py checked" in p.stderr
finally:
    shutil.rmtree(tmp, ignore_errors=True)
tests = {}
import test_policy_gate as g
for cls, name in ((t.ReportAndPin, "test_the_model_reads_only_the_embeddings_file_that_was_checked"),
                  (t.ReportAndPin, "test_the_scan_gives_the_record_and_the_queue"),
                  (t.ReportAndPin, "test_a_scan_the_pin_does_not_back_is_refused"),
                  (g.BenchmarkReviewQueueTests, "test_a_scan_report_cannot_stand_in_for_the_scan"),
                  (g.BenchmarkReviewQueueTests, "test_train_py_refuses_when_the_embeddings_pin_changes")):
    r = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(unittest.TestSuite([cls(name)]))
    tests[name] = "skip" if r.skipped else "pass" if r.wasSuccessful() else "fail"
out["tests"] = tests
print(json.dumps(out))
'''

A = ("model = NodeModel(models, embeddings=embeddings, threads=threads, expect_sha256=emb_sha256)",
     "model = NodeModel(models, embeddings=embeddings, threads=threads)")
B = ('+ (["--embeddings-sha256", expect_sha256] if expect_sha256 else [])', "+ []")

# the tests' references to the binding (static)
refs = {}
for f in sorted((tree / "model").glob("test_*.py")):
    for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        for key in ("expect_sha256", "--embeddings-sha256", "Popen"):
            if key in line:
                refs.setdefault(key, []).append(f"{f.name}:{i}")

work = Path(tempfile.mkdtemp(prefix="cx-h3-"))
try:
    results = {}
    for name, change in (("HEAD", None), ("A", A), ("B", B)):
        copy = work / name / "model"
        shutil.copytree(tree / "model", copy, ignore=shutil.ignore_patterns("__pycache__", "*.ipynb", "v9-english",
                                                                            "eval", "review"))
        if change:
            p = copy / "benchmark_semantic.py"
            s = p.read_text(encoding="utf-8")
            assert s.count(change[0]) == 1, f"regression {name} not applied"
            p.write_text(s.replace(change[0], change[1]), encoding="utf-8")
        got = subprocess.run([sys.executable, "-I", "-c", CHILD, str(copy)], capture_output=True, text=True,
                             timeout=300)
        if got.returncode != 0:
            print(got.stderr[-2000:])
            raise SystemExit(f"PROBE DEFECT: the child for {name} failed")
        results[name] = json.loads(got.stdout.strip().splitlines()[-1])
    for name, r in results.items():
        print(name, json.dumps(r))
    print("tests referring to the binding:", refs)
    head, a, b = results["HEAD"], results["A"], results["B"]
    assert head["swap"] == "stopped" and head["argv_has_flag"] and head["cjs_says_hash_differs"], "control: HEAD broken"
    broken = a["swap"] != "stopped" and not b["argv_has_flag"] and not b["cjs_says_hash_differs"]
    passes = all(v == "pass" for r in (a, b) for v in r["tests"].values())
    if broken and passes:
        print("REPRODUCED: regression A scores against a swapped file and regression B drops the flag (the real cjs then "
              "skips its hash check), yet all five binding tests pass under both: a false pass")
        sys.exit(1)
    print(f"NOT REPRODUCED: guarantee broken under A/B: {broken}; every test passes: {passes}")
finally:
    shutil.rmtree(work, ignore_errors=True)
