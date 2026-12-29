"""H23: LOADERS ("each loader that can run code from the file it reads") misses numpy.lib.format.read_array and
torch.distributed.checkpoint.load, and numpy.load reached as numpy.lib.npyio.load.

python3 -I ce_h23_other_loaders.py <tree root>
Checker half: unsafe_loading on planted calls, with np.load and torch.hub.load as controls. System half,
observed here where numpy and torch are installed: each loader is handed a file whose pickle makes a directory
when it is unpickled (a harmless marker in a temporary directory). A loader counts only when the checker passes
it and the marker shows it ran code from the file.
"""
import os
import pickle
import shutil
import sys
import tempfile
import warnings
from pathlib import Path

root = os.path.abspath(sys.argv[1])
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(root, "model"))
import test_security as ts  # noqa: E402

planted = {
    "numpy.lib.format.read_array": "import numpy as np\nnp.lib.format.read_array(f, allow_pickle=True)\n",
    "from numpy.lib.format import read_array": "from numpy.lib.format import read_array\nread_array(f, allow_pickle=True)\n",
    "numpy.lib.npyio.load": "import numpy as np\nnp.lib.npyio.load(p, allow_pickle=True)\n",
    "torch.distributed.checkpoint.load": "import torch\ntorch.distributed.checkpoint.load(sd, checkpoint_id=p)\n",
    "import torch.distributed.checkpoint as dcp": "import torch.distributed.checkpoint as dcp\ndcp.load(sd, checkpoint_id=p)\n",
}
controls = {"np.load": "import numpy as np\nnp.load(p, allow_pickle=True)\n",
            "torch.hub.load": "import torch\ntorch.hub.load(r, m)\n"}
assert all(ts.unsafe_loading("c.py", src) for src in controls.values())  # the check ran and reads loaders
passed = {k: ts.unsafe_loading("p.py", src) == [] for k, src in planted.items()}


class Marker:
    def __init__(self, path):
        self.path = path

    def __reduce__(self):
        return (os.mkdir, (self.path,))


tmp = Path(tempfile.mkdtemp(prefix="ce_h23_"))
ran = {}
try:
    try:
        import numpy as np
        f = tmp / "a.npy"
        with open(f, "wb") as fp:
            np.lib.format.write_array_header_1_0(fp, {"descr": "|O", "fortran_order": False, "shape": (1,)})
            pickle.dump(Marker(str(tmp / "np-ran")), fp, protocol=3)
        try:
            with open(f, "rb") as fp:
                np.lib.format.read_array(fp, allow_pickle=True)
        except Exception:
            pass
        ran["numpy.lib.format.read_array"] = (tmp / "np-ran").is_dir()
        ran["numpy.lib.npyio.load exists"] = hasattr(np.lib.npyio, "load")
        ran["numpy"] = np.__version__
    except ImportError:
        ran["numpy"] = "not installed"
    try:
        import torch
        import torch.distributed.checkpoint as dcp
        d = tmp / "ckpt"
        d.mkdir()
        (d / ".metadata").write_bytes(pickle.dumps(Marker(str(tmp / "dcp-ran"))))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                dcp.load({}, checkpoint_id=str(d))
            except BaseException as e:  # torch's CheckpointException is a BaseException
                if isinstance(e, KeyboardInterrupt):
                    raise
        ran["torch.distributed.checkpoint.load"] = (tmp / "dcp-ran").is_dir()
        ran["torch"] = torch.__version__
    except ImportError:
        ran["torch"] = "not installed"
finally:
    shutil.rmtree(tmp)

counted = [k for k in ("numpy.lib.format.read_array", "torch.distributed.checkpoint.load")
           if ran.get(k) and passed[k]]
line = (f"checker passes: {[k for k, v in passed.items() if v]}; ran code from the file: "
        f"read_array {ran.get('numpy.lib.format.read_array')}, dcp.load {ran.get('torch.distributed.checkpoint.load')} "
        f"(numpy {ran.get('numpy')}, torch {ran.get('torch')}); np.lib.npyio.load exists: "
        f"{ran.get('numpy.lib.npyio.load exists')}; controls np.load and torch.hub.load reported")
if counted:
    print("REPRODUCED: " + line)
    sys.exit(1)
print("NOT REPRODUCED: " + line)
sys.exit(0)
