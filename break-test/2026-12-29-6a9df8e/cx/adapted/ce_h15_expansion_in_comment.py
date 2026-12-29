"""H15: an expansion inside a Python comment, inside a python3 -c string, can close the torch.load call
before weights_only=True once bash expands it, and the shell check reads the call as written.

python3 -I ce_h15_expansion_in_comment.py <tree root>
Runs the planted script with bash (--noprofile --norc), with a fake python3 first on PATH that writes the code
it is handed to a file, so what bash hands python3 is observed, not assumed. That code is then read with the
module's own Python check (unsafe_loading).
Adapted copy (fixprep of the break test of 6a9df8e): X is set by a double-quoted string that holds a real newline,
not by X=$'\\n); f(', because the fix for H8 makes a $'...' string with an escape a problem, which broke the
no-expansion control; bash gives X the same value either way. The original is kept in ../ce_h15_expansion_in_comment.py.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = os.path.abspath(sys.argv[1])
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(root, "model"))
import test_security as ts  # noqa: E402

LOAD = "torch." + "load"
CASES = {
    # the counterexample: $X sits inside a Python comment, between the call's arguments
    "comment": "X=\"\n); f(\"\npython3 -c \"import torch; " + LOAD + "(p, #$X\nweights_only=True)\"\n",
    # control, the condition removed: the same call with no expansion in the comment
    "no-expansion": "X=\"\n); f(\"\npython3 -c \"import torch; " + LOAD + "(p, #\nweights_only=True)\"\n",
    # control, the expansion outside a comment: reported as a call the check cannot read
    "outside-comment": "X=\"\n); f(\"\npython3 -c \"import torch; " + LOAD + "(p, $X\nweights_only=True)\"\n",
}

tmp = tempfile.mkdtemp(prefix="ce_h15_")
results = {}
try:
    bindir = Path(tmp) / "bin"
    bindir.mkdir()
    fake = bindir / "python3"
    fake.write_text('#!/bin/sh\n[ "$1" = -c ] && printf %s "$2" > "$CE_OUT"\n', encoding="utf-8")
    fake.chmod(0o755)
    bash = shutil.which("bash")
    assert bash, "no bash"
    for case, text in CASES.items():
        script = Path(tmp) / f"{case}.sh"
        script.write_text(text, encoding="utf-8")
        out = Path(tmp) / f"{case}.out"
        env = {"PATH": f"{bindir}:/usr/bin:/bin", "CE_OUT": str(out), "LC_ALL": "C"}
        subprocess.run([bash, "--noprofile", "--norc", str(script)], env=env, check=True, cwd=tmp)
        handed = out.read_text(encoding="utf-8")  # what python3 would run
        checker = ts.unsafe_loading_in_shell(f"{case}.sh", text)
        received = ts.unsafe_loading("received", handed)
        results[case] = (checker, received)
finally:
    shutil.rmtree(tmp)

checker, received = results["comment"]
# controls: without the expansion, python3 gets a safe call and nothing is reported; outside a comment it is reported
assert results["no-expansion"] == ([], []), results["no-expansion"]
assert any("cannot read" in p for p in results["outside-comment"][0]), results["outside-comment"]
assert received, "the probe did not reach python3 with an unsafe call"  # bash's side, observed
if checker == []:
    print(f"REPRODUCED: shell check -> [], but python3 is handed code whose Python check is {received}; "
          f"controls: no expansion -> {results['no-expansion']}, expansion outside the comment -> "
          f"{results['outside-comment'][0]}")
    sys.exit(1)
print(f"NOT REPRODUCED: shell check -> {checker}; python3 handed -> {received}")
sys.exit(0)
