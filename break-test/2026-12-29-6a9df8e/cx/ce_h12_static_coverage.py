"""H12, static half: which members of PICKLE_FAMILY, DYNAMIC, builtins.getattr and CREDENTIAL_FILES no string in the
test classes names (each string constant, each planted(...) of constants, each f-string's literal parts, and each
"sep".join([...]) of those, so a name built at run time from parts is still seen). A member no test names can be
dropped from its set with every planted test still passing, by inference; the mutation run itself is not made here
(it runs the module's tests). Usage: python3 -I ce_h12_static_coverage.py <tree root>. Exit 1 = some member unnamed."""
import ast
import os
import re
import sys
from pathlib import PurePosixPath

sys.dont_write_bytecode = True
ROOT = os.path.abspath(sys.argv[1])
SRC = os.path.join(ROOT, "model", "test_security.py")
sys.path.insert(0, os.path.join(ROOT, "model"))
import test_security as ts  # noqa: E402

assert os.path.samefile(ts.__file__, SRC), ts.__file__
tree = ast.parse(open(SRC, encoding="utf-8").read())


def ev(node):
    """The string a node builds from constants, or None."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) else "\0" for v in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = ev(node.left), ev(node.right)
        return None if a is None or b is None else a + b
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "planted":
        parts = [ev(a) for a in node.args]
        return None if None in parts else "".join(parts)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "join" \
            and isinstance(node.func.value, ast.Constant) and node.args and isinstance(node.args[0], (ast.List, ast.Tuple)):
        parts = [ev(e) for e in node.args[0].elts]
        return None if None in parts else node.func.value.value.join(parts)
    return None


tests = [c for c in tree.body if isinstance(c, ast.ClassDef) and c.name.endswith("Tests")]
strings = [s for c in tests for n in ast.walk(c) for s in [ev(n)] if s is not None]
set_names = {n.id for c in tests for n in ast.walk(c) if isinstance(n, ast.Name)} & \
    {"PICKLE_FAMILY", "DYNAMIC", "CREDENTIAL_FILES", "MODULES", "LOADERS"}
assert len(tests) >= 3 and len(strings) > 100, (len(tests), len(strings))

code = {m: rf"(?<![\w.]){re.escape(m)}\b" for m in sorted(ts.PICKLE_FAMILY)}
code.update({"__import__": r"(?<![\w.])__import__\s*\(", "builtins.__import__": r"\bbuiltins\s*\.\s*__import__",
             "importlib.import_module": r"\bimportlib\s*\.\s*import_module", "importlib.__import__":
             r"\bimportlib\s*\.\s*__import__", "sys.modules.get": r"\bsys\s*\.\s*modules\s*\.\s*get\b",
             "builtins.getattr": r"\bbuiltins\s*\.\s*getattr\b"})
assert set(code) >= ts.DYNAMIC | ts.PICKLE_FAMILY
named = {m: sum(bool(re.search(p, s)) for s in strings) for m, p in code.items()}
named.update({f: sum(PurePosixPath(s.strip()).name == f for s in strings if s.strip() and "\n" not in s)
              for f in sorted(ts.CREDENTIAL_FILES)})
unnamed = [m for m, n in named.items() if not n]
summary = (f"{len(strings)} strings in {len(tests)} test classes; set objects the tests name: {sorted(set_names)}; "
           f"named by no test: {unnamed}; named: " + ", ".join(f"{m}={n}" for m, n in named.items() if n))
if unnamed:
    print(f"REPRODUCED: {len(unnamed)}/{len(named)} members are named by no planted case (static). {summary}")
    sys.exit(1)
print(f"NOT REPRODUCED: every member is named by a planted case. {summary}")
