# Examples

These examples use a 35° elevation and circular polarization (45° tilt).
All results are in dB/km, rounded to four decimal places for display.
Run each example independently after [installing slantpath](index.md#installation).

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

Use `[:, None]` to turn the two frequencies into a column of shape `(2, 1)`.
NumPy broadcasts it against three rain rates of shape `(3,)`, giving six
combinations. Each row is a frequency and each column is a rain rate.

```python exec="on" source="above" result="text"
import numpy as np
import slantpath as sp

grid = sp.specific_attenuation(
    frequency=np.array([20.0, 30.0])[:, None],
    rainfall_rate=[5, 25, 50],
    elevation=35.0,
    polarization=45.0,
)
print(grid.shape)
print(grid.round(4))
```

For example, `grid[0, 1]` reproduces the 20 GHz link at 25 mm/h.
Omitting the new axis would give incompatible shapes `(2,)` and `(3,)`.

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
