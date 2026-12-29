"""R5 (Aidal #35, 204506d): HEBREW_FERTILITY.md's summary says every mix candidate has "at most 0.05% byte fallback on
any split", while byte_fallback_share is rounded to 4 places and the document's own dev table prints a 0.1% cell.

(1) From the committed files: the summary sentence, the largest he-IL byte_fallback_share of a mix row in
fertility.json, and the HE byte fallback cells of the document's tables that are not 0.0%. (2) With $CX_HE_DATA (or
argument 2): the exact share, byte pieces over all pieces, of every mix candidate on each he-IL split, counted with
the candidates' models on MASSIVE 1.1 (counts only; no text is printed). REPRODUCED when the summary's bound is not
what the committed numbers or the exact counts support.
Usage: python3 -I ce_r5_byte_share_bound.py <tree root> [data folder]   (step 2 needs sentencepiece)
"""
import json
import os
import re
import sys
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
data = Path(sys.argv[2]) if len(sys.argv) > 2 else (Path(os.environ["CX_HE_DATA"]) if os.environ.get("CX_HE_DATA") else None)
doc = (root / "model" / "HEBREW_FERTILITY.md").read_text(encoding="utf-8")
fert = json.loads((root / "model" / "hebrew" / "fertility.json").read_text(encoding="utf-8"))
flat = " ".join(doc.split())
summary = re.findall(r"(?:(?<=\. )|^)\S[^\n]*?byte fallback on any split[^\n]*?\.(?= |$)", flat)[:1]
summary = [x[x.rfind("- **") if "- **" in x else 0:] for x in summary]
print("summary: " + " | ".join(summary)[:300])
m = max((r["by_locale"]["he-IL"][s]["byte_fallback_share"], n, s) for n, r in fert["tokenizers"].items()
        if n.startswith("mix") and "failed" not in r for s in ("train", "dev", "test"))
print(f"largest rounded he-IL byte_fallback_share of a mix row: {m[0]} ({m[1]}, {m[2]})")
col = None
cells = []
for line in doc.splitlines():
    if line.startswith("| Tokenizer | Pieces |"):  # the MASSIVE tables, not the business benchmark's
        heads = [h.strip() for h in line.strip("|").split("|")]
        col = heads.index("HE byte fallback") if "HE byte fallback" in heads else None
    elif col is not None and line.startswith("| mix-"):
        c = [x.strip() for x in line.strip("|").split("|")]
        if len(c) > col and c[col] not in ("0.0%",):
            cells.append(f"{c[0]}: {c[col]}")
    elif not line.startswith("|"):
        col = None
print("mix rows whose HE byte fallback cell is not 0.0%: " + (", ".join(cells) or "none"))
bound = re.search(r"at most ([0-9.]+)% byte fallback", " ".join(summary))
claimed = Fraction(bound.group(1)) / 100 if bound else None
problems = []
explained = any(x.split(": ")[1] in " ".join(summary) for x in cells)
if claimed is None:
    problems.append("PROBE: no bound found in the summary")
elif any(Fraction(x.split(": ")[1].rstrip("%")) / 100 > claimed for x in cells) and not explained:
    problems.append("the document's own table prints a mix cell above the summary's bound, and the summary does not say why")
if claimed is not None and Fraction(str(m[0])) >= claimed and not data:
    problems.append(f"the bound rests on a rounded value, {m[0]}, whose true share can be up to {m[0] + 0.00005:.5f}")
if data:
    sys.path.insert(0, str(root / "model"))
    import sentencepiece as spm  # noqa: E402
    import hebrew_fertility as hf  # noqa: E402
    rows = hf.load_massive(data / "massive" / "1.1")
    exact = []
    for model in sorted((data / "candidates2").glob("mix-*.model")):
        sp = spm.SentencePieceProcessor(model_file=str(model))
        for s in ("train", "dev", "test"):
            ids = [i for u in hf.utterances(rows["he-IL"], s) for i in sp.encode(u)]
            exact.append((Fraction(sum(map(sp.is_byte, ids)), len(ids)), model.stem, s, sum(map(sp.is_byte, ids)), len(ids)))
    top = max(exact)
    print(f"exact: largest he-IL byte share {top[3]}/{top[4]} = {float(top[0]) * 100:.4f}% ({top[1]}, {top[2]}); "
          f"cells above 0.05%: {sum(e[0] > Fraction(5, 10000) for e in exact)} of {len(exact)}")
    if claimed is not None and top[0] > claimed:
        problems.append(f"the exact share {float(top[0]) * 100:.4f}% is above the bound")
if problems:
    print("REPRODUCED: " + "; ".join(problems))
    sys.exit(1)
print("NOT REPRODUCED: the summary's bound holds and agrees with the tables")
