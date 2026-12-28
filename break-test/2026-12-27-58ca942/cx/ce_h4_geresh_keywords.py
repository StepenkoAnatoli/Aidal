"""H4 (Aidal #35): keywords written with an ASCII apostrophe miss words written with a geresh U+05F3 (or U+2019).

Mechanism on made-up strings (the keyword itself with its apostrophe swapped), then counts on MASSIVE he-IL train and
dev (never test): utterances that a keyword matches only once the apostrophe forms are folded, and on dev how many
routes change. Counts only, never text.
Usage: python3 -I ce_h4_geresh_keywords.py <tree root> [MASSIVE 1.1 dir]
"""
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
massive = Path(sys.argv[2] if len(sys.argv) > 2 else
               os.environ.get("CX_HE_DATA", "he-router-data") + "/massive/1.1")
sys.path.insert(0, str(root / "model"))
import hebrew_router_baseline as hr  # noqa: E402

FORMS = "\u05f3\u2019\u2018\u0060\u00b4\u02bc"  # geresh and look-alikes, folded to U+0027


def fold(s):
    return s.translate({ord(c): "'" for c in FORMS})


rules = json.loads(hr.RULES.read_text(encoding="utf-8"))["scenarios"]
apos = [(s, i, k) for s, kws in rules.items() for i, k in enumerate(kws) if "'" in k]
assert apos, "no keyword holds U+0027: nothing to probe"
mech = []
for s, i, k in apos:
    variant = k.lstrip("=").replace("'", "\u05f3")
    mech.append((hr.matches(k, k.lstrip("=")), hr.matches(k, variant)))  # (control: as written, variant)
assert all(a for a, _ in mech), "a keyword does not match its own word: probe defect"
rows = hr.load_rows(massive, ("train", "dev"))  # the router's own loader: hash-checked, no test text kept
assert sum(r["partition"] == "dev" for r in rows) == 2033 and all("utt" not in r for r in rows if r["partition"] == "test")
missed = {}
for s, i, k in apos:
    for p in ("train", "dev"):
        texts = [r for r in rows if r["partition"] == p]
        only_folded = [r for r in texts if not hr.matches(k, r["utt"]) and hr.matches(fold(k), fold(r["utt"]))]
        missed[(s, i, p)] = (len(only_folded), sum(r["scenario"] == s for r in only_folded))
dev = [r for r in rows if r["partition"] == "dev"]
frules = {s: [fold(k) for k in kws] for s, kws in rules.items()}
before = [hr.route(rules, r["utt"]) for r in dev]
after = [hr.route(frules, fold(r["utt"])) for r in dev]
changed = sum(a != b for a, b in zip(before, after))
gain = sum(b == r["scenario"] for b, r in zip(after, dev)) - sum(a == r["scenario"] for a, r in zip(before, dev))
desc = (f"keywords with U+0027: {[(s, i) for s, i, _ in apos]}; made-up variant with U+05F3 matches: {[v for _, v in mech]}; "
        f"utterances matched only after folding (scenario, index, split): (all, of that scenario) "
        f"{ {f'{s}#{i}/{p}': v for (s, i, p), v in missed.items()} }; dev routes changed by folding {changed}, correct {gain:+d}")
if any(v[0] for v in missed.values()):
    print("REPRODUCED: " + desc)
    sys.exit(1)
print("NOT REPRODUCED: " + desc)
sys.exit(0)
