"""H12, the mutation half, to queue for after the other suite: for each member that ce_h12_static_coverage.py finds
named by no planted case, a mutant of model/test_security.py with that one member removed from its set. Without
--run it only builds each mutant in a temporary directory and checks that the member, and nothing else, is gone (no
test runs). With --run, in a throwaway clone only, it writes each mutant over <tree root>/model/test_security.py in
turn, runs `python3 -m unittest test_security` in <tree root>/model, and puts the file back byte for byte.
REPRODUCED (exit 1) when at least one mutant passes every test; DRY RUN (exit 0) without --run. Usage:
python3 -I ce_h12_mutation_later.py <tree root> [--run]
Adapted copy (fixprep of the break test of 6a9df8e): MEMBERS also holds pkgutil.resolve_name, which the fix for H11
adds to DYNAMIC (its own test plants it). H14, H21 and H23 add no member to these sets. The original is kept in
../ce_h12_mutation_later.py."""
import ast
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = os.path.abspath(sys.argv[1])
RUN = sys.argv[2:] == ["--run"]
SRC = os.path.join(ROOT, "model", "test_security.py")
ORIGINAL = open(SRC, "rb").read()
TEXT = ORIGINAL.decode("utf-8")
MEMBERS = {"PICKLE_FAMILY": ["_pickle", "cPickle", "cloudpickle", "joblib", "shelve"],
           "DYNAMIC": ["builtins.__import__", "importlib.__import__", "sys.modules.get", "pkgutil.resolve_name"],
           "CREDENTIAL_FILES": [".env", ".git-credentials", ".netrc", "stored_tokens", "token"],
           "getattr names (unsafe_loading)": ["builtins.getattr"]}


def mutant(owner, member):
    """TEXT with the one string constant `member` removed from the set literal `owner` (or, for getattr names, the
    set literal holding "getattr"), with the comma that joined it."""
    tree = ast.parse(TEXT)
    sets = [n.value for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.value, ast.Set)
            and any(isinstance(t, ast.Name) and t.id == owner for t in n.targets)]
    if not sets:
        sets = [n for n in ast.walk(tree) if isinstance(n, ast.Set)
                and {"getattr", member} <= {e.value for e in n.elts if isinstance(e, ast.Constant)}]
    assert len(sets) == 1, (owner, member, len(sets))
    elts = sets[0].elts
    i = next(k for k, e in enumerate(elts) if isinstance(e, ast.Constant) and e.value == member)
    lines = TEXT.split("\n")
    def offset(line, col):  # ast's columns count UTF-8 bytes
        return sum(len(x) + 1 for x in lines[:line - 1]) + len(lines[line - 1].encode()[:col].decode())
    e = elts[i]
    start, end = offset(e.lineno, e.col_offset), offset(e.end_lineno, e.end_col_offset)
    if i + 1 < len(elts):  # remove through the start of the next member
        end = offset(elts[i + 1].lineno, elts[i + 1].col_offset)
        if TEXT[start:end].count("\n"):  # keep a line break and any comment: remove the member and its comma only
            end = start + len(TEXT[start:end].split(",", 1)[0]) + 1
            while TEXT[end] == " ":
                end += 1
    else:  # the last member: remove from the end of the one before
        start = offset(elts[i - 1].end_lineno, elts[i - 1].end_col_offset)
    out = TEXT[:start] + TEXT[end:]
    left = [n for n in ast.walk(ast.parse(out)) if isinstance(n, ast.Constant) and n.value == member]
    before = [n for n in ast.walk(tree) if isinstance(n, ast.Constant) and n.value == member]
    assert len(left) == len(before) - 1, (member, len(before), len(left))
    return out


def check_set(owner, member, text):
    """In a fresh interpreter: the mutant's set lacks member and is otherwise the original's."""
    if owner not in ("PICKLE_FAMILY", "DYNAMIC", "CREDENTIAL_FILES"):
        return True
    with tempfile.TemporaryDirectory() as tmp:
        for name, body in (("orig", TEXT), ("mut", text)):
            os.makedirs(os.path.join(tmp, name))
            open(os.path.join(tmp, name, "test_security.py"), "w", encoding="utf-8").write(body)
        code = ("import sys; sys.dont_write_bytecode = True; import importlib.util as u\n"
                "def load(p):\n s = u.spec_from_file_location('m', p); m = u.module_from_spec(s)\n"
                " s.loader.exec_module(m); return m\n"
                f"a = load({os.path.join(tmp, 'orig', 'test_security.py')!r}).{owner}\n"
                f"b = load({os.path.join(tmp, 'mut', 'test_security.py')!r}).{owner}\n"
                f"print(a - b == {{{member!r}}} and b < a)")
        out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=60)
        return out.stdout.strip() == "True"


built, passed, failed = [], [], []
try:
    for owner, members in MEMBERS.items():
        for member in members:
            text = mutant(owner, member)
            if not check_set(owner, member, text):
                print(f"PROBE INVALID: the mutant for {member} does not remove exactly that member")
                sys.exit(2)
            built.append(member)
            if RUN:
                open(SRC, "w", encoding="utf-8", newline="").write(text)
                env = {**os.environ, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}
                r = subprocess.run([sys.executable, "-m", "unittest", "test_security"], cwd=os.path.join(ROOT, "model"),
                                   env=env, capture_output=True, text=True, timeout=1800)
                (passed if r.returncode == 0 else failed).append(member)
finally:
    if RUN:
        open(SRC, "wb").write(ORIGINAL)
assert open(SRC, "rb").read() == ORIGINAL
if not RUN:
    print(f"DRY RUN: no test ran; {len(built)} mutants built, each removing exactly its member: {built}")
    sys.exit(0)
if passed:
    print(f"REPRODUCED: {len(passed)}/{len(built)} mutants pass every test of test_security: {passed}; fail: {failed}")
    sys.exit(1)
print(f"NOT REPRODUCED: every mutant fails a test: {failed}")
