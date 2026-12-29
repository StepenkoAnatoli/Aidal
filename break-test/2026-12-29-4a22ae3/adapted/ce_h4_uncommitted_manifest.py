"""H4: the gate accepts an arm of whatever arms.json is at ARMS_PATH, not of the committed one (POLICY.md:70).

python3 -I ce_h4_uncommitted_manifest.py <tree root>. Toy corpus and toy manifest, made up. Patches
policy_gate.ARMS_PATH (the symbol run_plan, _arm and require_approved_data read), as the module's own tests do.

Adapted copy (fix prep of the break test of 4a22ae3): the original lets a refusal of the forged manifest escape as
SystemExit("Stop: ..."), which exits 1, as REPRODUCED does, so on a fixed tree it would read as reproduced. Here each
refusal is caught and counted as one. Nothing else is changed.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from pathlib import Path
from unittest.mock import patch

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT / "model"))
import policy_gate  # noqa: E402

committed_path = ROOT / "model" / "v9-english" / "arms.json"
committed = committed_path.read_bytes()
blob = subprocess.run(["git", "-C", str(ROOT), "show", "HEAD:model/v9-english/arms.json"], capture_output=True).stdout
assert blob == committed, "the tree's arms.json is not the committed one: the probe needs a clean tree"
committed_files = json.loads(committed)["files"]
config = dict(seed=42, sequence_length=256, optimiser="adamw", lr=0.0015, batch=16, steps=10, mix="80/20",
              patience=10, min_delta=0.0, device="cpu")

tmp = Path(tempfile.mkdtemp(prefix="ce_h4_"))
saved_env = os.environ.get(policy_gate.RUN_VAR)
try:
    corpus = tmp / "arm-80-20.records.jsonl"
    with corpus.open("w", encoding="utf-8", newline="\n") as f:
        for i in range(30):
            src = "gutenberg-v9" if i % 5 else "taskmaster1-v9"
            f.write(json.dumps({"id": f"toy:{i}", "source": src, "group": f"toy:{i}", "repeat": 1,
                                "text": f"Zibber {i} zab."}) + "\n")
    corpus_sha = policy_gate.sha256_file(corpus)
    assert corpus_sha not in committed_files.values(), "the toy corpus is an arm of the committed manifest"

    # control (condition removed): with the committed manifest at ARMS_PATH, the toy corpus is refused as arm 80-20
    try:
        policy_gate.run_plan("v9-C", corpus, config=config, token_cap=10 ** 9, arm="80-20")
        print("PROBE DEFECT: the committed manifest accepted a toy corpus")
        sys.exit(2)
    except SystemExit as e:
        control_refused = "not arm 80-20" in str(e)
    if not control_refused:
        print("PROBE DEFECT: the control was refused for another reason")
        sys.exit(2)

    # a manifest that is not the committed one: the toy corpus as arm 80-20, any other holdout
    forged = tmp / "arms.json"
    forged.write_text(json.dumps({"arms": {"80-20": {"mix": {"books": 0.8, "dialogue": 0.2}}},
                                  "files": {"arm-80-20.records.jsonl": corpus_sha,
                                            "holdout.records.jsonl": "0" * 64}}), encoding="utf-8")
    with patch.object(policy_gate, "ARMS_PATH", forged):
        got, refusals = {"arm": {"arms_sha256": hashlib.sha256(committed).hexdigest()}, "corpus_sha256": None}, []
        try:
            plan = policy_gate.run_plan("v9-C", corpus, config=config, token_cap=10 ** 9, arm="80-20")
            approval = f"owner, 2027-01-05: approve v9-C, plan_sha256 {policy_gate.plan_sha256(plan)}"
            rf = policy_gate.run_file("v9-C", approval, corpus, config=config, token_cap=10 ** 9, arm="80-20")
            run_path = tmp / "approved-run.json"
            run_path.write_text(json.dumps(rf, indent=2) + "\n", encoding="utf-8")
            os.environ[policy_gate.RUN_VAR] = str(run_path)
            got = policy_gate.require_approved_data(approval, corpus, run="v9-C")
        except SystemExit as e:
            refusals.append("forged manifest refused" if "Stop" in str(e) else "forged manifest: exit")
        # the committed holdout's bytes, named as arm 80-20 by a rewritten manifest: _arm_problems finds nothing
        forged2 = json.dumps({"arms": {"80-20": {"mix": {"books": 0.8, "dialogue": 0.2}}},
                              "files": {"arm-80-20.records.jsonl": committed_files["holdout.records.jsonl"],
                                        "holdout.records.jsonl": "1" * 64}}).encode()
        try:
            held_as_arm = policy_gate._arm_problems(policy_gate._arm("80-20", forged2),
                                                    committed_files["holdout.records.jsonl"], "80/20", True)
        except SystemExit as e:
            held_as_arm = ["refused by _arm"] if "Stop" in str(e) else ["exit"]
finally:
    if saved_env is None:
        os.environ.pop(policy_gate.RUN_VAR, None)
    else:
        os.environ[policy_gate.RUN_VAR] = saved_env
    shutil.rmtree(tmp)

accepted = got["arm"]["arms_sha256"] != hashlib.sha256(committed).hexdigest() and got["corpus_sha256"] == corpus_sha
if accepted and held_as_arm == []:
    print("REPRODUCED: run_plan, run_file and require_approved_data accept arm 80-20 of a manifest that is not the "
          "committed arms.json (control: the committed one refuses the same corpus); a rewritten manifest naming the "
          "committed holdout's hash as arm 80-20 gives _arm_problems []")
    sys.exit(1)
print(f"NOT REPRODUCED: accepted={accepted} ({', '.join(refusals) or 'no refusal'}) holdout_as_arm_problems={held_as_arm}")
sys.exit(0)
