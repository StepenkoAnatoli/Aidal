"""R10 (Aidal #35, 204506d): measure() refuses a model file whose vocabulary hash is not its record's, but the hash
covers pieces and scores only: a file with the recorded pieces and another normalizer is measured under the record.

A: hf.train() on made-up ASCII lines. B: the same text and hf.settings(), with normalization_rule_name="identity"
(--control: B trained like A). Shows vocab_sha256(A) == vocab_sha256(B), then hf.measure() on made-up utterances
holding characters NFKC changes (U+FB01, full-width letters), once with A's file and once with B's file, both under
A's record: is B refused, and do the counts differ? Last, what measure's docstring says the hash covers.
Usage: python3 -I ce_r10_normalizer_not_hashed.py <tree root> [--control]   (needs sentencepiece)
"""
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
control = "--control" in sys.argv[2:]
sys.path.insert(0, str(root / "model"))
import sentencepiece as spm  # noqa: E402
import hebrew_fertility as hf  # noqa: E402
import test_hebrew_fertility as t  # noqa: E402  (made-up helpers only; no test is run)

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    lines = t.english_lines(300)
    rec_a = hf.train(lines, tmp / "a", 400)
    (tmp / "b.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    extra = {} if control else {"normalization_rule_name": "identity"}
    spm.SentencePieceTrainer.train(input=str(tmp / "b.txt"), model_prefix=str(tmp / "b"), minloglevel=2,
                                   **hf.settings(400), **extra)
    vb = hf.vocab_sha256(spm.SentencePieceProcessor(model_file=str(tmp / "b.model")))
    print(f"vocab_sha256 A == B: {rec_a['vocab_sha256'] == vb}")
    data = t.massive(60)
    for r in data["en-US"]:
        r["utt"] = "the \ufb01le \uff21\uff22\uff23 " + r["utt"]
    got = {}
    for name in ("a", "b"):
        try:
            got[name] = hf.measure(data, {"x": (tmp / f"{name}.model", rec_a)})["x"]["by_locale"]["en-US"]["test"]["tokens"]
        except SystemExit as e:
            got[name] = f"refused ({str(e)[:50]})"
    print(f"en-US test tokens under A's record: A's file {got['a']}, B's file {got['b']}")
doc = (hf.measure.__doc__ or "").replace("\n", " ")
print("measure docstring: " + " ".join(doc.split())[:300])
if rec_a["vocab_sha256"] == vb and isinstance(got["b"], int) and got["a"] != got["b"]:
    if "normaliz" in doc.lower():
        print("NOT REPRODUCED: B is measured under A's record, as the docstring now says it can be")
        sys.exit(0)
    print("REPRODUCED: a model with A's vocabulary and another normalizer is measured, with other counts, under A's record")
    sys.exit(1)
print("NOT REPRODUCED")
