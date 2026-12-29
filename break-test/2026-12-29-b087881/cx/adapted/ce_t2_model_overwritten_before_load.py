"""T2 (copy fitted to the fix): a run whose text was removed earlier can overwrite the model between this run's
training and its load.

Usage: python3 -I ce_t2_model_overwritten_before_load.py TREE_ROOT [--control]

Why a copy: the original writes B's model at the model_prefix the trainer was given, plus ".model". At b087881 that
is the candidate's name, <prefix>.model, the one path every run of the candidate writes. The fix trains each run to a
prefix of its own (<prefix>.run-<random hex>), which no other run knows, so the original would then overwrite run A's
private file, which no other run does, and reproduce whatever the fix does. This copy writes B's model at the
candidate's name, <prefix>.model, taken from the prefix A's train() is called with; at b087881 that is the same path
as the original's, so there both give the same result.

Beforehand, run B's model is made by hf.train(250 other made-up lines, another folder, 420) and its bytes kept.
Run A then trains on 300 made-up lines at vocabulary 400 through a patched SentencePieceTrainer.train (the symbol
hebrew_fertility.train calls) that runs the real trainer and then writes B's model bytes to <prefix>.model: B, whose
own text was removed earlier so that A's exclusive open succeeded, finishing its training now, after A's trainer and
before A's load. A's own text stays at the path, so remove_own removes it. With --control the wrapper is the real
trainer only (the condition removed).

REPRODUCED (exit 1): A returns a record, with no stop, whose vocab_size and vocab_sha256 are B's while its
training_text_sha256 is A's text. NOT REPRODUCED (exit 0): A stops, or records its own model.
"""
import hashlib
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


def text_sha(lines):
    return hashlib.sha256(("\n".join(lines) + "\n").encode("utf-8")).hexdigest()


def main():
    tmp = Path(tempfile.mkdtemp(prefix="ce_t2_"))
    try:
        a_lines = english_lines(300)
        for d in ("ref", "other", "run"):
            (tmp / d).mkdir()
        own_a = hf.train(a_lines, tmp / "ref" / "a", 400)  # A's own model, trained alone
        b = hf.train(english_lines(250, "item"), tmp / "other" / "o", 420)  # B's model, made beforehand
        b_bytes = (tmp / "other" / "o.model").read_bytes()
        real = spm.SentencePieceTrainer.train
        ev = {"calls": 0, "overwritten": False, "a_text_at_path": None}

        def wrapper(*a, **k):
            ev["calls"] += 1
            real(*a, **k)
            ev["a_text_at_path"] = Path(k["input"]).exists()
            if CONTROL:
                return
            assert Path(f"{k['model_prefix']}.model").exists(), "A's trainer wrote no model"
            model = tmp / "run" / "x.model"  # the candidate's name, which every run of it writes (not A's own prefix)
            model.write_bytes(b_bytes)  # B's trainer finishing now, at the shared model path
            ev["overwritten"] = model.read_bytes() == b_bytes

        stopped = None
        with patch.object(spm.SentencePieceTrainer, "train", wrapper):
            try:
                rec = hf.train(a_lines, tmp / "run" / "x", 400)
            except SystemExit as e:
                rec, stopped = None, str(e)[:120]
            except Exception as e:  # noqa: BLE001 - another error also means no record (11be2f7's code raises here)
                rec, stopped = None, f"{type(e).__name__}: {str(e)[-60:]}"
        left = sorted(p.name for p in (tmp / "run").iterdir())
        assert ev["calls"] == 1, f"trainer ran {ev['calls']} times"
        assert ev["a_text_at_path"], "A's text was not at the path after the training"
        if not CONTROL:
            assert ev["overwritten"], "B's model was not written at the path"
        info = (f"calls={ev['calls']} overwritten={ev['overwritten']} left={left} "
                f"A_own_vocab={own_a['vocab_sha256'][:12]}/{own_a['vocab_size']} "
                f"B_vocab={b['vocab_sha256'][:12]}/{b['vocab_size']}")
        if stopped is not None:
            print(f"NOT REPRODUCED: run A stopped ({stopped!r}); {info}")
            return 0
        info += (f" recorded_vocab={rec['vocab_sha256'][:12]}/{rec['vocab_size']}"
                 f" recorded_text_is_A={rec['training_text_sha256'] == text_sha(a_lines)}")
        if (rec["vocab_sha256"] == b["vocab_sha256"] and rec["vocab_size"] == 420
                and rec["training_text_sha256"] == text_sha(a_lines)):
            print(f"REPRODUCED: run A returned a record (no stop) with run B's model under run A's text hash; {info}")
            return 1
        assert rec["vocab_sha256"] == own_a["vocab_sha256"], "A recorded a model that is neither its own nor B's"
        print(f"NOT REPRODUCED: run A recorded its own model; {info}")
        return 0
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main())
