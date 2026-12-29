"""H10: names are matched by (row, kind), so a whole name in the text as written that quote removal merges into a
longer word (my'"torch.load -> mytorch.load) cancels a different, split name on the same row. bash's side is seen
with a fake python3 first on PATH. Usage: python3 -I ce_h10_row_identity.py <tree root>. Exit 1 = REPRODUCED."""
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

CASE = "python3 -c 'import torch as mytorch; import torch; my'\"torch.load(p, weights_only=True); torch.lo\"'ad(q)'"
CONTROL = "python3 -c 'import torch as mytorch; import torch; '\"torch.load(p, weights_only=True); torch.lo\"'ad(q)'"
SPLIT = "x.sh:1: torch.load split by shell quoting or expansion, which this check cannot read"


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


tmp = tempfile.mkdtemp(prefix="ce_h10_")
try:
    got = ts.unsafe_loading_in_shell("x.sh", CASE)
    ctl = ts.unsafe_loading_in_shell("x.sh", CONTROL)
    handed = bash_hands(CASE, tmp)
    code = handed[0][1] if len(handed) == 1 and handed[0][:1] == ["-c"] else ""
    holds = "mytorch.load(p, weights_only=True)" in code and code.endswith("; torch.load(q)")
    if ctl != [SPLIT] or not holds:
        print(f"PROBE INVALID: control gave {ctl}; bash hands mytorch.load(...) and an unsafe torch.load(q): {holds}")
        sys.exit(2)
    summary = (f"with the my prefix: {len(got)} problems; control without it: 1 split problem on row 1; bash hands "
               "python3 'mytorch.load(p, weights_only=True); torch.load(q)'")
    if SPLIT not in got:
        print(f"REPRODUCED: {summary}")
        sys.exit(1)
    print(f"NOT REPRODUCED: {summary}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
