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

# H27: SECURITY.md threat 6's counts (321 commits, 36 branches, 33 pull request heads, 68 notebook versions) and its
# "found nothing" over them. Read-only git in REPO (argv[2], default the tree): its refs, the commits they reach, and
# test_security's own patterns over every blob those commits hold. Prints counts and object ids only.
REPO = pathlib.Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else ROOT
git = lambda *a: subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, check=True).stdout
refs = git("for-each-ref", "--format=%(refname)").decode().split()
branches = {r.split("/", 3)[3] for r in refs if r.startswith("refs/remotes/origin/") and not r.endswith("/HEAD")}
branches |= {r[len("refs/heads/"):] for r in refs if r.startswith("refs/heads/")}
pulls = [r for r in refs if r.startswith("refs/pull/")]
written = git("log", "-1", "--format=%ct", "abfb583").decode().strip()  # the commit that wrote the counts
commits = git("rev-list", "--all", "--format=%ct").decode().split("\n")
stamps = [int(c) for c in commits if c and not c.startswith("commit ")]
before = sum(s <= int(written) for s in stamps)
blobs, paths, notebooks = set(), set(), set()
for c in git("rev-list", "--all").decode().split():
    for entry in git("ls-tree", "-r", "-z", c).split(b"\0"):
        if not entry:
            continue
        meta, _, path = entry.partition(b"\t")
        kind, oid = meta.split()[1:3]
        if kind != b"blob":
            continue
        p = path.decode("utf-8", "surrogateescape")
        blobs.add(oid.decode())
        paths.add(p)
        if p.endswith(".ipynb"):
            notebooks.add(oid.decode())
proc = subprocess.run(["git", "-C", str(REPO), "cat-file", "--batch"], input="\n".join(sorted(blobs)).encode() + b"\n",
                      capture_output=True, check=True)
out, i, hits, outputs = proc.stdout, 0, [], []
for oid in sorted(blobs):
    header_end = out.index(b"\n", i)
    size = int(out[i:header_end].split()[2])
    data = out[header_end + 1:header_end + 1 + size]
    i = header_end + 1 + size + 1
    hits += [h.split(": ", 1)[1] + " in " + oid[:10] for h in ts.credentials(oid, data.decode("utf-8", "replace"))]
    if oid in notebooks:
        try:
            outputs += [oid[:10]] if ts.notebook_outputs(oid, data.decode("utf-8")) else []
        except (ValueError, KeyError):
            outputs.append(oid[:10] + " (unreadable)")
names = sorted(p for p in paths if ts.credential_file(pathlib.Path(p)))
note(f"repo {REPO.name}: {len(branches)} branches, {len(pulls)} pull request refs, {len(stamps)} commits reachable "
     f"({before} committed by abfb583's time), {len(blobs)} blobs, {len(notebooks)} distinct notebook blobs")
note(f"credential pattern hits: {hits}; notebooks with outputs: {outputs}; credential file names: {names}")
claims_hold = not hits and not outputs and not names
counts_match = (len(stamps), len(branches), len(pulls), len(notebooks)) == (321, 36, 33, 68)
done(not claims_hold, f"over {len(branches)} branches and {len(pulls)} pull request refs here ({len(stamps)} commits, "
     f"{len(notebooks)} notebook blobs) the patterns find {len(hits)} credentials, {len(outputs)} notebooks with outputs, "
     f"{len(names)} credential file names; SECURITY.md's 321/36/33/68 {'match' if counts_match else 'are not these counts'}")
