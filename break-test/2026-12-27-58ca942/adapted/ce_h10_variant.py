"""H10 (Aidal #35): a candidate whose training fails leaves its training text (English plus he-IL train) in --out.

Toy data (the test module's made-up helpers). (1) A vocabulary too large for the text: hf.candidates records
`failed` and goes on; is {name}.input.txt left behind, holding the made-up he-IL train lines? Do `measure` (hf.main,
hf.load_massive patched) and `table` still run on that folder? (2) Any other RuntimeError from the trainer
(SentencePieceTrainer.train patched to raise one) is recorded as `failed` too. (3) A failing full-corpus candidate
raises and leaves no candidates.json. --control: a vocabulary the text supports.
Usage: python3 -I ce_h10_failed_training.py <tree root> [--control]   (needs sentencepiece)
"""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
control = "--control" in sys.argv[2:]
sys.path.insert(0, str(root / "model"))
import sentencepiece as spm  # noqa: E402
import hebrew_fertility as hf  # noqa: E402
import test_hebrew_fertility as t  # noqa: E402  (made-up helpers only; no test is run)

size = 450 if control else 5000
notes = []
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    data, corpus = t.massive(400), t.corpus(tmp / "c.jsonl", 600)
    he_train = set(hf.utterances(data["he-IL"], "train"))
    out = tmp / "out"
    m = hf.candidates(data, corpus, out, sizes=(size,), shares=(25,), full=())
    failed = {n: r["failed"][:60] for n, r in m["tokenizers"].items() if "failed" in r}
    left = sorted(p.name for p in out.glob("*.input.txt"))
    he_lines_left = 0
    for name in left:
        he_lines_left += sum(line in he_train for line in (out / name).read_text(encoding="utf-8").splitlines())
    buf = io.StringIO()
    with patch.object(hf, "load_massive", lambda r, check=True: data), patch.object(sys, "argv", [
            "hebrew_fertility.py", "measure", "--massive", "unused", "--candidates", str(out)]), \
            contextlib.redirect_stdout(buf):
        hf.main()
    (tmp / "f.json").write_text(buf.getvalue(), encoding="utf-8")
    tbuf = io.StringIO()
    with patch.object(sys, "argv", ["hebrew_fertility.py", "table", str(tmp / "f.json")]), contextlib.redirect_stdout(tbuf):
        hf.main()
    notes.append(f"measure and table ran ({len(tbuf.getvalue().splitlines())} table lines)")
    # (2) another RuntimeError from the trainer
    out2 = tmp / "out2"

    def boom(*a, **k):
        raise RuntimeError("Internal: could not write the model file (made-up error)")
    try:
        with patch.object(spm.SentencePieceTrainer, "train", boom):
            m2 = hf.candidates(data, corpus, out2, sizes=(450,), shares=(25,), full=())
        other = sum("failed" in r for r in m2["tokenizers"].values())
        notes.append(f"a made-up trainer RuntimeError recorded as failed for {other} of {len(m2['tokenizers'])}")
    except RuntimeError:
        notes.append(f"a made-up trainer RuntimeError was raised, input left: {len(list(out2.glob('*.input.txt')))}")
    # (3) a failing full-corpus candidate
    out3 = tmp / "out3"
    try:
        hf.candidates(data, corpus, out3, sizes=(), shares=(), full=(size,))
        notes.append("full candidate trained")
    except RuntimeError:
        notes.append(f"full candidate raised RuntimeError, candidates.json written: {(out3 / 'candidates.json').exists()}, "
                     f"input left: {len(list(out3.glob('*.input.txt')))}")
desc = (f"vocab {size}: failed {sorted(failed)}; training text left in --out: {left} holding {he_lines_left} made-up "
        f"he-IL train lines; " + "; ".join(notes))
if left:
    print("REPRODUCED: " + desc)
    sys.exit(1)
print("NOT REPRODUCED: " + desc)
sys.exit(0)
