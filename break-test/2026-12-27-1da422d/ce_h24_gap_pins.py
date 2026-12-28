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

# H24: KnownToolGapTests state the wanted rule, not the gap, so a different gap still passes them. Each mutant changes
# what the symbol test_tools calls returns (its execute, parse_and_execute and outcome's default executor); then the
# whole of test_tools.py is run. The control: tools.py's own bytes are pinned in test_benchmark_v1_frozen.py.
import ast, hashlib, io, unittest
sys.path.insert(0, str(ROOT / "model"))
tt = load("test_tools", "model/test_tools.py")
tools = sys.modules["tools"]
orig_execute, orig_parse = tt.execute, tt.parse_and_execute


def keep_first(text):  # two values for one key: the first is kept (SECURITY.md says tools.py keeps the last)
    return orig_execute(json.loads(text.strip(), object_pairs_hook=lambda pairs: dict(reversed(pairs))))


def list_name_runs(call):  # a list tool name runs its first element (SECURITY.md: TypeError)
    if isinstance(call, dict) and isinstance(call.get("tool"), list) and call["tool"]:
        call = {**call, "tool": call["tool"][0]}
    return orig_execute(call)


def exponent_result(call):  # 1e30 returns "1E+30" (SECURITY.md: decimal.InvalidOperation)
    if isinstance(call, dict) and call.get("tool") == "gross_profit" and isinstance(call.get("args"), dict) \
            and call["args"].get("price") == 1e30:
        return {"result": "1E+30"}
    return orig_execute(call)


def run_suite(executor, parser):
    tt.execute, tt.parse_and_execute = executor, parser
    tt.outcome.__defaults__ = (executor,)
    try:
        r = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(unittest.TestLoader().loadTestsFromModule(tt))
        return r.testsRun, len(r.failures) + len(r.errors) + len(r.unexpectedSuccesses), len(r.expectedFailures)
    finally:
        tt.execute, tt.parse_and_execute = orig_execute, orig_parse
        tt.outcome.__defaults__ = (orig_execute,)


dup = '{"tool": "calculate", "args": {"a": 1, "b": 2, "op": "+", "op": "*"}}'
calc = tt.VALID["calculate"]
live = {"keeps the first of two values": (orig_parse(dup), keep_first(dup)),
        "a list tool name runs": (tt.outcome({"tool": ["calculate"], "args": calc}), tt.outcome({"tool": ["calculate"], "args": calc}, list_name_runs)),
        "1e30 gives 1E+30": (tt.outcome({"tool": "gross_profit", "args": {"price": 1e30, "cost": 0}}),
                             tt.outcome({"tool": "gross_profit", "args": {"price": 1e30, "cost": 0}}, exponent_result))}
base = run_suite(orig_execute, orig_parse)
results = {"keeps the first of two values": run_suite(orig_execute, keep_first),
           "a list tool name runs": run_suite(list_name_runs, orig_parse),
           "1e30 gives 1E+30": run_suite(exponent_result, orig_parse)}
note(f"unmutated (tests, failing, expected failures): {base}")
for k in results:
    note(f"{k}: tools.py {live[k][0]} -> mutant {live[k][1]}; suite {results[k]}")
survive = [k for k, r in results.items() if r == base and live[k][0] != live[k][1]]
frozen = ROOT / "model" / "test_benchmark_v1_frozen.py"
pins = {}
for node in ast.walk(ast.parse(frozen.read_text(encoding="utf-8"))):
    if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "V1_FILES" for t in node.targets):
        pins = ast.literal_eval(node.value)
data = (ROOT / "model" / "tools.py").read_bytes()
pinned = pins.get("tools.py") == hashlib.sha256(data).hexdigest()
changed_caught = hashlib.sha256(data + b"\n").hexdigest() != pins.get("tools.py")
note(f"tools.py pinned by hash in test_benchmark_v1_frozen.py: {pinned}; a one-byte change would fail it: {changed_caught}")
reproduced = bool(survive) and not pinned
done(reproduced, f"{len(survive)}/3 changed gaps pass all of test_tools.py ({'; '.join(survive)}), but tools.py's bytes "
     "are pinned by test_benchmark_v1_frozen.py, so a changed gap cannot reach CI green without a new tools version")
