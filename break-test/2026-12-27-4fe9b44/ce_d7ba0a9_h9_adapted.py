"""H9: an approved run file whose token_cap is edited (nothing else) still passes both gates, though the gate
refuses an edited training_config ("it was edited"). Exit 1: reproduced (passes); exit 0: refused."""
# Adapted by the break test of 4fe9b44: since d7ba0a9, run_file() refuses an approval that does not quote the
# run's plan_sha256, so the kept script stopped there and never reached its hypothesis. The approval now quotes
# the plan (on a tree without plan_sha256, the old "ok"). Nothing else changed.
import json, os, sys, tempfile, pathlib; from unittest import mock
sys.path.insert(0, sys.argv[1]); import policy_gate as g
def _approval(g, run, corpus, **k):
    if not hasattr(g, "plan_sha256"):
        return "ok"
    return f"ok plan_sha256 {g.plan_sha256(g.run_plan(run, corpus, **k))}"
with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp); lock = tmp / "lock.json"
    lock.write_text(json.dumps({"datasets": {"test:toy": {"status": "approved"}}}), encoding="utf-8")
    corpus = tmp / "c.jsonl"; corpus.write_text(json.dumps({"id": "1", "source": "test:toy", "text": "x"}) + "\n", encoding="utf-8")
    cfg = dict(seed=7, sequence_length=8, optimiser="adamw", lr=1.5e-3, batch=16, steps=10, mix=None, patience=10,
               min_delta=0.0, device="cpu")
    with mock.patch.object(g, "LOCK_PATH", lock):
        ok = _approval(g, "r", corpus, config=cfg, token_cap=1000)
        run = g.run_file("r", ok, corpus, config=cfg, token_cap=1000)
        run["token_cap"] = 10 ** 12  # the only edit
        p = tmp / "run.json"; p.write_text(json.dumps(run), encoding="utf-8")
        with mock.patch.dict(os.environ, {g.VAR: ok, g.RUN_VAR: str(p)}):
            try:
                got = g.require_approved_data(ok, corpus, run="r")
                g.require_approved_config(got, cfg, tokens=10 ** 11)
                print("an edited token cap passed: 10**11 tokens accepted against an approved cap of 1000")
                print("REPRODUCED"); sys.exit(1)
            except SystemExit as e:
                if e.code in (0, 1): raise
                print("refused:", e); print("NOT REPRODUCED"); sys.exit(0)
