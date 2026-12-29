"""T4 (copy fitted to the fix): training_text_sha256 names the bytes written, not the bytes trained on; an in-place
rewrite of the text after the flush and before SentencePiece reads it is recorded without a stop.

Why a copy, with the verdict unchanged: the fix's stop names the text's path, which is in this probe's temporary
folder, and the result line goes into the fix's commit message: this copy prints that folder as <tmp>. On b087881 it
gives the same result as the original.

Usage: python3 -I ce_t4_rewrite_before_trainer_reads.py TREE_ROOT [--control]

Run A writes 300 made-up lines. A patched SentencePieceTrainer.train (the symbol hebrew_fertility.train calls) first
rewrites kwargs["input"] in place with 250 other made-up lines (write_text: O_TRUNC on the existing name, so the inode
is kept), then calls the real trainer. With --control the wrapper rewrites the file with the bytes A wrote (the
content unchanged: the condition removed) and then calls the real trainer.

REPRODUCED (exit 1): no stop, the text is removed, training_text_sha256 is the hash of the 300 lines written, and
vocab_sha256 is that of a tokenizer trained on the 250 lines (not on the 300). NOT REPRODUCED (exit 0): the run stops,
or its record's model is the one trained on the 300 lines.
"""
import hashlib
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True  # leave no __pycache__ in the tree under test
ROOT = Path(sys.argv[1]).resolve()
CONTROL = "--control" in sys.argv[2:]
sys.path.insert(0, str(ROOT / "model"))
from unittest.mock import patch  # noqa: E402

import sentencepiece as spm  # noqa: E402
import hebrew_fertility as hf  # noqa: E402

EN = ["Customer: my order did not arrive and I would like a refund please",
      "Agent: I am sorry to hear that, could you give me the order number",
      "User: how do I keep bread fresh for longer\nAidal: keep it in a cloth bag",
      "It was a dark and stormy night; the rain fell in torrents, except at occasional intervals."]


def english_lines(n, tag="number"):
    return [f"{EN[i % len(EN)]} {tag} {i} of {n}" for i in range(n)]


def joined(lines):
    return "\n".join(lines) + "\n"


def main():
    tmp = Path(tempfile.mkdtemp(prefix="ce_t4_"))
    try:
        written, other = english_lines(300), english_lines(250, "item")
        for d in ("ref300", "ref250", "run"):
            (tmp / d).mkdir()
        on_written = hf.train(written, tmp / "ref300" / "z", 400)  # what training on the written bytes gives
        on_other = hf.train(other, tmp / "ref250" / "y", 400)  # what training on the rewritten bytes gives
        assert on_written["vocab_sha256"] != on_other["vocab_sha256"], "the two texts give the same tokenizer"
        real = spm.SentencePieceTrainer.train
        ev = {"calls": 0, "same_inode": None, "read_back_is_other": None}

        def wrapper(*a, **k):
            ev["calls"] += 1
            path = Path(k["input"])
            before = os.stat(path)
            path.write_text(joined(written if CONTROL else other), encoding="utf-8")  # in place, before the read
            after = os.stat(path)
            ev["same_inode"] = (before.st_dev, before.st_ino) == (after.st_dev, after.st_ino)
            ev["read_back_is_other"] = path.read_text(encoding="utf-8") == joined(other)
            return real(*a, **k)

        stopped = None
        with patch.object(spm.SentencePieceTrainer, "train", wrapper):
            try:
                rec = hf.train(written, tmp / "run" / "x", 400)
            except SystemExit as e:
                rec, stopped = None, str(e).replace(str(tmp), "<tmp>")[:120]
        left = sorted(p.name for p in (tmp / "run").iterdir())
        assert ev["calls"] == 1, f"trainer ran {ev['calls']} times"
        assert ev["same_inode"], "the rewrite did not keep the inode"
        assert ev["read_back_is_other"] == (not CONTROL), "the rewrite did not land"
        info = (f"calls={ev['calls']} same_inode={ev['same_inode']} text_removed={'x.input.txt' not in left} "
                f"on_300={on_written['vocab_sha256'][:12]} on_250={on_other['vocab_sha256'][:12]}")
        if stopped is not None:
            print(f"NOT REPRODUCED: the run stopped ({stopped!r}); {info}")
            return 0
        sha_written = hashlib.sha256(joined(written).encode("utf-8")).hexdigest()
        info += (f" recorded_vocab={rec['vocab_sha256'][:12]}"
                 f" recorded_text_is_written={rec['training_text_sha256'] == sha_written}")
        if (rec["vocab_sha256"] == on_other["vocab_sha256"] and rec["training_text_sha256"] == sha_written
                and "x.input.txt" not in left):
            print(f"REPRODUCED: the record pairs the written text's hash with a model trained on other bytes; {info}")
            return 1
        sha_other = hashlib.sha256(joined(other).encode("utf-8")).hexdigest()
        if rec["vocab_sha256"] == on_other["vocab_sha256"] and rec["training_text_sha256"] == sha_other:
            print(f"NOT REPRODUCED: the record's text hash is of the bytes trained on (11be2f7's hash-by-path); {info}")
            return 0
        assert rec["vocab_sha256"] == on_written["vocab_sha256"], "the model is neither text's"
        print(f"NOT REPRODUCED: the recorded model is the one trained on the written text; {info}")
        return 0
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main())
