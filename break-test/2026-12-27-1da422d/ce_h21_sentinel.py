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

# H21: the sentinel "the scan read no loader" is satisfied by test_security.py itself.
test = ts.CheckpointLoadingTests("test_every_torch_load_reads_weights_only")


def passes_with(files):
    saved = ts.tracked_files
    ts.tracked_files = lambda root=ts.ROOT: list(files)  # the symbol the test calls
    try:
        r = test.defaultTestResult()
        test.run(r)
        return r.testsRun == 1 and r.wasSuccessful()
    finally:
        ts.tracked_files = saved


only_self = passes_with([ts.HERE / "test_security.py"])
none = passes_with([])
tools_only = passes_with([ts.HERE / "tools.py"])
note(f"test passes when the scan reads only test_security.py: {only_self}; nothing: {none}; only tools.py: {tools_only}")
done(only_self and not none and not tools_only,
     "the loading test passes when the repository scan returns test_security.py alone, which loads nothing; "
     "an empty scan, or tools.py alone, fails it")
