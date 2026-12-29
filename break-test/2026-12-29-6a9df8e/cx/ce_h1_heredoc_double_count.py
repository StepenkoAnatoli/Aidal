"""H1: a heredoc body that bash changes is counted twice in `found`, so a split name on a row that also holds a
whole name is cancelled. Usage: python3 -I ce_h1_heredoc_double_count.py <tree root>. Exit 1 = REPRODUCED."""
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

LINE = 'python3 -c "import torch; torch.load(a, weights_only=True); torch.lo"\'ad(b)\'\n'
CASES = {  # name: (text, whether the defect's condition holds)
    "real heredoc, body bash changes": ("bash <<SH\n" + LINE + "echo \\$HOME\nSH\n", True),
    "real heredoc, body unchanged (control)": ("bash <<SH\n" + LINE + "echo hi\nSH\n", False),
    "phantom heredoc in quotes, body bash would change": ("echo '<<EOF'\n" + LINE + "echo \\$HOME\nEOF\n", True),
    "same text without the << (control)": ("echo 'x'\n" + LINE + "echo \\$HOME\nEOF\n", False),
    # the cause: with no whole name on the row, the changed body leaves the split name reported
    "real heredoc, body bash changes, no whole name on the row (control)": (
        "bash <<SH\n" + LINE.replace("torch.load(a, weights_only=True); ", "") + "echo \\$HOME\nSH\n", False),
}
SPLIT = "x.sh:2: torch.load split by shell quoting or expansion, which this check cannot read"


def bash_hands(text, tmp):
    """The python3 argv bash hands on for text, seen with a fake python3 first on PATH."""
    out, fake = os.path.join(tmp, "out"), os.path.join(tmp, "bin")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    os.makedirs(fake, exist_ok=True)
    with open(os.path.join(fake, "python3"), "w") as f:
        f.write(f"#!{sys.executable} -I\nimport json, os, sys\nout = os.environ['CE_OUT']\n"
                "rec = {'argv': sys.argv[1:]}\n"
                "if sys.argv[1:2] == ['-']: rec['stdin'] = sys.stdin.buffer.read().decode('latin-1')\n"
                "open(os.path.join(out, '%03d.json' % len(os.listdir(out))), 'w').write(json.dumps(rec))\n")
    os.chmod(os.path.join(fake, "python3"), 0o755)
    with open(os.path.join(tmp, "x.sh"), "w") as f:
        f.write(text)
    env = {"PATH": f"{fake}:/usr/bin:/bin", "HOME": tmp, "CE_OUT": out, "LC_ALL": "C.UTF-8"}
    subprocess.run([shutil.which("bash", path=env["PATH"]), "x.sh"], cwd=tmp, env=env, capture_output=True, timeout=30)
    return [json.load(open(os.path.join(out, n))) for n in sorted(os.listdir(out))]


tmp = tempfile.mkdtemp(prefix="ce_h1_")
try:
    result, bad = {}, []
    for name, (text, condition) in CASES.items():
        got = ts.unsafe_loading_in_shell("x.sh", text)
        calls = bash_hands(text, tmp)
        handed = [c["argv"][1] for c in calls if c["argv"][:1] == ["-c"]]
        unsafe_handed = any("torch.load(b)" in code for code in handed)
        result[name] = (SPLIT in got, len(got), unsafe_handed)
        if not unsafe_handed:
            bad.append(f"bash handed python3 no torch.load(b) for {name!r}")
        if not condition and SPLIT not in got:
            bad.append(f"control {name!r} gave no split problem: {got}")
    if bad:
        print("PROBE INVALID: " + "; ".join(bad))
        sys.exit(2)
    missed = [n for n, (text, c) in CASES.items() if c and not result[n][0]]
    summary = "; ".join(f"{n}: split reported={r[0]} problems={r[1]} bash hands torch.load(b)={r[2]}"
                        for n, r in result.items())
    if missed:
        print(f"REPRODUCED: {len(missed)}/2 bash-changed bodies cancel the split name on row 2 "
              f"(controls report it; bash hands python3 an unsafe torch.load(b) in all {len(CASES)}). {summary}")
        sys.exit(1)
    print(f"NOT REPRODUCED: every case reports the split name. {summary}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
