"""Keyword baseline for the Hebrew router (hebrew_router_baseline.py), on made-up sentences. Standard library only."""
import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import hebrew_fertility as hf
import hebrew_router_baseline as hr

HERE = Path(__file__).resolve().parent
TEST_TEXT = "משפט מבחן שאסור לנתב לראות"  # the made-up test split's utterances all hold this text


def fake_massive(root):
    """A MASSIVE-shaped folder (both locales, parallel by id) and the sha256 of each file, to patch hf.FILES with."""
    (root / "data").mkdir()
    rows = [("1", "train", "weather_query", "יהיה גשם מחר"), ("2", "train", "alarm_set", "תעירי אותי בשש"),
            ("3", "train", "weather_query", "מה מזג האוויר"), ("4", "dev", "alarm_set", "תגדירי התראה לשבע"),
            ("5", "dev", "weather_query", "ירד שלג"), ("6", "test", "alarm_set", TEST_TEXT + " בשמונה"),
            ("7", "test", "weather_query", TEST_TEXT)]
    for loc in hf.LOCALES:
        (root / "data" / f"{loc}.jsonl").write_text("".join(json.dumps(dict(
            id=i, locale=loc, partition=p, scenario=n.split("_")[0], intent=n, utt=u if loc == "he-IL" else f"en {i}"),
            ensure_ascii=False) + "\n" for i, p, n, u in rows), encoding="utf-8")
    (root / "LICENSE").write_text("licence\n", encoding="utf-8")
    (root / "NOTICE.md").write_text("notice\n", encoding="utf-8")
    return {name: hf.sha256(root / name) for name in hf.FILES}


def rewritten_between_reads(path, first, later, seen=None):
    """open() and io.open() as if the file at path held the bytes `first` when first opened and `later` at every open
    after that: a file rewritten between two reads (an editor save, a copy, a new extract). Other files open as usual.
    Each open of path is also appended to `seen`, if given, and each test that uses this asserts it is not empty: a
    seam that no longer engages (a Python whose pathlib does not open through io.open, say) fails the test instead of
    passing it (break test of 11be2f7, T8). A read through os.open is not seen."""
    real, target, opened = io.open, os.path.realpath(path), []

    def fake(file, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True, opener=None):
        if isinstance(file, (str, bytes, os.PathLike)) and os.path.realpath(os.fsdecode(file)) == target:
            data = io.BytesIO(later if opened else first)
            opened.append(mode)
            if seen is not None:
                seen.append(mode)
            return data if "b" in mode else io.TextIOWrapper(data, encoding=encoding, errors=errors, newline=newline)
        return real(file, mode, buffering, encoding, errors, newline, closefd, opener)
    stack = contextlib.ExitStack()
    stack.enter_context(patch("builtins.open", fake))
    stack.enter_context(patch("io.open", fake))  # what pathlib's read_text and read_bytes call
    return stack


class KeywordBaselineTests(unittest.TestCase):
    def test_prefixes_are_stripped(self):
        self.assertEqual(hr.stems("והאורות"), ["והאורות", "האורות", "אורות"])
        self.assertTrue(hr.matches("אורות", "תדליק את והאורות"))
        self.assertTrue(hr.matches("=רכבת", "מתי הרכבת הבאה"))

    def test_whole_word_keywords(self):
        self.assertFalse(hr.matches("=אור", "איך מבשלים אורז"))  # rice is not light
        self.assertTrue(hr.matches("=אור", "תכבה את האור"))
        self.assertFalse(hr.matches("=חם", "תוסיף לחם לרשימה"))  # two letters: no prefix stripping, bread is not hot
        self.assertTrue(hr.matches("=חם", "יהיה חם מחר"))

    def test_phrases_and_route(self):
        rules = {"weather": ["מזג האוויר"], "alarm": ["התראה"], "iot": ["=אור"], "audio": ["=כבה"]}
        self.assertEqual(hr.route(rules, "מה מזג האוויר מחר"), "weather")
        self.assertEqual(hr.route(rules, "תגדירי התראה לשש"), "alarm")
        self.assertIsNone(hr.route(rules, "ספרי לי סיפור"))  # nothing matches: abstain
        self.assertIsNone(hr.route(rules, "כבה את האור"))  # a tie: abstain

    def test_rules_cover_every_massive_scenario(self):
        rules = json.loads(hr.RULES.read_text(encoding="utf-8"))["scenarios"]
        self.assertEqual(len(rules), 18)
        for scenario, keywords in rules.items():
            self.assertTrue(keywords, scenario)
            self.assertEqual(len(keywords), len(set(keywords)), scenario)

    def test_refuses_the_test_split(self):
        for extra in ([], ["--labels"]):  # with --labels too (break test of 204506d, R7)
            with self.subTest(extra=extra):
                p = subprocess.run([sys.executable, str(HERE / "hebrew_router_baseline.py"), "--massive", "nowhere",
                                    "--split", "test", *extra], capture_output=True, text=True)
                self.assertNotEqual(p.returncode, 0)
                self.assertIn("held for the router's final evaluation", p.stderr)

    def test_product_map_covers_massive_intents_once(self):
        m = json.loads(hr.PRODUCTS.read_text(encoding="utf-8"))
        self.assertEqual(len(m["intents"]), 60)
        self.assertTrue(set(m["intents"].values()) <= set(m["products"]))
        rules = json.loads(hr.RULES.read_text(encoding="utf-8"))["scenarios"]
        self.assertEqual({i.split("_")[0] for i in m["intents"]}, set(rules))
        rows = [dict(intent=i, scenario=i.split("_")[0], partition="train") for i in m["intents"]]
        out = hr.labels(rows, m)
        self.assertEqual(sum(v["intents"] for v in out["by_product"].values()), 60)
        with self.assertRaises(SystemExit):
            hr.labels(rows[1:], m)

    def test_evaluate_counts_abstentions_as_misses(self):
        rules = {"weather": ["גשם"], "alarm": ["התראה"]}
        rows = [dict(scenario="weather", intent="weather_query", utt="ירד גשם"),
                dict(scenario="alarm", intent="alarm_set", utt="תעירי אותי"),
                dict(scenario="alarm", intent="alarm_set", utt="מחק התראה")]
        r = hr.evaluate(rules, rows, rows)
        self.assertEqual((r["answered"], r["correct"], r["abstained"]), (2, 2, 1))
        self.assertEqual(r["accuracy_abstain_counted_wrong"], round(2 / 3, 3))
        self.assertEqual(r["by_scenario"]["alarm"]["recall"], 0.5)

    def test_reports_the_hash_of_the_rules_it_scored(self):
        # break test of 58ca942, H6: the rules are hashed from the bytes that were parsed and scored, so a rules file
        # rewritten during the run (an editor save, a copy) cannot be reported under the other file's hash
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "m").mkdir()
            hashes = fake_massive(tmp / "m")
            here = tmp / "tree" / "model"
            (here / "hebrew").mkdir(parents=True)
            rules_file = here / "hebrew" / "keyword_rules.json"
            first = hr.RULES.read_bytes()
            rules_file.write_bytes(first)
            other = json.dumps({"about": "x", "scenarios": {"alarm": ["=זגרבו"], "weather": ["=קמבז"]}}).encode()
            real_check, real_evaluate, scored, buf = hf.check_files, hr.evaluate, [], io.StringIO()

            def check_then_rewrite(*a, **k):
                real_check(*a, **k)
                rules_file.write_bytes(other)

            def record(rules, rows, train_rows):
                scored.append(rules)
                return real_evaluate(rules, rows, train_rows)

            with patch.dict(hf.FILES, hashes), patch.object(hf, "check_files", check_then_rewrite), \
                    patch.object(hr, "HERE", here), patch.object(hr, "RULES", rules_file), \
                    patch.object(hr, "evaluate", record), contextlib.redirect_stdout(buf), patch.object(
                        sys, "argv", ["hebrew_router_baseline.py", "--massive", str(tmp / "m"), "--split", "dev"]):
                hr.main()
        out = json.loads(buf.getvalue())
        self.assertEqual(len(scored), 1)
        scored_bytes = first if scored[0] == json.loads(first)["scenarios"] else other
        self.assertEqual(out["rules_sha256"], hashlib.sha256(scored_bytes).hexdigest())

    def test_loader_parses_the_bytes_it_checked(self):
        # break test of 58ca942, H6 (data files): he-IL.jsonl rewritten between its hash check and its parse cannot
        # give rows from bytes that were not checked
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            hashes = fake_massive(tmp)
            he = tmp / "data" / "he-IL.jsonl"
            first = he.read_bytes()
            later = first + json.dumps(dict(id="8", locale="he-IL", partition="dev", scenario="alarm",
                                            intent="alarm_set", utt="qq")).encode() + b"\n"
            seen = []
            with patch.dict(hf.FILES, hashes), rewritten_between_reads(he, first, later, seen):
                rows = hr.load_rows(tmp, ("dev",))
        self.assertTrue(seen, "the seam saw no open of he-IL.jsonl: it did not engage")  # break test of 11be2f7, T8
        self.assertEqual([r["id"] for r in rows], [str(i) for i in range(1, 8)])

    def test_labels_hash_the_product_map_they_use(self):
        # break test of 58ca942, H6 (data files): product_map.json rewritten between its hash and its parse cannot be
        # reported under the other file's hash
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "m").mkdir()
            hashes = fake_massive(tmp / "m")
            products = tmp / "product_map.json"
            first, later = (json.dumps({"products": ["a", "b"], "intents": {"alarm_set": p, "weather_query": p}}).encode()
                            for p in ("a", "b"))
            products.write_bytes(first)
            buf, seen = io.StringIO(), []
            with patch.dict(hf.FILES, hashes), patch.object(hr, "PRODUCTS", products), \
                    rewritten_between_reads(products, first, later, seen), contextlib.redirect_stdout(buf), \
                    patch.object(sys, "argv", ["hebrew_router_baseline.py", "--massive", str(tmp / "m"), "--labels"]):
                hr.main()
        self.assertTrue(seen, "the seam saw no open of the product map: it did not engage")  # 11be2f7, T8
        out = json.loads(buf.getvalue())
        used = first if out["by_intent"]["alarm_set"]["product"] == "a" else later
        self.assertEqual(out["product_map_sha256"], hashlib.sha256(used).hexdigest())


class TestSplitStaysOutTests(unittest.TestCase):
    """Codex's review of #35 (comment 5068386139): refusing --split test is not enough, the router's runs loaded
    every test utterance's text too. No row the router code loads may hold test text, and label statistics no text.
    Break test of 58ca942, H9: nor may main() read MASSIVE's files on another path than load_rows, which drops test
    text where it parses it."""

    def run_main(self, root, hashes, *argv):
        loaded, seen, inside, opened, own = [], [], [], [], []
        spies = {name: getattr(mod, name) for mod, name in ((hf, "load_massive"), (hr, "load_rows")) if hasattr(mod, name)}
        data_dir, real_open = Path(os.path.realpath(Path(root) / "data")), io.open

        def spy(fn, reader=False):
            def wrapped(*a, **k):
                inside.append(reader)
                try:
                    out = fn(*a, **k)
                finally:
                    inside.pop()
                loaded.append(out)
                return out
            return wrapped

        def guarded_open(file, *a, **k):  # each open of MASSIVE's files through open() or io.open() (pathlib's
            # included) is recorded, outside load_rows and in it; a read through os.open is not seen (break test of
            # 11be2f7, T8)
            if isinstance(file, (str, bytes, os.PathLike)):
                if Path(os.path.realpath(os.fsdecode(file))).is_relative_to(data_dir):
                    (own if any(inside) else opened).append(Path(os.fsdecode(file)).name)
            return real_open(file, *a, **k)

        def record(fn):
            def wrapped(*a, **k):
                seen.append(a)
                return fn(*a, **k)
            return wrapped

        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.dict(hf.FILES, hashes))
            stack.enter_context(patch.object(sys, "argv", ["hebrew_router_baseline.py", "--massive", str(root), *argv]))
            stack.enter_context(patch.object(hf, "load_massive", spy(spies["load_massive"])))
            if "load_rows" in spies:
                stack.enter_context(patch.object(hr, "load_rows", spy(spies["load_rows"], reader=True)))
            stack.enter_context(patch("builtins.open", guarded_open))
            stack.enter_context(patch("io.open", guarded_open))  # what pathlib's read_text and open call
            stack.enter_context(patch.object(hr, "evaluate", record(hr.evaluate)))
            stack.enter_context(patch.object(hr, "labels", record(lambda rows, m: {"rows": len(rows)})))
            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            hr.main()
        self.assertIn("he-IL.jsonl", own, "the guard saw load_rows open no he-IL.jsonl: it did not engage")  # T8
        self.assertEqual(opened, [], "MASSIVE's files were read outside load_rows, which drops test text")
        return loaded, seen

    def test_dev_run_loads_no_test_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            hashes = fake_massive(Path(tmp))
            loaded, seen = self.run_main(Path(tmp), hashes, "--split", "dev")
        self.assertTrue(loaded and seen)
        self.assertNotIn(TEST_TEXT, json.dumps(loaded, ensure_ascii=False))
        rules, rows, train_rows = seen[0]
        self.assertEqual(sorted(r["utt"] for r in rows), ["ירד שלג", "תגדירי התראה לשבע"])
        self.assertFalse(any("utt" in r for r in train_rows))  # the majority floor needs labels only

    def test_label_statistics_load_no_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            hashes = fake_massive(Path(tmp))
            loaded, seen = self.run_main(Path(tmp), hashes, "--labels")
        self.assertTrue(loaded and seen)
        self.assertFalse(any("utt" in r for rows in loaded for r in (rows["he-IL"] if isinstance(rows, dict) else rows)))
        self.assertEqual(len(seen[0][0]), 7)
        self.assertFalse(any("utt" in r for r in seen[0][0]))

    def test_loader_refuses_test_and_other_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            hashes = fake_massive(Path(tmp))
            loader = getattr(hr, "load_rows", None)
            self.assertIsNotNone(loader, "the router needs its own loader, apart from hebrew_fertility.load_massive")
            with self.assertRaises(SystemExit):
                loader(tmp, ("test",), check=False)
            with self.assertRaises(SystemExit):  # the fake files are not the recorded MASSIVE files
                loader(tmp, ("dev",))
            with patch.dict(hf.FILES, hashes):
                rows = loader(tmp, ("train", "dev"))
        self.assertEqual(len(rows), 7)
        self.assertEqual([("utt" in r) for r in rows], [True] * 5 + [False] * 2)

    def test_loaders_refuse_a_data_file_that_is_not_the_recorded_one(self):
        # break test of 204506d, R1: with LICENSE and NOTICE.md the recorded files and one data file not, each loader
        # stops at the data file (the test above stops at LICENSE, before any data file is checked)
        for loc in hf.LOCALES:
            with self.subTest(loc=loc), tempfile.TemporaryDirectory() as tmp:
                hashes = fake_massive(Path(tmp))
                hashes[f"data/{loc}.jsonl"] = "0" * 64
                with patch.dict(hf.FILES, hashes):
                    with self.assertRaisesRegex(SystemExit, f"{loc}.jsonl has sha256 .*not the recorded"):
                        hf.load_massive(tmp)
                    if loc == "he-IL":
                        with self.assertRaisesRegex(SystemExit, "he-IL.jsonl has sha256 .*not the recorded"):
                            hr.load_rows(tmp, ("dev",))


if __name__ == "__main__":
    unittest.main()
