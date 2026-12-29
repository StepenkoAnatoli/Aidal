#!/usr/bin/env python3
"""T6 (break test of 11be2f7): measure()'s identity check (vocab_sha256: piece strings and scores) leaves out piece
types and trainer_spec (byte_fallback among them), though its docstring names only the normalizer as outside it.

Usage: python3 -I ce_t6_model_identity.py TREE

Trains a 400-piece model on made-up English (hf.train), then writes edited copies of the model file with
sentencepiece_model_pb2 (protobuf): byte_fallback off, a byte piece set to NORMAL, the busiest en-US piece set to
UNUSED or USER_DEFINED, treat_whitespace_as_suffix on (no piece string or score changed). Each copy is measured
with the original record. Controls: an unedited re-serialization (same figures), and a copy with one piece string
changed (refused). REPRODUCED: an edited file is measured under the record, with the same vocab_sha256 and
different figures. Made-up text only; temporary directories only.

Adapted for the fix of T6 (break test of 11be2f7), which states the limit in measure()'s docstring and changes no
code: the original tests the behaviour only, which a docstring cannot change. As ce_r10 did for R10 (break test of
204506d), this copy also reads measure()'s docstring: the edited files measured under the record are NOT REPRODUCED
when it says the hash leaves out the trainer spec and the piece types as well as the normalizer, and REPRODUCED as
before when it does not."""
import itertools
import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "model"))
import sentencepiece as spm  # noqa: E402
from sentencepiece import sentencepiece_model_pb2 as pb  # noqa: E402
import hebrew_fertility as hf  # noqa: E402

EN = ["Customer: my order did not arrive and I would like a refund please",
      "Agent: I am sorry to hear that, could you give me the order number",
      "It was a dark and stormy night; the rain fell in torrents, except at occasional intervals."]
HE = ["שלום", "תזכיר", "לי", "מחר", "בבוקר", "לקנות", "חלב", "מה", "מזג", "האוויר", "היום", "תדליק", "את", "האור"]


def english_lines(n):
    return [f"{EN[i % len(EN)]} number {i} of {n}" for i in range(n)]


def massive(n=60):
    w = itertools.cycle(HE)
    he = [" ".join(next(w) for _ in range(3 + i % 5)) for i in range(n)]
    parts = ["train"] * (n - 20) + ["dev"] * 10 + ["test"] * 10
    return {loc: [dict(id=str(i), partition=p, scenario="alarm", intent="alarm_set", utt=u)
                  for i, (p, u) in enumerate(zip(parts, txt))] for loc, txt in (("he-IL", he), ("en-US", english_lines(n)))}


def edited(src, dst, edit):
    m = pb.ModelProto()
    m.ParseFromString(Path(src).read_bytes())
    edit(m)
    Path(dst).write_bytes(m.SerializeToString())
    return dst


def piece_index(m, name):
    return next(i for i, p in enumerate(m.pieces) if p.piece == name)


def main():
    data = massive()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        rec = hf.train(english_lines(300), tmp / "a", 400)
        a = tmp / "a.model"
        sp = spm.SentencePieceProcessor(model_file=str(a))
        en_test = hf.utterances(data["en-US"], "test")
        # the normal piece the en-US test text uses most: its type is changed, its string and score are not
        counts = {}
        for t in en_test:
            for i in sp.encode(t):
                if not (sp.is_byte(i) or sp.is_control(i) or sp.is_unknown(i)):
                    counts[i] = counts.get(i, 0) + 1
        busy = sp.id_to_piece(max(counts, key=counts.get))
        PT = pb.ModelProto.SentencePiece

        def set_type(name, t):
            def edit(m):
                m.pieces[piece_index(m, name)].type = t
            return edit

        def spec(field, value):
            def edit(m):
                setattr(m.trainer_spec, field, value)
            return edit

        def rename(m):
            m.pieces[piece_index(m, busy)].piece = busy + "x"
        variants = {"same": lambda m: None,
                    "trainer_spec.byte_fallback=False": spec("byte_fallback", False),
                    "byte piece <0xD7> type NORMAL": set_type("<0xD7>", PT.NORMAL),
                    "busiest piece type UNUSED": set_type(busy, PT.UNUSED),
                    "busiest piece type USER_DEFINED": set_type(busy, PT.USER_DEFINED),
                    "trainer_spec.treat_whitespace_as_suffix=True": spec("treat_whitespace_as_suffix", True)}
        rows = {}
        for k, edit in [("original", None), *variants.items()]:
            path = a if edit is None else edited(a, tmp / f"v{len(rows)}.model", edit)
            try:
                r = hf.measure(data, {k: (path, rec)})[k]
            except SystemExit:
                rows[k] = {"outcome": "refused by measure (SystemExit)"}
            except RuntimeError as e:
                rows[k] = {"outcome": "refused by sentencepiece's loader: " + str(e).splitlines()[0][:90]}
            else:
                he, en = r["by_locale"]["he-IL"]["test"], r["by_locale"]["en-US"]["test"]
                rows[k] = {"outcome": "measured", "vocab_sha256_is_record": r["vocab_sha256"] == rec["vocab_sha256"],
                           "he_tokens": he["tokens"], "he_byte_fallback_share": he["byte_fallback_share"],
                           "he_unknown_share": he["unknown_share"], "en_tokens": en["tokens"],
                           "file_differs": path.read_bytes() != a.read_bytes()}
            print(k, rows[k])
        try:
            hf.measure(data, {"renamed": (edited(a, tmp / "renamed.model", rename), rec)})
            refused = False
        except SystemExit:
            refused = True
        print("control, busiest piece's string changed: refused by measure =", refused)
    o = rows["original"]
    same = rows["same"]
    figs = ("he_tokens", "he_byte_fallback_share", "he_unknown_share", "en_tokens")
    if not (refused and same["outcome"] == "measured" and all(same[f] == o[f] for f in figs)
            and o["he_byte_fallback_share"] > 0.5):
        print("PROBE DEFECT: the controls do not hold (refusal of a changed piece string, or an unedited copy)")
        return 2
    hits = [k for k, v in rows.items() if k not in ("original", "same") and v["outcome"] == "measured"
            and v["vocab_sha256_is_record"] and v["file_differs"] and any(v[f] != o[f] for f in figs)]
    doc = " ".join((hf.measure.__doc__ or "").split()).lower()
    states_limit = all(w in doc for w in ("normaliz", "trainer spec", "piece type"))
    print("measure()'s docstring names the normalizer, the trainer spec and the piece types:", states_limit)
    if hits and states_limit:
        print("NOT REPRODUCED: model files that differ outside the pieces and scores are measured under the record, "
              "as the docstring now says they can be: " + "; ".join(
                  f"{k}: " + ", ".join(f"{f} {o[f]}->{rows[k][f]}" for f in figs if rows[k][f] != o[f]) for k in hits))
        return 0
    if hits:
        print("REPRODUCED: model files that differ outside the normalizer are measured under the record with the "
              "same vocab_sha256 and other figures: " + "; ".join(
                  f"{k}: " + ", ".join(f"{f} {o[f]}->{rows[k][f]}" for f in figs if rows[k][f] != o[f]) for k in hits))
        return 1
    print("NOT REPRODUCED: every edit outside the pieces and scores was refused or changed nothing")
    return 0


if __name__ == "__main__":
    sys.exit(main())
