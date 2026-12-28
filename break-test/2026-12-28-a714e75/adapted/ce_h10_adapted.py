"""H10: train.py (require_approved_data) compares fewer embeddings-pin fields than run-file (check_corpus).
After a run file is made, the approved embeddings entry's texts_sha256 / count / dim / prefix / pooling is edited
and the entry stays approved. run-file would now refuse the file; does train.py still pass the run file?
Usage: python3 -I ce_h10_train_fewer_fields.py <tree root>"""
import shutil, sys, tempfile
sys.dont_write_bytecode = True  # nothing written into the tree under test
from pathlib import Path
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / "model"))
import policy_gate  # noqa: E402
import benchmark_semantic as sem  # noqa: E402
from test_policy_gate import approved_toy_run, write_records  # noqa: E402
from test_benchmark_fingerprints import BENCH_TEXT, fingerprint_file  # noqa: E402
from test_benchmark_semantic import pin_embeddings, stand_in_model, StandInModel  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix="cx-h10-"))
try:
    corpus = write_records(tmp / "corpus.records.jsonl", n=4)
    fp = fingerprint_file(tmp, texts=(BENCH_TEXT,))
    emb = tmp / "embeddings.json"
    rows = {}
    with approved_toy_run(tmp, corpus, benchmark_fingerprints=fp) as run:
        assert StandInModel.made >= 2, "the run file was not made through the semantic scan"
        policy_gate.require_approved_data(run.approval, corpus, run="test")  # control: unchanged pin passes
        sha = policy_gate.sha256_file(corpus)
        # positive control: a field train.py does compare (threshold) is refused at train time
        pin_embeddings(emb, threshold=0.7)
        try:
            policy_gate.require_approved_data(run.approval, corpus, run="test")
            ctrl = "passed"
        except SystemExit:
            ctrl = "refused"
        assert ctrl == "refused", "control failed: a changed threshold was not refused at train time"
        for key, value in (("texts_sha256", "2" * 64), ("count", 99), ("dim", 7), ("prefix", "passage: "),
                           ("pooling", "cls")):
            pin_embeddings(emb, **{key: value})
            with stand_in_model():
                try:
                    sem.check_corpus(corpus, emb, tmp / "models", sha, "0" * 64, benchmark_commit="0" * 40)
                    runfile = "passed"
                except SystemExit:
                    runfile = "refused"
            try:
                policy_gate.require_approved_data(run.approval, corpus, run="test")
                train = "passed"
            except SystemExit:
                train = "refused"
            rows[key] = (runfile, train)
            pin_embeddings(emb)
    bad = [k for k, (r, t) in rows.items() if r == "refused" and t == "passed"]
    print("per field (run-file, train.py):", rows)
    if bad:
        print(f"REPRODUCED: pin edited after the run file ({', '.join(bad)}): run-file refuses, train.py passes the run file")
        sys.exit(1)
    print("NOT REPRODUCED: train.py refuses every pin edit run-file refuses")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
