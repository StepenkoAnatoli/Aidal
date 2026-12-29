"""H8: bash's ANSI-C quoting $'...' decodes escapes (\\x61, \\141, \\u0061) that the checker's joined-word reading
leaves as written, so torch.lo\\x61d(p) inside $'...' is not found. bash's side is seen with a fake python3 first on
PATH. Usage: python3 -I ce_h8_ansi_c_quoting.py <tree root>. Exit 1 = REPRODUCED."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(ROOT, "model"))
import test_security as ts  # noqa: E402

assert os.path.samefile(ts.__file__, os.path.join(ROOT, "model", "test_security.py")), ts.__file__

CASES = {"hex \\x61": "python3 -c $'import torch; torch.lo\\x61d(p)'",
         "octal \\141": "python3 -c $'import torch; torch.lo\\141d(p)'",
         "unicode \\u0061": "python3 -c $'import torch; torch.lo\\u0061d(p)'",
         "pickle, hex \\x6b": "python3 -c $'import pic\\x6ble'"}
WANT = {"pickle, hex \\x6b": "import pickle"}
CONTROLS = {"$'...' without an escape": "python3 -c $'import torch; torch.load(p)'",
            "plain single quotes": "python3 -c 'import torch; torch.load(p)'"}


def bash_hands(text, tmp):
    out, fake = os.path.join(tmp, "out"), os.path.join(tmp, "bin")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    os.makedirs(fake, exist_ok=True)
    with open(os.path.join(fake, "python3"), "w") as f:
        f.write(f"#!{sys.executable} -I\nimport json, os, sys\nout = os.environ['CE_OUT']\n"
                "open(os.path.join(out, '%03d.json' % len(os.listdir(out))), 'w').write(json.dumps(sys.argv[1:]))\n")
    os.chmod(os.path.join(fake, "python3"), 0o755)
    with open(os.path.join(tmp, "x.sh"), "w") as f:
        f.write(text + "\n")
    env = {"PATH": f"{fake}:/usr/bin:/bin", "HOME": tmp, "CE_OUT": out, "LC_ALL": "C.UTF-8"}
    subprocess.run([shutil.which("bash", path=env["PATH"]), "x.sh"], cwd=tmp, env=env, capture_output=True, timeout=30)
    return [json.load(open(os.path.join(out, n))) for n in sorted(os.listdir(out))]


tmp = tempfile.mkdtemp(prefix="ce_h8_")
try:
    def run(name, text):
        argv = bash_hands(text, tmp)
        want = WANT.get(name, "torch.load(p)")
        return ts.unsafe_loading_in_shell("x.sh", text), len(argv) == 1 and want in argv[0][1]
    ctl = {n: run(n, t) for n, t in CONTROLS.items()}
    got = {n: run(n, t) for n, t in CASES.items()}
    bad = [f"control {n}: problems={g} bash hands it={h}" for n, (g, h) in ctl.items() if not (g and h)]
    bad += [f"bash does not decode {n}" for n, (_, h) in got.items() if not h]
    if bad:
        print("PROBE INVALID: " + "; ".join(bad))
        sys.exit(2)
    missed = [n for n, (g, _) in got.items() if not g]
    summary = "; ".join(f"{n}: {len(g)}" for n, (g, _) in got.items()) + \
        f"; controls ($'...' without an escape, plain quotes): {[len(g) for g, _ in ctl.values()]}" + \
        "; bash hands python3 the decoded name in every case"
    if missed:
        print(f"REPRODUCED: {len(missed)}/{len(CASES)} $'...' escapes give no problem. {summary}")
        sys.exit(1)
    print(f"NOT REPRODUCED: each $'...' escape is reported. {summary}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
