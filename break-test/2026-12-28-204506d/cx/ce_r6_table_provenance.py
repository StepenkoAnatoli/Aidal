"""R6 (Aidal #35, 204506d): HEBREW_FERTILITY.md says the test-split table is made by `hebrew_fertility.py table`, "as
are the two tables after it". Are the two tables after it in table()'s output?

Runs hf.table() on the committed fertility.json (no sentencepiece needed) and compares the header row of every table
in the document after the test-split table's sentence with the header rows table() prints.
Usage: python3 -I ce_r6_table_provenance.py <tree root>
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "model"))
import hebrew_fertility as hf  # noqa: E402

doc = (root / "model" / "HEBREW_FERTILITY.md").read_text(encoding="utf-8").splitlines()
made = hf.table(json.loads((root / "model" / "hebrew" / "fertility.json").read_text(encoding="utf-8"))).splitlines()
made_heads = {l for l in made if l.startswith("| ") and not l.startswith("| ---")
              and (l.startswith("| Tokenizer") or l.startswith("| Pieces"))}
start = next(i for i, l in enumerate(doc) if "hebrew_fertility.py table" in l and l.startswith("Made by"))
print("sentence: " + doc[start][:200])
tables, prev = [], ""
for i, l in enumerate(doc[start + 1:], start + 2):
    if l.startswith("|") and not prev.startswith("|"):
        tables.append((i, l))
    prev = l
claims_two = "two tables after it" in doc[start]
for n, (line, head) in enumerate(tables[:3]):
    print(f"table {n} (line {line}): {'made by table()' if head in made_heads else 'NOT in table() output'}: {head[:70]}")
if claims_two and not all(h in made_heads for _, h in tables[:3]):
    print("REPRODUCED: a table the sentence names is not made by `table`")
    sys.exit(1)
print("NOT REPRODUCED: every table the sentence names is in table()'s output")
