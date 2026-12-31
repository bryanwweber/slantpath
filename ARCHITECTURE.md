# Slantpath architecture

Slantpath should make a calculation for one satellite link as straightforward
as a calculation over a grid of links. The same Python function serves both.

## Public API

Accept real scalars, Python sequences, and NumPy arrays. Follow NumPy
broadcasting rules so callers can express pairwise calculations and grids
through input shapes. Return a scalar for scalar calculations and preserve
the broadcast shape for array results.

Expose typed Python functions with named parameters. Document units, defaults,
model limits, and how invalid inputs are handled. Keep the compiled extension
private so its implementation can evolve independently of the public API.

### Bounds handling

Validate `bounds_error` by membership in the four supported string modes.
Unknown modes and booleans raise `ValueError`. Distinguish inputs
outside a recommendation’s stated range from inputs for which the calculation
is physically or mathematically invalid.

| Mode | Outside the recommendation’s range | Invalid or nonfinite input |
| --- | --- | --- |
| `"raise"` (default) | Raise `ValueError` | Raise `ValueError` |
| `"nan"` | Return NaN at affected positions | Return NaN at affected positions |
| `"warn"` | Extrapolate with a warning | Raise `ValueError` |
| `"suppress"` | Extrapolate silently | Raise `ValueError` |

Convert real inputs to float64 before checking bounds. Validation, warnings,
and the numerical core then use the same values on every platform. Inputs
that round to the same float64 receive the same treatment. Overflow counts
as a nonfinite input. Values that round to zero follow the model’s rules
for zero, which is valid for rainfall and invalid for frequency.

Only `"nan"` preserves valid positions in a mixed batch with invalid inputs.
Callers processing incomplete grids can therefore keep usable results.
The extrapolation modes still reject invalid inputs because extrapolation
requires a meaningful physical and mathematical domain. For P.838, positive
frequencies outside 1–1000 GHz can be extrapolated. Zero and negative
frequencies cannot enter the logarithmic fit. Warn once per extrapolated parameter
in `"warn"` mode.

Keep recommendation limits in the caller so the same Zig equations can
serve models with different applicability ranges and allow explicit
extrapolation. The Python P.838 wrapper enforces 1–1000 GHz by default,
while P.618 uses 1–55 GHz. The shared Zig coefficient fit checks only
that frequency is finite and positive, as required by its logarithm.

As in P.838, accept all P.618 model inputs positionally or by keyword.
Require an explicit exceedance percentage to distinguish the requested
probability from the fixed rainfall statistic. Keep `bounds_error`
keyword-only. Permit extrapolation only for positive
frequencies and percentages in (0, 100]. Geometry remains constrained to
0–90° elevation and ±90° latitude. Warn separately for frequency and annual
exceedance so callers can identify both issues without repeating warnings
for each element of a batch. Shape and type errors always raise. Document
each model’s limits so callers can judge whether extrapolation is useful.

## Runtime data

Use [SatKit’s directory conventions](https://satkit.dev/getting-started/datadirs/)
for the write location. Resolve `SLANTPATH_DATA`, then the process override
from `slantpath.data.set_dir()`, then the platform user data directory with
a `slantpath-data` subdirectory. Use one directory for reads and writes so
`get_dir()` identifies everything to copy to an offline machine.

`slantpath.data.download()` prepares all supported datasets in advance.
Future map lookups will call `_ensure` for just the dataset they need.
Never download on import. With `SLANTPATH_OFFLINE=1`, verify local copies
and report the expected path and source URL for missing or corrupt data.

Ship a Python manifest in the wheel and source distribution so downloads
work independently of the repository’s ITU-R collection. Pin each revision,
URL, archive member paths and SHA-256 digest. Cache the original P.839-4 ZIP
intact so the same digest covers both the download and an offline copy.
Verify staged files before atomic replacement and check cached files before
reuse.

Keep revision selection out of the public API for now. Explicit values
such as rain height, station height, and rainfall rate take precedence
individually and bypass the corresponding map lookups and downloads.

## Division of responsibilities

| Layer | Responsibility |
| --- | --- |
| Python | Public API, user-facing errors, dataset loading and caching, structured results |
| NumPy ufuncs | Input conversion, dtype resolution, broadcasting, output allocation, and iteration |
| C bindings | Connect CPython and NumPy to Zig through a narrow C ABI and translate native errors |
| Zig | Equations, interpolation, model composition, and numerical loops |

Keep the Zig core independent of Python and NumPy so its equations can be
tested in isolation. Keep scientific logic out of the bindings.

## Correctness and performance

Validate models against reference cases with known recommendation revisions
and input sources. Scalar and batch results must agree within documented
numerical tolerances.

Process arrays in compiled loops without expanding broadcast inputs into
full copies. Fuse calculations to limit temporary arrays. Use measurements
to guide SIMD optimization while preserving behavior across array layouts.
Compare explicit Zig `@Vector` code with a scalar control that already
reuses invariant calculations. Keep a general strided fallback and require
the same bounds behavior and numerical tolerances on every path.

Use four lanes for eligible P.618 batches and keep Zig's built-in math
functions. The [lane comparison](benchmarks/p618-vectorization.md)
found little difference between four and eight lanes at varying
frequency. Four used less stack and handled shorter rows. The remaining
fixed-frequency gain did not justify doubling the width. External math
libraries added build complexity for limited apparent portable gain.

Batch contiguous percentage sweeps or paths with contiguous or broadcast
inputs and a shared percentage. Leave the first unsupported group and
the rest of its row to the scalar loop. This preserves shortcuts for
dry paths, masked values, low elevations and irregular strides without
evaluating invalid lanes.

For P.618 sweeps, prepare the path once per NumPy inner loop when all
seven path inputs have zero stride. The attenuation at 0.01%, geometry
and latitude adjustment are then constant. Validate each percentage
separately, including on dry paths. Keep the scalar shortcut for zero
attenuation so an optimized loop cannot evaluate the logarithm of zero.

When paths vary, independently reuse the P.838 coefficient fit, elevation
sine and cosine, polarization factor and Step 10 logarithmic terms when
their respective inputs have zero stride. Pass the elevation cosine from
the path geometry to P.838 to avoid computing it twice even when every
angle varies. Keep this state local to the inner loop and initialize it
only when needed. Eager calculations can raise floating-point errors
for masked inputs or zero-loss paths that require no fit or extrapolation.

Recompute the slant and horizontal distances when individual paths vary.
The [fixed-geometry experiments](benchmarks/p618.md#fixed-geometry-sweeps)
found little benefit from caching distances across frequencies. Caching
additional correction terms also slowed common many-path calculations.

Use a dedicated benchmark matrix so timing coverage can grow independently
of the Python compatibility matrix. Run the public API and the standalone
Zig loop on the same native Linux x86-64 and ARM64 runners. Link both to
the system math library so differences in transcendental implementations
do not distort the comparison. Check samples against scalar calls outside
the timed region. Report medians without a timing threshold because shared
runner performance varies.

Measure the public call's peak traced allocation for the same layouts in
separate rounds so tracing overhead cannot affect the timed calls. Report
the output payload alongside the peak to expose the cost of temporary
arrays. Check native stack use separately when changing the compiled loop.

## Distribution

Keep the ITU-R reference collection separate from the installable package.
Users should be able to install a supported wheel without a native toolchain.

Require Python 3.12 or later so all supported interpreters can use NumPy
2.5 and share the same NumPy C API for both stable ABI targets.

Compile the Zig library for the baseline CPU of each wheel target. A logical vector can
span several registers. Wider vectors alone do not require specialized wheels. Reserve
`-Dcpu=native` for local comparisons. Reconsider runtime dispatch or
[wheel variants](benchmarks/p618-vectorization.md#why-ship-baseline-wheels) only if the
benefit of specialization justifies the extra build and test matrix.

Build one `cp312-abi3` wheel per platform for GIL-enabled CPython. Target
the 3.12 limited API so cibuildwheel can reuse the same binary and test it
on every supported minor version. Keep version-specific builds for development.

Build a dual `abi3.abi3t` wheel with free-threaded CPython 3.15 so the
same binary can load on both interpreter variants. Use the 3.15 limited API,
the PEP 793 export hook, and NumPy's 2.5 C API for this target. The numerical
loop has no shared mutable state and never calls Python, so importing the
extension can leave the GIL disabled.

## Continuous integration and releases

Compile and test the extension on native runners for Linux x86-64 and ARM64,
macOS ARM64, and Windows x86-64. Use the same matrix on pull requests and
pushes to `main`. Build from source in parallel for every supported CPython
on Linux x86-64 to catch interpreter-specific build failures without waiting
for a shared wheel. Use the latest supported GIL-enabled Python on the other
platforms. Run Zig tests in a separate job per platform so a failure to build
the Python extension cannot hide a numerical core failure.

Keep wheel packaging out of the pull request path to shorten feedback time.
Build wheels from a single source archive on `main`, manual runs, and version
tags. Check the repaired wheel's ABI and architecture during cibuildwheel's
audit so a mislabelled wheel fails at the build that produced it. Only
development CI uses the persistent uv cache so release artifacts are isolated
from earlier runs.

Tag a commit that passed CI, zizmor, and packaging on `main`. Use
`vMAJOR.MINOR.PATCH` so each release has one canonical tag. A tag identifies
the same source, so the release workflow relies on that prior validation and
rebuilds, audits, and tests the distributions it will publish. Only a version
tag push can publish to PyPI.

See [ROADMAP.md](ROADMAP.md) for planned capabilities, [TODO.md](TODO.md)
for implementation tasks, and the [README](README.md) for current development
commands.

## API documentation

Generate the Zensical reference from the public Python signatures and
docstrings with mkdocstrings so the reference tracks the implementation.
Run every Python example against the installed extension during the build
and publish its output alongside the code. Only the deployment job
on `main` receives Pages write access, after the examples and strict build pass.
