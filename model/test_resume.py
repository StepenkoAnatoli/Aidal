"""Run with python model/test_resume.py (CPU PyTorch and SentencePiece)."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

try:
    import torch
    import sentencepiece
    import train
except ModuleNotFoundError as exc:
    if exc.name not in ("torch", "sentencepiece"):
        raise
    raise unittest.SkipTest("resume integration requires torch and sentencepiece") from exc


# train.py trains only an approved run (POLICY.md); these tests approve toy runs on a toy source
from test_policy_gate import approved_toy_run, write_records


class ResumeTest(unittest.TestCase):
    def test_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            corpus = write_records(Path(tmp) / "text.jsonl")
            self.enterContext(approved_toy_run(tmp, corpus))

            def run(name, steps, *extra):
                argv = ["train.py", "--out", tmp, "--run", "test", "--name", name, "--corpus", str(corpus),
                        "--ctx", "8", "--layers", "1", "--dim", "16", "--vocab-size", "320",
                        "--steps", str(steps), *extra]
                with patch.object(sys, "argv", argv), patch("train.os.cpu_count", return_value=1):
                    train.main()
                return torch.load(Path(tmp) / (name + ".pt"), map_location="cpu", weights_only=True)

            for flags in ([], ["--muon"]):
                with self.subTest(flags=flags):
                    full = run("full", 112, *flags)
                    run("split", 37, "--schedule-steps", "112", *flags)
                    run("split", 68, "--resume", *flags)
                    resumed = run("split", 7, "--resume", *flags)
                    self.addTypeEqualityFunc(torch.Tensor, lambda a, b, msg=None: self.assertTrue(torch.equal(a, b), msg))
                    def compare(a, b):
                        if isinstance(a, dict):
                            self.assertEqual(a.keys(), b.keys())
                            for key in a:
                                compare(a[key], b[key])
                        elif isinstance(a, (list, tuple)):
                            self.assertEqual(len(a), len(b))
                            for x, y in zip(a, b):
                                compare(x, y)
                        else:
                            self.assertEqual(a, b)
                    compare(full, resumed)
                    with self.assertRaisesRegex(ValueError, "cannot change schedule"):
                        run("split", 1, "--resume", "--schedule-steps", "113", *flags)
                    with self.assertRaisesRegex(ValueError, "count mismatch"):
                        run("split", 1, "--resume", *([] if flags else ["--muon"]))
                    extended = run("split", 2, "--resume", *flags)
                    for sc in extended["schedulers"]:
                        self.assertEqual(sc["_last_lr"], [lr * 0.1 for lr in sc["base_lrs"]])


    def test_the_seed_is_an_option_and_is_recorded(self):
        # Fable's ML review of afcceff: train.py hard-coded seed 7, so run-to-run noise could not be measured
        with tempfile.TemporaryDirectory() as tmp:
            corpus = write_records(Path(tmp) / "text.jsonl")
            self.enterContext(approved_toy_run(tmp, corpus))

            def run(name, steps, *extra):
                argv = ["train.py", "--out", tmp, "--run", "test", "--name", name, "--corpus", str(corpus),
                        "--ctx", "8", "--layers", "1", "--dim", "16", "--vocab-size", "320",
                        "--steps", str(steps), *extra]
                with patch.object(sys, "argv", argv), patch("train.os.cpu_count", return_value=1):
                    train.main()
                return torch.load(Path(tmp) / (name + ".pt"), map_location="cpu", weights_only=True)

            default, seven, one = run("default", 2), run("seven", 2, "--seed", "7"), run("one", 2, "--seed", "1")
            self.assertEqual((default["seed"], seven["seed"], one["seed"]), (7, 7, 1))
            self.assertTrue(all(torch.equal(default["state"][k], seven["state"][k]) for k in default["state"]))
            self.assertFalse(all(torch.equal(default["state"][k], one["state"][k]) for k in default["state"]))
            with self.assertRaisesRegex(ValueError, "seed"):
                run("one", 1, "--resume", "--seed", "2")
            self.assertEqual(run("one", 1, "--resume", "--seed", "1")["seed"], 1)
            self.assertEqual(run("one", 1, "--resume")["seed"], 1)  # a resume keeps the run's seed

    def test_best_checkpoint_and_early_stopping(self):
        with tempfile.TemporaryDirectory() as tmp:
            corpus = write_records(Path(tmp) / "text.jsonl")
            self.enterContext(approved_toy_run(tmp, corpus))
            argv = ["train.py", "--out", tmp, "--run", "test", "--name", "early", "--corpus", str(corpus),
                    "--ctx", "8", "--layers", "1", "--dim", "16", "--vocab-size", "320",
                    "--steps", "300", "--schedule-steps", "300",
                    "--patience", "1", "--min-delta", "10"]
            with patch.object(sys, "argv", argv), patch("train.os.cpu_count", return_value=1):
                train.main()
            latest = torch.load(Path(tmp) / "early.pt", map_location="cpu", weights_only=True)
            best = torch.load(Path(tmp) / "early-best.pt", map_location="cpu", weights_only=True)
            # Scheduled evals at steps 100 and 200; the second cannot improve by
            # min-delta 10, so patience 1 stops there instead of running to 300.
            self.assertEqual(latest["step"], 200)
            self.assertTrue(latest["early_stopped"])
            self.assertEqual(best["step"], latest["best_step"])
            self.assertEqual(best["val_loss"], latest["best_val_loss"])
            # Resuming an early-stopped run is a no-op, not more training.
            argv = ["train.py", "--out", tmp, "--run", "test", "--name", "early", "--corpus", str(corpus),
                    "--ctx", "8", "--layers", "1", "--dim", "16", "--vocab-size", "320",
                    "--steps", "100", "--resume"]
            with patch.object(sys, "argv", argv), patch("train.os.cpu_count", return_value=1):
                train.main()
            again = torch.load(Path(tmp) / "early.pt", map_location="cpu", weights_only=True)
            self.assertEqual(again["step"], 200)


if __name__ == "__main__":
    unittest.main()


class CudaRngTests(unittest.TestCase):
    """GPT's review of 31921d5: a CUDA checkpoint without its CUDA random state resumed on CUDA anyway,
    so the run went on from a different random stream with no message."""

    def test_a_cuda_checkpoint_resumed_on_cuda_needs_its_cuda_state(self):
        try:
            import train
        except ImportError:
            self.skipTest("torch is not installed")
        state = object()
        self.assertIs(train.cuda_rng_to_restore({"device": "cuda", "cuda_rng": state}, "cuda"), state)
        with self.assertRaisesRegex(ValueError, "CUDA random state"):
            train.cuda_rng_to_restore({"device": "cuda"}, "cuda")
        with self.assertRaisesRegex(ValueError, "CUDA random state"):
            train.cuda_rng_to_restore({"device": "cuda", "cuda_rng": None}, "cuda")
        # nothing to restore: a CPU checkpoint, or a CUDA one resumed on the CPU (train.py warns about the device)
        self.assertIsNone(train.cuda_rng_to_restore({"device": "cpu"}, "cuda"))
        self.assertIsNone(train.cuda_rng_to_restore({}, "cuda"))
        self.assertIsNone(train.cuda_rng_to_restore({"device": "cuda"}, "cpu"))

    def test_resume_refuses_a_checkpoint_another_run_made(self):
        # GPT's review of 27eb5a4: --resume loaded <out>/<name>.pt without tying it to the approved run, so
        # weights from anywhere, with matching corpus and tokenizer hashes, could continue under a fresh approval
        with tempfile.TemporaryDirectory() as tmp:
            corpus = write_records(Path(tmp) / "text.jsonl")
            argv = lambda run, *extra: ["train.py", "--out", tmp, "--run", run, "--corpus", str(corpus), "--ctx", "8",
                                        "--layers", "1", "--dim", "16", "--vocab-size", "320", "--steps", "2", *extra]
            with approved_toy_run(tmp, corpus), patch.object(sys, "argv", argv("test")), \
                    patch("train.os.cpu_count", return_value=1):
                train.main()
            saved = torch.load(Path(tmp) / "aidal.pt", map_location="cpu", weights_only=True)
            self.assertEqual(saved["run"], "test")
            # GPT's review of 783475b: the data credits must go with the model, so they go in every checkpoint
            notice = (Path(train.__file__).with_name("DATA_NOTICE.md")).read_text(encoding="utf-8")
            self.assertEqual(saved["data_notice"], notice)
            self.assertEqual((Path(tmp) / "DATA_NOTICE.md").read_text(encoding="utf-8"), notice)
            with approved_toy_run(tmp, corpus, approval="test only: a second toy run", run="other"), \
                    patch.object(sys, "argv", argv("other", "--resume")), patch("train.os.cpu_count", return_value=1), \
                    self.assertRaises(SystemExit) as e:
                train.main()
            self.assertIn("checkpoint", str(e.exception))
            with approved_toy_run(tmp, corpus), patch.object(sys, "argv", argv("test", "--resume", "--steps", "3")), \
                    patch("train.os.cpu_count", return_value=1):
                train.main()  # the run that made it resumes it
            # --steps on a resume adds steps: 2 + 3
            self.assertEqual(torch.load(Path(tmp) / "aidal.pt", map_location="cpu", weights_only=True)["step"], 5)

    def test_the_parent_loaded_is_the_parent_checked(self):
        # Break test of 1da422d, H26: require_approved_data hashed the --finetune-from file, and torch.load opened it
        # again after the corpus and tokenizer work, so a file replaced in between was loaded unchecked.
        with tempfile.TemporaryDirectory() as tmp:
            corpus = write_records(Path(tmp) / "text.jsonl")
            argv = lambda name, *extra: ["train.py", "--out", tmp, "--run", "test", "--name", name, "--corpus",
                                         str(corpus), "--ctx", "8", "--layers", "1", "--dim", "16", "--vocab-size",
                                         "320", "--steps", "2", *extra]
            with approved_toy_run(tmp, corpus), patch.object(sys, "argv", argv("parent")), \
                    patch("train.os.cpu_count", return_value=1):
                train.main()
            parent = Path(tmp) / "parent.pt"
            child = argv("child", "--finetune-from", str(parent))
            with approved_toy_run(tmp, corpus, finetune_from=parent), patch.object(sys, "argv", child), \
                    patch("train.os.cpu_count", return_value=1):
                train.main()  # the parent the run file names is loaded
            checked_bytes = parent.read_bytes()
            checked = torch.load(parent, map_location="cpu", weights_only=True)
            other = dict(checked, val_loss=0.0)
            prepare = train.prepare

            def prepare_then_swap(*args):
                result = prepare(*args)
                torch.save(other, parent)  # after the gate hashed the parent, before train.py loads it
                return result
            with approved_toy_run(tmp, corpus, finetune_from=parent), patch.object(sys, "argv", child), \
                    patch("train.os.cpu_count", return_value=1), patch("train.prepare", prepare_then_swap), \
                    self.assertRaises(SystemExit) as e:
                train.main()
            self.assertIn("parent checkpoint", str(e.exception))
            # Break test of 6a9df8e, H13: a train.py that hashed the parent by path again and then loaded it by path
            # passed the swap above, so the parent is also swapped just before train.py's own torch.load: what it
            # loads must be the parent it checked.
            parent.write_bytes(checked_bytes)
            loaded = []

            def swap_then_load(f, *args, **kwargs):  # train.py's torch.load; torch.serialization.load is not patched
                if not loaded:
                    torch.save(other, parent)  # after every check train.py makes, just before its load
                loaded.append(torch.serialization.load(f, map_location="cpu", weights_only=True))
                return loaded[-1]
            with approved_toy_run(tmp, corpus, finetune_from=parent), patch.object(sys, "argv", child), \
                    patch("train.os.cpu_count", return_value=1), patch("train.torch.load", swap_then_load):
                train.main()
            self.assertNotEqual(checked["val_loss"], other["val_loss"])
            self.assertEqual(loaded[0]["val_loss"], checked["val_loss"])

    def test_the_tokenizer_copied_is_the_tokenizer_checked(self):
        # Break test of 6a9df8e, H22: with --tokenizer-from, require_approved_data hashed the source tokenizer, and
        # train.py hashed it again after the corpus work, copied it and compared the copy with that new hash, so a
        # tokenizer replaced in between was copied and trained with, unchecked against the run file.
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            corpus = write_records(tmp / "text.jsonl")
            other_corpus = write_records(tmp / "other.jsonl", text="Sample {i} describes moving heavy boxes between "
                                         "wooden shelves in a quiet warehouse at night.")
            argv = lambda out, data, *extra: ["train.py", "--out", str(out), "--run", "test", "--name", "m",
                                              "--corpus", str(data), "--ctx", "8", "--layers", "1", "--dim", "16",
                                              "--vocab-size", "320", "--steps", "2", *extra]
            for out, data in ((tmp / "a", corpus), (tmp / "b", other_corpus)):  # two tokenizers of one size
                out.mkdir()
                with approved_toy_run(out, data), patch.object(sys, "argv", argv(out, data)), \
                        patch("train.os.cpu_count", return_value=1):
                    train.main()
            checked, other = ((tmp / n / "tokenizer.model").read_bytes() for n in "ab")
            self.assertNotEqual(checked, other)
            source = tmp / "source"
            source.mkdir()
            (source / "tokenizer.model").write_bytes(checked)
            child = lambda out: argv(out, corpus, "--tokenizer-from", str(source))
            out = tmp / "control"
            out.mkdir()
            with approved_toy_run(out, corpus, tokenizer_from=source), patch.object(sys, "argv", child(out)), \
                    patch("train.os.cpu_count", return_value=1):
                train.main()  # the tokenizer the run file names is copied, and trained with
            self.assertEqual((out / "tokenizer.model").read_bytes(), checked)
            prepare = train.prepare

            def prepare_then_swap(*args):
                result = prepare(*args)
                (source / "tokenizer.model").write_bytes(other)  # after the gate hashed the source, before the copy
                return result
            out = tmp / "swapped"
            out.mkdir()
            with approved_toy_run(out, corpus, tokenizer_from=source), patch.object(sys, "argv", child(out)), \
                    patch("train.os.cpu_count", return_value=1), patch("train.prepare", prepare_then_swap), \
                    self.assertRaises(SystemExit) as e:
                train.main()
            self.assertIn("tokenizer", str(e.exception))
            self.assertFalse((out / "tokenizer.model").exists())
            self.assertFalse((out / "m.pt").exists())

    def test_train_py_refuses_barred_data_even_with_the_approval_set(self):
        # Fable's review of #29 (M2): with the approval set, the core dialogues trained; against the
        # repository's own lock, their run file approved, train.py now stops before reading them
        import json
        import os
        import policy_gate
        with tempfile.TemporaryDirectory() as tmp:
            corpus = write_records(Path(tmp) / "corpus.records.jsonl", source="project:handwritten-dialogue")
            approval = 'owner, 23 December 2026: "Approve v9 training."'
            run_path = Path(tmp) / "approved-run.json"
            run_path.write_text(json.dumps(policy_gate.run_file("v9-C", approval, corpus)), encoding="utf-8")
            argv = ["train.py", "--out", tmp, "--run", "v9-C", "--corpus", str(corpus), "--steps", "1"]
            with patch.dict(os.environ, {"AIDAL_TRAINING_APPROVED": approval, "AIDAL_APPROVED_RUN": str(run_path)}), \
                    patch.object(sys, "argv", argv), self.assertRaises(SystemExit) as e:
                train.main()
            self.assertIn("project:handwritten-dialogue", str(e.exception))
            self.assertFalse((Path(tmp) / "split-manifest.json").exists())  # stopped before reading the corpus

    def test_train_py_refuses_without_the_owners_approval(self):
        import os
        try:
            import train
        except ImportError:
            self.skipTest("torch is not installed")
        with patch.dict(os.environ, {}, clear=True), patch.object(sys, "argv", ["train.py", "--steps", "1"]):
            with self.assertRaisesRegex(SystemExit, "POLICY.md"):
                train.main()

