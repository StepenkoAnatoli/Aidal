"""H15: require_private judges "inside this repository" by path (ROOT in path.parents, a parent holding .git). A bind
mount of the repository's model folder at another path is not mapped back by resolve(), so a private file is accepted
there and lands inside the repository. Runs in a user and mount namespace (unshare -rm) on a scratch copy of the tree's
benchmark_fingerprints.py, in a scratch checkout (a folder with .git): nothing outside the scratch folder is mounted
or written. Usage: python3 -I ce_h15_bind_mount_path.py <tree root>"""
import json, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
from pathlib import Path
tree = Path(sys.argv[1]).resolve()

CHILD = r'''
import json, os, subprocess, sys
sys.dont_write_bytecode = True
from pathlib import Path
repo, mnt = Path(sys.argv[1]), Path(sys.argv[2])
subprocess.run(["mount", "--bind", str(repo / "model"), str(mnt)], check=True)
sys.path.insert(0, str(repo / "model"))
import benchmark_fingerprints as bf
out = {"root": str(bf.ROOT) == str(repo)}
try:
    bf.require_private(repo / "model" / "queue.json", "the queue", must_exist=False)
    out["direct"] = "accepted"
except SystemExit:
    out["direct"] = "refused"
try:
    p = bf.require_private(mnt / "queue.json", "the queue", must_exist=False)
    p.write_text("{}\n", encoding="utf-8")
    out["via_mount"] = "accepted"
except SystemExit:
    out["via_mount"] = "refused"
out["landed_in_repo"] = (repo / "model" / "queue.json").exists()
print(json.dumps(out))
'''

tmp = Path(tempfile.mkdtemp(prefix="cx-h15-"))
try:
    repo = tmp / "repo"
    (repo / ".git").mkdir(parents=True)
    (repo / "model").mkdir()
    shutil.copy(tree / "model" / "benchmark_fingerprints.py", repo / "model")
    mnt = tmp / "elsewhere" / "mnt"
    mnt.mkdir(parents=True)
    got = subprocess.run(["unshare", "-rm", sys.executable, "-I", "-c", CHILD, str(repo), str(mnt)],
                         capture_output=True, text=True, timeout=60)
    if got.returncode != 0:
        print(got.stderr[-500:])
        print("UNVERIFIED: the user and mount namespace (or the bind mount) was refused here")
        sys.exit(2)
    r = json.loads(got.stdout.strip().splitlines()[-1])
    after = (repo / "model" / "queue.json").exists()
    print(f"inside the namespace: {r}; after it ended, the file is in the scratch repository's model folder: {after}")
    assert r["root"] and r["direct"] == "refused", "control: the direct path was not refused"
    if r["via_mount"] == "accepted" and r["landed_in_repo"]:
        print("REPRODUCED: through a bind mount of the repository's model folder, require_private accepts the path and "
              "the file is written inside the repository")
        sys.exit(1)
    print("NOT REPRODUCED: the path through the bind mount was refused")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
