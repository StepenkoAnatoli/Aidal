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

# H28: torch facts SECURITY.md states. With torch 2.8.0 here: TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD against an explicit
# weights_only=True, and load in torch's and torch.serialization's __all__. Our payload only creates a marker file in
# our temporary directory. CVE-2025-32434 (torch < 2.6.0) needs an older torch: not probed.
import torch
tmp = pathlib.Path(tempfile.mkdtemp())
try:
    marker = tmp / "marker"

    class Payload:
        def __reduce__(self):
            return (open, (str(marker), "w"))
    torch.save({"x": Payload()}, tmp / "c.pt")
    child = ("import sys, torch\nkw = {} if sys.argv[2] == 'unset' else {'weights_only': sys.argv[2] == 'True'}\n"
             "try:\n    torch.load(sys.argv[1], **kw)\n    print('loaded')\nexcept Exception as e:\n    print(type(e).__name__)\n")
    (tmp / "child.py").write_text(child, encoding="utf-8")
    res = {}
    for env_on in (True, False):
        for wo in ("True", "unset", "False"):
            env = {k: v for k, v in os.environ.items() if k != "TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD"}
            if env_on:
                env["TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD"] = "1"
            r = subprocess.run([sys.executable, "-I", str(tmp / "child.py"), str(tmp / "c.pt"), wo], capture_output=True,
                               text=True, env=env, timeout=120, cwd=tmp)
            res[(env_on, wo)] = (r.stdout.strip().splitlines()[-1:] or ["?"])[0], marker.exists()
            if marker.exists():
                marker.unlink()
finally:
    shutil.rmtree(tmp)
for k, v in res.items():
    note(f"TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD={'1' if k[0] else 'unset'}, weights_only={k[1]}: {v[0]}, payload ran {v[1]}")
alls = ("load" in torch.__all__, "load" in torch.serialization.__all__)
note(f"torch {torch.__version__}: load in torch.__all__, torch.serialization.__all__: {alls}")
env_active = res[(True, "unset")][1]  # the variable is in force: it turns an unset weights_only into an unsafe load
held = not res[(True, "True")][1] and res[(False, "False")][1] and all(alls)
done(not held, f"torch {torch.__version__}: with the variable set, an explicit weights_only=True still refused the file "
     f"(payload ran: {res[(True, 'True')][1]}); the variable is in force for an unset weights_only (payload ran: {env_active}); "
     f"load is in both __all__: {all(alls)}")
