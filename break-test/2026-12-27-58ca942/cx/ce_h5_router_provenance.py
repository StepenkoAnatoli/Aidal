"""H5 (Aidal #35): do the keyword rules' provenance claims match what the tree's own history shows?

Read-only git. (a) the frozen rules say "the test split is not read", but the commit that added the dev result ran
main() through hf.load_massive, which kept every split's utt, test included; (b) "the one run on the dev split",
while a later commit message says the result was made again byte for byte; (c) no committed code draws the
"8 random ... (seed 1)" utterances.
Usage: python3 -I ce_h5_router_provenance.py <tree root>
"""
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()


def git(*a):
    return subprocess.run(["git", "-C", str(root), *a], check=True, capture_output=True, text=True).stdout


rules = json.loads((root / "model" / "hebrew" / "keyword_rules.json").read_text(encoding="utf-8"))
about = " ".join(rules["about"].split())
doc = (root / "model" / "hebrew_router_baseline.py").read_text(encoding="utf-8")
found = []
# (a) the run that made keyword_baseline_dev.json
added = git("log", "--diff-filter=A", "--format=%H", "--", "model/hebrew/keyword_baseline_dev.json").split()
assert len(added) == 1, f"expected one commit adding the dev result, got {added}"
c = added[0]
main_src = git("show", f"{c}:model/hebrew_router_baseline.py")
calls = [n for n in ast.walk(ast.parse(main_src)) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
         and n.func.attr == "load_massive"]
loader = git("show", f"{c}:model/hebrew_fertility.py")
keeps_utt = re.search(r'for k in \("id", "partition", "scenario", "intent", "utt"\)', loader) is not None
if "the test split is not read" in about and calls and keeps_utt:
    found.append(f"(a) rules say the test split is not read; {c[:7]} ran main through hf.load_massive "
                 f"({len(calls)} calls), which keeps utt for every split")
# (b) one dev run against a later re-run
msgs = git("log", "--format=%h %B%x00", f"{c}..HEAD", "--", "model/hebrew_router_baseline.py").split("\x00")
rerun = [m.split()[0] for m in msgs if m.strip() and "byte for byte" in m and "keyword_baseline_dev.json" in m]
one_run = "the one run on the dev split" in " ".join(doc.split()) or "the one run on the dev split" in about
if one_run and rerun:
    found.append(f"(b) 'the one run on the dev split' still stated; {rerun} says the dev result was made again")
# (c) code that draws the sample, in any version of the hebrew files on the way to HEAD
revs = git("rev-list", "HEAD", "--", "model/hebrew_router_baseline.py", "model/hebrew_fertility.py").split()
draws = []
for rev in revs:
    for f in ("model/hebrew_router_baseline.py", "model/hebrew_fertility.py"):
        try:
            src = git("show", f"{rev}:{f}")
        except subprocess.CalledProcessError:
            continue
        if re.search(r"^\s*(import random|from random import)|random\.(seed|sample|Random|shuffle|choice)", src, re.M):
            draws.append(f"{rev[:7]}:{f}")
if "seed 1" in about and not draws:
    found.append(f"(c) 'seed 1' draw stated; no committed version of the Hebrew scripts ({len(revs)} commits) uses random")
if found:
    print("REPRODUCED: " + "; ".join(found))
    sys.exit(1)
print("NOT REPRODUCED: the provenance claims match the history")
sys.exit(0)
