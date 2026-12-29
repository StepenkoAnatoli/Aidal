"""R1 (Aidal #35, 204506d): no test reaches the refusal of a MASSIVE data file whose sha256 is not the recorded one.

(1) Mutants, each in a copy of the tree's model/: M1 drops the data-file check in hebrew_fertility.load_massive,
M2 drops it in hebrew_router_baseline.load_rows. Each runs test_hebrew_fertility and test_hebrew_router_baseline
(the only modules that import the two scripts). A mutant that passes every test is a check no test reaches.
Control: M0 drops the router's test-split refusal, which the tests do catch, so the harness can see a mutant fail.
(2) The code itself, with only data/<locale>.jsonl not the recorded file (made-up files): is it refused?
Usage: python3 -I ce_r1_data_hash_untested.py <tree root>   (needs sentencepiece: test_hebrew_fertility skips without)
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()

MUTANTS = {
    "M0-control": [("hebrew_router_baseline.py", '    if "test" in splits:\n        raise SystemExit(HELD)\n', "")],
    "M1": [("hebrew_fertility.py",
            'checked_bytes(root, f"data/{loc}.jsonl") if check else (root / "data" / f"{loc}.jsonl").read_bytes()',
            '(root / "data" / f"{loc}.jsonl").read_bytes()')],
    "M2": [("hebrew_router_baseline.py", re.compile(
        r'\n( +)got = hashlib\.sha256\(raw\)\.hexdigest\(\)\n\1if got != hf\.FILES\[name\]:\n\1    raise SystemExit\([^\n]*\)\n'),
        "\n")],
}


def run(name, edits):
    with tempfile.TemporaryDirectory() as tmp:
        m = Path(tmp) / "model"
        shutil.copytree(root / "model", m, ignore=shutil.ignore_patterns("__pycache__"))
        for f, old, new in edits:
            p = m / f
            src = p.read_text(encoding="utf-8")
            if isinstance(old, re.Pattern):
                hits = len(old.findall(src))
                src2 = old.sub(new, src)
            else:
                hits = src.count(old)
                src2 = src.replace(old, new)
            if hits != 1:
                return f"{name}: NOT APPLIED ({f}: {hits} matches)"
            p.write_text(src2, encoding="utf-8")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        p = subprocess.run([sys.executable, "-B", "-m", "unittest", "test_hebrew_fertility", "test_hebrew_router_baseline"],
                           cwd=m, capture_output=True, text=True, env=env)
        ran = re.findall(r"^Ran (\d+) test", p.stderr, re.M)
        last = [l for l in p.stderr.strip().splitlines() if l.strip()][-1:]
        skipped = re.findall(r"skipped=(\d+)", last[0] if last else "")
        return f"{name}: rc={p.returncode} ran={ran[-1] if ran else '?'} last={last[0] if last else ''!r}", p.returncode, skipped


lines, survived = [], []
for name, edits in MUTANTS.items():
    r = run(name, edits)
    if isinstance(r, str):
        lines.append(r)
        continue
    text, rc, skipped = r
    lines.append(text)
    if name != "M0-control" and rc == 0:
        survived.append(name)
    if skipped:
        lines.append(f"  (skipped {skipped[0]}: sentencepiece missing? then this run proves nothing)")

sys.path.insert(0, str(root / "model"))
import hebrew_fertility as hf  # noqa: E402
import hebrew_router_baseline as hr  # noqa: E402
from test_hebrew_router_baseline import fake_massive  # noqa: E402

refused = {}
for loc in hf.LOCALES:
    with tempfile.TemporaryDirectory() as tmp:
        hashes = fake_massive(Path(tmp))
        hashes[f"data/{loc}.jsonl"] = "0" * 64
        with patch.dict(hf.FILES, hashes):
            for what, call in (("load_massive", lambda: hf.load_massive(tmp)), ("load_rows", lambda: hr.load_rows(tmp, ("dev",)))):
                if what == "load_rows" and loc != "he-IL":
                    continue
                try:
                    call()
                    refused[f"{what}/{loc}"] = "accepted"
                except SystemExit as e:
                    refused[f"{what}/{loc}"] = "refused" if "not the recorded" in str(e) else f"other stop: {str(e)[:60]}"
lines.append("code, only a data file not recorded: " + ", ".join(f"{k} {v}" for k, v in refused.items()))
print("\n".join(lines))
if survived:
    print(f"REPRODUCED: {', '.join(survived)} pass every test of the two modules")
    sys.exit(1)
print("NOT REPRODUCED: every mutant fails a test")
