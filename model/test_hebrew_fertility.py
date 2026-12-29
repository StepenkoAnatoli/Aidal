"""Hebrew fertility measurement (hebrew_fertility.py), offline on made-up text. Needs sentencepiece."""
import hashlib
import itertools
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import sentencepiece as spm
except ImportError:
    spm = None

import build_v9_english as b
import hebrew_fertility as hf
from test_hebrew_router_baseline import fake_massive, rewritten_between_reads

EN = ["Customer: my order did not arrive and I would like a refund please",
      "Agent: I am sorry to hear that, could you give me the order number",
      "User: how do I keep bread fresh for longer\nAidal: keep it in a cloth bag",
      "It was a dark and stormy night; the rain fell in torrents, except at occasional intervals."]
HE_WORDS = ["שלום", "תזכיר", "לי", "מחר", "בבוקר", "לקנות", "חלב", "מה", "מזג", "האוויר", "היום", "בתל", "אביב",
            "תדליק", "את", "האור", "בסלון", "תכבה", "המוזיקה", "תשמיע", "שיר", "של", "אריק", "איינשטיין"]


def hebrew_lines(n):
    words = itertools.cycle(HE_WORDS)
    return [" ".join(next(words) for _ in range(3 + i % 5)) for i in range(n)]


def english_lines(n):
    return [f"{EN[i % len(EN)]} number {i} of {n}" for i in range(n)]


def massive(n=60):
    he, en = hebrew_lines(n), english_lines(n)
    parts = ["train"] * (n - 20) + ["dev"] * 10 + ["test"] * 10
    return {"he-IL": [dict(id=str(i), partition=p, scenario="alarm", intent="alarm_set", utt=u)
                      for i, (p, u) in enumerate(zip(parts, he))],
            "en-US": [dict(id=str(i), partition=p, scenario="alarm", intent="alarm_set", utt=u)
                      for i, (p, u) in enumerate(zip(parts, en))]}


def corpus(path, n=200):
    with open(path, "w", encoding="utf-8") as f:
        for i, text in enumerate(english_lines(n)):
            f.write(json.dumps({"id": f"x:{i}", "source": "abcd-v9", "text": text + "\n<|end|>"}) + "\n")
    return path


@unittest.skipUnless(spm, "sentencepiece not installed")
class HebrewFertilityTests(unittest.TestCase):
    def test_same_recipe_as_the_v9_counting_tokenizer(self):
        # the candidates must be trained exactly as build_v9_english.py tokens trains the v9 counting tokenizer: the
        # same arguments to SentencePieceTrainer.train but the file names (break test of 58ca942, H8: an option
        # outside settings() that leaves this English text alone, normalization_rule_name for one, is caught too)
        calls, real = [], spm.SentencePieceTrainer.train

        def record(*a, **k):
            calls.append((a, {n: v for n, v in k.items() if n not in ("input", "model_prefix")}))
            return real(*a, **k)
        with tempfile.TemporaryDirectory() as tmp, patch.object(spm.SentencePieceTrainer, "train", record):
            tmp = Path(tmp)
            corpus(tmp / "corpus.records.jsonl")
            (tmp / "counts.json").write_text("{}", encoding="utf-8")
            theirs = b.tokens(tmp, vocab=400)["tokenizer"]
            rows = [json.loads(l) for l in (tmp / "corpus.records.jsonl").read_text(encoding="utf-8").splitlines()]
            ours = hf.train([b.clean(r["text"]) for r in rows], tmp / "ours", 400)
        self.assertEqual(theirs["settings"], hf.settings(400))
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[1], calls[0])
        self.assertEqual(theirs["vocab_sha256"], ours["vocab_sha256"])

    def test_counts_words_tokens_and_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec = hf.train(english_lines(300), Path(tmp) / "en", 400)
            sp = spm.SentencePieceProcessor(model_file=str(Path(tmp) / rec["model"]))
            he = hf.fertility(sp, ["שלום לכם", "מה שלומך היום"])
            en = hf.fertility(sp, ["my order did not arrive"])
            encoded = [len(sp.encode(t)) for t in ("שלום לכם", "מה שלומך היום", "my order did not arrive")]
        self.assertEqual((he["utterances"], he["words"], he["characters"]), (2, 5, 21))
        self.assertGreater(he["byte_fallback_share"], 0.8)  # an English-only tokenizer spells Hebrew in bytes
        self.assertGreater(he["tokens_per_word"], 4)
        self.assertEqual(en["byte_fallback_share"], 0.0)
        self.assertEqual(en["tokens"], round(en["tokens_per_word"] * 5))
        # break test of 204506d, R2: tokens are len(sp.encode(utt)), with no BOS or EOS added
        self.assertEqual((he["tokens"], en["tokens"]), (encoded[0] + encoded[1], encoded[2]))

    def test_candidates_mix_and_control_share_one_english_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            data = massive(400)
            m = hf.candidates(data, corpus(tmp / "c.jsonl", 600), tmp / "out", sizes=(450,), shares=(25,), full=())
            mix, ctl = m["tokenizers"]["mix-he25-v450"], m["tokenizers"]["en-only-he25-v450"]
            self.assertEqual(mix["english_characters"], ctl["english_characters"])
            self.assertAlmostEqual(mix["hebrew_share"], 0.25, delta=0.01)
            self.assertEqual(ctl["hebrew_share"], 0.0)
            measured = hf.measure(data, {n: (tmp / "out" / r["model"], r) for n, r in m["tokenizers"].items()})
        he_mix = measured["mix-he25-v450"]["by_locale"]["he-IL"]["test"]
        he_ctl = measured["en-only-he25-v450"]["by_locale"]["he-IL"]["test"]
        self.assertLess(he_mix["byte_fallback_share"], 0.05)
        self.assertGreater(he_ctl["byte_fallback_share"], 0.8)
        self.assertLess(he_mix["tokens_per_word"], he_ctl["tokens_per_word"])
        self.assertEqual(measured["en-only-he25-v450"]["hebrew_letters_as_pieces"], 0)
        self.assertGreater(measured["mix-he25-v450"]["hebrew_letters_as_pieces"], 10)
        self.assertEqual(mix["hebrew_block_characters_in_english"], 0)
        self.assertIn("test split", hf.table({"tokenizers": measured}))

    def test_measure_publishes_the_file_it_measured(self):
        # break test of 58ca942, H2: the vocabulary hash and size are the measured model file's, not copied from the
        # training record, and a model file whose hash is not the recorded one is refused. Break test of 11be2f7, T7:
        # each split's tokens are len(encode(utt)) on a plain processor, no BOS or EOS, from the processor measure()
        # itself builds (the one that made fertility.json)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            a, b = hf.train(english_lines(300), tmp / "a", 400), hf.train(english_lines(300), tmp / "b", 420)
            data = massive()
            row = hf.measure(data, {"a": (tmp / "a.model", {"vocab_size": 1, "note": "kept"})})["a"]
            plain = spm.SentencePieceProcessor(model_file=str(tmp / "a.model"))
            encoded = {(loc, s): sum(len(plain.encode(u)) for u in hf.utterances(data[loc], s))
                       for loc in hf.LOCALES for s in hf.SPLITS}
            self.assertEqual({(loc, s): row["by_locale"][loc][s]["tokens"] for loc in hf.LOCALES for s in hf.SPLITS},
                             encoded)
            self.assertEqual((row["vocab_size"], row["vocab_sha256"], row["note"]), (400, a["vocab_sha256"], "kept"))
            with self.assertRaises(SystemExit):  # b's record, a's file: a copied or replaced model
                hf.measure(massive(), {"b": (tmp / "a.model", b)})

    def test_a_second_run_of_the_same_candidate_in_the_folder_is_stopped(self):
        # break test of 204506d, R4: a second run training the same candidate in the same --out while the first
        # trained rewrote the first one's training text and model, and removed the text before the first hashed it.
        # Break test of 11be2f7, T1: and the model is loaded while the text is held, so another run's model written at
        # the path as soon as the text is removed is not the one recorded (with the load after the finally, it was)
        real, mine, remove_own = spm.SentencePieceTrainer.train, [], hf.remove_own

        def first(*a, **k):
            real(*a, **k)
            if not mine:
                mine.append(hf.vocab_sha256(spm.SentencePieceProcessor(model_file=f"{k['model_prefix']}.model")))
                candidate = Path(k["input"].removesuffix(".input.txt"))  # not the model prefix, which is this run's
                with self.assertRaisesRegex(SystemExit, "another run is training"):  # own (break test of b087881, T2)
                    hf.train(english_lines(250) + hebrew_lines(50), candidate, 420)
        with tempfile.TemporaryDirectory() as tmp:  # another run's model, made beforehand
            hf.train(english_lines(250), Path(tmp) / "o", 420)
            other = (Path(tmp) / "o.model").read_bytes()

        def removed_then_replaced(path, made, *failure):  # that run's model lands at the path once the text is gone
            remove_own(path, made, *failure)  # failure: break test of b087881, T1
            (path.parent / "x.model").write_bytes(other)
        lines = english_lines(300)
        with tempfile.TemporaryDirectory() as tmp, patch.object(spm.SentencePieceTrainer, "train", first), \
                patch.object(hf, "remove_own", removed_then_replaced):
            rec = hf.train(lines, Path(tmp) / "x", 400)
            left = sorted(p.name for p in Path(tmp).iterdir())
            replaced = hf.vocab_sha256(spm.SentencePieceProcessor(model_file=str(Path(tmp) / "x.model")))
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "t").write_text("\n".join(lines) + "\n", encoding="utf-8")
            given = hf.sha256(Path(tmp) / "t")
        self.assertEqual((rec["training_text_sha256"], rec["vocab_sha256"]), (given, mine[0]))
        self.assertNotEqual(replaced, mine[0])  # the other model did land there: a load after the removal records it
        self.assertEqual(left, ["x.model", "x.vocab"])

    def test_a_text_removed_during_the_training_stops_the_run(self):
        # break test of b087881, T1: a training text removed during the training was taken as nothing to remove, and
        # the run recorded the model at the path, which another run of the candidate, started once the text was gone,
        # had trained there in the meantime
        real, calls, other = spm.SentencePieceTrainer.train, [], []
        with self.subTest("removed, then another run"), tempfile.TemporaryDirectory() as tmp:
            def removed(*a, **k):  # this run's text removed (as the refusal's advice allows), then another run
                calls.append(k["input"])
                real(*a, **k)
                if len(calls) == 1:
                    Path(k["input"]).unlink()
                    other.append(hf.train(english_lines(250), Path(tmp) / "x", 420))
            with patch.object(spm.SentencePieceTrainer, "train", removed), \
                    self.assertRaisesRegex(SystemExit, "was removed during the training"):
                hf.train(english_lines(300), Path(tmp) / "x", 400)
            left = sorted(p.name for p in Path(tmp).iterdir())
            kept = hf.vocab_sha256(spm.SentencePieceProcessor(model_file=str(Path(tmp) / "x.model")))
            self.assertEqual(len(other), 1)  # the other run trained, and returned its record
            self.assertEqual((left, kept), (["x.model", "x.vocab"], other[0]["vocab_sha256"]))  # the other run's

        def removed_then_failed(*a, **k):
            Path(k["input"]).unlink()
            raise RuntimeError("Internal: a made-up trainer error")
        with self.subTest("removed, then the training fails"), tempfile.TemporaryDirectory() as tmp, \
                patch.object(spm.SentencePieceTrainer, "train", removed_then_failed):
            with self.assertRaisesRegex(SystemExit, "was removed during the training") as stop:
                hf.train(english_lines(300), Path(tmp) / "x", 400)
            self.assertIsInstance(stop.exception.__cause__, RuntimeError)  # the training's error, kept as the cause

    def test_the_run_hashes_and_removes_its_own_training_text(self):
        # break test of 11be2f7, T2: the text was hashed, and removed, by its path after the run had closed it: a
        # file rewritten at the path during the training was hashed as this run's text, and a file another run made
        # there after this run's was removed (on a refusal's advice) was removed while that run trained on it
        real, lines = spm.SentencePieceTrainer.train, english_lines(300)

        def rewrite(*a, **k):  # the same file, other bytes: the run stops, and keeps neither the text nor the model
            real(*a, **k)  # (break test of b087881, T4; it recorded the hash of the bytes this run wrote)
            Path(k["input"]).write_text("other\n", encoding="utf-8")

        def replace(*a, **k):  # another file at the path once this run's is removed: it is left, and the run stops
            real(*a, **k)
            Path(k["input"]).unlink()
            Path(k["input"]).write_text("other\n", encoding="utf-8")
        with self.subTest("the same file, rewritten"), tempfile.TemporaryDirectory() as tmp, \
                patch.object(spm.SentencePieceTrainer, "train", rewrite):
            with self.assertRaisesRegex(SystemExit, "was rewritten during the training"):
                hf.train(lines, Path(tmp) / "x", 400)
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), [])
        with self.subTest("another file at the path"), tempfile.TemporaryDirectory() as tmp, \
                patch.object(spm.SentencePieceTrainer, "train", replace):
            with self.assertRaisesRegex(SystemExit, "is not the file this run wrote"):
                hf.train(lines, Path(tmp) / "x", 400)
            self.assertEqual((Path(tmp) / "x.input.txt").read_text(encoding="utf-8"), "other\n")

    def test_a_text_rewritten_during_the_training_stops_the_run(self):
        # break test of b087881, T4: the record's training_text_sha256 is of the bytes written, and a text rewritten
        # in place before the trainer read it gave a model of other bytes under that hash, with no stop
        real = spm.SentencePieceTrainer.train

        def rewritten(*a, **k):  # in place (the same file), before the trainer reads it
            Path(k["input"]).write_text("\n".join(english_lines(250)) + "\n", encoding="utf-8")
            real(*a, **k)
        with tempfile.TemporaryDirectory() as tmp, patch.object(spm.SentencePieceTrainer, "train", rewritten):
            with self.assertRaisesRegex(SystemExit, "was rewritten during the training"):
                hf.train(english_lines(300), Path(tmp) / "x", 400)
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), [])  # neither the text nor the model

    def test_the_run_records_the_model_its_own_trainer_wrote(self):
        # break test of b087881, T2: the model was trained to the candidate's name and loaded from there, so another
        # run's model written there between this run's training and its load (a run of the candidate whose text was
        # removed, still training) was recorded as this run's
        real, lines = spm.SentencePieceTrainer.train, english_lines(300)
        with tempfile.TemporaryDirectory() as tmp:
            mine = hf.train(lines, Path(tmp) / "a", 400)["vocab_sha256"]  # this run's model, trained alone
            hf.train(english_lines(250), Path(tmp) / "o", 420)
            other = (Path(tmp) / "o.model").read_bytes()  # the other run's
        with tempfile.TemporaryDirectory() as tmp:
            def other_lands(*a, **k):  # the other run's trainer writes the candidate's model after this run's
                real(*a, **k)
                (Path(tmp) / "x.model").write_bytes(other)
            with patch.object(spm.SentencePieceTrainer, "train", other_lands):
                rec = hf.train(lines, Path(tmp) / "x", 400)
            kept = hf.vocab_sha256(spm.SentencePieceProcessor(model_file=str(Path(tmp) / "x.model")))
            left = sorted(p.name for p in Path(tmp).iterdir())
        self.assertEqual((rec["vocab_size"], rec["vocab_sha256"]), (400, mine))
        self.assertEqual((kept, left), (mine, ["x.model", "x.vocab"]))  # moved into place, over the other model

    def test_the_refusal_does_not_say_an_english_only_leftover_holds_he_il_train(self):
        # break test of 11be2f7, T3: the refusal said every leftover training text holds MASSIVE he-IL train; an
        # en-only-* candidate's holds its English sample alone
        with tempfile.TemporaryDirectory() as tmp:
            prefix = Path(tmp) / "en-only-he25-v450"
            Path(f"{prefix}.input.txt").write_text("\n".join(english_lines(10)) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "exists") as stop:
                hf.train(english_lines(10), prefix, 450)
        self.assertNotRegex(str(stop.exception), r"\bholds MASSIVE he-IL train")
        self.assertIn("may hold MASSIVE he-IL train", str(stop.exception))

    def test_a_failed_training_leaves_no_training_text(self):
        # break test of 58ca942, H10: a vocabulary larger than the text supports is recorded as failed, for the
        # full-corpus candidate too, and the training text (English plus he-IL train) is not left in --out
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            data, c = massive(400), corpus(tmp / "c.jsonl", 600)
            m = hf.candidates(data, c, tmp / "out", sizes=(5000,), shares=(25,), full=())
            self.assertEqual(sorted(n for n, r in m["tokenizers"].items() if "failed" in r),
                             ["en-only-he25-v5000", "mix-he25-v5000"])
            self.assertEqual(sorted(p.name for p in (tmp / "out").glob("*.input.txt")), [])
            try:
                m = hf.candidates(data, c, tmp / "full", sizes=(), shares=(), full=(5000,))
            except RuntimeError as e:
                self.fail(f"the full-corpus candidate's failure was not recorded: {e}")
            self.assertIn("failed", m["tokenizers"]["v9-plus-he-train-v5000"])
            self.assertTrue((tmp / "full" / "candidates.json").exists())
            self.assertEqual(sorted(p.name for p in (tmp / "full").glob("*.input.txt")), [])

    def test_only_the_vocabulary_size_error_is_recorded_as_failed(self):
        def other(*a, **k):
            raise RuntimeError("Internal: a made-up trainer error")
        with tempfile.TemporaryDirectory() as tmp, patch.object(spm.SentencePieceTrainer, "train", other):
            tmp = Path(tmp)
            with self.assertRaises(RuntimeError):
                hf.candidates(massive(400), corpus(tmp / "c.jsonl", 600), tmp / "out", sizes=(450,), shares=(25,),
                              full=())
            self.assertEqual(sorted(p.name for p in (tmp / "out").glob("*.input.txt")), [])

    def test_refuses_other_files_and_unparallel_locales(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data").mkdir()
            for name in hf.FILES:
                (root / name).write_text("{}\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                hf.load_massive(root)
            (root / "data" / "he-IL.jsonl").write_text(json.dumps(dict(
                id="1", partition="test", scenario="alarm", intent="alarm_set", utt="x")) + "\n", encoding="utf-8")
            (root / "data" / "en-US.jsonl").write_text(json.dumps(dict(
                id="1", partition="train", scenario="alarm", intent="alarm_set", utt="x")) + "\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                hf.load_massive(root, check=False)


    def test_load_massive_parses_the_bytes_it_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hashes = fake_massive(root)
            for loc in hf.LOCALES:
                path = root / "data" / f"{loc}.jsonl"
                first = path.read_bytes()
                rows = [json.loads(line) for line in first.decode("utf-8").splitlines()]
                later = "".join(json.dumps(dict(r, utt="qq zz")) + "\n" for r in rows).encode()  # ids unchanged
                seen = []
                with patch.dict(hf.FILES, hashes), rewritten_between_reads(path, first, later, seen):
                    got = hf.load_massive(root)[loc]
                self.assertTrue(seen, f"the seam saw no open of {loc}.jsonl: it did not engage")  # 11be2f7, T8
                self.assertEqual([r["utt"] for r in got], [r["utt"] for r in rows], loc)

    def test_candidates_record_the_hash_of_the_corpus_they_trained_on(self):
        trained = []

        def train(lines, prefix, vocab):
            trained.append(lines)
            return {"model": f"{Path(prefix).name}.model", "vocab_size": vocab}
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            path = corpus(tmp / "c.jsonl", 600)
            first = path.read_bytes()
            later = "".join(json.dumps(dict(r, text="zqzq " + r["text"])) + "\n"
                            for r in map(json.loads, first.decode("utf-8").splitlines())).encode()
            seen = []
            with patch.object(hf, "train", train), rewritten_between_reads(path, first, later, seen):
                m = hf.candidates(massive(400), path, tmp / "out", sizes=(450,), shares=(25,), full=(450,))
        self.assertTrue(seen, "the seam saw no open of the corpus: it did not engage")  # break test of 11be2f7, T8
        self.assertEqual(len(trained), 3)
        self.assertFalse(any("zqzq" in line for lines in trained for line in lines))  # trained on the first version
        self.assertEqual(m["corpus_sha256"], hashlib.sha256(first).hexdigest())

class CountingContractTests(unittest.TestCase):
    """break test of 204506d, R2: the context boundary and the cost table's change, without sentencepiece"""

    def test_an_utterance_of_256_tokens_is_not_over_the_context(self):
        class Pieces:  # n pieces for the text "n", none of them a byte or an unknown piece
            def encode(self, text):
                return [7] * int(text)
            is_byte = is_unknown = staticmethod(lambda i: False)
        row = hf.fertility(Pieces(), ["256", "257"])
        self.assertEqual((row["tokens"], row["over_256_tokens"], row["max_tokens"]), (513, 1, 257))

    def test_the_cost_tables_change_is_against_the_english_only_control(self):
        def row(tokens):
            split = dict(tokens=tokens, tokens_per_word=1.0, characters_per_token=1.0, byte_fallback_share=0.0)
            return {"vocab_size": 8000, "hebrew_share": 0.25, "hebrew_letters_as_pieces": 27,
                    "by_locale": {loc: {s: split for s in hf.SPLITS} for loc in hf.LOCALES},
                    "hebrew_over_english_tokens": {s: 1.0 for s in hf.SPLITS}}
        out = hf.table({"tokenizers": {"mix-he25-v8000": row(105), "en-only-he25-v8000": row(100)}})
        self.assertIn("| 8,000 | 25% | 1.0 | 1.0 | +5.0% |", out)

    def test_the_share_column_says_whose_share_it_is(self):
        # break test of 11be2f7, T5: the column was headed "Hebrew share of training characters", but it holds the
        # he-IL utterances' share, which candidates() records as 0.0 for an en-only control whatever Hebrew-block
        # characters its English has; the cost table's share column holds SHARES, the target each mix is named
        # by (mix-he50-v16000 measured 49.7%), so it says so
        split = dict(tokens=100, tokens_per_word=1.0, characters_per_token=1.0, byte_fallback_share=0.0)
        row = {"vocab_size": 8000, "hebrew_share": 0.0, "hebrew_letters_as_pieces": 7,
               "by_locale": {loc: {s: split for s in hf.SPLITS} for loc in hf.LOCALES},
               "hebrew_over_english_tokens": {s: 1.0 for s in hf.SPLITS}}
        out = hf.table({"tokenizers": {"mix-he25-v8000": dict(row, hebrew_share=0.25), "en-only-he25-v8000": row}})
        self.assertIn("| Tokenizer | Pieces | he-IL utterances' share of training characters | Hebrew letters as", out)
        self.assertIn("| Pieces | Target he-IL share (the mix's name) | English only |", out)
        self.assertIn("| 8,000 | 25% | 1.0 | 1.0 | +0.0% |", out)
        self.assertIn("| en-only-he25-v8000 | 8,000 | 0.0% |", out)
        self.assertNotIn("Hebrew share", out)


if __name__ == "__main__":
    unittest.main()
