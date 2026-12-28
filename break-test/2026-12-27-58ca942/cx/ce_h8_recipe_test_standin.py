"""H8 (Aidal #35): test_same_recipe_as_the_v9_counting_tokenizer passes when hf.train gains an option outside settings().

Copies the tree's model/ to a scratch folder and makes one regression there: hf.train passes
normalization_rule_name="identity" to SentencePieceTrainer.train. Runs that one test (only it) from the copy, then
shows that the regression changes what the tokenizer does on Hebrew text with NBSP and a presentation form.
--control: a regression the test should catch (character_coverage changed inside settings()).
Usage: python3 -I ce_h8_recipe_test_standin.py <tree root> [--control]   (needs sentencepiece)
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
control = "--control" in sys.argv[2:]
RUN = r'''
import sys, unittest
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import test_hebrew_fertility as t
r = unittest.TextTestRunner(stream=open("/dev/null", "w")).run(
    t.HebrewFertilityTests("test_same_recipe_as_the_v9_counting_tokenizer"))
print("RAN", r.testsRun, "FAILED", len(r.failures) + len(r.errors), "SKIPPED", len(r.skipped))
'''
EFFECT = r'''
import sys, tempfile
sys.dont_write_bytecode = True
from pathlib import Path
import sentencepiece as spm
import importlib.util
def load(d):
    sys.path.insert(0, d)
    spec = importlib.util.spec_from_file_location("hf_" + str(abs(hash(d))), d + "/hebrew_fertility.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); sys.path.remove(d); return m
a, b = load(sys.argv[1]), load(sys.argv[2])
words = ["\ufb2aקטפ", "זגרבו", "פלנק\u00a0דרוט", "קמבז\u00a0תלפש", "גושנר", "מטרפז"]  # nonsense words
lines = [" ".join(words[(i + j) % len(words)] for j in range(3 + i % 4)) for i in range(400)]
probe = "\ufb2aקטפ\u00a0גושנר"
with tempfile.TemporaryDirectory() as tmp:
    ra, rb = a.train(lines, Path(tmp) / "a", 320), b.train(lines, Path(tmp) / "b", 320)
    sa = spm.SentencePieceProcessor(model_file=str(Path(tmp) / "a.model"))
    sb = spm.SentencePieceProcessor(model_file=str(Path(tmp) / "b.model"))
    print("VOCAB", "same" if ra["vocab_sha256"] == rb["vocab_sha256"] else "differ",
          "ENCODE", "same" if sa.encode(probe) == sb.encode(probe) else "differ")
'''
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    shutil.copytree(root / "model", tmp / "model", ignore=shutil.ignore_patterns("__pycache__"))
    f = tmp / "model" / "hebrew_fertility.py"
    src = f.read_text(encoding="utf-8")
    if control:
        old, new = "character_coverage=0.9995, byte_fallback=True,\n                user_defined", \
                   "character_coverage=1.0, byte_fallback=True,\n                user_defined"
    else:
        old, new = "minloglevel=2, **settings(vocab))", 'minloglevel=2, normalization_rule_name="identity", **settings(vocab))'
    assert src.count(old) == 1, "the line to change is not in hebrew_fertility.py: probe does not fit this tree"
    f.write_text(src.replace(old, new), encoding="utf-8")
    (tmp / "run.py").write_text(RUN, encoding="utf-8")
    (tmp / "effect.py").write_text(EFFECT, encoding="utf-8")
    p = subprocess.run([sys.executable, "-I", str(tmp / "run.py"), str(tmp / "model")], capture_output=True, text=True,
                       cwd=tmp)
    ran = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else p.stderr.strip()[-200:]
    e = subprocess.run([sys.executable, "-I", str(tmp / "effect.py"), str(root / "model"), str(tmp / "model")],
                       capture_output=True, text=True, cwd=tmp)
    effect = e.stdout.strip() or e.stderr.strip()[-200:]
assert ran.startswith("RAN 1 ") and "SKIPPED 0" in ran, f"the test did not run: {ran}"
if ran.endswith("FAILED 0 SKIPPED 0"):
    print(f"REPRODUCED: with the regression the recipe test passes ({ran}); on Hebrew with NBSP and U+FB2A: {effect}")
    sys.exit(1)
print(f"NOT REPRODUCED: the recipe test catches the regression ({ran}); effect: {effect}")
sys.exit(0)
