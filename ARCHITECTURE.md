# Slantpath architecture

**Status** — Accepted design for the first native implementation. The current
scaffold uses setuptools and has no numerical kernels. The [README](README.md)
describes how to build and test the current checkout.

The primary goal is a Python API that works the same way for one link and a
grid of links. NumPy handles array semantics. Zig evaluates the equations in
compiled loops. This keeps broadcasting consistent with scientific Python
and lets us fuse calculations without allocating an array for every intermediate.

## Public API contract

Expose typed Python functions with named parameters, documented units, defaults,
and model limits. Keep the compiled module private as `slantpath._core`.
The following illustrative P.838 call computes six combinations in one call.

```python
import numpy as np
import slantpath as sp

gamma = sp.specific_attenuation(
    frequency=np.array([20.0, 30.0])[:, None],  # GHz, shape (2, 1)
    rainfall_rate=[5, 25, 50],  # mm/h, shape (3,)
    elevation=35.0,  # degrees
    polarization=45.0,  # degrees
)
assert gamma.shape == (2, 3)  # dB/km
```

- Accept real scalars, lists, tuples, and NumPy arrays. Start with float64
  computation and output, including for integer inputs.
- For elementwise functions, return a NumPy float64 scalar for scalar inputs
  and an ndarray for a positive-dimensional broadcast result. Preserve
  length-one axes and support empty, sliced, transposed, and reversed arrays.
- Follow NumPy broadcasting. Two vectors of equal length pair elementwise.
  Incompatible shapes raise `ValueError`. Users request an outer product by
  adding an axis explicitly, as above.
- Keep keyword handling and user-facing errors in Python. Document invalid
  physical inputs per model. Avoid Python loops over samples and avoid
  materializing broadcast copies.

## Responsibilities

| Layer | Owns |
| --- | --- |
| Python in `src/slantpath/` | Public signatures, typing, documentation, dataset loading and caching, structured results |
| C in `src/bindings/` | CPython module initialization, NumPy ufunc registration, forwarding buffers to Zig, translating native errors |
| NumPy ufunc machinery | Input conversion, dtype resolution, broadcasting, output allocation and iteration |
| Zig in `src/zig/` | Model equations, interpolation, numerical model composition, and optimized loops independent of Python and NumPy |

Use ordinary ufuncs for elementwise models and multiple outputs when one
calculation produces several components. Consider a generalized ufunc when a
single result consumes a whole profile. Its core dimensions describe one
calculation and NumPy broadcasts the remaining dimensions. Expose `out=` and
`where=` through wrappers where useful, with documented masked-output behavior.

### Native execution

Pass each inner loop across the C ABI with input and output pointers, an
element count, and signed byte strides. NumPy may invoke several inner loops
for one call. A zero input stride reuses one value. A negative stride walks
backward. Honor output strides too. Keep Python objects out of Zig and avoid
Python API calls in loops that can run without the GIL.

Start with a correct general strided loop and independently testable scalar
equations. Measure contiguous and broadcast workloads before adding Zig
`@Vector` kernels. Where useful, load contiguous inputs, splat broadcast values,
and handle remaining elements with the scalar path. Retain the general loop
for other layouts. Array support is an API guarantee. SIMD is an optimization
whose benefit must be measured on target CPUs.

## Build and distribution

Keep uv for development and packaging commands. When adding the first
extension, use meson-python to coordinate the C extension and a Meson custom
target invoking Zig. Link a Zig static library through its C ABI. Keep Zig
build details in `build.zig` and expose independent tests via `zig build test`.
Declare NumPy as both a build and runtime dependency at that point.

Keep `itu-r/` out of wheels and source archives. Account for Meson's Git-based
source distribution with `export-ignore` in `.gitattributes` and inspect both
artifacts. Before publishing native releases, adapt CI to build and test
platform-specific wheels with cibuildwheel. Retain the tag/version check and
isolated PyPI Trusted Publishing job.

## First implementation and verification

Start with P.838 specific rain attenuation because it needs no map loading.

1. Test the scalar Zig equations against reference values and boundary cases.
2. Register the ufunc and test the public API with pytest. Cover scalar and
   array return types, broadcasting, incompatible shapes, unusual strides,
   empty inputs, and scalar versus batch agreement.
3. Compare accuracy and timing against a NumPy reference for scalar, small,
   and large workloads. Keep the reference implementation in tests. Check
   optimized paths against the same cases with documented tolerances.
4. Test the installed wheel outside the checkout and rebuild from the source
   archive to catch missing native sources or build dependencies.

For later models, consult the [ITU-R catalog](itu-r/CATALOG.md). Record the
recommendation revision and input provenance with each validation case.
For example, the P.618 workbook uses P.837-7 rainfall inputs while the local
map is P.837-8. Use the workbook rainfall to isolate P.618 validation.
