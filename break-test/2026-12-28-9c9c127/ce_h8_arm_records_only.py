"""H8: with the advised shared tokenizer, the second arm's model has learned from records outside its arm, since
neither arm's records contain the other's. Usage: <script> <root>"""
import json, re, sys
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "model"))
import build_v9_english as b

calls = {"n": 0}
real = b.sample_arms
line = lambda tag, n: " ".join(f"{tag}w{j}" for j in range(n))
dialogue = [dict(id=f"taskmaster1:self-dialogs:dlg-{i}", source="taskmaster1-v9", group=f"taskmaster1:self-dialogs:dlg-{i}",
                 repeat=1, source_refs=["x"], text=line(f"d{i}x", 100)) for i in range(200)]
books = [dict(id=f"gutenberg:{n}:{i}", source="gutenberg-v9", group=f"gutenberg:{n}", repeat=1, source_refs=["x"],
              text=line(f"b{n}x{i}x", 400)) for n in range(10) for i in range(20)]
got = real(dialogue + books, lambda r: len(r["text"].split()), seed=9)
calls["n"] += 1
ids = lambda arm, src: {r["id"] for r in got["arms"][arm] if r["source"] == src}
b80, b60 = ids("80-20", "gutenberg-v9"), ids("60-40", "gutenberg-v9")
d80, d60 = ids("80-20", "taskmaster1-v9"), ids("60-40", "taskmaster1-v9")
toy = b80 > b60 and d60 > d80
committed = json.loads((root / "model/v9-english/arms.json").read_text(encoding="utf-8"))["arms"]
rec = {k: committed[k]["records"] for k in ("80-20", "60-40")}
built = (rec["80-20"]["gutenberg-v9"] > rec["60-40"]["gutenberg-v9"] and rec["60-40"]["taskmaster1-v9"] > rec["80-20"]["taskmaster1-v9"])
notice = (root / "model/DATA_NOTICE.md").read_text(encoding="utf-8")
claim = "A model trained on an arm has learned from that arm's records only." in notice
advice = "--tokenizer-from" in (root / "model/README.md").read_text(encoding="utf-8") and \
         "--tokenizer-from" in (root / "HANDOFF.md").read_text(encoding="utf-8")
train = (root / "model/train.py").read_text(encoding="utf-8")
copies = bool(re.search(r"shutil\.copyfile\(source, sp_model", train)) and "tokenizer_from" in train
copied_notice = 'DATA_NOTICE.md' in train
assert calls["n"] == 1
print(f"toy: 80-20 books {len(b80)} strictly contain 60-40's {len(b60)}: {b80 > b60}; 60-40 dialogue {len(d60)} strictly "
      f"contains 80-20's {len(d80)}: {d60 > d80}")
print(f"committed arms.json records: {rec}; nested the same way: {built}")
print(f"DATA_NOTICE states the sentence: {claim}; README and HANDOFF advise --tokenizer-from: {advice}; train.py copies "
      f"the given tokenizer: {copies}; train.py copies DATA_NOTICE.md into the run: {copied_notice}")
if toy and built and claim and advice and copies:
    print("REPRODUCED: neither arm's records contain the other's, so with the advised --tokenizer-from the second arm's "
          "model carries a tokenizer fitted on records outside its arm, against DATA_NOTICE.md's 'that arm's records only'"); sys.exit(1)
print("NOT REPRODUCED"); sys.exit(0)
