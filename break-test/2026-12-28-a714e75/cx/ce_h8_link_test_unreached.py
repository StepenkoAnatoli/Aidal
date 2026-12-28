"""H8: test_no_output_is_written_through_a_link_in_the_scratch_folder puts its links at scratch/planted.jsonl and
scratch/planted-scores.jsonl, but since f33bb9f the outputs go to scratch/calibration-XXXX/ (mkdtemp). Stand-in probe:
(1) the unchanged code passes that one test method; (2) the realistic regression the test exists to catch (_create back
to a plain open(path, "w"), no require_private, no "x") also passes it; (3) the regression does write through a link
placed where the outputs go (mkdtemp patched to a prepared folder), and the unchanged code does not. Runs only that one
test method. Usage: python3 -I ce_h8_link_test_unreached.py <tree root>"""
import io, os, shutil, sys, tempfile, unittest
sys.dont_write_bytecode = True  # nothing written into the tree under test
from pathlib import Path
from unittest.mock import patch
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / "model"))
import benchmark_calibrate as cal  # noqa: E402
import test_benchmark_semantic as t  # noqa: E402

NAME = "test_no_output_is_written_through_a_link_in_the_scratch_folder"
writes = []


def regressed_create(path, what):  # the regression: opened as found, as before Codex's review of 71ca7bf
    writes.append(Path(path).name)
    return open(path, "w", encoding="utf-8", newline="\n")


def one_test():
    r = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(unittest.TestSuite([t.Calibration(NAME)]))
    assert r.testsRun == 1
    return "pass" if r.wasSuccessful() else "fail"


unchanged = one_test()
with patch.object(cal, "_create", regressed_create):
    regressed = one_test()
assert {"copy.jsonl", "planted.jsonl", "planted-scores.jsonl"} <= set(writes), f"the writes were not reached: {writes}"


def through_links(create):
    """Links placed in the folder the run writes to (mkdtemp patched to return it): bytes that land in the checkout."""
    case = t.Calibration(NAME)
    tmp, args = case._inputs()
    try:
        checkout = tmp / "public"
        (checkout / ".git").mkdir(parents=True)
        leak = checkout / "leak.jsonl"
        leak.write_text("", encoding="utf-8")
        scratch = tmp / "scratch"
        work = scratch / "calibration-fixed"
        work.mkdir(parents=True)
        os.symlink(leak, work / "planted.jsonl")
        made = []
        with patch.object(cal.tempfile, "mkdtemp", lambda **k: (made.append(k), str(work))[1]), \
                patch.object(cal, "_create", create):
            try:
                cal.calibrate(**args, scratch=scratch)
                outcome = "ran"
            except (SystemExit, OSError) as e:
                outcome = f"refused ({type(e).__name__})"
        assert made, "mkdtemp was not reached"
        return outcome, leak.stat().st_size
    finally:
        case.doCleanups()


guarded = through_links(cal._create)
broken = through_links(regressed_create)
print(f"the one test method: unchanged code {unchanged}; regressed _create {regressed} (writes reached: {sorted(set(writes))}); "
      f"link where the outputs go: unchanged {guarded[0]}, {guarded[1]} bytes through it; regressed {broken[0]}, "
      f"{broken[1]} bytes through it")
assert unchanged == "pass" and guarded[1] == 0, "control: the unchanged code fails or writes through the link"
if regressed == "pass" and broken[1] > 0:
    print(f"REPRODUCED: the regression writes {broken[1]} bytes of planted records through a link into a checkout, and "
          f"the test method still passes (a false pass: its links are not where the outputs go)")
    sys.exit(1)
print("NOT REPRODUCED: the test method fails the regression")
