#!/usr/bin/env python3
"""Tests for convert.py — standard library only (unittest).

Run:  python3 -m unittest test_convert -v

Covers every category (with exact reference values), the data units
(decimal KB vs binary KiB), the pressure units (including the
mmHg/torr distinction), the frequency units (Hz/kHz/MHz/GHz/THz/rpm),
the energy units (J/kJ/MJ/GJ/Wh/kWh/cal/kcal/BTU), the power units
(W/kW/MW/GW/hp/BTU/h), the angle units (rad/deg/grad/turn/arcmin/arcsec/mil), the torque
units (Nm/kNm/Ncm/lbf-ft/lbf-in/kgf-m/ozf-in), the density
units (kg/m3, g/cm3, lb/ft3, lb/gal, ...), the fuel-economy units
(mpg/mpg-uk/l/100km/km/l/mi/l, including the reciprocal l/100km
direction), the volume-flow units (ml/s, l/min, m3/h, gal/min,
ft3/s, ...), the illuminance units (lux/fc/mlx/klx/ph/nx), the bit units
(bit/kbit/Mbit/.../kibit/Mibit/...) in the data category, the US short
ton / UK long ton / metric tonne distinction, the negative-value
rejection for non-temperature categories, and the error paths (unknown
unit, cross-category, overflow, below absolute zero, non-numeric value).
"""

import contextlib
import io
import math
import sys
import unittest
from unittest import mock

from convert import (
    ALIASES, FUEL_ECONOMY, UNITS, __version__, convert, find_category,
    format_number, interactive_loop, list_units, main,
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


class BitUnitsTest(unittest.TestCase):
    def test_one_byte_is_eight_bits(self):
        self.assertEqual(convert(8, "bit", "B"), 1)
        self.assertEqual(convert(1, "B", "bit"), 8)
        self.assertEqual(convert(0, "bit", "B"), 0)
        self.assertAlmostEqual(convert(1, "bit", "B"), 0.125)

    def test_decimal_bit_units_are_byte_units_over_eight(self):
        # Decimal bits are powers of 1000, like the decimal bytes.
        self.assertEqual(convert(1, "kbit", "B"), 125)
        self.assertEqual(convert(1, "Mbit", "B"), 125_000)
        self.assertEqual(convert(1, "Gbit", "B"), 125_000_000)
        self.assertEqual(convert(1, "Tbit", "B"), 125_000_000_000)
        self.assertEqual(convert(1, "Pbit", "B"), 125_000_000_000_000)
        self.assertEqual(convert(1, "Ebit", "B"), 125_000_000_000_000_000)
        self.assertEqual(convert(1, "kbit", "bit"), 1000)
        self.assertEqual(convert(1, "Mbit", "kbit"), 1000)
        self.assertEqual(convert(1, "Gbit", "Mbit"), 1000)

    def test_binary_bit_units_are_byte_units_over_eight(self):
        # Binary bits are powers of 1024, like the binary bytes.
        self.assertEqual(convert(1, "kibit", "B"), 128)
        self.assertEqual(convert(1, "Mibit", "B"), 131_072)
        self.assertEqual(convert(1, "Gibit", "B"), 134_217_728)
        self.assertEqual(convert(1, "Tibit", "B"), 137_438_953_472)
        self.assertEqual(convert(1, "Pibit", "B"), 140_737_488_355_328)
        self.assertEqual(convert(1, "Eibit", "B"),
                         144_115_188_075_855_872)
        self.assertEqual(convert(1, "kibit", "bit"), 1024)
        self.assertEqual(convert(1, "Mibit", "kibit"), 1024)
        self.assertEqual(convert(1, "Gibit", "Mibit"), 1024)

    def test_decimal_and_binary_bits_differ(self):
        # Same split as the byte units: 1 Mbit != 1 Mibit.
        self.assertNotEqual(convert(1, "Mbit", "B"),
                            convert(1, "Mibit", "B"))
        self.assertAlmostEqual(convert(1, "Mibit", "Mbit"),
                               1_048_576 / 1_000_000)

    def test_bits_convert_to_bytes_and_back(self):
        # 1 KB = 8 kbit, 1 KiB = 8 kibit — the byte/bit bridge.
        self.assertEqual(convert(1, "KB", "kbit"), 8)
        self.assertEqual(convert(1, "KiB", "kibit"), 8)
        self.assertEqual(convert(1, "MB", "Mbit"), 8)
        self.assertAlmostEqual(convert(1, "MiB", "Mbit"), 8.388608)
        self.assertEqual(convert(100, "Mbit", "KB"), 12500)
        self.assertAlmostEqual(convert(1, "Gbit", "MB"), 125)

    def test_bit_aliases(self):
        self.assertEqual(convert(8, "bits", "B"), 1)
        self.assertEqual(convert(1, "kilobit", "B"), 125)
        self.assertEqual(convert(2, "kilobits", "kbit"), 2)
        self.assertEqual(convert(1, "megabit", "kbit"), 1000)
        self.assertEqual(convert(1, "megabits", "Mbit"), 1)
        self.assertEqual(convert(1, "gigabits", "Mbit"), 1000)
        self.assertEqual(convert(1, "terabit", "Gbit"), 1000)
        self.assertEqual(convert(1, "petabits", "Tbit"), 1000)
        self.assertEqual(convert(1, "exabit", "Pbit"), 1000)
        self.assertEqual(convert(1, "kibibit", "B"), 128)
        self.assertEqual(convert(1, "kibibits", "kibit"), 1)
        self.assertEqual(convert(1, "mebibit", "kibit"), 1024)
        self.assertEqual(convert(1, "mebibits", "Mibit"), 1)
        self.assertEqual(convert(1, "gibibit", "Mibit"), 1024)
        self.assertEqual(convert(1, "tebibit", "Gibit"), 1024)
        self.assertEqual(convert(1, "pebibit", "Tibit"), 1024)
        self.assertEqual(convert(1, "exbibit", "Pibit"), 1024)

    def test_bits_are_case_insensitive(self):
        self.assertEqual(convert(8, "BIT", "B"), 1)
        self.assertEqual(convert(1, "mbit", "b"), 125_000)
        self.assertEqual(convert(1, "MBIT", "KB"), 125)
        self.assertEqual(convert(1, "Kibit", "B"), 128)

    def test_bit_category(self):
        self.assertEqual(find_category("bit"), "data")
        self.assertEqual(find_category("mbit"), "data")
        self.assertEqual(find_category("kibit"), "data")
        self.assertIn("bit", list_units("data"))
        self.assertIn("mbit", list_units("data"))
        self.assertIn("kibit", list_units("data"))

    def test_bits_do_not_convert_to_other_categories(self):
        with self.assertRaisesRegex(ValueError, "cannot convert data"):
            convert(1, "Mbit", "km")
        with self.assertRaisesRegex(ValueError, "cannot convert length"):
            convert(1, "km", "bit")

    def test_negative_bits_rejected(self):
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-1, "bit", "B")
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-100, "Mbit", "KB")

    def test_bit_cli(self):
        self.assertEqual(main(["8", "bit", "B"]), 0)
        self.assertEqual(main(["100", "Mbit", "KB"]), 0)
        self.assertEqual(main(["1", "MiB", "Mbit"]), 0)
        self.assertEqual(main(["--list-units", "data"]), 0)

    def test_bits_in_repl(self):
        out = io.StringIO()
        code = interactive_loop(
            io.StringIO("8 bit B\n100 Mbit KB\n1 MiB Mbit\nquit\n"), out)
        self.assertEqual(code, 0)
        self.assertIn("8 bit = 1 B", out.getvalue())
        self.assertIn("100 Mbit = 12500 KB", out.getvalue())
        self.assertIn("1 MiB = 8.388608 Mbit", out.getvalue())


class PressureTest(unittest.TestCase):
    def test_reference_conversions(self):
        # Exact definitions: 1 atm = 101,325 Pa, 1 bar = 100,000 Pa.
        self.assertEqual(convert(1, "atm", "Pa"), 101325)
        self.assertEqual(convert(1, "bar", "Pa"), 100000)
        self.assertEqual(convert(1, "atm", "kPa"), 101.325)
        self.assertEqual(convert(1, "MPa", "bar"), 10)
        self.assertEqual(convert(1, "bar", "mbar"), 1000)
        self.assertEqual(convert(1, "mbar", "hPa"), 1)
        self.assertAlmostEqual(convert(1, "psi", "kPa"), 6.894757293168)
        self.assertAlmostEqual(convert(1, "atm", "psi"), 14.69594878, places=7)
        self.assertAlmostEqual(convert(1, "mmHg", "Pa"), 133.322387415)
        self.assertAlmostEqual(convert(1, "torr", "Pa"), 101325 / 760)

    def test_mmhg_and_torr_are_not_identical(self):
        # Conventional mmHg (mercury column) vs torr (exactly 1/760 atm):
        # they differ by ~1.4e-5 relative, so they are separate units.
        self.assertNotEqual(convert(1, "mmHg", "Pa"), convert(1, "torr", "Pa"))
        self.assertAlmostEqual(convert(760, "torr", "atm"), 1)
        self.assertAlmostEqual(convert(760, "mmHg", "atm"), 1.000000142, places=8)

    def test_pressure_aliases(self):
        self.assertEqual(convert(1, "pascal", "Pa"), 1)
        self.assertEqual(convert(1, "pascals", "Pa"), 1)
        self.assertEqual(convert(1, "kilopascal", "Pa"), 1000)
        self.assertEqual(convert(1, "atmospheres", "Pa"), 101325)
        self.assertEqual(convert(1, "millibar", "Pa"), 100)
        self.assertEqual(convert(1, "hectopascal", "Pa"), 100)
        self.assertAlmostEqual(
            convert(1, "pounds per square inch", "kPa"), 6.894757293168)
        self.assertAlmostEqual(
            convert(1, "millimeters of mercury", "Pa"), 133.322387415)

    def test_pressure_category(self):
        self.assertEqual(find_category("psi"), "pressure")
        self.assertEqual(find_category("atm"), "pressure")
        self.assertIn("psi", list_units("pressure"))
        self.assertIn("atm", list_units("pressure"))
        self.assertIn("pressure:", list_units(None))

    def test_pressure_does_not_convert_to_other_categories(self):
        with self.assertRaisesRegex(ValueError, "cannot convert pressure"):
            convert(1, "atm", "m")
        with self.assertRaisesRegex(ValueError, "cannot convert length"):
            convert(1, "km", "psi")


class FrequencyTest(unittest.TestCase):
    def test_reference_conversions(self):
        # Decimal SI prefixes: each step is exactly 1000x.
        self.assertEqual(convert(1, "kHz", "Hz"), 1000)
        self.assertEqual(convert(1, "MHz", "kHz"), 1000)
        self.assertEqual(convert(1, "GHz", "MHz"), 1000)
        self.assertEqual(convert(1, "THz", "GHz"), 1000)
        self.assertEqual(convert(1, "MHz", "Hz"), 1_000_000)
        self.assertEqual(convert(1, "GHz", "Hz"), 1_000_000_000)
        self.assertEqual(convert(2.4, "GHz", "MHz"), 2400)
        self.assertAlmostEqual(convert(1, "kHz", "MHz"), 0.001)

    def test_rpm_is_revolutions_per_minute(self):
        # 1 rpm = 1/60 Hz, so 60 rpm = 1 Hz exactly.
        self.assertEqual(convert(60, "rpm", "Hz"), 1)
        self.assertEqual(convert(3600, "rpm", "Hz"), 60)
        self.assertAlmostEqual(convert(1, "rpm", "Hz"), 1 / 60)
        self.assertEqual(convert(1, "Hz", "rpm"), 60)
        self.assertEqual(convert(120, "rpm", "kHz"), 0.002)

    def test_frequency_aliases(self):
        self.assertEqual(convert(1, "hertz", "Hz"), 1)
        self.assertEqual(convert(1, "kilohertz", "Hz"), 1000)
        self.assertEqual(convert(1, "megahertz", "kHz"), 1000)
        self.assertEqual(convert(1, "gigahertz", "MHz"), 1000)
        self.assertEqual(convert(1, "terahertz", "GHz"), 1000)
        self.assertEqual(convert(60, "revolutions per minute", "Hz"), 1)
        self.assertEqual(convert(1, "revolution per minute", "Hz"), 1 / 60)
        self.assertEqual(convert(1, "rps", "Hz"), 1)
        self.assertEqual(convert(2, "revolutions per second", "Hz"), 2)

    def test_frequency_is_case_insensitive(self):
        self.assertEqual(convert(1, "hz", "khz"), 0.001)
        self.assertEqual(convert(1, "MHZ", "KHZ"), 1000)
        self.assertEqual(convert(60, "RPM", "HZ"), 1)

    def test_frequency_category(self):
        self.assertEqual(find_category("hz"), "frequency")
        self.assertEqual(find_category("rpm"), "frequency")
        self.assertIn("hz", list_units("frequency"))
        self.assertIn("rpm", list_units("frequency"))
        self.assertIn("frequency:", list_units(None))

    def test_frequency_does_not_convert_to_other_categories(self):
        with self.assertRaisesRegex(ValueError, "cannot convert frequency"):
            convert(1, "Hz", "m")
        with self.assertRaisesRegex(ValueError, "cannot convert time"):
            convert(1, "s", "Hz")

    def test_negative_frequency_rejected(self):
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-1, "Hz", "kHz")
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-60, "rpm", "Hz")

    def test_frequency_cli(self):
        self.assertEqual(main(["1", "MHz", "kHz"]), 0)
        self.assertEqual(main(["3600", "rpm", "Hz"]), 0)
        self.assertEqual(main(["--list-units", "frequency"]), 0)


class EnergyTest(unittest.TestCase):
    def test_reference_conversions(self):
        # Decimal SI prefixes: each step is exactly 1000x.
        self.assertEqual(convert(1, "kJ", "J"), 1000)
        self.assertEqual(convert(1, "MJ", "kJ"), 1000)
        self.assertEqual(convert(1, "GJ", "MJ"), 1000)
        self.assertEqual(convert(1, "MJ", "J"), 1_000_000)
        self.assertEqual(convert(1, "GJ", "J"), 1_000_000_000)
        # Watt-hours are exact: 1 Wh = 3600 J, 1 kWh = 3,600,000 J.
        self.assertEqual(convert(1, "Wh", "J"), 3600)
        self.assertEqual(convert(1, "kWh", "J"), 3_600_000)
        self.assertEqual(convert(1, "kWh", "Wh"), 1000)
        self.assertEqual(convert(1, "kWh", "MJ"), 3.6)
        # Thermochemical calorie: 1 cal = 4.184 J exactly.
        self.assertEqual(convert(1, "cal", "J"), 4.184)
        self.assertEqual(convert(1, "kcal", "cal"), 1000)
        self.assertEqual(convert(1, "kcal", "J"), 4184)
        self.assertAlmostEqual(convert(1000, "cal", "kcal"), 1)
        # International Table BTU: 1 BTU = 1055.05585262 J exactly.
        self.assertAlmostEqual(convert(1, "BTU", "J"), 1055.05585262)
        self.assertAlmostEqual(convert(1, "BTU", "kJ"), 1.05505585262)
        self.assertAlmostEqual(convert(1, "BTU", "cal"),
                               1055.05585262 / 4.184)
        self.assertAlmostEqual(convert(1, "kWh", "kcal"),
                               3_600_000 / 4184)

    def test_energy_aliases(self):
        self.assertEqual(convert(1, "joule", "J"), 1)
        self.assertEqual(convert(2, "joules", "J"), 2)
        self.assertEqual(convert(1, "kilojoule", "J"), 1000)
        self.assertEqual(convert(1, "kilojoules", "kJ"), 1)
        self.assertEqual(convert(1, "megajoule", "kJ"), 1000)
        self.assertEqual(convert(1, "gigajoule", "MJ"), 1000)
        self.assertEqual(convert(1, "watt hour", "J"), 3600)
        self.assertEqual(convert(1, "watt hours", "Wh"), 1)
        self.assertEqual(convert(1, "watt-hour", "J"), 3600)
        self.assertEqual(convert(1, "kilowatt hour", "Wh"), 1000)
        self.assertEqual(convert(1, "kilowatt hours", "kWh"), 1)
        self.assertEqual(convert(1, "kilowatt-hour", "Wh"), 1000)
        self.assertEqual(convert(1, "calorie", "J"), 4.184)
        self.assertEqual(convert(1, "calories", "cal"), 1)
        self.assertEqual(convert(1, "kilocalorie", "J"), 4184)
        self.assertEqual(convert(1, "kilocalories", "cal"), 1000)
        # A food Calorie is a kilocalorie, not a small calorie.
        self.assertEqual(convert(1, "food calorie", "kcal"), 1)
        self.assertEqual(convert(1, "food calories", "cal"), 1000)
        self.assertEqual(convert(1, "btus", "BTU"), 1)
        self.assertAlmostEqual(
            convert(1, "british thermal unit", "J"), 1055.05585262)
        self.assertAlmostEqual(
            convert(1, "british thermal units", "kJ"), 1.05505585262)

    def test_energy_is_case_insensitive(self):
        self.assertEqual(convert(1, "kwh", "j"), 3_600_000)
        self.assertEqual(convert(1, "KWH", "J"), 3_600_000)
        self.assertEqual(convert(1, "BTU", "J"), 1055.05585262)
        self.assertEqual(convert(1, "btu", "j"), 1055.05585262)
        self.assertEqual(convert(1, "KCAL", "CAL"), 1000)

    def test_energy_category(self):
        self.assertEqual(find_category("j"), "energy")
        self.assertEqual(find_category("kwh"), "energy")
        self.assertEqual(find_category("btu"), "energy")
        self.assertIn("j", list_units("energy"))
        self.assertIn("kwh", list_units("energy"))
        self.assertIn("btu", list_units("energy"))
        self.assertIn("energy:", list_units(None))

    def test_energy_does_not_convert_to_other_categories(self):
        with self.assertRaisesRegex(ValueError, "cannot convert energy"):
            convert(1, "J", "m")
        with self.assertRaisesRegex(ValueError, "cannot convert length"):
            convert(1, "km", "kWh")

    def test_negative_energy_rejected(self):
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-1, "J", "kJ")
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-1, "kWh", "J")

    def test_energy_cli(self):
        self.assertEqual(main(["1", "kWh", "J"]), 0)
        self.assertEqual(main(["1", "BTU", "kJ"]), 0)
        self.assertEqual(main(["--list-units", "energy"]), 0)


class PowerTest(unittest.TestCase):
    def test_reference_conversions(self):
        # Decimal SI prefixes: each step is exactly 1000x.
        self.assertEqual(convert(1, "kW", "W"), 1000)
        self.assertEqual(convert(1, "MW", "kW"), 1000)
        self.assertEqual(convert(1, "GW", "MW"), 1000)
        self.assertEqual(convert(1, "MW", "W"), 1_000_000)
        self.assertEqual(convert(1, "GW", "W"), 1_000_000_000)
        # Mechanical horsepower: 1 hp = 745.699872 W exactly.
        self.assertEqual(convert(1, "hp", "W"), 745.699872)
        self.assertAlmostEqual(convert(1, "hp", "kW"), 0.745699872)
        self.assertAlmostEqual(convert(1, "kW", "hp"),
                               1000 / 745.699872)
        # International Table BTU per hour: 1055.05585262 J / 3600 s.
        self.assertAlmostEqual(convert(1, "BTU/h", "W"),
                               1055.05585262 / 3600.0)
        self.assertAlmostEqual(convert(12000, "BTU/h", "kW"),
                               12000 * 1055.05585262 / 3600.0 / 1000.0)
        self.assertAlmostEqual(convert(1, "hp", "BTU/h"),
                               745.699872 / (1055.05585262 / 3600.0))

    def test_power_aliases(self):
        self.assertEqual(convert(1, "watt", "W"), 1)
        self.assertEqual(convert(2, "watts", "W"), 2)
        self.assertEqual(convert(1, "kilowatt", "W"), 1000)
        self.assertEqual(convert(1, "kilowatts", "kW"), 1)
        self.assertEqual(convert(1, "megawatt", "kW"), 1000)
        self.assertEqual(convert(1, "gigawatt", "MW"), 1000)
        self.assertEqual(convert(1, "horsepower", "W"), 745.699872)
        self.assertEqual(convert(1, "horsepowers", "hp"), 1)
        self.assertAlmostEqual(convert(1, "btu per hour", "W"),
                               1055.05585262 / 3600.0)
        self.assertAlmostEqual(convert(1, "btus per hour", "BTU/h"), 1)

    def test_power_is_case_insensitive(self):
        self.assertEqual(convert(1, "kw", "w"), 1000)
        self.assertEqual(convert(1, "KW", "W"), 1000)
        self.assertEqual(convert(1, "HP", "W"), 745.699872)
        self.assertEqual(convert(1, "hp", "w"), 745.699872)

    def test_power_category(self):
        self.assertEqual(find_category("w"), "power")
        self.assertEqual(find_category("kw"), "power")
        self.assertEqual(find_category("hp"), "power")
        self.assertEqual(find_category("btu/h"), "power")
        self.assertIn("w", list_units("power"))
        self.assertIn("hp", list_units("power"))
        self.assertIn("btu/h", list_units("power"))
        self.assertIn("power:", list_units(None))

    def test_power_does_not_convert_to_other_categories(self):
        with self.assertRaisesRegex(ValueError, "cannot convert power"):
            convert(1, "W", "J")
        with self.assertRaisesRegex(ValueError, "cannot convert energy"):
            convert(1, "kWh", "kW")

    def test_negative_power_rejected(self):
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-1, "W", "kW")
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-1, "hp", "W")

    def test_power_cli(self):
        self.assertEqual(main(["1", "hp", "kW"]), 0)
        self.assertEqual(main(["1", "kW", "W"]), 0)
        self.assertEqual(main(["--list-units", "power"]), 0)
        self.assertEqual(main(["12000", "BTU/h", "W"]), 0)


class AngleTest(unittest.TestCase):
    def test_reference_conversions(self):
        # Base unit is the radian; a full turn is 2*pi rad = 360 deg.
        self.assertAlmostEqual(convert(180, "deg", "rad"), math.pi)
        self.assertAlmostEqual(convert(360, "deg", "rad"), 2 * math.pi)
        self.assertAlmostEqual(convert(1, "rad", "deg"), 180 / math.pi)
        self.assertAlmostEqual(convert(1, "turn", "deg"), 360)
        self.assertAlmostEqual(convert(1, "turn", "rad"), 2 * math.pi)
        self.assertAlmostEqual(convert(1, "turn", "grad"), 400)
        self.assertAlmostEqual(convert(0.5, "turn", "deg"), 180)
        # A grad (gon) is 1/400 of a turn: 100 grad = 90 deg.
        self.assertAlmostEqual(convert(100, "grad", "deg"), 90)
        self.assertAlmostEqual(convert(1, "grad", "deg"), 0.9)
        self.assertAlmostEqual(convert(90, "deg", "grad"), 100)
        self.assertAlmostEqual(convert(1, "grad", "rad"), math.pi / 200)
        # 1 deg = 60 arcmin = 3600 arcsec.
        self.assertEqual(convert(1, "deg", "arcmin"), 60)
        self.assertEqual(convert(1, "deg", "arcsec"), 3600)
        self.assertEqual(convert(1, "arcmin", "arcsec"), 60)
        self.assertAlmostEqual(convert(30, "arcmin", "deg"), 0.5)
        self.assertAlmostEqual(convert(90, "arcsec", "arcmin"), 1.5)
        # A NATO angular mil is 1/6400 of a turn — not a milliradian.
        self.assertAlmostEqual(convert(6400, "mil", "turn"), 1)
        self.assertAlmostEqual(convert(1, "mil", "rad"), 2 * math.pi / 6400)
        self.assertAlmostEqual(convert(1, "mil", "deg"), 360 / 6400)
        self.assertNotEqual(convert(1, "mil", "rad"), 0.001)

    def test_angle_aliases(self):
        self.assertAlmostEqual(convert(1, "degree", "rad"), math.pi / 180)
        self.assertAlmostEqual(convert(2, "degrees", "deg"), 2)
        self.assertEqual(convert(1, "radian", "deg"), 180 / math.pi)
        self.assertEqual(convert(1, "radians", "rad"), 1)
        self.assertAlmostEqual(convert(1, "gradian", "deg"), 0.9)
        self.assertAlmostEqual(convert(1, "gon", "grad"), 1)
        self.assertAlmostEqual(convert(1, "revolution", "deg"), 360)
        self.assertAlmostEqual(convert(1, "revolutions", "turn"), 1)
        self.assertAlmostEqual(convert(1, "rev", "deg"), 360)
        self.assertAlmostEqual(convert(1, "circle", "turn"), 1)
        self.assertEqual(convert(1, "arc minute", "arcsec"), 60)
        self.assertEqual(convert(2, "arc minutes", "arcsec"), 120)
        self.assertEqual(convert(1, "arc second", "arcsec"), 1)
        self.assertEqual(convert(1, "arc seconds", "arcmin"), 1 / 60)
        self.assertAlmostEqual(convert(1, "mils", "mil"), 1)
        self.assertAlmostEqual(convert(1, "angular mil", "mil"), 1)

    def test_angle_is_case_insensitive(self):
        self.assertAlmostEqual(convert(180, "DEG", "RAD"), math.pi)
        self.assertAlmostEqual(convert(1, "TURN", "DEG"), 360)
        self.assertAlmostEqual(convert(1, "Grad", "Deg"), 0.9)

    def test_angle_category(self):
        self.assertEqual(find_category("deg"), "angle")
        self.assertEqual(find_category("rad"), "angle")
        self.assertEqual(find_category("turn"), "angle")
        self.assertEqual(find_category("mil"), "angle")
        self.assertIn("deg", list_units("angle"))
        self.assertIn("rad", list_units("angle"))
        self.assertIn("turn", list_units("angle"))
        self.assertIn("mil", list_units("angle"))
        self.assertIn("angle:", list_units(None))

    def test_angle_does_not_convert_to_other_categories(self):
        with self.assertRaisesRegex(ValueError, "cannot convert angle"):
            convert(1, "deg", "m")
        with self.assertRaisesRegex(ValueError, "cannot convert length"):
            convert(1, "km", "rad")

    def test_negative_angle_rejected(self):
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-90, "deg", "rad")
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-1, "turn", "deg")

    def test_angle_cli(self):
        self.assertEqual(main(["180", "deg", "rad"]), 0)
        self.assertEqual(main(["1", "turn", "deg"]), 0)
        self.assertEqual(main(["1", "revolution", "grad"]), 0)
        self.assertEqual(main(["--list-units", "angle"]), 0)

    def test_angle_in_repl(self):
        out = io.StringIO()
        code = interactive_loop(
            io.StringIO("180 deg rad\n1 turn grad\nquit\n"), out)
        self.assertEqual(code, 0)
        self.assertIn("180 deg = 3.141592654 rad", out.getvalue())
        self.assertIn("1 turn = 400 grad", out.getvalue())


class TorqueTest(unittest.TestCase):
    def test_reference_values(self):
        # 1 lbf-ft = 1.3558179483314004 N*m exactly (1 lbf =
        # 0.45359237 kg * 9.80665 m/s^2, 1 ft = 0.3048 m).
        self.assertEqual(convert(1, "lbf-ft", "Nm"), 1.3558179483314004)
        self.assertAlmostEqual(convert(100, "Nm", "lbf-ft"),
                               73.75621492772655, places=10)
        self.assertEqual(convert(1, "kNm", "Nm"), 1000)
        self.assertEqual(convert(100, "Ncm", "Nm"), 1)
        self.assertEqual(convert(1, "kgf-m", "Nm"), 9.80665)
        self.assertAlmostEqual(convert(1, "lbf-in", "Nm"),
                               0.1129848290276167, places=15)
        self.assertAlmostEqual(convert(1, "ozf-in", "Nm"),
                               0.007061551814226043, places=15)
        self.assertAlmostEqual(convert(12, "lbf-in", "lbf-ft"), 1)
        self.assertAlmostEqual(convert(16, "ozf-in", "lbf-in"), 1)

    def test_aliases(self):
        self.assertEqual(convert(1, "newton meter", "Nm"), 1)
        self.assertEqual(convert(1, "newton metres", "Nm"), 1)
        self.assertEqual(convert(1, "N·m", "Nm"), 1)
        self.assertEqual(convert(1, "N-m", "Nm"), 1)
        self.assertEqual(convert(1, "pound foot", "lbf-ft"), 1)
        self.assertEqual(convert(1, "pound-feet", "lbf-ft"), 1)
        self.assertEqual(convert(1, "ft-lb", "lbf-ft"), 1)
        self.assertEqual(convert(1, "lb-ft", "lbf-ft"), 1)
        self.assertEqual(convert(1, "inch pound", "lbf-in"), 1)
        self.assertEqual(convert(1, "kg-m", "kgf-m"), 1)
        self.assertEqual(convert(1, "ounce force inch", "ozf-in"), 1)
        self.assertEqual(convert(1, "kilonewton meter", "kNm"), 1)

    def test_torque_is_not_energy(self):
        # Same dimensions as energy, different category on purpose:
        # a torque wrench setting is not a number of joules.
        with self.assertRaisesRegex(ValueError, "cannot convert"):
            convert(1, "Nm", "J")
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-1, "Nm", "lbf-ft")

    def test_list_units_and_repl(self):
        self.assertEqual(
            list_units("torque"),
            "torque: nm, knm, ncm, lbf-ft, lbf-in, kgf-m, ozf-in")
        self.assertIn("torque: nm", list_units(None))
        out = io.StringIO()
        code = interactive_loop(
            io.StringIO("100 Nm lbf-ft\n1 pound foot Nm\n"
                        "list torque\nquit\n"), out)
        self.assertEqual(code, 0)
        self.assertIn("100 Nm = 73.75621493 lbf-ft", out.getvalue())
        self.assertIn("1 pound foot = 1.355817948 Nm", out.getvalue())
        self.assertIn("torque: nm, knm", out.getvalue())


class TonFixTest(unittest.TestCase):
    def test_ton_is_the_us_short_ton(self):
        # REGRESSION: "ton" used to map to "t" (the metric tonne,
        # 1000 kg), so "1 ton lb" silently answered 2204.62 instead
        # of 2000 — a US short ton is exactly 2000 lb.
        self.assertEqual(convert(1, "ton", "lb"), 2000)
        self.assertEqual(convert(1, "tons", "lb"), 2000)
        self.assertEqual(convert(1, "ton", "kg"), 907.18474)
        self.assertEqual(convert(1, "short ton", "lb"), 2000)
        self.assertEqual(convert(1, "short tons", "kg"), 907.18474)
        self.assertEqual(convert(1, "uston", "lb"), 2000)

    def test_tonne_is_still_the_metric_tonne(self):
        self.assertEqual(convert(1, "tonne", "kg"), 1000)
        self.assertEqual(convert(1, "tonnes", "kg"), 1000)
        self.assertEqual(convert(1, "t", "kg"), 1000)
        self.assertNotEqual(convert(1, "ton", "kg"),
                            convert(1, "tonne", "kg"))

    def test_long_ton_is_2240_lb(self):
        self.assertEqual(convert(1, "long ton", "lb"), 2240)
        self.assertEqual(convert(1, "long tons", "lb"), 2240)
        self.assertEqual(convert(1, "ukton", "kg"), 1016.0469088)
        self.assertEqual(convert(1, "imperial ton", "lb"), 2240)

    def test_ton_category(self):
        self.assertEqual(find_category("uston"), "weight")
        self.assertEqual(find_category("ukton"), "weight")
        self.assertIn("uston", list_units("weight"))
        self.assertIn("ukton", list_units("weight"))

    def test_ton_cli(self):
        self.assertEqual(main(["1", "ton", "lb"]), 0)
        self.assertEqual(main(["1", "short ton", "kg"]), 0)
        self.assertEqual(main(["1", "long ton", "lb"]), 0)


class VersionTest(unittest.TestCase):
    def test_version_is_1_16_0(self):
        self.assertEqual(__version__, "1.16.0")
        self.assertIn("angle", UNITS)
        self.assertIn("bit", UNITS["data"])
        self.assertIn("mpg", FUEL_ECONOMY)
        self.assertIn("l/100km", FUEL_ECONOMY)
        self.assertIn("volume-flow", UNITS)
        self.assertIn("l/min", UNITS["volume-flow"])


class NegativeValuesTest(unittest.TestCase):
    def test_negative_non_temperature_rejected(self):
        for args in ((-5, "km", "mi"), (-1, "KB", "B"), (-2.5, "kg", "lb"),
                     (-1, "m2", "cm2"), (-1, "l", "ml"), (-1, "h", "min"),
                     (-10, "km/h", "m/s"), (-1, "atm", "kPa")):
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

    def test_intermediate_overflow_and_underflow(self):
        # REGRESSION: conversions went through the base unit
        # (value * src_factor / dst_factor), so the intermediate
        # could overflow even when the result fits: "1e308 mi km"
        # failed as "too large" although 1.609344e308 km is
        # representable. The other end underflowed silently:
        # "5e-324 mm km" printed "= 0 km" with exit code 0 for a
        # non-zero input. Both ends now scale by powers of two, and
        # a genuinely unrepresentable result fails loudly.
        self.assertEqual(convert(1e308, "mi", "km"), 1.609344e308)
        with self.assertRaisesRegex(ValueError, "too small to represent"):
            convert(5e-324, "mm", "km")
        # A genuinely too-large result still fails the same way, and
        # zero still converts to zero everywhere.
        with self.assertRaisesRegex(ValueError, "too large to represent"):
            convert(1e308, "km", "mm")
        self.assertEqual(convert(0, "mm", "km"), 0)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["5e-324", "mm", "km"]), 2)
        self.assertEqual(main(["1e308", "mi", "km"]), 0)

    def test_cli_exit_codes(self):
        self.assertEqual(main(["1", "KB", "B"]), 0)
        self.assertEqual(main(["1", "KiB", "B"]), 0)
        self.assertEqual(main(["-5", "km", "mi"]), 2)
        self.assertEqual(main(["1", "KB", "km"]), 2)
        self.assertEqual(main(["--list-units", "data"]), 0)
        self.assertEqual(main(["--list-units", "bogus"]), 2)

    def test_non_numeric_value_returns_2_with_clean_error(self):
        # REGRESSION: with argparse type=float on the value argument,
        # "convert.py abc km mi" raised SystemExit(2) with argparse's
        # usage dump instead of main() returning 2 with the tool's
        # one-line "error: ..." message like every other failure.
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(main(["abc", "km", "mi"]), 2)
        self.assertIn("error: invalid value: 'abc' is not a number",
                      err.getvalue())
        # ... while genuinely numeric spellings still work, and
        # "nan"/"inf" still fail cleanly via convert()'s finite check.
        self.assertEqual(main(["1.5e3", "km", "m"]), 0)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["nan", "km", "mi"]), 2)
            self.assertEqual(main(["inf", "km", "mi"]), 2)

    def test_singular_meter_per_second_alias(self):
        # "meters per second" worked but the singular "meter per second"
        # (and "metre per second") used to fail with "unknown unit",
        # unlike the singular "foot per second" and "kilometer per hour"
        # which were already aliased.
        self.assertEqual(convert(1, "meter per second", "m/s"), 1)
        self.assertEqual(convert(1, "metre per second", "m/s"), 1)
        self.assertAlmostEqual(
            convert(1, "meter per second", "km/h"), 3.6)
        self.assertEqual(convert(1, "meters per second", "m/s"), 1)

    def test_abbreviated_per_unit_speed_aliases(self):
        # The full-word forms ("kilometer per hour", "meter per second",
        # "foot per second") worked, but the abbreviated forms ("km per
        # hour", "m per second", "ft per second") used to fail with
        # "unknown unit" — the aliases were simply missing.
        self.assertAlmostEqual(
            convert(1, "km per hour", "m/s"), 1000.0 / 3600.0)
        self.assertAlmostEqual(
            convert(1, "km per hour", "km/h"), 1)
        self.assertAlmostEqual(convert(1, "m per second", "km/h"), 3.6)
        self.assertEqual(convert(1, "m per second", "m/s"), 1)
        self.assertEqual(convert(1, "ft per second", "m/s"), 0.3048)
        self.assertAlmostEqual(
            convert(1, "ft per second", "km/h"), 0.3048 * 3.6)

    def test_format_number(self):
        self.assertEqual(format_number(0), "0")
        self.assertEqual(format_number(10000), "10000")
        self.assertEqual(format_number(0.621371192237334), "0.6213711922")

    def test_no_alias_key_contains_a_space(self):
        # REGRESSION: normalise() strips spaces before looking a unit
        # up, so an ALIASES key containing a space can never match —
        # the "fl oz" key sat in ALIASES, dead, while "fl oz" only
        # worked because it normalises to the canonical "floz" unit.
        spaced = [key for key in ALIASES if " " in key]
        self.assertEqual(spaced, [])
        # ... and the spaced form still converts, via the canonical unit.
        self.assertAlmostEqual(convert(1, "fl oz", "ml"), 29.5735295625)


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

    def test_multi_word_units_work_in_repl(self):
        # The CLI takes quoted multi-word units ("fl oz", "square foot");
        # the REPL has no quoting, so it used to reject these lines with
        # "expected: <value> <from_unit> <to_unit>" instead of converting.
        code, out = self.run_repl(
            "1 fl oz ml\n1 square foot m2\n"
            "1 kilometer per hour m/s\nquit\n")
        self.assertEqual(code, 0)
        self.assertIn("1 fl oz = 29.57352956 ml", out)
        self.assertIn("1 square foot = 0.09290304 m2", out)
        self.assertIn("1 kilometer per hour = 0.2777777778 m/s", out)

    def test_multi_word_units_still_error_when_ambiguous(self):
        # "1 m s" is length vs time: no single-category reading, so the
        # precise cross-category error is reported — and the session
        # carries on afterwards.
        code, out = self.run_repl("1 m s\n1 km mi\nquit\n")
        self.assertEqual(code, 0)
        self.assertIn("error: cannot convert length (m) to time (s)", out)
        self.assertIn("1 km = 0.6213711922 mi", out)

    def test_abbreviated_per_unit_speed_aliases_in_repl(self):
        code, out = self.run_repl(
            "1 km per hour m/s\n1 m per second km/h\n"
            "1 ft per second m/s\nquit\n")
        self.assertEqual(code, 0)
        self.assertIn("1 km per hour = 0.2777777778 m/s", out)
        self.assertIn("1 m per second = 3.6 km/h", out)
        self.assertIn("1 ft per second = 0.3048 m/s", out)

    def test_energy_in_repl(self):
        code, out = self.run_repl(
            "1 kWh J\n1 BTU kJ\n1 food calorie cal\nquit\n")
        self.assertEqual(code, 0)
        self.assertIn("1 kWh = 3600000 J", out)
        self.assertIn("1 BTU = 1.055055853 kJ", out)
        self.assertIn("1 food calorie = 1000 cal", out)

    def test_singular_meter_per_second_in_repl(self):
        code, out = self.run_repl(
            "1 meter per second km/h\n1 metre per second m/s\nquit\n")
        self.assertEqual(code, 0)
        self.assertIn("1 meter per second = 3.6 km/h", out)
        self.assertIn("1 metre per second = 1 m/s", out)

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


class PrecisionTest(unittest.TestCase):
    def run_main(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_precision_fixed_decimal_places(self):
        code, out, _ = self.run_main(["1", "km", "mi", "--precision", "2"])
        self.assertEqual((code, out.strip()), (0, "1.00 km = 0.62 mi"))
        code, out, _ = self.run_main(["1", "km", "mi", "--precision", "0"])
        self.assertEqual(out.strip(), "1 km = 1 mi")
        code, out, _ = self.run_main(
            ["2.5", "kg", "lb", "--precision", "4"])
        self.assertEqual(out.strip(), "2.5000 kg = 5.5116 lb")

    def test_precision_format_number(self):
        self.assertEqual(format_number(0.6213711922, 2), "0.62")
        self.assertEqual(format_number(32, 2), "32.00")
        # A tiny negative rounding to zero must not show "-0.00".
        self.assertEqual(format_number(-0.0001, 2), "0.00")
        self.assertEqual(format_number(-40, 1), "-40.0")

    def test_precision_rejects_bad_values(self):
        for bad in ("-1", "16", "abc", "1.5"):
            code, _, err = self.run_main(
                ["1", "km", "mi", "--precision", bad])
            self.assertEqual(code, 2, bad)
            self.assertIn("--precision", err)

    def test_precision_with_list_units_rejected(self):
        code, _, err = self.run_main(
            ["--list-units", "data", "--precision", "2"])
        self.assertEqual(code, 2)
        self.assertIn("--precision cannot be combined", err)

    def test_precision_applies_in_repl(self):
        out = io.StringIO()
        code = interactive_loop(io.StringIO("1 km mi\nquit\n"), out,
                                precision=3)
        self.assertEqual(code, 0)
        self.assertIn("1.000 km = 0.621 mi", out.getvalue())

    def test_version_flag(self):
        # REGRESSION: __version__ existed but --version was an
        # unrecognized argument (argparse usage dump, exit 2).
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit) as ctx:
                main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn(__version__, out.getvalue())



class DensityTest(unittest.TestCase):
    def test_metric_reference_values(self):
        # Exact powers of ten: 1 g/cm3 = 1 g/ml = 1 kg/l = 1 t/m3 =
        # 1000 kg/m3, 1 g/l = 1 kg/m3, 1 mg/l = 0.001 kg/m3.
        self.assertEqual(convert(1, "g/cm3", "kg/m3"), 1000)
        self.assertEqual(convert(1, "g/ml", "kg/m3"), 1000)
        self.assertEqual(convert(1, "kg/l", "g/cm3"), 1)
        self.assertEqual(convert(1, "t/m3", "kg/m3"), 1000)
        self.assertEqual(convert(1, "g/l", "kg/m3"), 1)
        self.assertEqual(convert(1000, "mg/l", "g/l"), 1)
        self.assertAlmostEqual(convert(997, "kg/m3", "g/cm3"), 0.997)

    def test_imperial_reference_values(self):
        # Derived from the exact definitions 1 lb = 0.45359237 kg,
        # 1 ft = 0.3048 m, 1 in = 0.0254 m, 1 US gal = 3.785411784 l.
        self.assertAlmostEqual(convert(1, "lb/ft3", "kg/m3"),
                               0.45359237 / 0.3048 ** 3, places=12)
        self.assertAlmostEqual(convert(1, "lb/ft3", "kg/m3"),
                               16.018463373960138, places=12)
        self.assertAlmostEqual(convert(1, "lb/in3", "kg/m3"),
                               0.45359237 / 0.0254 ** 3, places=9)
        self.assertAlmostEqual(convert(1, "lb/gal", "kg/m3"),
                               0.45359237 / 0.003785411784, places=10)
        # oz is the avoirdupois ounce (mass), so oz/gal is lb/gal / 16.
        self.assertAlmostEqual(convert(16, "oz/gal", "lb/gal"), 1)
        self.assertAlmostEqual(convert(1000, "kg/m3", "lb/ft3"),
                               62.42796057614462, places=10)
        self.assertAlmostEqual(convert(1728, "lb/ft3", "lb/in3"), 1)

    def test_aliases(self):
        self.assertEqual(convert(1, "kg/m³", "kg/m3"), 1)
        self.assertEqual(convert(1, "kg/m^3", "kg/m3"), 1)
        self.assertEqual(convert(1, "g/cc", "g/cm3"), 1)
        self.assertEqual(convert(1, "g/cm³", "kg/m3"), 1000)
        self.assertEqual(convert(1, "kilograms per cubic metre", "kg/m3"), 1)
        self.assertEqual(convert(1, "grams per cubic centimeter", "g/cm3"), 1)
        self.assertEqual(convert(1, "pounds per cubic foot", "lb/ft3"), 1)
        self.assertEqual(convert(1, "pound per cubic inch", "lb/in3"), 1)
        self.assertEqual(convert(1, "pounds per gallon", "lb/gal"), 1)
        self.assertEqual(convert(1, "ounces per gallon", "oz/gal"), 1)
        self.assertEqual(convert(1, "tonnes per cubic meter", "t/m3"), 1)
        self.assertEqual(convert(1, "grams per liter", "g/l"), 1)

    def test_density_is_its_own_category(self):
        self.assertEqual(find_category("kg/m3"), "density")
        self.assertEqual(find_category("lb/ft3"), "density")
        for args in ((1, "kg/m3", "kg"), (1, "g/cm3", "g"),
                     (1, "lb/gal", "gal"), (1, "kg/l", "l")):
            with self.assertRaisesRegex(ValueError, "cannot convert",
                                        msg=str(args)):
                convert(*args)
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-1, "g/cm3", "kg/m3")

    def test_list_units_cli_and_repl(self):
        self.assertEqual(
            list_units("density"),
            "density: kg/m3, g/cm3, g/ml, kg/l, g/l, mg/l, t/m3, "
            "lb/ft3, lb/in3, lb/gal, oz/gal")
        self.assertIn("density: kg/m3", list_units(None))
        out = io.StringIO()
        code = interactive_loop(
            io.StringIO("1 g/cm3 kg/m3\n"
                        "1 pounds per cubic foot kg/m3\n"
                        "list density\nquit\n"), out)
        self.assertEqual(code, 0)
        self.assertIn("1 g/cm3 = 1000 kg/m3", out.getvalue())
        self.assertIn("1 pounds per cubic foot = 16.01846337 kg/m3",
                      out.getvalue())
        self.assertIn("density: kg/m3", out.getvalue())


class FuelEconomyTest(unittest.TestCase):
    # Exact definitions: 1 mi = 1.609344 km, 1 US gal = 3.785411784 l,
    # 1 imperial gal = 4.54609 l. Base unit km/l; l/100km is the
    # reciprocal direction (km/l = 100 / (l/100km)).
    MPG_KM_L = 1.609344 / 3.785411784
    MPG_UK_KM_L = 1.609344 / 4.54609

    def test_reference_values(self):
        self.assertAlmostEqual(convert(1, "mpg", "km/l"), self.MPG_KM_L,
                               places=15)
        self.assertAlmostEqual(convert(1, "mpg-uk", "km/l"),
                               self.MPG_UK_KM_L, places=15)
        self.assertEqual(convert(1, "mi/l", "km/l"), 1.609344)
        self.assertEqual(convert(1, "mi/l", "mpg"), 3.785411784)
        self.assertEqual(convert(1, "mi/l", "mpg-uk"), 4.54609)
        self.assertAlmostEqual(convert(15, "km/l", "mpg"), 35.2821875)
        self.assertAlmostEqual(convert(10, "km/l", "mpg"),
                               23.52145833333333, places=12)

    def test_l_per_100km_is_the_reciprocal_direction(self):
        # l/100km = 235.214583.../mpg (US) and 282.480936.../mpg-uk:
        # a thriftier car has a HIGHER mpg but a LOWER l/100km.
        self.assertAlmostEqual(convert(1, "mpg", "l/100km"),
                               235.21458333333334, places=11)
        self.assertAlmostEqual(convert(30, "mpg", "l/100km"),
                               7.840486111111111, places=12)
        self.assertAlmostEqual(convert(8, "l/100km", "mpg"),
                               29.401822916666667, places=12)
        self.assertAlmostEqual(convert(1, "mpg-uk", "l/100km"),
                               282.4809363318222, places=10)
        self.assertAlmostEqual(convert(30, "mpg-uk", "l/100km"),
                               9.416031211060739, places=12)
        self.assertEqual(convert(10, "km/l", "l/100km"), 10)
        self.assertEqual(convert(8, "l/100km", "km/l"), 12.5)
        self.assertAlmostEqual(convert(1, "mi/l", "l/100km"),
                               100 / 1.609344, places=12)
        # Round trip through the reciprocal and back.
        self.assertAlmostEqual(
            convert(convert(30, "mpg", "l/100km"), "l/100km", "mpg"), 30)
        self.assertGreater(convert(40, "mpg", "l/100km"),
                           convert(50, "mpg", "l/100km"))

    def test_us_and_imperial_gallons_differ(self):
        # The imperial gallon is bigger, so the same economy is a
        # higher number in mpg-uk than in (US) mpg.
        self.assertNotEqual(convert(30, "mpg", "km/l"),
                            convert(30, "mpg-uk", "km/l"))
        self.assertAlmostEqual(convert(30, "mpg-uk", "mpg"),
                               24.980225538869664, places=12)
        self.assertAlmostEqual(
            convert(30, "mpg", "mpg-uk"),
            30 * 4.54609 / 3.785411784, places=12)

    def test_zero_and_negative(self):
        # Zero distance-per-volume is zero in the other
        # distance-per-volume units, and a unit converts to itself.
        self.assertEqual(convert(0, "mpg", "km/l"), 0)
        self.assertEqual(convert(0, "km/l", "mpg-uk"), 0)
        self.assertEqual(convert(0, "mpg", "mpg"), 0)
        self.assertEqual(convert(0, "l/100km", "l/100km"), 0)
        # But zero across the reciprocal is infinite, not 0 or inf.
        for args in ((0, "mpg", "l/100km"), (0, "l/100km", "mpg"),
                     (0, "km/l", "l/100km"), (0, "l/100km", "mi/l")):
            with self.assertRaisesRegex(ValueError, "infinite",
                                        msg=str(args)):
                convert(*args)
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-30, "mpg", "l/100km")
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-8, "l/100km", "mpg")

    def test_extreme_values_fail_loudly_not_inf_or_zero(self):
        # Representable extremes still convert (the km/l intermediate
        # of the first would overflow, the result does not).
        self.assertAlmostEqual(convert(1.2e308, "mi/l", "l/100km"),
                               5.17809326864445e-307, places=320)
        self.assertAlmostEqual(convert(1e308, "mpg", "l/100km"),
                               2.3521458333333334e-306, places=318)
        self.assertEqual(convert(1e308, "l/100km", "l/100km"), 1e308)
        with self.assertRaisesRegex(ValueError, "too large to represent"):
            convert(5e-324, "mpg", "l/100km")
        with self.assertRaisesRegex(ValueError, "too large to represent"):
            convert(1e308, "km/l", "mpg")
        with self.assertRaisesRegex(ValueError, "too small to represent"):
            convert(5e-324, "mpg", "km/l")

    def test_aliases(self):
        self.assertAlmostEqual(convert(30, "miles per gallon", "l/100km"),
                               7.840486111111111, places=12)
        self.assertAlmostEqual(convert(30, "miles-per-gallon", "mpg"), 30)
        self.assertAlmostEqual(convert(30, "mpg us", "mpg"), 30)
        self.assertAlmostEqual(convert(30, "imperial mpg", "mpg-uk"), 30)
        self.assertAlmostEqual(convert(30, "mpg uk", "mpg-uk"), 30)
        self.assertAlmostEqual(
            convert(30, "miles per imperial gallon", "mpg-uk"), 30)
        self.assertEqual(convert(8, "liters per 100 km", "km/l"), 12.5)
        self.assertEqual(convert(8, "litres per 100 kilometres", "km/l"),
                         12.5)
        self.assertEqual(convert(8, "l100km", "l/100km"), 8)
        self.assertEqual(convert(15, "kilometers per liter", "km/l"), 15)
        self.assertEqual(convert(15, "kpl", "km/l"), 15)
        self.assertEqual(convert(1, "miles per liter", "mi/l"), 1)
        # Case-insensitive like every other unit.
        self.assertAlmostEqual(convert(30, "MPG", "L/100KM"),
                               7.840486111111111, places=12)

    def test_category_list_cli_and_repl(self):
        self.assertEqual(find_category("mpg"), "fuel-economy")
        self.assertEqual(find_category("l/100km"), "fuel-economy")
        self.assertEqual(list_units("fuel-economy"),
                         "fuel-economy: mpg, mpg-uk, l/100km, km/l, mi/l")
        self.assertEqual(list_units("fuel economy"),
                         list_units("fuel-economy"))
        self.assertEqual(list_units("fuel"), list_units("fuel-economy"))
        self.assertIn("fuel-economy: mpg", list_units(None))
        for args in ((1, "mpg", "km"), (1, "mpg", "gal"),
                     (1, "l/100km", "l"), (1, "km/l", "km/h")):
            with self.assertRaisesRegex(ValueError, "cannot convert",
                                        msg=str(args)):
                convert(*args)
        self.assertEqual(main(["30", "mpg", "l/100km"]), 0)
        self.assertEqual(main(["--list-units", "fuel-economy"]), 0)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["0", "mpg", "l/100km"]), 2)
        out = io.StringIO()
        code = interactive_loop(
            io.StringIO("30 miles per gallon l/100km\n"
                        "8 liters per 100 km mpg\n"
                        "30 mpg uk l/100km\n"
                        "0 mpg l/100km\n"
                        "list fuel economy\nquit\n"), out)
        self.assertEqual(code, 0)
        self.assertIn("30 miles per gallon = 7.840486111 l/100km",
                      out.getvalue())
        self.assertIn("8 liters per 100 km = 29.40182292 mpg",
                      out.getvalue())
        self.assertIn("30 mpg uk = 9.416031211 l/100km", out.getvalue())
        self.assertIn("error: cannot convert 0 mpg to l/100km",
                      out.getvalue())
        self.assertIn("fuel-economy: mpg, mpg-uk", out.getvalue())


class AreaSuperscriptFixTest(unittest.TestCase):
    def test_superscript_and_caret_area_forms(self):
        # REGRESSION: density accepted the superscript spelling
        # ("kg/m³"), but the standard area spellings "m²" and "m^2"
        # (likewise cm², km², ft², mi²) failed with "unknown unit"
        # even though "m2"/"ft2"/"mi2" worked.
        self.assertEqual(convert(1, "m²", "cm2"), 10000)
        self.assertEqual(convert(1, "m^2", "cm2"), 10000)
        self.assertEqual(convert(1, "cm²", "m2"), 0.0001)
        self.assertEqual(convert(1, "km²", "m2"), 1000000)
        self.assertEqual(convert(1, "km^2", "ha"), 100)
        self.assertAlmostEqual(convert(1, "ft²", "m2"), 0.09290304)
        self.assertAlmostEqual(convert(1, "mi²", "km2"), 2.589988110336)
        self.assertEqual(main(["1", "m²", "cm2"]), 0)


class DegreeSymbolFixTest(unittest.TestCase):
    def test_degree_symbol_and_spelled_out_temperatures(self):
        # REGRESSION: "0 °C F", "32 °F C", "1 degrees celsius
        # fahrenheit" and "273.15 kelvins celsius" all failed with
        # "unknown unit" (exit 2), even though "degc"/"degf"/"kelvin"
        # worked — the most common way of writing a temperature was
        # the one form the converter rejected.
        self.assertEqual(convert(0, "°C", "F"), 32)
        self.assertEqual(convert(32, "°F", "C"), 0)
        self.assertEqual(convert(100, "℃", "℉"), 212)
        self.assertEqual(convert(0, "degrees celsius", "fahrenheit"), 32)
        self.assertEqual(convert(32, "degree fahrenheit", "celsius"), 0)
        self.assertEqual(convert(273.15, "kelvins", "celsius"), 0)
        # Kelvin takes no degree symbol, so "°K" stays unknown.
        with self.assertRaisesRegex(ValueError, "unknown unit"):
            convert(0, "°K", "C")


class VolumeFlowTest(unittest.TestCase):
    # Base unit m3/s. Exact definitions: 1 l = 0.001 m3, 1 ml =
    # 1 cm3 = 1e-6 m3, 1 US gal = 3.785411784 l, 1 ft = 0.3048 m,
    # 1 in = 0.0254 m; a minute is 60 s and an hour 3600 s.
    def test_metric_reference_values(self):
        self.assertEqual(convert(60, "l/min", "l/s"), 1)
        self.assertEqual(convert(3600, "l/h", "l/s"), 1)
        self.assertEqual(convert(1000, "ml/s", "l/s"), 1)
        self.assertEqual(convert(1, "cm3/s", "ml/s"), 1)
        self.assertEqual(convert(1, "m3/s", "l/s"), 1000)
        self.assertEqual(convert(1, "m3/s", "l/min"), 60000)
        self.assertEqual(convert(1, "m3/s", "m3/h"), 3600)
        self.assertEqual(convert(1, "m3/min", "m3/h"), 60)
        self.assertAlmostEqual(convert(1, "m3/h", "l/min"),
                               1000 / 60, places=12)
        self.assertAlmostEqual(convert(60, "l/min", "m3/h"), 3.6)
        self.assertAlmostEqual(convert(1, "l/min", "m3/s"),
                               0.001 / 60, places=15)
        self.assertEqual(convert(0, "l/min", "gal/min"), 0)

    def test_imperial_reference_values(self):
        # The gallon is the US gallon, as in the volume category:
        # 1 gal/min (gpm) is exactly 3.785411784 l/min, not the
        # imperial-gallon 4.54609 l/min.
        self.assertAlmostEqual(convert(1, "gal/min", "l/min"),
                               3.785411784, places=12)
        self.assertAlmostEqual(convert(1, "gal/min", "l/s"),
                               0.0630901964, places=12)
        self.assertEqual(convert(60, "gal/h", "gal/min"), 1)
        self.assertAlmostEqual(convert(1, "l/s", "gal/min"),
                               15.850323141488904, places=12)
        # 1 ft3 = 0.3048^3 m3, so 1 cfs = 28.316846592 l/s exactly
        # and 1 cfm is a sixtieth of that.
        self.assertAlmostEqual(convert(1, "ft3/s", "l/s"),
                               28.316846592, places=12)
        self.assertAlmostEqual(convert(1, "ft3/min", "l/s"),
                               0.4719474432, places=12)
        self.assertEqual(convert(60, "ft3/min", "ft3/s"), 1)
        # 1 in3 = 2.54^3 cm3 = 16.387064 ml exactly.
        self.assertAlmostEqual(convert(1, "in3/s", "ml/s"),
                               16.387064, places=12)
        self.assertAlmostEqual(convert(1728, "in3/s", "ft3/s"), 1)

    def test_aliases(self):
        self.assertEqual(convert(60, "liters per minute", "l/s"), 1)
        self.assertEqual(convert(60, "litres per minute", "l/min"), 60)
        self.assertEqual(convert(1, "lpm", "l/min"), 1)
        self.assertEqual(convert(1, "lps", "l/s"), 1)
        self.assertEqual(convert(1, "lph", "l/h"), 1)
        self.assertEqual(convert(1000, "milliliters per second", "l/s"), 1)
        self.assertEqual(convert(1, "cc/s", "ml/s"), 1)
        self.assertEqual(convert(1, "m³/h", "m3/h"), 1)
        self.assertEqual(convert(1, "m^3/s", "m3/s"), 1)
        self.assertEqual(convert(1, "cubic meters per hour", "m3/h"), 1)
        self.assertEqual(convert(1, "cumec", "m3/s"), 1)
        self.assertAlmostEqual(convert(10, "gallons per minute", "l/min"),
                               37.85411784, places=10)
        self.assertEqual(convert(1, "gpm", "gal/min"), 1)
        self.assertEqual(convert(1, "gph", "gal/h"), 1)
        self.assertEqual(convert(1, "cfs", "ft3/s"), 1)
        self.assertEqual(convert(1, "cfm", "ft3/min"), 1)
        self.assertEqual(convert(1, "cubic feet per minute", "ft3/min"), 1)
        self.assertEqual(convert(1, "ft³/s", "ft3/s"), 1)
        self.assertEqual(convert(1, "cubic inches per second", "in3/s"), 1)
        # Case-insensitive like every other unit ("L/min", "GPM").
        self.assertEqual(convert(60, "L/MIN", "L/S"), 1)
        self.assertEqual(convert(1, "GPM", "gal/min"), 1)

    def test_volume_flow_is_its_own_category(self):
        self.assertEqual(find_category("l/min"), "volume-flow")
        self.assertEqual(find_category("m3/h"), "volume-flow")
        self.assertEqual(find_category("gal/min"), "volume-flow")
        for args in ((1, "l/min", "l"), (1, "l/min", "min"),
                     (1, "m3/h", "km/h"), (1, "gal/min", "gal"),
                     (1, "ft3/s", "ft/s"), (1, "l/s", "mpg")):
            with self.assertRaisesRegex(ValueError, "cannot convert",
                                        msg=str(args)):
                convert(*args)
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-10, "l/min", "l/s")

    def test_list_units_cli_precision_and_repl(self):
        self.assertEqual(
            list_units("volume-flow"),
            "volume-flow: ml/s, cm3/s, l/s, l/min, l/h, m3/s, m3/min, "
            "m3/h, gal/min, gal/h, ft3/s, ft3/min, in3/s")
        for name in ("volume flow", "volume_flow", "volumeflow",
                     "flow", "volumetric flow"):
            self.assertEqual(list_units(name), list_units("volume-flow"))
        self.assertIn("volume-flow: ml/s", list_units(None))
        self.assertEqual(main(["60", "l/min", "l/s"]), 0)
        self.assertEqual(main(["1", "m3/h", "l/min"]), 0)
        self.assertEqual(main(["--list-units", "volume-flow"]), 0)
        out_buf = io.StringIO()
        with contextlib.redirect_stdout(out_buf):
            code = main(["1", "m3/h", "l/min", "--precision", "2"])
        self.assertEqual((code, out_buf.getvalue().strip()),
                         (0, "1.00 m3/h = 16.67 l/min"))
        out = io.StringIO()
        code = interactive_loop(
            io.StringIO("60 liters per minute l/s\n"
                        "10 gallons per minute l/min\n"
                        "1 cubic feet per minute ft3/s\n"
                        "list volume flow\nquit\n"), out)
        self.assertEqual(code, 0)
        self.assertIn("60 liters per minute = 1 l/s", out.getvalue())
        self.assertIn("10 gallons per minute = 37.85411784 l/min",
                      out.getvalue())
        self.assertIn("1 cubic feet per minute = 0.01666666667 ft3/s",
                      out.getvalue())
        self.assertIn("volume-flow: ml/s", out.getvalue())


class DegreeSymbolAngleFixTest(unittest.TestCase):
    def test_bare_degree_symbol_is_the_angle_unit(self):
        # REGRESSION: "90 ° rad" failed with "unknown unit: '°'"
        # (exit 2), even though "90 deg rad" worked and the
        # temperature forms "°C"/"°F" were accepted — the standard
        # symbol for the angle unit itself was the one form rejected.
        self.assertAlmostEqual(convert(90, "°", "rad"), math.pi / 2)
        self.assertEqual(convert(180, "°", "deg"), 180)
        self.assertEqual(convert(360, "°", "turn"), 1)
        self.assertEqual(main(["90", "°", "rad"]), 0)
        # ... while "°C" still means temperature, not angle.
        self.assertEqual(convert(0, "°C", "F"), 32)
        with self.assertRaisesRegex(ValueError, "cannot convert"):
            convert(90, "°", "C")


class IlluminanceTest(unittest.TestCase):
    # Base unit lux (1 lm/m2). 1 fc = 1 lm/ft2 and 1 ft = 0.3048 m
    # exactly, so 1 fc = 1/0.09290304 = 10.763910416709722 lux.
    # 1 ph = 1 lm/cm2 = 10000 lux; 1 nx = 1 mlx = 0.001 lux.
    def test_reference_values(self):
        self.assertAlmostEqual(convert(1, "fc", "lux"),
                               10.763910416709722, places=12)
        self.assertAlmostEqual(convert(1, "lux", "fc"), 0.09290304,
                               places=12)
        self.assertAlmostEqual(convert(100, "fc", "lux"),
                               1076.3910416709722, places=9)
        self.assertAlmostEqual(convert(500, "lux", "fc"), 46.45152,
                               places=10)
        self.assertEqual(convert(1, "ph", "lux"), 10000)
        self.assertAlmostEqual(convert(1, "ph", "fc"), 929.0304,
                               places=10)
        self.assertEqual(convert(1000, "mlx", "lux"), 1)
        self.assertEqual(convert(1000, "nx", "lux"), 1)
        self.assertEqual(convert(1, "nx", "mlx"), 1)
        self.assertEqual(convert(1, "klx", "lux"), 1000)
        self.assertEqual(convert(0, "lux", "fc"), 0)

    def test_aliases(self):
        self.assertAlmostEqual(convert(1, "foot candle", "lux"),
                               10.763910416709722, places=12)
        self.assertAlmostEqual(convert(1, "foot-candles", "lux"),
                               10.763910416709722, places=12)
        self.assertEqual(convert(1, "lx", "lux"), 1)
        self.assertEqual(convert(1, "lm/m2", "lux"), 1)
        self.assertEqual(convert(1, "lm/m²", "lux"), 1)
        self.assertEqual(convert(1, "lumens per square metre", "lux"), 1)
        self.assertEqual(convert(1, "meter-candle", "lux"), 1)
        self.assertEqual(convert(1, "lm/ft2", "fc"), 1)
        self.assertEqual(convert(1, "lumens per square foot", "fc"), 1)
        self.assertEqual(convert(1, "lm/cm2", "ph"), 1)
        self.assertEqual(convert(1, "millilux", "mlx"), 1)
        self.assertEqual(convert(1, "kilolux", "klx"), 1)
        self.assertEqual(convert(1, "nox", "nx"), 1)
        # Case-insensitive like every other unit.
        self.assertAlmostEqual(convert(1, "FC", "LUX"),
                               10.763910416709722, places=12)

    def test_illuminance_is_its_own_category(self):
        self.assertEqual(find_category("lux"), "illuminance")
        self.assertEqual(find_category("fc"), "illuminance")
        for args in ((1, "lux", "m2"), (1, "fc", "ft"),
                     (1, "lux", "w"), (1, "ph", "pa")):
            with self.assertRaisesRegex(ValueError, "cannot convert",
                                        msg=str(args)):
                convert(*args)
        # The foot-lambert is luminance, not illuminance: it must
        # stay unknown rather than silently convert as if it were
        # a foot-candle.
        with self.assertRaisesRegex(ValueError, "unknown unit"):
            convert(1, "foot-lambert", "lux")
        with self.assertRaisesRegex(ValueError, "is negative"):
            convert(-10, "lux", "fc")

    def test_list_units_cli_precision_and_repl(self):
        self.assertEqual(list_units("illuminance"),
                         "illuminance: lux, fc, mlx, klx, ph, nx")
        self.assertIn("illuminance: lux, fc", list_units(None))
        out_buf = io.StringIO()
        with contextlib.redirect_stdout(out_buf):
            code = main(["1", "fc", "lux"])
        self.assertEqual((code, out_buf.getvalue().strip()),
                         (0, "1 fc = 10.76391042 lux"))
        out_buf = io.StringIO()
        with contextlib.redirect_stdout(out_buf):
            code = main(["500", "lux", "fc", "--precision", "2"])
        self.assertEqual((code, out_buf.getvalue().strip()),
                         (0, "500.00 lux = 46.45 fc"))
        self.assertEqual(main(["--list-units", "illuminance"]), 0)
        out = io.StringIO()
        code = interactive_loop(
            io.StringIO("1 foot candle lux\n"
                        "500 lux foot candle\n"
                        "list illuminance\nquit\n"), out)
        self.assertEqual(code, 0)
        self.assertIn("1 foot candle = 10.76391042 lux", out.getvalue())
        self.assertIn("500 lux = 46.45152 foot candle", out.getvalue())
        self.assertIn("illuminance: lux, fc, mlx, klx, ph, nx",
                      out.getvalue())


class WhitespaceNormaliseFixTest(unittest.TestCase):
    def test_tab_and_nbsp_inside_a_unit(self):
        # REGRESSION: normalise() stripped only the ASCII space, so
        # a unit pasted with a tab or a non-breaking space inside
        # it ("fl\\toz", "square\\u00a0foot") failed with "unknown
        # unit" (exit 2) even though the same unit with a plain
        # space worked.
        self.assertAlmostEqual(convert(1, "fl\toz", "ml"),
                               29.5735295625, places=12)
        self.assertAlmostEqual(convert(1, "square\u00a0foot", "m2"),
                               0.09290304, places=12)
        self.assertEqual(convert(60, "km\t/\th", "m/s"),
                         convert(60, "km/h", "m/s"))
        self.assertEqual(main(["1", "fl\toz", "ml"]), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
