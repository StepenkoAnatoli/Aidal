"""H7: two near-copies (80% of runs shared, counting all) are not joined when their shared lines are stock lines, so
the holdout rule fails for a family of two, not only for more than 100. Usage: <script> <root>"""
import sys
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "model"))
import build_v9_english as b

calls = {"units": 0}
real = b._holdout_units
def spy(rows):
    calls["units"] += 1
    return real(rows)
b._holdout_units = spy  # sample_arms calls it through the module

line = lambda tag, n: " ".join(f"{tag}w{j}" for j in range(n))
P = [line(f"p{k}", 30) for k in (1, 2, 3)]
def dlg(i, text):
    rid = f"taskmaster1:self-dialogs:dlg-{i}"
    return dict(id=rid, source="taskmaster1-v9", group=rid, repeat=1, source_refs=["x"], text=text)
A = dlg("A", " ".join(P) + " " + line("a", 20))
B = dlg("B", " ".join(P) + " " + line("b", 20))
background = [dlg(f"bg{k}-{i}", P[k] + " " + line(f"bg{k}x{i}x", 60)) for k in range(3) for i in range(110)]
books = [dict(id=f"gutenberg:1:{i}", source="gutenberg-v9", group="gutenberg:1", repeat=1, source_refs=["x"],
              text=line(f"book{i}x", 800)) for i in range(140)]

def runs(text):
    w = text.lower().split()
    return {" ".join(w[k:k + b.SHINGLE]) for k in range(len(w) - b.SHINGLE + 1)}
share_all = len(runs(A["text"]) & runs(B["text"])) / min(len(runs(A["text"])), len(runs(B["text"])))

def together(rows):
    for u in b._holdout_units(rows):
        ids = {r["id"] for r in u}
        if A["id"] in ids:
            return B["id"] in ids
    raise AssertionError("A is in no unit")
joined = together([A, B] + background)
joined_ctrl = together([A, B])  # control: the same pair with no background, so its shared lines are not stock

split_seed = None
if not joined:
    count = lambda r: len(r["text"].split())
    for seed in range(60):
        got = b.sample_arms([A, B] + background + books, count, seed=seed)
        held = {r["id"] for r in got["holdout"]}
        arm = {r["id"] for r in got["arms"]["60-40"]}
        if (A["id"] in held and B["id"] in arm) or (B["id"] in held and A["id"] in arm):
            split_seed = seed
            break
assert calls["units"] >= 2, "_holdout_units never ran"
print(f"A and B share {share_all:.0%} of the shorter one's 10-word runs, counting every run; family size 2")
print(f"joined with 330 background records holding each line: {joined}; control without background: {joined_ctrl}")
print(f"first seed in 0..59 with one of A, B held out and the other in arm 60-40: {split_seed}")
if not joined_ctrl:
    print("PROBE DEFECT: the pair is not joined even without stock lines"); sys.exit(2)
if not joined and split_seed is not None:
    print(f"REPRODUCED: two near-copies sharing {share_all:.0%} of their runs (all counted) are not joined, and at seed "
          f"{split_seed} one is held out and the other trains in arm 60-40"); sys.exit(1)
print("NOT REPRODUCED"); sys.exit(0)
