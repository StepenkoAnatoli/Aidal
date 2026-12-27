"""Keyword baseline for the Hebrew router (hebrew_router_baseline.py), on made-up sentences. Standard library only."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import hebrew_router_baseline as hr

HERE = Path(__file__).resolve().parent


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
        p = subprocess.run([sys.executable, str(HERE / "hebrew_router_baseline.py"), "--massive", "nowhere",
                            "--split", "test"], capture_output=True, text=True)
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


if __name__ == "__main__":
    unittest.main()
