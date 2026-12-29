# Slantpath implementation checklist

The next [roadmap checkpoint](ROADMAP.md#1-predict-annual-rain-attenuation)
is the performance evaluation of fixed-path annual rain attenuation.
Follow the [architecture](ARCHITECTURE.md) and use the
[README verification commands](README.md#python-development).

## Rain model performance

Evaluate SIMD after validating P.618 and before adding geographic inputs.
For P.838 on Linux x86-64, a four-lane prototype reduced the time for
100,000 fixed-geometry rates from 0.82 ms to 0.77 ms with no measurable
gain for 16 rates. Use the full rain calculation to judge whether the
additional code is worthwhile.

- [ ] Compare each optimization against the [P.618 baselines](benchmarks/p618.md)
  on the same x86-64 and ARM64 machines. Repeat the public API and native
  Zig timings with the same inputs and build settings for each candidate.
- [ ] Recheck the [scalar timing](benchmarks/p618.md#fixed-path-probability-reuse)
  across repeated paired x86-64 runs when evaluating the next optimization.
- [ ] Benchmark a smaller `PreparedPath` that retains only attenuation at
  0.01%, sine of elevation and β below 1%. Compare release builds for
  fixed-path sweeps and many paths at one percentage. Keep intermediate
  values available for workbook validation.
- [ ] Profile the remaining scalar workloads. Measure reuse of geometry
  across frequency sweeps and P.838 coefficients across fixed-frequency
  site grids. Keep the fused strided fallback.
- [ ] Compare the best scalar implementation with compiler auto-vectorization
  and an explicit Zig `@Vector` prototype, including fixed-path probability
  sweeps that already reuse attenuation at 0.01%.
- [ ] Check all paths against the same reference cases and bounds tests.
  Cover contiguous and broadcast inputs, scalar tails, and the general
  strided fallback.
- [ ] Record hardware, build settings, timings, numerical errors, and the
  adoption decision. Target at least 20% higher throughput than the best
  baseline without explicit SIMD on representative large workloads, with
  no meaningful regression for scalar calls or small batches.

## Validation results page

- [ ] Generate a [validation page](ROADMAP.md#2-publish-validation-results)
  from the same cases used by the numerical tests. Distinguish the P.838-3
  NumPy reference from the 64 P.618-14 ITU workbook cases. Identify the
  workbook revision and its P.837-7 rainfall rates.
- [ ] Report case counts, tolerances, and maximum absolute and relative
  errors. Show how zero reference values are handled and how to reproduce
  the results locally.
- [ ] Link the page from the documentation navigation and verify that the
  strict build reproduces the results from the installed package.

## Runtime data before geographic interpolation

- [ ] Package a runtime manifest of source URLs, archive members, and SHA-256
  checksums for supported datasets. Check it against
  [SOURCES.tsv](itu-r/SOURCES.tsv) and [SHA256SUMS](itu-r/SHA256SUMS).
  Verify that both wheel and source installs can read it outside the checkout.
- [ ] Design the [runtime data API](ARCHITECTURE.md#runtime-data) for
  directory selection, first-use downloads, advance downloads, and offline
  operation. Use P.839-4 to test checksum failures, cache reuse, and missing
  files. Verify that a supplied rain height bypasses the map entirely.

## Deferred work

- [ ] Remove the dual-ABI exception in `.ci_support/audit_wheel.py` once
  strict auditing accepts dual-tagged wheels. Track
  [abi3audit issue 215](https://github.com/pypa/abi3audit/issues/215) and
  [PR 233](https://github.com/pypa/abi3audit/pull/233).
- [ ] Evaluate multiple-output ufuncs for related components and generalized
  ufuncs for profiles with broadcast dimensions.
- [ ] Evaluate `out=` and `where=` support and define masked-output behavior.
