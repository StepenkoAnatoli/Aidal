# Fitted on 29 December 2026 for heads from 96f5df9 on (the break test of 6a9df8e, H14, widened the private-key
# pattern to -----BEGIN (?:[A-Z0-9 ]*PRIVATE KEY|PGP (?:PRIVATE|SECRET) KEY BLOCK)-----): the private-key mutant now
# edits the first alternative, [A-Z0-9 ]*PRIVATE KEY to [A-Z0-9]+ PRIVATE KEY, as it did the whole pattern before.
# Nothing else changed. The copy it was fitted from is break-test/2026-12-27-1da422d/adapted/ on this branch.
# Adapted on 28 December 2026 for heads from 3626d50 on (the H15 fix rewrote the heredoc reader): the <<- mutant
# removes the new reader's tab stripping. Nothing else changed.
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

# H20: branches with no planted case. Each mutant narrows one branch of a copy of test_security.py's source (built
# in memory, with __file__ at the tree's own file so that its repository tests read the tree); a mutant survives if
# every test in the module still passes. A liveness probe shows each mutant changes what its branch finds.
import io, types, unittest
SRC = (ROOT / "model" / "test_security.py").read_text(encoding="utf-8")


def build(edits=(), patch=None):
    src = SRC
    for old, new in edits:
        if src.count(old) != 1:
            raise SystemExit(f"NOT REPRODUCED: probe defect, {old!r} is not in the source exactly once")
        src = src.replace(old, new)
    mod = types.ModuleType("test_security_mutant")
    mod.__file__ = str(ROOT / "model" / "test_security.py")
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    if patch:
        patch(mod)
    return mod


def suite_result(mod):
    r = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(unittest.TestLoader().loadTestsFromModule(mod))
    return r.testsRun, len(r.failures) + len(r.errors)


def shell_file(mod, suffix, text):
    tmp = pathlib.Path(tempfile.mkdtemp())
    try:
        (tmp / f"x{suffix}").write_text(text, encoding="utf-8")
        return len(mod.loading_problems([tmp / f"x{suffix}"], tmp))
    finally:
        shutil.rmtree(tmp)


load_sh = "python - <<'PY'\nimport torch\ntorch.load(p)\nPY\n"
W = ts.WorkflowTests.workflow
mutants = {
    "SHELL_SUFFIXES without .sh, .bash, .yaml": (
        (), lambda m: setattr(m, "SHELL_SUFFIXES", {".yml"}),
        lambda m: (shell_file(m, ".sh", load_sh), shell_file(m, ".bash", load_sh), shell_file(m, ".yaml", "run: " + load_sh.replace("\n", " ")))),
    "no <<- tab stripping": (
        [('lines = [line.lstrip("\\t") if m.group(1) else line for line in text[m.end():].split("\\n")]',
          'lines = [line for line in text[m.end():].split("\\n")]')], None,
        lambda m: len(m.unsafe_loading_in_shell("x.sh", "python - <<-PY\n\timport torch as t\n\tt.load(p)\n\tPY\n"))),
    "trigger rule without workflow_run": (
        [("pull_request_target|workflow_run", "pull_request_target")], None,
        lambda m: len(m.workflow_problems("p", W().replace("  pull_request:\n", "  workflow_run:\n    workflows: [x]\n")))),
    "secret rule without secrets: inherit": (
        [("|\\bsecrets:\\s*inherit\\b", "")], None,
        lambda m: len(m.workflow_problems("p", "on: pull_request\npermissions: {contents: read}\njobs:\n  a:\n"
                                               "    uses: ./.github/workflows/r.yml\n    secrets: inherit\n"))),
    "GitHub tokens ghp_ and github_pat_ only": (
        [("gh[pousr]_", "ghp_")], None,
        lambda m: len(m.credentials("p", " ".join("gh" + c + "_" + "Z9" * 18 for c in "ousr")))),
    "private keys need a word before PRIVATE": (
        [("-----BEGIN (?:[A-Z0-9 ]*PRIVATE KEY|", "-----BEGIN (?:[A-Z0-9]+ PRIVATE KEY|")], None,
        lambda m: len(m.credentials("p", "-----BEGIN " + "PRIVATE KEY-----"))),
}
base = build()
ran, broken = suite_result(base)
note(f"unmutated: {ran} tests, {broken} failing")
killed_ctl = suite_result(build([("pull_request_target|workflow_run", "workflow_run")]))
note(f"control mutant (trigger rule without pull_request_target): {killed_ctl[1]} failing of {killed_ctl[0]}")
survivors = []
for label, (edits, patch, live) in mutants.items():
    m = build(edits, patch)
    before, after = live(base), live(m)
    n, bad = suite_result(m)
    note(f"{label}: branch finds {before} -> {after}; tests {n}, failing {bad}")
    if before != after and bad == 0 and n == ran:
        survivors.append(label)
done(broken == 0 and killed_ctl[1] > 0 and bool(survivors),
     f"{len(survivors)}/{len(mutants)} live mutants pass all {ran} tests of test_security.py "
     f"({'; '.join(survivors)}); a mutant that drops pull_request_target fails {killed_ctl[1]}")
