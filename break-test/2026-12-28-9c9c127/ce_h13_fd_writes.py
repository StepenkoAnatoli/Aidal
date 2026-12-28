"""H13: WindowsTextWrites translates only opens by path, so a _write_records mutant that writes its text through a
file descriptor (newline=None, which Windows translates to CRLF) passes the LF test's assertions.
Usage: <script> <root>"""
import io, json, os, shutil, sys, tempfile
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "model"))
import build_v9_english as b
import test_build_v9_english as t

line = lambda tag, n: " ".join(f"{tag}w{j}" for j in range(n))
records = ([dict(id=f"taskmaster1:self-dialogs:dlg-{i}", source="taskmaster1-v9", group=f"taskmaster1:self-dialogs:dlg-{i}",
                 repeat=1, source_refs=["x"], text=f"Customer: {line(f'd{i}x', 30)}\nAgent: ok\n<|end|>") for i in range(60)]
           + [dict(id=f"gutenberg:1:{i}", source="gutenberg-v9", group="gutenberg:1", repeat=1, source_refs=["x"],
                   text=line(f"b{i}x", 200)) for i in range(40)])
words = lambda r: len(r["text"].split())

def named_temporary_file(path, rows):  # the reviewer's refactor: an atomic write through NamedTemporaryFile
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    os.replace(f.name, path)

def mkstemp_fdopen(path, rows):  # the same atomic write through mkstemp and os.fdopen
    fd, name = tempfile.mkstemp(dir=path.parent)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    os.replace(name, path)

def path_open(path, rows):  # control: newline="\n" dropped from a path open, which the stand-in exists to catch
    with path.with_suffix(".tmp").open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    os.replace(path.with_suffix(".tmp"), path)

def the_test(mutant):
    """The assertions of test_the_sample_files_are_written_with_lf_on_windows_too, with _write_records replaced.
    Returns (assertions pass, opens the stand-in changed, text-mode opens by fd with newline=None it was given)."""
    tmp, real, fd_opens = Path(tempfile.mkdtemp()), b._write_records, []
    try:
        corpus = tmp / "corpus.records.jsonl"
        corpus.write_bytes("".join(json.dumps(r) + "\n" for r in records).encode("utf-8"))
        b._write_records = mutant
        linux = b.write_sample(corpus, tmp / "linux", words, seed=9)
        with t.WindowsTextWrites(tmp) as w:
            stand_in = io.open
            def watch(file, mode="r", *a, **k):
                newline = k.get("newline", a[3] if len(a) > 3 else None)
                if isinstance(file, int) and "b" not in mode and "w" in mode and newline is None:
                    fd_opens.append(file)
                return stand_in(file, mode, *a, **k)
            io.open = watch  # sees what reaches the stand-in, then hands it on
            try:
                windows = b.write_sample(corpus, tmp / "windows", words, seed=9)
            finally:
                io.open = stand_in
        passes = ((w.changed, t.crlf_files(tmp)) == (0, []) and windows["files"] == linux["files"]
                  and (tmp / "windows/arms.json").read_bytes() == (tmp / "linux/arms.json").read_bytes())
        return passes, w.changed, len(fd_opens)
    finally:
        b._write_records = real
        shutil.rmtree(tmp)

got = {f.__name__: the_test(f) for f in (named_temporary_file, mkstemp_fdopen, path_open)}
for name, (passes, changed, fds) in got.items():
    print(f"{name}: the LF test's assertions pass: {passes}; stand-in changed {changed} opens; fd text opens with "
          f"newline=None given to it: {fds}")
if got["path_open"][0]:
    print("PROBE DEFECT: the stand-in did not catch the path mutant"); sys.exit(2)
slipped = [n for n in ("named_temporary_file", "mkstemp_fdopen") if got[n][0] and got[n][2] >= 3]
if slipped:
    print(f"REPRODUCED: {', '.join(slipped)} writes the 3 sample files through a file descriptor in text mode with "
          "newline=None and passes the LF test; the stand-in leaves fd opens untranslated"); sys.exit(1)
print("NOT REPRODUCED"); sys.exit(0)
