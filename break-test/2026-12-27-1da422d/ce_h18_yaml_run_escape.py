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

# H18: YAML run text is searched raw, so a YAML escape hides a torch.load in a workflow.
try:
    import yaml
except ImportError:
    yaml = None
head = "jobs:\n  a:\n    runs-on: x\n    steps:\n"
cases = {"\\x61 escape": head + "      - run: \"python -c 'import torch; torch.lo\\x61d(p)'\"\n",
         "escaped line break": head + "      - run: \"python -c 'import torch; torch.lo\\\n          ad(p)'\"\n"}
control = head + "      - run: \"python -c 'import torch; torch.load(p)'\"\n"
tmp = pathlib.Path(tempfile.mkdtemp())
try:
    res = {}
    for i, (k, text) in enumerate(cases.items()):
        (tmp / f"w{i}.yml").write_text(text, encoding="utf-8")
        decoded = None
        if yaml:
            run = yaml.safe_load(text)["jobs"]["a"]["steps"][0]["run"]
            decoded = len(ts.unsafe_loading_in_shell("decoded", run))
        res[k] = (len(ts.loading_problems([tmp / f"w{i}.yml"], tmp)), decoded)
    (tmp / "c.yml").write_text(control, encoding="utf-8")
    ctl = len(ts.loading_problems([tmp / "c.yml"], tmp))
finally:
    shutil.rmtree(tmp)
note(f"(check's problems, problems in the run string PyYAML decodes): {res}; control: {ctl}")
hit = [k for k, (check, dec) in res.items() if check == 0 and dec == 1]
done(bool(hit) and ctl == 1, f"{len(hit)}/2 workflow run steps that decode to python -c 'import torch; torch.load(p)' "
     "give no problem from loading_problems; the plain spelling gives 1" + ("" if yaml else " (no PyYAML: not decoded)"))
