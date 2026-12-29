"""H13: test_the_parent_loaded_is_the_parent_checked cannot tell "the bytes loaded are the bytes checked" from
"re-hashed by path, then loaded by path".

python3 -I ce_h13_parent_swap_mutant.py <tree root>      (needs torch and sentencepiece: CI's second job)
Copies the tree's model/ three times into a temporary directory: unchanged, M1 (train.py re-hashes the parent by
path, then torch.load opens the path again) and M2 (no re-check: torch.load opens the path). In each, in a
subprocess, it runs the test method directly, then a probe that swaps the parent file just before train.py's own
torch.load (patching torch.load, the symbol train.py calls) and records whether the loaded parent is the checked
one. REPRODUCED when the test passes M1 while the probe shows M1 loads a parent that was never checked.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(os.path.abspath(sys.argv[1]))
ORIG = '''        with open(args.finetune_from, "rb") as f:  # read once, so the bytes loaded are the bytes checked
            parent = f.read()
        if hashlib.sha256(parent).hexdigest() != run.get("parent_sha256"):
            raise SystemExit("Stop: the parent checkpoint changed after it was checked against the run file")
        ft = torch.load(io.BytesIO(parent), map_location="cpu", weights_only=True)
'''
MUTANTS = {
    "unchanged": ORIG,
    "M1 re-hash by path, load by path": '''        if file_sha256(args.finetune_from) != run.get("parent_sha256"):
            raise SystemExit("Stop: the parent checkpoint changed after it was checked against the run file")
        ft = torch.load(args.finetune_from, map_location="cpu", weights_only=True)
''',
    "M2 no re-check, load by path": '''        ft = torch.load(args.finetune_from, map_location="cpu", weights_only=True)
''',
}
RUNNER = r'''
import contextlib, io, json, os, sys, tempfile, unittest
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from unittest.mock import patch
import torch, train
from test_policy_gate import approved_toy_run, write_records
out, sink = {}, io.StringIO()
suite = unittest.defaultTestLoader.loadTestsFromName(
    "test_resume.CudaRngTests.test_the_parent_loaded_is_the_parent_checked")
with contextlib.redirect_stdout(sink):
    res = unittest.TextTestRunner(stream=sink, verbosity=0).run(suite)
out["test"] = "pass" if res.testsRun == 1 and res.wasSuccessful() else "fail"
with tempfile.TemporaryDirectory() as tmp:
    corpus = write_records(Path(tmp) / "text.jsonl")
    argv = lambda name, *extra: ["train.py", "--out", tmp, "--run", "test", "--name", name, "--corpus", str(corpus),
                                 "--ctx", "8", "--layers", "1", "--dim", "16", "--vocab-size", "320", "--steps", "2",
                                 *extra]
    with contextlib.redirect_stdout(sink), approved_toy_run(tmp, corpus), patch.object(sys, "argv", argv("parent")), \
            patch("train.os.cpu_count", return_value=1):
        train.main()
    parent = Path(tmp) / "parent.pt"
    checked = torch.load(parent, map_location="cpu", weights_only=True)
    other = dict(checked, val_loss=-1.0)
    real, loads = torch.load, []
    def swap_then_load(f, *a, **k):
        if not loads:
            torch.save(other, parent)  # after every check train.py makes, just before its own load
        result = real(f, *a, **k)
        loads.append(result.get("val_loss") if isinstance(result, dict) else None)
        return result
    with contextlib.redirect_stdout(sink), approved_toy_run(tmp, corpus, finetune_from=parent), \
            patch.object(sys, "argv", argv("child", "--finetune-from", str(parent))), \
            patch("train.os.cpu_count", return_value=1), patch.object(train.torch, "load", swap_then_load):
        try:
            train.main()
            out["probe"] = "trained"
        except SystemExit:
            out["probe"] = "stopped"
    out["loads"] = len(loads)
    out["loaded_is_checked"] = bool(loads) and loads[0] == checked["val_loss"]
print(json.dumps(out))
'''

tmp = Path(tempfile.mkdtemp(prefix="ce_h13_"))
results = {}
try:
    runner = tmp / "runner.py"
    runner.write_text(RUNNER, encoding="utf-8")
    for i, (variant, block) in enumerate(MUTANTS.items()):
        model = tmp / f"v{i}" / "model"
        shutil.copytree(root / "model", model, ignore=shutil.ignore_patterns("__pycache__", "build", "build-v*", "cache"))
        src = (model / "train.py").read_text(encoding="utf-8")
        if ORIG not in src:
            print("PROBE DEFECT: train.py no longer holds the parent-loading block this probe mutates")
            sys.exit(2)
        (model / "train.py").write_text(src.replace(ORIG, block), encoding="utf-8")
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": os.environ.get("HOME", str(tmp)),
               "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TMPDIR": str(tmp)}
        run = subprocess.run([sys.executable, "-I", str(runner), str(model)], capture_output=True, env=env, cwd=tmp,
                             timeout=600)
        last = run.stdout.decode().strip().split("\n")[-1] if run.stdout.strip() else ""
        if run.returncode != 0 or not last.startswith("{"):
            print(f"PROBE DEFECT: {variant}: runner exit {run.returncode}; stderr tail: "
                  f"{run.stderr.decode(errors='replace')[-300:]!r}")
            sys.exit(2)
        results[variant] = json.loads(last)
finally:
    shutil.rmtree(tmp)

u, m1, m2 = (results[k] for k in MUTANTS)
summary = "; ".join(f"{k}: test {v['test']}, swap at load -> {v['probe']}, loaded parent is the checked one "
                    f"{v['loaded_is_checked']} ({v['loads']} load)" for k, v in results.items())
# controls: the unchanged code passes the test and loads the checked parent; M2, which drops the check, fails the test
controls_hold = u["test"] == "pass" and u["loaded_is_checked"] and m2["test"] == "fail" and not m2["loaded_is_checked"]
if not controls_hold:
    print(f"PROBE DEFECT: a control did not hold: {summary}")
    sys.exit(2)
if m1["test"] == "pass" and not m1["loaded_is_checked"]:
    print(f"REPRODUCED: the test passes M1, which loads an unchecked parent: {summary}")
    sys.exit(1)
print(f"NOT REPRODUCED: {summary}")
sys.exit(0)
