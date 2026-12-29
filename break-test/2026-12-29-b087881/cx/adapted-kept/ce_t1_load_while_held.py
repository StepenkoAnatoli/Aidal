#!/usr/bin/env python3
"""T1 (break test of 11be2f7): the R4 regression test does not pin the second half of the R4 fix, the model
loaded while the training text is held (hebrew_fertility.train).

Usage: python3 -I ce_t1_load_while_held.py TREE

For the tree as given and for a scratch copy with the load moved back after the `finally` (the order at 204506d),
it runs (a) a probe: a second run's model lands at {prefix}.model as soon as the first run's text is unlinked, and
the probe looks at whose vocabulary the first run records; (b) the repository's own R4 test
(test_a_second_run_of_the_same_candidate_in_the_folder_is_stopped) and the other tests of test_hebrew_fertility.py
that reach hf.train, in a child process each. REPRODUCED: the regression breaks the guarantee in the probe, and the
R4 test (and every other test run) still passes on it. Made-up text only; temporary directories only.

Adapted for the tree the fix of T2 (break test of 11be2f7) leaves: train() hashes the bytes it wrote before the
training and removes the text through remove_own, so the lines this probe moves are no longer the original's HELD
text (the original stops at its assertion that the text is there). HELD and AFTER below are the same regression,
the model load moved after the finally, on that code; the probe and the tests run are the original's.

Adapted again for the tree the fix of T2 (break test of b087881, 3ae8eb8) leaves: train() trains, loads and hashes
the model under a prefix of its own and moves it to {prefix}.model inside the try, so the lines above are no longer
there either (this copy's parent stops at its assertion that they are). HELD and AFTER below are the same regression
on that code: the load and the record taken from {prefix}.model after the finally, as at 204506d."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

HELD = '''        sp = spm.SentencePieceProcessor(model_file=f"{own}.model")  # this run's own model, whatever another run of
        # this candidate writes at the candidate's name meanwhile (break test of b087881, T2)
        rec = {"model": f"{Path(prefix).name}.model", "vocab_size": sp.get_piece_size(),
               "vocab_sha256": vocab_sha256(sp), "training_text_sha256": digest}
'''
HELD_END = '''            remove_own(text, os.fstat(f.fileno()), failure)
    return rec
'''
AFTER_END = '''            remove_own(text, os.fstat(f.fileno()), failure)
    sp = spm.SentencePieceProcessor(model_file=f"{prefix}.model")
    rec = {"model": f"{Path(prefix).name}.model", "vocab_size": sp.get_piece_size(),
           "vocab_sha256": vocab_sha256(sp), "training_text_sha256": digest}
    return rec
'''

PROBE = r'''
import json, sys, tempfile
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import sentencepiece as spm
import hebrew_fertility as hf
EN = ["Customer: my order did not arrive and I would like a refund please",
      "Agent: I am sorry to hear that, could you give me the order number",
      "It was a dark and stormy night; the rain fell in torrents, except at occasional intervals."]
def english_lines(n):
    return [f"{EN[i % len(EN)]} number {i} of {n}" for i in range(n)]
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    hf.train(english_lines(250), tmp / "other", 420)  # another run's model, made beforehand
    other_bytes = (tmp / "other.model").read_bytes()
    other_hash = hf.vocab_sha256(spm.SentencePieceProcessor(model_file=str(tmp / "other.model")))
    real_train, real_unlink, mine, swapped = spm.SentencePieceTrainer.train, hf.Path.unlink, [], []
    def trainer(*a, **k):
        real_train(*a, **k)
        mine.append(hf.vocab_sha256(spm.SentencePieceProcessor(model_file=f"{k['model_prefix']}.model")))
    def unlink(self, *a, **k):
        real_unlink(self, *a, **k)
        if self.name == "x.input.txt":  # the text is gone: a second run can pass the exclusive create, train,
            (self.parent / "x.model").write_bytes(other_bytes)  # and write its model at the same path
            swapped.append(str(self))
    with patch.object(spm.SentencePieceTrainer, "train", trainer), patch.object(hf.Path, "unlink", unlink):
        rec = hf.train(english_lines(300), tmp / "x", 400)
print(json.dumps({"trained": len(mine), "swapped": len(swapped), "other_differs": other_hash != mine[0],
                  "records_own": rec["vocab_sha256"] == mine[0], "records_other": rec["vocab_sha256"] == other_hash}))
'''

TESTS = r'''
import json, sys, unittest
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
names = sys.argv[2:]
suite = unittest.defaultTestLoader.loadTestsFromNames(names)
res = unittest.TestResult()
suite.run(res)
print(json.dumps({"run": res.testsRun, "failures": [t.id() for t, _ in res.failures],
                  "errors": [t.id() for t, _ in res.errors], "skipped": [t.id() for t, _ in res.skipped]}))
'''

R4 = "test_hebrew_fertility.HebrewFertilityTests.test_a_second_run_of_the_same_candidate_in_the_folder_is_stopped"
# every other test of the file that reaches hf.train with the real trainer (read from the file: grep hf.train,
# hf.candidates); the patched-trainer ones cannot see the order either way
OTHERS = ["test_hebrew_fertility.HebrewFertilityTests." + n for n in (
    "test_same_recipe_as_the_v9_counting_tokenizer", "test_counts_words_tokens_and_bytes",
    "test_candidates_mix_and_control_share_one_english_sample", "test_measure_publishes_the_file_it_measured",
    "test_a_failed_training_leaves_no_training_text")]


def child(code, *args):
    with tempfile.TemporaryDirectory() as d:
        script = os.path.join(d, "driver.py")
        with open(script, "w", encoding="utf-8") as f:
            f.write(code)
        p = subprocess.run([sys.executable, "-I", "-B", script, *args], capture_output=True, text=True, timeout=600,
                           cwd=d)
    if p.returncode != 0:
        raise SystemExit(f"PROBE DEFECT: child failed rc={p.returncode}: {p.stderr.strip().splitlines()[-1:]}")
    return json.loads(p.stdout.strip().splitlines()[-1])


def main():
    tree = os.path.abspath(sys.argv[1])
    work = tempfile.mkdtemp()
    try:
        out = {}
        for variant in ("as-committed", "load-after-finally"):
            model = os.path.join(work, variant, "model")
            shutil.copytree(os.path.join(tree, "model"), model)
            path = os.path.join(model, "hebrew_fertility.py")
            src = open(path, encoding="utf-8").read()
            assert src.count(HELD) == 1 and src.count(HELD_END) == 1, "the train() text this probe edits is not in the tree"
            if variant == "load-after-finally":
                with open(path, "w", encoding="utf-8") as f:
                    f.write(src.replace(HELD, "").replace(HELD_END, AFTER_END))
            out[variant] = {"probe": child(PROBE, model), "r4": child(TESTS, model, R4),
                            "others": child(TESTS, model, *OTHERS)}
            print(variant, json.dumps(out[variant]))
        good, bad = out["as-committed"], out["load-after-finally"]
        for v in (good, bad):
            assert v["probe"]["trained"] == 1 and v["probe"]["swapped"] == 1 and v["probe"]["other_differs"], \
                "the probe did not reach train's unlink, or the two models are not different"
            assert v["r4"]["run"] == 1 and not v["r4"]["skipped"], "the R4 test did not run"
        if not good["probe"]["records_own"] or good["r4"]["failures"] or good["r4"]["errors"]:
            print("PROBE DEFECT: the tree as committed fails the probe or its own R4 test")
            return 2
        broken = bad["probe"]["records_other"]
        undetected = not (bad["r4"]["failures"] or bad["r4"]["errors"] or bad["others"]["failures"]
                          or bad["others"]["errors"])
        if broken and undetected:
            print(f"REPRODUCED: with the model load moved after the finally, a model written at the path after the "
                  f"text's unlink is recorded as the run's own (records_other={broken}), and the R4 test and "
                  f"{bad['others']['run']} other train tests all pass on that regression")
            return 1
        print(f"NOT REPRODUCED: regression breaks the guarantee={broken}; a test detects it={not undetected}")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
