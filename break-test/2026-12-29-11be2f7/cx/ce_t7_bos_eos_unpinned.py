#!/usr/bin/env python3
"""T7 (break test of 11be2f7): "no BOS or EOS" in fertility.json's counting field is not pinned on the path that
makes fertility.json (measure() builds its own processor).

Usage: python3 -I ce_t7_bos_eos_unpinned.py TREE

For the tree as given and for a scratch copy whose measure() builds its processor with add_bos=True,
add_eos=True, it runs (a) a probe: measure() on a small made-up model, he-IL and en-US test tokens against
sum(len(sp.encode(u))) on a plain processor; (b) every test of test_hebrew_fertility.py that calls hf.measure or
hf.fertility (the R2 test included), in a child process each. REPRODUCED: the regression changes the published
token counts, and those tests all pass on it. Made-up text only; temporary directories only."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

LINE = "        sp = spm.SentencePieceProcessor(model_file=str(path))\n"
REGRESSED = "        sp = spm.SentencePieceProcessor(model_file=str(path), add_bos=True, add_eos=True)\n"

PROBE = r'''
import itertools, json, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import sentencepiece as spm
import hebrew_fertility as hf
EN = ["Customer: my order did not arrive and I would like a refund please",
      "It was a dark and stormy night; the rain fell in torrents, except at occasional intervals."]
HE = ["שלום", "תזכיר", "לי", "מחר", "בבוקר", "לקנות", "חלב", "מה", "מזג", "האוויר"]
def english_lines(n):
    return [f"{EN[i % len(EN)]} number {i} of {n}" for i in range(n)]
w = itertools.cycle(HE)
n = 60
he = [" ".join(next(w) for _ in range(3 + i % 5)) for i in range(n)]
parts = ["train"] * (n - 20) + ["dev"] * 10 + ["test"] * 10
data = {loc: [dict(id=str(i), partition=p, scenario="alarm", intent="alarm_set", utt=u)
              for i, (p, u) in enumerate(zip(parts, txt))] for loc, txt in (("he-IL", he), ("en-US", english_lines(n)))}
with tempfile.TemporaryDirectory() as tmp:
    rec = hf.train(english_lines(300), Path(tmp) / "a", 400)
    row = hf.measure(data, {"a": (Path(tmp) / "a.model", rec)})["a"]
    plain = spm.SentencePieceProcessor(model_file=str(Path(tmp) / "a.model"))
    out = {}
    for loc in hf.LOCALES:
        utts = hf.utterances(data[loc], "test")
        out[loc] = {"utterances": len(utts), "published": row["by_locale"][loc]["test"]["tokens"],
                    "plain_encode": sum(len(plain.encode(u)) for u in utts)}
print(json.dumps(out))
'''

TESTS = r'''
import json, sys, unittest
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
suite = unittest.defaultTestLoader.loadTestsFromNames(sys.argv[2:])
res = unittest.TestResult()
suite.run(res)
print(json.dumps({"run": res.testsRun, "failures": [t.id() for t, _ in res.failures],
                  "errors": [t.id() for t, _ in res.errors], "skipped": [t.id() for t, _ in res.skipped]}))
'''

# the tests of the file that call hf.measure or hf.fertility (grep: lines 79-80, 99, 116, 119, 225)
NAMES = ["test_hebrew_fertility.HebrewFertilityTests." + n for n in (
    "test_counts_words_tokens_and_bytes", "test_candidates_mix_and_control_share_one_english_sample",
    "test_measure_publishes_the_file_it_measured")] + [
    "test_hebrew_fertility.CountingContractTests.test_an_utterance_of_256_tokens_is_not_over_the_context"]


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
    src = open(os.path.join(tree, "model", "hebrew_fertility.py"), encoding="utf-8").read()
    assert src.count(LINE) == 1, "measure()'s processor line is not in the tree"
    tests_src = open(os.path.join(tree, "model", "test_hebrew_fertility.py"), encoding="utf-8").read()
    callers = sorted({n for n in NAMES if n.rsplit(".", 1)[1] in tests_src})
    assert len(callers) == len(NAMES), "a test this probe runs is not in the tree"
    work = tempfile.mkdtemp()
    try:
        out = {}
        for variant in ("as-committed", "bos-eos-in-measure"):
            model = os.path.join(work, variant, "model")
            shutil.copytree(os.path.join(tree, "model"), model)
            if variant != "as-committed":
                with open(os.path.join(model, "hebrew_fertility.py"), "w", encoding="utf-8") as f:
                    f.write(src.replace(LINE, REGRESSED))
            out[variant] = {"probe": child(PROBE, model), "tests": child(TESTS, model, *NAMES)}
            print(variant, json.dumps(out[variant]))
        good, bad = out["as-committed"], out["bos-eos-in-measure"]
        for v in (good, bad):
            assert v["tests"]["run"] == len(NAMES) and not v["tests"]["skipped"], "the tests did not all run"
        if any(x["published"] != x["plain_encode"] for x in good["probe"].values()) or good["tests"]["failures"] \
                or good["tests"]["errors"]:
            print("PROBE DEFECT: the tree as committed does not publish len(sp.encode(utt)), or fails its tests")
            return 2
        extra = {loc: x["published"] - x["plain_encode"] for loc, x in bad["probe"].items()}
        changed = all(extra[loc] == 2 * x["utterances"] for loc, x in bad["probe"].items())
        undetected = not (bad["tests"]["failures"] or bad["tests"]["errors"])
        if changed and undetected:
            print(f"REPRODUCED: with BOS and EOS added in measure(), the published test tokens grow by exactly 2 per "
                  f"utterance ({extra}), and all {bad['tests']['run']} tests that call measure() or fertility() pass")
            return 1
        print(f"NOT REPRODUCED: published counts change={changed}; a test detects it={not undetected} "
              f"({bad['tests']['failures'] + bad['tests']['errors']})")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
