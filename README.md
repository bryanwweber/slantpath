# slantpath

slantpath focuses on radio-wave propagation and atmospheric attenuation along
Earth–satellite paths. Use ITU-R P.618-14 to estimate fixed-path rain loss
in dB. For 99.99% availability considering rain alone, request 0.01% annual
exceedance. Supply the one-minute rainfall rate exceeded for 0.01% of the
year even if you change the target percentage.

```python
import slantpath as sp

loss_db = sp.rain_attenuation(
    20,  # GHz
    35,  # elevation in degrees
    45,  # polarization tilt in degrees
    latitude=-25,  # degrees north
    station_height=0.5,  # km above mean sea level
    rain_height=5,  # km above mean sea level
    rainfall_rate_001=30,  # mm/h
    time_percentage=0.01,
)
```

The rain prediction covers 1–55 GHz and 0.001–5% annual exceedance.
See the [examples](docs/examples.md) for a frequency by availability grid.

## Specific attenuation

Use ITU-R P.838-3 to calculate specific
rain attenuation in dB/km for a single path or a grid.

```python
import numpy as np
import slantpath as sp

gamma = sp.specific_attenuation(
    frequency=np.array([[20.0], [30.0]]),  # GHz
    rainfall_rate=[5, 25, 50],  # mm/h
    elevation=35.0,  # degrees
    polarization=45.0,  # degrees from horizontal (circular)
)
# Each row corresponds to one frequency, each column to one rain rate.
assert gamma.shape == (2, 3)
```

All four specific attenuation arguments are required. Real inputs follow NumPy
broadcasting rules. Equal-length vectors give pairwise results. Scalars give a NumPy
float64 and arrays give float64 results with the broadcast shape.

P.838-3 covers 1 to 1000 GHz inclusive. Both angles can be signed.

## Bounds handling

Both functions support `bounds_error` for inputs outside the model range.

- `"raise"` (default) raises `ValueError` for the entire call.
- `"nan"` returns `NaN` at affected positions and keeps valid results.
- `"warn"` extrapolates with one warning per out-of-range parameter.
- `"suppress"` extrapolates positive frequencies silently.

For P.618, the extrapolation modes also permit annual exceedance percentages
above 0 through 100. Elevation must be 0–90° and latitude must be between −90° and 90°.

Nonpositive frequencies, negative rain rates, and nonfinite inputs raise
`ValueError` in every mode except `"nan"`, which masks them. Boolean
options now raise `ValueError`. Replace `True` with `"raise"` and `False`
with `"nan"`.

```python
gamma = sp.specific_attenuation([20, 1001], 25, 35, 45, bounds_error="nan")
assert np.isfinite(gamma[0]) and np.isnan(gamma[1])
```

The [ITU-R catalog](itu-r/CATALOG.md) lists the available PDFs, model inputs,
verification files, and known differences between model revisions and validation
examples.

See the [roadmap](ROADMAP.md) for planned capabilities, the
[architecture principles](ARCHITECTURE.md) for the design, and the
[implementation checklist](TODO.md) for planned work.

## Runtime data

`sp.data.download()` prepares all supported maps, currently the ITU-R
P.839-4 freezing level map. Slantpath verifies each archive with SHA-256
and reuses valid copies. Importing Slantpath and calculating attenuation
with explicit inputs require no downloads. Rain height is still required.

Use `sp.data.get_dir()` to find the directory. Slantpath checks
`SLANTPATH_DATA` first, then a path set with `sp.data.set_dir(path)`.
Pass `None` to clear the process override. Default locations vary by platform.

- Linux and other Unix systems use `$XDG_DATA_HOME/slantpath-data` or
  `~/.local/share/slantpath-data`.
- macOS uses `~/Library/Application Support/slantpath-data`.
- Windows uses `%LOCALAPPDATA%\slantpath-data`.

For offline use, run `sp.data.download()` on a connected machine. Copy
`P.839-4-201309-I.zip` intact to the target data directory and set
`SLANTPATH_OFFLINE=1`. Calling `sp.data.download()` there verifies the
local copy without connecting to the network.

## Python development

slantpath requires Python 3.12 or later and NumPy 2.5 or later.
Use [uv](https://docs.astral.sh/uv/) for development. From the
repository root with a C compiler and Python development headers available, run

```sh
uv sync --locked --no-build-isolation-package slantpath
uv run --locked python-zig build test
uv run --locked python-zig fmt --check build.zig src/zig benchmarks
uv run --locked pytest
uv run --locked ruff check
uv run --locked ruff format --check
uv run --locked ty check
uv run --locked tombi lint
uv run --locked tombi format --check
uv run --locked rumdl check .
uv build
```

Run `uv run --locked pytest tests/validation` for numerical validation against
the independent P.838-3 reference and all 64 fixed-path P.618-14 workbook
cases. Run the API tests separately with
`uv run --locked pytest tests/test_p838.py tests/test_p618.py`.
The default suite includes both.

Run `uv run --locked python -m benchmarks.p838` to compare timings and
relative errors against NumPy. Tests use a relative tolerance of `1e-12`
with zero absolute tolerance for the equations. The Zig tests also compare
coefficients with Table 5 to the precision printed in P.838-3.

Run `uv run --locked python -m benchmarks.p618` to time the public rain
prediction API. Each layout gets one warm-up call, then five timed rounds.
The table reports the median time per call and millions of links per second.
Input setup and accuracy checks are outside the timer. The measured call
includes input validation, broadcasting, allocation, and native computation.

The same command reports output payload and peak traced allocation in
bytes. After timing each layout, it takes the median of five separately
traced calls. Run without external `tracemalloc` tracing. The peak includes
the result and temporary Python and NumPy allocations. It excludes input
setup, native stack space and any untraced allocations. See the
[memory comparison](benchmarks/p618.md#memory-per-call) for examples.

Compare frequency sweeps, probability sweeps, the same probabilities with
a negative stride of two elements, and grids of stations by elevation.
The [fixed-geometry comparison](benchmarks/p618.md#fixed-geometry-sweeps)
uses three sweeps of 100,000 links each. Compare `low_angle` at 3° with
`frequency` at 35° to cover both distance formulas. The `rainfall` sweep
holds frequency at 20 GHz and elevation at 35°.
The [many-path cases](benchmarks/p618.md#angle-reuse-across-paths) also
compare one and four percentages across 100,000 paths. In both tables
the links column counts predictions, so four percentages give 400,000
links. The maximum relative error compares up to 17 evenly spaced results per
layout with scalar calls. Run the validation tests above for the independent
workbook comparison.

On Linux, run the same layouts through the native Zig loop with

```sh
uv run --locked python-zig build bench -Doptimize=ReleaseFast -Dcpu=baseline
```

The timer covers calls to the compiled loop with preallocated inputs and
outputs. A site grid calls the loop once per station. The four-percentage
cases call it once per percentage across all paths. The Linux x86-64
and ARM64 benchmark jobs run both measurements and publish their medians
in the CI summaries. See the [scalar performance results](benchmarks/p618.md).
Shared runner timings are indicative and can vary.
The [SIMD investigation](benchmarks/p618-vectorization.md) compares lane
counts, CPU targets and math libraries, and explains the wheel trade-offs.

Format TOML with `uv run tombi format` and Markdown with `uv run rumdl fmt .`.

The Python package lives in `src/slantpath/`. The wheel and source archive in
`dist/` exclude the reference material in `itu-r/`. Meson links the Zig static
library into a private NumPy extension. uv installs Zig 0.16.0 as
`python-zig` for development and source builds. With that version on your
PATH, `zig build test` also runs the numerical tests independently of Python.

Run the sync command above before the first `uv run`. Editable installs need
the development environment's build tools so Meson can rebuild on import.
List each new Zig module in `depend_files` in `meson.build` so Ninja tracks edits.
If an earlier sync used temporary tools, repeat the command with
`--reinstall-package slantpath`. Standard builds and
`uv sync --locked --no-dev --no-editable` use isolated build environments.
Installing a prebuilt wheel requires no compiler.

### Continuous integration

Pull requests and pushes to `main` run quality checks on Python 3.15, audit
the workflows with zizmor, and compile and test the extension on native runners.

| Platform | CPython source builds on PRs and `main` |
| --- | --- |
| Linux x86-64 | 3.12, 3.13, 3.14, 3.15, 3.15t |
| Linux ARM64 | 3.15 |
| macOS ARM64 | 3.15 |
| Windows x86-64 | 3.15 |

Each platform runs the Zig tests in a separate job. To run that job locally
with just the Zig toolchain, use `uv run --locked --only-group zig python-zig
build test`. Every Python job builds from source and runs pytest, including
numerical validation. Linux x86-64 also checks a clean install without
development dependencies for each listed interpreter. The `t` suffix denotes
free-threaded CPython.

Pushes to `main` and version tags also build a source archive and test installed
wheels on all four platforms, using manylinux on Linux. To check packaging on
a branch, select **Build and publish** in GitHub Actions and choose **Run
workflow**. Manual runs never publish. Packaging uses cibuildwheel with the uv
frontend and does not restore or save a persistent dependency cache.

### Stable ABI wheels

For GIL-enabled CPython, cibuildwheel builds one `cp312-abi3` wheel per
platform and tests it on Python 3.12 through 3.15. Build with the oldest
supported interpreter to set the wheel's minimum Python version.

```sh
uv build --wheel --python 3.12 -Csetup-args=-Dpython.allow_limited_api=true
```

To build the dual `abi3.abi3t` wheel locally, run

```sh
uv build --wheel --python 3.15t -Csetup-args=-Dpython.allow_limited_api=true
```

cibuildwheel checks the ABI and architecture tags of each repaired wheel.
It runs pytest on the free-threaded interpreter and checks that the same
dual-ABI wheel loads on GIL-enabled Python 3.15. The audit allows one symbol
misidentified by abi3audit 0.0.26, the module's own `PyModExport__core` hook.

## Releases

Before the first release, register a
[pending publisher on PyPI](https://pypi.org/manage/account/publishing/) for
`slantpath`. Use GitHub owner `bryanwweber`, repository `slantpath`, workflow
`build.yml`, and environment `pypi`. Restrict deployment to release tags in the
GitHub environment settings.

Update the project version with `uv version` (for example,
`uv version --bump patch`) and commit the version and lockfile changes. Once
the change lands on `main`, verify that **CI**, **zizmor**, and **Build and
publish** passed for that exact commit. Push a `vMAJOR.MINOR.PATCH` tag on
that commit. For example, version `0.1.0` requires the tag `v0.1.0`.
The tag workflow does not rerun CI or zizmor.
It checks the version, rebuilds the distributions, and publishes to public PyPI
using Trusted Publishing after all wheel tests and ABI audits pass.

## API documentation

The [slantpath documentation](https://bryanwweber.github.io/slantpath/)
includes installation instructions, the API reference, and worked examples.
Zensical runs every Python example and renders its output during the build.
After the development sync, preview the site with
`uv run --locked --group docs zensical serve`.

```sh
uv run --locked --group docs zensical build --clean --strict
```

Select **GitHub Actions** as the source in **Settings → Pages** before the
first deployment. Pull requests and pushes to `main` test the examples and
build the site with Zensical in strict mode. Only pushes to `main` publish
`site/` to GitHub Pages.
