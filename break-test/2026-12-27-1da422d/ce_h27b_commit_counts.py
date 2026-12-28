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

# H27b: commit messages afd10f9 ("each planted case failed on abfb583's checks (21 failures and 1 error)") and
# 5d1439f ("each planted case was run against b7a3577's functions: 29 failures"). The new commit's test classes
# are run with the old commit's functions put in their place, two ways: (keep) names the old file lacks stay new;
# (drop) they are removed, so a test that needs one errors. Only the planted tests run, not the repository scans.
import io, types, unittest
git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, check=True).stdout.decode()
SCANS = {"test_every_torch_load_reads_weights_only", "test_no_tracked_file_holds_a_credential", "test_notebooks_keep_no_outputs",
         "test_ci_gives_pull_requests_no_secret_and_no_write_token"}


def module(rev, name):
    mod = types.ModuleType(name)
    mod.__file__ = str(ROOT / "model" / "test_security.py")
    exec(compile(git("show", f"{rev}:model/test_security.py"), mod.__file__, "exec"), mod.__dict__)
    return mod


def run(new_rev, old_rev, mode):
    new, old = module(new_rev, "new"), module(old_rev, "old")
    old_names = {k for k, v in vars(old).items() if not isinstance(v, type) or not issubclass(v, unittest.TestCase)}
    for k, v in list(vars(new).items()):
        if k.startswith("__") or (isinstance(v, type) and issubclass(v, unittest.TestCase)):
            continue
        if k in old_names:
            setattr(new, k, getattr(old, k))
        elif mode == "drop" and callable(v) and not isinstance(v, type) and getattr(v, "__module__", None) == "new":
            delattr(new, k)
    suite = unittest.TestSuite(t for t in unittest.TestLoader().loadTestsFromModule(new) for t in t
                               if t._testMethodName not in SCANS)
    r = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    return len(r.failures), len(r.errors)


res = {}
for new_rev, old_rev, said in (("afd10f9", "abfb583", (21, 1)), ("5d1439f", "b7a3577", (29, 0))):
    for mode in ("keep", "drop"):
        res[(new_rev, mode)] = (run(new_rev, old_rev, mode), said)
for (rev, mode), (got, said) in res.items():
    note(f"{rev} tests on its parent's functions ({mode}): {got[0]} failures, {got[1]} errors; the message says {said[0]}, {said[1]}")
matched = {rev for (rev, mode), (got, said) in res.items() if got == said}
done(len(matched) < 2, f"{len(matched)}/2 commit-message counts reproduced by either reading ({sorted(matched)})")
