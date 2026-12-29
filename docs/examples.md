# Examples

These examples use a 35° elevation and circular polarization (45° tilt).
The first two examples give rain loss in dB. The others give specific loss in dB/km.
Run each example independently after [installing slantpath](index.md#installation).

## Estimate rain fade margins by availability

For rain alone, 99.99% availability corresponds to a loss exceeded for
0.01% of an average year. Use the same one-minute rainfall rate exceeded
for 0.01% of the year for every target. Here the illustrative site receives
30 mm/h at that percentile.

The frequency column has shape `(2, 1)`, one row per frequency. NumPy
broadcasts it against the three exceedance percentages. The columns give
99%, 99.9%, and 99.99% availability.

```python exec="on" source="above" result="text"
import numpy as np
import slantpath as sp

exceedance = np.array([1.0, 0.1, 0.01])
loss = sp.rain_attenuation(
    frequency=np.array([[20], [30]]),
    elevation=35,
    polarization=45,
    latitude=-25,
    station_height=0.5,
    rain_height=5,
    rainfall_rate_001=30,
    time_percentage=exceedance,
)
print("Availability (%)", 100 - exceedance)
print("Rain loss (dB)")
print(loss.round(2))
```

The last column gives the rain fade margin for 99.99% availability.
Other atmospheric losses require separate modelling.

## Site rainfall and availability

Suppose the one-minute rainfall rate exceeded for 0.01% of the year is
30 mm/h at one site and 60 mm/h at a wetter site. Keep the link geometry
and rain height identical to isolate the effect of the rainfall rate.

- **Across a row**, keep the site’s `rainfall_rate_001` fixed. Change
  `time_percentage` from 0.1 to 0.01 to raise the availability target
  from 99.9% to 99.99%.
- **Down a column**, keep the availability target fixed. Change
  `rainfall_rate_001` to see how the wetter site affects the rain margin.

```python exec="on" source="above" result="text"
import numpy as np
import slantpath as sp

rates = np.array([30, 60])
loss = sp.rain_attenuation(
    frequency=20,
    elevation=35,
    polarization=45,
    latitude=-25,
    station_height=0.5,
    rain_height=5,
    rainfall_rate_001=rates.reshape(2, 1),
    time_percentage=[0.1, 0.01],
)
print("Site rate     99.9%    99.99%")
for rate, (a, b) in zip(rates, loss, strict=True):
    print(f"{rate} mm/h    {a:5.2f} dB  {b:5.2f} dB")
```

At the 30 mm/h site, increasing the availability target raises the margin
from 7.33 to 19.18 dB. Keeping 99.99% availability and switching to the
60 mm/h site raises it from 19.18 to 29.37 dB. Both sites use the rainfall
statistic for 0.01% of the year, even in the 99.9% column.

## Compare two links

Pass equal-length vectors to pair each frequency with one rain rate.
The first link uses 20 GHz and 25 mm/h. The second uses 30 GHz and 50 mm/h.
Both links use the same scalar angles.

```python exec="on" source="above" result="text"
import slantpath as sp

links = sp.specific_attenuation([20, 30], [25, 50], 35, 45)
print(links.round(4))
```

## Compare every frequency and rain rate

Put the two frequencies in a column of shape `(2, 1)`.
NumPy broadcasts it against three rain rates of shape `(3,)`, giving six
combinations. Each row is a frequency and each column is a rain rate.

```python exec="on" source="above" result="text"
import numpy as np
import slantpath as sp

grid = sp.specific_attenuation(
    frequency=np.array([[20.0], [30.0]]),
    rainfall_rate=[5, 25, 50],
    elevation=35.0,
    polarization=45.0,
)
print(grid.shape)
print(grid.round(4))
```

For example, `grid[0, 1]` reproduces the 20 GHz link at 25 mm/h.
A flat frequency array would give incompatible shapes `(2,)` and `(3,)`.

## Keep valid results

A frequency of 1001 GHz exceeds the model limit. By default,
[`specific_attenuation`](api.md) raises `ValueError` for the whole call.
Pass `bounds_error="nan"` to keep the two valid results in place.

```python exec="on" source="above" result="text"
import slantpath as sp

batch = sp.specific_attenuation([20, 1001, 30], 25, 35, 45, bounds_error="nan")
print(batch.round(4))
```

If an out-of-range frequency broadcasts across a whole row of a grid, every
entry in that row becomes `NaN`.

## Extrapolate beyond the model range

Use `bounds_error="warn"` for a warning when a call extrapolates, or
`"suppress"` for the same result without the warning. Predictions beyond
1–1000 GHz fall outside the validated range of P.838-3. Both modes reject
nonpositive frequencies, negative rainfall, and nonfinite inputs.

```python exec="on" source="above" result="text"
import slantpath as sp

batch = sp.specific_attenuation([20, 1001, 30], 25, 35, 45, bounds_error="suppress")
print(batch.round(4))
```
