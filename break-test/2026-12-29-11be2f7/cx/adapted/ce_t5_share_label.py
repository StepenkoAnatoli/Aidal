#!/usr/bin/env python3
"""T5 (break test of 11be2f7): the column "Hebrew share of training characters" is the he-IL utterances' share of
the characters, spaces included, and is set to 0.0 for every en-only control without being measured.

Usage: python3 -I ce_t5_share_label.py TREE [MASSIVE_1.1_DIR]

(a) committed model/hebrew/fertility.json: each en-only row's recorded share against the Hebrew-block characters
    its own record counts in its training text, and how table() prints both;
(b) with the MASSIVE folder (counts only): each mix row's recorded share against the Hebrew-block share of its
    training characters;
(c) made-up run: hf.candidates on an English corpus with a few Hebrew-letter records, then hf.measure and
    hf.table: the en-only row's printed share against its own count. Control: the same with no Hebrew in the
    English corpus.
Prints counts, shares and names only.

Adapted for the fix of T5 (break test of 11be2f7), which renames the column, in table() and in the report's tables, to
"he-IL utterances' share of training characters": the original asserts that the old header is printed (a
precondition the fix removes by design, so it would end in an AssertionError, exit 1). This copy accepts either
header, and REPRODUCED needs, besides the original's counts, the old header still printed by table() or the report;
under the new header an en-only row's 0.0% is what the column says."""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
TREE = Path(os.path.abspath(sys.argv[1]))
MASSIVE = Path(sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.environ["CX_HE_DATA"], "massive", "1.1"))
sys.path.insert(0, str(TREE / "model"))
import hebrew_fertility as hf  # noqa: E402

HEADER = "Hebrew share of training characters"
NEW_HEADER = "he-IL utterances' share of training characters"  # the fix of T5 (adapted)
EN = ["Customer: my order did not arrive and I would like a refund please",
      "Agent: I am sorry to hear that, could you give me the order number",
      "It was a dark and stormy night; the rain fell in torrents, except at occasional intervals."]
HE = ["שלום", "תזכיר", "לי", "מחר", "בבוקר", "לקנות", "חלב", "מה", "מזג", "האוויר", "היום", "תדליק", "את", "האור"]


def english_lines(n):
    return [f"{EN[i % len(EN)]} number {i} of {n}" for i in range(n)]


def massive(n=400):
    import itertools
    w = itertools.cycle(HE)
    he = [" ".join(next(w) for _ in range(3 + i % 5)) for i in range(n)]
    parts = ["train"] * (n - 20) + ["dev"] * 10 + ["test"] * 10
    return {loc: [dict(id=str(i), partition=p, scenario="alarm", intent="alarm_set", utt=u)
                  for i, (p, u) in enumerate(zip(parts, txt))] for loc, txt in (("he-IL", he), ("en-US", english_lines(n)))}


def corpus(path, n=600, hebrew_every=0):
    with open(path, "w", encoding="utf-8") as f:
        for i, text in enumerate(english_lines(n)):
            if hebrew_every and i % hebrew_every == 0:
                text += " (quoted: שלום עולם)"  # an English record that quotes a Hebrew phrase, as v9's do
            f.write(json.dumps({"id": f"x:{i}", "source": "abcd-v9", "text": text + "\n<|end|>"}) + "\n")
    return path


def printed_share(table_text, name, split="test"):
    block = table_text.split(f"\n{split} split\n", 1)[1]
    row = next(l for l in block.splitlines() if l.startswith(f"| {name} |"))
    return row.split("|")[3].strip()


def made_up(hebrew_every):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        data = massive()
        m = hf.candidates(data, corpus(tmp / "c.jsonl", hebrew_every=hebrew_every), tmp / "out", sizes=(450,),
                          shares=(25,), full=())
        measured = hf.measure(data, {n: (tmp / "out" / r["model"], r) for n, r in m["tokenizers"].items()})
        text = hf.table({"tokenizers": measured})
    ctl = measured["en-only-he25-v450"]
    return {"recorded_share": ctl["hebrew_share"], "hebrew_block_in_text": ctl["hebrew_block_characters_in_english"],
            "measured_share": round(ctl["hebrew_block_characters_in_english"] / ctl["english_characters"], 4),
            "letters_as_pieces": ctl["hebrew_letters_as_pieces"], "printed": printed_share(text, "en-only-he25-v450"),
            "header_printed": HEADER in text or NEW_HEADER in text}


def main():
    fert = json.loads((TREE / "model/hebrew/fertility.json").read_text(encoding="utf-8"))["tokenizers"]
    doc = (TREE / "model/HEBREW_FERTILITY.md").read_text(encoding="utf-8")
    table_text = hf.table({"tokenizers": fert})
    assert (HEADER in table_text or NEW_HEADER in table_text) and (HEADER in doc or NEW_HEADER in doc), \
        "the header is not what table() and the report print"
    old_header = HEADER in table_text or HEADER in doc  # adapted: the label the finding is about, still printed
    # (a) the en-only controls, from their own records
    en_only = {}
    for name, r in fert.items():
        if name.startswith("en-only-") and r["vocab_size"] == 6000:
            en_only[name] = {"recorded": r["hebrew_share"], "hebrew_block_chars": r["hebrew_block_characters_in_english"],
                             "chars": r["english_characters"],
                             "measured_pct": round(100 * r["hebrew_block_characters_in_english"] / r["english_characters"], 3),
                             "would_print": f"{100 * r['hebrew_block_characters_in_english'] / r['english_characters']:.1f}%",
                             "printed": printed_share(table_text, name),
                             "letters_as_pieces": r["hebrew_letters_as_pieces"]}
    print("(a) en-only controls (v6000; the other sizes share each English sample):", json.dumps(en_only))
    a_hit = [n for n, v in en_only.items() if v["recorded"] == 0.0 and v["hebrew_block_chars"] > 0]
    a_print = [n for n, v in en_only.items() if v["printed"] != v["would_print"]]
    # (b) mix rows, with MASSIVE he-IL train counted (no text printed)
    b = None
    if (MASSIVE / "data/he-IL.jsonl").exists():
        rows = hf.load_massive(MASSIVE)["he-IL"]
        train = hf.utterances(rows, "train")
        he_chars, he_block = sum(map(len, train)), hf.hebrew_block(train)
        del rows, train
        b = {"he_train_chars": he_chars, "he_train_hebrew_block_chars": he_block}
        for share in hf.SHARES:
            r = fert[f"mix-he{share}-v6000"]
            assert r["hebrew_characters"] == he_chars, "the record's he-IL characters are not MASSIVE train's"
            total = r["hebrew_characters"] + r["english_characters"]
            b[f"mix-he{share}"] = {"recorded_pct": round(100 * r["hebrew_share"], 1),
                                   "hebrew_block_pct": round(100 * (he_block + r["hebrew_block_characters_in_english"]) / total, 1),
                                   "cost_table_prints": f"{share}%"}
        print("(b) mix rows against the Hebrew-block share of their training characters:", json.dumps(b))
    else:
        print("(b) skipped: no MASSIVE folder at", MASSIVE)
    # (c) made-up run, with its control
    ctl = made_up(hebrew_every=0)
    got = made_up(hebrew_every=20)
    print("(c) control, no Hebrew in the English corpus:", json.dumps(ctl, ensure_ascii=False))
    print("(c) a few English records quote Hebrew:", json.dumps(got, ensure_ascii=False))
    if not (ctl["hebrew_block_in_text"] == 0 and ctl["printed"] == "0.0%" and ctl["header_printed"]):
        print("PROBE DEFECT: the control does not print 0.0% for an English text with no Hebrew")
        return 2
    if old_header and a_hit and got["recorded_share"] == 0.0 and got["hebrew_block_in_text"] > 0 and got["printed"] == "0.0%":
        print(f"REPRODUCED: under '{HEADER}', en-only rows print 0.0% while their own records count Hebrew-block "
              f"characters in the text they trained on ({len(a_hit)} of {len(en_only)} committed controls; "
              f"{len(a_print)} would print otherwise if measured; made-up: {got['hebrew_block_in_text']} characters, "
              f"{got['measured_share']:.2%}, printed {got['printed']})")
        return 1
    if not old_header and a_hit and got["printed"] == "0.0%":
        print(f"NOT REPRODUCED: the column is headed '{NEW_HEADER}' in table() and the report, which is 0.0 for an "
              f"en-only text by definition ({len(a_hit)} of {len(en_only)} committed controls count Hebrew-block "
              f"characters in their English, and print 0.0% under it)")
        return 0
    print("NOT REPRODUCED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
