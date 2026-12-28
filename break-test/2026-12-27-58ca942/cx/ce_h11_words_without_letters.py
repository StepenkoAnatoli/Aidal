"""H11 (Aidal #35): how many of the "words" (str.split runs) in MASSIVE he-IL hold no Hebrew letter, or no letter at all?

Counts only, never text. Checks the file's recorded sha256 first. fertility() divides tokens by sum(len(utt.split())).
Usage: python3 -I ce_h11_words_without_letters.py <tree root> [MASSIVE 1.1 dir]
"""
import collections
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
massive = Path(sys.argv[2] if len(sys.argv) > 2 else
               os.environ.get("CX_HE_DATA", "he-router-data") + "/massive/1.1")
sys.path.insert(0, str(root / "model"))
import hebrew_fertility as hf  # noqa: E402

path = massive / "data" / "he-IL.jsonl"
assert hf.sha256(path) == hf.FILES["data/he-IL.jsonl"], "not the recorded he-IL.jsonl"
fert = json.loads((root / "model" / "hebrew" / "fertility.json").read_text(encoding="utf-8"))
c = collections.defaultdict(collections.Counter)
with open(path, encoding="utf-8") as f:
    for line in filter(str.strip, f):
        r = json.loads(line)
        for w in r["utt"].split():
            k = c[r["partition"]]
            k["runs"] += 1
            if not any(ch in hf.LETTERS for ch in w):
                k["no Hebrew letter"] += 1
                k["no letter of any script" if not any(ch.isalpha() for ch in w) else "other-script letters"] += 1
for p in ("train", "dev", "test"):
    want = fert["tokenizers"]["v9-count"]["by_locale"]["he-IL"][p]["words"]
    assert c[p]["runs"] == want, f"{p}: {c[p]['runs']} runs, fertility.json has {want} words: probe counts differently"
desc = "; ".join(f"{p}: {c[p]['runs']} runs, {c[p]['no Hebrew letter']} with no Hebrew letter "
                 f"({c[p]['other-script letters']} other-script, {c[p]['no letter of any script']} no letter at all)"
                 for p in ("train", "dev", "test"))
if any(c[p]["no letter of any script"] for p in c):
    print("REPRODUCED: " + desc)
    sys.exit(1)
print("NOT REPRODUCED: " + desc)
sys.exit(0)
