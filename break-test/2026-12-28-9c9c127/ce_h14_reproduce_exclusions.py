"""H14: ReproduceTests cannot catch a reproduce() that builds without excluded.json: the synthetic raw files hold no
record it names. Runs the four ReproduceTests with b.build called with exclude=None. Needs sentencepiece.
Usage: <script> <root>"""
import json, shutil, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "model"))
import build_v9_english as b
import verify_v9_evidence as v
import test_verify_v9_evidence as tv

real_build, seen = b.build, []
def mutant(raw, out, exclude=None, sources=None):
    seen.append(exclude)
    return real_build(raw, out, None, sources)  # the mutant: the exclusions skipped

suite = unittest.defaultTestLoader.loadTestsFromTestCase(tv.ReproduceTests)
with patch.object(b, "build", mutant):  # reproduce() calls b.build through the module
    result = unittest.TextTestRunner(stream=open("/dev/null", "w"), verbosity=0).run(suite)
ran = result.testsRun - len(result.skipped)
named = [e for e in seen if e is not None]
excluded = {m["id"] for m in json.loads((root / "model/v9-english/excluded.json").read_text(encoding="utf-8"))["matches"]}
print(f"ReproduceTests under the mutant: ran {ran}, failures {len(result.failures)}, errors {len(result.errors)}, "
      f"skipped {len(result.skipped)}; b.build calls that had an excluded.json and were given None: {len(named)}")
# control: the same synthetic raw data, with an excluded.json that names one synthetic record, tells the mutant apart
t = tv.ReproduceTests("test_a_changed_raw_file_is_a_difference")
t.setUp()
try:
    tmp = Path(tempfile.mkdtemp())
    try:
        ex = tmp / "excluded.json"
        ex.write_text(json.dumps({"matches": [{"id": "taskmaster1:self-dialogs:dlg-0"}]}), encoding="utf-8")
        with_ex = real_build(t.t.raw, tmp / "a", ex, ["taskmaster1-v9", "gutenberg-v9"])
        without = real_build(t.t.raw, tmp / "b", None, ["taskmaster1-v9", "gutenberg-v9"])
        committed = real_build(t.t.raw, tmp / "c", root / "model/v9-english/excluded.json", None)
        none_named = committed["excluded_benchmark_overlap"] == []  # the precondition: no synthetic record is listed
        differs = with_ex["excluded_benchmark_overlap"] != without["excluded_benchmark_overlap"]
    finally:
        shutil.rmtree(tmp)
finally:
    t.doCleanups()
print(f"precondition: the committed excluded.json names no synthetic record: {none_named}; control: a test-local "
      f"excluded.json naming a synthetic record makes the builds differ: {differs}")
if ran != 4 or not named:
    print("PROBE DEFECT: the four tests did not run, or reproduce() never reached the mutant"); sys.exit(2)
if not result.failures and not result.errors and differs and none_named:
    print("REPRODUCED: all 4 ReproduceTests pass with reproduce() building without excluded.json"); sys.exit(1)
print("NOT REPRODUCED: a ReproduceTest failed under the mutant"); sys.exit(0)
