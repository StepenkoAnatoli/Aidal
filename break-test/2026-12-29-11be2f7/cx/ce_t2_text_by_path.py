#!/usr/bin/env python3
"""T2 (break test of 11be2f7): hebrew_fertility.train identifies its training text by path after the exclusive
handle is closed, so its hash and its unlink can act on another run's file.

Usage: python3 -I ce_t2_text_by_path.py TREE

Run A trains candidate x. While A is inside SentencePieceTrainer.train (its real training done), the operator
follows run B's refusal message ("remove it if no other run uses the folder") and removes x.input.txt, and run B,
started again in a thread, passes the exclusive create, writes its own text and enters its trainer, where a
barrier holds it until A has returned. Observed: whose text A's record hashes, whether B's text still exists while
B is training, and how B ends. Control: the same two runs without the operator's removal (B is refused, A records
its own text). Made-up text only; temporary directories only."""
import hashlib
import os
import sys
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "model"))
import sentencepiece as spm  # noqa: E402
import hebrew_fertility as hf  # noqa: E402

EN = ["Customer: my order did not arrive and I would like a refund please",
      "Agent: I am sorry to hear that, could you give me the order number",
      "It was a dark and stormy night; the rain fell in torrents, except at occasional intervals."]


def english_lines(n, tag=""):
    return [f"{tag}{EN[i % len(EN)]} number {i} of {n}" for i in range(n)]


def scenario(operator_removes):
    real = spm.SentencePieceTrainer.train
    a_lines, b_lines = english_lines(300), english_lines(280, "other ")
    a_hash = hashlib.sha256(("\n".join(a_lines) + "\n").encode()).hexdigest()
    b_hash = hashlib.sha256(("\n".join(b_lines) + "\n").encode()).hexdigest()
    b_in_trainer, a_done = threading.Event(), threading.Event()
    seen = {"a_trained": 0, "b_entered": 0, "b_text_exists_after_a": None, "b_outcome": None}
    with tempfile.TemporaryDirectory() as tmp:
        prefix = Path(tmp) / "x"
        text = Path(f"{prefix}.input.txt")

        def run_b():
            try:
                hf.train_or_failed(b_lines, prefix, 400)
                seen["b_outcome"] = "returned"
            except SystemExit as e:
                seen["b_outcome"] = "SystemExit: " + ("refused: exists" if "exists" in str(e) else str(e)[:80])
            except BaseException as e:  # noqa: BLE001 (what B's failure is matters here)
                seen["b_outcome"] = f"{type(e).__name__} (not recorded as failed)"
            finally:
                b_in_trainer.set()  # also when B never got that far

        def trainer(*a, **k):
            if threading.current_thread() is threading.main_thread():  # run A
                real(*a, **k)
                seen["a_trained"] += 1
                if operator_removes:
                    Path(k["input"]).unlink()  # the operator, taking it for a killed run's leftover
                b = threading.Thread(target=run_b)
                b.start()
                assert b_in_trainer.wait(60), "run B never reached its trainer or its refusal"
                seen["thread"] = b
                return None
            seen["b_entered"] += 1  # run B: its text is written; it trains once A has returned
            b_in_trainer.set()
            assert a_done.wait(60)
            return real(*a, **k)

        with patch.object(spm.SentencePieceTrainer, "train", trainer):
            rec = hf.train(a_lines, prefix, 400)
            seen["b_text_exists_after_a"] = text.exists()
            a_done.set()
            seen["thread"].join(60)
    return {"a_records_own_text": rec["training_text_sha256"] == a_hash,
            "a_records_b_text": rec["training_text_sha256"] == b_hash, **{k: v for k, v in seen.items() if k != "thread"}}


def main():
    ctl = scenario(operator_removes=False)
    print("control (no removal):", ctl)
    got = scenario(operator_removes=True)
    print("operator removes the text:", got)
    assert ctl["a_trained"] == 1 and got["a_trained"] == 1, "run A's training did not run"
    if not (ctl["a_records_own_text"] and ctl["b_outcome"] == "SystemExit: refused: exists" and ctl["b_entered"] == 0):
        print("PROBE DEFECT: the control does not behave as the code's design says")
        return 2
    if got["b_entered"] != 1:
        print("PROBE DEFECT: run B did not reach its trainer")
        return 2
    if got["a_records_b_text"] and not got["b_text_exists_after_a"]:
        print(f"REPRODUCED: run A recorded run B's text hash as its training_text_sha256 and its finally removed B's "
              f"text while B was in training; B then ended with {got['b_outcome']}")
        return 1
    print(f"NOT REPRODUCED: A records its own text={got['a_records_own_text']}, B's text kept={got['b_text_exists_after_a']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
