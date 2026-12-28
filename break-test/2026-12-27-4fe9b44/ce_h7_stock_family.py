"""CE-H7 (break test of Aidal PR #31 at 4fe9b44): HANDOFF.md said the holdout rule leaves no holdout dialogue sharing
more than half of its 10-word runs with an arm dialogue. The rule does not count a run found in more than COMMON (100)
records, so a family of more than 100 near-copies (one stock body, a short varying tail) is not joined and is split
between the holdout and the arms; a family of 60 is joined. Made-up records only.

  python3 -I ce_h7_stock_family.py <tree>          (the tree's root: it reads HANDOFF.md; from an empty temp dir)

The rule is the same on the fixed head; HANDOFF.md states the exception instead. Exit 1 and "REPRODUCED" when the
family of 120 is split and HANDOFF.md still says no holdout dialogue shares more than half; exit 0 and "NOT
REPRODUCED (limit stated)" when HANDOFF.md no longer says so; exit 2 when the family is not split (the rule changed)."""
import os, re, shutil, sys, tempfile

root = os.path.abspath(sys.argv[1])
T = tempfile.mkdtemp()
try:
    shutil.copytree(os.path.join(root, "model"), os.path.join(T, "model"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
    sys.path.insert(0, os.path.join(T, "model"))
    import build_v9_english as b

    def runs(text):
        w = re.findall(r"\w+", text.lower())
        return {" ".join(w[k:k + b.SHINGLE]) for k in range(len(w) - b.SHINGLE + 1)}

    def split(family):
        body = " ".join(f"stock{j}" for j in range(30))
        recs = [dict(id=f"taskmaster1-v9:fam{i}", source="taskmaster1-v9", group=f"taskmaster1-v9:fam{i}", repeat=1,
                     source_refs=["x"], text=body + " " + " ".join(f"tail{i}x{j}" for j in range(5))) for i in range(family)]
        recs += [dict(id=f"taskmaster1-v9:u{i}", source="taskmaster1-v9", group=f"taskmaster1-v9:u{i}", repeat=1,
                      source_refs=["x"], text=" ".join(f"u{i}w{j}" for j in range(35))) for i in range(400)]
        recs += [dict(id=f"gutenberg:{n}:{k}", source="gutenberg-v9", group=f"gutenberg:{n}", repeat=1,
                      source_refs=["x"], text=" ".join(["prose"] * 50)) for n in range(40) for k in range(60)]
        got = b.sample_arms(recs, lambda r: len(r["text"].split()), seed=9)
        held = [r for r in got["holdout"] if r["source"] != "gutenberg-v9"]
        arm = [runs(r["text"]) for a in got["arms"].values() for r in a if r["source"] != "gutenberg-v9"]
        return sum(1 for r in held if any(len(runs(r["text"]) & a) > len(runs(r["text"])) / 2 for a in arm))

    big, small = split(120), split(60)
finally:
    shutil.rmtree(T, True)
handoff = open(os.path.join(root, "HANDOFF.md"), encoding="utf-8").read()
claim = "so no holdout dialogue shares more than half" in handoff
print(f"holdout dialogues sharing more than half of their runs with an arm dialogue: family of 120: {big}, "
      f"family of 60: {small}; HANDOFF.md claims none: {claim}")
if not big:
    sys.exit(2)
if claim:
    print("REPRODUCED")
    sys.exit(1)
print("NOT REPRODUCED (limit stated)")
