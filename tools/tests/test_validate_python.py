import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tools.validate import validate


class IndicatorParserTest(unittest.TestCase):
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
