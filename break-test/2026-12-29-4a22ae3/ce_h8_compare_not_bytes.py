"""H8: verify_v9_evidence.compare matches JSON values, not bytes, so "5 of 5 files match" does not show the made
files are byte-identical (commit 4a22ae3's message says they are).

python3 -I ce_h8_compare_not_bytes.py <tree root>. Copies the committed evidence (JSON only) to a temporary folder,
re-indents one file and writes one integer as a float, then calls the real compare.
"""
import json
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT / "model"))
import verify_v9_evidence as v  # noqa: E402

committed = ROOT / "model" / "v9-english"
tmp = Path(tempfile.mkdtemp(prefix="ce_h8_"))
try:
    made = tmp / "made"
    made.mkdir()
    for name in v.EVIDENCE_FILES:
        shutil.copyfile(committed / name, made / name)
    # control (condition removed): an exact copy matches
    exact = v.compare(committed, made)
    # one changed value is found (the comparison runs and sees values)
    arms = json.loads((made / "arms.json").read_text(encoding="utf-8"))
    arms_changed = dict(arms, budget_tokens=arms["budget_tokens"] + 1)
    (made / "arms.json").write_text(json.dumps(arms_changed, indent=2) + "\n", encoding="utf-8")
    value_change = v.compare(committed, made)
    # the defect: an integer as a float, and another file re-indented with its keys reordered
    (made / "arms.json").write_text(json.dumps(dict(arms, budget_tokens=float(arms["budget_tokens"])), indent=2) + "\n",
                                    encoding="utf-8")
    counts = json.loads((made / "counts.json").read_text(encoding="utf-8"))
    (made / "counts.json").write_text(json.dumps(counts, indent=4, sort_keys=True), encoding="utf-8")
    differ = [n for n in ("arms.json", "counts.json")
              if (made / n).read_bytes() != (committed / n).read_bytes()]
    not_bytes = v.compare(committed, made)
finally:
    shutil.rmtree(tmp)

if exact != [] or len(value_change) != 1:
    print(f"PROBE DEFECT: exact copy gave {len(exact)} problems, a changed value gave {len(value_change)}")
    sys.exit(2)
n_match = len(v.EVIDENCE_FILES) - len({p.split(":")[0] for p in not_bytes})
if len(differ) == 2 and not_bytes == []:
    print(f"REPRODUCED: compare gives [] ('{n_match} of {len(v.EVIDENCE_FILES)} files match') with 2 files whose bytes "
          "differ (an integer as a float, a re-indented file); controls: exact copy [], one changed value 1 problem")
    sys.exit(1)
print(f"NOT REPRODUCED: byte-different files {differ}, compare problems {len(not_bytes)}")
sys.exit(0)
