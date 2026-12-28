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

# H26: the parent checkpoint is hashed by path (require_approved_data -> _parent -> sha256_file), then torch.load
# opens the path again (train.py's --finetune-from load). The order is read from train.main's AST; the window is
# shown with the real policy_gate._parent and torch.load on two harmless checkpoints of ours.
import ast, hashlib
src = (ROOT / "model" / "train.py").read_text(encoding="utf-8")
main = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "main")
gate = [n.lineno for n in ast.walk(main) if isinstance(n, ast.Call) and ts.dotted(n.func) == "policy_gate.require_approved_data"]
loads = [n for n in ast.walk(main) if isinstance(n, ast.Call) and ts.dotted(n.func) == "torch.load"
         and n.args and ts.dotted(n.args[0]) == "args.finetune_from"]
gate_passes_path = bool(gate) and any(ts.dotted(a) == "args.finetune_from" for n in ast.walk(main) if isinstance(n, ast.Call)
                                      and ts.dotted(n.func) == "policy_gate.require_approved_data" for a in n.args)
sys.path.insert(0, str(ROOT / "model"))
pg = load("policy_gate", "model/policy_gate.py")
import torch
tmp = pathlib.Path(tempfile.mkdtemp())
try:
    parent = tmp / "parent.pt"
    torch.save({"step": 1, "who": "approved"}, parent)
    approved = hashlib.sha256(parent.read_bytes()).hexdigest()
    checked = pg._parent(str(parent)) == approved  # what require_approved_data compares with the run file
    torch.save({"step": 2, "who": "swapped"}, tmp / "other.pt")
    os.replace(tmp / "other.pt", parent)  # a writer between the check and the load
    got = torch.load(str(parent), map_location="cpu", weights_only=True)
    loaded_is_approved = hashlib.sha256(parent.read_bytes()).hexdigest() == approved
finally:
    shutil.rmtree(tmp)
note(f"require_approved_data called at line {gate} with args.finetune_from: {gate_passes_path}; torch.load(args.finetune_from) "
     f"at line {[n.lineno for n in loads]}; hash check passed: {checked}; loaded: {got.get('who')}; loaded bytes approved: {loaded_is_approved}")
done(gate_passes_path and bool(loads) and min(n.lineno for n in loads) > max(gate) and checked and got.get("who") == "swapped",
     "the parent is hashed by path and opened again by path later in train.main; a file replaced in between is loaded "
     "with no second check (only weights_only=True limits it)")
