"""H7: an expansion inside or before the torch part of a torch.load name, or inside a pickle-family module name, is
not reported, though the code's comment says an expansion inside a torch.load name is a name it cannot read.
bash's side is seen with a fake python3 first on PATH. Usage: python3 -I ce_h7_expansion_in_name.py <tree root>."""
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

# name: (shell text, what bash must hand python3 for the case to hold, whether the code's comment covers it)
CASES = {
    "tor${X}ch.load": ('python3 -c "import torch; tor${X}ch.load(p)"', "torch.load(p)", "inside the name"),
    "torch${X}.load": ('python3 -c "import torch; torch${X}.load(p)"', "torch.load(p)", "inside the name"),
    "tor`true`ch.load": ('python3 -c "import torch; tor`true`ch.load(p)"', "torch.load(p)", "inside the name"),
    "${T}.load, T=torch": ('T=torch; python3 -c "import torch; ${T}.load(p)"', "torch.load(p)",
                           "a variable holding a whole name (43e3be5: not followed)"),
    "$(echo torch).load": ('python3 -c "import torch; $(echo torch).load(p)"', "torch.load(p)",
                           "a substitution giving a whole name"),
    "'import pic'\"${X}\"'kle'": ("python3 -c 'import pic'\"${X}\"'kle'", "import pickle", "a pickle-family name"),
    "\"import pic${X}kle\"": ('python3 -c "import pic${X}kle"', "import pickle", "a pickle-family name"),
}
CONTROLS = {  # expansions the check is said to report, and a plain call: each must give a problem
    "torch.lo${X}ad": ('python3 -c "import torch; torch.lo${X}ad(p)"', "torch.load(p)"),
    "torch.serialization${X}.load": ('python3 -c "import torch; torch.serialization${X}.load(p)"',
                                     "torch.serialization.load(p)"),
    "plain torch.load": ('python3 -c "import torch; torch.load(p)"', "torch.load(p)"),
    "plain import pickle": ('python3 -c "import pickle"', "import pickle"),
}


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
    env = {"PATH": f"{fake}:/usr/bin:/bin", "HOME": tmp, "CE_OUT": out, "LC_ALL": "C.UTF-8"}  # X is unset: empty
    subprocess.run([shutil.which("bash", path=env["PATH"]), "x.sh"], cwd=tmp, env=env, capture_output=True, timeout=30)
    return [json.load(open(os.path.join(out, n))) for n in sorted(os.listdir(out))]


tmp = tempfile.mkdtemp(prefix="ce_h7_")
try:
    bad = []

    def run(text, want):
        got = ts.unsafe_loading_in_shell("x.sh", text)
        argv = bash_hands(text, tmp)
        handed = len(argv) == 1 and argv[0][:1] == ["-c"] and want in argv[0][1]
        return got, handed
    ctl = {n: run(t, w) for n, (t, w) in CONTROLS.items()}
    bad += [f"control {n}: problems={g} bash hands it={h}" for n, (g, h) in ctl.items() if not (g and h)]
    got = {n: run(t, w) for n, (t, w, _) in CASES.items()}
    bad += [f"bash does not hand python3 the whole name for {n}" for n, (_, h) in got.items() if not h]
    if bad:
        print("PROBE INVALID: " + "; ".join(bad))
        sys.exit(2)
    missed = [n for n, (g, _) in got.items() if not g]
    summary = "; ".join(f"{n} [{CASES[n][2]}]: {len(g)}" for n, (g, _) in got.items()) + \
        "; controls torch.lo${X}ad, torch.serialization${X}.load, plain torch.load, plain import pickle: " + \
        str([len(g) for g, _ in ctl.values()]) + "; bash hands python3 the whole name in every case"
    if missed:
        print(f"REPRODUCED: {len(missed)}/{len(CASES)} expanded names give no problem. {summary}")
        sys.exit(1)
    print(f"NOT REPRODUCED: each expanded name is reported. {summary}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
