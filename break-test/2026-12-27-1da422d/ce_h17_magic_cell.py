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

# H17: a %% cell whose body also holds a ! line is dropped from the Python reading. Local half only: whether IPython
# runs that body with its ! lines (so that the load runs) is external.
cases = {"one cell: %%capture, import torch as t, !echo hi, t.load(p)": ("%%capture\nimport torch as t\n!echo hi\nm = t.load(p)",),
         "cell 0 import torch as t; cell 1 %%capture, !echo hi, t.load(p)": ("import torch as t", "%%capture\n!echo hi\nm = t.load(p)")}
controls = {"without the ! line": ("%%capture\nimport torch as t\nm = t.load(p)",),
            "two cells without the ! line": ("import torch as t", "%%capture\nm = t.load(p)")}
tmp = pathlib.Path(tempfile.mkdtemp())
try:
    count = lambda cells: len(ts.loading_problems([ts.write_notebook(tmp / "n.ipynb", *cells)], tmp))
    res = {k: count(v) for k, v in cases.items()}
    ctl = {k: count(v) for k, v in controls.items()}
finally:
    shutil.rmtree(tmp)
note(f"problems: {res}; controls: {ctl}")
done(all(n == 0 for n in res.values()) and all(n == 1 for n in ctl.values()),
     "(local half) a %%capture cell with a ! line gives no problem for t.load(p), and the same cell without it gives 1; "
     "whether IPython runs such a body, ! line included, is external and not probed")
