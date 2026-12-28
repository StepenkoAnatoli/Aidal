# Counterexample for the break test of Aidal PR #37 (head 1da422d). Run: python3 -I <this file> <tree root>
# Prints one line, REPRODUCED: (exit 1) or NOT REPRODUCED: (exit 0). Its inputs are made here, in a temporary
# directory that is removed; nothing is written in the tree.
import sys, os, re, json, shutil, tempfile, subprocess, importlib.util, pathlib
sys.dont_write_bytecode = True
ROOT = pathlib.Path(sys.argv[1]).resolve()


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ts = load("test_security", "model/test_security.py")


def done(reproduced, msg):
    print(("REPRODUCED: " if reproduced else "NOT REPRODUCED: ") + msg)
    sys.exit(1 if reproduced else 0)


def note(msg):
    print("  " + msg, file=sys.stderr)

# H11: Python code in a string, run by subprocess, os.system, exec or IPython's system, is read by neither reader.
inner = "import torch; torch.load(p)"
cases = {"subprocess.run([sys.executable, '-c', code])": f"import subprocess, sys\nsubprocess.run([sys.executable, '-c', {inner!r}])\n",
         "os.system(\"python3 -c '...'\")": f"import os\nos.system(\"python3 -c '{inner}'\")\n",
         "exec(code)": f"exec({inner!r})\n"}
tmp = pathlib.Path(tempfile.mkdtemp())
try:
    found = {}
    for i, (k, src) in enumerate(cases.items()):
        (tmp / f"m{i}.py").write_text(src, encoding="utf-8")
        found[k] = len(ts.loading_problems([tmp / f"m{i}.py"], tmp))
    nb = ts.write_notebook(tmp / "n.ipynb", f"get_ipython().system(\"python -c '{inner}'\")")
    found["notebook get_ipython().system(...)"] = len(ts.loading_problems([nb], tmp))
    (tmp / "c.py").write_text(inner.replace("; ", "\n") + "\n", encoding="utf-8")
    control = len(ts.loading_problems([tmp / "c.py"], tmp))
finally:
    shutil.rmtree(tmp)
note(f"problems found: {found}; the same code as Python, not a string: {control}")
done(control == 1 and all(n == 0 for n in found.values()),
     f"{sum(n == 0 for n in found.values())}/{len(found)} files that run torch.load(p) from a string through "
     "subprocess, os.system, exec or get_ipython().system give no problem; the same code written as Python gives 1")
