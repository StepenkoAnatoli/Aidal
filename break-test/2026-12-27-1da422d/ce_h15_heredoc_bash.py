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

# H15: heredocs that bash reads differently from the HEREDOC regex. What bash hands python is taken from bash itself,
# with python defined as a shell function that only prints its standard input (nothing is run but bash and cat).
load_alias = "import torch as t\nt.load(p)\n"
cases = {"(a) delimiter PY-END": "python - <<'PY-END'\n" + load_alias + "PY-END\n",
         "(b) delimiter \\PY": "python - <<\\PY\n" + load_alias + "PY\n",
         "(c) an indented PY inside the body": "python - <<'PY'\nimport torch as t\ns = '''\n  PY\n'''\nt.load(p)\nPY\n",
         "(d) unquoted, torch.lo\\<newline>ad(p)": "python - <<PY\nimport torch\ntorch.lo\\\nad(p)\nPY\n",
         "(e) echo $((1<<PY)) on the line before": "echo $((1<<PY))\npython - <<'PY'\n" + load_alias + "PY\n"}
controls = {"(a)": "python - <<'PY'\n" + load_alias + "PY\n", "(e)": "python - <<'PY'\n" + load_alias + "PY\n",
            "(d)": "python - <<PY\nimport torch\ntorch.load(p)\nPY\n"}
tmp = pathlib.Path(tempfile.mkdtemp())


def delivered(text):
    """The standard input bash gives the python command in text."""
    f = tmp / "s.sh"
    f.write_text(text, encoding="utf-8")
    r = subprocess.run(["bash", "--noprofile", "--norc", "-c",
                        "python() { printf '\\n<<<IN\\n'; cat; printf '\\n>>>OUT\\n'; }; . \"$1\"", "bash", str(f)],
                       capture_output=True, text=True, timeout=30, env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")})
    return r.stdout.split("<<<IN\n", 1)[1].split("\n>>>OUT", 1)[0] if "<<<IN" in r.stdout else None


try:
    res = {}
    for k, text in cases.items():
        got = delivered(text)
        real = len(ts.unsafe_loading("bash", got)) if got is not None else None
        res[k] = (len(ts.unsafe_loading_in_shell("x.sh", text)), real)
    ctl = {k: len(ts.unsafe_loading_in_shell("x.sh", v)) for k, v in controls.items()}
finally:
    shutil.rmtree(tmp)
note(f"(check's problems, problems in what bash hands python): {res}; controls: {ctl}")
hit = [k for k, (check, real) in res.items() if check == 0 and real == 1]
done(bool(hit) and all(n == 1 for n in ctl.values()),
     f"{len(hit)}/5 heredocs hand python an unsafe torch.load (as bash itself delivers them) and give no problem "
     "from unsafe_loading_in_shell; the plain heredoc gives 1")
