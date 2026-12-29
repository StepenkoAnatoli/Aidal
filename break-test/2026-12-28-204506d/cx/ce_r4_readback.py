"""R4 (Aidal #35, 204506d): a candidate's record is read back by path from --out after training, so a second run
training the same candidate in the same --out (two `candidates` runs sharing a folder) decides what A trained on and
what A's record says.

Run A is hf.train() with the real trainer, wrapped. Inside A's training, the wrapper starts run B, a second
hf.train() of the same candidate in the same folder on other made-up text: AFTER (once A's trainer has returned,
before A reads anything back) or BEFORE (before A's trainer runs). Observed: what B did (finished or stopped), then A's
exception, or whether A's training_text_sha256 is the sha256 of A's text, whether A's vocab_sha256 is the model A's
trainer made, and whether <out>/x.model is the model A's record names. --control: no run B.
Usage: python3 -I ce_r4_readback.py <tree root> [--control]   (needs sentencepiece)
"""
import hashlib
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

real = spm.SentencePieceTrainer.train
lines, other = t.english_lines(300), t.english_lines(250) + t.hebrew_lines(50)
given = hashlib.sha256(("\n".join(lines) + "\n").encode("utf-8")).hexdigest()
results, bad = [], []
with tempfile.TemporaryDirectory() as tmp:
    for case in ("AFTER", "BEFORE"):
        out = Path(tmp) / case
        out.mkdir()
        state = {"depth": 0}

        def second():
            try:
                hf.train(other, out / "x", 420)
                state["b"] = "B finished"
            except SystemExit as e:
                state["b"] = f"B stopped: {str(e)[:70]}"
            except Exception as e:  # noqa: BLE001
                state["b"] = f"B raised {type(e).__name__}"

        def wrapper(*a, **k):
            state["depth"] += 1
            try:
                if state["depth"] > 1:
                    return real(*a, **k)
                if case == "BEFORE" and not control:
                    second()
                real(*a, **k)
                state["a"] = hf.vocab_sha256(spm.SentencePieceProcessor(
                    model_proto=Path(f"{k['model_prefix']}.model").read_bytes()))
                if case == "AFTER" and not control:
                    second()
            finally:
                state["depth"] -= 1
        with patch.object(spm.SentencePieceTrainer, "train", wrapper):
            try:
                rec = hf.train(lines, out / "x", 400)
            except Exception as e:  # noqa: BLE001
                results.append(f"{case}: {state.get('b', 'no run B')}; A raised {type(e).__name__}: {str(e).splitlines()[0][:80]}")
                bad.append(case)
                continue
        text_ok, vocab_ok = rec["training_text_sha256"] == given, rec["vocab_sha256"] == state.get("a")
        disk = hf.vocab_sha256(spm.SentencePieceProcessor(model_file=str(out / "x.model")))
        results.append(f"{case}: {state.get('b', 'no run B')}; A's training_text_sha256 {'is' if text_ok else 'is NOT'} "
                       f"of A's text; A's vocab_sha256 {'is' if vocab_ok else 'is NOT'} A's model; <out>/x.model "
                       f"{'is' if disk == rec['vocab_sha256'] else 'is NOT'} the model A's record names; "
                       f"training text left: {sorted(p.name for p in out.glob('*.input.txt'))}")
        if not (text_ok and vocab_ok and disk == rec["vocab_sha256"]):
            bad.append(case)
print("\n".join(results))
if bad:
    print(f"REPRODUCED: {', '.join(bad)}")
    sys.exit(1)
print("NOT REPRODUCED: each record is of A's text and A's model" + (" (B stopped)" if not control else ""))
