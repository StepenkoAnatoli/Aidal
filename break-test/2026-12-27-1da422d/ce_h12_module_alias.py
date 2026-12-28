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

# H12: the alias map follows imports only: a module bound by assignment, a parameter or a dynamic lookup is not.
cases = ["import torch\nt = torch\nt.load(p)", "import torch\ns = torch.serialization\ns.load(p)",
         "import torch\ndef f(m):\n    return m.load(p)\nf(torch)", "import torch\nmods = {'t': torch}\nmods['t'].load(p)",
         "import torch\ngetattr(torch, 'load')(p)", "import importlib\nimportlib.import_module('torch').load(p)",
         "__import__('torch').load(p)", "import sys, torch\nsys.modules['torch'].load(p)",
         "pickle = __import__('pickle')\npickle.load(f)", "import importlib\nimportlib.import_module('pickle').load(f)"]
found = [len(ts.unsafe_loading("planted", src)) for src in cases]
control = [len(ts.unsafe_loading("planted", src)) for src in ("import torch as t\nt.load(p)", "import pickle")]
note(f"problems per case: {found}; controls (import torch as t / import pickle): {control}")
done(control == [1, 1] and found.count(0) > 0,
     f"{found.count(0)}/{len(cases)} loads through a module bound by assignment, a parameter, a container, getattr, "
     "importlib, __import__ or sys.modules give no problem; import aliases are found")
