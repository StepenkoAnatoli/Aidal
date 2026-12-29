"""H5: Python that IPython runs through a line magic (%time, %timeit), a %%timeit setup line, or a %%prun body that
does not parse is read only as shell text (or dropped), so an alias, a value or a getattr there is not found.
Checker half only: what IPython runs is an external fact (IPython is not installed here).
Usage: python3 -I ce_h5_line_magic_python.py <tree root>. Exit 1 = REPRODUCED.
Adapted copy (fixprep of the break test of 6a9df8e): the %%timeit setup case is restated without -s, which %%timeit
does not have and IPython refuses (the external facts of the break test of 6a9df8e, E-09, E-10, E-11); its setup
code is the rest of the first line after the options (E-09). The original is kept in ../ce_h5_line_magic_python.py."""
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(ROOT, "model"))
import test_security as ts  # noqa: E402

assert os.path.samefile(ts.__file__, os.path.join(ROOT, "model", "test_security.py")), ts.__file__

CASES = {  # name: cells
    "%time with an alias": ["import torch as t\np = 'c.pt'", "%time m = t.load(p)"],
    "%timeit with an alias": ["import torch as t\np = 'c.pt'", "%timeit -n1 t.load(p)"],
    "%time with a loader as a value": ["import torch", "%time f = torch.load"],
    "%time with getattr": ["import torch\np = 'c.pt'", "%time m = getattr(torch, 'load')(p)"],
    "%%timeit setup line": ["p = 'c.pt'", "%%timeit -n1 -r1 import torch as t\nm = t.load(p)"],
    "%%prun body with a % line": ["import torch as t", "%%prun\nf = t.load\n%time x = 1\nf('c.pt')"],
}
CONTROLS = {  # the same loads where the checker reads Python: each must give a problem
    "plain cell with an alias": ["import torch as t\np = 'c.pt'", "m = t.load(p)"],
    "%%timeit body with an alias": ["p = 'c.pt'", "%%timeit -n1 -r1\nimport torch as t\nm = t.load(p)"],
    "plain cell with getattr": ["import torch\np = 'c.pt'", "m = getattr(torch, 'load')(p)"],
    "plain cell with a value": ["import torch", "f = torch.load"],
}

tmp = Path(tempfile.mkdtemp(prefix="ce_h5_"))
try:
    def check(name, cells):
        return ts.loading_problems([ts.write_notebook(tmp / f"{abs(hash(name))}.ipynb", *cells)], tmp)
    ctl = {n: check(n, c) for n, c in CONTROLS.items()}
    if not all(ctl.values()):
        print(f"PROBE INVALID: a control gave no problem: {[n for n, p in ctl.items() if not p]}")
        sys.exit(2)
    got = {n: check(n, c) for n, c in CASES.items()}
    missed = [n for n, p in got.items() if not p]
    summary = "; ".join(f"{n}: {len(p)}" for n, p in got.items()) + \
        f"; controls (plain cell, %%timeit body, getattr, value): {[len(p) for p in ctl.values()]}"
    if missed:
        print(f"REPRODUCED: {len(missed)}/{len(CASES)} magic forms give no problem. {summary}")
        sys.exit(1)
    print(f"NOT REPRODUCED: each magic form is reported. {summary}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
