"""H6: the review queue is checked (require_private) before the scans and written with Path.write_bytes after them,
so a symlink that appears at the queue's path during the scan (hours for the real corpus) is followed into a git
checkout. Also records the mode the queue is created with under umask 022.
Usage: python3 -I ce_h6_queue_written_through_link.py <tree root>"""
import hashlib, os, shutil, stat, sys, tempfile
sys.dont_write_bytecode = True  # nothing written into the tree under test
from pathlib import Path
from unittest.mock import patch
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / "model"))
import policy_gate  # noqa: E402
import benchmark_semantic as sem  # noqa: E402
from test_policy_gate import toy_config, write_records  # noqa: E402
from test_benchmark_fingerprints import BENCH_TEXT, fingerprint_file  # noqa: E402
from test_benchmark_semantic import StandInModel, bench_checks, stand_in_model  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix="cx-h6-"))
os.umask(0o022)
try:
    corpus = write_records(tmp / "corpus.records.jsonl", n=4)
    fp = fingerprint_file(tmp, texts=(BENCH_TEXT,))
    checks = bench_checks(tmp, corpus, fp)
    checkout = tmp / "checkout"
    (checkout / ".git").mkdir(parents=True)
    leak = checkout / "leak.json"
    leak.write_text("", encoding="utf-8")
    real = sem.check_corpus
    seen = {}

    def during_scan(*a, **k):  # the real scan, then a link appears at the queue's path before the write
        got = real(*a, **k)
        os.symlink(leak, checks["review_out"])
        seen["link"] = True
        return got

    with stand_in_model():
        # control: no link -> the queue is written where it was checked
        plan = policy_gate.run_plan("test", corpus, config=toy_config(), token_cap=10 ** 9, **checks)
        q = checks["review_out"]
        mode = stat.S_IMODE(q.stat().st_mode)
        assert hashlib.sha256(q.read_bytes()).hexdigest() == plan["benchmark_review"]["queue_sha256"]
        q.unlink()
        # control 2: the same link already there when run-file starts -> refused by the check before the scans
        os.symlink(leak, q)
        try:
            policy_gate.run_plan("test", corpus, config=toy_config(), token_cap=10 ** 9, **checks)
            before = "written"
        except SystemExit:
            before = "refused"
        q.unlink()
        assert before == "refused" and leak.stat().st_size == 0, "control 2: a link present at the start was followed"
        made = StandInModel.made
        with patch.object(sem, "check_corpus", during_scan):
            try:
                plan = policy_gate.run_plan("test", corpus, config=toy_config(), token_cap=10 ** 9, **checks)
                outcome = "written"
            except (SystemExit, OSError) as e:
                outcome = f"refused ({type(e).__name__})"
        assert seen.get("link") and StandInModel.made == made + 1, "the scan under test did not run"
    size = leak.stat().st_size
    same = size and hashlib.sha256(leak.read_bytes()).hexdigest() == plan["benchmark_review"]["queue_sha256"]
    print(f"queue mode under umask 022: {oct(mode)} (group/other bits {oct(mode & 0o077)}); link during scan: "
          f"{outcome}; link present at the start: {before}; bytes in the checkout's file: {size}; they are the queue: {bool(same)}")
    if same:
        print(f"REPRODUCED: a link made during the scan was followed: the queue ({size} bytes) landed in a git "
              f"checkout; created mode {oct(mode)}")
        sys.exit(1)
    print("NOT REPRODUCED: the queue was not written through the link")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
