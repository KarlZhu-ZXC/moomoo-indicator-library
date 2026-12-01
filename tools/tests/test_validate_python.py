import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tools.validate import validate


class IndicatorParserTest(unittest.TestCase):
    def test_leading_operators_report_continuation_line(self):
        source = (
            "high_marks[anchor] = (ph != 0 and ph >= max(left)\n"
            "                      and ph > max(right))\n"
            "inside = (at_low\n"
            "          or at_high)\n"
            "series = ((first\n"
            "           & second)\n"
            "          | third)\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "indicator.py"
            path.write_text(source, encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                errors = validate(path)
        self.assertEqual(len(errors), 4)
        for error, (line, operator) in zip(errors, [(2, "and"), (4, "or"), (6, "&"), (7, "|")]):
            self.assertIn(f"{path}:{line}: leading '{operator}'", error)

    def test_prose_and_single_line_operators_pass(self):
        source = (
            '"""Indicator descriptions can span lines\n'
            'and contain keywords\n'
            '| and symbols."""\n'
            "# or a comment can mention a keyword\n"
            "result = (left and right) or other\n"
            "mask = first & second | third\n"
            "levels = max(\n"
            "    high, low)\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "indicator.py"
            path.write_text(source, encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(validate(path), [])

    def test_generator_in_multiline_call_reports_the_client_error_line(self):
        source = (
            "touches = sum(\n"
            "    1 for high_price, low_price in zip(highs, lows)\n"
            "    if lower <= high_price <= upper or lower <= low_price <= upper\n"
            ")\n"
            "inside = any(lo <= close <= hi for hi, lo in channels)\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "indicator.py"
            path.write_text(source, encoding="utf-8")
            with redirect_stdout(io.StringIO()) as output:
                errors = validate(path)
        self.assertEqual(len(errors), 2)
        for line in (2, 5):
            self.assertTrue(any(f"{path}:{line}:" in error and "generator expression" in error for error in errors))
        self.assertIn("static checks FAIL", output.getvalue())

    def test_explicit_loop_passes(self):
        source = (
            "touches = 0\n"
            "for high_price, low_price in zip(highs, lows):\n"
            "    if lower <= high_price <= upper or lower <= low_price <= upper:\n"
            "        touches += 1\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "indicator.py"
            path.write_text(source, encoding="utf-8")
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(validate(path), [])
        self.assertIn("static checks PASS", output.getvalue())
