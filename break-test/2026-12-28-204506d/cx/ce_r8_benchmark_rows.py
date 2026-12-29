"""R8 (Aidal #35, 204506d): each row of hebrew/business_benchmark_tokens.json is bound to its tokenizer's name and
vocabulary hash only by a step outside the tool (tokenizer_report.py prints neither). Are the committed numbers the
tool's output for the model the row names?

For every row: runs `tokenizer_report.py <model>` (the documented command, defaults) on the model that the row's name
gives in the data folder (v9count/count-tokenizer.model for v9-count, candidates2/<name>.model otherwise), and compares
vocab_size, ctx, reply_tokens and by_language with the row, and the model's vocabulary hash with the row's. Prints only
names and MATCH or the differing field names (the tool's output holds aggregates only; no item is printed).
Usage: python3 -I ce_r8_benchmark_rows.py <tree root> [data folder, else $CX_HE_DATA]   (needs sentencepiece)
"""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
data = Path(sys.argv[2] if len(sys.argv) > 2 else os.environ["CX_HE_DATA"])
sys.path.insert(0, str(root / "model"))
import sentencepiece as spm  # noqa: E402
import hebrew_fertility as hf  # noqa: E402

rows = json.loads((root / "model" / "hebrew" / "business_benchmark_tokens.json").read_text(encoding="utf-8"))["tokenizers"]
diffs = {}
for name, row in rows.items():
    model = data / "v9count" / "count-tokenizer.model" if name == "v9-count" else data / "candidates2" / f"{name}.model"
    p = subprocess.run([sys.executable, "-B", "-I", str(root / "model" / "tokenizer_report.py"), str(model)],
                       capture_output=True, text=True, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    if p.returncode:
        diffs[name] = [f"tool rc={p.returncode}: {p.stderr.strip().splitlines()[-1][:100] if p.stderr.strip() else ''}"]
        continue
    got = json.loads(p.stdout)
    bad = [k for k in ("vocab_size", "ctx", "reply_tokens", "by_language") if got.get(k) != row.get(k)]
    if hf.vocab_sha256(spm.SentencePieceProcessor(model_file=str(model))) != row.get("vocab_sha256"):
        bad.append("vocab_sha256")
    if "by_language" in bad:
        bad.remove("by_language")
        bad += [f"by_language.{lang}.{k}" for lang in row["by_language"] for k in row["by_language"][lang]
                if got["by_language"].get(lang, {}).get(k) != row["by_language"][lang][k]]
    diffs[name] = bad
for name, bad in diffs.items():
    print(f"{name}: {'MATCH' if not bad else ', '.join(bad)}")
if any(diffs.values()):
    print("REPRODUCED: a committed row is not the tool's output for the model it names")
    sys.exit(1)
print(f"NOT REPRODUCED: all {len(diffs)} rows are the tool's output for the model each names")
