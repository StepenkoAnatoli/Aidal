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

# H14: weights_only=True with add_safe_globals or safe_globals is not reported, and in torch 2.8.0 the allowlisted
# global is called from the file. Our payload only creates a marker file in our temporary directory.
cases = ["import torch, os\ntorch.serialization.add_safe_globals([os.system])\ntorch.load(p, weights_only=True)",
         "import torch, builtins\nwith torch.serialization.safe_globals([builtins.eval]):\n    torch.load(p, weights_only=True)"]
missed = sum(ts.unsafe_loading("planted", src) == [] for src in cases)
import torch
tmp = pathlib.Path(tempfile.mkdtemp())
try:
    marker = tmp / "marker"

    class Payload:
        def __reduce__(self):
            return (open, (str(marker), "w"))
    torch.save({"x": Payload()}, tmp / "c.pt")
    try:
        torch.load(tmp / "c.pt", weights_only=True)
        plain = "loaded"
    except Exception as e:
        plain = type(e).__name__
    plain_fired = marker.exists()
    with torch.serialization.safe_globals([open]):
        torch.load(tmp / "c.pt", weights_only=True)["x"].close()
    widened_fired = marker.exists()
finally:
    shutil.rmtree(tmp)
note(f"check misses {missed}/2; torch {torch.__version__}: weights_only=True alone -> {plain}, payload ran {plain_fired}; "
     f"with safe_globals([open]) payload ran {widened_fired}")
done(missed == 2 and not plain_fired and widened_fired,
     f"the check passes both allowlist widenings, and torch {torch.__version__} with weights_only=True calls the "
     "allowlisted global from the file (refused without the allowlist)")
