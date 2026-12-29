"""H16: SECURITY.md and test_security.py cite evidence rows (E-nn, U-n) in a directory, and a counting script,
that the tree does not hold.

python3 -I ce_h16_cited_evidence.py <tree root>
Read-only: looks for the cited directory and script in the tree on disk, and counts the E-nn / U-n citations.
REPRODUCED when a citation stands and what it cites is absent from the tree, with no branch or commit named.
"""
import os
import re
import sys
from pathlib import Path

root = Path(os.path.abspath(sys.argv[1]))
security = (root / "SECURITY.md").read_text(encoding="utf-8")
checker = (root / "model" / "test_security.py").read_text(encoding="utf-8")
assert "CredentialTests" in security and "def credentials" in checker  # the files read are the ones meant

DIR = "docs/research/2026-12-28-1da422d-break-test-external-facts"
cited_dir = DIR in security
cited_script = "ce_h27_counts.py" in security
ids = sorted(set(re.findall(r"\b[EU]-\d+\b", security + checker)))
has_dir = (root / DIR).is_dir()
scripts = [p for p in root.rglob("ce_h27_counts.py") if ".git" not in p.parts]
# does the citation name where the rows are held, other than as a path in this tree?
names_place = bool(re.search(r"(branch|commit|repository)[^.]{0,80}" + re.escape(DIR), security)
                   or re.search(re.escape(DIR) + r"[^.]{0,80}(branch|commit|on GitHub)", security))

missing = (cited_dir and not has_dir) or (cited_script and not scripts)
line = (f"directory cited {cited_dir}, present {has_dir}; ce_h27_counts.py cited {cited_script}, present "
        f"{len(scripts)}; ids cited {len(ids)} ({' '.join(ids)}); a branch or commit named for them {names_place}")
if missing and not names_place:
    print("REPRODUCED: " + line)
    sys.exit(1)
print("NOT REPRODUCED: " + line)
sys.exit(0)
