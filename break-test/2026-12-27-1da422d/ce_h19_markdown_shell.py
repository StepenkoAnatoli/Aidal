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

# H19: shell text that CI runs from a Markdown file is outside "all shell text".
import ast
test_file = ROOT / "model" / "test_bench_v2_review.py"
tree = ast.parse(test_file.read_text(encoding="utf-8"))
fn = cls_of = None
for cls in [n for n in tree.body if isinstance(n, ast.ClassDef)]:
    for f in cls.body:
        if isinstance(f, ast.FunctionDef) and f.name == "test_the_commit_command_keeps_grading_keys_and_free_text_replies_out":
            fn, cls_of = f, cls
seg = ast.get_source_segment(test_file.read_text(encoding="utf-8"), fn) if fn else ""
runs_bash = fn is not None and any(isinstance(c, ast.Call) and [getattr(a, "value", None) for a in c.args[:2]] == ["bash", "-c"]
                                   for c in ast.walk(fn))
reads_rescore = '"RESCORE.md"' in seg and 'startswith("git add -f")' in seg
unskipped = fn is not None and not fn.decorator_list and not cls_of.decorator_list
text = (ROOT / "model" / "RESCORE.md").read_text(encoding="utf-8")
line = next(l for l in text.splitlines() if l.strip().startswith("git add -f"))
edited = text.replace(line, line + "; python3 -c 'import torch; torch.load(\"x.pt\")'", 1)
picked = next(l for l in edited.splitlines() if l.strip().startswith("git add -f"))  # the test's own selection
tmp = pathlib.Path(tempfile.mkdtemp())
try:
    (tmp / "model").mkdir()
    (tmp / "model" / "RESCORE.md").write_text(edited, encoding="utf-8")
    (tmp / "model" / "x.sh").write_text(picked + "\n", encoding="utf-8")
    md = len(ts.loading_problems([tmp / "model" / "RESCORE.md"], tmp))
    sh = len(ts.loading_problems([tmp / "model" / "x.sh"], tmp))
finally:
    shutil.rmtree(tmp)
tracked = (ROOT / "model" / "RESCORE.md") in ts.tracked_files(ROOT)
note(f"test runs bash -c: {runs_bash}; reads RESCORE.md's git add -f line: {reads_rescore}; no skip decorator: {unskipped}; "
     f"RESCORE.md tracked: {tracked}; the line it would run holds the load: {'torch.load' in picked}; "
     f"problems with the line in RESCORE.md: {md}; the same line in a .sh file: {sh}")
done(runs_bash and reads_rescore and unskipped and tracked and md == 0 and sh == 1,
     "a torch.load appended to RESCORE.md's git add -f line, which test_bench_v2_review.py runs with bash -c in both "
     "CI jobs, gives no problem; the same line in a .sh file gives 1")
