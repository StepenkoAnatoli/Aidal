"""H11: a module that is the base of an attribute lookup is exempt from the value rule, so a loader or a pickle
module reached through a lookup that does not end in a loader name is not found. The runtime half (what each form
names in torch 2.8.0) is seen by importing torch when it is installed, and is skipped otherwise.
Usage: python3 -I ce_h11_lookup_base_exempt.py <tree root>. Exit 1 = REPRODUCED."""
import os
import sys

sys.dont_write_bytecode = True
ROOT = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(ROOT, "model"))
import test_security as ts  # noqa: E402

assert os.path.samefile(ts.__file__, os.path.join(ROOT, "model", "test_security.py")), ts.__file__

CASES = {
    "torch.serialization.pickle.load": "import torch\nm = torch.serialization.pickle.load(open(p, 'rb'))\n",
    "torch.__dict__['load']": "import torch\nm = torch.__dict__['load'](p)\n",
    "torch.__getattribute__('load')": "import torch\nm = torch.__getattribute__('load')(p)\n",
    "pkgutil.resolve_name('torch:load')": "import pkgutil\nm = pkgutil.resolve_name('torch:load')(p)\n",
}
CONTROLS = {"torch.load(p)": "import torch\nm = torch.load(p)\n",
            "getattr(torch, 'load')(p)": "import torch\nm = getattr(torch, 'load')(p)\n",
            "import pickle": "import pickle\n",
            "torch used as a value": "import torch\nx = torch\n"}

ctl = {n: ts.unsafe_loading("planted", s) for n, s in CONTROLS.items()}
if not all(ctl.values()):
    print(f"PROBE INVALID: a control gave no problem: {[n for n, p in ctl.items() if not p]}")
    sys.exit(2)
got = {n: ts.unsafe_loading("planted", s) for n, s in CASES.items()}
try:  # runtime half: each form names torch.load, or pickle's load
    import pickle
    import pkgutil
    import torch
    import torch.serialization
    runtime = {"torch.serialization.pickle.load": torch.serialization.pickle.load is pickle.load,
               "torch.__dict__['load']": torch.__dict__["load"] is torch.load,
               "torch.__getattribute__('load')": torch.__getattribute__("load") is torch.load,
               "pkgutil.resolve_name('torch:load')": pkgutil.resolve_name("torch:load") is torch.load}
    seen = f"torch {torch.__version__}: each names the loader: {all(runtime.values())} {runtime}"
except ImportError:
    runtime, seen = {}, "torch not installed: the runtime half was not seen"
missed = [n for n, p in got.items() if not p]
summary = "; ".join(f"{n}: {len(p)}" for n, p in got.items()) + \
    f"; controls (torch.load, getattr, import pickle, value): {[len(p) for p in ctl.values()]}; {seen}"
if missed and (not runtime or all(runtime[n] for n in missed)):
    print(f"REPRODUCED: {len(missed)}/{len(CASES)} lookups give no problem. {summary}")
    sys.exit(1)
print(f"NOT REPRODUCED: {summary}")
