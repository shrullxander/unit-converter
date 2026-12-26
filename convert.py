#!/usr/bin/env python3
"""unit-converter: offline CLI for length, area, weight, volume, temperature, time, speed, data, pressure, frequency, energy, power, angle, torque, density, fuel economy, volume flow, illuminance.

Usage:
    python convert.py <value> <from_unit> <to_unit>
    python convert.py --list-units [category]
    python convert.py --interactive
    python convert.py 1 km mi --precision 2   -> 1.00 km = 0.62 mi
    python convert.py --help

Examples:
    python convert.py 1 km mi        -> 1 km = 0.621371 mi
    python convert.py 1 ha m2        -> 1 ha = 10000 m2
    python convert.py 0 C F          -> 0 C = 32 F
    python convert.py --list-units area
    python convert.py 100 km/h m/s   -> 100 km/h = 27.77777778 m/s
    python convert.py 1 KiB B        -> 1 KiB = 1024 B
    python convert.py 1 MB KB        -> 1 MB = 1000 KB
    python convert.py 8 bit B        -> 8 bit = 1 B
    python convert.py 100 Mbit KB    -> 100 Mbit = 12500 KB
    python convert.py 1 atm kPa      -> 1 atm = 101.325 kPa
    python convert.py 1 MHz kHz      -> 1 MHz = 1000 kHz
    python convert.py 3600 rpm Hz    -> 3600 rpm = 60 Hz
    python convert.py 1 kWh J        -> 1 kWh = 3600000 J
    python convert.py 1 BTU kJ       -> 1 BTU = 1.055055853 kJ
    python convert.py 1 hp kW        -> 1 hp = 0.745699872 kW
    python convert.py 12000 "BTU/h" W  -> 12000 BTU/h = 3516.852842 W
    python convert.py 180 deg rad     -> 180 deg = 3.141592654 rad
    python convert.py 1 turn deg      -> 1 turn = 360 deg
    python convert.py 1 ton lb        -> 1 ton = 2000 lb
    python convert.py 100 Nm lbf-ft   -> 100 Nm = 73.75621493 lbf-ft
    python convert.py 1 lbf-ft Nm     -> 1 lbf-ft = 1.355817948 Nm
    python convert.py 1 g/cm3 kg/m3   -> 1 g/cm3 = 1000 kg/m3
    python convert.py 1000 kg/m3 lb/ft3 -> 1000 kg/m3 = 62.42796058 lb/ft3
    python convert.py 30 mpg l/100km  -> 30 mpg = 7.840486111 l/100km
    python convert.py 8 l/100km mpg   -> 8 l/100km = 29.40182292 mpg
    python convert.py 30 mpg-uk l/100km -> 30 mpg-uk = 9.416031211 l/100km
    python convert.py 60 l/min l/s    -> 60 l/min = 1 l/s
    python convert.py 1 m3/h l/min    -> 1 m3/h = 16.66666667 l/min
    python convert.py 10 gal/min l/min -> 10 gal/min = 37.85411784 l/min
    python convert.py 1 ft3/s l/s     -> 1 ft3/s = 28.31684659 l/s
    python convert.py 1 fc lux        -> 1 fc = 10.76391042 lux
    python convert.py 500 lux fc      -> 500 lux = 46.45152 fc

Data units come in two families that must not be mixed up: decimal
(SI) KB/MB/GB/... are powers of 1000, binary (IEC) KiB/MiB/GiB/...
are powers of 1024. 1 KB = 1000 B but 1 KiB = 1024 B. Bit units
(bit, kbit/Mbit/..., kibit/Mibit/...) live in the same category:
1 byte = 8 bits, so 1 Mbit = 125,000 B and 1 Mibit = 131,072 B —
handy for network speeds, which are quoted in bits, not bytes.

Fuel economy mixes two directions: mpg, mpg-uk, km/l and mi/l are
distance per volume (bigger is thriftier), while l/100km is volume
per distance (bigger is thirstier), so it converts by reciprocal:
l/100km = 235.214583.../mpg. Plain "mpg" uses the US gallon
(3.785411784 l); "mpg-uk" uses the imperial gallon (4.54609 l), so
the same car shows a higher mpg-uk number than mpg number.

Volume flow is its own category (base m3/s): "l/min" does not
convert to "l" or "min". The gallon in "gal/min" (gpm) and "gal/h"
is the US gallon (3.785411784 l), like the volume category's "gal"
— there is no imperial-gallon flow unit. "ft3/s" is the cfs of
river-flow figures and "ft3/min" the cfm of fan ratings.

Illuminance is its own category (base lux = 1 lumen per square
metre): "fc" is the foot-candle (1 lumen per square foot, so
1 fc = 10.763910416709722 lux exactly, from 1 ft = 0.3048 m), "ph"
the phot (1 lumen per square centimetre = 10,000 lux), and "nx"
the nox (1 millilux). Luminance units such as the foot-lambert
are a different quantity and deliberately do not appear here.

Python 3.10+, standard library only, no network access.
"""

import argparse
import math
import sys

__version__ = "1.16.0"

# Base-unit factors: value in unit * factor = value in base unit.
# Base units: metre, square metre, kilogram, litre, second, metre/second,
# byte, pascal, hertz, joule, watt, radian, newton metre,
# kilogram per cubic metre, cubic metre per second, lux.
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
    # Weight, base kilogram. 1 lb = 0.45359237 kg and 1 oz =
    # 0.028349523125 kg exactly (avoirdupois). A US short ton is
    # 2000 lb = 907.18474 kg exactly, a UK long ton is 2240 lb =
    # 1016.0469088 kg exactly, and a metric tonne is 1000 kg — three
    # different units, so "ton" (US short ton) is NOT the tonne.
    "weight": {
        "mg": 1e-6, "g": 0.001, "kg": 1.0, "t": 1000.0,
        "oz": 0.028349523125, "lb": 0.45359237,
        "uston": 907.18474, "ukton": 1016.0469088,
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
    # Data: decimal (SI) units are powers of 1000, binary (IEC) units
    # powers of 1024. KB (1000 B) and KiB (1024 B) are different units
    # and convert between each other exactly like any other pair here.
    # (Keys are lowercase because normalise() lower-cases input, so
    # "KB", "kb", "Kb" and "KiB", "kib" all land on these.)
    # Bit units share the category, with 1 byte = 8 bits: a decimal
    # bit unit is its byte sibling divided by 8 (1 kbit = 1000/8 =
    # 125 B, 1 Mbit = 125,000 B) and a binary one likewise (1 kibit =
    # 1024/8 = 128 B, 1 Mibit = 131,072 B). Written as powers over 8
    # so the decimal/binary relationship stays exact and obvious.
    "data": {
        "b": 1.0,
        "kb": 1000.0, "mb": 1000.0 ** 2, "gb": 1000.0 ** 3,
        "tb": 1000.0 ** 4, "pb": 1000.0 ** 5, "eb": 1000.0 ** 6,
        "kib": 1024.0, "mib": 1024.0 ** 2, "gib": 1024.0 ** 3,
        "tib": 1024.0 ** 4, "pib": 1024.0 ** 5, "eib": 1024.0 ** 6,
        "bit": 1.0 / 8.0,
        "kbit": 1000.0 / 8.0, "mbit": 1000.0 ** 2 / 8.0,
        "gbit": 1000.0 ** 3 / 8.0, "tbit": 1000.0 ** 4 / 8.0,
        "pbit": 1000.0 ** 5 / 8.0, "ebit": 1000.0 ** 6 / 8.0,
        "kibit": 1024.0 / 8.0, "mibit": 1024.0 ** 2 / 8.0,
        "gibit": 1024.0 ** 3 / 8.0, "tibit": 1024.0 ** 4 / 8.0,
        "pibit": 1024.0 ** 5 / 8.0, "eibit": 1024.0 ** 6 / 8.0,
    },
    # Pressure, base pascal. 1 bar = 100,000 Pa and 1 atm = 101,325 Pa
    # exactly; 1 psi = 6,894.757293168 Pa exactly (1 lbf/in^2).
    # mmHg and torr are NOT identical: 1 mmHg is the conventional
    # 133.322387415 Pa (mercury column), while 1 torr is defined as
    # exactly 1/760 atm = 133.322368421... Pa. They differ by about
    # 1.4e-7 relative, so they are kept as separate units here.
    "pressure": {
        "pa": 1.0, "kpa": 1000.0, "mpa": 1000000.0,
        "bar": 100000.0, "mbar": 100.0, "hpa": 100.0,
        "atm": 101325.0, "psi": 6894.757293168,
        "mmhg": 133.322387415, "torr": 101325.0 / 760.0,
    },
    # Frequency, base hertz. kHz/MHz/GHz/THz are decimal (powers of
    # 1000), like the SI data units. rpm is revolutions per minute:
    # 1 rpm = 1/60 Hz, so 60 rpm = 1 Hz.
    "frequency": {
        "hz": 1.0, "khz": 1000.0, "mhz": 1000.0 ** 2,
        "ghz": 1000.0 ** 3, "thz": 1000.0 ** 4,
        "rpm": 1.0 / 60.0,
    },
    # Energy, base joule. kJ/MJ/GJ are decimal SI prefixes (powers of
    # 1000). 1 Wh = 3600 J and 1 kWh = 3,600,000 J exactly. 1 cal is
    # the thermochemical calorie, 4.184 J exactly, and 1 kcal = 4184 J
    # (the food Calorie). 1 BTU is the International Table BTU,
    # 1055.05585262 J exactly.
    "energy": {
        "j": 1.0, "kj": 1000.0, "mj": 1000.0 ** 2, "gj": 1000.0 ** 3,
        "wh": 3600.0, "kwh": 3600000.0,
        "cal": 4.184, "kcal": 4184.0, "btu": 1055.05585262,
    },
    # Power, base watt. kW/MW/GW are decimal SI prefixes (powers of
    # 1000). 1 hp is the mechanical horsepower, 745.699872 W exactly.
    # 1 BTU/h is the International Table BTU per hour: 1055.05585262
    # J per 3600 s, i.e. 0.29307107... W.
    "power": {
        "w": 1.0, "kw": 1000.0, "mw": 1000.0 ** 2, "gw": 1000.0 ** 3,
        "hp": 745.699872, "btu/h": 1055.05585262 / 3600.0,
    },
    # Angle, base radian. 1 turn is a full circle: 360 deg, 400 grad,
    # 2*pi rad, 6400 mil. 1 deg = 60 arcmin = 3600 arcsec. A grad
    # (gon) is 1/400 of a turn, so 100 grad = 90 deg. A mil is the
    # NATO angular mil, 1/6400 of a turn (2*pi/6400 rad) — not a
    # milliradian (0.001 rad), which is a different, smaller unit.
    "angle": {
        "rad": 1.0, "deg": math.pi / 180.0, "grad": math.pi / 200.0,
        "turn": 2.0 * math.pi,
        "arcmin": math.pi / 10800.0, "arcsec": math.pi / 648000.0,
        "mil": 2.0 * math.pi / 6400.0,
    },
    # Torque, base newton metre. 1 lbf is the pound-force: one
    # avoirdupois pound (0.45359237 kg exactly) under standard gravity
    # (9.80665 m/s^2 exactly), i.e. 4.4482216152605 N exactly. With
    # 1 ft = 0.3048 m and 1 in = 0.0254 m exactly, that makes
    # 1 lbf-ft = 1.3558179483314004 N*m and 1 lbf-in =
    # 0.1129848290276167 N*m exactly; 1 ozf-in is a sixteenth of that.
    # 1 kgf is one kilogram-force, 9.80665 N exactly, so 1 kgf-m =
    # 9.80665 N*m. kN*m and N*cm are decimal SI scalings of the base.
    # Torque shares the newton metre's dimensions with energy, but it
    # is its own category here: "Nm" does not convert to "J".
    "torque": {
        "nm": 1.0, "knm": 1000.0, "ncm": 0.01,
        "lbf-ft": 1.3558179483314004,
        "lbf-in": 0.45359237 * 9.80665 * 0.0254,
        "kgf-m": 9.80665,
        "ozf-in": 0.45359237 * 9.80665 * 0.0254 / 16.0,
    },
    # Density, base kilogram per cubic metre. The metric scalings are
    # exact powers of ten: 1 g/cm3 = 1 g/ml = 1 kg/l = 1 t/m3 =
    # 1000 kg/m3 (1 ml is exactly 1 cm3), 1 g/l is exactly 1 kg/m3,
    # and 1 mg/l is exactly 0.001 kg/m3. The imperial units derive
    # from the exact definitions 1 lb = 0.45359237 kg, 1 ft = 0.3048 m,
    # 1 in = 0.0254 m and 1 US gal = 3.785411784 l (= 0.003785411784
    # m3), so 1 lb/ft3 = 0.45359237 / 0.3048^3 kg/m3 and so on; oz is
    # the avoirdupois ounce (1/16 lb, a mass — not the fluid ounce),
    # so 1 oz/gal is exactly a sixteenth of 1 lb/gal. Density is its
    # own category: "kg/m3" does not convert to "kg" or "l".
    "density": {
        "kg/m3": 1.0, "g/cm3": 1000.0, "g/ml": 1000.0,
        "kg/l": 1000.0, "g/l": 1.0, "mg/l": 0.001, "t/m3": 1000.0,
        "lb/ft3": 0.45359237 / 0.3048 ** 3,
        "lb/in3": 0.45359237 / 0.0254 ** 3,
        "lb/gal": 0.45359237 / 0.003785411784,
        "oz/gal": 0.45359237 / 16.0 / 0.003785411784,
    },
    # Volume flow, base cubic metre per second. The metric units are
    # exact scalings of the litre (1 l = 0.001 m3 exactly, 1 ml =
    # 1 cm3 = 1e-6 m3) over exact minutes/hours, so 60 l/min = 1 l/s
    # and 1 m3/h = 1000/60 l/min. The gallon is the US gallon,
    # 3.785411784 l = 0.003785411784 m3 exactly, as in the volume
    # category, so 1 gal/min (gpm) is exactly 3.785411784 l/min; the
    # imperial gallon does not appear here. The cubic units derive
    # from 1 ft = 0.3048 m and 1 in = 0.0254 m exactly, so 1 ft3/s
    # (cfs) = 0.3048^3 m3/s = 28.316846592 l/s and 1 in3/s =
    # 16.387064 ml/s. Volume flow is its own category: "l/min" does
    # not convert to "l", "min" or "km/h".
    "volume-flow": {
        "ml/s": 1e-6, "cm3/s": 1e-6,
        "l/s": 0.001, "l/min": 0.001 / 60.0, "l/h": 0.001 / 3600.0,
        "m3/s": 1.0, "m3/min": 1.0 / 60.0, "m3/h": 1.0 / 3600.0,
        "gal/min": 0.003785411784 / 60.0,
        "gal/h": 0.003785411784 / 3600.0,
        "ft3/s": 0.3048 ** 3, "ft3/min": 0.3048 ** 3 / 60.0,
        "in3/s": 0.0254 ** 3,
    },
    # Illuminance, base lux (1 lumen per square metre). mlx/klx are
    # decimal SI scalings. The foot-candle is 1 lumen per square
    # foot: with 1 ft = 0.3048 m exactly, 1 ft2 = 0.09290304 m2, so
    # 1 fc = 1/0.09290304 = 10.763910416709722 lux exactly (written
    # as 1/0.3048**2 so the derivation stays exact and obvious). The
    # phot is the CGS unit, 1 lumen per square centimetre =
    # 10,000 lux exactly; the nox is exactly 1 millilux (0.001 lux),
    # kept as its own unit because low-light specs quote it. The
    # foot-lambert and stilb are luminance, not illuminance, so
    # they deliberately do not appear here. Illuminance is its own
    # category: "lux" does not convert to "m2" or "fc" to "ft".
    "illuminance": {
        "lux": 1.0, "fc": 1.0 / 0.3048 ** 2,
        "mlx": 0.001, "klx": 1000.0,
        "ph": 10000.0, "nx": 0.001,
    },
}

# Fuel economy is not purely multiplicative either, so — like
# temperature — it lives outside UNITS. The base unit is km/l
# (kilometres per litre): mpg, mpg-uk, km/l and mi/l are distance
# per volume and scale linearly to it, but l/100km is volume per
# distance, the reciprocal direction, so its entry is None and
# convert() handles it with a reciprocal transform (see
# _convert_fuel_economy). Exact definitions: 1 mi = 1.609344 km,
# 1 US gal = 3.785411784 l, 1 imperial gal = 4.54609 l exactly, so
# 1 mpg = 1.609344/3.785411784 km/l and l/100km =
# 235.214583333.../mpg, while 1 mpg-uk = 1.609344/4.54609 km/l and
# l/100km = 282.480936331.../mpg-uk. (The volume category's "gal"
# stays the US gallon; the imperial gallon appears only here, in
# mpg-uk, where UK fuel figures need it.)
FUEL_ECONOMY = {
    "mpg": 1.609344 / 3.785411784,
    "mpg-uk": 1.609344 / 4.54609,
    "l/100km": None,
    "km/l": 1.0,
    "mi/l": 1.609344,
}

# Temperature is affine, not multiplicative, so it is handled separately.
# All conversions go through Kelvin. "c"/"f"/"k" are the canonical names;
# aliases map to them so "celsius", "fahrenheit", "kelvin" also work.
TEMP_ALIASES = {
    "c": "c", "celsius": "c", "centigrade": "c", "degc": "c",
    # The degree-symbol forms used to be rejected as unknown units
    # ("0 °C F" -> error) even though "degc" worked, as were the
    # spelled-out "degrees celsius" / "degrees fahrenheit" and the
    # plural "kelvins". (No "°k": kelvin takes no degree symbol.)
    "°c": "c", "℃": "c",
    "degreecelsius": "c", "degreescelsius": "c",
    "degreecentigrade": "c", "degreescentigrade": "c",
    "f": "f", "fahrenheit": "f", "degf": "f",
    "°f": "f", "℉": "f",
    "degreefahrenheit": "f", "degreesfahrenheit": "f",
    "k": "k", "kelvin": "k", "kelvins": "k",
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
    # Superscript and caret forms: density already accepted
    # "kg/m³"/"kg/m^3", but the standard area spellings "m²" and
    # "m^2" (likewise cm², km², ft², mi²) were rejected as unknown
    # units even though "m2"/"ft2"/"mi2" worked.
    "cm²": "cm2", "m²": "m2", "km²": "km2",
    "ft²": "sqft", "mi²": "sqmi",
    "cm^2": "cm2", "m^2": "m2", "km^2": "km2",
    "ft^2": "sqft", "mi^2": "sqmi",
    # weight (normalise() strips spaces, so "short ton" lands on
    # "shortton"). "ton" is the US short ton (2000 lb), NOT the
    # metric tonne: it used to map to "t" (1000 kg), so "1 ton lb"
    # silently answered 2204.62 instead of 2000. "tonne" still means
    # the metric tonne (1000 kg).
    "milligram": "mg", "milligrams": "mg", "gram": "g", "grams": "g",
    "kilogram": "kg", "kilograms": "kg", "tonne": "t", "tonnes": "t",
    "ton": "uston", "tons": "uston",
    "shortton": "uston", "shorttons": "uston",
    "longton": "ukton", "longtons": "ukton",
    "imperialton": "ukton", "imperialtons": "ukton",
    "ounce": "oz", "ounces": "oz",
    "pound": "lb", "pounds": "lb",
    # volume
    "milliliter": "ml", "milliliters": "ml", "millilitre": "ml",
    "millilitres": "ml", "liter": "l", "liters": "l", "litre": "l",
    "litres": "l", "teaspoon": "tsp", "teaspoons": "tsp",
    "tablespoon": "tbsp", "tablespoons": "tbsp", "cups": "cup",
    "pint": "pt", "pints": "pt", "quart": "qt", "quarts": "qt",
    "gallon": "gal", "gallons": "gal", "fluidounce": "floz",
    # No "fl oz" key here: normalise() strips spaces before looking
    # a unit up, so a key containing a space can never match — the
    # spaced key used to sit here, dead. "fl oz" still works because
    # it normalises to "floz", which is a canonical volume unit.
    "fluidounces": "floz",
    # time
    "second": "s", "seconds": "s", "secs": "s", "minute": "min",
    "minutes": "min", "mins": "min", "hour": "h", "hours": "h",
    "hr": "h", "hrs": "h", "days": "day", "weeks": "week",
    # speed (normalise() strips spaces, so keys are spaceless)
    "kph": "km/h", "kmh": "km/h", "kmph": "km/h",
    "kilometerperhour": "km/h", "kilometersperhour": "km/h",
    "kilometreperhour": "km/h", "kilometresperhour": "km/h",
    # The abbreviated "X per Y" forms were missing: "kilometer per
    # hour" worked but "km per hour" failed with "unknown unit", and
    # likewise "meter per second" worked but "m per second" and
    # "ft per second" did not, even though "foot per second" did.
    "kmperhour": "km/h",
    "mpersecond": "m/s", "ftpersecond": "ft/s",
    "milesperhour": "mph", "mileperhour": "mph",
    "knot": "kn", "knots": "kn",
    "meterspersecond": "m/s", "metrespersecond": "m/s", "mps": "m/s",
    "meterpersecond": "m/s", "metrepersecond": "m/s",
    "feetpersecond": "ft/s", "footpersecond": "ft/s", "fps": "ft/s",
    # data (normalise() lower-cases, so "KB" and "KiB" land here too)
    "byte": "b", "bytes": "b",
    "kilobyte": "kb", "kilobytes": "kb",
    "megabyte": "mb", "megabytes": "mb",
    "gigabyte": "gb", "gigabytes": "gb",
    "terabyte": "tb", "terabytes": "tb",
    "petabyte": "pb", "petabytes": "pb",
    "exabyte": "eb", "exabytes": "eb",
    "kibibyte": "kib", "kibibytes": "kib",
    "mebibyte": "mib", "mebibytes": "mib",
    "gibibyte": "gib", "gibibytes": "gib",
    "tebibyte": "tib", "tebibytes": "tib",
    "pebibyte": "pib", "pebibytes": "pib",
    "exbibyte": "eib", "exbibytes": "eib",
    # Bit units: same decimal/binary split as the byte units, with
    # 1 byte = 8 bits. ("bit" itself is canonical, so only its plural
    # and the full names need aliases.)
    "bits": "bit",
    "kilobit": "kbit", "kilobits": "kbit",
    "megabit": "mbit", "megabits": "mbit",
    "gigabit": "gbit", "gigabits": "gbit",
    "terabit": "tbit", "terabits": "tbit",
    "petabit": "pbit", "petabits": "pbit",
    "exabit": "ebit", "exabits": "ebit",
    "kibibit": "kibit", "kibibits": "kibit",
    "mebibit": "mibit", "mebibits": "mibit",
    "gibibit": "gibit", "gibibits": "gibit",
    "tebibit": "tibit", "tebibits": "tibit",
    "pebibit": "pibit", "pebibits": "pibit",
    "exbibit": "eibit", "exbibits": "eibit",
    # pressure (normalise() lower-cases and strips spaces, so keys are
    # spaceless: "pounds per square inch" lands on "poundspersquareinch")
    "pascal": "pa", "pascals": "pa",
    "kilopascal": "kpa", "kilopascals": "kpa",
    "megapascal": "mpa", "megapascals": "mpa",
    "bars": "bar",
    "millibar": "mbar", "millibars": "mbar",
    "hectopascal": "hpa", "hectopascals": "hpa",
    "atmosphere": "atm", "atmospheres": "atm",
    "poundspersquareinch": "psi",
    "millimeterofmercury": "mmhg", "millimetersofmercury": "mmhg",
    "millimetreofmercury": "mmhg", "millimetresofmercury": "mmhg",
    "torrs": "torr",
    # frequency (normalise() lower-cases and strips spaces, so keys are
    # spaceless: "revolutions per minute" lands on
    # "revolutionsperminute"; "rps" is revolutions per second = 1 Hz)
    "hertz": "hz",
    "kilohertz": "khz",
    "megahertz": "mhz",
    "gigahertz": "ghz",
    "terahertz": "thz",
    "revolutionsperminute": "rpm", "revolutionperminute": "rpm",
    "revolutionspersecond": "hz", "revolutionpersecond": "hz",
    "rps": "hz",
    # energy (normalise() lower-cases and strips spaces, so keys are
    # spaceless: "kilowatt hour" lands on "kilowatthour". Hyphens are
    # NOT stripped, so "kilowatt-hour" needs its own hyphenated key.
    # "Cal" (food Calorie) is a kilocalorie — but input is
    # case-insensitive, so "cal" can only mean the small calorie here;
    # use "kcal" or "food calorie" for the food Calorie.)
    "joule": "j", "joules": "j",
    "kilojoule": "kj", "kilojoules": "kj",
    "megajoule": "mj", "megajoules": "mj",
    "gigajoule": "gj", "gigajoules": "gj",
    "watthour": "wh", "watthours": "wh",
    "watt-hour": "wh", "watt-hours": "wh",
    "kilowatthour": "kwh", "kilowatthours": "kwh",
    "kilowatt-hour": "kwh", "kilowatt-hours": "kwh",
    "calorie": "cal", "calories": "cal",
    "kilocalorie": "kcal", "kilocalories": "kcal",
    "foodcalorie": "kcal", "foodcalories": "kcal",
    "btus": "btu",
    "britishthermalunit": "btu", "britishthermalunits": "btu",
    # power (normalise() lower-cases and strips spaces, so keys are
    # spaceless: "btu per hour" lands on "btuperhour")
    "watt": "w", "watts": "w",
    "kilowatt": "kw", "kilowatts": "kw",
    "megawatt": "mw", "megawatts": "mw",
    "gigawatt": "gw", "gigawatts": "gw",
    "horsepower": "hp", "horsepowers": "hp",
    "btuperhour": "btu/h", "btusperhour": "btu/h",
    # angle (normalise() lower-cases and strips spaces, so keys are
    # spaceless: "arc minute" lands on "arcminute". "mil" is the
    # canonical NATO angular mil, so only its plural needs an alias.)
    "degree": "deg", "degrees": "deg",
    # The bare degree symbol is the standard spelling of the angle
    # unit, but it used to be rejected as unknown ("90 ° rad" ->
    # error) even though "deg" and the temperature forms "°C"/"°F"
    # worked. (No prime symbols for arcmin/arcsec: ′/″ also spell
    # feet/inches, so they stay unaliased rather than guess.)
    "°": "deg",
    "radian": "rad", "radians": "rad",
    "gradian": "grad", "gradians": "grad", "gon": "grad", "gons": "grad",
    "revolution": "turn", "revolutions": "turn",
    "rev": "turn", "revs": "turn",
    "circle": "turn", "circles": "turn",
    "arcminute": "arcmin", "arcminutes": "arcmin",
    "arcsecond": "arcsec", "arcseconds": "arcsec",
    "mils": "mil", "angularmil": "mil", "angularmils": "mil",
    # torque (normalise() lower-cases and strips spaces, so keys are
    # spaceless: "newton meter" lands on "newtonmeter". Hyphens and
    # middle dots are NOT stripped, so "N·m", "N.m" and "N-m" each
    # need their own key, like the hyphenated "kilowatt-hour" above.
    # "kg-m"/"kgm" are the common shorthand for kgf-m in torque specs.)
    "newtonmeter": "nm", "newtonmeters": "nm",
    "newtonmetre": "nm", "newtonmetres": "nm",
    "n·m": "nm", "n.m": "nm", "n-m": "nm",
    "kilonewtonmeter": "knm", "kilonewtonmeters": "knm",
    "kilonewtonmetre": "knm", "kilonewtonmetres": "knm",
    "kn·m": "knm", "kn.m": "knm", "kn-m": "knm",
    "newtoncentimeter": "ncm", "newtoncentimeters": "ncm",
    "newtoncentimetre": "ncm", "newtoncentimetres": "ncm",
    "n·cm": "ncm", "n.cm": "ncm", "n-cm": "ncm",
    "poundfoot": "lbf-ft", "poundfeet": "lbf-ft",
    "poundforcefoot": "lbf-ft", "poundforcefeet": "lbf-ft",
    "footpound": "lbf-ft", "footpounds": "lbf-ft",
    "pound-foot": "lbf-ft", "pound-feet": "lbf-ft",
    "foot-pound": "lbf-ft", "foot-pounds": "lbf-ft",
    "pound-forcefoot": "lbf-ft", "pound-forcefeet": "lbf-ft",
    "lb-ft": "lbf-ft", "lb·ft": "lbf-ft", "lbft": "lbf-ft",
    "lbf·ft": "lbf-ft", "lbf.ft": "lbf-ft", "lbfft": "lbf-ft",
    "ft-lb": "lbf-ft", "ft·lb": "lbf-ft", "ftlb": "lbf-ft",
    "poundinch": "lbf-in", "poundinches": "lbf-in",
    "poundforceinch": "lbf-in", "poundforceinches": "lbf-in",
    "inchpound": "lbf-in", "inchpounds": "lbf-in",
    "pound-inch": "lbf-in", "pound-inches": "lbf-in",
    "inch-pound": "lbf-in", "inch-pounds": "lbf-in",
    "pound-forceinch": "lbf-in", "pound-forceinches": "lbf-in",
    "lb-in": "lbf-in", "lb·in": "lbf-in", "lbin": "lbf-in",
    "lbf·in": "lbf-in", "lbf.in": "lbf-in", "lbfin": "lbf-in",
    "in-lb": "lbf-in", "in·lb": "lbf-in", "inlb": "lbf-in",
    "kilogramforcemeter": "kgf-m", "kilogramforcemeters": "kgf-m",
    "kilogramforcemetre": "kgf-m", "kilogramforcemetres": "kgf-m",
    "kgf·m": "kgf-m", "kgf.m": "kgf-m", "kgfm": "kgf-m",
    "kg-m": "kgf-m", "kgm": "kgf-m",
    "ounceforceinch": "ozf-in", "ounceforceinches": "ozf-in",
    "ozf·in": "ozf-in", "ozf.in": "ozf-in", "ozfin": "ozf-in",
    "oz-in": "ozf-in", "oz·in": "ozf-in", "ozin": "ozf-in",
    "in-oz": "ozf-in", "in·oz": "ozf-in", "inoz": "ozf-in",
    # density (normalise() lower-cases and strips spaces, so keys are
    # spaceless: "pounds per cubic foot" lands on
    # "poundspercubicfoot". Superscript and caret forms are NOT
    # stripped, so "kg/m³" and "kg/m^3" each need their own key, like
    # the middle-dot torque forms above. "g/cc" is the laboratory
    # shorthand for g/cm3 (cc = cubic centimetre). No bare "tons per
    # cubic meter": t/m3 is the metric tonne, and "ton" alone means
    # the US short ton in the weight category.)
    "kg/m³": "kg/m3", "kg/m^3": "kg/m3",
    "kilogrampercubicmeter": "kg/m3", "kilogramspercubicmeter": "kg/m3",
    "kilogrampercubicmetre": "kg/m3", "kilogramspercubicmetre": "kg/m3",
    "kgpercubicmeter": "kg/m3", "kgpercubicmetre": "kg/m3",
    "g/cm³": "g/cm3", "g/cm^3": "g/cm3", "g/cc": "g/cm3",
    "grampercubiccentimeter": "g/cm3", "gramspercubiccentimeter": "g/cm3",
    "grampercubiccentimetre": "g/cm3", "gramspercubiccentimetre": "g/cm3",
    "gpercubiccentimeter": "g/cm3", "gpercubiccentimetre": "g/cm3",
    "gpercc": "g/cm3",
    "grampermilliliter": "g/ml", "gramspermilliliter": "g/ml",
    "grampermillilitre": "g/ml", "gramspermillilitre": "g/ml",
    "kilogramperliter": "kg/l", "kilogramsperliter": "kg/l",
    "kilogramperlitre": "kg/l", "kilogramsperlitre": "kg/l",
    "kgperliter": "kg/l", "kgperlitre": "kg/l",
    "gramperliter": "g/l", "gramsperliter": "g/l",
    "gramperlitre": "g/l", "gramsperlitre": "g/l",
    "gperliter": "g/l", "gperlitre": "g/l",
    "milligramperliter": "mg/l", "milligramsperliter": "mg/l",
    "milligramperlitre": "mg/l", "milligramsperlitre": "mg/l",
    "mgperliter": "mg/l", "mgperlitre": "mg/l",
    "t/m³": "t/m3", "t/m^3": "t/m3",
    "tonnepercubicmeter": "t/m3", "tonnespercubicmeter": "t/m3",
    "tonnepercubicmetre": "t/m3", "tonnespercubicmetre": "t/m3",
    "lb/ft³": "lb/ft3", "lb/ft^3": "lb/ft3",
    "poundpercubicfoot": "lb/ft3", "poundspercubicfoot": "lb/ft3",
    "poundpercubicfeet": "lb/ft3", "poundspercubicfeet": "lb/ft3",
    "lbpercubicfoot": "lb/ft3", "lbpercubicfeet": "lb/ft3",
    "lb/cuft": "lb/ft3",
    "lb/in³": "lb/in3", "lb/in^3": "lb/in3",
    "poundpercubicinch": "lb/in3", "poundspercubicinch": "lb/in3",
    "poundpercubicinches": "lb/in3", "poundspercubicinches": "lb/in3",
    "lbpercubicinch": "lb/in3",
    "poundpergallon": "lb/gal", "poundspergallon": "lb/gal",
    "lbpergallon": "lb/gal",
    "ouncepergallon": "oz/gal", "ouncespergallon": "oz/gal",
    "ozpergallon": "oz/gal",
    # fuel economy (normalise() lower-cases and strips spaces, so
    # keys are spaceless: "miles per gallon" lands on
    # "milespergallon", "mpg uk" on "mpguk" and "liters per 100 km"
    # on "litersper100km". Hyphens are NOT stripped, so the
    # hyphenated "miles-per-gallon" needs its own key. Plain "mpg"
    # is the US gallon; the imperial-gallon forms all land on
    # "mpg-uk", never on "mpg".)
    "milespergallon": "mpg", "milepergallon": "mpg",
    "miles-per-gallon": "mpg", "mile-per-gallon": "mpg",
    "mpgus": "mpg", "usmpg": "mpg",
    "milesperusgallon": "mpg", "mileperusgallon": "mpg",
    "usmilespergallon": "mpg",
    "mpguk": "mpg-uk", "ukmpg": "mpg-uk",
    "imperialmpg": "mpg-uk", "mpgimperial": "mpg-uk",
    "mpg-imp": "mpg-uk", "impmpg": "mpg-uk",
    "milesperimperialgallon": "mpg-uk",
    "mileperimperialgallon": "mpg-uk",
    "imperialmilespergallon": "mpg-uk",
    "milesperukgallon": "mpg-uk", "ukmilespergallon": "mpg-uk",
    "l100km": "l/100km", "lper100km": "l/100km",
    "litersper100km": "l/100km", "litresper100km": "l/100km",
    "literper100km": "l/100km", "litreper100km": "l/100km",
    "liters/100km": "l/100km", "litres/100km": "l/100km",
    "litersper100kilometers": "l/100km",
    "litresper100kilometres": "l/100km",
    "literper100kilometer": "l/100km",
    "litreper100kilometre": "l/100km",
    "kpl": "km/l",
    "kmperliter": "km/l", "kmperlitre": "km/l",
    "kilometersperliter": "km/l", "kilometresperlitre": "km/l",
    "kilometerperliter": "km/l", "kilometreperlitre": "km/l",
    "miperliter": "mi/l", "miperlitre": "mi/l",
    "milesperliter": "mi/l", "milesperlitre": "mi/l",
    "mileperliter": "mi/l", "mileperlitre": "mi/l",
    # volume flow (normalise() lower-cases and strips spaces, so keys
    # are spaceless: "liters per minute" lands on "litersperminute",
    # "gallons per minute" on "gallonsperminute". Superscript and
    # caret forms are NOT stripped, so "m³/h" and "m^3/h" each need
    # their own key, like the density forms above. "gpm"/"gph" are
    # the US-gallon forms, matching "gal/min"/"gal/h"; "cfs" and
    # "cfm" are cubic feet per second/minute; "cumec" is the
    # hydrology name for 1 m3/s.)
    "milliliterpersecond": "ml/s", "milliliterspersecond": "ml/s",
    "millilitrepersecond": "ml/s", "millilitrespersecond": "ml/s",
    "mlpersecond": "ml/s", "mlps": "ml/s",
    "cm³/s": "cm3/s", "cm^3/s": "cm3/s",
    "cubiccentimeterpersecond": "cm3/s",
    "cubiccentimeterspersecond": "cm3/s",
    "cubiccentimetrepersecond": "cm3/s",
    "cubiccentimetrespersecond": "cm3/s",
    "cc/s": "cm3/s", "ccpersecond": "cm3/s",
    "literpersecond": "l/s", "literspersecond": "l/s",
    "litrepersecond": "l/s", "litrespersecond": "l/s",
    "lpersecond": "l/s", "lps": "l/s",
    "literperminute": "l/min", "litersperminute": "l/min",
    "litreperminute": "l/min", "litresperminute": "l/min",
    "lperminute": "l/min", "lpermin": "l/min", "lpm": "l/min",
    "literperhour": "l/h", "litersperhour": "l/h",
    "litreperhour": "l/h", "litresperhour": "l/h",
    "lperhour": "l/h", "lph": "l/h",
    "m³/s": "m3/s", "m^3/s": "m3/s",
    "cubicmeterpersecond": "m3/s", "cubicmeterspersecond": "m3/s",
    "cubicmetrepersecond": "m3/s", "cubicmetrespersecond": "m3/s",
    "m3persecond": "m3/s", "cumec": "m3/s", "cumecs": "m3/s",
    "cms": "m3/s",
    "m³/min": "m3/min", "m^3/min": "m3/min",
    "cubicmeterperminute": "m3/min", "cubicmetersperminute": "m3/min",
    "cubicmetreperminute": "m3/min", "cubicmetresperminute": "m3/min",
    "m3perminute": "m3/min", "m3permin": "m3/min",
    "m³/h": "m3/h", "m^3/h": "m3/h",
    "cubicmeterperhour": "m3/h", "cubicmetersperhour": "m3/h",
    "cubicmetreperhour": "m3/h", "cubicmetresperhour": "m3/h",
    "m3perhour": "m3/h",
    "gallonperminute": "gal/min", "gallonsperminute": "gal/min",
    "galperminute": "gal/min", "galpermin": "gal/min",
    "gpm": "gal/min", "usgpm": "gal/min",
    "gallonperhour": "gal/h", "gallonsperhour": "gal/h",
    "galperhour": "gal/h", "gph": "gal/h", "usgph": "gal/h",
    "ft³/s": "ft3/s", "ft^3/s": "ft3/s",
    "cubicfootpersecond": "ft3/s", "cubicfeetpersecond": "ft3/s",
    "ft3persecond": "ft3/s", "cfs": "ft3/s",
    "ft³/min": "ft3/min", "ft^3/min": "ft3/min",
    "cubicfootperminute": "ft3/min", "cubicfeetperminute": "ft3/min",
    "ft3perminute": "ft3/min", "ft3permin": "ft3/min",
    "cfm": "ft3/min",
    "in³/s": "in3/s", "in^3/s": "in3/s",
    "cubicinchpersecond": "in3/s", "cubicinchespersecond": "in3/s",
    "in3persecond": "in3/s",
    # illuminance (normalise() lower-cases and strips spaces, so
    # keys are spaceless: "foot candle" lands on "footcandle" and
    # "lumens per square meter" on "lumenspersquaremeter". Hyphens
    # are NOT stripped, so "foot-candle" needs its own key, like the
    # hyphenated "kilowatt-hour" above. "lx" is the SI symbol for
    # the lux; "lm/m2" spells out its definition, and likewise
    # "lm/ft2" is the foot-candle and "lm/cm2" the phot. No
    # foot-lambert alias: that is luminance, not illuminance.)
    "lx": "lux",
    "metercandle": "lux", "metrecandle": "lux",
    "meter-candle": "lux", "metre-candle": "lux",
    "lm/m2": "lux", "lm/m²": "lux", "lm/m^2": "lux",
    "lumenpersquaremeter": "lux", "lumenspersquaremeter": "lux",
    "lumenpersquaremetre": "lux", "lumenspersquaremetre": "lux",
    "footcandle": "fc", "footcandles": "fc",
    "foot-candle": "fc", "foot-candles": "fc",
    "lm/ft2": "fc", "lm/ft²": "fc", "lm/ft^2": "fc",
    "lumenpersquarefoot": "fc", "lumenspersquarefoot": "fc",
    "lumenpersquarefeet": "fc", "lumenspersquarefeet": "fc",
    "millilux": "mlx", "kilolux": "klx",
    "phots": "ph",
    "lm/cm2": "ph", "lm/cm²": "ph", "lm/cm^2": "ph",
    "lumenpersquarecentimeter": "ph",
    "lumenspersquarecentimeter": "ph",
    "lumenpersquarecentimetre": "ph",
    "lumenspersquarecentimetre": "ph",
    "nox": "nx", "noxes": "nx",
}


def normalise(unit: str) -> str:
    """Lower-case, strip whitespace, resolve aliases to the canonical unit."""
    # Remove ALL whitespace, not just the ASCII space: only " " used
    # to be stripped, so a unit pasted with a tab or a non-breaking
    # space inside it ("fl\\toz", "square\\u00a0foot") was rejected
    # as unknown even though the same unit with a plain space
    # worked. split() with no argument splits on every Unicode
    # whitespace character, tabs and NBSP included.
    u = "".join(unit.lower().split())
    if u in TEMP_ALIASES:
        return TEMP_ALIASES[u]
    if u in ALIASES:
        return ALIASES[u]
    return u


def find_category(unit: str) -> str | None:
    """Return the category a canonical unit belongs to, or None."""
    if unit in TEMP_ALIASES.values():
        return "temperature"
    if unit in FUEL_ECONOMY:
        return "fuel-economy"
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


def _convert_fuel_economy(value: float, src: str, dst: str,
                          from_unit: str, to_unit: str) -> float:
    """Convert within fuel economy, through the km/l base unit.

    mpg/mpg-uk/km/l/mi/l scale linearly to km/l; l/100km is the
    reciprocal direction (km/l = 100 / (l/100km)), so a conversion
    with l/100km on exactly one side is result = C / value, with
    C = 100 / (the other unit's km/l factor) — e.g. l/100km =
    235.214583.../mpg. Zero needs care: 0 mpg is 0 km/l, but 0 mpg
    in l/100km (and 0 l/100km in mpg) is infinite consumption /
    infinite economy, so it is rejected instead of printing inf;
    converting a unit to itself is always the value itself, zero
    included. Scaling by powers of two (frexp/ldexp), like the
    multiplicative path in convert(), keeps a representable result
    representable even when the km/l intermediate would overflow
    ("1.2e308 mi/l l/100km" is 5.178...e-307, not 0 or inf), and a
    genuinely unrepresentable result fails loudly either way.
    """
    if src == dst:
        return float(value)
    src_inverse = FUEL_ECONOMY[src] is None
    dst_inverse = FUEL_ECONOMY[dst] is None
    if value == 0:
        if src_inverse or dst_inverse:
            raise ValueError(
                f"cannot convert 0 {from_unit} to {to_unit}: "
                "the result is infinite (zero fuel economy is "
                "infinite consumption, and vice versa)"
            )
        return 0.0
    m_value, e_value = math.frexp(value)
    if src_inverse != dst_inverse:
        factor = FUEL_ECONOMY[dst] if src_inverse else FUEL_ECONOMY[src]
        m_const, e_const = math.frexp(100.0 / factor)
        mantissa = m_const / m_value
        exponent = e_const - e_value
    else:
        m_src, e_src = math.frexp(FUEL_ECONOMY[src])
        m_dst, e_dst = math.frexp(FUEL_ECONOMY[dst])
        mantissa = m_value * m_src / m_dst
        exponent = e_value + e_src - e_dst
    try:
        result = math.ldexp(mantissa, exponent)
    except OverflowError:
        raise ValueError(
            f"result of converting {format_number(value)} {from_unit} to "
            f"{to_unit} is too large to represent"
        ) from None
    if result == 0:
        raise ValueError(
            f"result of converting {format_number(value)} {from_unit} to "
            f"{to_unit} is too small to represent"
        )
    return _finite(result, value, from_unit, to_unit)


def convert(value: float, from_unit: str, to_unit: str) -> float:
    """Convert value from from_unit to to_unit.

    Raises ValueError with a human-readable message for unknown units,
    incompatible categories, non-finite values, negative values outside
    temperature, physically impossible temperatures, a zero fuel
    economy converted to or from l/100km (an infinite result), or a
    result too large or too small to represent (overflow / underflow).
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

    # Only temperatures can be negative: a negative length, weight,
    # area, volume, time, speed, or data size is physically meaningless,
    # the same way a temperature below absolute zero is (checked below).
    # Zero is fine everywhere.
    if cat_src != "temperature" and value < 0:
        raise ValueError(
            f"invalid value: {format_number(value)} {from_unit} is negative "
            f"— {cat_src} cannot be below zero"
        )

    if cat_src == "temperature":
        kelvin = to_kelvin(value, src)
        if kelvin < 0:
            raise ValueError(
                f"temperature {format_number(value)} {from_unit} "
                "is below absolute zero"
            )
        return _finite(from_kelvin(kelvin, dst), value, from_unit, to_unit)

    if cat_src == "fuel-economy":
        # Before the zero shortcut below: 0 mpg in l/100km is not
        # 0, it is infinite consumption (see _convert_fuel_economy).
        return _convert_fuel_economy(value, src, dst, from_unit, to_unit)

    if value == 0:
        return 0.0
    # Scale by powers of two instead of going through the base unit:
    # value * factor overflowed the intermediate even when the final
    # result fits ("1e308 mi km" failed as "too large" although the
    # answer, 1.609344e308, is representable), and a result smaller
    # than the smallest subnormal underflowed to a silent 0
    # ("5e-324 mm km" printed "= 0 km" with exit code 0). Splitting
    # value and both factors with frexp keeps the mantissa near 1, so
    # only a genuinely unrepresentable result fails — loudly, either
    # way, instead of printing inf or 0.
    m_value, e_value = math.frexp(value)
    m_src, e_src = math.frexp(UNITS[cat_src][src])
    m_dst, e_dst = math.frexp(UNITS[cat_src][dst])
    try:
        result = math.ldexp(m_value * m_src / m_dst,
                            e_value + e_src - e_dst)
    except OverflowError:
        raise ValueError(
            f"result of converting {format_number(value)} {from_unit} to "
            f"{to_unit} is too large to represent"
        ) from None
    if result == 0:
        raise ValueError(
            f"result of converting {format_number(value)} {from_unit} to "
            f"{to_unit} is too small to represent"
        )
    return _finite(result, value, from_unit, to_unit)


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


def format_number(value: float, precision: int | None = None) -> str:
    """Compact display: up to 10 significant digits, no trailing zeros,
    scientific notation for very small/large values (so 1 mm in miles
    shows 6.213711922e-07 instead of rounding to 0).

    With precision (from --precision N), fixed-point with exactly N
    decimal places instead — including trailing zeros, and a result
    that rounds to zero never shows a minus sign ("-0.00").
    """
    if precision is not None:
        text = f"{value:.{precision}f}"
        if float(text) == 0:
            text = text.lstrip("-")
        return text
    if value == 0:
        return "0"
    return f"{value:.10g}"


def list_units(category: str | None) -> str:
    if category is None or category == "__all__":
        lines = []
        for cat in UNITS:
            lines.append(f"{cat}: {', '.join(UNITS[cat])}")
        lines.append(f"fuel-economy: {', '.join(FUEL_ECONOMY)}")
        lines.append("temperature: c, f, k")
        return "\n".join(lines)
    cat = category.strip().lower()
    # "fuel economy", "fuel_economy", "fueleconomy" and plain "fuel"
    # all mean the fuel-economy category, whose canonical name is
    # the hyphenated one convert() reports in error messages.
    squashed = cat.replace(" ", "").replace("_", "").replace("-", "")
    if squashed in ("fuel", "fueleconomy"):
        cat = "fuel-economy"
    # Likewise "volume flow", "volume_flow", "volumeflow", plain
    # "flow" and "volumetric flow" all mean the volume-flow
    # category, whose canonical name is the hyphenated one.
    if squashed in ("flow", "volumeflow", "volumetricflow"):
        cat = "volume-flow"
    if cat == "temperature":
        return "temperature: c, f, k"
    if cat == "fuel-economy":
        return f"fuel-economy: {', '.join(FUEL_ECONOMY)}"
    if cat in UNITS:
        return f"{cat}: {', '.join(UNITS[cat])}"
    known = ", ".join(list(UNITS) + ["fuel-economy", "temperature"])
    raise ValueError(f"unknown category: '{category}' (known: {known})")


def parse_repl_conversion(text: str) -> tuple[float, str, str]:
    """Parse one REPL line "<value> <from...> <to...>" into its parts.

    The command line takes quoted multi-word units ("fl oz", "square
    foot", "kilometer per hour") as single arguments, but a REPL line
    has no quoting — so "1 fl oz ml" used to fail with "expected: <value>
    <from_unit> <to_unit>" even though the CLI form works. The unit
    words after the value are therefore split greedily: every split
    point is tried, and the first split where both sides resolve to
    known units of the same category wins ("1 square foot m2" ->
    from "square foot", to "m2"). A line with no such split and exactly
    three tokens ("1 parsec m", "1 m s") is passed through as-is, so
    convert() still reports the precise error ("unknown unit",
    "cannot convert ..."). Anything else ("1 km", "hello") raises
    ValueError with the same message the old code printed.
    """
    tokens = text.split()
    if len(tokens) < 3:
        raise ValueError(
            "expected: <value> <from_unit> <to_unit> "
            "(or 'help', 'list', 'quit')"
        )
    try:
        value = float(tokens[0])
    except ValueError:
        raise ValueError(
            f"invalid value: {tokens[0]!r} is not a number"
        ) from None
    rest = tokens[1:]
    for i in range(1, len(rest)):
        src = normalise(" ".join(rest[:i]))
        dst = normalise(" ".join(rest[i:]))
        cat_src = find_category(src)
        cat_dst = find_category(dst)
        if cat_src is not None and cat_src == cat_dst:
            return value, " ".join(rest[:i]), " ".join(rest[i:])
    if len(rest) == 2:
        # No multi-word reading, but a plain "<value> <from> <to>":
        # hand it to convert() so the error is the precise one
        # ("unknown unit: 'parsec'", "cannot convert ...") instead of
        # the generic "expected ..." message.
        return value, rest[0], rest[1]
    raise ValueError(
        "expected: <value> <from_unit> <to_unit> "
        "(or 'help', 'list', 'quit')"
    )


def interactive_loop(in_stream=None, out_stream=None, precision=None) -> int:
    """Read-Eval-Print loop: one conversion per line, until quit/EOF.

    Each line is "<value> <from_unit> <to_unit>", exactly like the
    command-line form. "list [category]" prints the unit list, "help"
    prints a reminder, "quit"/"exit" (or Ctrl+D / EOF) ends the loop
    with exit code 0. A bad line prints "error: ..." and the loop
    carries on — one typo must not kill the session. Ctrl+C ends the
    loop cleanly with exit code 130 instead of a traceback.

    Streams default to sys.stdin/sys.stdout at call time (so tests can
    pass StringIO objects instead).
    """
    instream = sys.stdin if in_stream is None else in_stream
    outstream = sys.stdout if out_stream is None else out_stream
    print("Unit converter — type '<value> <from> <to>', 'list [category]', "
          "'help', or 'quit'.", file=outstream)
    while True:
        try:
            print("convert> ", end="", flush=True, file=outstream)
            line = instream.readline()
        except KeyboardInterrupt:
            print(file=outstream)
            return 130
        if line == "":
            return 0  # EOF (Ctrl+D)
        text = line.strip()
        if not text:
            continue
        lowered = text.lower()
        if lowered in ("quit", "exit"):
            return 0
        if lowered == "help":
            print("Enter a conversion as: <value> <from_unit> <to_unit>",
                  file=outstream)
            print("Commands: list [category] — show units; "
                  "help — this text; quit — exit.", file=outstream)
            continue
        if lowered == "list" or lowered.startswith("list "):
            category = text[4:].strip() or None
            try:
                print(list_units(category), file=outstream)
            except ValueError as exc:
                print(f"error: {exc}", file=outstream)
            continue
        try:
            value, from_unit, to_unit = parse_repl_conversion(text)
        except ValueError as exc:
            print(f"error: {exc}", file=outstream)
            continue
        try:
            result = convert(value, from_unit, to_unit)
        except ValueError as exc:
            print(f"error: {exc}", file=outstream)
            continue
        print(f"{format_number(value, precision)} {from_unit} = "
              f"{format_number(result, precision)} {to_unit}",
              file=outstream)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="convert.py",
        description=(
            "Offline unit converter for length, area, weight, volume, "
            "temperature, time, speed, data, pressure, frequency, energy, power, angle, torque, density, fuel economy, volume flow, and illuminance."
        ),
    )
    # "value" is deliberately a plain string, NOT type=float: with
    # type=float argparse rejects a non-numeric value by raising
    # SystemExit(2) with its own usage dump, instead of main()
    # returning 2 with the tool's one-line "error: ..." message like
    # every other failure — so `convert.py abc km mi` crashed out of
    # main() rather than failing cleanly. Parsing it here keeps the
    # exit code and the message format consistent.
    parser.add_argument("value", nargs="?",
                        help="numeric value to convert")
    parser.add_argument("from_unit", nargs="?",
                        help="unit to convert from, e.g. km")
    parser.add_argument("to_unit", nargs="?",
                        help="unit to convert to, e.g. mi")
    parser.add_argument("--list-units", nargs="?", const="__all__",
                        default=None, metavar="CATEGORY",
                        help="list units, optionally for one category "
                             "(length, area, weight, volume, temperature, time, speed, data, pressure, frequency, energy, power, angle, torque, density, fuel-economy, volume-flow, illuminance)")
    parser.add_argument("--precision", metavar="N", default=None,
                        help="decimal places in the output, 0-15 "
                             "(default: up to 10 significant digits); "
                             "also applies inside --interactive")
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {__version__}",
                        help="show the version and exit")
    parser.add_argument("--interactive", action="store_true",
                        help="start an interactive session: one conversion "
                             "per line ('list', 'help', 'quit')")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    # --precision is parsed here (not type=int) so a bad value fails
    # with the tool's one-line error and return 2, like a bad value.
    precision = None
    if args.precision is not None:
        try:
            precision = int(args.precision)
        except ValueError:
            print(f"error: invalid --precision {args.precision!r}: "
                  "not a whole number", file=sys.stderr)
            return 2
        if not 0 <= precision <= 15:
            print(f"error: --precision must be between 0 and 15, "
                  f"not {precision}", file=sys.stderr)
            return 2

    if args.interactive:
        # --interactive is a mode of its own: combining it with a
        # conversion or --list-units used to silently ignore the other
        # arguments and just start the REPL, which hid typos.
        if (args.value is not None or args.from_unit is not None
                or args.to_unit is not None or args.list_units is not None):
            print("error: --interactive cannot be combined with a "
                  "conversion or --list-units", file=sys.stderr)
            return 2
        return interactive_loop(precision=precision)

    if args.list_units is not None:
        # Same silent-ignore bug the other way round: "convert.py 1 km
        # mi --list-units" used to print the unit list, exit 0, and drop
        # the conversion without a word.
        if (args.value is not None or args.from_unit is not None
                or args.to_unit is not None):
            print("error: --list-units cannot be combined with a "
                  "conversion", file=sys.stderr)
            return 2
        if precision is not None:
            print("error: --precision cannot be combined with "
                  "--list-units (there is no number to format)",
                  file=sys.stderr)
            return 2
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
        value = float(args.value)
    except ValueError:
        print(f"error: invalid value: {args.value!r} is not a number",
              file=sys.stderr)
        return 2

    try:
        result = convert(value, args.from_unit, args.to_unit)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"{format_number(value, precision)} {args.from_unit} = "
          f"{format_number(result, precision)} {args.to_unit}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
