"""The history count of SECURITY.md threat 6, re-run with the credential rules of a tree (fixprep of the break test of
6a9df8e, H17). python3 -I h17_count.py <tree root> <rev>: over every commit reachable from <rev> in the tree's git,
credential_file over every path of every commit's tree, credentials (as file_text decodes the bytes) over every
blob, and notebook_outputs over every .ipynb blob, all from <tree root>/model/test_security.py. Read-only; prints
counts, and for a hit only its path, line and kind, never the string. Exit 0 when nothing is found, 1 otherwise."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
root, rev = os.path.abspath(sys.argv[1]), sys.argv[2]
sys.path.insert(0, os.path.join(root, "model"))
import test_security as ts  # noqa: E402

assert os.path.samefile(ts.__file__, os.path.join(root, "model", "test_security.py")), ts.__file__


def git(*args, data=None):
    return subprocess.run(["git", "-C", root, *args], input=data, capture_output=True, check=True).stdout


commits = git("rev-list", rev).decode().split()
paths, blobs = set(), {}
for c in commits:
    for entry in git("ls-tree", "-r", "-z", "--full-tree", c).split(b"\0"):
        if not entry:
            continue
        meta, path = entry.split(b"\t", 1)
        mode, kind, sha = meta.split()
        path = path.decode("utf-8", "surrogateescape")
        paths.add(path)
        if kind == b"blob" and mode != b"120000":
            blobs.setdefault(sha.decode(), path)
names = sorted(p for p in paths if ts.credential_file(Path(p)))
found, notebooks, unread = [], 0, []
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / "blob"
    batch = git("cat-file", "--batch", data="".join(f"{s}\n" for s in blobs).encode())
    at = 0
    for sha, path in blobs.items():
        header_end = batch.index(b"\n", at)
        size = int(batch[at:header_end].split()[2])
        data = batch[header_end + 1:header_end + 1 + size]
        at = header_end + 1 + size + 1
        out.write_bytes(data)
        found += ts.credentials(f"{path} ({sha[:7]})", ts.file_text(out))
        if path.endswith(".ipynb"):
            notebooks += 1
            try:
                found += ts.notebook_outputs(f"{path} ({sha[:7]})", data.decode("utf-8"))
            except (ValueError, KeyError):
                unread.append(f"{path} ({sha[:7]})")
print(f"rev {rev}: {len(commits)} commits, {len(paths)} paths, {len(blobs)} blobs ({notebooks} notebook versions); "
      f"credential_file names: {len(names)}; credentials and notebook outputs: {len(found)}; notebooks not read: "
      f"{len(unread)}; CREDENTIAL_FILES: {len(ts.CREDENTIAL_FILES)} names; CREDENTIALS: {', '.join(ts.CREDENTIALS)}")
for line in names + found + unread:
    print("  " + line)
sys.exit(1 if names or found or unread else 0)
