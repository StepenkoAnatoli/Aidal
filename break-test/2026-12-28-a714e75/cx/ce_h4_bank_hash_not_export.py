"""H4: run-file and train.py tie the embeddings file to the fingerprint export by bank_sha256 alone. A pair whose
embeddings pin names another benchmark commit than the export's pin, and whose texts file covers other splits, is
accepted. Also reads the committed pin: how many exports of different benchmark commits share one bank hash.
Usage: python3 -I ce_h4_bank_hash_not_export.py <tree root>"""
import json, os, shutil, sys, tempfile
sys.dont_write_bytecode = True  # nothing written into the tree under test
from pathlib import Path
from unittest.mock import patch
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / "model"))
import policy_gate  # noqa: E402
import benchmark_fingerprints as bf  # noqa: E402
from test_policy_gate import toy_config, write_records  # noqa: E402
from test_benchmark_fingerprints import BENCH_TEXT, LONG_TEXT, fingerprint_file, pin  # noqa: E402
from test_benchmark_semantic import OTHER_BENCH, StandInModel, embeddings, pin_embeddings, stand_in_model  # noqa: E402

committed = json.loads((tree / "model" / "benchmark-fingerprints.lock.json").read_text(encoding="utf-8"))
by_bank = {}
for h, e in committed.get("exports", {}).items():
    by_bank.setdefault(e.get("bank_sha256"), set()).add((e.get("benchmark_commit"), (e.get("sources") or {}).get("prompts")))
shared = {b[:12]: sorted(v) for b, v in by_bank.items() if len(v) > 1}

tmp = Path(tempfile.mkdtemp(prefix="cx-h4-"))
try:
    corpus = write_records(tmp / "corpus.records.jsonl", n=4)
    X, Y = "1" * 40, "2" * 40
    srcs = {"files": 1, "texts": 1, "texts_under_n_words": 0, "prompts": 0, "splits": ["dev", "validation", "final-test"]}
    fp = fingerprint_file(tmp, texts=(BENCH_TEXT,), sources=srcs)
    pin(fp, benchmark_commit=X)  # the export: benchmark commit X, all three splits
    efold = tmp / "emb"
    efold.mkdir()
    emb = embeddings(efold, texts=(OTHER_BENCH, LONG_TEXT))  # texts file of other texts, splits ["dev"], same bank
    pin_embeddings(emb, benchmark_commit=Y)  # the embeddings: benchmark commit Y
    e_entry = bf.pinned_embeddings(bf.sha256_file(emb))
    x_entry = bf.pinned(bf.sha256_file(fp))
    assert e_entry["benchmark_commit"] == Y and x_entry["benchmark_commit"] == X
    lock = tmp / "datasets.lock.json"
    lock.write_text(json.dumps({"datasets": {"test:toy": {"status": "approved"}}}), encoding="utf-8")
    checks = {"benchmark_fingerprints": fp, "semantic_embeddings": emb, "semantic_models": efold / "models",
              "review_out": tmp / "review-queue.json"}
    with patch.object(policy_gate, "LOCK_PATH", lock), stand_in_model():
        made = StandInModel.made
        plan = policy_gate.run_plan("test", corpus, config=toy_config(), token_cap=10 ** 9, **checks)
        approval = f"test only, plan_sha256 {policy_gate.plan_sha256(plan)}"
        run = policy_gate.run_file("test", approval, corpus, config=toy_config(), token_cap=10 ** 9, **checks)
        assert StandInModel.made == made + 2, "the semantic scan did not run in run-file"
        path = tmp / "approved-run.json"
        path.write_text(json.dumps(run), encoding="utf-8")
        with patch.dict(os.environ, {"AIDAL_APPROVED_RUN": str(path)}):
            try:
                policy_gate.require_approved_data(approval, corpus, run="test")
                train = "passed"
            except SystemExit as e:
                train = "refused: " + str(e)[:80]
            # control: an embeddings pin of another bank is refused at train time
            pin_embeddings(emb, benchmark_commit=Y, bank_sha256="5" * 64)
            try:
                policy_gate.require_approved_data(approval, corpus, run="test")
                ctrl = "passed"
            except SystemExit:
                ctrl = "refused"
    sem = run["benchmark_review"]["semantic"]
    print(f"committed pin: exports sharing one bank hash: {shared}")
    print(f"export pin commit {X[:7]}, splits {run['benchmark_fingerprints']['splits']}; embeddings pin commit {Y[:7]}, "
          f"texts splits ['dev']; run-file: made; train.py: {train}; the run file's semantic record holds "
          f"benchmark_commit: {'benchmark_commit' in sem}, texts_sha256: {'texts_sha256' in sem}, splits: {'splits' in sem}; "
          f"control (other bank) at train time: {ctrl}")
    assert ctrl == "refused"
    if train == "passed":
        print("REPRODUCED: embeddings pinned for benchmark commit 2222222 (texts of split dev) accepted with an export of "
              "commit 1111111 (dev, validation, final-test) by run-file and train.py: only bank_sha256 ties them")
        sys.exit(1)
    print("NOT REPRODUCED: the mismatched pair was refused")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
