"""R9 (Aidal #35, 204506d): the mix candidates are described as "Hebrew S% of the training characters" and "25% Hebrew
characters", but hebrew_share counts every character of the he-IL utterances (spaces, digits, Latin) as Hebrew.

(1) From the committed fertility.json: an upper bound on the Hebrew-script share of each mix's training text, using
the he-IL train split's words and utterances (at least words - utterances spaces) and the Hebrew-block characters
in the English sample. (2) With $CX_HE_DATA (or argument 2): the exact count of Hebrew-block characters (U+0590 to
U+05FF) in he-IL train (counts only). (3) The phrases in the two documents and the code comment that call the share
Hebrew characters, and whether they say the share is of characters from he-IL utterances.
Usage: python3 -I ce_r9_hebrew_share.py <tree root> [data folder]
"""
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
data = Path(sys.argv[2]) if len(sys.argv) > 2 else (Path(os.environ["CX_HE_DATA"]) if os.environ.get("CX_HE_DATA") else None)
fert = json.loads((root / "model" / "hebrew" / "fertility.json").read_text(encoding="utf-8"))
toks = fert["tokenizers"]
some = next(r for r in toks.values() if "by_locale" in r)
tr = some["by_locale"]["he-IL"]["train"]
he_chars, words, utts = tr["characters"], tr["words"], tr["utterances"]
script = None
if data:
    sys.path.insert(0, str(root / "model"))
    import hebrew_fertility as hf  # noqa: E402
    rows = hf.load_massive(data / "massive" / "1.1")
    train = hf.utterances(rows["he-IL"], "train")
    script = sum(1 for u in train for ch in u if "\u0590" <= ch <= "\u05ff")
    print(f"he-IL train: {sum(map(len, train))} characters, {script} in the Hebrew block ({100 * script / sum(map(len, train)):.1f}%)")
for share in (10, 25, 50):
    r = toks.get(f"mix-he{share}-v8000")
    if not r or "failed" in r:
        continue
    en, he_in_en = r["english_characters"], r["hebrew_block_characters_in_english"]
    upper = (he_chars - (words - utts) + he_in_en) / (he_chars + en)
    exact = (script + he_in_en) / (he_chars + en) if script is not None else None
    print(f"mix-he{share}: hebrew_share {r['hebrew_share']}; Hebrew-script share at most {100 * upper:.1f}%"
          + (f", exactly {100 * exact:.1f}% (newlines not counted)" if exact is not None else ""))
phrases = []
for f in ("HEBREW_FERTILITY.md", "HEBREW_ROUTER.md", "hebrew_fertility.py"):
    text = " ".join((root / "model" / f).read_text(encoding="utf-8").split())
    for m in re.finditer(r"[^.|]{0,80}(?:Hebrew (?:S|\d+)% of the training characters|\d+% Hebrew characters|"
                         r"Hebrew per cent of the training characters)[^.|]{0,60}", text):
        phrases.append((f, m.group(0).strip()))
for f, p in phrases:
    print(f"{f}: ...{p}...")
defined = any("he-IL utterances" in p or "from he-IL" in p or "spaces" in p for _, p in phrases)
if phrases and not defined:
    print("REPRODUCED: the share is called Hebrew characters; it is the share of characters from he-IL utterances")
    sys.exit(1)
print("NOT REPRODUCED: each phrase says what the share counts" if phrases else "NOT REPRODUCED: no such phrase")
