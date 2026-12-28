"""H12 (Aidal #35): are the vocabulary hashes in business_benchmark_tokens.json those of the files tokenizer_report.py read?

Uses the original session's tokenizer_report.py outputs (each names the model path it read) and the model files
themselves: computes vocab_sha256 from each file, and compares it, the vocab size and the by_language figures with
the committed business_benchmark_tokens.json and fertility.json. No benchmark text is read.
Usage: python3 -I ce_h12_benchmark_binding.py <tree root> [original session's data dir]   (needs sentencepiece)
"""
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
data = Path(sys.argv[2] if len(sys.argv) > 2 else os.environ.get("CX_HE_DATA", "he-router-data") + "")
sys.path.insert(0, str(root / "model"))
import sentencepiece as spm  # noqa: E402
import hebrew_fertility as hf  # noqa: E402

bench = json.loads((root / "model" / "hebrew" / "business_benchmark_tokens.json").read_text(encoding="utf-8"))["tokenizers"]
fert = json.loads((root / "model" / "hebrew" / "fertility.json").read_text(encoding="utf-8"))["tokenizers"]
bad, checked, paths = [], 0, set()
for name, row in bench.items():
    rep = json.loads((data / "tokreport" / f"{name}.json").read_text(encoding="utf-8"))
    model = Path(rep["tokenizer"])
    paths.add(model.parent.name)
    sp = spm.SentencePieceProcessor(model_file=str(model))
    h = hf.vocab_sha256(sp)
    checked += 1
    if h != row["vocab_sha256"] or h != fert[name]["vocab_sha256"]:
        bad.append(f"{name}: file {h[:8]}, benchmark json {row['vocab_sha256'][:8]}, fertility {fert[name]['vocab_sha256'][:8]}")
    if rep["vocab_size"] != row["vocab_size"] or rep["by_language"] != row["by_language"]:
        bad.append(f"{name}: figures differ from the report run")
    if model.stat().st_mtime > (data / "tokreport" / f"{name}.json").stat().st_mtime:
        bad.append(f"{name}: model file changed after its report was written")
assert checked == len(bench) == 15, f"checked {checked} of {len(bench)}"
if bad:
    print(f"REPRODUCED: {len(bad)} mismatches: " + "; ".join(bad))
    sys.exit(1)
print(f"NOT REPRODUCED: all {checked} files read by tokenizer_report.py (from {sorted(paths)}) hash to the committed "
      "vocab_sha256 in both JSON files, and the committed figures equal the report runs")
sys.exit(0)
