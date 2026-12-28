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

# H22: a shell call the tokenizer cannot read is reported as "without weights_only=True".
text = 'python3 -c "import torch; torch.load(\\"c.pt\\", weights_only=True)"'
got = ts.unsafe_loading_in_shell("x.sh", text)
readable = ts.unsafe_loading_in_shell("x.sh", "python3 -c 'import torch; torch.load(\"c.pt\", weights_only=True)'")
note(f"messages: {got}; the same call with readable quotes: {readable}; weights_only=True in the text: {'weights_only=True' in text}")
done(got == ["x.sh:1: torch.load without weights_only=True"] and readable == [],
     "a call whose text passes weights_only=True but that the tokenizer cannot read is reported as "
     "'torch.load without weights_only=True'")
