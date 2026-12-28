"""H11: corpus_split's train/validation split keeps no #n family together when the copies' texts differ, so copies of
one conversation straddle an arm's own validation split. Usage: <script> <root>"""
import sys
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "model"))
import corpus_split as cs

calls = {"n": 0}
real = cs.split_records
line = lambda tag, n: " ".join(f"{tag}w{j}" for j in range(n))
others = [dict(id=f"taskmaster1:self-dialogs:dlg-o{i}", source="taskmaster1-v9", group=f"taskmaster1:self-dialogs:dlg-o{i}",
               text="Customer: " + line(f"o{i}x", 40)) for i in range(200)]

def sides(variant, identical=False):
    base = line("fam", 40)
    fam = [dict(id=f"taskmaster1:woz-dialogs:dlg-x{variant}#{k}", source="taskmaster1-v9",
                group=f"taskmaster1:woz-dialogs:dlg-x{variant}#{k}",
                text="Customer: " + base + ("" if identical else f" v{variant}edit{k}")) for k in range(1, 7)]
    calls["n"] += 1
    _, _, manifest = real(others + fam)
    where = {a["id"]: a["split"] for a in manifest["assignments"]}
    return {where[r["id"]] for r in fam}

found = next((v for v in range(200) if sides(v) == {"train", "validation"}), None)
ctrl = sides(found if found is not None else 0, identical=True)  # control: copies with the same text share a key
assert calls["n"] > 0
print(f"first family variant in 0..199 whose six one-word-edited copies fall on both sides: {found}")
print(f"control (the six copies identical): sides {sorted(ctrl)}")
if len(ctrl) != 1:
    print("PROBE DEFECT: identical copies straddled"); sys.exit(2)
if found is not None:
    print(f"REPRODUCED: with variant {found}, copies #1..#6 of one Taskmaster-1 id that differ by one word are split "
          "between train and validation by corpus_split.split_records"); sys.exit(1)
print("NOT REPRODUCED"); sys.exit(0)
