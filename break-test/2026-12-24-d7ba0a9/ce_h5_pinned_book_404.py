"""H5: a pinned Gutenberg book whose copy is missing on disk, and which the mirror now answers 404 for, is dropped
from the lock as "not on the mirror" and replaced by another book, with no refusal. Exit 1: reproduced (the lock's
book set changed and pin returned); exit 0: pin refused and the lock is byte-identical."""
import json, os, subprocess, sys, tempfile, urllib.error, pathlib; from unittest import mock
sys.path.insert(0, sys.argv[1]); import build_v9_english as b, policy_gate
BOOK = "*** START OF THE PROJECT GUTENBERG EBOOK X ***\n" + "word " * 300 + "\n*** END OF THE PROJECT GUTENBERG EBOOK X ***\n"
tmp = pathlib.Path(tempfile.mkdtemp(dir=os.environ.get("TMPDIR")))
clone = tmp / "abcd"; (clone / "data").mkdir(parents=True); (clone / "data" / b.ABCD_FILE).write_bytes(b"abcd")
env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull}
subprocess.run(["git", "init", "-q", str(clone)], check=True, env=env); subprocess.run(["git", "-C", str(clone), "add", "-A"], check=True, env=env)
subprocess.run(["git", "-C", str(clone), "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "t"], check=True, env=env)
catalog = "Text#,Type,Issued,Title,Language,Authors,Subjects,LoCC,Bookshelves\n" + "".join(
    f"{n},Text,2000-01-01,T{n},en,\"Austen, Jane, 1775-1817\",,,\n" for n in (1, 2, 3, 4))
pd = ("<dcterms:rights>Public domain in the USA.</dcterms:rights><dcterms:creator><pgterms:agent rdf:about=\"a\">"
      "<pgterms:deathdate>1817</pgterms:deathdate></pgterms:agent></dcterms:creator>")
def get(url, dest=None):
    if "/api/datasets/" in url: data = json.dumps({"sha": "rev1"}).encode()
    elif url.endswith(b.OASST2_FILE): data = b"oasst"
    elif url == b.CATALOG: data = catalog.encode()
    elif url.endswith(".rdf"): data = pd.encode()
    elif url.endswith("pg2.txt"): raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
    else: data = BOOK.encode()
    if dest: pathlib.Path(dest).parent.mkdir(parents=True, exist_ok=True); pathlib.Path(dest).write_bytes(data)
    return data
raw = tmp / "raw"; (raw / "gutenberg").mkdir(parents=True)
for n in (2, 3): (raw / f"gutenberg/{n}.txt").write_text(BOOK, encoding="utf-8"); (raw / f"gutenberg/{n}.rdf").write_text(pd, encoding="utf-8")
(raw / "pg_catalog.csv").write_text(catalog, encoding="utf-8")
lock = tmp / "datasets.lock.json"; sha = policy_gate.sha256_file
oasst = raw / b.OASST2_FILE if hasattr(b, "OASST2_FILE") else None
datasets = {s: {"status": "pending", "files": {}} for s in b.SOURCES}
datasets["gutenberg-v9"].update(files={"2.txt": sha(raw / "gutenberg/2.txt"), "3.txt": sha(raw / "gutenberg/3.txt")},
                                metadata={"pg_catalog.csv": sha(raw / "pg_catalog.csv"), "2.rdf": sha(raw / "gutenberg/2.rdf"),
                                          "3.rdf": sha(raw / "gutenberg/3.rdf")})
lock.write_text(json.dumps({"datasets": datasets}))
with mock.patch.object(policy_gate, "LOCK_PATH", lock), mock.patch.object(b, "_get", get), \
        mock.patch.object(b.time, "sleep", lambda s: None), mock.patch.object(b.random, "Random") as rnd:
    rnd.return_value.shuffle = lambda order: order.sort(key=int)
    b.pin(raw, clone, books=2, seed=9)  # a first pin: the lock now as pin writes it
    before = lock.read_bytes(); files0 = sorted(json.loads(before)["datasets"]["gutenberg-v9"]["files"])
    (raw / "gutenberg/2.txt").unlink()  # a copy deleted; the mirror now answers 404 for it
    try:
        b.pin(raw, clone, books=2, seed=9); refused = None
    except SystemExit as e:
        refused = str(e)
after = lock.read_bytes(); files1 = sorted(json.loads(after)["datasets"]["gutenberg-v9"]["files"])
print("pinned:", files0, "| after the deleted copy and a 404:", files1, "| refused:", refused, "| lock unchanged:", before == after)
bad = refused is None and files0 != files1
print("REPRODUCED" if bad else "NOT REPRODUCED"); sys.exit(1 if bad else 0)
