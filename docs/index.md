# Calculate specific rain attenuation

Slantpath implements the
[ITU-R P.838-3 rain model](https://www.itu.int/rec/R-REC-P.838-3-200503-I/en)
for Earth–satellite links. It calculates how much signal a radio wave loses
per kilometre of rain. The result is in **dB/km**. To estimate total loss in
dB along a path, you also need to know how far the wave travels through rain
and how the rain rate varies along the path.

## Installation

Slantpath requires Python 3.12 or later and NumPy 2.5 or later.
To install the version documented here, clone the repository and use
[uv](https://docs.astral.sh/uv/) from the project root.

```sh
git clone https://github.com/bryanwweber/slantpath.git
cd slantpath
uv sync --locked --no-dev --no-editable
uv run --no-sync python
```

A source build needs a C compiler and Python development headers.
uv installs NumPy and the build tools, including Zig, automatically.

## One link

For a 20 GHz circularly polarized signal at 35° elevation in rain falling
at 25 mm/h, the specific attenuation is about 2.502 dB/km.

```pycon
>>> import slantpath as sp
>>> gamma = sp.specific_attenuation(
...     frequency=20, rainfall_rate=25, elevation=35, polarization=45
... )
>>> print(f"{gamma:.3f} dB/km")
2.502 dB/km

```

See the [API reference](api.md) for units and valid inputs, or try the
[examples](examples.md) to compare several links in one call.
