"""CE-H10 (break test of Aidal PR #31 at 4fe9b44): README.md and HANDOFF.md advised training both arms on one shared
tokenizer (train.py --tokenizer-from) so that their held-out loss compares. The tokenizer at hand with train.py's
settings is `tokens`'s counting tokenizer, which `tokens` fits on the whole build, the holdout included, and the run
file binds a reused tokenizer by its file's hash only, so the gate approves one fitted on the holdout. Made-up
records only. Needs sentencepiece.

  python3 -I ce_h10_holdout_tokenizer.py <tree>     (the tree's root: it reads model/README.md; from an empty temp dir)

The gate's approval is the limit (a run file has no field for what a tokenizer was fitted on); the docs are the fix.
Exit 1 and "REPRODUCED" when the gate approves the holdout-fitted tokenizer and model/README.md does not say that the
counting tokenizer was fitted on the holdout; exit 0 and "NOT REPRODUCED" when it says so, or the gate refuses."""
import json, os, re, shutil, sys, tempfile
from pathlib import Path
from unittest.mock import patch

root = os.path.abspath(sys.argv[1])
T = Path(tempfile.mkdtemp())
try:
    shutil.copytree(os.path.join(root, "model"), T / "model", ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
    sys.path.insert(0, str(T / "model"))
    import build_v9_english as b
    import policy_gate
    from test_policy_gate import approved_toy_run

    w = T / "work"
    w.mkdir()
    rows = [dict(id=f"taskmaster1-v9:{i}", source="taskmaster1-v9", group=f"taskmaster1-v9:{i}", repeat=1, source_refs=["x"],
                 text=f"Customer: I need table {i} for {i % 7 + 2} people at the bistro on the corner, please.\nAgent: Booked {i}.")
            for i in range(600)]
    rows += [dict(id=f"gutenberg:1:{k}", source="gutenberg-v9", group="gutenberg:1", repeat=1, source_refs=["x"],
                  text=f"It was a quiet morning {k} and the river ran slow under the old bridge by the mill.") for k in range(1400)]
    corpus = w / "corpus.records.jsonl"
    corpus.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (w / "counts.json").write_text("{}", encoding="utf-8")
    b.tokens(w, vocab=600)  # fits count-tokenizer.model on every record of the corpus, as `tokens` does
    b.write_sample(corpus, w / "arms", lambda r: len(r["text"].split()), seed=9)
    held = [json.loads(l)["id"] for l in (w / "arms/holdout.records.jsonl").read_text(encoding="utf-8").splitlines()]
    fitted_on_holdout = bool(held) and set(held) <= {r["id"] for r in rows}
    shared = w / "shared"
    shared.mkdir()
    shutil.copy(w / "count-tokenizer.model", shared / "tokenizer.model")
    with patch.object(policy_gate, "ARMS_PATH", w / "arms/arms.json"):
        arm = w / "arms/arm-80-20.records.jsonl"
        try:
            with approved_toy_run(w, arm, statuses={"taskmaster1-v9": "approved", "gutenberg-v9": "approved"}, arm="80-20",
                                  config=dict(mix="80/20"), tokenizer_from=str(shared)) as run:
                got = policy_gate.require_approved_data(run.approval, arm, str(shared), run="test")
                approved = got["tokenizer_sha256"] == policy_gate.sha256_file(shared / "tokenizer.model")
        except SystemExit as e:
            approved = False
            print("gate refused:", str(e)[:200])
finally:
    shutil.rmtree(T, True)
readme = open(os.path.join(root, "model", "README.md"), encoding="utf-8").read()
stated = re.search(r"counting tokenizer is not one: `tokens` fits it on the whole\s+build, the held-out dialogues included",
                   readme) is not None
print(f"holdout records: {len(held)}; all in the counting tokenizer's input: {fitted_on_holdout}; gate approved it: "
      f"{approved}; README states it: {stated}")
bad = fitted_on_holdout and approved and not stated
print("REPRODUCED" if bad else "NOT REPRODUCED")
sys.exit(1 if bad else 0)
