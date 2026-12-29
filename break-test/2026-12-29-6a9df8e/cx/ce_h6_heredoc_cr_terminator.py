"""H6: a heredoc line `pass\\r` ends the body for the checker (read_text turns \\r\\n into \\n) but not for bash, which
compares the line byte for byte; the load after it goes unread. Usage: python3 -I ce_h6_heredoc_cr_terminator.py
<tree root>. Exit 1 = REPRODUCED."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(ROOT, "model"))
import test_security as ts  # noqa: E402

assert os.path.samefile(ts.__file__, os.path.join(ROOT, "model", "test_security.py")), ts.__file__

CASE = b"python3 - <<'pass'\nimport torch as t\npass\r\nm = t.load(p)\npass\n"
CONTROL = b"python3 - <<'pass'\nimport torch as t\nm = t.load(p)\npass\n"  # no CR line: the body is read


def bash_stdin(data, tmp):
    """What bash hands python3 on its input for this script, seen with a fake python3 first on PATH."""
    out, fake = tmp / "out", tmp / "bin"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    fake.mkdir(exist_ok=True)
    (fake / "python3").write_text(
        f"#!{sys.executable} -I\nimport json, os, sys\nout = os.environ['CE_OUT']\n"
        "rec = {'argv': sys.argv[1:]}\n"
        "if sys.argv[1:2] == ['-']: rec['stdin'] = sys.stdin.buffer.read().decode('latin-1')\n"
        "open(os.path.join(out, '%03d.json' % len(os.listdir(out))), 'w').write(json.dumps(rec))\n")
    (fake / "python3").chmod(0o755)
    (tmp / "run.sh").write_bytes(data)
    env = {"PATH": f"{fake}:/usr/bin:/bin", "HOME": str(tmp), "CE_OUT": str(out), "LC_ALL": "C.UTF-8"}
    subprocess.run([shutil.which("bash", path=env["PATH"]), "run.sh"], cwd=tmp, env=env, capture_output=True, timeout=30)
    recs = [json.loads((out / n).read_text()) for n in sorted(os.listdir(out))]
    return [r["stdin"].encode("latin-1") for r in recs if "stdin" in r]


tmp = Path(tempfile.mkdtemp(prefix="ce_h6_"))
try:
    (tmp / "sh").mkdir()
    case, control = tmp / "sh" / "x.sh", tmp / "sh" / "y.sh"
    case.write_bytes(CASE)
    control.write_bytes(CONTROL)
    assert case.read_bytes().count(b"\r") == 1
    got = ts.loading_problems([case], tmp / "sh")
    ctl = ts.loading_problems([control], tmp / "sh")
    kept = ts.unsafe_loading_in_shell("x.sh", CASE.decode("utf-8"))  # the same text with its CR kept
    if not ctl:
        print(f"PROBE INVALID: the control heredoc without a CR line gave no problem")
        sys.exit(2)
    handed = bash_stdin(CASE, tmp)
    runs_load = len(handed) == 1 and b"m = t.load(p)" in handed[0] and b"pass\r\n" in handed[0]
    compile(handed[0] if handed else b"", "stdin", "exec")  # Python's tokenizer accepts the \r\n line
    summary = (f"file with pass\\r line: {len(got)} problems; control without it: {ctl}; same text with the CR kept "
               f"(unsafe_loading_in_shell on the string): {kept}; bash hands python3 the body past pass\\r "
               f"including m = t.load(p): {runs_load}; the handed body compiles: True")
    if not got and runs_load:
        print(f"REPRODUCED: {summary}")
        sys.exit(1)
    print(f"NOT REPRODUCED: {summary}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
