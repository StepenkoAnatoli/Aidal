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

# H25: IGNORED is said to be "the .gitignore folders" but leaves out knowledge/cache/.
folders = set()
for gi in ROOT.rglob(".gitignore"):
    if ".git" in gi.relative_to(ROOT).parts[:-1]:
        continue
    for raw in gi.read_text(encoding="utf-8").splitlines():
        entry = raw.strip()
        if entry and not entry.startswith("#") and entry.endswith("/"):
            folders.add(entry.strip("/").split("/")[-1])
missing = sorted(folders - ts.IGNORED)
tmp = pathlib.Path(tempfile.mkdtemp())
try:  # a tree outside any git checkout: tracked_files falls back to every file outside IGNORED
    (tmp / "knowledge" / "cache").mkdir(parents=True)
    (tmp / "knowledge" / "cache" / "page.json").write_text("{}", encoding="utf-8")
    (tmp / "knowledge" / "build").mkdir()
    (tmp / "knowledge" / "build" / "out.json").write_text("{}", encoding="utf-8")
    listed = [p.relative_to(tmp).as_posix() for p in ts.tracked_files(tmp)]
    in_git = subprocess.run(["git", "-C", str(tmp), "rev-parse"], capture_output=True).returncode == 0
finally:
    shutil.rmtree(tmp)
note(f".gitignore folders not in IGNORED: {missing}; fallback lists: {listed}; scratch tree inside a git checkout: {in_git}")
done(bool(missing) and "knowledge/cache/page.json" in listed and "knowledge/build/out.json" not in listed and not in_git,
     f"IGNORED leaves out {missing}, so the no-git fallback reads knowledge/cache/ while it skips knowledge/build/ "
     "(false failures, not a false pass)")
