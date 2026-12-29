"""H20: a remote reusable workflow's (or a remote action's) own steps are not read, and SECURITY.md's threat 8
does not say so.

python3 -I ce_h20_remote_reusable_workflow.py <tree root>
Runs ci_problems on a planted root whose workflow calls a reusable workflow in another repository; controls: the
same call to a local reusable workflow whose checkout keeps the token is a problem, and so is a bare checkout.
Also reads actions/checkout/.@v4 (whether GitHub resolves that path to the root action is not established here).
"""
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

root = Path(os.path.abspath(sys.argv[1]))
sys.dont_write_bytecode = True
sys.path.insert(0, str(root / "model"))
import test_security as ts  # noqa: E402

HEAD = "on:\n  pull_request:\npermissions:\n  contents: read\njobs:\n"
INNER = ("on:\n  workflow_call:\npermissions:\n  contents: read\njobs:\n  a:\n    runs-on: ubuntu-latest\n"
         "    steps:\n      - uses: actions/checkout@v4\n")
STEP = "  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: {}\n"


def ci(files):
    tmp = Path(tempfile.mkdtemp(prefix="ce_h20_"))
    try:
        for name, text in files.items():
            (tmp / name).parent.mkdir(parents=True, exist_ok=True)
            (tmp / name).write_text(text, encoding="utf-8")
        return ts.ci_problems(tmp)
    finally:
        shutil.rmtree(tmp)


W = ".github/workflows/w.yml"
remote = ci({W: HEAD + "  call:\n    uses: other/repo/.github/workflows/w.yml@v1\n"})
local = ci({W: HEAD + "  call:\n    uses: ./.github/workflows/inner.yml\n", ".github/workflows/inner.yml": INNER})
bare = ci({W: HEAD + STEP.format("actions/checkout@v4")})
subpath = ci({W: HEAD + STEP.format("actions/checkout/.@v4")})
assert any(p.startswith("inner.yml: a checkout step") for p in local), local  # control: a reusable workflow it
assert any("checkout step" in p for p in bare), bare  # holds is read; a bare checkout is a problem

text = (root / "SECURITY.md").read_text(encoding="utf-8")
threat8 = text[text.index("### 8."):text.index("\n## ", text.index("### 8."))]
stated = bool(re.search(r"reusable|another repositor|remote|own steps|steps of an action", threat8, re.I))
line = (f"remote reusable workflow -> {remote}; actions/checkout/.@v4 without with -> {subpath}; controls: local "
        f"reusable workflow -> {len(local)} problem(s), bare checkout -> {len(bare)}; threat 8 states the limit: "
        f"{stated}")
if remote == [] and not stated:
    print("REPRODUCED: " + line)
    sys.exit(1)
print("NOT REPRODUCED: " + line)
sys.exit(0)
