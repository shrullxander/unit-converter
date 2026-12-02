# unit-converter

Offline command-line unit converter for length, weight, volume, temperature,
and time. Python 3.10+, standard library only, no network access, no
dependencies to install.

## Usage

```bash
python convert.py <value> <from_unit> <to_unit>
python convert.py --list-units [category]
python convert.py --help
```

### Examples

```bash
$ python convert.py 1 km mi
1 km = 0.621371 mi

$ python convert.py 0 C F
0 C = 32 F

$ python convert.py -40 C F
-40 C = -40 F

$ python convert.py 2.5 kg lb
2.5 kg = 5.511557 lb

$ python convert.py 1 gal l
1 gal = 3.785412 l

$ python convert.py 2 h min
2 h = 120 min

$ python convert.py --list-units
length: mm, cm, m, km, in, ft, yd, mi
weight: mg, g, kg, t, oz, lb
volume: ml, l, tsp, tbsp, cup, pt, qt, gal, floz
time: s, sec, min, h, day, week
temperature: c, f, k

$ python convert.py --list-units temperature
temperature: c, f, k
```

Units are case-insensitive, and common full names work too
(`kilometers`, `pounds`, `celsius`, `fahrenheit`, `kelvin`, ...).
Errors exit with code 2 and a one-line message on stderr:

```bash
$ python convert.py 1 kg km
error: cannot convert weight (kg) to length (km)

$ python convert.py 1 parsec m
error: unknown unit: 'parsec'
```

## Conversion table

| Category    | Units (base unit in bold) |
| ----------- | ------------------------- |
| Length      | mm, cm, **m**, km, in, ft, yd, mi |
| Weight      | mg, g, **kg**, t, oz, lb |
| Volume      | ml, **l**, tsp, tbsp, cup, pt, qt, gal, floz |
| Temperature | **c**, f, k |
| Time        | **s**, min, h, day, week |

Reference factors (exact where the definition is exact):

- 1 mi = 1609.344 m, 1 ft = 0.3048 m, 1 in = 0.0254 m (exact, international yard)
- 1 lb = 0.45359237 kg, 1 oz = 0.028349523125 kg (exact, avoirdupois)
- 1 gal (US) = 3.785411784 l, 1 qt = 0.946352946 l, 1 cup = 0.2365882365 l (exact, US customary)
- Temperature: °F = °C × 9/5 + 32; K = °C + 273.15

## Honest limits

- **US customary volume only.** `gal`, `qt`, `pt`, `cup`, `tsp`, `tbsp` and
  `floz` are the US definitions. There is no imperial (UK) gallon — a UK
  gallon is 4.54609 l, not 3.78541 l — so do not use this for UK recipes
  or fuel figures without converting first.
- **Time is calendar-naive.** A `day` is always exactly 24 hours and a
  `week` exactly 7 days. It does not handle leap seconds, daylight-saving
  transitions, months, or years (whose lengths vary).
- **Results are shown with up to 10 significant digits**, switching to
  scientific notation for very small or large values (e.g. `1 mm` in
  miles is `6.213711922e-07`). The underlying arithmetic is
  double-precision floating point, so results carry the usual ~15–16
  significant-digit float error — fine for everyday use, not for
  metrology.
- **Temperature below absolute zero is rejected** (e.g. `-300 C`),
  because it is physically impossible.
- **No currency, no area, no speed, no pressure.** Only the five
  categories above. Area can be approximated by converting lengths
  yourself (e.g. convert each side to metres, then multiply).
- **Offline by design.** Nothing is fetched, logged, or sent anywhere.

## License

MIT — see [LICENSE](LICENSE).
