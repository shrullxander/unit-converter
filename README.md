# unit-converter

Offline command-line unit converter for length, area, weight, volume, temperature,
time, speed, data, pressure, frequency, energy, power, angle, torque, density,
fuel economy, volume flow, and illuminance. Python 3.10+, standard library
only, no network access, no dependencies to install. Version 1.16.0.

## Usage

```bash
python convert.py <value> <from_unit> <to_unit>
python convert.py --list-units [category]
python convert.py --interactive
python convert.py 1 km mi --precision 2   # 1.00 km = 0.62 mi
python convert.py --version
python convert.py --help
```

`--precision N` (0–15) prints both numbers with exactly N decimal
places instead of the default up-to-10-significant-digits format; it
also applies inside `--interactive`.

`--interactive` starts a session: one conversion per line, `list
[category]` to see the units, `help` for a reminder, `quit` (or Ctrl+D)
to leave. A bad line prints an error and the session carries on.
Multi-word units work in the REPL too — no quoting needed
(`1 square foot m2`, `1 fl oz ml`, `1 kilometer per hour m/s`):

```bash
$ python convert.py --interactive
Unit converter — type '<value> <from> <to>', 'list [category]', 'help', or 'quit'.
convert> 1 km mi
1 km = 0.6213711922 mi
convert> 1 parsec m
error: unknown unit: 'parsec'
convert> quit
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
2.5 kg = 5.511556555 lb

$ python convert.py 1 gal l
1 gal = 3.785412 l

$ python convert.py 2 h min
2 h = 120 min

$ python convert.py 1 ha m2
1 ha = 10000 m2

$ python convert.py 1 acre m2
1 acre = 4046.856422 m2

$ python convert.py 1 sqmi km2
1 sqmi = 2.58998811 km2

$ python convert.py 100 km/h m/s
100 km/h = 27.77777778 m/s

$ python convert.py 100 km/h mph
100 km/h = 62.13711922 mph

$ python convert.py 60 mph kn
60 mph = 52.13857451 kn

$ python convert.py 1 KiB B
1 KiB = 1024 B

$ python convert.py 1 MB KB
1 MB = 1000 KB

$ python convert.py 1 MB MiB
1 MB = 0.9536743164 MiB

$ python convert.py 8 bit B
8 bit = 1 B

$ python convert.py 100 Mbit KB
100 Mbit = 12500 KB

$ python convert.py 1 MiB Mbit
1 MiB = 8.388608 Mbit

$ python convert.py 1 atm kPa
1 atm = 101.325 kPa

$ python convert.py 1 atm psi
1 atm = 14.69594878 psi

$ python convert.py 30 psi bar
30 psi = 2.068427188 bar

$ python convert.py 760 mmHg atm
760 mmHg = 1.000000142 atm

$ python convert.py 1 MHz kHz
1 MHz = 1000 kHz

$ python convert.py 3600 rpm Hz
3600 rpm = 60 Hz

$ python convert.py 1 kWh J
1 kWh = 3600000 J

$ python convert.py 1 BTU kJ
1 BTU = 1.055055853 kJ

$ python convert.py 1000 cal kcal
1000 cal = 1 kcal

$ python convert.py 1 hp kW
1 hp = 0.745699872 kW

$ python convert.py 12000 "BTU/h" W
12000 BTU/h = 3516.852842 W

$ python convert.py 180 deg rad
180 deg = 3.141592654 rad

$ python convert.py 1 turn deg
1 turn = 360 deg

$ python convert.py 100 grad deg
100 grad = 90 deg

$ python convert.py 1 ton lb
1 ton = 2000 lb

$ python convert.py 1 tonne kg
1 tonne = 1000 kg

$ python convert.py 100 Nm lbf-ft
100 Nm = 73.75621493 lbf-ft

$ python convert.py 1 lbf-ft Nm
1 lbf-ft = 1.355817948 Nm

$ python convert.py 1 g/cm3 kg/m3
1 g/cm3 = 1000 kg/m3

$ python convert.py 1000 kg/m3 lb/ft3
1000 kg/m3 = 62.42796058 lb/ft3

$ python convert.py 30 mpg l/100km
30 mpg = 7.840486111 l/100km

$ python convert.py 8 l/100km mpg
8 l/100km = 29.40182292 mpg

$ python convert.py 30 mpg-uk l/100km
30 mpg-uk = 9.416031211 l/100km

$ python convert.py 15 km/l mpg
15 km/l = 35.2821875 mpg

$ python convert.py 0 "°C" "°F"
0 °C = 32 °F

$ python convert.py 60 l/min l/s
60 l/min = 1 l/s

$ python convert.py 1 m3/h l/min
1 m3/h = 16.66666667 l/min

$ python convert.py 10 gal/min l/min
10 gal/min = 37.85411784 l/min

$ python convert.py 1 ft3/s l/s
1 ft3/s = 28.31684659 l/s

$ python convert.py 1 fc lux
1 fc = 10.76391042 lux

$ python convert.py 500 lux fc
500 lux = 46.45152 fc

$ python convert.py --list-units
length: mm, cm, m, km, in, ft, yd, mi
area: cm2, m2, km2, ha, acre, sqft, sqmi
weight: mg, g, kg, t, oz, lb, uston, ukton
volume: ml, l, tsp, tbsp, cup, pt, qt, gal, floz
time: s, sec, min, h, day, week
speed: m/s, km/h, mph, kn, ft/s
data: b, kb, mb, gb, tb, pb, eb, kib, mib, gib, tib, pib, eib, bit, kbit, mbit, gbit, tbit, pbit, ebit, kibit, mibit, gibit, tibit, pibit, eibit
pressure: pa, kpa, mpa, bar, mbar, hpa, atm, psi, mmhg, torr
frequency: hz, khz, mhz, ghz, thz, rpm
energy: j, kj, mj, gj, wh, kwh, cal, kcal, btu
power: w, kw, mw, gw, hp, btu/h
angle: rad, deg, grad, turn, arcmin, arcsec, mil
torque: nm, knm, ncm, lbf-ft, lbf-in, kgf-m, ozf-in
density: kg/m3, g/cm3, g/ml, kg/l, g/l, mg/l, t/m3, lb/ft3, lb/in3, lb/gal, oz/gal
volume-flow: ml/s, cm3/s, l/s, l/min, l/h, m3/s, m3/min, m3/h, gal/min, gal/h, ft3/s, ft3/min, in3/s
illuminance: lux, fc, mlx, klx, ph, nx
fuel-economy: mpg, mpg-uk, l/100km, km/l, mi/l
temperature: c, f, k

$ python convert.py --list-units area
area: cm2, m2, km2, ha, acre, sqft, sqmi

$ python convert.py --list-units speed
speed: m/s, km/h, mph, kn, ft/s

$ python convert.py --list-units data
data: b, kb, mb, gb, tb, pb, eb, kib, mib, gib, tib, pib, eib, bit, kbit, mbit, gbit, tbit, pbit, ebit, kibit, mibit, gibit, tibit, pibit, eibit

$ python convert.py --list-units temperature
temperature: c, f, k

$ python convert.py --list-units pressure
pressure: pa, kpa, mpa, bar, mbar, hpa, atm, psi, mmhg, torr

$ python convert.py --list-units frequency
frequency: hz, khz, mhz, ghz, thz, rpm

$ python convert.py --list-units energy
energy: j, kj, mj, gj, wh, kwh, cal, kcal, btu

$ python convert.py --list-units power
power: w, kw, mw, gw, hp, btu/h

$ python convert.py --list-units angle
angle: rad, deg, grad, turn, arcmin, arcsec, mil

$ python convert.py --list-units torque
torque: nm, knm, ncm, lbf-ft, lbf-in, kgf-m, ozf-in

$ python convert.py --list-units density
density: kg/m3, g/cm3, g/ml, kg/l, g/l, mg/l, t/m3, lb/ft3, lb/in3, lb/gal, oz/gal

$ python convert.py --list-units fuel-economy
fuel-economy: mpg, mpg-uk, l/100km, km/l, mi/l

$ python convert.py --list-units volume-flow
volume-flow: ml/s, cm3/s, l/s, l/min, l/h, m3/s, m3/min, m3/h, gal/min, gal/h, ft3/s, ft3/min, in3/s

$ python convert.py --list-units illuminance
illuminance: lux, fc, mlx, klx, ph, nx
```

Units are case-insensitive, and common full names work too
(`kilometers`, `pounds`, `hectares`, `square feet`, `miles per hour`,
`knots`, `celsius`, `fahrenheit`, `kelvin`, `kilobytes`, `kibibytes`, `bits`, `kilobits`, `megabits`,
`kibibits`, `mebibits`, `pascals`, `atmospheres`, `pounds per square inch`,
`millimeters of mercury`, `hertz`, `kilohertz`, `megahertz`,
`revolutions per minute`, `joules`, `kilowatt-hours`, `calories`,
`kilocalories`, `british thermal units`, `degrees`, `radians`, `revolutions`,
`arc minutes`, `short tons`, `long tons`, `newton meters`, `pound-feet`,
`foot-pounds`, `inch pounds`, `kg/m³`, `g/cc`, `pounds per cubic foot`, `m²`,
`miles per gallon`, `imperial mpg`, `liters per 100 km`,
`liters per minute`, `gallons per minute`, `gpm`, `cfm`, `m³/h`,
`foot candles`, `lm/m2`, `millilux`, `nox`,
`degrees celsius`, `°C`, `°F`, `°`, ...).
Data units come in two families: decimal KB/MB/GB/... are powers of 1000,
binary KiB/MiB/GiB/... are powers of 1024 — so `1 KB = 1000 B` but
`1 KiB = 1024 B`, and the two convert between each other like any other pair.
Bit units live in the same category, with 1 byte = 8 bits: `1 Mbit =
125,000 B` and `1 Mibit = 131,072 B`, so network speeds quoted in
megabits convert straight to bytes (`100 Mbit = 12500 KB`).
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
| Area        | cm2, **m2**, km2, ha, acre, sqft, sqmi |
| Weight      | mg, g, **kg**, t, oz, lb, uston, ukton |
| Volume      | ml, **l**, tsp, tbsp, cup, pt, qt, gal, floz |
| Temperature | **c**, f, k |
| Time        | **s**, min, h, day, week |
| Speed       | **m/s**, km/h, mph, kn, ft/s |
| Data        | **b**, kb, mb, gb, tb, pb, eb, kib, mib, gib, tib, pib, eib, bit, kbit, mbit, gbit, tbit, pbit, ebit, kibit, mibit, gibit, tibit, pibit, eibit |
| Pressure    | **pa**, kpa, mpa, bar, mbar, hpa, atm, psi, mmhg, torr |
| Frequency   | **hz**, khz, mhz, ghz, thz, rpm |
| Energy      | **j**, kj, mj, gj, wh, kwh, cal, kcal, btu |
| Power       | **w**, kw, mw, gw, hp, btu/h |
| Angle       | **rad**, deg, grad, turn, arcmin, arcsec, mil |
| Torque      | **nm**, knm, ncm, lbf-ft, lbf-in, kgf-m, ozf-in |
| Density     | **kg/m3**, g/cm3, g/ml, kg/l, g/l, mg/l, t/m3, lb/ft3, lb/in3, lb/gal, oz/gal |
| Fuel economy | mpg, mpg-uk, l/100km, **km/l**, mi/l |
| Volume flow | ml/s, cm3/s, l/s, l/min, l/h, **m3/s**, m3/min, m3/h, gal/min, gal/h, ft3/s, ft3/min, in3/s |
| Illuminance | **lux**, fc, mlx, klx, ph, nx |

Reference factors (exact where the definition is exact):

- 1 mi = 1609.344 m, 1 ft = 0.3048 m, 1 in = 0.0254 m (exact, international yard)
- 1 ha = 10,000 m2, 1 acre = 4046.8564224 m2 (exact, international acre),
  1 sqft = 0.09290304 m2 and 1 sqmi = 2589988.110336 m2 (exact, from the
  international foot/mile above)
- 1 gal (US) = 3.785411784 l, 1 qt = 0.946352946 l, 1 cup = 0.2365882365 l (exact, US customary)
- Temperature: °F = °C × 9/5 + 32; K = °C + 273.15
- 1 mph = 0.44704 m/s, 1 km/h = 1000/3600 m/s, 1 knot = 1852/3600 m/s
  (exact, from the international mile/foot and the nautical mile above)
- Data: decimal KB = 1000 B, MB = 1000² B, ...; binary KiB = 1024 B,
  MiB = 1024² B, ... (exact). Bit units are their byte siblings
  divided by 8: 1 kbit = 125 B, 1 Mbit = 125,000 B, 1 kibit = 128 B,
  1 Mibit = 131,072 B (exact), so 1 KB = 8 kbit and 1 KiB = 8 kibit.
- Pressure: 1 atm = 101,325 Pa and 1 bar = 100,000 Pa (exact);
  1 psi = 6,894.757293168 Pa (exact, from 1 lbf/in²). mmHg and torr
  are kept separate on purpose: 1 mmHg is the conventional
  133.322387415 Pa (mercury column), while 1 torr is defined as exactly
  1/760 atm = 133.322368421... Pa — they differ by ~1.4e-7 relative,
  so 760 mmHg is 1.000000142 atm, not exactly 1 atm.
- Frequency: 1 kHz = 1000 Hz, 1 MHz = 1000 kHz, and so on up to THz
  (decimal SI prefixes, exact). 1 rpm is one revolution per minute,
  i.e. 1/60 Hz, so 60 rpm = 1 Hz.
- Energy: 1 Wh = 3600 J and 1 kWh = 3,600,000 J (exact); 1 cal is the
  thermochemical calorie, 4.184 J exactly, and 1 kcal = 4184 J; 1 BTU
  is the International Table BTU, 1055.05585262 J (exact).
- Power: kW/MW/GW are decimal SI prefixes (1 kW = 1000 W, exact);
  1 hp is the mechanical horsepower, 745.699872 W (exact); 1 BTU/h is
  the International Table BTU per hour, 1055.05585262/3600 W. Power and
  energy are different categories — `kW` does not convert to `kWh`.
- Angle: 1 turn is a full circle — 360 deg, 400 grad, 2π rad, 6400 mil
  (exact by definition). 1 deg = 60 arcmin = 3600 arcsec; 1 grad (gon)
  is 1/400 of a turn, so 100 grad = 90 deg. A mil is the NATO angular
  mil, 1/6400 of a turn — not a milliradian (0.001 rad).
- Torque: 1 lbf is the pound-force — one avoirdupois pound
  (0.45359237 kg) under standard gravity (9.80665 m/s²), i.e.
  4.4482216152605 N exactly — so with 1 ft = 0.3048 m and
  1 in = 0.0254 m, 1 lbf-ft = 1.3558179483314004 Nm and
  1 lbf-in = 0.1129848290276167 Nm (exact); 1 ozf-in is a sixteenth
  of a lbf-in. 1 kgf-m = 9.80665 Nm exactly. Torque has the same
  dimensions as energy but is its own category: `Nm` does not
  convert to `J`.
- Density: 1 g/cm3 = 1 g/ml = 1 kg/l = 1 t/m3 = 1000 kg/m3 and
  1 g/l = 1 kg/m3 (exact powers of ten; 1 ml is exactly 1 cm3). The
  imperial units derive from the exact definitions 1 lb =
  0.45359237 kg, 1 ft = 0.3048 m, 1 in = 0.0254 m and 1 US gal =
  3.785411784 l, so 1 lb/ft3 = 16.01846337 kg/m3 and 1 lb/gal =
  119.8264273 kg/m3. `oz` in `oz/gal` is the avoirdupois ounce (a
  mass, 1/16 lb), not the fluid ounce, so 16 oz/gal = 1 lb/gal.
  Density is its own category: `kg/m3` does not convert to `kg`.
- Fuel economy: the base unit is km/l. `mpg`, `mpg-uk`, `km/l` and
  `mi/l` are distance per volume (bigger is thriftier), but
  `l/100km` is volume per distance (bigger is thirstier), so it
  converts by reciprocal: l/100km = 235.214583.../mpg and
  l/100km = 282.480936.../mpg-uk. Plain `mpg` uses the US gallon
  (3.785411784 l exactly, so 1 mpg = 0.4251437074 km/l); `mpg-uk`
  uses the imperial gallon (4.54609 l exactly, so 1 mpg-uk =
  0.3540061899 km/l) — the same car shows a higher mpg-uk number
  than mpg number, so do not mix the two up.
- Volume flow: the base unit is m3/s. The metric units are exact
  scalings of the litre (1 l = 0.001 m3, 1 ml = 1 cm3 = 1e-6 m3)
  over exact minutes/hours, so 60 l/min = 1 l/s and 1 m3/h =
  16.66666667 l/min. The gallon in `gal/min` (gpm) and `gal/h` is
  the US gallon (3.785411784 l exactly, so 1 gpm = 3.785411784
  l/min); there is no imperial-gallon flow unit. `ft3/s` (cfs) =
  0.3048³ m3/s = 28.316846592 l/s, `ft3/min` (cfm) is a sixtieth of
  that, and 1 in3/s = 16.387064 ml/s (exact, from 1 ft = 0.3048 m
  and 1 in = 0.0254 m). Volume flow is its own category: `l/min`
  does not convert to `l` or `min`.
- Illuminance: the base unit is the lux (1 lumen per square metre).
  `fc` is the foot-candle (1 lumen per square foot), so with
  1 ft = 0.3048 m exactly, 1 fc = 10.763910416709722 lux exactly.
  `ph` (phot) is 1 lumen per square centimetre = 10,000 lux, `nx`
  (nox) is exactly 1 millilux, and `mlx`/`klx` are decimal scalings.
  Luminance units (foot-lambert, stilb) are a different quantity and
  are not included — `foot-lambert` is an unknown unit here, not a
  foot-candle. Illuminance is its own category: `lux` does not
  convert to `m2`.
- Weight: 1 lb = 0.45359237 kg and 1 oz = 0.028349523125 kg (exact,
  avoirdupois). `ton` is the US short ton, exactly 2000 lb =
  907.18474 kg; `tonne` (`t`) is the metric tonne, 1000 kg; `ukton`
  is the UK long ton, exactly 2240 lb = 1016.0469088 kg. They are three
  different units — do not mix them up.

## Honest limits

- **US customary volume only.** `gal`, `qt`, `pt`, `cup`, `tsp`, `tbsp` and
  `floz` are the US definitions. There is no imperial (UK) gallon in the
  volume category — a UK gallon is 4.54609 l, not 3.78541 l — so do not
  use `gal` for UK recipes. The one place the imperial gallon does
  appear is fuel economy, as `mpg-uk`; plain `mpg` is the US gallon.
  The same applies to volume flow: `gal/min` (gpm) and `gal/h` use
  the US gallon, with no imperial-gallon flow unit.
- **Time is calendar-naive.** A `day` is always exactly 24 hours and a
  `week` exactly 7 days. It does not handle leap seconds, daylight-saving
  transitions, months, or years (whose lengths vary).
- **Results are shown with up to 10 significant digits**, switching to
  scientific notation for very small or large values (e.g. `1 mm` in
  miles is `6.213711922e-07`). The underlying arithmetic is
  double-precision floating point, so results carry the usual ~15–16
  significant-digit float error — fine for everyday use, not for
  metrology.
- **One calorie, one BTU — by definition.** `cal` is the
  thermochemical calorie (4.184 J); other calorie definitions (mean,
  15 °C, IT) differ by a fraction of a percent. `btu` is the
  International Table BTU (1055.05585262 J). A food Calorie is a
  kilocalorie — use `kcal` (or `food calorie`); because input is
  case-insensitive, `Cal` and `cal` mean the same small calorie here.
- **Temperature below absolute zero is rejected** (e.g. `-300 C`),
  because it is physically impossible. The same applies to negative
  values in every other category: a negative length, weight, or data
  size is rejected too — only temperatures can be negative.
- **Extreme results fail loudly.** A result too large to represent
  is rejected instead of printing `inf`, and one too small (below
  the smallest subnormal double) is rejected instead of printing a
  silent `0` for a non-zero input.
- **Zero fuel economy has no l/100km figure.** `0 mpg` in `l/100km`
  (and `0 l/100km` in `mpg`) would be infinite consumption/economy,
  so it is rejected with an error instead of printing `inf`; zero
  still converts to zero between `mpg`, `mpg-uk`, `km/l` and `mi/l`.
- **No currency.** Only the eighteen categories above.
- **Offline by design.** Nothing is fetched, logged, or sent anywhere.

## License

MIT — see [LICENSE](LICENSE).
