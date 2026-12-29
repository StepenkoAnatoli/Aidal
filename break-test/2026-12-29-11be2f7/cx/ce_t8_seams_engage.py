#!/usr/bin/env python3
"""T8 (break test of 11be2f7): the read-rewrite seam (test_hebrew_router_baseline.rewritten_between_reads) and the
open guard (TestSplitStaysOutTests.run_main.guarded_open) patch builtins.open and io.open and never check that they
engaged; where pathlib does not reach io.open, the tests that use them pass vacuously.

Usage: python3 -I ce_t8_seams_engage.py TREE      (run it with each Python the tests may run under: 3.13, 3.14)

On the running Python it shows:
  1. whether Path.read_bytes/read_text reach io.open (a counter patched in), and what the committed helper gives
     for two reads of one file;
  2. for each test that uses a seam, a scratch copy with the regression the test exists to catch (a second read
     by pathlib, or main() reading he-IL.jsonl by pathlib before load_rows): does the test fail with the committed
     seam (it engaged), and does it fail with the seam made a no-op (does anything check that it engaged)?
  3. the same regressions with the second read done by os.open/os.read, against the committed seam (its scope).
REPRODUCED: on this Python a committed seam lets a pathlib regression through (a vacuous pass). The no-op and
os.open results are reported either way. Made-up files only; temporary directories only."""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
TREE = os.path.abspath(sys.argv[1])

OSREAD = '''

def _osread(p):
    import os
    fd = os.open(p, os.O_RDONLY)
    try:
        return os.read(fd, 1 << 30)
    finally:
        os.close(fd)
'''
HF, HR, THR = "hebrew_fertility.py", "hebrew_router_baseline.py", "test_hebrew_router_baseline.py"
LM_OLD = 'raw = {loc: checked_bytes(root, f"data/{loc}.jsonl") if check else'
LM_TWO = 'raw = {loc: (checked_bytes(root, f"data/{loc}.jsonl"), (root / "data" / f"{loc}.jsonl").read_bytes())[1] if check else'
LM_OS = 'raw = {loc: (checked_bytes(root, f"data/{loc}.jsonl"), _osread(str(root / "data" / f"{loc}.jsonl")))[1] if check else'
CO_OLD = "corpus_sha256, english = hashlib.sha256(raw).hexdigest(), english_records(raw)"
CO_TWO = "corpus_sha256, english = hashlib.sha256(raw).hexdigest(), english_records(Path(corpus).read_bytes())"
CO_OS = "corpus_sha256, english = hashlib.sha256(raw).hexdigest(), english_records(_osread(str(corpus)))"
RO_OLD = 'with io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8") as f:  # the lines open() would give\n        for line in filter'
RO_TWO = 'with io.TextIOWrapper(io.BytesIO((root / name).read_bytes()), encoding="utf-8") as f:\n        for line in filter'
RO_OS = 'with io.TextIOWrapper(io.BytesIO(_osread(str(root / name))), encoding="utf-8") as f:\n        for line in filter'
PM_OLD = '**labels(data, json.loads(raw.decode("utf-8")))}'
PM_TWO = '**labels(data, json.loads(PRODUCTS.read_bytes().decode("utf-8")))}'
PM_OS = '**labels(data, json.loads(_osread(str(PRODUCTS)).decode("utf-8")))}'
GD_OLD = "    data = load_rows(args.massive, (args.split,))\n"
GD_TWO = "    Path(args.massive, 'data', 'he-IL.jsonl').read_bytes()\n" + GD_OLD
GD_OS = "    _osread(str(Path(args.massive, 'data', 'he-IL.jsonl')))\n" + GD_OLD
SEAM_OLD = "    real, target, opened = io.open, os.path.realpath(path), []\n"
SEAM_NOOP = "    return contextlib.ExitStack()  # T8: the seam made a no-op\n" + SEAM_OLD
GUARD_OLD = ('            stack.enter_context(patch("builtins.open", guarded_open))\n'
             '            stack.enter_context(patch("io.open", guarded_open))  # what pathlib\'s read_text and open call\n')

CASES = {  # test: (file, old, pathlib regression, os.open regression, which seam)
    "test_hebrew_fertility.HebrewFertilityTests.test_load_massive_parses_the_bytes_it_checked": (HF, LM_OLD, LM_TWO, LM_OS, "rewrite"),
    "test_hebrew_fertility.HebrewFertilityTests.test_candidates_record_the_hash_of_the_corpus_they_trained_on": (HF, CO_OLD, CO_TWO, CO_OS, "rewrite"),
    "test_hebrew_router_baseline.KeywordBaselineTests.test_loader_parses_the_bytes_it_checked": (HR, RO_OLD, RO_TWO, RO_OS, "rewrite"),
    "test_hebrew_router_baseline.KeywordBaselineTests.test_labels_hash_the_product_map_they_use": (HR, PM_OLD, PM_TWO, PM_OS, "rewrite"),
    "test_hebrew_router_baseline.TestSplitStaysOutTests.test_dev_run_loads_no_test_text": (HR, GD_OLD, GD_TWO, GD_OS, "guard"),
}

TESTS = r'''
import json, sys, unittest
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
suite = unittest.defaultTestLoader.loadTestsFromNames(sys.argv[2:])
res = unittest.TestResult()
suite.run(res)
print(json.dumps({"run": res.testsRun, "failed": [t.id() for t, _ in res.failures + res.errors],
                  "errors": [tb.strip().splitlines()[-1].split(":")[0] for _, tb in res.errors],
                  "guard_message": any("read outside load_rows" in tb for _, tb in res.failures),
                  "skipped": [t.id() for t, _ in res.skipped]}))
'''


def edit(model, name, old, new, append=""):
    p = Path(model) / name
    s = p.read_text(encoding="utf-8")
    assert s.count(old) == 1, f"{name}: the text this probe edits is not there once"
    p.write_text(s.replace(old, new) + append, encoding="utf-8")


def run(work, label, test, edits):
    model = Path(work) / label / "model"
    shutil.copytree(Path(TREE) / "model", model)
    for e in edits:
        edit(model, *e)
    with tempfile.TemporaryDirectory() as d:
        drv = Path(d) / "drv.py"
        drv.write_text(TESTS, encoding="utf-8")
        p = subprocess.run([sys.executable, "-I", "-B", str(drv), str(model), test], capture_output=True, text=True,
                           timeout=300, cwd=d)
    r = json.loads(p.stdout.strip().splitlines()[-1])
    assert r["run"] == 1 and not r["skipped"], f"{test} did not run: {r}"
    if r["errors"]:
        return "errors: " + ",".join(r["errors"])
    if r["failed"]:
        return "fails (guard's assertion)" if r["guard_message"] else "fails (assertion)"
    return "passes"


def engagement():
    sys.path.insert(0, str(Path(TREE) / "model"))
    import test_hebrew_router_baseline as thr
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "f.bin"
        f.write_bytes(b"A")
        real, calls = io.open, []

        def counting(*a, **k):
            calls.append(1)
            return real(*a, **k)
        with patch("io.open", counting):
            f.read_bytes()
            f.read_text(encoding="utf-8")
        with thr.rewritten_between_reads(f, b"first", b"later"):
            two = [f.read_bytes(), f.read_bytes()]
    sys.path.pop(0)
    return {"python": sys.version.split()[0], "io_open_calls_for_read_bytes_and_read_text": len(calls),
            "helper_two_reads": [x.decode() for x in two]}


def main():
    eng = engagement()
    print("1.", json.dumps(eng))
    work = tempfile.mkdtemp()
    try:
        rows, n = {}, 0
        for test, (name, old, two, osr, seam) in CASES.items():
            noop = (THR, SEAM_OLD, SEAM_NOOP) if seam == "rewrite" else (THR, GUARD_OLD, "")
            n += 1
            rows[test.rsplit(".", 1)[1]] = {
                "unchanged": run(work, f"{n}a", test, []),
                "pathlib regression, committed seam": run(work, f"{n}b", test, [(name, old, two)]),
                "pathlib regression, no-op seam": run(work, f"{n}c", test, [(name, old, two), noop]),
                "unchanged, no-op seam": run(work, f"{n}d", test, [noop]),
                "os.open regression, committed seam": run(work, f"{n}e", test, [(name, old, osr, OSREAD)]),
            }
            print("2-3.", test.rsplit(".", 1)[1], json.dumps(rows[test.rsplit(".", 1)[1]]))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if any(r["unchanged"] != "passes" for r in rows.values()):
        print("PROBE DEFECT: a test fails on the tree as committed")
        return 2
    if any(r[k].startswith("errors") for r in rows.values() for k in r):
        print("PROBE DEFECT: a variant errors instead of passing or failing an assertion")
        return 2
    vacuous = [t for t, r in rows.items() if r["pathlib regression, committed seam"] == "passes"]
    unchecked = [t for t, r in rows.items() if r["pathlib regression, no-op seam"] == "passes"]
    blind = [t for t, r in rows.items() if r["os.open regression, committed seam"] == "passes"]
    tail = (f"no-op seam lets the regression pass in {len(unchecked)}/{len(rows)} (nothing checks the seam engaged); "
            f"an os.open read passes the committed seam in {len(blind)}/{len(rows)}")
    if vacuous:
        print(f"REPRODUCED: on Python {eng['python']} the committed seam lets the pathlib regression pass in "
              f"{len(vacuous)}/{len(rows)} tests ({', '.join(vacuous)}); {tail}")
        return 1
    print(f"NOT REPRODUCED: on Python {eng['python']} pathlib reaches io.open "
          f"({eng['io_open_calls_for_read_bytes_and_read_text']} calls) and every committed seam catches its pathlib "
          f"regression; but {tail}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
