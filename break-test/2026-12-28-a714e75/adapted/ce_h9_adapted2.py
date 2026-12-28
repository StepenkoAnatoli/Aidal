"""H9: calibration counts each record's ROUNDED best score (scan --scores-out writes round(score, 4)), while run-file's
scan flags on the RAW score. A record whose raw best score is in [0.89495, 0.895) counts as found / flagged at 0.895 in
the calibration, and run-file does not flag it. Usage: python3 -I ce_h9_rounded_vs_raw.py <tree root>"""
import json, shutil, sys, tempfile
sys.dont_write_bytecode = True  # nothing written into the tree under test
from pathlib import Path
from unittest.mock import patch
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / "model"))
import benchmark_fingerprints as bf  # noqa: E402
import benchmark_semantic as sem  # noqa: E402
import benchmark_calibrate as cal  # noqa: E402
from test_benchmark_fingerprints import LONG_TEXT, fingerprint_file, records  # noqa: E402
from test_benchmark_semantic import embeddings, pin_embeddings  # noqa: E402

RAW = 0.89496  # rounds to 0.895, is below 0.895
T = 0.895


class Scorer:
    """scorer.best as NodeModel.best: RAW for any window holding the marker word, or every window if `all_raw`."""
    def __init__(self, all_raw=False):
        self.all_raw, self.calls = all_raw, 0

    def best(self, texts):
        self.calls += 1
        return [((RAW if self.all_raw or "zephyr" in t else 0.80), 0) for t in texts]


class Model(Scorer):  # NodeModel's place in check_corpus (run-file's path)
    from test_benchmark_semantic import StandInModel as _S  # adapted to H7: the runtime the tests' files record
    runtime = _S.runtime

    def __init__(self, *a, **k):
        super().__init__()

    def close(self):
        pass


def measure(raw):
    """(run-file flagged, calibration clean flagged, controls found, controls planted) with every score `raw`."""
    global RAW
    RAW = raw
    tmp = Path(tempfile.mkdtemp(prefix="cx-h9-"))
    try:
        rows = [{"text": f"Note {i}: a heron crossed the mill race at noon beside the old wall number {i}."} for i in range(30)]
        rows[5]["text"] += " A zephyr moved the reeds along the bank that morning."
        corpus = records(tmp, rows)
        emb = embeddings(tmp, texts=(LONG_TEXT,))
        pin_embeddings(emb, threshold=T)
        desc, _, emb_sha = sem.load_embeddings(emb)
        with patch.object(sem, "NodeModel", Model):  # run-file's path: check_corpus at the pin's threshold, raw scores
            record, queue = sem.check_corpus(corpus, emb, tmp / "models", bf.sha256_file(corpus), "0" * 64, benchmark_commit="0" * 40)
        assert record["windows"] > 0 and record["threshold"] == T
        scores = tmp / "clean-scores.jsonl"  # the calibration's clean scores: scan --threshold LOW --scores-out
        s = Scorer()
        sem.scan(corpus, desc, emb_sha, s, 0.86, desc["weights_sha256"], scores_out=scores)
        assert s.calls > 0
        clean_scores = {r["line"]: r["score"] for r in map(json.loads, scores.read_text().splitlines())}
        texts = {"texts": [{"id": "t0", "kind": "string", "words": len(bf.words(LONG_TEXT)), "text": LONG_TEXT}]}
        fp_path = fingerprint_file(tmp, texts=(LONG_TEXT,))
        planted_scorer = Scorer(all_raw=True)
        got = cal.calibrate(texts, bf.load(fp_path), fp_path, corpus, clean_scores, planted_scorer, desc, emb_sha,
                            desc["weights_sha256"], tmp / "scratch", thresholds=(T,))
        assert planted_scorer.calls > 0, "the planted records were not scored"
        return (record["flagged"], got["clean"]["semantic"][str(T)],
                sum(r["semantic"][str(T)] for r in got["controls"].values()),
                sum(r["planted"] for r in got["controls"].values()), clean_scores[6])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


ctrl = measure(0.8951)  # control: above the threshold raw and rounded: both sides must count it
assert ctrl[0] == 1 and ctrl[1] == 1 and ctrl[2] == ctrl[3], f"control disagrees: {ctrl}"
ctrl_low = measure(0.89494)  # control: below raw and rounded (0.8949): neither counts it
assert ctrl_low[:3] == (0, 0, 0), f"control disagrees: {ctrl_low}"
flagged, clean_flag, sem_found, planted, written = measure(0.89496)
print(f"controls: raw 0.8951 -> run-file {ctrl[0]}, calibration clean {ctrl[1]}, found {ctrl[2]}/{ctrl[3]}; "
      f"raw 0.89494 -> {ctrl_low[:3]}")
print(f"raw score 0.89496: run-file flags {flagged} record(s) at {T}; scores file says {written}; calibration counts "
      f"clean flagged {clean_flag}, semantic found {sem_found} of {planted} planted controls")
if flagged == 0 and (clean_flag > 0 or sem_found > 0):
    print(f"REPRODUCED: a raw best score of 0.89496 counts at {T} in the calibration ({clean_flag} clean flagged, "
          f"{sem_found}/{planted} controls found) and run-file flags none")
    sys.exit(1)
print("NOT REPRODUCED: calibration and run-file agree at the threshold")
