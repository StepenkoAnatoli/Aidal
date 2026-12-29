"""R6-facts (Aidal #35, 204506d): which tables of HEBREW_FERTILITY.md are `hebrew_fertility.py table`'s output, line for
line, and whether the business benchmark table's numbers are those of hebrew/business_benchmark_tokens.json. Exit 0 if
the test, cost, dev and train tables are table()'s output and the business table agrees with the file; 1 otherwise.
Prints table headers and tokenizer names only. Usage: python3 -I ce_r6_facts.py <tree root>"""
import json, sys
from pathlib import Path
root = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(root / "model")); sys.dont_write_bytecode = True
import hebrew_fertility as hf  # noqa: E402
m = root / "model"
made = set(hf.table(json.loads((m / "hebrew" / "fertility.json").read_text(encoding="utf-8"))).splitlines())
doc = (m / "HEBREW_FERTILITY.md").read_text(encoding="utf-8").splitlines()
blocks, cur = [], None
for i, l in enumerate(doc, 1):
    if l.startswith("|"):
        if cur is None:
            cur = (i, []); blocks.append(cur)
        cur[1].append(l)
    else:
        cur = None
bench = json.loads((m / "hebrew" / "business_benchmark_tokens.json").read_text(encoding="utf-8"))["tokenizers"]
bad = []
for line, rows in blocks:
    inmade = all(r in made for r in rows)
    kind = "business" if "EN mean prompt tokens" in rows[0] else "other"
    print(f"table at line {line}, {len(rows) - 2} rows: {'all lines are table() output' if inmade else 'NOT table() output'}: {rows[0][:60]}")
    if kind == "business":
        for r in rows[2:]:
            c = [x.strip() for x in r.strip("|").split("|")]
            b = bench.get(c[0])
            if b is None:
                bad.append(f"business row {c[0]}: not in the file"); continue
            en, he = b["by_language"]["en"], b["by_language"]["he"]
            want = [str(en["mean_prompt_tokens"]), str(he["mean_prompt_tokens"]), str(he["max_prompt_tokens"]),
                    f"{100 * he['byte_fallback_share']:.1f}%"]
            if c[1:5] != want:
                bad.append(f"business row {c[0]}: {c[1:5]} != the file's {want}")
    elif not inmade:
        bad.append(f"table at line {line} is not table()'s output")
for b in bad:
    print(b)
print("FACTS DO NOT HOLD" if bad else "FACTS HOLD: the four MASSIVE tables are table()'s output; the business table agrees with the file")
sys.exit(1 if bad else 0)
