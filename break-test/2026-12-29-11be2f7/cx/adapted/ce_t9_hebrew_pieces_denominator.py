#!/usr/bin/env python3
"""T9 (break test of 11be2f7): HEBREW_FERTILITY.md's "53.0% of its Hebrew pieces are byte fallback" and "leave 4.8%
to 6.1% of the Hebrew pieces as byte fallback": the measured denominators hold pieces that are not Hebrew.

Usage: python3 -I ce_t9_hebrew_pieces_denominator.py TREE [MODELS_DIR] [MASSIVE_1.1_DIR]

Uses the tokenizers the committed results were measured with (v9count/count-tokenizer.model and
candidates2/*.model under MODELS_DIR), each accepted only if its vocab_sha256 is the one fertility.json and
business_benchmark_tokens.json record.
  (a) business benchmark v1, 156 Hebrew items: byte share over the pieces of the prompt "User: {q}\\nAidal:" (what
      tokenizer_report.py counts; control: it must equal the committed figure) against the share over the pieces
      of q alone;
  (b) MASSIVE he-IL test with v9-count: byte share over all pieces (control: fertility.json's 0.53) against the
      share over the pieces that are byte pieces or hold a Hebrew-block character.
Prints shares and counts only, never an item or an utterance.

Adapted for the fix of T9 (break test of 11be2f7), which rewords the report and changes no number: the original tests
the measured denominators only, which a wording cannot change. This copy also reads HEBREW_FERTILITY.md and
HEBREW_ROUTER.md: the differing denominators are NOT REPRODUCED when neither calls a share one "of its/the Hebrew
pieces" any more, and REPRODUCED as before when one does."""
import hashlib
import json
import re
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
TREE = Path(os.path.abspath(sys.argv[1]))
MODELS = Path(sys.argv[2] if len(sys.argv) > 2 else os.environ["CX_HE_DATA"])
MASSIVE = Path(sys.argv[3] if len(sys.argv) > 3 else MODELS / "massive/1.1")
sys.path.insert(0, str(TREE / "model"))
import sentencepiece as spm  # noqa: E402
import business_tasks as bt  # noqa: E402
import hebrew_fertility as hf  # noqa: E402
import tokenizer_report as tr  # noqa: E402


def model_path(name):
    return MODELS / ("v9count/count-tokenizer.model" if name == "v9-count" else f"candidates2/{name}.model")


def hebrewish(sp, i):
    return sp.is_byte(i) or any("\u0590" <= ch <= "\u05ff" for ch in sp.id_to_piece(i))


def main():
    fert = json.loads((TREE / "model/hebrew/fertility.json").read_text(encoding="utf-8"))["tokenizers"]
    bench = json.loads((TREE / "model/hebrew/business_benchmark_tokens.json").read_text(encoding="utf-8"))["tokenizers"]
    items = [x for x in bt.eval_set() if x["lang"] == "he"]
    print(f"business benchmark Hebrew items: {len(items)}")
    a, mismatch = {}, []
    for name, rec in bench.items():
        p = model_path(name)
        if not p.exists():
            print(f"(a) {name}: model not found, skipped")
            continue
        sp = spm.SentencePieceProcessor(model_file=str(p))
        h = hf.vocab_sha256(sp)
        if h != rec["vocab_sha256"] or h != fert[name]["vocab_sha256"]:
            print(f"(a) {name}: vocabulary hash differs from the record, skipped")
            continue
        prompt = [i for x in items for i in sp.encode(tr.PROMPT.format(q=x["q"]))]
        q = [i for x in items for i in sp.encode(x["q"])]
        heb = [i for i in prompt if hebrewish(sp, i)]
        a[name] = {"prompt_share": round(sum(map(sp.is_byte, prompt)) / len(prompt), 3),
                   "committed": rec["by_language"]["he"]["byte_fallback_share"],
                   "q_only_share": round(sum(map(sp.is_byte, q)) / len(q), 3),
                   "share_of_hebrew_pieces_in_prompt": round(sum(map(sp.is_byte, heb)) / len(heb), 3),
                   "prompt_pieces": len(prompt), "q_pieces": len(q), "hebrew_pieces_in_prompt": len(heb)}
        if a[name]["prompt_share"] != a[name]["committed"]:
            mismatch.append(name)
    for n, v in a.items():
        print("(a)", n, json.dumps(v))
    b = None
    if (MASSIVE / "data/he-IL.jsonl").exists() and model_path("v9-count").exists():
        sp = spm.SentencePieceProcessor(model_file=str(model_path("v9-count")))
        assert hf.vocab_sha256(sp) == fert["v9-count"]["vocab_sha256"]
        rows = hf.load_massive(MASSIVE)["he-IL"]
        ids = [i for u in hf.utterances(rows, "test") for i in sp.encode(u)]
        del rows
        heb = [i for i in ids if hebrewish(sp, i)]
        space_only = sum(sp.id_to_piece(i) == "\u2581" for i in ids)
        b = {"pieces": len(ids), "byte_pieces": sum(map(sp.is_byte, ids)), "space_only_pieces": space_only,
             "other_non_hebrew_pieces": len(ids) - len(heb) - space_only,
             "share_all_pieces": round(sum(map(sp.is_byte, ids)) / len(ids), 4),
             "committed": fert["v9-count"]["by_locale"]["he-IL"]["test"]["byte_fallback_share"],
             "share_of_hebrew_pieces": round(sum(map(sp.is_byte, heb)) / len(heb), 4)}
        print("(b) v9-count on MASSIVE he-IL test:", json.dumps(b))
    if not a or mismatch or (b and b["share_all_pieces"] != b["committed"]):
        print(f"PROBE DEFECT: no tokenizer could be used, or a recomputed share is not the committed one ({mismatch})")
        return 2
    mixes = {n: v for n, v in a.items() if n.startswith("mix-")}
    lo, hi = min(v["prompt_share"] for v in mixes.values()), max(v["prompt_share"] for v in mixes.values())
    qlo, qhi = min(v["q_only_share"] for v in mixes.values()), max(v["q_only_share"] for v in mixes.values())
    hlo, hhi = (min(v["share_of_hebrew_pieces_in_prompt"] for v in mixes.values()),
                max(v["share_of_hebrew_pieces_in_prompt"] for v in mixes.values()))
    differs = (round(100 * qlo, 1), round(100 * qhi, 1)) != (round(100 * lo, 1), round(100 * hi, 1))
    b_differs = b is not None and round(100 * b["share_of_hebrew_pieces"], 1) != round(100 * b["share_all_pieces"], 1)
    docs = " ".join((TREE / "model" / n).read_text(encoding="utf-8") for n in ("HEBREW_FERTILITY.md", "HEBREW_ROUTER.md"))
    claims = len(re.findall(r"%\**\s+of\s+(?:its|the)\s+Hebrew\s+pieces", docs))
    print("shares the reports call 'of its/the Hebrew pieces':", claims)
    if (differs or b_differs) and not claims:
        print(f"NOT REPRODUCED: the report no longer calls these shares 'of the Hebrew pieces' (business benchmark "
              f"mixes {100 * lo:.1f}-{100 * hi:.1f}% of prompt pieces, {100 * qlo:.1f}-{100 * qhi:.1f}% of q's pieces"
              + (f"; v9-count on he-IL test {100 * b['share_all_pieces']:.1f}% of all pieces" if b else "") + ")")
        return 0
    if differs or b_differs:
        print(f"REPRODUCED: the shares the report calls 'of the Hebrew pieces' are over every piece: business "
              f"benchmark mixes {100 * lo:.1f}-{100 * hi:.1f}% of prompt pieces, {100 * qlo:.1f}-{100 * qhi:.1f}% of q's "
              f"pieces, {100 * hlo:.1f}-{100 * hhi:.1f}% of the prompt's Hebrew pieces"
              + (f"; v9-count on he-IL test {100 * b['share_all_pieces']:.1f}% of all pieces, "
                 f"{100 * b['share_of_hebrew_pieces']:.1f}% of its Hebrew pieces" if b else ""))
        return 1
    print("NOT REPRODUCED: the shares agree at the report's precision")
    return 0


if __name__ == "__main__":
    sys.exit(main())
