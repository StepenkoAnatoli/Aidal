"""H19: shell and Python scripts are found by their suffix only, so a tracked script without one (a shebang
file) is not read.

python3 -I ce_h19_shebang_scripts.py <tree root>
Plants executable scripts with a bash and a python3 shebang and no suffix in a temporary root and runs
loading_problems on each, then the same files with a .sh and a .py suffix as controls. Also counts the tree's
own tracked files that have a shebang and no suffix the checks read, or a Makefile/Dockerfile name (latent case).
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

SHELL = "#!/usr/bin/env bash\nset -e\npython3 -c 'import torch; torch." + "load(p)'\n"
PY = "#!/usr/bin/env python3\nimport pic" + "kle\n"
tmp = Path(tempfile.mkdtemp(prefix="ce_h19_"))
try:
    out = {}
    for name, text in (("model/rescore", SHELL), ("model/rescore.sh", SHELL), ("model/tool", PY),
                       ("model/tool.py", PY)):
        p = tmp / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        p.chmod(0o755)
        out[name] = ts.loading_problems([p], tmp)
finally:
    shutil.rmtree(tmp)
assert out["model/rescore.sh"] and out["model/tool.py"], out  # controls: the checks ran and find both

read = {".py", ".ipynb"} | ts.SHELL_SUFFIXES
latent = []
for f in ts.tracked_files(root):
    rel = f.relative_to(root).as_posix()
    if f.suffix in read or rel in ts.SHELL_LINES:
        continue
    with open(f, "rb") as fh:
        first = fh.readline(200)
    shebang = first.startswith(b"#!") and re.search(rb"\b(?:sh|bash|dash|zsh|ksh|python[0-9.]*)\b", first)
    if shebang or f.name in ("Makefile", "Dockerfile", "Justfile") or f.suffix in (".mk", ".dockerfile"):
        latent.append(rel)

line = (f"bash shebang file without suffix -> {len(out['model/rescore'])} problems (as .sh: "
        f"{len(out['model/rescore.sh'])}); python3 shebang file without suffix -> {len(out['model/tool'])} (as .py: "
        f"{len(out['model/tool.py'])}); tracked files of the tree that would be skipped so: {len(latent)}"
        + (f" ({' '.join(latent)})" if latent else ""))
if not out["model/rescore"] or not out["model/tool"]:
    print("REPRODUCED: " + line)
    sys.exit(1)
print("NOT REPRODUCED: " + line)
sys.exit(0)
