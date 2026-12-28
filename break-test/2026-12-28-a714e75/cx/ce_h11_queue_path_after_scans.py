"""H11: run-file finds a --review-out in a folder that does not exist only after both scans ran, and then fails
with a traceback (FileNotFoundError), not a stop. Usage: python3 -I ce_h11_queue_path_after_scans.py <tree root>"""
import shutil, sys, tempfile
sys.dont_write_bytecode = True  # nothing written into the tree under test
from pathlib import Path
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / "model"))
import policy_gate  # noqa: E402
from test_policy_gate import toy_config, write_records  # noqa: E402
from test_benchmark_fingerprints import BENCH_TEXT, fingerprint_file  # noqa: E402
from test_benchmark_semantic import StandInModel, bench_checks, stand_in_model  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix="cx-h11-"))
try:
    corpus = write_records(tmp / "corpus.records.jsonl", n=4)
    fp = fingerprint_file(tmp, texts=(BENCH_TEXT,))
    checks = bench_checks(tmp, corpus, fp)
    with stand_in_model():
        # control: an existing folder works
        made = StandInModel.made
        policy_gate.run_plan("test", corpus, config=toy_config(), token_cap=10 ** 9, **checks)
        assert StandInModel.made == made + 1 and checks["review_out"].exists(), "control: the scan did not run"
        missing = tmp / "missing" / "q.json"
        made = StandInModel.made
        try:
            policy_gate.run_plan("test", corpus, config=toy_config(), token_cap=10 ** 9,
                                 **{**checks, "review_out": missing})
            outcome = "no error"
        except SystemExit as e:
            outcome = f"stop: {str(e)[:60]}"
        except OSError as e:
            outcome = type(e).__name__
        ran = StandInModel.made - made
    print(f"missing queue folder: semantic scans run before the failure: {ran}; outcome: {outcome}")
    if ran >= 1 and outcome in ("FileNotFoundError", "PermissionError"):
        print(f"REPRODUCED: the scans ran ({ran}), then the queue write raised {outcome} (a traceback, not a stop)")
        sys.exit(1)
    print("NOT REPRODUCED: the bad queue path was refused before the scans")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
