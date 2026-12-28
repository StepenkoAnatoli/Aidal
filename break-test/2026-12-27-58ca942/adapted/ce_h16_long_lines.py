"""Adapted on 28 December 2026 for heads from 0961710 on, whose english_records() takes the corpus file's bytes: the
script passes bytes where the function asks for them, and the path otherwise. Nothing else changed.

H16 (Aidal #35): does any training line of the candidates exceed max_sentence_length (65,536), so SentencePiece would skip it?

Each training line is clean(text) of one v9 record (clean() joins on single spaces, so a record is one line) or one
he-IL train utterance. Measures the longest line in UTF-8 bytes and in characters over the corpus the candidates used
(checked by sha256 against fertility.json's candidates.corpus_sha256) and over he-IL train.
Usage: python3 -I ce_h16_long_lines.py <tree root> [corpus.records.jsonl] [MASSIVE 1.1 dir]
"""
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
corpus = Path(sys.argv[2] if len(sys.argv) > 2 else os.environ.get("CX_V9_CORPUS", "corpus.records.jsonl"))
massive = Path(sys.argv[3] if len(sys.argv) > 3 else
               os.environ.get("CX_HE_DATA", "he-router-data") + "/massive/1.1")
sys.path.insert(0, str(root / "model"))
import hebrew_fertility as hf  # noqa: E402


def _english(p):  # adapted on 28 December 2026: from 0961710 on, english_records takes the corpus file's bytes
    import inspect
    first = next(iter(inspect.signature(hf.english_records).parameters))
    return hf.english_records(p.read_bytes() if first == "raw" else p)

fert = json.loads((root / "model" / "hebrew" / "fertility.json").read_text(encoding="utf-8"))
assert hf.sha256(corpus) == fert["candidates"]["corpus_sha256"], "not the corpus the candidates were trained on"
limit = hf.settings(0)["max_sentence_length"]
lines = _english(corpus)  # the module's own reading: clean text, sha256-of-id order
assert len(lines) == fert["tokenizers"]["v9-plus-he-train-v6000"]["english_records"]
assert not any("\n" in x for x in lines), "a clean record spans lines: probe assumption broken"
he = hf.utterances(hf.load_massive(massive)["he-IL"], "train")
longest_b = max(len(x.encode("utf-8")) for x in lines + he)
longest_c = max(map(len, lines + he))
over = sum(len(x.encode("utf-8")) > limit for x in lines + he)
desc = (f"{len(lines)} records + {len(he)} he-IL train lines; longest {longest_b} UTF-8 bytes / {longest_c} characters; "
        f"limit {limit}; lines over it {over}")
if over:
    print("REPRODUCED: " + desc)
    sys.exit(1)
print("NOT REPRODUCED: " + desc)
sys.exit(0)
