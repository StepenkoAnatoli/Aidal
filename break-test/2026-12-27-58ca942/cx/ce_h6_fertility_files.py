"""H6, the fertility files (Aidal #35): does hebrew_fertility.py hash the bytes it parses and trains on?

Made-up files only. open() and io.open() are patched so that a file holds one version when first opened and another
at every later open: a writer that rewrites the file between two reads, whatever the code's order.
(1) load_massive on a made-up MASSIVE folder (the router test's fake_massive), once for each locale's file, the later
version changing one dev utterance (ids, splits and intents unchanged, so the locales stay parallel): are the rows
returned those of the file whose hash was checked? (2) candidates on a made-up corpus (the fertility test's corpus()),
the later version marking every record's text: is the recorded corpus_sha256 that of the corpus the candidates were
trained on? Training is stubbed (it records the lines), so no sentencepiece is needed.
--control: every open sees one version.
Usage: python3 -I ce_h6_fertility_files.py <tree root> [--control]
"""
import hashlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
control = "--control" in sys.argv[2:]
sys.path.insert(0, str(root / "model"))
import hebrew_fertility as hf  # noqa: E402
import test_hebrew_fertility as tf  # noqa: E402  (corpus() and massive() only; no test is run)
import test_hebrew_router_baseline as tr  # noqa: E402  (fake_massive only; no test is run)

real_open = io.open


def versions(path, first, later):
    target, opened = os.path.realpath(path), []

    def fake(file, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True, opener=None):
        if isinstance(file, (str, bytes, os.PathLike)) and os.path.realpath(os.fsdecode(file)) == target:
            data = io.BytesIO(later if opened else first)
            opened.append(mode)
            return data if "b" in mode else io.TextIOWrapper(data, encoding=encoding, errors=errors, newline=newline)
        return real_open(file, mode, buffering, encoding, errors, newline, closefd, opener)
    return fake, opened


found, notes = [], []
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    (tmp / "m").mkdir()
    hashes = tr.fake_massive(tmp / "m")
    for loc in hf.LOCALES:  # (1)
        path = tmp / "m" / "data" / f"{loc}.jsonl"
        first = path.read_bytes()
        rows = [json.loads(line) for line in first.decode("utf-8").splitlines()]
        rows[3]["utt"] = "qq zz"  # a dev row; ids, splits and intents unchanged
        later = first if control else "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode()
        fake, opened = versions(path, first, later)
        with patch.dict(hf.FILES, hashes), patch("builtins.open", fake), patch("io.open", fake):
            got = hf.load_massive(tmp / "m")[loc]
        parsed_later = any(r["utt"] == "qq zz" for r in got)
        notes.append(f"(1) {loc} opened {len(opened)} time(s), rows parsed from the "
                     f"{'later (unchecked)' if parsed_later else 'checked'} version")
        if parsed_later:
            found.append(notes[-1])
    corpus = tf.corpus(tmp / "c.jsonl", 600)  # (2)
    first = corpus.read_bytes()
    later = first if control else "".join(
        json.dumps(dict(r, text="zqzq " + r["text"])) + "\n"
        for r in map(json.loads, first.decode("utf-8").splitlines())).encode()
    trained = []

    def stub(lines, prefix, vocab):
        trained.append(lines)
        return {"model": f"{Path(prefix).name}.model", "vocab_size": vocab, "vocab_sha256": "-",
                "training_text_sha256": "-"}
    fake, opened = versions(corpus, first, later)
    with patch.object(hf, "train", stub), patch.object(hf, "_spm_version", lambda: "stub"), \
            patch("builtins.open", fake), patch("io.open", fake):
        m = hf.candidates(tf.massive(400), corpus, tmp / "out", sizes=(450,), shares=(25,), full=(450,))
    assert trained, "candidates trained nothing"
    used = later if any("zqzq" in line for lines in trained for line in lines) else first
    same = m["corpus_sha256"] == hashlib.sha256(used).hexdigest()
    notes.append(f"(2) corpus opened {len(opened)} time(s); recorded corpus_sha256 "
                 f"{'matches' if same else 'does not match'} the corpus trained on")
    if not same:
        found.append(notes[-1])
if found:
    print("REPRODUCED: " + "; ".join(found))
    sys.exit(1)
print("NOT REPRODUCED: " + "; ".join(notes))
sys.exit(0)
