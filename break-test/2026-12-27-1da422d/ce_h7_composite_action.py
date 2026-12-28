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


def oracles(text):
    """Standard-YAML readings of text by the parsers this machine has (stand-ins for GitHub's): [(name, data)]."""
    out = []
    try:
        import yaml
        out.append((f"PyYAML {yaml.__version__}", yaml.safe_load(text)))
    except ImportError:
        pass
    ruby = shutil.which("ruby")
    if ruby:
        r = subprocess.run([ruby, "-ryaml", "-rjson", "-e",
                            "print JSON.generate(YAML.safe_load(STDIN.read, aliases: true))"],
                           input=text, capture_output=True, text=True, timeout=60)
        out.append(("Psych", json.loads(r.stdout) if r.returncode == 0 else None))
    return out


def on(d):  # YAML 1.1 reads the key on as true
    return d.get("on", d.get(True, d.get("true")))


def steps(d):
    return [s for job in d["jobs"].values() for s in job.get("steps", [])]


def case(label, text, problem, meaning, control=None):
    """One planted workflow: whether the check misses `problem`, whether every parser reads `meaning` into it,
    and whether the check finds `problem` in the control (the same text without the condition)."""
    found = ts.workflow_problems("planted", text)
    missed = not any(problem in p for p in found)
    readings = []
    for name, data in oracles(text):
        try:
            readings.append((name, bool(data is not None and meaning(data))))
        except (KeyError, TypeError, AttributeError, IndexError):
            readings.append((name, False))
    ctl = None if control is None else any(problem in p for p in ts.workflow_problems("planted", control))
    note(f"{label}: check missed={missed} ({len(found)} problems); YAML meaning={readings}; control found={ctl}")
    return missed and bool(readings) and all(ok for _, ok in readings) and ctl is not False, readings

# H7: a checkout inside a local composite action is not read, though it runs in the workflow's job.
W = ts.WorkflowTests.workflow
good = "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
action = ("name: fetch\nruns:\n  using: composite\n  steps:\n    - uses: actions/checkout@v4\n"
          "    - run: echo fetched\n      shell: bash\n")
test = ts.WorkflowTests("test_ci_gives_pull_requests_no_secret_and_no_write_token")


def run_test(tree):
    """WorkflowTests' repository test, with the module's ROOT (the symbol it reads) pointed at tree."""
    saved = ts.ROOT
    ts.ROOT = tree
    try:
        result = test.defaultTestResult()
        test.run(result)
        return result.testsRun == 1 and result.wasSuccessful(), result.testsRun
    finally:
        ts.ROOT = saved


tmp = pathlib.Path(tempfile.mkdtemp())
try:
    wf = tmp / ".github" / "workflows"
    wf.mkdir(parents=True)
    (tmp / ".github" / "actions" / "fetch").mkdir(parents=True)
    (tmp / ".github" / "actions" / "fetch" / "action.yml").write_text(action, encoding="utf-8")
    (wf / "w.yml").write_text(W(steps=good + "      - uses: ./.github/actions/fetch\n"), encoding="utf-8")
    passes, ran = run_test(tmp)
    in_action = ts.workflow_problems("action.yml", action)
    (wf / "w.yml").write_text(W(steps=good + "      - uses: actions/checkout@v4\n"), encoding="utf-8")
    control_passes, control_ran = run_test(tmp)
finally:
    shutil.rmtree(tmp)
note(f"test passes with the composite checkout: {passes} (ran {ran}); the action file, if read: {in_action}; "
     f"the same checkout in the workflow passes: {control_passes} (ran {control_ran})")
checkout_problem = any("checkout step without" in p for p in in_action)
done(passes and ran == 1 and checkout_problem and not control_passes,
     "WorkflowTests passes a workflow whose local composite action checks out without persist-credentials: false; "
     "the action's text, if read, has that problem, and the same step in the workflow fails the test")
