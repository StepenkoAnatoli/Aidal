"""H12 (read-only part): is the scan behind HANDOFF.md's "a scan of both arms of this build found 0" committed, and
what measure does the sentence state? Usage: <script> <root>"""
import re, subprocess, sys
from pathlib import Path
root = Path(sys.argv[1]).resolve()
files = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True, check=True).stdout.split()
assert files, "git ls-files listed nothing"
handoff = (root / "HANDOFF.md").read_text(encoding="utf-8")
claim = re.search(r"no holdout dialogue shares more than half of its 10-word runs with an arm dialogue \(a scan of both "
                  r"arms of this build found 0[^)]*\)", handoff)
# a committed scan would read the holdout and an arm file together; look for code that does
readers = [f for f in files if f.endswith((".py", ".cjs", ".js", ".sh"))
           and "holdout.records.jsonl" in (root / f).read_text(encoding="utf-8", errors="replace")
           and "arm-" in (root / f).read_text(encoding="utf-8", errors="replace")]
outputs = [f for f in files if re.search(r"(scan|holdout-overlap|near-dup)", f, re.I) and f.endswith((".json", ".txt", ".md"))]
print(f"claim present: {bool(claim)}; it measures the holdout dialogue's own runs ('its 10-word runs'): "
      f"{bool(claim) and 'its 10-word runs' in claim.group()}")
print(f"committed code that reads holdout.records.jsonl and an arm file: {readers}; committed scan outputs: {outputs}")
# known uses that are not a scan: the builder writes the files; the gate names them by hash; tests (first run of this
# probe counted the gate as a scan and printed NOT REPRODUCED: a probe defect, corrected here)
known = {"model/build_v9_english.py": "writes them", "model/policy_gate.py": "names their hashes only"}
scans = [f for f in readers if f not in known and not Path(f).name.startswith("test_")]
gate = (root / "model/policy_gate.py").read_text(encoding="utf-8")
assert "SHINGLE" not in gate and "_holdout_units" not in gate, "the gate computes runs: look again"
print(f"left after the builder, the gate and the tests: {scans}")
if claim and not outputs and not scans:
    print("UNVERIFIED: no committed scan or output reproduces the 0; the number needs the arms rebuilt from raw "
          "(NOT PROBED here)"); sys.exit(3)
print("NOT REPRODUCED: a committed scan exists"); sys.exit(0)
