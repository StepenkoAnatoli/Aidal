"""H3 (Aidal #35): does MASSIVE 1.1 he-IL hold digits, gershayim or maqaf, which the documents say it does not?

Counts only, never text. Checks the file against the tree's recorded sha256 first, and that the tree's documents
still make the claims. If sentencepiece is importable and a mix-he25-v8000 model is given, also counts the train
characters that are not pieces of it (code points and counts only).
Usage: python3 -I ce_h3_massive_marks.py <tree root> [MASSIVE 1.1 dir] [mix-he25-v8000.model]
"""
import collections
import json
import os
import sys
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
massive = Path(sys.argv[2] if len(sys.argv) > 2 else
               os.environ.get("CX_HE_DATA", "he-router-data") + "/massive/1.1")
sys.path.insert(0, str(root / "model"))
import hebrew_fertility as hf  # noqa: E402

fert = (root / "model" / "HEBREW_FERTILITY.md").read_text(encoding="utf-8")
router = (root / "model" / "HEBREW_ROUTER.md").read_text(encoding="utf-8")
claims = {"fertility 'no digits'": "no digits" in " ".join(fert.split()),
          "fertility 'marks MASSIVE does not use'": "marks MASSIVE does not use" in " ".join(fert.split()),
          "router 'no digits'": "no digits" in " ".join(router.split())}
path = massive / "data" / "he-IL.jsonl"
assert hf.sha256(path) == hf.FILES["data/he-IL.jsonl"], "not the recorded he-IL.jsonl"
MARKS = {"U+05F4 gershayim": "\u05f4", "U+05BE maqaf": "\u05be", "U+05F3 geresh": "\u05f3", "U+0022": '"',
         "U+0027": "'", "U+2019": "\u2019", "U+00A0": "\u00a0"}
occ = collections.defaultdict(collections.Counter)
utts = collections.defaultdict(collections.Counter)
n = collections.Counter()
train_chars = collections.Counter()
with open(path, encoding="utf-8") as f:
    for line in filter(str.strip, f):
        r = json.loads(line)
        p, u = r["partition"], r["utt"]
        n[p] += 1
        if p == "train":
            train_chars.update(u)
        feats = {k: u.count(c) for k, c in MARKS.items()}
        feats["ASCII digits"] = sum("0" <= c <= "9" for c in u)
        feats["any digit (isdigit)"] = sum(c.isdigit() for c in u)
        feats["punctuation (category P)"] = sum(unicodedata.category(c).startswith("P") for c in u)
        for k, v in feats.items():
            occ[p][k] += v
            utts[p][k] += v > 0
assert sum(n.values()) == 16521, "row count is not MASSIVE 1.1 he-IL's"
lines = []
for p in ("train", "dev", "test"):
    lines.append(f"{p} ({n[p]} utts): " + ", ".join(f"{k} {occ[p][k]} in {utts[p][k]}" for k in occ[p]))
print("\n".join("  " + x for x in lines), file=sys.stderr)
if len(sys.argv) > 3:
    try:
        import sentencepiece as spm
        sp = spm.SentencePieceProcessor(model_file=sys.argv[3])
        notp = {f"U+{ord(c):04X}": k for c, k in train_chars.items() if not c.isspace() and sp.piece_to_id(c) == sp.unk_id()}
        print(f"  train characters that are not pieces of {Path(sys.argv[3]).name}: {notp}", file=sys.stderr)
    except ImportError:
        print("  (sentencepiece not importable: piece check skipped)", file=sys.stderr)
bad = [f"{k} {sum(occ[p][k] for p in occ)}" for k in ("U+05F4 gershayim", "U+05BE maqaf", "ASCII digits", "any digit (isdigit)")
       if sum(occ[p][k] for p in occ)]
held = [k for k, v in claims.items() if v]
if bad and held:
    print(f"REPRODUCED: he-IL holds {', '.join(bad)} (all splits) while the documents claim {held}")
    sys.exit(1)
print(f"NOT REPRODUCED: found {bad or 'none'}; claims still made: {held}")
sys.exit(0)
