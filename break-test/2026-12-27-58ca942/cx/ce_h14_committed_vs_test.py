"""H14 (Aidal #35): does any committed Hebrew string of the PR equal, or contain, a whole MASSIVE he-IL test utterance?

Counts, word lengths and file:line only, never text. Compares (1) each line of every file the PR adds or changes,
for whole utterances inside it (bounded by non-letters), (2) each keyword ('=' stripped) and each line the test
helper hebrew_lines() makes, for exact equality. Utterances are compared after " ".join(utt.split()).
Usage: python3 -I ce_h14_committed_vs_test.py <tree root> [MASSIVE 1.1 dir] [base commit]
"""
import collections
import json
import re
import subprocess
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
massive = Path(sys.argv[2] if len(sys.argv) > 2 else
               os.environ.get("CX_HE_DATA", "he-router-data") + "/massive/1.1")
base = sys.argv[3] if len(sys.argv) > 3 else "0e0336752e262ec8c4926c239328e32da6f34f8e"
sys.path.insert(0, str(root / "model"))
import hebrew_fertility as hf  # noqa: E402
import hebrew_router_baseline as hr  # noqa: E402

path = massive / "data" / "he-IL.jsonl"
assert hf.sha256(path) == hf.FILES["data/he-IL.jsonl"], "not the recorded he-IL.jsonl"
utts = collections.defaultdict(set)
with open(path, encoding="utf-8") as f:
    for line in filter(str.strip, f):
        r = json.loads(line)
        utts[r["partition"]].add(" ".join(r["utt"].split()))
files = subprocess.run(["git", "-C", str(root), "diff", "--name-only", "--diff-filter=AM", base, "HEAD"],
                       check=True, capture_output=True, text=True).stdout.split()
heb = re.compile("[\u05d0-\u05ea]")
lines = []
for name in files:
    for no, text in enumerate((root / name).read_text(encoding="utf-8").splitlines(), 1):
        if heb.search(text):
            lines.append((name, no, " ".join(text.split())))
assert lines, "no committed Hebrew line found: probe did not reach the files"


def contained(u, text):
    i = text.find(u)
    while i >= 0:
        before, after = text[i - 1:i], text[i + len(u):i + len(u) + 1]
        if not (before.isalpha() or after.isalpha()):
            return True
        i = text.find(u, i + 1)
    return False


hits = collections.defaultdict(list)
for split in ("train", "dev", "test"):
    for u in utts[split]:
        if not heb.search(u):
            continue
        for name, no, text in lines:
            if contained(u, text):
                hits[split].append((len(u.split()), f"{name}:{no}", u))
rules = json.loads(hr.RULES.read_text(encoding="utf-8"))["scenarios"]
keywords = {k.lstrip("=") for kws in rules.values() for k in kws}
import test_hebrew_fertility as t  # noqa: E402  (made-up helpers only; no test is run)
made = {" ".join(x.split()) for n in (60, 400) for x in t.hebrew_lines(n)}
exact = {s: (len(keywords & utts[s]), len(made & utts[s])) for s in ("train", "dev", "test")}
by_len = {s: dict(sorted(collections.Counter(n for n, u in {(n, u) for n, _, u in hits[s]}).items())) for s in ("train", "dev", "test")}
where = sorted({w for n, w, _ in hits["test"] if n >= 2})
desc = (f"{len(lines)} Hebrew lines in {len(files)} PR files; distinct whole utterances contained, by words: {by_len}; "
        f"test hits of 2+ words at {where}; keywords / made-up helper lines equal to an utterance (train, dev, test): "
        f"{[exact[s] for s in ('train', 'dev', 'test')]}")
if hits["test"] or exact["test"] != (0, 0):
    print("REPRODUCED: " + desc)
    sys.exit(1)
print("NOT REPRODUCED: " + desc)
sys.exit(0)
