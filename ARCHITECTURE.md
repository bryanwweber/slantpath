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

Raise `ValueError` by default when any input is nonfinite or outside the
model's bounds. This keeps invalid links from going unnoticed in a batch.
Callers can explicitly request partial results with `bounds_error=False`,
which yields NaN at affected positions. Shape and type errors still raise.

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

## Distribution

Keep the ITU-R reference collection separate from the installable package.
Users should be able to install a supported wheel without a native toolchain.

Require Python 3.12 or later so all supported interpreters can use NumPy
2.5 and share the same NumPy C API for both stable ABI targets.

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
macOS ARM64, and Windows x86-64. Pull requests cover the minimum Python and
free-threaded Python on Linux x86-64 and the latest supported GIL-enabled
Python on the other platforms. Run the independent Zig tests once per platform
because they do not depend on Python.

Keep wheel packaging out of the pull request path to shorten feedback time.
Validate all supported Python versions on `main` and build wheels from a single
source archive on `main`, manual runs, and version tags. Only development CI
uses the persistent uv cache so release artifacts are isolated from earlier runs.

Tag a commit that passed CI, zizmor, and packaging on `main`. A tag identifies
the same source, so the release workflow relies on that prior validation and
rebuilds, audits, and tests the distributions it will publish. Only a version
tag push can publish to PyPI.

See [TODO.md](TODO.md) for implementation tasks and the [README](README.md)
for current development commands.
