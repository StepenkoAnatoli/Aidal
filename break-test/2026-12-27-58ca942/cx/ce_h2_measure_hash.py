"""H2 (Aidal #35): does `measure` publish the vocabulary hash of the model file it measured?

Toy data only (the test module's made-up helpers). Trains a mix and its English-only control with
hf.candidates, then replaces the mix's .model file with the control's (a copied or replaced file), and runs
the real `measure` CLI path (hf.main, with hf.load_massive patched to return the toy data) on that folder.
Usage: python3 -I ce_h2_measure_hash.py <tree root> [--control]   (needs sentencepiece)
"""
import contextlib
import io
import json
import shutil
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

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    data = t.massive(400)
    out = tmp / "out"
    m = hf.candidates(data, t.corpus(tmp / "c.jsonl", 600), out, sizes=(450,), shares=(25,), full=())
    mix, ctl = "mix-he25-v450", "en-only-he25-v450"
    assert "failed" not in m["tokenizers"][mix] and "failed" not in m["tokenizers"][ctl]
    if not control:
        shutil.copy(out / f"{ctl}.model", out / f"{mix}.model")  # the file measured is no longer the one recorded
    file_hash = hf.vocab_sha256(spm.SentencePieceProcessor(model_file=str(out / f"{mix}.model")))
    buf = io.StringIO()
    with patch.object(hf, "load_massive", lambda root_, check=True: data), \
            patch.object(sys, "argv", ["hebrew_fertility.py", "measure", "--massive", "unused", "--candidates", str(out)]), \
            contextlib.redirect_stdout(buf):
        hf.main()
    res = json.loads(buf.getvalue())["tokenizers"]
row = res[mix]
assert row["by_locale"]["he-IL"]["test"]["tokens"] > 0, "measure did not run"
published, recorded = row["vocab_sha256"], m["tokenizers"][mix]["vocab_sha256"]
desc = (f"published {published[:8]}, training record {recorded[:8]}, file measured {file_hash[:8]}; "
        f"measured mix letters as pieces {row['hebrew_letters_as_pieces']}, he-IL test byte fallback "
        f"{row['by_locale']['he-IL']['test']['byte_fallback_share']} (control's: {res[ctl]['hebrew_letters_as_pieces']}, "
        f"{res[ctl]['by_locale']['he-IL']['test']['byte_fallback_share']})")
if published != file_hash:
    print("REPRODUCED: fertility row's vocab_sha256 is not the measured file's; " + desc)
    sys.exit(1)
print("NOT REPRODUCED: " + desc)
sys.exit(0)
