#!/usr/bin/env python3
"""unit-converter: offline CLI for length, area, weight, volume, temperature, time, speed.

Usage:
    python convert.py <value> <from_unit> <to_unit>
    python convert.py --list-units [category]
    python convert.py --help

Examples:
    python convert.py 1 km mi        -> 1 km = 0.621371 mi
    python convert.py 1 ha m2        -> 1 ha = 10000 m2
    python convert.py 0 C F          -> 0 C = 32 F
    python convert.py --list-units area
    python convert.py 100 km/h m/s   -> 100 km/h = 27.77777778 m/s

Python 3.10+, standard library only, no network access.
"""

import argparse
import math
import sys

# Base-unit factors: value in unit * factor = value in base unit.
# Base units: metre, square metre, kilogram, litre, second, metre/second.
UNITS = {
    "length": {
        "mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0,
        "in": 0.0254, "ft": 0.3048, "yd": 0.9144, "mi": 1609.344,
    },
    "area": {
        "cm2": 0.0001, "m2": 1.0, "km2": 1000000.0,
        "ha": 10000.0, "acre": 4046.8564224,
        "sqft": 0.09290304, "sqmi": 2589988.110336,
    },
    "weight": {
        "mg": 1e-6, "g": 0.001, "kg": 1.0, "t": 1000.0,
        "oz": 0.028349523125, "lb": 0.45359237,
    },
    "volume": {
        "ml": 0.001, "l": 1.0,
        "tsp": 0.00492892159375, "tbsp": 0.01478676478125,
        "cup": 0.2365882365, "pt": 0.473176473,
        "qt": 0.946352946, "gal": 3.785411784, "floz": 0.0295735295625,
    },
    "time": {
        "s": 1.0, "sec": 1.0, "min": 60.0, "h": 3600.0,
        "day": 86400.0, "week": 604800.0,
    },
    # Speed factors are exact: 1 km/h = 1000/3600 m/s, 1 mph = 1609.344/3600
    # m/s (international mile), 1 knot = 1852/3600 m/s (nautical mile per hour),
    # 1 ft/s = 0.3048 m/s (international foot).
    "speed": {
        "m/s": 1.0, "km/h": 1000.0 / 3600.0, "mph": 1609.344 / 3600.0,
        "kn": 1852.0 / 3600.0, "ft/s": 0.3048,
    },
}

# Temperature is affine, not multiplicative, so it is handled separately.
# All conversions go through Kelvin. "c"/"f"/"k" are the canonical names;
# aliases map to them so "celsius", "fahrenheit", "kelvin" also work.
TEMP_ALIASES = {
    "c": "c", "celsius": "c", "centigrade": "c", "degc": "c",
    "f": "f", "fahrenheit": "f", "degf": "f",
    "k": "k", "kelvin": "k",
}

# Human-readable aliases for the multiplicative units, e.g. "kilometer".
ALIASES = {
    # length
    "millimeter": "mm", "millimeters": "mm", "millimetre": "mm",
    "millimetres": "mm", "centimeter": "cm", "centimeters": "cm",
    "centimetre": "cm", "centimetres": "cm", "meter": "m", "meters": "m",
    "metre": "m", "metres": "m", "kilometer": "km", "kilometers": "km",
    "kilometre": "km", "kilometres": "km", "inch": "in", "inches": "in",
    "foot": "ft", "feet": "ft", "yard": "yd", "yards": "yd",
    "mile": "mi", "miles": "mi",
    # area (normalise() strips spaces, so keys are spaceless)
    "squarecentimeter": "cm2", "squarecentimeters": "cm2",
    "squarecentimetre": "cm2", "squarecentimetres": "cm2",
    "squaremeter": "m2", "squaremeters": "m2",
    "squaremetre": "m2", "squaremetres": "m2",
    "squarekilometer": "km2", "squarekilometers": "km2",
    "squarekilometre": "km2", "squarekilometres": "km2",
    "hectare": "ha", "hectares": "ha", "acres": "acre",
    "squarefoot": "sqft", "squarefeet": "sqft",
    "ft2": "sqft", "squaremile": "sqmi", "squaremiles": "sqmi",
    "mi2": "sqmi",
    # weight
    "milligram": "mg", "milligrams": "mg", "gram": "g", "grams": "g",
    "kilogram": "kg", "kilograms": "kg", "tonne": "t", "tonnes": "t",
    "ton": "t", "tons": "t", "ounce": "oz", "ounces": "oz",
    "pound": "lb", "pounds": "lb",
    # volume
    "milliliter": "ml", "milliliters": "ml", "millilitre": "ml",
    "millilitres": "ml", "liter": "l", "liters": "l", "litre": "l",
    "litres": "l", "teaspoon": "tsp", "teaspoons": "tsp",
    "tablespoon": "tbsp", "tablespoons": "tbsp", "cups": "cup",
    "pint": "pt", "pints": "pt", "quart": "qt", "quarts": "qt",
    "gallon": "gal", "gallons": "gal", "fluidounce": "floz",
    "fluidounces": "floz", "fl oz": "floz",
    # time
    "second": "s", "seconds": "s", "secs": "s", "minute": "min",
    "minutes": "min", "mins": "min", "hour": "h", "hours": "h",
    "hr": "h", "hrs": "h", "days": "day", "weeks": "week",
    # speed (normalise() strips spaces, so keys are spaceless)
    "kph": "km/h", "kmh": "km/h", "kmph": "km/h",
    "kilometerperhour": "km/h", "kilometersperhour": "km/h",
    "kilometreperhour": "km/h", "kilometresperhour": "km/h",
    "milesperhour": "mph", "mileperhour": "mph",
    "knot": "kn", "knots": "kn",
    "meterspersecond": "m/s", "metrespersecond": "m/s", "mps": "m/s",
    "feetpersecond": "ft/s", "footpersecond": "ft/s", "fps": "ft/s",
}


def normalise(unit: str) -> str:
    """Lower-case, strip whitespace, resolve aliases to the canonical unit."""
    u = unit.strip().lower().replace(" ", "")
    if u in TEMP_ALIASES:
        return TEMP_ALIASES[u]
    if u in ALIASES:
        return ALIASES[u]
    return u


def find_category(unit: str) -> str | None:
    """Return the category a canonical unit belongs to, or None."""
    if unit in TEMP_ALIASES.values():
        return "temperature"
    for category, units in UNITS.items():
        if unit in units:
            return category
    return None


def to_kelvin(value: float, unit: str) -> float:
    if unit == "c":
        return value + 273.15
    if unit == "f":
        return (value - 32.0) * 5.0 / 9.0 + 273.15
    return value  # kelvin


def from_kelvin(kelvin: float, unit: str) -> float:
    if unit == "c":
        return kelvin - 273.15
    if unit == "f":
        return (kelvin - 273.15) * 9.0 / 5.0 + 32.0
    return kelvin


def convert(value: float, from_unit: str, to_unit: str) -> float:
    """Convert value from from_unit to to_unit.

    Raises ValueError with a human-readable message for unknown units,
    incompatible categories, non-finite values, physically impossible
    temperatures, or a result too large to represent (overflow).
    """
    if not math.isfinite(value):
        raise ValueError(f"invalid value: {value} is not a finite number")
    src = normalise(from_unit)
    dst = normalise(to_unit)

    cat_src = find_category(src)
    cat_dst = find_category(dst)
    if cat_src is None:
        raise ValueError(f"unknown unit: '{from_unit}'")
    if cat_dst is None:
        raise ValueError(f"unknown unit: '{to_unit}'")
    if cat_src != cat_dst:
        raise ValueError(
            f"cannot convert {cat_src} ({from_unit}) to {cat_dst} ({to_unit})"
        )

    if cat_src == "temperature":
        kelvin = to_kelvin(value, src)
        if kelvin < 0:
            raise ValueError(
                f"temperature {format_number(value)} {from_unit} "
                "is below absolute zero"
            )
        return _finite(from_kelvin(kelvin, dst), value, from_unit, to_unit)

    base = value * UNITS[cat_src][src]
    return _finite(base / UNITS[cat_src][dst], value, from_unit, to_unit)


def _finite(result: float, value: float, from_unit: str, to_unit: str) -> float:
    """Reject a conversion whose result overflowed to infinity.

    The input is already checked for finiteness, but a finite input can
    still overflow: e.g. 1e308 km in mm, or 1e308 C in F. Printing "inf"
    as a result with exit code 0 is wrong, so fail loudly instead.
    """
    if not math.isfinite(result):
        raise ValueError(
            f"result of converting {format_number(value)} {from_unit} to "
            f"{to_unit} is too large to represent"
        )
    return result


def format_number(value: float) -> str:
    """Compact display: up to 10 significant digits, no trailing zeros,
    scientific notation for very small/large values (so 1 mm in miles
    shows 6.213711922e-07 instead of rounding to 0)."""
    if value == 0:
        return "0"
    return f"{value:.10g}"


def list_units(category: str | None) -> str:
    if category is None or category == "__all__":
        lines = []
        for cat in UNITS:
            lines.append(f"{cat}: {', '.join(UNITS[cat])}")
        lines.append("temperature: c, f, k")
        return "\n".join(lines)
    cat = category.strip().lower()
    if cat == "temperature":
        return "temperature: c, f, k"
    if cat in UNITS:
        return f"{cat}: {', '.join(UNITS[cat])}"
    known = ", ".join(list(UNITS) + ["temperature"])
    raise ValueError(f"unknown category: '{category}' (known: {known})")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="convert.py",
        description=(
            "Offline unit converter for length, area, weight, volume, "
            "temperature, time and speed."
        ),
    )
    parser.add_argument("value", nargs="?", type=float,
                        help="numeric value to convert")
    parser.add_argument("from_unit", nargs="?",
                        help="unit to convert from, e.g. km")
    parser.add_argument("to_unit", nargs="?",
                        help="unit to convert to, e.g. mi")
    parser.add_argument("--list-units", nargs="?", const="__all__",
                        default=None, metavar="CATEGORY",
                        help="list units, optionally for one category "
                             "(length, area, weight, volume, temperature, time, speed)")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_units is not None:
        try:
            print(list_units(args.list_units))
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        return 0

    if args.value is None or args.from_unit is None or args.to_unit is None:
        parser.print_usage(sys.stderr)
        print("error: expected: convert.py <value> <from_unit> <to_unit>",
              file=sys.stderr)
        return 2

    try:
        result = convert(args.value, args.from_unit, args.to_unit)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"{format_number(args.value)} {args.from_unit} = "
          f"{format_number(result)} {args.to_unit}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
