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

# H13: other unpickling entry points are not in TORCH_LOADS or PICKLE_FAMILY. Each that runs here (torch 2.8.0,
# numpy, pandas) loads a harmless file of ours whose payload only creates a marker file in our temporary directory.
cases = {"torch.hub.load_state_dict_from_url": "import torch\ntorch.hub.load_state_dict_from_url(u)",
         "torch.hub.load": "import torch\ntorch.hub.load('a/b', 'm')", "torch.jit.load": "import torch\ntorch.jit.load(p)",
         "numpy.load(allow_pickle=True)": "import numpy\nnumpy.load(p, allow_pickle=True)",
         "pandas.read_pickle": "import pandas\npandas.read_pickle(p)",
         "torch.package.PackageImporter": "import torch\ntorch.package.PackageImporter(p).load_pickle('a', 'b')",
         "ForkingPickler.loads": "import multiprocessing.reduction\nmultiprocessing.reduction.ForkingPickler.loads(b)",
         "torch.serialization._load": "import torch\ntorch.serialization._load(p)"}
missed = [k for k, src in cases.items() if ts.unsafe_loading("planted", src) == []]
note(f"no problem from the check: {missed}")
ran = {}
tmp = pathlib.Path(tempfile.mkdtemp())
try:
    marker = tmp / "marker"

    class Payload:
        def __reduce__(self):
            return (open, (str(marker), "w"))

    def fired():
        hit = marker.exists()
        if hit:
            marker.unlink()
        return hit
    try:
        import torch
        hub = tmp / "hub"
        hub.mkdir()
        torch.save({"x": Payload()}, hub / "c.pt")
        torch.hub.load_state_dict_from_url((hub / "c.pt").as_uri(), model_dir=str(hub), progress=False)
        ran["torch.hub.load_state_dict_from_url (default weights_only)"] = fired()
        torch.save({"x": Payload()}, tmp / "w.pt")
        try:
            torch.load(tmp / "w.pt", weights_only=True)
        except Exception:
            pass
        ran["control: torch.load(weights_only=True) on the same kind of file"] = fired()
    except ImportError:
        note("torch not installed: the torch half did not run")
    try:
        import numpy
        numpy.save(tmp / "a.npy", numpy.array([Payload()], dtype=object))
        numpy.load(tmp / "a.npy", allow_pickle=True)
        ran["numpy.load(allow_pickle=True)"] = fired()
    except ImportError:
        note("numpy not installed")
    try:
        import pandas, pickle
        (tmp / "f.pkl").write_bytes(pickle.dumps(Payload()))
        pandas.read_pickle(tmp / "f.pkl")
        ran["pandas.read_pickle"] = fired()
    except ImportError:
        note("pandas not installed")
finally:
    shutil.rmtree(tmp)
note(f"payload ran: {ran}")
runs = [k for k, v in ran.items() if v and not k.startswith("control")]
control_ok = ran.get("control: torch.load(weights_only=True) on the same kind of file") is False
done(bool(missed) and bool(runs) and control_ok,
     f"{len(missed)}/{len(cases)} other loaders pass the check, and {len(runs)} of them ran our file's payload here "
     f"({', '.join(runs)}); torch.load(weights_only=True) refused the same file")
