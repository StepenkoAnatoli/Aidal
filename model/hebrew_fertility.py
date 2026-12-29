#!/usr/bin/env python3
"""Hebrew tokenizer fertility on MASSIVE 1.1 he-IL, with the parallel en-US utterances for comparison.

Measurement only. It trains SentencePiece tokenizers to count with, never a language model, and nothing it
makes is used for training (POLICY.md: English first, Hebrew is a later phase). MASSIVE is short
voice-assistant utterances, not the prose a corpus holds, so its figures bound corpus fertility rather than
predict it (HEBREW_FERTILITY.md).

  python3 model/hebrew_fertility.py candidates --massive DIR/1.1 --corpus corpus.records.jsonl --out DIR
      trains the candidate tokenizers with v9's counting recipe (build_v9_english.py tokens): English
      records of the v9 corpus plus MASSIVE he-IL's train split, at each vocabulary size and he-IL
      utterances' share of the training characters, and an English-only control on the same English records
  python3 model/hebrew_fertility.py measure --massive DIR/1.1 --tokenizer v9-count=PATH.model \
      --candidates DIR > model/hebrew/fertility.json
      tokens per word, characters per token and the byte-fallback and unknown shares, per locale and split
  python3 model/hebrew_fertility.py table model/hebrew/fertility.json
      the report's tables, from that file

Words are counted as build_v9_english.py counts them: runs of non-whitespace (str.split). Hebrew writes the
prefixes ו ה ב ל מ ש כ and some pronouns as part of the word, so a Hebrew word is a longer unit than an
English one and the two tokens-per-word figures are not directly comparable; the parallel utterances give
a direct one (Hebrew tokens over English tokens on the same ids). Standard library only, except sentencepiece.
"""
import argparse
import hashlib
import io
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_v9_english import clean  # noqa: E402  (the text the v9 counting tokenizer is trained on)

LOCALES = ("he-IL", "en-US")
SPLITS = ("train", "dev", "test")
# MASSIVE 1.1 as downloaded on 27 December 2026 from the URL in github.com/alexa/massive's README
ARCHIVE_URL = "https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz"
FILES = {"LICENSE": "c2e6ea015269147de02117ebdd91f30ef09831251f5345fa8365273b1db1d435",
         "NOTICE.md": "b90534ccd20c6f0e1e5239567af0d150496339542b75a15bfbc3e1e737593ddb",
         "data/he-IL.jsonl": "21190f24f5f067f11a33fc23d5cd524ae5df6443255252365fb19e74e4a00e13",
         "data/en-US.jsonl": "c70f75c6a543a26e249ec383df67733ad9b1066f6c0406c2e04a3f03356e407e"}
ARCHIVE_SHA256 = "4cba5faa11c71437928e17cb1b9b3d8b8e727e7ea363a3a9a8045e19c0491577"
LETTERS = "".join(map(chr, range(0x05D0, 0x05EB)))  # the 27 Hebrew letters, final forms included
SIZES = (6000, 8000, 12000, 16000)
SHARES = (10, 25, 50)  # he-IL utterances' per cent of the training characters (their spaces included)
CTX = 256  # Aidal's context


def settings(vocab):
    """build_v9_english.tokens()'s settings: every line, in file order (test_hebrew_fertility checks they match)."""
    return dict(vocab_size=vocab, model_type="bpe", character_coverage=0.9995, byte_fallback=True,
                user_defined_symbols=["<|end|>"], input_sentence_size=0, shuffle_input_sentence=False,
                max_sentence_length=1 << 16)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def vocab_sha256(sp):
    """The hash build_v9_english.tokens() records: of the pieces and scores, not the model file."""
    return hashlib.sha256(json.dumps([(sp.id_to_piece(i), sp.get_score(i))
                                      for i in range(sp.get_piece_size())]).encode()).hexdigest()


def check_files(root, names=tuple(FILES)):
    """Refuse MASSIVE files that are not the recorded ones."""
    for name in names:
        got = sha256(Path(root) / name)
        if got != FILES[name]:
            raise SystemExit(f"Stop: {Path(root) / name} has sha256 {got}, not the recorded {FILES[name]}")


def checked_bytes(root, name):
    """A MASSIVE file's bytes, read once and refused unless they are the recorded ones: the bytes checked are the
    bytes used."""
    raw = (Path(root) / name).read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != FILES[name]:
        raise SystemExit(f"Stop: {Path(root) / name} has sha256 {got}, not the recorded {FILES[name]}")
    return raw


def load_massive(root, check=True):
    """{locale: [row]} with id, partition, scenario, intent and utt, every split's text included: the fertility
    measurement reads the test split on purpose. The router reads MASSIVE through its own loader
    (hebrew_router_baseline.load_rows), which keeps no test text. Refuses files that are not the recorded ones."""
    root = Path(root)
    if check:
        check_files(root, ("LICENSE", "NOTICE.md"))
    raw = {loc: checked_bytes(root, f"data/{loc}.jsonl") if check else (root / "data" / f"{loc}.jsonl").read_bytes()
           for loc in LOCALES}  # each read once, in FILES order: the bytes checked are the bytes parsed
    out = {}
    for loc in LOCALES:
        with io.TextIOWrapper(io.BytesIO(raw.pop(loc)), encoding="utf-8") as f:  # the lines open() would give
            out[loc] = [{k: r[k] for k in ("id", "partition", "scenario", "intent", "utt")}
                        for r in map(json.loads, filter(str.strip, f))]
    ids = {loc: [(r["id"], r["partition"], r["intent"]) for r in sorted(rows, key=lambda r: r["id"])]
           for loc, rows in out.items()}
    if ids["he-IL"] != ids["en-US"]:
        raise SystemExit("Stop: he-IL and en-US are not parallel (id, partition and intent must match)")
    return out


def utterances(rows, split):
    return [r["utt"] for r in sorted(rows, key=lambda r: int(r["id"]) if r["id"].isdigit() else r["id"])
            if r["partition"] == split]


def english_records(raw):
    """The v9 corpus's records, from the corpus file's bytes, as the counting tokenizer sees them (clean text), in
    sha256-of-id order, so any prefix is a spread over every source and a smaller sample is part of a larger one."""
    with io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8") as f:  # the lines open() would give
        rows = [json.loads(line) for line in f if line.strip()]
    rows.sort(key=lambda r: hashlib.sha256(r["id"].encode()).hexdigest())
    return [clean(r["text"]) for r in rows]


def hebrew_block(lines):
    """Characters of the Hebrew Unicode block (letters, points, punctuation) in the text."""
    return sum(1 for line in lines for ch in line if "\u0590" <= ch <= "\u05ff")


def english_sample(lines, chars):
    out, n = [], 0
    for line in lines:
        if n >= chars:
            break
        out.append(line)
        n += len(line)
    return out


def not_own(path, made):
    """None if the path still names the file this run made (made: that file's os.fstat, taken while it is open, so
    that no other file can have its st_dev and st_ino), else why not, as the stop's message: this run's text was
    removed during the training, and another run's can be there now (break test of 11be2f7, T2), or the path names
    nothing, and another run of this candidate may have trained in this folder since (break test of b087881, T1). The
    check is kept apart so that train() can make it before it moves its model into place (break test of b087881,
    T2)."""
    try:
        now = os.stat(path)
    except FileNotFoundError:  # break test of b087881, T1
        return (f"Stop: {path} was removed during the training: another run may have trained this candidate in this "
                "folder since, so this run's model is not recorded, and this run stops")
    if (now.st_dev, now.st_ino) != (made.st_dev, made.st_ino):
        return (f"Stop: {path} is not the file this run wrote: that one was removed during the training, and another "
                "file, perhaps another run's text, is there now. It is left as it is, and this run stops")
    return None


def remove_own(path, made, failure=None):
    """Remove the training text at path if the path still names the file this run made (not_own). Otherwise leave
    what is there and stop, as train_or_failed stops at every failure but the vocabulary size: the run's model is
    not recorded (break test of 11be2f7, T2, and of b087881, T1). failure is the error on its way when train()'s
    finally calls this: a stop keeps it as its cause. The check and the removal are two calls: a file put at the path
    between them is removed."""
    why = not_own(path, made)
    if why is not None:
        raise SystemExit(why) from failure
    path.unlink()


def train(lines, prefix, vocab):
    import sentencepiece as spm
    text = Path(f"{prefix}.input.txt")
    own = f"{prefix}.run-{os.urandom(8).hex()}"  # this run's own model prefix in the folder: the model is trained,
    # loaded and hashed there, and moved to the candidate's name only while the text is still this run's, so that
    # another run's model written at that name is not the one recorded (break test of b087881, T2)
    data = ("\n".join(lines) + "\n").encode("utf-8")  # the bytes written, and hashed (break test of 11be2f7, T2)
    try:  # made here or refused, so that a second run training this candidate in this folder cannot rewrite or
        f = open(text, "xb+")  # remove it (break test of 204506d, R4); "+": read back after the training (break
        # test of b087881, T4)
    except FileExistsError:  # what the text may hold, not what it holds (break test of 11be2f7, T3)
        raise SystemExit(f"Stop: {text} exists: another run is training {Path(prefix).name} in this folder, or a run "
                         "that was killed left it (it may hold MASSIVE he-IL train: a mix-* or v9-plus-* candidate's "
                         "does, an en-only-* candidate's does not); remove it if no other run uses the "
                         "folder") from None
    failure = None  # the error on its way, if any: the cause of a stop in the finally (break test of b087881, T1)
    try:  # the training text may hold MASSIVE text (a mix-* or v9-plus-* candidate's holds he-IL train, an en-only-*
        # candidate's does not; break test of 11be2f7, T3): it is removed whether the training succeeds or fails, but
        # not if the process ends without running Python's finally: if it is killed (SIGKILL, as the OOM killer
        # sends, or SIGTERM with no handler), or if SentencePiece aborts natively on an uncaught C++ exception (as
        # under a memory or thread limit; break test of 11be2f7, T4). The next run of this candidate in the folder
        # then stops at it (break test of 204506d, R3). Such an end also leaves this run's own model files,
        # {prefix}.run-<hex>.model and .vocab, which the finally removes on every failure (break test of b087881, T2)
        f.write(data)
        f.flush()  # all of it in the file before the trainer reads it; f stays open until the text is removed
        digest = hashlib.sha256(data).hexdigest()  # of the bytes written, not of the file the path names after the
        del data  # training, which can be another run's (break test of 11be2f7, T2); not kept through the training
        spm.SentencePieceTrainer.train(input=str(text), model_prefix=own, minloglevel=2, **settings(vocab))
        # read back through the handle: a text rewritten in place during the training (the same file, so remove_own
        # removes it) is not the bytes hashed, and the model can be of other bytes (break test of b087881, T4). A
        # rewrite undone before the training ends is not seen
        f.seek(0)
        back = hashlib.sha256()
        for block in iter(lambda: f.read(1 << 20), b""):
            back.update(block)
        if back.hexdigest() != digest:  # the finally removes this run's model files (break test of b087881, T2)
            raise SystemExit(f"Stop: {text} was rewritten during the training: its model is neither recorded nor "
                             "kept, and this run stops")
        sp = spm.SentencePieceProcessor(model_file=f"{own}.model")  # this run's own model, whatever another run of
        # this candidate writes at the candidate's name meanwhile (break test of b087881, T2)
        rec = {"model": f"{Path(prefix).name}.model", "vocab_size": sp.get_piece_size(),
               "vocab_sha256": vocab_sha256(sp), "training_text_sha256": digest}
        # moved into place only while the text is still this run's, checked just before; otherwise remove_own stops
        # the run below and the model is not kept. The check and the moves are separate calls, as the check and the
        # removal are: a text removed between them stops the run with its model moved (break test of b087881, T2)
        if not_own(text, os.fstat(f.fileno())) is None:
            for ext in (".model", ".vocab"):
                os.replace(f"{own}{ext}", f"{prefix}{ext}")
    except BaseException as e:
        failure = e
        raise
    finally:
        for ext in (".model", ".vocab"):  # this run's own model files, if not moved: on every failure (break test
            Path(f"{own}{ext}").unlink(missing_ok=True)  # of b087881, T2)
        with f:  # closed after the check: while it is open, no other file can have its st_dev and st_ino
            remove_own(text, os.fstat(f.fileno()), failure)
    return rec


def train_or_failed(lines, prefix, vocab):
    """train(), or a failed record when sentencepiece refuses a vocabulary larger than the text supports. Any
    other error is raised."""
    try:
        return train(lines, prefix, vocab)
    except RuntimeError as e:
        if "Vocabulary size too high" not in str(e):
            raise
        return {"failed": str(e).splitlines()[0][:300]}


def candidates(massive, corpus, out, sizes=SIZES, shares=SHARES, full=(6000,)):
    """Mixes of v9 English and MASSIVE he-IL train, and English-only controls on the same English text."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    data = load_massive(massive) if not isinstance(massive, dict) else massive
    hebrew = utterances(data["he-IL"], "train")
    he_chars = sum(map(len, hebrew))
    raw = Path(corpus).read_bytes()  # read once: corpus_sha256 is the hash of the text trained on
    corpus_sha256, english = hashlib.sha256(raw).hexdigest(), english_records(raw)
    del raw  # 170 MB for the v9 corpus, not kept through the training
    manifest = {"recipe": "build_v9_english.tokens() settings, sentencepiece " + _spm_version(),
                "settings_except_vocab": {k: v for k, v in settings(0).items() if k != "vocab_size"},
                "corpus_sha256": corpus_sha256, "hebrew": "MASSIVE 1.1 he-IL train split, every utterance once",
                "hebrew_utterances": len(hebrew), "hebrew_characters": he_chars,
                "english": "v9 corpus records (clean text) in sha256-of-id order, the first that reach the share",
                "tokenizers": {}}
    for share in shares:
        sample = english_sample(english, he_chars * (100 - share) / share)
        en_chars, he_in_en = sum(map(len, sample)), hebrew_block(sample)
        for vocab in sizes:
            for name, lines in ((f"mix-he{share}-v{vocab}", sample + hebrew), (f"en-only-he{share}-v{vocab}", sample)):
                rec = train_or_failed(lines, out / name, vocab)
                rec.update(english_records=len(sample), english_characters=en_chars,
                           hebrew_block_characters_in_english=he_in_en,
                           hebrew_characters=he_chars if name.startswith("mix") else 0,
                           hebrew_share=round(he_chars / (he_chars + en_chars), 4) if name.startswith("mix") else 0.0)
                manifest["tokenizers"][name] = rec
    for vocab in full:  # the whole v9 corpus with he-IL train appended as it is (about 0.2% of the characters)
        name = f"v9-plus-he-train-v{vocab}"
        en_chars = sum(map(len, english))
        rec = train_or_failed(english + hebrew, out / name, vocab)
        rec.update(english_records=len(english), english_characters=en_chars,
                   hebrew_block_characters_in_english=hebrew_block(english), hebrew_characters=he_chars,
                   hebrew_share=round(he_chars / (he_chars + en_chars), 4))
        manifest["tokenizers"][name] = rec
    (out / "candidates.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def _spm_version():
    import sentencepiece as spm
    return spm.__version__


def fertility(sp, texts):
    ids = [sp.encode(t) for t in texts]
    flat = [i for x in ids for i in x]
    words = sum(len(t.split()) for t in texts)
    chars = sum(map(len, texts))
    n = len(flat)
    lengths = sorted(map(len, ids))
    return {"utterances": len(texts), "words": words, "characters": chars, "tokens": n,
            "tokens_per_word": round(n / words, 3), "characters_per_token": round(chars / n, 3),
            "byte_fallback_share": round(sum(map(sp.is_byte, flat)) / n, 4),
            "unknown_share": round(sum(map(sp.is_unknown, flat)) / n, 4),
            "mean_tokens": round(n / len(texts), 2), "p95_tokens": lengths[int(0.95 * (len(lengths) - 1))],
            "max_tokens": lengths[-1], "over_256_tokens": sum(x > CTX for x in lengths)}


def measure(data, tokenizers):
    """tokenizers: {name: (model path, record)}. The vocabulary size and hash are the model file's; a file whose
    hash is not its record's is refused. The hash covers the pieces and their scores, not the normalizer, the trainer
    spec or the piece types: a file with the recorded pieces and scores and another normalization rule, trainer spec
    (treat_whitespace_as_suffix, for one) or piece type (a piece made USER_DEFINED, for one) is measured under the
    record (break test of 204506d, R10, and of 11be2f7, T6; test_same_recipe_as_the_v9_counting_tokenizer checks the
    trainer options the candidates are trained with)."""
    import sentencepiece as spm
    out = {}
    for name, (path, rec) in tokenizers.items():
        sp = spm.SentencePieceProcessor(model_file=str(path))
        got = vocab_sha256(sp)
        if rec.get("vocab_sha256", got) != got:
            raise SystemExit(f"Stop: {path} has vocabulary sha256 {got}, not the recorded {rec['vocab_sha256']}")
        missing = "".join(ch for ch in LETTERS if sp.piece_to_id(ch) == sp.unk_id())
        row = {**rec, "vocab_size": sp.get_piece_size(), "vocab_sha256": got,
               "hebrew_letters_as_pieces": len(LETTERS) - len(missing), "hebrew_letters_missing": missing,
               "by_locale": {}}
        for loc in LOCALES:
            row["by_locale"][loc] = {s: fertility(sp, utterances(data[loc], s)) for s in SPLITS}
        row["hebrew_over_english_tokens"] = {
            s: round(row["by_locale"]["he-IL"][s]["tokens"] / row["by_locale"]["en-US"][s]["tokens"], 3) for s in SPLITS}
        out[name] = row
    return out


def table(result):
    """Markdown tables for HEBREW_FERTILITY.md, from measure's output."""
    lines = []
    head = ("| Tokenizer | Pieces | he-IL utterances' share of training characters | Hebrew letters as pieces | "
            "HE tokens/word | HE chars/token | HE byte fallback | EN tokens/word | EN chars/token | "
            "HE/EN tokens (same ids) |")  # the share candidates() records (break test of 11be2f7, T5)
    for split in ("test", "dev", "train"):
        lines += [f"\n{split} split\n", head, "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for name, r in result["tokenizers"].items():
            if "failed" in r:
                lines.append(f"| {name} | {r.get('vocab_size', '')} | failed: {r['failed']} | | | | | | | |")
                continue
            he, en = r["by_locale"]["he-IL"][split], r["by_locale"]["en-US"][split]
            share = r.get("hebrew_share")
            lines.append(f"| {name} | {r['vocab_size']:,} | {'' if share is None else f'{100 * share:.1f}%'} | "
                         f"{r['hebrew_letters_as_pieces']}/{len(LETTERS)} | "
                         f"{he['tokens_per_word']} | {he['characters_per_token']} | {100 * he['byte_fallback_share']:.1f}% | "
                         f"{en['tokens_per_word']} | {en['characters_per_token']} | {r['hebrew_over_english_tokens'][split]} |")
    toks = result["tokenizers"]
    lines += ["\nWhat Hebrew costs English: en-US test tokens per word, each mix against an English-only tokenizer "
              "trained on the same English text\n",
              "| Pieces | Target he-IL share (the mix's name) | English only | With Hebrew | Change |",
              "| ---: | ---: | ---: | ---: | ---: |"]  # SHARES, not the measured share (break test of 11be2f7, T5)
    for share in SHARES:
        for vocab in SIZES:
            mix, ctl = toks.get(f"mix-he{share}-v{vocab}"), toks.get(f"en-only-he{share}-v{vocab}")
            if not mix or not ctl or "failed" in mix or "failed" in ctl:
                continue
            a, b = (t["by_locale"]["en-US"]["test"]["tokens"] for t in (ctl, mix))
            lines.append(f"| {vocab:,} | {share}% | {ctl['by_locale']['en-US']['test']['tokens_per_word']} | "
                         f"{mix['by_locale']['en-US']['test']['tokens_per_word']} | {100 * (b - a) / a:+.1f}% |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    c = sub.add_parser("candidates")
    c.add_argument("--massive", required=True, help="the extracted 1.1 folder (LICENSE, NOTICE.md, data/)")
    c.add_argument("--corpus", required=True, help="v9's corpus.records.jsonl")
    c.add_argument("--out", required=True)
    m = sub.add_parser("measure")
    m.add_argument("--massive", required=True)
    m.add_argument("--tokenizer", action="append", default=[], help="NAME=PATH.model, measured first")
    m.add_argument("--candidates", help="the folder candidates wrote")
    t = sub.add_parser("table")
    t.add_argument("result")
    args = ap.parse_args()
    if args.command == "candidates":
        print(json.dumps(candidates(args.massive, args.corpus, args.out), indent=2, ensure_ascii=False))
    elif args.command == "measure":
        data = load_massive(args.massive)
        toks = {}
        for spec in args.tokenizer:
            name, _, path = spec.partition("=")
            toks[name] = (Path(path), {})
        manifest = None
        if args.candidates:
            manifest = json.loads((Path(args.candidates) / "candidates.json").read_text(encoding="utf-8"))
            for name, rec in manifest["tokenizers"].items():
                rec = {k: v for k, v in rec.items() if k not in ("model",)}
                toks[name] = (Path(args.candidates) / f"{name}.model", rec)
        result = {
            "source": {"dataset": "MASSIVE 1.1 (Amazon), CC BY 4.0", "archive": ARCHIVE_URL,
                       "archive_sha256": ARCHIVE_SHA256, "files_sha256": FILES,
                       "rows": {loc: {s: len(utterances(data[loc], s)) for s in SPLITS} for loc in LOCALES}},
            "counting": "tokens: len(sp.encode(utt)), no BOS or EOS, SentencePiece's dummy prefix included; "
                        "words: len(utt.split()); characters: len(utt), spaces included",
            "candidates": None if manifest is None else {k: v for k, v in manifest.items() if k != "tokenizers"},
            "tokenizers": {}}
        failed = {n: (p, r) for n, (p, r) in toks.items() if "failed" in r}
        result["tokenizers"] = measure(data, {n: v for n, v in toks.items() if n not in failed})
        result["tokenizers"].update({n: r for n, (p, r) in failed.items()})
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(table(json.loads(Path(args.result).read_text(encoding="utf-8"))))


if __name__ == "__main__":
    main()
