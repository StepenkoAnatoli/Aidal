"""H13 (Aidal #35): keyword_baseline_dev.json identifies its result by rules_sha256 only; the scorer is not identified.

Made-up MASSIVE folder: dev utterances built from the real rules' plain keywords with a prefix letter in front.
Runs the real main() twice, the second time with a changed scorer (hr.PREFIXES, the set stems() reads, emptied).
If rules_sha256 and every other identifying field are the same while the figures move, the result does not identify
the code that made it. --control: both runs with the scorer unchanged.
Usage: python3 -I ce_h13_scorer_not_hashed.py <tree root> [--control]
"""
import contextlib
import io
import json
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

rules = json.loads(hr.RULES.read_text(encoding="utf-8"))["scenarios"]
rows = []
for i, (s, kws) in enumerate(sorted(rules.items())):
    k = next((k for k in kws if not k.startswith("=") and " " not in k), None)
    if k:
        rows.append((str(2 * i), "train", f"{s}_x", k))
        rows.append((str(2 * i + 1), "dev", f"{s}_x", "ו" + k))


def run(tmp, prefixes):
    buf = io.StringIO()
    with patch.object(hr, "PREFIXES", prefixes), patch.object(hf, "check_files", lambda *a, **k: None), \
            patch.dict(hf.FILES, {"data/he-IL.jsonl": hf.sha256(Path(tmp) / "data" / "he-IL.jsonl")}), \
            patch.object(sys, "argv", ["hebrew_router_baseline.py", "--massive", str(tmp), "--split", "dev"]), \
            contextlib.redirect_stdout(buf):
        hr.main()
    return json.loads(buf.getvalue())


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    (tmp / "data").mkdir()
    (tmp / "data" / "he-IL.jsonl").write_text("".join(json.dumps(dict(
        id=i, locale="he-IL", partition=p, scenario=n.split("_")[0], intent=n, utt=u), ensure_ascii=False) + "\n"
        for i, p, n, u in rows), encoding="utf-8")
    a = run(tmp, hr.PREFIXES)
    b = run(tmp, hr.PREFIXES if control else set())
ident = {k: a[k] for k in a if not isinstance(a[k], (dict, list)) and k in ("rules", "rules_sha256", "split")}
same_ident = all(a[k] == b[k] for k in ident) and set(a) == set(b)
desc = (f"{sum(r[1] == 'dev' for r in rows)} made-up dev rows; identifying fields equal: {same_ident} ({sorted(ident)}); "
        f"correct {a['correct']} vs {b['correct']}, answered {a['answered']} vs {b['answered']}")
assert a["utterances"] > 0 and a["answered"] > 0, "the scorer did not run"
if same_ident and a != b:
    print("REPRODUCED: same rules_sha256, different result; " + desc)
    sys.exit(1)
print("NOT REPRODUCED: " + desc)
sys.exit(0)
