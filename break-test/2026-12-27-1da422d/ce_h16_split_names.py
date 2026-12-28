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

# H16: shell text is searched by name, so a name split by shell quoting or a variable is not found. The -c argument
# is taken from bash itself, with python3 defined as a shell function that only prints its arguments.
cases = {"'torch.lo''ad(p)'": "python3 -c 'import torch; torch.lo''ad(p)'\n",
         "\"torch.l\"oad\"(p)\"": "python3 -c \"import torch; torch.l\"oad\"(p)\"\n",
         "L=load; torch.$L(p)": "L=load; python3 -c \"import torch; torch.$L(p)\"\n"}
tmp = pathlib.Path(tempfile.mkdtemp())


def argument(text):
    f = tmp / "s.sh"
    f.write_text(text, encoding="utf-8")
    r = subprocess.run(["bash", "--noprofile", "--norc", "-c", "python3() { printf '%s\\0' \"$@\"; }; . \"$1\"", "bash",
                        str(f)], capture_output=True, text=True, timeout=30, env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")})
    args = r.stdout.split("\0")
    return args[args.index("-c") + 1] if "-c" in args else None


try:
    res = {}
    for k, text in cases.items():
        code = argument(text)
        res[k] = (len(ts.unsafe_loading_in_shell("x.sh", text)), None if code is None else len(ts.unsafe_loading("bash", code)))
finally:
    shutil.rmtree(tmp)
control = len(ts.unsafe_loading_in_shell("x.sh", "python3 -c 'import torch; torch.load(p)'\n"))
note(f"(check's problems, problems in the argument bash builds): {res}; control: {control}")
hit = [k for k, (check, real) in res.items() if check == 0 and real == 1]
done(bool(hit) and control == 1, f"{len(hit)}/3 python3 -c calls whose argument, as bash builds it, is "
     "'import torch; torch.load(p)' give no problem; the unsplit call gives 1")
