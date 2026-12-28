"""CE-H6 (break test of Aidal PR #31 at 4fe9b44): build_v9_english.py wrote its outputs in text mode with no newline
argument, which Python writes as os.linesep, "\\r\\n" on Windows (CPython 3.13's open() documentation; E-01 of
docs/research/2026-12-27-4fe9b44-break-test-external-facts on branch break-test/2026-12-27-4fe9b44). arms.json and the
run file record those files' hashes, so arms sampled on Windows hash to other bytes. This stands in for Windows: a text
file opened for writing under the scratch folder with no newline argument writes "\\n" as "\\r\\n" (io.open and the
builtin open, which pathlib goes through). It stands in for that translation alone.

  python3 -I ce_h6_crlf_writes.py <tree>/model     (from an empty temporary directory; no third-party package)

Runs write_sample and _write_lock as Linux writes them and under the stand-in. Exit 1 and "REPRODUCED" when a file
written under the stand-in holds a carriage return; exit 0 and "NOT REPRODUCED" when none does and the hashes match."""
import io, json, os, shutil, sys, tempfile
from pathlib import Path
from unittest.mock import patch

model = os.path.abspath(sys.argv[1])
T = Path(tempfile.mkdtemp()).resolve()
real = io.open


def windows_open(file, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True, opener=None):
    if (newline is None and "b" not in mode and any(c in mode for c in "wax+") and isinstance(file, (str, os.PathLike))
            and str(Path(file).resolve()).startswith(str(T / "win"))):
        newline = "\r\n"
    return real(file, mode, buffering, encoding, errors, newline, closefd, opener)


try:
    shutil.copytree(model, T / "model", ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
    sys.path.insert(0, str(T / "model"))
    import build_v9_english as b
    import policy_gate
    recs = [dict(id=f"oasst2:{i}", source="oasst2-v9", group=f"oasst2:{i}", repeat=1, source_refs=["x"],
                 text=" ".join(f"o{i}w{j}" for j in range(10))) for i in range(100)]
    recs += [dict(id=f"taskmaster1:{i}", source="taskmaster1-v9", group=f"taskmaster1:{i}", repeat=1, source_refs=["x"],
                  text=" ".join(f"t{i}w{j}" for j in range(20))) for i in range(50)]
    recs += [dict(id=f"gutenberg:{n}:{k}", source="gutenberg-v9", group=f"gutenberg:{n}", repeat=1, source_refs=["x"],
                  text=" ".join(["prose"] * 50)) for n in range(20) for k in range(40)]
    corpus = T / "corpus.records.jsonl"
    corpus.write_bytes("".join(json.dumps(r) + "\n" for r in recs).encode("utf-8"))
    words = lambda r: len(r["text"].split())
    lock = {"datasets": {"oasst2-v9": {"status": "pending"}}}
    out = {}
    for side in ("lin", "win"):
        (T / side).mkdir()
        with patch.object(io, "open", windows_open), patch("builtins.open", windows_open):
            out[side] = b.write_sample(corpus, T / side / "arms", words, seed=9)
            with patch.object(policy_gate, "LOCK_PATH", T / side / "datasets.lock.json"):
                b._write_lock(lock)
    crlf = sorted(str(p.relative_to(T)) for p in (T / "win").rglob("*") if p.is_file() and b"\r" in p.read_bytes())
    same = out["lin"]["files"] == out["win"]["files"]
finally:
    shutil.rmtree(T, True)
print(f"files with CRLF under the stand-in: {crlf}; arm and holdout hashes as on Linux: {same}")
if crlf or not same:
    print("REPRODUCED")
    sys.exit(1)
print("NOT REPRODUCED")
