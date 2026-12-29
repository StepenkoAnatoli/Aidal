#!/usr/bin/env python3
"""T3 (break test of 11be2f7): the refusal message says a leftover training text "holds MASSIVE he-IL train"; for
an en-only-* candidate it holds none.

Usage: python3 -I ce_t3_leftover_message.py TREE

A child process runs hf.candidates on made-up MASSIVE-shaped data and a made-up English corpus, and is killed
(SIGKILL from inside the trainer, a stand-in for the OOM killer) while it trains the en-only control: a real
leftover. The next run of candidates in the folder stops at it. Observed: what the message says and how many
Hebrew-block characters the leftover holds. Control: the same kill while the mix candidate trains (its leftover
holds the he-IL lines). Made-up text only; temporary directories only."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
TREE = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(TREE, "model"))
import hebrew_fertility as hf  # noqa: E402

DATA = r'''
import itertools, json
EN = ["Customer: my order did not arrive and I would like a refund please",
      "Agent: I am sorry to hear that, could you give me the order number",
      "It was a dark and stormy night; the rain fell in torrents, except at occasional intervals."]
HE = ["שלום", "תזכיר", "לי", "מחר", "בבוקר", "לקנות", "חלב", "מה", "מזג", "האוויר", "היום", "תדליק", "את", "האור"]
def english_lines(n):
    return [f"{EN[i % len(EN)]} number {i} of {n}" for i in range(n)]
def hebrew_lines(n):
    w = itertools.cycle(HE)
    return [" ".join(next(w) for _ in range(3 + i % 5)) for i in range(n)]
def massive(n=400):
    he, en = hebrew_lines(n), english_lines(n)
    parts = ["train"] * (n - 20) + ["dev"] * 10 + ["test"] * 10
    return {loc: [dict(id=str(i), partition=p, scenario="alarm", intent="alarm_set", utt=u)
                  for i, (p, u) in enumerate(zip(parts, txt))] for loc, txt in (("he-IL", he), ("en-US", en))}
def corpus(path, n=600):
    with open(path, "w", encoding="utf-8") as f:
        for i, text in enumerate(english_lines(n)):
            f.write(json.dumps({"id": f"x:{i}", "source": "abcd-v9", "text": text + "\n<|end|>"}) + "\n")
    return path
'''

CHILD = DATA + r'''
import os, signal, sys
from unittest.mock import patch
sys.path.insert(0, sys.argv[1])
import sentencepiece as spm
import hebrew_fertility as hf
out, kill_at = sys.argv[2], sys.argv[3]
real = spm.SentencePieceTrainer.train
def trainer(*a, **k):
    if os.path.basename(k["model_prefix"]).startswith(kill_at):
        os.kill(os.getpid(), signal.SIGKILL)  # killed while training this candidate
    return real(*a, **k)
with patch.object(spm.SentencePieceTrainer, "train", trainer):
    hf.candidates(massive(), corpus(os.path.join(out, "c.jsonl")), os.path.join(out, "out"), sizes=(450,),
                  shares=(25,), full=())
'''


def leftover_then_next_run(kill_at):
    d = tempfile.mkdtemp()
    try:
        script = Path(d) / "child.py"
        script.write_text(CHILD, encoding="utf-8")
        p = subprocess.run([sys.executable, "-I", "-B", str(script), os.path.join(TREE, "model"), d, kill_at],
                           capture_output=True, text=True, timeout=300, cwd=d)
        left = sorted(Path(d, "out").glob("*.input.txt"))
        assert p.returncode == -9, f"the child was not killed (rc={p.returncode})"
        assert len(left) == 1 and left[0].name.startswith(kill_at), f"no leftover of {kill_at}: {left}"
        lines = left[0].read_text(encoding="utf-8").splitlines()
        hebrew_chars = hf.hebrew_block(lines)
        ns = {}
        exec(DATA, ns)  # the same made-up inputs, for the next run
        try:
            hf.candidates(ns["massive"](), ns["corpus"](Path(d) / "c2.jsonl"), Path(d) / "out", sizes=(450,),
                          shares=(25,), full=())
            message = None
        except SystemExit as e:
            message = str(e)
        return {"leftover": left[0].name, "lines": len(lines), "hebrew_block_chars": hebrew_chars,
                "stopped": message is not None and "exists" in (message or ""),
                "says_holds_massive_he_train": "it holds MASSIVE he-IL train" in (message or "")}
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main():
    ctl = leftover_then_next_run("mix-he25-v450")
    print("control (killed in the mix candidate):", json.dumps(ctl))
    got = leftover_then_next_run("en-only-he25-v450")
    print("killed in the en-only control:", json.dumps(got))
    if not (ctl["stopped"] and ctl["hebrew_block_chars"] > 0):
        print("PROBE DEFECT: the mix leftover does not stop the next run, or holds no Hebrew")
        return 2
    if got["stopped"] and got["says_holds_massive_he_train"] and got["hebrew_block_chars"] == 0:
        print(f"REPRODUCED: the next run stops at {got['leftover']} with a message saying it holds MASSIVE he-IL "
              f"train, and the file ({got['lines']} lines) holds 0 Hebrew-block characters")
        return 1
    print("NOT REPRODUCED: " + json.dumps(got))
    return 0


if __name__ == "__main__":
    sys.exit(main())
