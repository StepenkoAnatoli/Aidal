"""H9 (Aidal #35): the two "no test text" tests pass when main() reads every split's text on another path.

Copies the tree's model/ to a scratch folder and makes one regression in hebrew_router_baseline.main(): before
load_rows it parses every line of he-IL.jsonl itself, test text included, and keeps it in a module global. Runs
test_dev_run_loads_no_test_text and test_label_statistics_load_no_text (only those) from the copy, then checks that
the regression did read the made-up test split's text. --control: a regression the tests should catch (load_rows
keeps utt for every split).
Usage: python3 -I ce_h9_test_split_standin.py <tree root> [--control]
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
control = "--control" in sys.argv[2:]
RUN = r'''
import sys, unittest
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import hebrew_router_baseline as hr, test_hebrew_router_baseline as t
names = ["test_dev_run_loads_no_test_text", "test_label_statistics_load_no_text"]
r = unittest.TextTestRunner(stream=open("/dev/null", "w")).run(unittest.TestSuite(t.TestSplitStaysOutTests(n) for n in names))
read = getattr(hr, "_EVERY_ROW", [])
held = sum(1 for x in read if x.get("partition") == "test" and t.TEST_TEXT in x.get("utt", ""))
print("RAN", r.testsRun, "FAILED", len(r.failures) + len(r.errors), "TEST_TEXT_ROWS_READ", held)
'''
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    shutil.copytree(root / "model", tmp / "model", ignore=shutil.ignore_patterns("__pycache__"))
    f = tmp / "model" / "hebrew_router_baseline.py"
    src = f.read_text(encoding="utf-8")
    if control:
        old = '            if r["partition"] in splits:\n                row["utt"] = r["utt"]\n'
        new = '            row["utt"] = r["utt"]\n'
    else:
        old = "    args = ap.parse_args()\n"
        new = old + ('    global _EVERY_ROW  # regression: a "sanity" count that parses every split\'s text\n'
                     '    with open(Path(args.massive) / "data" / "he-IL.jsonl", encoding="utf-8") as f:\n'
                     '        _EVERY_ROW = [json.loads(l) for l in f if l.strip()]\n')
    assert src.count(old) == 1, "the line to change is not in hebrew_router_baseline.py: probe does not fit this tree"
    f.write_text(src.replace(old, new), encoding="utf-8")
    (tmp / "run.py").write_text(RUN, encoding="utf-8")
    p = subprocess.run([sys.executable, "-I", str(tmp / "run.py"), str(tmp / "model")], capture_output=True, text=True,
                       cwd=tmp)
    out = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else p.stderr.strip()[-300:]
assert out.startswith("RAN 2 "), f"the tests did not run: {out}"
failed = int(out.split()[3])
read = int(out.split()[5])
if not control:
    assert read > 0, "the regression did not read the test text: probe never reached main()"
if failed == 0:
    print(f"REPRODUCED: main() parsed {read} made-up test rows' text and both tests pass ({out})")
    sys.exit(1)
print(f"NOT REPRODUCED: the tests catch the regression ({out})")
sys.exit(0)
