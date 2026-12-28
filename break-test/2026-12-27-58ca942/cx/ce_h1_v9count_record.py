"""H1 (Aidal #35): is the tokenizer measured as v9-count the one the tree's own v9 record describes?

Static and read-only. Compares the vocabulary hash, corpus hash and token total that HEBREW_FERTILITY.md calls
"the recorded one" / "as recorded" with model/v9-english/counts.json in the same tree, and looks for any other
record of that vocabulary hash in the tree outside the PR's own Hebrew files.
Usage: python3 -I ce_h1_v9count_record.py <tree root>
"""
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
doc = (root / "model" / "HEBREW_FERTILITY.md").read_text(encoding="utf-8")
m = re.search(r"corpus `corpus.records.jsonl` \(sha256 `([0-9a-f]{64})`\)\s+in [0-9]+ seconds\. Its vocabulary sha256 is\s+"
              r"`([0-9a-f]{64})`, the\s+recorded one, and it counts the corpus at ([0-9,]+) tokens, as recorded", doc)
if not m:
    print("NOT REPRODUCED: HEBREW_FERTILITY.md no longer claims a recorded v9-count vocabulary hash")
    sys.exit(0)
doc_corpus, doc_vocab, doc_total = m.group(1), m.group(2), int(m.group(3).replace(",", ""))
counts = json.loads((root / "model" / "v9-english" / "counts.json").read_text(encoding="utf-8"))
tok = counts["tokens"]["tokenizer"]
rec_vocab, rec_corpus, rec_total = tok["vocab_sha256"], counts["corpus_sha256"], counts["tokens"]["total"]
rec_records = sum(counts["records"].values())
fert = json.loads((root / "model" / "hebrew" / "fertility.json").read_text(encoding="utf-8"))
fert_vocab = fert["tokenizers"]["v9-count"]["vocab_sha256"]
assert fert_vocab == doc_vocab, "fertility.json and the document disagree: probe assumption broken"
own = {"model/HEBREW_FERTILITY.md", "model/hebrew/fertility.json", "model/hebrew/business_benchmark_tokens.json"}
elsewhere = []
for p in root.rglob("*"):
    if ".git" in p.parts or not p.is_file() or p.suffix not in (".json", ".md", ".py", ".txt"):
        continue
    rel = p.relative_to(root).as_posix()
    if rel not in own and doc_vocab in p.read_text(encoding="utf-8", errors="replace"):
        elsewhere.append(rel)
same = (doc_vocab, doc_corpus, doc_total) == (rec_vocab, rec_corpus, rec_total)
facts = (f"doc vocab {doc_vocab[:8]} corpus {doc_corpus[:8]} total {doc_total}; tree's counts.json vocab {rec_vocab[:8]} "
         f"corpus {rec_corpus[:8]} total {rec_total} records {rec_records}; other files holding {doc_vocab[:8]}: {elsewhere}")
if not same and not elsewhere:
    print("REPRODUCED: v9-count's 'recorded' hash has no record in this tree; " + facts)
    sys.exit(1)
print("NOT REPRODUCED: " + facts)
sys.exit(0)
