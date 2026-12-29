"""H9: a ! line ending in a backslash goes on to the next line in IPython (an external fact, not observed: IPython is
not installed here), but the checker reads the next line as Python, so a load the shell runs there is not found.
The shell half (what sh and bash run for the joined line) is seen with a fake python3 first on PATH.
Usage: python3 -I ce_h9_bang_continuation.py <tree root>. Exit 1 = REPRODUCED."""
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

SECOND = "x=1#;python3 -c \"import torch; torch.load('c.pt')\""  # valid Python: x=1 and a comment
CELL = "!echo hi \\\n" + SECOND
JOINED = "echo hi  " + SECOND  # the line as IPython joins it, by the hypothesis (external fact)
CONTROL = "!echo hi; python3 -c \"import torch; torch.load('c.pt')\""  # the same command on one ! line


def shell_runs(shell, command, tmp):
    out, fake = tmp / "out", tmp / "bin"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    fake.mkdir(exist_ok=True)
    (fake / "python3").write_text(
        f"#!{sys.executable} -I\nimport json, os, sys\nout = os.environ['CE_OUT']\n"
        "open(os.path.join(out, '%03d.json' % len(os.listdir(out))), 'w').write(json.dumps(sys.argv[1:]))\n")
    (fake / "python3").chmod(0o755)
    env = {"PATH": f"{fake}:/usr/bin:/bin", "HOME": str(tmp), "CE_OUT": str(out), "LC_ALL": "C.UTF-8"}
    subprocess.run([shutil.which(shell, path=env["PATH"]), "-c", command], cwd=tmp, env=env, capture_output=True,
                   timeout=30)
    return [json.loads((out / n).read_text()) for n in sorted(os.listdir(out))]


tmp = Path(tempfile.mkdtemp(prefix="ce_h9_"))
try:
    compile(SECOND, "cell", "exec")  # the second line is Python to the checker
    got = ts.loading_problems([ts.write_notebook(tmp / "n.ipynb", CELL)], tmp)
    ctl = ts.loading_problems([ts.write_notebook(tmp / "c.ipynb", CONTROL)], tmp)
    if not ctl:
        print(f"PROBE INVALID: the one-line ! control gave no problem")
        sys.exit(2)
    try:  # the realistic shape: an indented continued line, which makes the notebook's Python fail to parse
        ts.loading_problems([ts.write_notebook(tmp / "r.ipynb", "!python3 train.py \\\n    --resume c.pt")], tmp)
        realistic = "no error"
    except SyntaxError:
        realistic = "SyntaxError (fails closed, names no cell)"
    runs = {sh: shell_runs(sh, JOINED, tmp) for sh in ("sh", "bash")}
    loads = {sh: any(a[:1] == ["-c"] and "torch.load('c.pt')" in a[1] for a in r) for sh, r in runs.items()}
    summary = (f"cell with a continued ! line: {len(got)} problems; one-line ! control: {len(ctl)}; the joined line "
               f"runs python3 -c with torch.load('c.pt') under sh: {loads['sh']}, bash: {loads['bash']}; realistic "
               f"!python3 train.py \\ + indented line: {realistic}")
    if not got and all(loads.values()):
        print(f"REPRODUCED: {summary} (IPython's joining of a ! line ending in \\ is an external fact, not observed)")
        sys.exit(1)
    print(f"NOT REPRODUCED: {summary}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
