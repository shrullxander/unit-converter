#!/usr/bin/env python3
"""Tests for convert.py — standard library only (unittest).

Run:  python3 -m unittest test_convert -v

Covers every category (with exact reference values), the data units
(decimal KB vs binary KiB), the negative-value rejection for
non-temperature categories, and the error paths (unknown unit,
cross-category, overflow, below absolute zero).
"""

import contextlib
import io
import math
import sys
import unittest
from unittest import mock

from convert import (
    convert, find_category, format_number, interactive_loop, list_units, main,
)


class DataUnitsTest(unittest.TestCase):
    def test_decimal_units_are_powers_of_1000(self):
        self.assertEqual(convert(1, "KB", "B"), 1000)
        self.assertEqual(convert(1, "MB", "KB"), 1000)
        self.assertEqual(convert(1, "GB", "MB"), 1000)
        self.assertEqual(convert(1, "TB", "GB"), 1000)
        self.assertEqual(convert(1, "PB", "TB"), 1000)
        self.assertEqual(convert(1, "EB", "PB"), 1000)
        self.assertEqual(convert(1, "GB", "B"), 1_000_000_000)

    def test_binary_units_are_powers_of_1024(self):
        self.assertEqual(convert(1, "KiB", "B"), 1024)
        self.assertEqual(convert(1, "MiB", "KiB"), 1024)
        self.assertEqual(convert(1, "GiB", "MiB"), 1024)
        self.assertEqual(convert(1, "TiB", "GiB"), 1024)
        self.assertEqual(convert(1, "PiB", "TiB"), 1024)
        self.assertEqual(convert(1, "EiB", "PiB"), 1024)
        self.assertEqual(convert(1, "GiB", "B"), 1024 ** 3)

    def test_decimal_and_binary_differ(self):
        # The whole point of the two families: 1 KB != 1 KiB.
        self.assertEqual(convert(1, "KB", "B"), 1000)
        self.assertEqual(convert(1, "KiB", "B"), 1024)
        self.assertNotEqual(convert(1, "KB", "B"), convert(1, "KiB", "B"))
        self.assertAlmostEqual(convert(1, "KiB", "KB"), 1.024)
        self.assertAlmostEqual(convert(1, "MB", "MiB"), 1_000_000 / 1_048_576)

    def test_data_aliases(self):
        self.assertEqual(convert(1, "kilobyte", "B"), 1000)
        self.assertEqual(convert(2, "kilobytes", "KB"), 2)
        self.assertEqual(convert(1, "megabyte", "KB"), 1000)
        self.assertEqual(convert(1, "gigabytes", "MB"), 1000)
        self.assertEqual(convert(1, "kibibyte", "B"), 1024)
        self.assertEqual(convert(1, "mebibytes", "KiB"), 1024)
        self.assertEqual(convert(1, "gibibyte", "MiB"), 1024)
        self.assertEqual(convert(8, "bytes", "B"), 8)
        self.assertEqual(convert(1, "byte", "B"), 1)

    def test_data_is_case_insensitive(self):
        self.assertEqual(convert(1, "kb", "b"), 1000)
        self.assertEqual(convert(1, "kib", "b"), 1024)
        self.assertEqual(convert(1, "KB", "B"), 1000)
        self.assertEqual(convert(1, "KIB", "B"), 1024)
        self.assertEqual(convert(1, "Gb", "Mb"), 1000)

    def test_data_category(self):
        self.assertEqual(find_category("kb"), "data")
        self.assertEqual(find_category("gib"), "data")
        self.assertIn("kb", list_units("data"))
        self.assertIn("kib", list_units("data"))
        self.assertIn("data:", list_units(None))

    def test_data_does_not_convert_to_other_categories(self):
        with self.assertRaisesRegex(ValueError, "cannot convert data"):
            convert(1, "KB", "km")
        with self.assertRaisesRegex(ValueError, "cannot convert length"):
            convert(1, "km", "MB")

    def test_zero_and_fractional_data(self):
        self.assertEqual(convert(0, "GB", "B"), 0)
        self.assertAlmostEqual(convert(1.5, "MB", "KB"), 1500)
        self.assertAlmostEqual(convert(512, "B", "KiB"), 0.5)


class NegativeValuesTest(unittest.TestCase):
    def test_negative_non_temperature_rejected(self):
        for args in ((-5, "km", "mi"), (-1, "KB", "B"), (-2.5, "kg", "lb"),
                     (-1, "m2", "cm2"), (-1, "l", "ml"), (-1, "h", "min"),
                     (-10, "km/h", "m/s")):
            with self.assertRaisesRegex(ValueError, "is negative", msg=str(args)):
                convert(*args)

    def test_negative_temperature_still_allowed(self):
        self.assertEqual(convert(-40, "C", "F"), -40)
        self.assertAlmostEqual(convert(-273.15, "C", "K"), 0)

    def test_zero_is_allowed_everywhere(self):
        self.assertEqual(convert(0, "km", "mi"), 0)
        self.assertEqual(convert(0, "KB", "B"), 0)
        self.assertEqual(convert(0, "kg", "lb"), 0)


class RegressionTest(unittest.TestCase):
    def test_reference_conversions(self):
        self.assertAlmostEqual(convert(1, "km", "mi"), 0.6213711922, places=9)
        self.assertEqual(convert(1, "ha", "m2"), 10000)
        self.assertAlmostEqual(convert(1, "acre", "m2"), 4046.8564224)
        self.assertAlmostEqual(convert(1, "gal", "l"), 3.785411784)
        self.assertAlmostEqual(convert(100, "km/h", "m/s"), 27.7777777778)
        self.assertAlmostEqual(convert(60, "mph", "kn"), 52.13857451, places=6)
        self.assertEqual(convert(2, "h", "min"), 120)
        self.assertEqual(convert(0, "C", "F"), 32)

    def test_errors(self):
        with self.assertRaisesRegex(ValueError, "unknown unit"):
            convert(1, "parsec", "m")
        with self.assertRaisesRegex(ValueError, "cannot convert"):
            convert(1, "kg", "km")
        with self.assertRaisesRegex(ValueError, "below absolute zero"):
            convert(-300, "C", "K")
        with self.assertRaisesRegex(ValueError, "too large to represent"):
            convert(1e308, "km", "mm")
        with self.assertRaisesRegex(ValueError, "not a finite number"):
            convert(math.nan, "km", "m")
        with self.assertRaisesRegex(ValueError, "not a finite number"):
            convert(math.inf, "km", "m")

    def test_cli_exit_codes(self):
        self.assertEqual(main(["1", "KB", "B"]), 0)
        self.assertEqual(main(["1", "KiB", "B"]), 0)
        self.assertEqual(main(["-5", "km", "mi"]), 2)
        self.assertEqual(main(["1", "KB", "km"]), 2)
        self.assertEqual(main(["--list-units", "data"]), 0)
        self.assertEqual(main(["--list-units", "bogus"]), 2)

    def test_format_number(self):
        self.assertEqual(format_number(0), "0")
        self.assertEqual(format_number(10000), "10000")
        self.assertEqual(format_number(0.621371192237334), "0.6213711922")


class InteractiveTest(unittest.TestCase):
    def run_repl(self, text: str) -> tuple[int, str]:
        out = io.StringIO()
        code = interactive_loop(io.StringIO(text), out)
        return code, out.getvalue()

    def test_conversions_then_quit(self):
        code, out = self.run_repl("1 km mi\n0 C F\nquit\n")
        self.assertEqual(code, 0)
        self.assertIn("1 km = 0.6213711922 mi", out)
        self.assertIn("0 C = 32 F", out)

    def test_eof_exits_cleanly_without_quit(self):
        code, out = self.run_repl("1 KiB B\n")
        self.assertEqual(code, 0)
        self.assertIn("1 KiB = 1024 B", out)

    def test_bad_lines_do_not_kill_the_session(self):
        code, out = self.run_repl(
            "1 parsec m\n-5 km mi\nhello\n1 MB KB\nquit\n")
        self.assertEqual(code, 0)
        self.assertIn("error: unknown unit: 'parsec'", out)
        self.assertIn("error: invalid value: -5 km is negative", out)
        self.assertIn("error: expected: <value> <from_unit> <to_unit>", out)
        self.assertIn("1 MB = 1000 KB", out)

    def test_list_and_help_commands(self):
        code, out = self.run_repl("list data\nhelp\nquit\n")
        self.assertEqual(code, 0)
        self.assertIn("data: b, kb, mb", out)
        self.assertIn("Enter a conversion as:", out)

    def test_list_unknown_category_is_an_error_not_a_crash(self):
        code, out = self.run_repl("list bogus\nquit\n")
        self.assertEqual(code, 0)
        self.assertIn("error: unknown category", out)

    def test_main_interactive_reads_stdin(self):
        with mock.patch.object(sys, "stdin",
                               io.StringIO("1 km mi\nquit\n")):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = main(["--interactive"])
        self.assertEqual(code, 0)
        self.assertIn("1 km = 0.6213711922 mi", buf.getvalue())

    def test_interactive_and_list_units_reject_a_conversion(self):
        # Combining a mode flag with conversion arguments used to
        # silently ignore the conversion and exit 0.
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["--interactive", "1", "km", "mi"]), 2)
            self.assertEqual(main(["1", "km", "mi", "--list-units"]), 2)
            self.assertEqual(
                main(["--list-units", "data", "1", "km", "mi"]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
