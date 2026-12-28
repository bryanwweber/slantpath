# Slantpath implementation checklist

Follow the [architecture principles](ARCHITECTURE.md). Start with P.838
specific rain attenuation because it exercises the numerical stack without
requiring map loading.

## P.838 numerical core and build

- [x] Implement the scalar equations in `src/zig/`. Test reference values
  and boundary cases independently with `zig build test`.
- [x] Use `build.zig` to produce a static library with a C ABI.
- [x] Switch from setuptools to meson-python for the first extension. Use a
  Meson custom target to invoke Zig and link the library into the C extension.
  Keep uv for development and packaging.
- [x] Add NumPy as a build and runtime dependency and update the lockfile.

## NumPy integration and Python API

- [x] Register an elementwise ufunc in the private `slantpath._core` extension
  using C bindings in `src/bindings/`.
- [x] Pass each inner loop to Zig with input and output pointers, an element
  count, and signed byte strides. Handle multiple loops per call, zero strides
  for broadcast inputs, negative strides for reversed views, and strided
  outputs. Avoid Python API calls in loops that may run without the GIL.
- [x] Expose a typed wrapper in `src/slantpath/`. Start with float64 computation
  and output, promoting integers. Return `numpy.float64` for scalar calls and
  an ndarray for positive-dimensional results.
- [x] Raise `ValueError` for invalid model inputs by default. Test scalar
  and broadcast results with the explicit `bounds_error=False` option.
- [x] Use pytest to cover lists, tuples, scalars, empty arrays, singleton axes,
  slices, transposes, reversed views, and scalar versus batch agreement.
  Verify equal-length vectors pair elementwise and incompatible shapes raise
  `ValueError`.
- [x] Test the proposed API with this grid of six combinations.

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

## Documentation

- [x] Set up Zensical with an installation guide and an API reference
  covering units, model limits, and return shapes.
- [x] Add runnable P.838-3 examples for a single link, pairwise vectors, and
  the frequency-by-rainfall grid above. Show expected results in dB/km and
  how `bounds_error=False` preserves valid results when one input is invalid.

## Performance

- [x] Keep a NumPy reference in tests. Compare accuracy and timing for scalar,
  small, and large workloads, including contiguous and broadcast inputs.
- [ ] Where benchmarks justify SIMD, use Zig `@Vector` for contiguous inputs,
  splat broadcast values, and handle the remainder with scalar code. Keep
  the general strided loop for other layouts. Verify all paths against the
  same reference cases with documented tolerances. Revisit after profiling
  on other CPUs. For 100,000 rates at fixed geometry on Linux x86-64,
  reusing the power law and evaluating powers with exp/log reduced 3.26 ms
  to 0.82 ms. A four-lane prototype took 0.77 ms with no measurable gain
  for 16 rates, so the extra path was deferred.

## Native releases

- [x] Exclude `itu-r/` from Meson's Git-based source distribution using
  `export-ignore` in `.gitattributes`. Inspect the source archive and wheel.
- [x] Rebuild from the source archive and test the installed wheel outside
  the checkout to detect missing sources or build dependencies. Verified on Linux
  x86-64 with CPython 3.12 and 3.15.
- [x] Run native PR checks on Linux x86-64 and ARM64, macOS ARM64, and Windows
  x86-64. Run independent Zig jobs per platform and cancel superseded PR runs.
- [x] On PRs and `main`, test clean Linux x86-64 source installs in parallel on
  CPython 3.12 through 3.15 and free-threaded 3.15. Restrict persistent uv
  caching to development CI.
- [x] Build and test wheels with cibuildwheel's uv frontend on `main`, manual
  runs, and `vMAJOR.MINOR.PATCH` tags. Verify the architecture and ABI during
  wheel audits. Keep CI and zizmor independent of publishing and retain the
  tag/version check and isolated PyPI Trusted Publishing job.
- [x] Build and audit a `cp312-abi3` wheel per platform and test the same
  binary on GIL-enabled CPython 3.12 through 3.15.
- [x] Build and audit a CPython 3.15 `abi3.abi3t` wheel. Verify import on
  both interpreter variants and run pytest with the GIL disabled.
- [ ] Remove the dual-ABI exception in `.ci_support/audit_wheel.py` once
  the default strict audit accepts the dual-tagged wheels. Track
  [abi3audit issue 215](https://github.com/pypa/abi3audit/issues/215) and
  [PR 233](https://github.com/pypa/abi3audit/pull/233).

## As more models are added

- [ ] Consider multiple-output ufuncs for related components and generalized
  ufuncs for profiles. Use core dimensions for a single profile calculation
  and broadcast the remaining dimensions.
- [ ] Evaluate exposing `out=` and `where=` where useful. Document and test
  masked-output behavior.
- [ ] Record the recommendation revision and input provenance for each
  validation case. For P.618, use the workbook's P.837-7 rainfall inputs
  to isolate the calculation from the local P.837-8 map differences.
  See the [ITU-R catalog](itu-r/CATALOG.md).
