#!/usr/bin/env python3
"""Zero-training baseline for the Hebrew intent router (HEBREW_ROUTER.md): keyword rules on MASSIVE he-IL.

The rules (model/hebrew/keyword_rules.json) name Hebrew keywords per MASSIVE scenario, and nothing is
learned from data. They were written from 8 he-IL train utterances per scenario drawn outside the
repository (no committed code draws the "seed 1" sample their text names) and committed in ee4ccfc, before
the dev result. keyword_baseline_dev.json was made by main() as committed in ee4ccfc and 3814488, which
read MASSIVE through hebrew_fertility.load_massive: every split's text, test included, was kept in memory,
and only dev was scored. At 58ca942 it was made again through load_rows, byte for byte the same, so dev
was scored at least twice. The test split is held for the router's final evaluation, so this refuses to
score it, and its loader (load_rows) keeps no test utterance text: every line of he-IL.jsonl is parsed to
read its split, and a test line's text is dropped there. Scenario level only (18 labels), not the 60 intents.

  python3 model/hebrew_router_baseline.py --massive DIR/1.1 > model/hebrew/keyword_baseline_dev.json
      rules_sha256 there names the rules file, not the scorer (PREFIXES, stems, matches, route and
      evaluate here); the committed result was scored by them as committed in ee4ccfc
  python3 model/hebrew_router_baseline.py --massive DIR/1.1 --labels > model/hebrew/labels.json
      utterances per intent and split, and per product under model/hebrew/product_map.json (labels only)

Standard library only.
"""
import argparse
import collections
import hashlib
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hebrew_fertility as hf  # noqa: E402  (check_files and FILES: MASSIVE's recorded file hashes)

RULES = HERE / "hebrew" / "keyword_rules.json"
HELD = "Stop: the test split is held for the router's final evaluation (HEBREW_ROUTER.md)"
PRODUCTS = HERE / "hebrew" / "product_map.json"
PREFIXES = set("ובהלמשכ")


def load_rows(root, splits, check=True):
    """MASSIVE he-IL rows (id, partition, scenario, intent) in file order, with the utterance text (utt) only for the
    splits named; splits=() gives labels only, for statistics. The text of a test line is never kept: the router is
    built on train and tuned on dev. hebrew_fertility.load_massive, which keeps every split's text, is for the
    fertility measurement only."""
    if "test" in splits:
        raise SystemExit(HELD)
    root = Path(root)
    name = "data/he-IL.jsonl"
    raw = (root / name).read_bytes()  # read once, here: the bytes hashed are the bytes parsed
    if check:  # the files the router reads; he-IL.jsonl's text is not kept past this function
        hf.check_files(root, ("LICENSE", "NOTICE.md"))
        got = hashlib.sha256(raw).hexdigest()
        if got != hf.FILES[name]:
            raise SystemExit(f"Stop: {root / name} has sha256 {got}, not the recorded {hf.FILES[name]}")
    rows = []
    with io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8") as f:  # the lines open() would give
        for line in filter(str.strip, f):
            r = json.loads(line)
            row = {k: r[k] for k in ("id", "partition", "scenario", "intent")}
            if r["partition"] in splits:
                row["utt"] = r["utt"]
            rows.append(row)
    return rows


def stems(word):
    """The word, and the word without one or two of the prefix letters ו ה ב ל מ ש כ."""
    out = [word]
    if len(word) > 1 and word[0] in PREFIXES:
        out.append(word[1:])
        if len(word) > 2 and word[1] in PREFIXES:
            out.append(word[2:])
    return out


def matches(keyword, text):
    if " " in keyword:
        return keyword in text
    words = text.split()
    if keyword.startswith("="):
        k = keyword[1:]
        return any(k in (stems(w) if len(k) >= 3 else [w]) for w in words)
    return any(s.startswith(keyword) for w in words for s in stems(w))


def route(rules, text):
    """The scenario with the most matching keywords, or None for a tie or no match (abstain)."""
    scores = {s: sum(matches(k, text) for k in kws) for s, kws in rules.items()}
    best = max(scores.values())
    top = [s for s, v in scores.items() if v == best]
    return top[0] if best > 0 and len(top) == 1 else None


def evaluate(rules, rows, train_rows):
    gold = [r["scenario"] for r in rows]
    pred = [route(rules, r["utt"]) for r in rows]
    n, covered = len(rows), sum(p is not None for p in pred)
    correct = sum(p == g for p, g in zip(pred, gold))
    per = {}
    for s in sorted(rules):
        tp = sum(p == g == s for p, g in zip(pred, gold))
        fp = sum(p == s != g for p, g in zip(pred, gold))
        fn = sum(g == s != p for p, g in zip(pred, gold))
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        per[s] = {"gold": tp + fn, "predicted": tp + fp, "abstained": sum(g == s and p is None for p, g in zip(pred, gold)),
                  "precision": round(prec, 3), "recall": round(rec, 3),
                  "f1": round(2 * prec * rec / (prec + rec), 3) if prec + rec else 0.0}
    confusions = collections.Counter((g, p) for p, g in zip(pred, gold) if p is not None and p != g)
    major_s = collections.Counter(r["scenario"] for r in train_rows).most_common(1)[0][0]
    major_i = collections.Counter(r["intent"] for r in train_rows).most_common(1)[0][0]
    return {"utterances": n, "answered": covered, "abstained": n - covered, "correct": correct,
            "coverage": round(covered / n, 3), "precision_when_answering": round(correct / covered, 3) if covered else 0.0,
            "accuracy_abstain_counted_wrong": round(correct / n, 3),
            "scenario_macro_f1": round(sum(v["f1"] for v in per.values()) / len(per), 3),
            "majority_floor": {"scenario": major_s, "scenario_accuracy": round(gold.count(major_s) / n, 3),
                               "intent": major_i,
                               "intent_accuracy": round(sum(r["intent"] == major_i for r in rows) / n, 3)},
            "by_scenario": per,
            "top_confusions": [{"gold": g, "predicted": p, "count": c} for (g, p), c in confusions.most_common(10)]}


def labels(rows, product_map):
    """Counts of labels only (no text): per intent and split, and per product."""
    splits = ("train", "dev", "test")
    intents = sorted({r["intent"] for r in rows})
    if set(intents) != set(product_map["intents"]):
        raise SystemExit("Stop: product_map.json must map exactly the dataset's intents")
    count = collections.Counter((r["intent"], r["partition"]) for r in rows)
    by_intent = {i: {"scenario": i.split("_")[0], "product": product_map["intents"][i],
                     **{s: count[(i, s)] for s in splits}} for i in intents}
    by_product = {p: {s: sum(v[s] for v in by_intent.values() if v["product"] == p) for s in splits}
                  for p in product_map["products"]}
    by_product = {p: dict(v, intents=sum(x["product"] == p for x in by_intent.values())) for p, v in by_product.items()}
    return {"intents": len(intents), "scenarios": len({r["scenario"] for r in rows}),
            "utterances": {s: sum(r["partition"] == s for r in rows) for s in splits},
            "intents_absent": {s: [i for i in intents if not count[(i, s)]] for s in splits},
            "by_product": by_product, "by_intent": by_intent}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--massive", required=True)
    ap.add_argument("--split", default="dev", choices=["dev", "train", "test"])
    ap.add_argument("--labels", action="store_true", help="count labels per split and product instead")
    args = ap.parse_args()
    if args.split == "test":  # with --labels too (break test of 204506d, R7)
        raise SystemExit(HELD)
    if args.labels:
        data = load_rows(args.massive, ())
        raw = PRODUCTS.read_bytes()  # read once: the map hashed is the map used
        print(json.dumps({"product_map_sha256": hashlib.sha256(raw).hexdigest(),
                          **labels(data, json.loads(raw.decode("utf-8")))}, indent=2))
        return
    raw = RULES.read_bytes()  # read once: the rules scored are the bytes hashed
    rules = json.loads(raw.decode("utf-8"))["scenarios"]
    data = load_rows(args.massive, (args.split,))
    rows = [r for r in data if r["partition"] == args.split]
    result = {"rules": str(RULES.relative_to(HERE.parent)), "rules_sha256": hashlib.sha256(raw).hexdigest(),
              "split": args.split, **evaluate(rules, rows, [r for r in data if r["partition"] == "train"])}
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
