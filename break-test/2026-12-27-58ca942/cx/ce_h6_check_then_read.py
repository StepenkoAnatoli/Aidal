"""H6 (Aidal #35): the router hashes each file in one read and parses it in another (check then act).

Made-up MASSIVE folder (the test module's fake_massive) and a scratch copy of the rules. hf.check_files, the symbol
load_rows calls, is wrapped: it runs the real check, then a concurrent writer replaces he-IL.jsonl with another
MASSIVE-shaped file and rewrites the rules copy. main() then scores rows the check never saw, and reports a
rules_sha256 of a file it did not score. --control: the same run with no writer.
Usage: python3 -I ce_h6_check_then_read.py <tree root> [--control]
"""
import contextlib
import hashlib
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
control = "--control" in sys.argv[2:]
sys.path.insert(0, str(root / "model"))
import hebrew_fertility as hf  # noqa: E402
import hebrew_router_baseline as hr  # noqa: E402
import test_hebrew_router_baseline as t  # noqa: E402  (fake_massive only; no test is run)

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    (tmp / "m").mkdir()
    hashes = t.fake_massive(tmp / "m")
    he = tmp / "m" / "data" / "he-IL.jsonl"
    checked_dev = sum(json.loads(l)["partition"] == "dev" for l in he.read_text(encoding="utf-8").splitlines())
    swapped = he.read_text(encoding="utf-8") + "".join(json.dumps(dict(
        id=str(100 + i), locale="he-IL", partition="dev", scenario="alarm", intent="alarm_set", utt="שורה אחרת"),
        ensure_ascii=False) + "\n" for i in range(5))
    fake_here = tmp / "tree" / "model"
    (fake_here / "hebrew").mkdir(parents=True)
    rules_copy = fake_here / "hebrew" / "keyword_rules.json"
    shutil.copy(hr.RULES, rules_copy)
    orig_bytes = rules_copy.read_bytes()
    orig = json.loads(orig_bytes)
    new_bytes = json.dumps(dict(orig, scenarios={k: v[:1] for k, v in orig["scenarios"].items()}),
                           ensure_ascii=False).encode()
    real_check, ran = hf.check_files, []

    def check_then_swap(*a, **k):
        real_check(*a, **k)
        ran.append(1)
        if not control:  # a concurrent extract, copy or editor save, between the check and the read
            he.write_text(swapped, encoding="utf-8")
            rules_copy.write_bytes(new_bytes)

    scored, real_eval = [], hr.evaluate

    def spy(rules, rows, train):
        scored.append((rules, len(rows)))
        return real_eval(rules, rows, train)

    buf = io.StringIO()
    with patch.dict(hf.FILES, hashes), patch.object(hf, "check_files", check_then_swap), \
            patch.object(hr, "HERE", fake_here), patch.object(hr, "RULES", rules_copy), patch.object(hr, "evaluate", spy), \
            patch.object(sys, "argv", ["hebrew_router_baseline.py", "--massive", str(tmp / "m"), "--split", "dev"]), \
            contextlib.redirect_stdout(buf):
        hr.main()
    out = json.loads(buf.getvalue())
assert ran and scored, "the check or the scoring did not run"
rules_scored, n_scored = scored[0]
scored_hash = hashlib.sha256(orig_bytes if rules_scored == orig["scenarios"] else new_bytes).hexdigest()
desc = (f"dev rows in the file checked {checked_dev}, dev rows scored {n_scored} (output utterances {out['utterances']}); "
        f"rules scored {'original' if rules_scored == orig['scenarios'] else 'rewritten'}, reported rules_sha256 "
        f"{'matches' if out['rules_sha256'] == scored_hash else 'does not match'} the rules scored")
if n_scored != checked_dev or out["rules_sha256"] != scored_hash:
    print("REPRODUCED: " + desc)
    sys.exit(1)
print("NOT REPRODUCED: " + desc)
sys.exit(0)
