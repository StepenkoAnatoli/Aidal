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

    def test_checkpoint_averaging_changes_no_training_result(self):
        # Feed suggestion of 30 December 2026 (TrainBarbaricWay PR #12, item 4), approved by the owner as a
        # draft: the average must be decided before a run, so it must be safe to switch on. With
        # --average-from, the latest and best checkpoints must be exactly those of the same run without it.
        with tempfile.TemporaryDirectory() as tmp:
            corpus = write_records(Path(tmp) / "text.jsonl")
            self.enterContext(approved_toy_run(tmp, corpus))

            def run(name, steps, *extra):
                argv = ["train.py", "--out", tmp, "--run", "test", "--name", name, "--corpus", str(corpus),
                        "--ctx", "8", "--layers", "1", "--dim", "16", "--vocab-size", "320",
                        "--steps", str(steps), "--schedule-steps", "300", "--patience", "0", *extra]
                with patch.object(sys, "argv", argv), patch("train.os.cpu_count", return_value=1):
                    train.main()
                return torch.load(Path(tmp) / (name + ".pt"), map_location="cpu", weights_only=True)

            load = lambda name: torch.load(Path(tmp) / name, map_location="cpu", weights_only=True)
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

            for flags in ([], ["--muon"]):
                with self.subTest(flags=flags):
                    plain = run("plain", 300, *flags)
                    averaged = run("avg", 300, "--average-from", "100", *flags)
                    # 1. training is untouched: every key a run without averaging saves is identical
                    self.assertEqual(averaged.pop("average_from"), 100)
                    average = averaged.pop("average")
                    compare(plain, averaged)
                    compare(load("plain-best.pt"), {k: v for k, v in load("avg-best.pt").items()
                                                    if k not in ("average", "average_from")})
                    self.assertFalse((Path(tmp) / "plain-avg.pt").exists())
                    # 2. the average is the mean of the weights at steps 100, 200 and 300
                    states = []
                    for steps, extra in ((100, []), (100, ["--resume"]), (100, ["--resume"])):
                        states.append(run("seg", steps, *extra, *flags)["state"])
                    compare(states[-1], plain["state"])
                    avg_file = load("avg-avg.pt")
                    self.assertEqual(avg_file["average_of"], {"count": 3, "from_step": 100, "to_step": 300})
                    self.assertEqual(avg_file["step"], 300)
                    self.assertEqual(average["count"], 3)
                    for key, value in avg_file["state"].items():
                        expected = sum(s[key] for s in states) / 3
                        self.assertTrue(torch.allclose(value, expected, atol=1e-6), key)
                        self.assertTrue(torch.equal(value, average["state"][key]), key)
                    self.assertFalse(torch.equal(avg_file["state"]["emb.weight"], plain["state"]["emb.weight"]))
                    # 3. a run stopped at step 150 and resumed ends with the same checkpoint and average
                    run("split", 150, "--average-from", "100", *flags)
                    resumed = run("split", 150, "--resume", "--average-from", "100", *flags)
                    compare(resumed, {**plain, "average_from": 100, "average": average})
                    compare(load("split-avg.pt"), avg_file)
                    # 4. the average cannot be switched on, off or moved halfway through a run
                    with self.assertRaisesRegex(ValueError, "average-from"):
                        run("split", 1, "--resume", *flags)
                    with self.assertRaisesRegex(ValueError, "average-from"):
                        run("plain", 1, "--resume", "--average-from", "100", *flags)
                    for leftover in Path(tmp).glob("*.pt"):
                        leftover.unlink()

            # Codex's review of 1aa674c: with a horizon off the hundreds, a run stopped there averaged one
            # more checkpoint than the same run straight through. Averages are taken every 100 steps only.
            # (The best-checkpoint bookkeeping has the same horizon quirk and is left as it was, so only the
            # weights and the average are compared here.)
            def odd(name, steps, *extra):
                return run(name, steps, "--average-from", "100", "--schedule-steps", "150", *extra)
            straight = odd("odd", 300)
            odd("oddsplit", 150)
            resumed = odd("oddsplit", 150, "--resume")
            self.assertEqual(load("odd-avg.pt")["average_of"], {"count": 3, "from_step": 100, "to_step": 300})
            compare(resumed["state"], straight["state"])
            compare(resumed["average"], straight["average"])
            compare(load("oddsplit-avg.pt"), load("odd-avg.pt"))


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

