# Slantpath implementation checklist

Follow the [architecture principles](ARCHITECTURE.md). Start with P.838
specific rain attenuation because it exercises the numerical stack without
requiring map loading.

## P.838 numerical core and build

- [ ] Implement the scalar equations in `src/zig/`. Test reference values
  and boundary cases independently with `zig build test`.
- [ ] Use `build.zig` to produce a static library with a C ABI.
- [ ] Switch from setuptools to meson-python for the first extension. Use a
  Meson custom target to invoke Zig and link the library into the C extension.
  Keep uv for development and packaging.
- [ ] Add NumPy as a build and runtime dependency and update the lockfile.

## NumPy integration and Python API

- [ ] Register an elementwise ufunc in the private `slantpath._core` extension
  using C bindings in `src/bindings/`.
- [ ] Pass each inner loop to Zig with input and output pointers, an element
  count, and signed byte strides. Handle multiple loops per call, zero strides
  for broadcast inputs, negative strides for reversed views, and strided
  outputs. Avoid Python API calls in loops that may run without the GIL.
- [ ] Expose a typed wrapper in `src/slantpath/`. Start with float64 computation
  and output, promoting integers. Return `numpy.float64` for scalar calls and
  an ndarray for positive-dimensional results.
- [ ] Use pytest to cover lists, tuples, scalars, empty arrays, singleton axes,
  slices, transposes, reversed views, and scalar versus batch agreement.
  Verify equal-length vectors pair elementwise and incompatible shapes raise
  `ValueError`.
- [ ] Test the proposed API with this grid of six combinations.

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

## Performance

- [ ] Keep a NumPy reference in tests. Compare accuracy and timing for scalar,
  small, and large workloads, including contiguous and broadcast inputs.
- [ ] Where benchmarks justify SIMD, use Zig `@Vector` for contiguous inputs,
  splat broadcast values, and handle the remainder with scalar code. Keep
  the general strided loop for other layouts. Verify all paths against the
  same reference cases with documented tolerances.

## Native releases

- [ ] Exclude `itu-r/` from Meson's Git-based source distribution using
  `export-ignore` in `.gitattributes`. Inspect the source archive and wheel.
- [ ] Rebuild from the source archive and test the installed wheel outside
  the checkout to detect missing sources or build dependencies.
- [ ] Build and test platform-specific wheels in CI with cibuildwheel.
  Retain the tag/version check and isolated PyPI Trusted Publishing job.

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
