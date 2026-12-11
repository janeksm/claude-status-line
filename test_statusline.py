"""Golden-case eval and unit tests for statusline.py. Run: python -I test_statusline.py"""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import statusline  # noqa: E402

ANSI = re.compile(r"\x1b\[[0-9;]*m")
CASES = os.path.join(HERE, "evals", "cases.json")


def plain(text):
    return ANSI.sub("", text)


class GoldenCases(unittest.TestCase):
    """Each case in evals/cases.json: Claude Code's stdin JSON -> the line the user sees."""

    def test_cases(self):
        with open(CASES, encoding="utf-8") as fh:
            cases = json.load(fh)
        for case in cases:
            with self.subTest(case["name"]):
                expect = case["expect"].replace("(cwd)", statusline.compact_path(os.getcwd()))
                line = statusline.render(case["input"], git=(None, False))
                self.assertEqual(plain(line), expect)
                tier = case["tier"]
                if tier:
                    self.assertIn(statusline.TIER_COLOR[tier], line)


class Tokens(unittest.TestCase):
    def test_prefers_total_input_tokens(self):
        ctx = {"total_input_tokens": 50_000, "current_usage": {"input_tokens": 1, "output_tokens": 9_999}}
        self.assertEqual(statusline.context_tokens(ctx), 50_000)

    def test_output_tokens_not_counted(self):
        ctx = {"current_usage": {"input_tokens": 10, "output_tokens": 5_000,
                                 "cache_creation_input_tokens": 20, "cache_read_input_tokens": 30}}
        self.assertEqual(statusline.context_tokens(ctx), 60)

    def test_null_usage(self):
        self.assertIsNone(statusline.context_tokens({"current_usage": None}))

    def test_fmt(self):
        self.assertEqual([statusline.fmt_tokens(n) for n in (999, 1_000, 367_500, 1_000_000, 1_500_000)],
                         ["999", "1k", "367k", "1M", "1.5M"])


class Tier(unittest.TestCase):
    def test_thresholds(self):
        t = statusline.tier
        self.assertEqual(t(99_999, 10), "ok")
        self.assertEqual(t(100_000, 10), "warn")
        self.assertEqual(t(50_000, 80), "crit")    # small window near auto-compact
        self.assertEqual(t(300_000, None), "warn")  # no percent: never red


class Version(unittest.TestCase):
    def test_compact_semantics(self):
        f = statusline.pct_is_to_compact
        self.assertTrue(f("2.1.336"))
        self.assertTrue(f("2.2.0"))
        self.assertFalse(f("2.1.335"))
        self.assertFalse(f(None))
        self.assertFalse(f("dev"))


class Stdin(unittest.TestCase):
    def test_utf8_path_from_bytes(self):
        raw = json.dumps({"cwd": "/w/Jānis/proj"}, ensure_ascii=False).encode("utf-8")
        self.assertEqual(statusline.parse_input(raw)["cwd"], "/w/Jānis/proj")
        self.assertEqual(statusline.parse_input(b"not json"), {})
        self.assertEqual(statusline.parse_input(b"[1]"), {})


class Git(unittest.TestCase):
    def test_not_a_repo(self):
        branch, dirty = statusline.git_info(os.path.abspath(os.sep), "test-no-repo")
        self.assertIsNone(branch)
        self.assertFalse(dirty)


if __name__ == "__main__":
    unittest.main(verbosity=1)
