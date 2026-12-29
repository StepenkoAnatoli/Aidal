"""H9: require_approved_data hashes the corpus, then opens it again for the source scan; a file swapped between
the two reads passes with a pending-source record, and the hash prepare() compares still matches.

python3 -I ce_h9_scan_after_hash.py <tree root>. Toy lock and toy corpora, made up, no v9 source (so no arm is
needed). Patches policy_gate.LOCK_PATH and policy_gate.sha256_file, the symbols require_approved_data calls.

Adapted copy (fix prep of the break test of 4a22ae3): in the original, the gate's refusal of the swapped corpus escapes
as SystemExit("Stop: ..."), which exits 1, as REPRODUCED does, so on a fixed tree it would read as reproduced. Here that
refusal is caught and reported; nothing else is changed.
"""
import json
import os
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
from pathlib import Path
from unittest.mock import patch

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT / "model"))
import policy_gate  # noqa: E402

config = dict(seed=42, sequence_length=256, optimiser="adamw", lr=0.0015, batch=16, steps=10, mix=None,
              patience=10, min_delta=0.0, device="cpu")
real_sha = policy_gate.sha256_file
tmp = Path(tempfile.mkdtemp(prefix="ce_h9_"))
saved_env = os.environ.get(policy_gate.RUN_VAR)


def records(src):
    return "".join(json.dumps({"id": f"toy:{i}", "source": src, "group": f"toy:{i}", "repeat": 1,
                               "text": f"Zibber {i} zab."}) + "\n" for i in range(5)).encode()


try:
    lock = tmp / "lock.json"
    lock.write_text(json.dumps({"datasets": {"good-src": {"status": "approved"}, "bad-src": {"status": "pending"}}}),
                    encoding="utf-8")
    corpus, dirty, clean = tmp / "corpus.jsonl", records("bad-src"), records("good-src")
    corpus.write_bytes(dirty)
    with patch.object(policy_gate, "LOCK_PATH", lock):
        plan = policy_gate.run_plan("toy", corpus, config=config, token_cap=10 ** 9)  # checks no source status
        approval = f"owner, 2027-01-05: approve toy, plan_sha256 {policy_gate.plan_sha256(plan)}"
        rf = policy_gate.run_file("toy", approval, corpus, config=config, token_cap=10 ** 9)
        run_path = tmp / "run.json"
        run_path.write_text(json.dumps(rf), encoding="utf-8")
        os.environ[policy_gate.RUN_VAR] = str(run_path)
        # control (condition removed): no swap, the pending source is refused
        try:
            policy_gate.require_approved_data(approval, corpus, run="toy")
            print("PROBE DEFECT: the dirty corpus passed with no swap")
            sys.exit(2)
        except SystemExit as e:
            control = "bad-src" in str(e) and "pending" in str(e)
        if not control:
            print("PROBE DEFECT: the control was refused for another reason")
            sys.exit(2)
        calls = []

        def swapping_sha(path):  # hashes the dirty bytes, then a writer puts clean ones in place for the scan
            h = real_sha(path)
            if Path(path) == corpus:
                calls.append(h)
                corpus.write_bytes(clean)
            return h

        refused = None
        try:
            with patch.object(policy_gate, "sha256_file", swapping_sha):
                got = policy_gate.require_approved_data(approval, corpus, run="toy")
        except SystemExit as e:
            refused, got = ("pending" in str(e) and "bad-src" in str(e)), {"corpus_sha256": None}
        corpus.write_bytes(dirty)  # the writer puts the dirty bytes back before prepare() reads them
        prepare_matches = real_sha(corpus) == got["corpus_sha256"]
finally:
    if saved_env is None:
        os.environ.pop(policy_gate.RUN_VAR, None)
    else:
        os.environ[policy_gate.RUN_VAR] = saved_env
    shutil.rmtree(tmp)

if calls and prepare_matches:
    print("REPRODUCED: with the corpus swapped between the gate's hash and its source scan, require_approved_data "
          "accepts a pending-source corpus and its hash matches what prepare() compares (control: no swap, refused "
          "as pending)")
    sys.exit(1)
print(f"NOT REPRODUCED: hash calls on the corpus {len(calls)}, prepare hash matches {prepare_matches}, refused "
      f"{'as pending' if refused else refused}")
sys.exit(0)
