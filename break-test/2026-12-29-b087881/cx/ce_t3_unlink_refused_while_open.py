"""T3 (Linux stand-in): what train() does when removing its training text fails while the text is still open, as the
reviewer says Windows would (DeleteFileW on a file opened without delete sharing: ERROR_SHARING_VIOLATION, raised by
CPython as PermissionError). This machine is Linux: the Windows rule itself is an external fact this script cannot
observe. It shows the code path only.

Usage: python3 -I ce_t3_unlink_refused_while_open.py TREE_ROOT [--control]

The stand-in replaces pathlib.Path.unlink (the call remove_own, and 11be2f7's train, make) with one that raises
PermissionError(13) if this process holds a descriptor open on the file, and otherwise calls the real unlink. With
--control the stand-in always calls the real unlink (the condition removed). Made-up text only.

Checked, each under the stand-in: (1) hf.train on 300 lines; (2) hf.train_or_failed on a second prefix; (3) the next
run of candidate (1) in the same folder, without the stand-in; (4) hf.candidates on a made-up MASSIVE and corpus,
sizes=(450,), shares=(25,), full=().

REPRODUCED (exit 1): (1) raises PermissionError and leaves the text; (2) re-raises it, not a failed record; (3)
stops at "exists"; (4) stops at its first candidate, leaving its text and no candidates.json. NOT REPRODUCED (exit 0):
every training returns and leaves no text.
"""
import hashlib
import itertools
import json
import os
import pathlib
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
HE_WORDS = ["שלום", "תזכיר", "לי", "מחר", "בבוקר", "לקנות", "חלב", "מה", "מזג", "האוויר", "היום", "בתל", "אביב",
            "תדליק", "את", "האור", "בסלון", "תכבה", "המוזיקה", "תשמיע", "שיר", "של", "אריק", "איינשטיין"]


def english_lines(n):
    return [f"{EN[i % len(EN)]} number {i} of {n}" for i in range(n)]


def hebrew_lines(n):
    words = itertools.cycle(HE_WORDS)
    return [" ".join(next(words) for _ in range(3 + i % 5)) for i in range(n)]


def made_up_massive(n=400):
    he, en = hebrew_lines(n), english_lines(n)
    parts = ["train"] * (n - 20) + ["dev"] * 10 + ["test"] * 10
    return {loc: [dict(id=str(i), partition=p, scenario="alarm", intent="alarm_set", utt=u)
                  for i, (p, u) in enumerate(zip(parts, lines))] for loc, lines in (("he-IL", he), ("en-US", en))}


def made_up_corpus(path, n=600):
    with open(path, "w", encoding="utf-8") as f:
        for i, text in enumerate(english_lines(n)):
            f.write(json.dumps({"id": f"x:{i}", "source": "abcd-v9", "text": text + "\n<|end|>"}) + "\n")
    return path


def held_open(path):
    """Does this process hold a descriptor open on the file at path?"""
    try:
        st = os.stat(path)
    except FileNotFoundError:
        return False
    for fd in os.listdir("/proc/self/fd"):
        try:
            o = os.stat(f"/proc/self/fd/{fd}")
        except OSError:
            continue
        if (o.st_dev, o.st_ino) == (st.st_dev, st.st_ino):
            return True
    return False


def main():
    tmp = Path(tempfile.mkdtemp(prefix="ce_t3_"))
    real_unlink = pathlib.Path.unlink
    ev = {"unlink_calls": 0, "refused": 0, "trainer_calls": 0}
    real_train = spm.SentencePieceTrainer.train

    def unlink(self, missing_ok=False):
        ev["unlink_calls"] += 1
        if not CONTROL and held_open(self):
            ev["refused"] += 1
            raise PermissionError(13, "stand-in for WinError 32: the file is open in this process", str(self))
        return real_unlink(self, missing_ok=missing_ok)

    def trainer(*a, **k):
        ev["trainer_calls"] += 1
        return real_train(*a, **k)

    try:
        lines = english_lines(300)
        own = hashlib.sha256(("\n".join(lines) + "\n").encode("utf-8")).hexdigest()
        (tmp / "one").mkdir()
        out = {}
        with patch.object(pathlib.Path, "unlink", unlink), patch.object(spm.SentencePieceTrainer, "train", trainer):
            try:  # (1)
                hf.train(lines, tmp / "one" / "x", 400)
                out["train"] = "returned"
            except BaseException as e:  # noqa: BLE001 - the type is the observation
                out["train"] = type(e).__name__
            text = tmp / "one" / "x.input.txt"
            out["left"] = text.exists() and hf.sha256(text) == own
            try:  # (2)
                r = hf.train_or_failed(lines, tmp / "one" / "y", 400)
                out["train_or_failed"] = "failed record" if "failed" in r else "record"
            except BaseException as e:  # noqa: BLE001
                out["train_or_failed"] = type(e).__name__
            data, corpus = made_up_massive(), made_up_corpus(tmp / "c.jsonl")
            calls_before = ev["trainer_calls"]
            try:  # (4)
                hf.candidates(data, corpus, tmp / "out", sizes=(450,), shares=(25,), full=())
                out["candidates"] = "returned"
            except BaseException as e:  # noqa: BLE001
                out["candidates"] = type(e).__name__
            out["candidate_trainings"] = ev["trainer_calls"] - calls_before
            out["candidate_texts_left"] = sorted(p.name for p in (tmp / "out").glob("*.input.txt"))
            out["candidates_json"] = (tmp / "out" / "candidates.json").exists()
        try:  # (3), without the stand-in
            hf.train(lines, tmp / "one" / "x", 400)
            out["next_run"] = "returned"
        except SystemExit as e:
            out["next_run"] = "stops at exists" if "exists" in str(e) else "stops"
        assert ev["trainer_calls"] >= 3, f"the trainer ran {ev['trainer_calls']} times"
        assert ev["unlink_calls"] >= 3, f"the removal was reached {ev['unlink_calls']} times"
        info = (f"trainer_calls={ev['trainer_calls']} unlink_calls={ev['unlink_calls']} refused={ev['refused']} "
                + " ".join(f"{k}={v}" for k, v in out.items()))
        if (out["train"] == "PermissionError" and out["left"] and out["train_or_failed"] == "PermissionError"
                and out["next_run"] == "stops at exists" and out["candidates"] == "PermissionError"
                and out["candidate_trainings"] == 1 and out["candidate_texts_left"] == ["mix-he25-v450.input.txt"]
                and not out["candidates_json"]):
            print(f"REPRODUCED: (Linux stand-in for a sharing violation) the error propagates and the text is left; {info}")
            return 1
        if out["train"] == "returned" and not out["left"] and not out["candidate_texts_left"]:
            print(f"NOT REPRODUCED: every training returned and removed its text; {info}")
            return 0
        print(f"NOT REPRODUCED: mixed outcome, read the fields; {info}")
        return 0
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main())
