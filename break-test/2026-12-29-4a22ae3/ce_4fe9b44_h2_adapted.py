"""CE-H2, fitted copy (break test of Aidal PR #31 at 4a22ae3; the original is from its break test at 4fe9b44): train.py's check of the arm (policy_gate.require_approved_data) compared
only arms.json's hash with the run file's arm, and took the arm's file hash, holdout hash and mix from the run file.
A run file edited by hand, or made by other code, that names arm 80-20 with the holdout's hash as its file and the
holdout as its corpus, re-hashed so its plan matches, was approved: the holdout trains.

  python3 -I ce_h2_arm_from_run_file.py <tree>/model     (from an empty temporary directory)

Exit 1 and "REPRODUCED" when require_approved_data returns the run; exit 0 and "NOT REPRODUCED" when it stops."""
import json, os, shutil, sys, tempfile
from pathlib import Path
from unittest.mock import patch

model = os.path.abspath(sys.argv[1])
T = Path(tempfile.mkdtemp())
try:
    shutil.copytree(model, T / "model", ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
    sys.path.insert(0, str(T / "model"))
    os.chdir(T)
    import policy_gate
    from test_policy_gate import approved_toy_run, write_records
    dia = "taskmaster1-v9"
    files = {"arm-80-20.records.jsonl": write_records(T / "a8020.jsonl", dia, n=40),
             "arm-60-40.records.jsonl": write_records(T / "a6040.jsonl", dia, n=60),
             "holdout.records.jsonl": write_records(T / "held.jsonl", dia, n=20, text="Held {i} out.")}
    arms = T / "arms.json"
    # fitted (break test of 4a22ae3): from 947053e (its H4) the gate takes only a manifest that names the approved build
    # beside it, so this writes the four fields and counts-approved.json as test_policy_gate's ArmBindingTests does;
    # without them the setup's approved_toy_run stops first, outside the try below, and the check is never reached.
    # A tree before 947053e ignores both
    arms.write_text(json.dumps({"arms": {"80-20": {"mix": {"books": 0.8, "dialogue": 0.2}},
                                         "60-40": {"mix": {"books": 0.6, "dialogue": 0.4}}},
                                "files": {k: policy_gate.sha256_file(v) for k, v in files.items()},
                                "corpus_sha256": "c" * 64, "count_tokenizer": {"vocab_sha256": "v" * 64},
                                "seed": 9, "holdout_fraction": 0.2}), encoding="utf-8")
    (T / "counts-approved.json").write_text(json.dumps({"corpus_sha256": "c" * 64, "tokens": {
        "tokenizer": {"vocab_sha256": "v" * 64}}}), encoding="utf-8")
    holdout = files["holdout.records.jsonl"]
    with patch.object(policy_gate, "ARMS_PATH", arms):
        with approved_toy_run(T, files["arm-80-20.records.jsonl"], statuses={dia: "approved"}, arm="80-20",
                              config=dict(mix="80/20")) as run:
            data = json.loads(run.run_path.read_text(encoding="utf-8"))
            sha = policy_gate.sha256_file(holdout)
            data["arm"].update(file_sha256=sha, holdout_sha256=None)
            data["corpus_sha256"] = sha
            data["plan_sha256"] = policy_gate.plan_sha256(data)
            approval = data["approval"] = f"{run.approval} plan_sha256 {data['plan_sha256']}"
            run.run_path.write_text(json.dumps(data), encoding="utf-8")
            with patch.dict(os.environ, {"AIDAL_TRAINING_APPROVED": approval}):
                try:
                    got = policy_gate.require_approved_data(approval, holdout, run="test")
                    stopped = None
                except SystemExit as e:
                    got, stopped = None, str(e)
finally:
    os.chdir("/")
    shutil.rmtree(T, True)
if stopped is None:
    print(f"REPRODUCED: the holdout is approved as arm {got['arm']['name']}")
    sys.exit(1)
print(f"NOT REPRODUCED: {stopped[:300]}")
