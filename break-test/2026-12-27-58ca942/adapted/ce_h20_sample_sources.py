"""Adapted on 28 December 2026 for heads from 0961710 on, whose english_records() takes the corpus file's bytes: the
script passes bytes where the function asks for them, and the path otherwise. Nothing else changed.

H20 (Aidal #35): is each English sample (the first records in sha256-of-id order) "a spread over every source"?

On the corpus the candidates used (sha256 checked against fertility.json). The sample sizes come from the module's
own english_sample with the committed Hebrew character count; the sources come from a second read of the corpus in
the same order, checked to give exactly hf.english_records()'s texts. Records and characters per source.
Usage: python3 -I ce_h20_sample_sources.py <tree root> [corpus.records.jsonl]
"""
import collections
import hashlib
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
corpus = Path(sys.argv[2] if len(sys.argv) > 2 else os.environ.get("CX_V9_CORPUS", "corpus.records.jsonl"))
sys.path.insert(0, str(root / "model"))
import hebrew_fertility as hf  # noqa: E402


def _english(p):  # adapted on 28 December 2026: from 0961710 on, english_records takes the corpus file's bytes
    import inspect
    first = next(iter(inspect.signature(hf.english_records).parameters))
    return hf.english_records(p.read_bytes() if first == "raw" else p)

fert = json.loads((root / "model" / "hebrew" / "fertility.json").read_text(encoding="utf-8"))
assert hf.sha256(corpus) == fert["candidates"]["corpus_sha256"]
english = _english(corpus)
with open(corpus, encoding="utf-8") as f:
    rows = [json.loads(line) for line in f if line.strip()]
rows.sort(key=lambda r: hashlib.sha256(r["id"].encode()).hexdigest())
assert [hf.clean(r["text"]) for r in rows] == english, "my order is not the module's"
sources = sorted({r["source"] for r in rows})
he_chars = fert["candidates"]["hebrew_characters"]
out, missing = {}, []
for share in hf.SHARES:
    sample = hf.english_sample(english, he_chars * (100 - share) / share)
    n = len(sample)
    assert n == fert["tokenizers"][f"mix-he{share}-v6000"]["english_records"]
    rc, cc = collections.Counter(), collections.Counter()
    for r, text in zip(rows[:n], sample):
        rc[r["source"]] += 1
        cc[r["source"]] += len(text)
    tot = sum(cc.values())
    out[share] = {s: (rc[s], round(100 * cc[s] / tot, 1)) for s in sources}
    missing += [f"{s} at {share}%" for s in sources if not rc[s]]
whole = collections.Counter()
for r, text in zip(rows, english):
    whole[r["source"]] += len(text)
tw = sum(whole.values())
desc = (f"(records, % of characters) per source: " + "; ".join(f"he{s}: {v}" for s, v in out.items()) +
        f"; whole corpus % of characters: { {s: round(100 * whole[s] / tw, 1) for s in sources} }")
if missing:
    print(f"REPRODUCED: sample misses {missing}; " + desc)
    sys.exit(1)
print("NOT REPRODUCED: every sample holds every source; " + desc)
sys.exit(0)
