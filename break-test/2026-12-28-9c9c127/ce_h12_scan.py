"""H12, to queue: on a sample folder made again from raw (verify_v9_evidence.py --work W leaves it in W/arms), count
the holdout dialogues sharing more than half of their 10-word runs with one arm dialogue, every run counted, by two
measures: the holdout dialogue's own runs (HANDOFF.md's wording) and the shorter one's (the unit rule's). Prints counts
only. Usage: python3 -I ce_h12_scan.py <tree root> <arms folder>"""
import collections, hashlib, json, re, sys
from pathlib import Path
root, arms = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
SHINGLE = 10
def runs(text):
    w = re.findall(r"\w+", text.lower())
    return {hashlib.blake2b(" ".join(w[k:k + SHINGLE]).encode(), digest_size=8).digest() for k in range(len(w) - SHINGLE + 1)}
read = lambda p: [json.loads(l) for l in p.read_text(encoding="utf-8").split("\n") if l]
held = [runs(r["text"]) for r in read(arms / "holdout.records.jsonl")]
report = json.loads((arms / "arms.json").read_text(encoding="utf-8"))
for name in sorted(p.name for p in arms.glob("arm-*.records.jsonl")):
    data = (arms / name).read_bytes()
    assert hashlib.sha256(data).hexdigest() == report["files"][name], f"{name} is not the file arms.json names"
    rows = [r for r in read(arms / name) if r["source"] != "gutenberg-v9"]
    grams, posting = [runs(r["text"]) for r in rows], collections.defaultdict(list)
    for j, g in enumerate(grams):
        for x in g:
            posting[x].append(j)
    own = shorter = 0
    for g in held:
        shared = collections.Counter(j for x in g for j in posting.get(x, ()))
        own += any(n > 0.5 * len(g) for n in shared.values())
        shorter += any(n > 0.5 * min(len(g), len(grams[j])) for j, n in shared.items())
    print(f"{name}: holdout {len(held)}, arm dialogues {len(rows)}; over half by the holdout's own runs: {own}; "
          f"by the shorter one's runs: {shorter}")
