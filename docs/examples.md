# Examples

These examples use a 35° elevation and circular polarization (45° tilt).
All results are in dB/km, rounded to four decimal places for display.
Run the examples in order after [installing slantpath](index.md#installation).

## Compare two links

Pass equal-length vectors to pair each frequency with one rain rate.
The first link uses 20 GHz and 25 mm/h. The second uses 30 GHz and 50 mm/h.
Both links use the same scalar angles.

```pycon
>>> import numpy as np
>>> import slantpath as sp
>>> links = sp.specific_attenuation([20, 30], [25, 50], 35, 45)
>>> print(links.round(4))
[2.502  8.9629]

```

## Compare every frequency and rain rate

Use `[:, None]` to turn the two frequencies into a column of shape `(2, 1)`.
NumPy broadcasts it against three rain rates of shape `(3,)`, giving six
combinations. Each row is a frequency and each column is a rain rate.

```pycon
>>> grid = sp.specific_attenuation(
...     frequency=np.array([20.0, 30.0])[:, None],
...     rainfall_rate=[5, 25, 50],
...     elevation=35.0,
...     polarization=45.0,
... )
>>> grid.shape
(2, 3)
>>> print(grid.round(4))
[[0.4846 2.502  5.0734]
 [1.0503 4.7006 8.9629]]

```

For example, `grid[0, 1]` reproduces the 20 GHz link at 25 mm/h.
Omitting the new axis would give incompatible shapes `(2,)` and `(3,)`.

## Keep valid results

A frequency of 1001 GHz exceeds the model limit. By default,
[`specific_attenuation`](api.md) raises `ValueError` for the whole call.
Pass `bounds_error=False` to keep the two valid results in place.

```pycon
>>> batch = sp.specific_attenuation([20, 1001, 30], 25, 35, 45, bounds_error=False)
>>> print(batch.round(4))
[2.502     nan 4.7006]

```

If an invalid frequency broadcasts across a whole row of a grid, every
entry in that row becomes `NaN`.
