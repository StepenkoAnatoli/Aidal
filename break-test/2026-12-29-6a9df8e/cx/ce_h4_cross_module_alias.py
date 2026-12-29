"""H4: a module alias imported from another tracked module (from util import np, t; util.t.load) is not followed.
The Python half (what the import binds and what is then called) is run here with stand-in numpy and torch modules.
Usage: python3 -I ce_h4_cross_module_alias.py <tree root>. Exit 1 = REPRODUCED."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(ROOT, "model"))
import test_security as ts  # noqa: E402

assert os.path.samefile(ts.__file__, os.path.join(ROOT, "model", "test_security.py")), ts.__file__

FILES = {
    "util.py": "import numpy as np\nimport torch as t\n",
    "b.py": "from util import np, t\nx = np.load(p, allow_pickle=True)\ny = t.load(p)\n",
    "c.py": "import util\nx = util.np.load(p, allow_pickle=True)\ny = util.t.load(p)\n",
}
CONTROL = "import numpy as np\nimport torch as t\nx = np.load(p, allow_pickle=True)\ny = t.load(p)\n"
STUB = "import json, os\ndef load(*a, **k):\n    open(os.environ['CE_LOG'], 'a').write(json.dumps([__name__, sorted(k.items())]) + '\\n')\n"

tmp = Path(tempfile.mkdtemp(prefix="ce_h4_"))
try:
    paths = []
    for n, src in FILES.items():
        (tmp / n).write_text(src, encoding="utf-8")
        paths.append(tmp / n)
    got = ts.loading_problems(paths, tmp)
    (tmp / "control.py").write_text(CONTROL, encoding="utf-8")
    ctl = ts.loading_problems([tmp / "control.py"], tmp)
    # control: a re-exported module bound to the name torch is followed (loader()'s "a.torch.load counts")
    (tmp / "util2.py").write_text("import torch\n", encoding="utf-8")
    (tmp / "d.py").write_text("import util2\ny = util2.torch.load(p)\n", encoding="utf-8")
    ctl2 = ts.loading_problems([tmp / "util2.py", tmp / "d.py"], tmp)
    if len(ctl) != 2 or len(ctl2) != 1:
        print(f"PROBE INVALID: the one-file control gave {ctl}, not 2 problems; util2.torch.load gave {ctl2}")
        sys.exit(2)
    # Python half: run b.py and c.py with stand-ins for numpy and torch, and log each load call's keywords
    run = tmp / "run"
    run.mkdir()
    for n in FILES:
        (run / n).write_text("p = 'c.pt'\n" + FILES[n] if n != "util.py" else FILES[n], encoding="utf-8")
    for m in ("numpy", "torch"):
        (run / f"{m}.py").write_text(STUB, encoding="utf-8")
    log = tmp / "calls.log"
    for mod in ("b", "c"):
        subprocess.run([sys.executable, "-I", "-B", "-c", f"import sys; sys.path.insert(0, {str(run)!r}); import {mod}"],
                       env={"CE_LOG": str(log), "PATH": "/usr/bin:/bin"}, check=True, timeout=30)
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    unsafe = [c for c in calls if (c[0] == "numpy" and ["allow_pickle", True] in c[1])
              or (c[0] == "torch" and not any(k == "weights_only" for k, _ in c[1]))]
    summary = (f"loading_problems over util.py, b.py, c.py: {len(got)}; one-file control: {len(ctl)}; "
               f"util2.torch.load control: {len(ctl2)}; "
               f"stand-in run: {len(calls)} load calls, {len(unsafe)} unsafe (numpy allow_pickle=True, torch "
               "without weights_only)")
    if not got and len(unsafe) == 4:
        print(f"REPRODUCED: cross-module aliases give no problem while 4 unsafe loads run. {summary}")
        sys.exit(1)
    print(f"NOT REPRODUCED: {summary}; problems: {got}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
