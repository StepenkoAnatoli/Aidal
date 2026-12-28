"""H8: train.py checks the corpus's hash in require_approved_data, then prepare() reads the path again. A corpus
replaced in between is trained on unchecked. Needs torch. Exit 1: reproduced (prepare read other bytes and train.py
went on); exit 0: train.py refused."""
# Adapted by the break test of 4fe9b44: since d7ba0a9, run_file() refuses an approval that does not quote the
# run's plan_sha256, so the kept script stopped there and never reached its hypothesis. The approval now quotes
# the plan (on a tree without plan_sha256, the old "ok"). Nothing else changed.
import json, os, sys, tempfile, pathlib; from unittest import mock
sys.path.insert(0, sys.argv[1]); import policy_gate as g, train, corpus_split
def _approval(g, run, corpus, **k):
    if not hasattr(g, "plan_sha256"):
        return "ok"
    return f"ok plan_sha256 {g.plan_sha256(g.run_plan(run, corpus, **k))}"

tmp = pathlib.Path(tempfile.mkdtemp(dir=os.environ.get("TMPDIR")))
lock = tmp / "lock.json"; lock.write_text(json.dumps({"datasets": {"test:toy": {"status": "approved"}}}), encoding="utf-8")
def write(p, src):
    p.write_text("".join(json.dumps({"id": f"r{i}", "source": src, "group": f"g{i}", "text": f"record number {i} " * 30}) + "\n" for i in range(60)), encoding="utf-8")
corpus = tmp / "corpus.jsonl"; write(corpus, "test:toy"); other = tmp / "other.jsonl"; write(other, "unapproved:source")
cfg = dict(seed=7, sequence_length=8, optimiser="adamw", lr=1.5e-3, batch=16, steps=1, mix=None, patience=10, min_delta=0.0, device="cpu")
seen = {}
class Stop(Exception): pass
real_gate = train.policy_gate.require_approved_data
def gate_then_swap(*a, **k):
    out = real_gate(*a, **k); os.replace(other, corpus); return out  # replaced after the check
real_prepare = train.prepare
def record(path, *a, **k):
    out = real_prepare(path, *a, **k); seen["sha"] = out[2]["input"]["sha256"]; return out
with mock.patch.object(g, "LOCK_PATH", lock):
    ok = _approval(g, "test", corpus, config=cfg, token_cap=10 ** 9)
    run = g.run_file("test", ok, corpus, config=cfg, token_cap=10 ** 9)
    approved = run["corpus_sha256"]; rp = tmp / "run.json"; rp.write_text(json.dumps(run), encoding="utf-8")
    argv = ["train.py", "--out", str(tmp / "out"), "--run", "test", "--name", "t", "--corpus", str(corpus), "--ctx", "8",
            "--layers", "1", "--dim", "16", "--vocab-size", "320", "--steps", "1"]
    with mock.patch.dict(os.environ, {"AIDAL_TRAINING_APPROVED": ok, "AIDAL_APPROVED_RUN": str(rp)}), \
            mock.patch.object(sys, "argv", argv), mock.patch.object(train.policy_gate, "require_approved_data", gate_then_swap), \
            mock.patch.object(train, "prepare", record), mock.patch("train.os.cpu_count", return_value=1):
        try:
            train.main(); outcome = "trained"
        except SystemExit as e:
            outcome = f"refused: {e}"
print("approved corpus", approved[:12], "| prepare read", seen.get("sha", "-")[:12], "|", outcome[:160])
bad = seen.get("sha") not in (None, approved) and outcome == "trained"
print("REPRODUCED" if bad else "NOT REPRODUCED"); sys.exit(1 if bad else 0)
