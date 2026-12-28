"""H17 (Aidal #35): "53.0% byte fallback" is a share of pieces; is it also the share of Hebrew spelled in bytes?

Loads the v9-count model the session measured (checked against fertility.json's vocab_sha256) and he-IL test
(file hash checked). Counts only: the share of pieces that are bytes (fertility()'s figure), and the share of
Hebrew letters, and of Hebrew-block characters, that are not pieces (so spelled in bytes). Also checks that the
documents still read 53.0% as Hebrew spelled in bytes.
Usage: python3 -I ce_h17_byte_share_reading.py <tree root> [v9-count .model] [MASSIVE 1.1 dir]   (needs sentencepiece)
"""
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
model = sys.argv[2] if len(sys.argv) > 2 else \
    os.environ.get("CX_HE_DATA", "he-router-data") + "/v9count/count-tokenizer.model"
massive = Path(sys.argv[3] if len(sys.argv) > 3 else
               os.environ.get("CX_HE_DATA", "he-router-data") + "/massive/1.1")
sys.path.insert(0, str(root / "model"))
import sentencepiece as spm  # noqa: E402
import hebrew_fertility as hf  # noqa: E402

fert = json.loads((root / "model" / "hebrew" / "fertility.json").read_text(encoding="utf-8"))["tokenizers"]["v9-count"]
sp = spm.SentencePieceProcessor(model_file=model)
assert hf.vocab_sha256(sp) == fert["vocab_sha256"], "not the measured v9-count"
test = hf.utterances(hf.load_massive(massive)["he-IL"], "test")
f = hf.fertility(sp, test)
assert f["tokens"] == fert["by_locale"]["he-IL"]["test"]["tokens"], "fertility() does not give the committed figure"
letters = [c for u in test for c in u if c in hf.LETTERS]
block = [c for u in test for c in u if "\u0590" <= c <= "\u05ff"]
in_bytes = lambda cs: sum(sp.piece_to_id(c) == sp.unk_id() for c in cs) / len(cs)  # noqa: E731
lt, bl = in_bytes(letters), in_bytes(block)
doc = " ".join((root / "model" / "HEBREW_FERTILITY.md").read_text(encoding="utf-8").split())
reads_as_text = "spells only part of Hebrew in bytes (53.0%" in doc
desc = (f"byte pieces / all pieces {f['byte_fallback_share']}; Hebrew letters not pieces (spelled in bytes) {lt:.3f} "
        f"of {len(letters)}; Hebrew-block characters {bl:.3f}; document reads 53.0% as Hebrew spelled in bytes: {reads_as_text}")
if reads_as_text and abs(lt - f["byte_fallback_share"]) >= 0.02:
    print("REPRODUCED: " + desc)
    sys.exit(1)
print("NOT REPRODUCED: " + desc)
sys.exit(0)
