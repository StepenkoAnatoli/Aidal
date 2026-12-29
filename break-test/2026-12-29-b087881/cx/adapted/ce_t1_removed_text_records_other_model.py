"""T1 (copy fitted to the fixes): a training text removed during the training is taken as "nothing to remove", and
the run records another run's model.

Why a copy, with the verdict unchanged: (1) the fix's stop names the text's path, which is in this probe's temporary
folder, and the result line goes into the fix's commit message: this copy prints that folder as <tmp>. (2) Run B is
called with the candidate's prefix taken from the text's name (kwargs["input"] without ".input.txt"), not from
kwargs["model_prefix"]: the fix of T2 trains each run to a model prefix of its own, which is no candidate, and B would
then not be a run of the same candidate. Before that fix the two are the same prefix, so on b087881 this copy and the
original give the same result.

Usage: python3 -I ce_t1_removed_text_records_other_model.py TREE_ROOT [--control | --unlink-only]

Run A trains on 300 made-up English lines at vocabulary 400. A patched SentencePieceTrainer.train (the symbol
hebrew_fertility.train calls) runs the real trainer and then, on its first call only, unlinks A's input (a person
following the refusal's advice, or a cleanup) and runs run B of the same candidate from start to end:
hf.train(250 other lines, same prefix, 420). B's own trainer call goes through the wrapper's second call, which is
the real trainer only. With --control the wrapper is the real trainer and nothing else (the condition removed).
With --unlink-only (the reviewer's smaller probe) the wrapper unlinks A's input after the real training and runs no B:
REPRODUCED then means A returned a record, with no stop, although its text was removed during the training.

REPRODUCED (exit 1): A's train() returns a record, with no stop, whose vocab_size and vocab_sha256 are B's model's
while its training_text_sha256 is A's text. NOT REPRODUCED (exit 0): A stops, or records its own model.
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
UNLINK_ONLY = "--unlink-only" in sys.argv[2:]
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


def text_sha(lines):
    return hashlib.sha256(("\n".join(lines) + "\n").encode("utf-8")).hexdigest()


def main():
    tmp = Path(tempfile.mkdtemp(prefix="ce_t1_"))
    try:
        a_lines, b_lines = english_lines(300), english_lines(250, "item")
        (tmp / "ref").mkdir()
        own_a = hf.train(a_lines, tmp / "ref" / "a", 400)  # A's own model, trained alone beforehand
        real = spm.SentencePieceTrainer.train
        ev = {"calls": 0, "unlinked": False, "b": None, "b_error": None}

        def wrapper(*a, **k):
            ev["calls"] += 1
            n = ev["calls"]
            real(*a, **k)
            if CONTROL or n != 1:
                return
            os.unlink(k["input"])  # A's text is removed while A's trainer is still "running"
            ev["unlinked"] = True
            if UNLINK_ONLY:
                return
            try:  # run B of the same candidate, start to end, in the same folder
                ev["b"] = hf.train(b_lines, Path(k["input"].removesuffix(".input.txt")), 420)
            except SystemExit as e:
                ev["b_error"] = f"SystemExit: {str(e)[:80]}"

        (tmp / "run").mkdir()
        stopped = None
        with patch.object(spm.SentencePieceTrainer, "train", wrapper):
            try:
                rec = hf.train(a_lines, tmp / "run" / "x", 400)
            except SystemExit as e:
                rec, stopped = None, str(e).replace(str(tmp), "<tmp>")[:120]
            except Exception as e:  # noqa: BLE001 - another error also means no record (11be2f7's code raises here)
                rec, stopped = None, f"{type(e).__name__}: {str(e).replace(str(tmp), '<tmp>')[-60:]}"
        left = sorted(p.name for p in (tmp / "run").iterdir())
        expect_calls = 1 if CONTROL or UNLINK_ONLY else 2
        assert ev["calls"] == expect_calls, f"trainer ran {ev['calls']} times, expected {expect_calls}"
        if not CONTROL:
            assert ev["unlinked"], "the removal of A's text did not run"
        if not CONTROL and not UNLINK_ONLY:
            assert ev["b"] is not None, f"run B did not return a record ({ev['b_error']})"
        info = (f"calls={ev['calls']} unlinked={ev['unlinked']} left={left} "
                f"A_own_vocab={own_a['vocab_sha256'][:12]}/{own_a['vocab_size']}")
        if stopped is not None:
            print(f"NOT REPRODUCED: run A stopped ({stopped!r}); {info}")
            return 0
        b = ev["b"]
        if UNLINK_ONLY:
            print(f"REPRODUCED: run A's text was removed during the training and A returned a record with no stop; "
                  f"{info} recorded_vocab={rec['vocab_sha256'][:12]}/{rec['vocab_size']}")
            return 1
        info += (f" recorded_vocab={rec['vocab_sha256'][:12]}/{rec['vocab_size']}"
                 f" recorded_text_is_A={rec['training_text_sha256'] == text_sha(a_lines)}")
        if b is not None:
            info += f" B_vocab={b['vocab_sha256'][:12]}/{b['vocab_size']}"
        if (b is not None and rec["vocab_sha256"] == b["vocab_sha256"] and rec["vocab_size"] == 420
                and rec["vocab_sha256"] != own_a["vocab_sha256"] and rec["training_text_sha256"] == text_sha(a_lines)):
            print(f"REPRODUCED: run A returned a record (no stop) with run B's model under run A's text hash; {info}")
            return 1
        assert rec["vocab_sha256"] == own_a["vocab_sha256"], "A recorded a model that is neither its own nor B's"
        print(f"NOT REPRODUCED: run A recorded its own model; {info}")
        return 0
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main())
