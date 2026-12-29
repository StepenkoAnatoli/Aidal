"""H17: SECURITY.md's history count ("the same patterns found nothing ... no credential file name was ever
committed") was written before CREDENTIAL_FILES gained six names, and is stated for the head's patterns.

python3 -I ce_h17_history_count_patterns.py <tree root>
Read-only git: finds the commit that last wrote the count's lines, compares the credential rules there with the
head's (CREDENTIAL_FILES, CREDENTIALS, credential_file, file_text), looks for a recorded re-run in the commit
messages since, and re-runs the head's credential_file over every path of every commit this clone holds (the
42 branches and 37 pull request heads on GitHub need the network: not done here). Prints counts only.
"""
import ast
import os
import subprocess
import sys
from pathlib import Path

root = os.path.abspath(sys.argv[1])
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(root, "model"))
import test_security as ts  # noqa: E402


def git(*args):
    return subprocess.run(["git", "-C", root, *args], capture_output=True, check=True).stdout.decode("utf-8", "replace")


try:
    git("rev-parse", "HEAD")
except (OSError, subprocess.CalledProcessError):
    print("PROBE DEFECT: the tree is not a git checkout, so its history cannot be read")
    sys.exit(2)

security = (Path(root) / "SECURITY.md").read_text(encoding="utf-8").split("\n")
row = next((i for i, line in enumerate(security, 1) if "commits reachable from" in line), None)
if row is None:
    print("NOT REPRODUCED: SECURITY.md no longer states a history count")
    sys.exit(0)
same = any("the same" in security[i] for i in range(max(0, row - 3), row))
written = git("blame", "--porcelain", "-L", f"{row},{row}", "--", "SECURITY.md").split()[0]


def rules(rev):
    """The credential rules at rev: the CREDENTIAL_FILES set and the source of the other three."""
    src = git("show", f"{rev}:model/test_security.py")
    tree = ast.parse(src)
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id == "CREDENTIAL_FILES":
                out["files"] = set(ast.literal_eval(node.value))
            elif node.targets[0].id == "CREDENTIALS":
                out["CREDENTIALS"] = ast.get_source_segment(src, node)
        elif isinstance(node, ast.FunctionDef) and node.name in ("credential_file", "file_text", "credentials"):
            out[node.name] = ast.get_source_segment(src, node)
    return out


then, now = rules(written), rules("HEAD")
added = sorted(now["files"] - then["files"])
changed = sorted(k for k in now if k != "files" and now.get(k) != then.get(k))
messages = git("log", "--format=%B", f"{written}..HEAD")
rerun = "ce_h27" in messages or "366 commits" in messages
# the head's credential_file over every path of every commit in this clone (merges against each parent too)
paths = set(filter(None, git("log", "--all", "-m", "--name-only", "--format=", "--diff-filter=ACMR").split("\n")))
commits = len(git("rev-list", "--all").split())
assert paths and "model/test_security.py" in paths  # the history was read
hits = sorted(p for p in paths if ts.credential_file(Path(p)))
new_hits = [p for p in hits if Path(p).name in added]

line = (f"count's lines last written in {written[:7]}; since then CREDENTIAL_FILES gained {len(added)} names "
        f"({' '.join(added)}), other rules changed: {changed or 'none'}; a re-run recorded since: {rerun}; "
        f"SECURITY.md says 'the same patterns': {same}; head's credential_file over {len(paths)} paths of the "
        f"{commits} local commits: {len(hits)} hits ({len(new_hits)} by an added name)")
if added and same and not rerun:
    print("REPRODUCED: " + line)
    sys.exit(1)
print("NOT REPRODUCED: " + line)
sys.exit(0)
