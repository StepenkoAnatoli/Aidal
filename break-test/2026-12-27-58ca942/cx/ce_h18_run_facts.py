"""H18 (Aidal #35): the document's run facts that no committed artifact holds, checked against the original session's
outputs and the models themselves.

(1) "some vowel points as pieces" (v9-count): pieces among U+05B0-U+05C7. (2) "310 Project Gutenberg records and 5
OASST2 records", 42,231 Hebrew-block characters: the document's own counting command, on the corpus. (3) "both runs
gave the same 25 vocabulary hashes": the two candidates.json of the session. (4) "measure ran twice and wrote the same
file": the two measure outputs, and against the committed fertility.json. (5) every committed vocab_sha256 against the
model file. Timings (113, 98, 101 seconds) have no artifact anywhere and are not checked.
Usage: python3 -I ce_h18_run_facts.py <tree root> [session data dir] [corpus]   (needs sentencepiece)
"""
import collections
import json
import re
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
data = Path(sys.argv[2] if len(sys.argv) > 2 else os.environ.get("CX_HE_DATA", "he-router-data") + "")
corpus = Path(sys.argv[3] if len(sys.argv) > 3 else os.environ.get("CX_V9_CORPUS", "corpus.records.jsonl"))
sys.path.insert(0, str(root / "model"))
import sentencepiece as spm  # noqa: E402
import hebrew_fertility as hf  # noqa: E402

committed = (root / "model" / "hebrew" / "fertility.json").read_bytes()
fert = json.loads(committed)
wrong = []
sp = spm.SentencePieceProcessor(model_file=str(data / "v9count" / "count-tokenizer.model"))
assert hf.vocab_sha256(sp) == fert["tokenizers"]["v9-count"]["vocab_sha256"]
points = [f"U+{c:04X}" for c in range(0x05B0, 0x05C8) if sp.piece_to_id(chr(c)) != sp.unk_id()]
letters = "".join(c for c in hf.LETTERS if sp.piece_to_id(c) != sp.unk_id())
if not points:
    wrong.append("(1) v9-count has no vowel point as a piece")
assert hf.sha256(corpus) == fert["candidates"]["corpus_sha256"]
h, recs, chars = re.compile("[\u0590-\u05ff]"), collections.Counter(), 0
with open(corpus, encoding="utf-8") as f:
    for line in f:
        r = json.loads(line)
        n = len(h.findall(r["text"]))
        chars += n
        recs[r["source"]] += n > 0
recs = {k: v for k, v in recs.items() if v}
if (chars, recs.get("gutenberg-v9"), recs.get("oasst2-v9"), len(recs)) != (42231, 310, 5, 2):
    wrong.append(f"(2) corpus: {chars} Hebrew-block characters in {recs}")
runs = [json.loads((data / d / "candidates.json").read_text(encoding="utf-8"))["tokenizers"] for d in ("candidates", "candidates2")]
same = sum(runs[0][n].get("vocab_sha256") == runs[1][n].get("vocab_sha256") for n in runs[0])
if len(runs[0]) != 25 or same != 25 or set(runs[0]) != set(runs[1]):
    wrong.append(f"(3) the two candidates runs agree on {same} of {len(runs[0])} hashes")
m1, m2 = (data / "fertility-final-1.json").read_bytes(), (data / "fertility-final-2.json").read_bytes()
if not (m1 == m2 == committed):
    wrong.append(f"(4) measure outputs equal each other: {m1 == m2}, equal the committed file: {m1 == committed}")
file_ok = 0
for name, row in fert["tokenizers"].items():
    path = data / "v9count" / "count-tokenizer.model" if name == "v9-count" else data / "candidates2" / f"{name}.model"
    file_ok += hf.vocab_sha256(spm.SentencePieceProcessor(model_file=str(path))) == row["vocab_sha256"]
if file_ok != len(fert["tokenizers"]):
    wrong.append(f"(5) {file_ok} of {len(fert['tokenizers'])} committed hashes match the model files")
desc = (f"(1) v9-count pieces: letters {len(letters)}, points {points}; (2) {chars} chars in {recs}; (3) {same}/25 "
        f"hashes equal across the two runs; (4) measure outputs identical and equal to the committed file: "
        f"{m1 == m2 == committed}; (5) {file_ok}/{len(fert['tokenizers'])} committed hashes = model files")
if wrong:
    print("REPRODUCED: " + "; ".join(wrong) + " | " + desc)
    sys.exit(1)
print("NOT REPRODUCED: " + desc)
sys.exit(0)
