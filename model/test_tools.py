"""Regression tests for strict tool execution (PR #19 repair, 2026-12-22).

At 2907ede quote_total filled in a missing VAT rate, order_needed truncated
fractions, unknown keys were ignored and an unknown operator raised KeyError.
A call that does not match the schema must be rejected, not repaired.
"""
import unittest

from tools import SCHEMAS, execute, parse_and_execute


def run(tool, **args):
    return execute({"tool": tool, "args": args})


class ToolTests(unittest.TestCase):
    def test_known_results(self):
        self.assertEqual(run("calculate", a=7, b=3, op="-"), {"result": "4"})
        self.assertEqual(run("calculate", a=10, b=4, op="/"), {"result": "2.50"})
        self.assertEqual(run("quote_total", parts=[100, 50], labour_hours=2, labour_rate=200,
                             vat_rate=0.18)["total"], "649.00")
        self.assertEqual(run("gross_profit", price=1200, cost=450), {"result": "750.00"})
        self.assertEqual(run("order_needed", need=9, have=4), {"result": "5"})

    def test_jobs_capacity_counts_whole_jobs_per_worker(self):
        self.assertEqual(run("jobs_capacity", workers=3, hours_each=8, job_hours=3), {"result": "6"})
        self.assertEqual(run("jobs_capacity", workers=2, hours_each=8, job_hours=3), {"result": "4"})
        self.assertEqual(run("jobs_capacity", workers=4, hours_each=8, job_hours=3), {"result": "8"})
        self.assertEqual(run("jobs_capacity", workers=2, hours_each=7.5, job_hours=2.5), {"result": "6"})

    def test_missing_vat_is_rejected_not_defaulted(self):
        with self.assertRaises(ValueError):
            run("quote_total", parts=[100], labour_hours=1, labour_rate=200)

    def test_unknown_or_missing_arguments_are_rejected(self):
        bad = [
            ("calculate", dict(a=1, b=2)),
            ("calculate", dict(a=1, b=2, op="+", c=3)),
            ("calculate", dict(a=1, b=2, op="^")),
            ("calculate", dict(a=1, b=0, op="/")),
            ("calculate", dict(a="1", b=2, op="+")),
            ("calculate", dict(a=True, b=2, op="+")),
            ("quote_total", dict(parts=[], labour_hours=1, labour_rate=1, vat_rate=0.18)),
            ("quote_total", dict(parts=100, labour_hours=1, labour_rate=1, vat_rate=0.18)),
            ("quote_total", dict(parts=[100], labour_hours=1, labour_rate=1, vat_rate=18)),
            ("order_needed", dict(need=9.7, have=4)),
            ("order_needed", dict(need=9, have=-1)),
            ("jobs_capacity", dict(workers=2.5, hours_each=8, job_hours=3)),
            ("jobs_capacity", dict(workers=2, hours_each=8, job_hours=0)),
            ("jobs_capacity", dict(workers=2, hours=8, job_hours=3)),
        ]
        for tool, args in bad:
            with self.assertRaises(ValueError, msg=(tool, args)):
                run(tool, **args)

    def test_malformed_calls_are_rejected(self):
        for call in [None, [], {}, {"tool": "calc", "args": {"a": 1, "b": 2, "op": "+"}},
                     {"tool": "calculate", "a": 1, "b": 2, "op": "+"},
                     {"tool": "calculate", "args": {"a": 1, "b": 2, "op": "+"}, "extra": 1},
                     {"tool": "calculate", "args": [1, 2, "+"]}]:
            with self.assertRaises(ValueError, msg=call):
                execute(call)


# A model's reply is untrusted input (SECURITY.md, 27 December 2026): a call that is not exactly one of
# SCHEMAS must be refused with ValueError, the one error tools.py documents, before anything runs.
VALID = {"calculate": {"a": 7, "b": 3, "op": "-"},
         "quote_total": {"parts": [100, 50], "labour_hours": 2, "labour_rate": 200, "vat_rate": 0.18},
         "gross_profit": {"price": 1200, "cost": 450},
         "order_needed": {"need": 9, "have": 4},
         "jobs_capacity": {"workers": 3, "hours_each": 8, "job_hours": 3}}
WRONG = ("7", True, False, None, [], {}, ["7"], {"value": 7}, float("nan"), float("inf"), float("-inf"))


def outcome(call, executor=execute):
    """("result", what the tool returned) or ("refused", the exception's type)."""
    try:
        return "result", executor(call)
    except Exception as e:  # noqa: BLE001 - which exception it is, is what these tests check
        return "refused", type(e)


class RefusalTests(unittest.TestCase):
    def test_every_tool_is_covered(self):
        self.assertEqual(set(VALID), set(SCHEMAS))
        for tool, args in VALID.items():
            self.assertEqual(outcome({"tool": tool, "args": args})[0], "result", tool)

    def test_a_wrong_type_in_any_argument_is_refused(self):
        for tool, args in VALID.items():
            for name in SCHEMAS[tool]:
                for value in WRONG:
                    call = {"tool": tool, "args": {**args, name: value}}
                    self.assertEqual(outcome(call), ("refused", ValueError), call)
        for value in WRONG + ([7],):
            call = {"tool": "quote_total", "args": {**VALID["quote_total"], "parts": [100, value]}}
            self.assertEqual(outcome(call), ("refused", ValueError), call)

    def test_a_missing_or_extra_argument_or_args_that_are_not_an_object_are_refused(self):
        for tool, args in VALID.items():
            for name in args:
                call = {"tool": tool, "args": {k: v for k, v in args.items() if k != name}}
                self.assertEqual(outcome(call), ("refused", ValueError), call)
            for call in ({"tool": tool, "args": {**args, "customer_id": 1}},
                         *({"tool": tool, "args": bad} for bad in (None, [], "a=1", 1))):
                self.assertEqual(outcome(call), ("refused", ValueError), call)

    def test_an_unknown_tool_name_is_refused(self):
        for name in ("refund", "calc", "", "Calculate", " calculate", "calculate ", None, 7, True):
            call = {"tool": name, "args": VALID["calculate"]}
            self.assertEqual(outcome(call), ("refused", ValueError), call)


class KnownToolGapTests(unittest.TestCase):
    """Gaps in tools.py found on 27 December 2026 (SECURITY.md, open gaps). tools.py is frozen with
    benchmark v1 (test_benchmark_v1_frozen.py), so they cannot be fixed there: each test states the rule a
    tool executor must keep and is an expected failure on tools.py. None of them acts on anything; where
    benchmarks v1 to v3 stand on each is in SECURITY.md (threat 2)."""

    @unittest.expectedFailure
    def test_a_tool_name_that_is_a_list_or_an_object_is_refused_with_value_error(self):
        for name in ([], {}, ["calculate"]):  # TypeError (unhashable), not ValueError
            self.assertEqual(outcome({"tool": name, "args": VALID["calculate"]}), ("refused", ValueError), name)

    @unittest.expectedFailure
    def test_a_result_too_long_for_two_decimals_is_refused_with_value_error(self):
        call = {"tool": "gross_profit", "args": {"price": 1e30, "cost": 0}}  # decimal.InvalidOperation
        self.assertIn(outcome(call), [("result", {"result": "1000000000000000000000000000000.00"}),
                                      ("refused", ValueError)])

    @unittest.expectedFailure
    def test_a_number_of_more_than_28_digits_is_not_rounded(self):
        call = {"tool": "calculate", "args": {"a": 10 ** 28 + 1, "b": 0, "op": "+"}}  # Decimal's 28 digits
        self.assertIn(outcome(call), [("result", {"result": str(10 ** 28 + 1)}), ("refused", ValueError)])

    @unittest.expectedFailure
    def test_a_key_given_twice_is_refused(self):
        text = '{"tool": "calculate", "args": {"a": 1, "b": 2, "op": "+", "op": "*"}}'  # json keeps the last
        self.assertEqual(outcome(text, parse_and_execute), ("refused", ValueError))


if __name__ == "__main__":
    unittest.main()
