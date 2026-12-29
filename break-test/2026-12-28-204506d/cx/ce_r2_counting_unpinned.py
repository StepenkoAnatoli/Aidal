"""R2 (Aidal #35, 204506d): no test pins the published counting contract ("tokens: len(sp.encode(utt)), no BOS or EOS,
SentencePiece's dummy prefix included"), the over-256 count or the cost table's Change formula.

Mutants, each in a copy of the tree's model/, each run against test_hebrew_fertility and test_hebrew_router_baseline:
BOS adds a BOS id to every utterance's ids; GE counts utterances of 256 tokens as over 256; COST divides the change by
the mix's tokens, not the control's. A mutant that passes every test is a contract no test checks. Control: M0 breaks
the word count (len(t.split()) + 1), which the tests catch.
Usage: python3 -I ce_r2_counting_unpinned.py <tree root>   (needs sentencepiece)
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
F = "hebrew_fertility.py"
MUTANTS = {
    "M0-control": (F, "words = sum(len(t.split()) for t in texts)", "words = sum(len(t.split()) + 1 for t in texts)"),
    "BOS": (F, "ids = [sp.encode(t) for t in texts]", "ids = [[sp.bos_id()] + sp.encode(t) for t in texts]"),
    "GE": (F, '"over_256_tokens": sum(x > CTX for x in lengths)', '"over_256_tokens": sum(x >= CTX for x in lengths)'),
    "COST": (F, "{100 * (b - a) / a:+.1f}%", "{100 * (b - a) / b:+.1f}%"),
}
out, survived = [], []
for name, (f, old, new) in MUTANTS.items():
    with tempfile.TemporaryDirectory() as tmp:
        m = Path(tmp) / "model"
        shutil.copytree(root / "model", m, ignore=shutil.ignore_patterns("__pycache__"))
        src = (m / f).read_text(encoding="utf-8")
        if src.count(old) != 1:
            out.append(f"{name}: NOT APPLIED ({src.count(old)} matches)")
            continue
        (m / f).write_text(src.replace(old, new), encoding="utf-8")
        p = subprocess.run([sys.executable, "-B", "-m", "unittest", "test_hebrew_fertility", "test_hebrew_router_baseline"],
                           cwd=m, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        ran = re.findall(r"^Ran (\d+) test", p.stderr, re.M)
        last = [l for l in p.stderr.strip().splitlines() if l.strip()][-1:]
        out.append(f"{name}: rc={p.returncode} ran={ran[-1] if ran else '?'} last={last[0] if last else ''!r}")
        if name != "M0-control" and p.returncode == 0:
            survived.append(name)
print("\n".join(out))
if survived:
    print(f"REPRODUCED: {', '.join(survived)} pass every test of the two modules")
    sys.exit(1)
print("NOT REPRODUCED: every mutant fails a test")
