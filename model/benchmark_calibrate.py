#!/usr/bin/env python3
"""Calibrate and measure the benchmark fingerprint gate on planted controls (BENCHMARK_FINGERPRINTS.md).

Positives are the benchmark's own texts after each held-out attack of benchmark_attacks.py (paraphrased,
negated, quoted inside other text, split across two fields), each planted in a clean record of a scratch copy
of a corpus; negatives are the clean records. For each attack, group of texts (8 words or more: the ones the
semantic layer embeds; 4 to 7 words; 3 words) and layer (the exact layers that refuse, the short-text review
layer, the semantic layer at each threshold), it counts the positives found and the clean records flagged.
It prints and writes counts only: no text, no benchmark ID. The scratch copy is written to a new folder of
the run's own inside --scratch, outside every repository, and that folder alone is deleted at the end.

The clean records' semantic scores come from a scan of the clean corpus made beforehand
(benchmark_semantic.py scan --threshold LOW --scores-out SCORES); only the planted records are embedded here,
and each is planted in a different clean record whose own best score is below every threshold measured, so a
positive is found by its planted text, not by its host. With --exact-only, only the exact and short layers
are measured, and no model is needed. Standard library only on this side.

  python3 model/benchmark_calibrate.py --texts TEXTS --fingerprints FP --embeddings EMB --models DIR
      --corpus CORPUS --clean-scores SCORES --scratch DIR --out RESULT [--seed 27]
  python3 model/benchmark_calibrate.py --exact-only --texts TEXTS --fingerprints FP --corpus CORPUS
      --scratch DIR --out RESULT [--seed 27]
"""
import hashlib
import json
import random
import shutil
import tempfile
from pathlib import Path

import benchmark_attacks as attacks
import benchmark_fingerprints as bf
import benchmark_semantic as sem

# e5's cosines are compressed: against the embeddings of Aidal-Benchmark fdbebcf (0659bf9c...), every approved record's
# best score was 0.807 or more (median 0.8618), and 37 of the calibration's 30,414 clean records scored 0.90 or more
THRESHOLDS = tuple(round(0.86 + 0.005 * i, 3) for i in range(21))  # 0.86 to 0.96
BUDGET = 0.001  # the semantic layer may flag at most this share of the clean records at the chosen threshold
MARGIN = 0.01  # a host's own best score is at least this far below the lowest threshold


def groups(texts, fp):
    """The benchmark's distinct texts by group: "item" (an item's strings of two words or more, joined), "prompt"
    (a rendered prompt), "long" (a string of MIN_WORDS words or more), "short 4-7" and "short 3" (strings of those
    lengths). The canary line, which every bank file holds and the exact layer finds by its own digest, is left
    out."""
    k, canary = fp["canary"]
    out = {"item": [], "prompt": [], "long": [], "short 4-7": [], "short 3": []}
    seen = set()
    for t in texts["texts"]:
        ws = bf.words(t["text"])
        if tuple(ws) in seen or (len(ws) == k and bf.runs(ws, k) == [canary]):
            continue
        seen.add(tuple(ws))
        n = len(ws)
        key = (t["kind"] if t["kind"] in ("item", "prompt") else "long" if n >= sem.MIN_WORDS
               else "short 4-7" if 4 <= n < bf.N else "short 3" if n == 3 else None)
        if key:
            out[key].append(t["text"])
    return out


def hosts(corpus, clean_scores, exact, floor):
    """The lines of `corpus` a control may be planted in: records no exact layer matches or queues, whose best
    semantic score is below `floor` (any, with no scores), with a text field."""
    flagged = {m["line"] for m in exact["matches"] + exact["review"]}
    ok = []
    with open(corpus, encoding="utf-8") as f:
        for number, line in enumerate(f, 1):
            if line.strip() and number not in flagged and (clean_scores is None or clean_scores.get(number, 1.0) < floor):
                r = json.loads(line)
                if isinstance(r, dict) and isinstance(r.get("text"), str):
                    ok.append(number)
    return ok


def _create(path, what):
    """A new file at `path`, private (bf.require_private), opened for writing only if nothing is there: a link
    left in the scratch folder is not written through (Codex's review of 71ca7bf)."""
    return open(bf.require_private(path, what, must_exist=False), "x", encoding="utf-8", newline="\n")


def calibrate(texts, fp, fp_path, corpus, clean_scores, scorer, emb, emb_sha256, weights, scratch, seed=27,
              thresholds=THRESHOLDS):
    """The counts of every layer on planted controls in a scratch copy of `corpus` (see the module's text). With
    no scorer (and no clean scores), the exact and short layers only."""
    if scorer is None:
        thresholds = ()
    scratch = Path(scratch)
    # --scratch outside every repository before anything is made in it: checked by the name of the run's own folder
    # in it (a folder's link count is not one); each file is checked again where it is made (_create). It named
    # scratch/copy.jsonl, which nothing writes (break test of a714e75, H8)
    bf.require_private(scratch / "calibration-", "the scratch folder", must_exist=False)
    rng = random.Random(seed)
    clean_exact = bf.scan(corpus, fp)
    pool = hosts(corpus, clean_scores, clean_exact, min(thresholds) - MARGIN if thresholds else None)
    by_group = groups(texts, fp)
    controls = [(g, a, t) for g, ts in by_group.items() for t in ts for a in attacks.ATTACKS]
    if len(controls) > len(pool):
        raise SystemExit(f"Stop: {len(controls)} controls and only {len(pool)} clean records to plant them in.")
    chosen = rng.sample(pool, len(controls))
    planted = dict(zip(chosen, controls))  # line -> (group, attack, text)
    # a folder of this run's own inside --scratch, removed at the end, and nothing else (Codex's review of 71ca7bf:
    # an existing --scratch folder was removed whole)
    scratch.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="calibration-", dir=scratch))
    copy, subset = work / "copy.jsonl", work / "planted.jsonl"
    subset_lines = []
    try:
        with open(corpus, encoding="utf-8") as f, _create(copy, "the scratch copy of the corpus") as c, \
                _create(subset, "the planted records") as s:
            for number, line in enumerate(f, 1):
                if number in planted:
                    g, a, t = planted[number]
                    line = json.dumps(attacks.plant(json.loads(line), a, t, rng), ensure_ascii=False) + "\n"
                    s.write(line)
                    subset_lines.append(number)
                c.write(line)
        exact = bf.scan(copy, fp)
        planted_scores = {}
        if scorer is not None:
            scores_path = work / "planted-scores.jsonl"
            _create(scores_path, "the planted records' scores").close()
            sem.scan(subset, emb, emb_sha256, scorer, min(thresholds), weights, scores_out=scores_path)
            planted_scores = {subset_lines[r["line"] - 1]: r["score"]
                              for r in map(json.loads, scores_path.read_text(encoding="utf-8").splitlines())}
    finally:
        shutil.rmtree(work, ignore_errors=True)
    refused = {m["line"] for m in exact["matches"]}
    queued = {m["line"] for m in exact["review"]}
    clean_lines = [n for n in (clean_scores or {}) if n not in planted]  # records with a window (8 words+)
    table = {}
    for g in by_group:
        for a in attacks.ATTACKS:
            lines = [n for n, (g2, a2, _) in planted.items() if (g2, a2) == (g, a)]
            if not lines:
                continue
            row = {"planted": len(lines), "exact_refuse": sum(n in refused for n in lines),
                   "short_review": sum(n in queued for n in lines),
                   "exact_or_short": sum(n in refused or n in queued for n in lines),
                   "semantic": {str(t): sum(planted_scores.get(n, -1) >= t for n in lines) for t in thresholds}}
            row["any_layer"] = {str(t): sum(n in refused or n in queued or planted_scores.get(n, -1) >= t
                                            for n in lines) for t in thresholds}
            table[f"{g} / {a}"] = row
    clean = {"records": clean_exact["records"] - len(planted), "scored": len(clean_lines),
             "exact_refuse": sum(1 for m in exact["matches"] if m["line"] not in planted),
             "short_review": sum(1 for m in exact["review"] if m["line"] not in planted),
             "semantic": {str(t): sum(clean_scores[n] >= t for n in clean_lines) for t in thresholds}}
    budget = int(BUDGET * clean["records"])
    within = [t for t in thresholds if clean["semantic"][str(t)] <= budget]
    return {"seed": seed, "thresholds": list(thresholds), "budget": budget, "chosen": min(within) if within else None,
            "corpus_sha256": clean_exact["sha256"], "fingerprints_sha256": bf.sha256_file(fp_path),
            "embeddings_sha256": emb_sha256, "weights_sha256": weights, "model": emb["model"] if emb else None,
            "groups": {g: len(ts) for g, ts in by_group.items()}, "controls": table, "clean": clean}


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Measure the benchmark gate's layers on planted controls.")
    for name in ("texts", "fingerprints", "corpus", "scratch", "out"):
        ap.add_argument("--" + name, required=True)
    for name in ("embeddings", "models", "clean-scores"):
        ap.add_argument("--" + name)
    ap.add_argument("--exact-only", action="store_true", help="measure the exact and short layers only")
    ap.add_argument("--seed", type=int, default=27)
    ap.add_argument("--threads", type=int, help="the model's CPU threads (default: the runtime's)")
    a = ap.parse_args()
    texts, _ = sem.load_texts(a.texts)
    fp = bf.load(a.fingerprints)
    if a.exact_only:
        result = calibrate(texts, fp, a.fingerprints, a.corpus, None, None, None, None, None, a.scratch, a.seed)
        Path(a.out).write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
        print(f"exact and short layers; controls: {sum(r['planted'] for r in result['controls'].values())}; "
              f"counts in {a.out}")
        return
    if not (a.embeddings and a.models and a.clean_scores):
        ap.error("--embeddings, --models and --clean-scores are needed unless --exact-only")
    emb, _, emb_sha256 = sem.load_embeddings(a.embeddings)
    weights = sem.weights_sha256(a.models)
    if weights != emb["weights_sha256"]:
        raise SystemExit("Stop: the model in --models is not the one the embeddings were made with (weights hash).")
    clean_scores = {r["line"]: r["score"] for r in map(json.loads, Path(a.clean_scores).read_text().splitlines())}
    model = sem.NodeModel(a.models, embeddings=a.embeddings, threads=a.threads, expect_sha256=emb_sha256)
    try:
        result = calibrate(texts, fp, a.fingerprints, a.corpus, clean_scores, model, emb, emb_sha256, weights,
                           a.scratch, a.seed)
    finally:
        model.close()
    Path(a.out).write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(f"chosen threshold {result['chosen']} (clean records flagged at most {result['budget']}); "
          f"controls: {sum(r['planted'] for r in result['controls'].values())}; counts in {a.out}")


if __name__ == "__main__":
    main()
