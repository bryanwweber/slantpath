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

- [ ] Compare the [two-lane prototype](benchmarks/p618-vectorization.md)
  against the same scalar revision on ARM64. Run both builds on the same
  runner with baseline CPU settings. Compare API and native timings,
  traced memory, stack use and numerical error. Repeat the tests on 3.15t.
- [ ] Before adoption, investigate the 16-link grid slowdown and larger
  stack frame on x86-64. Measure rows with early dry or masked lanes and
  low elevations. Try bypassing SIMD for short rows. Decide which loops
  justify their complexity against the 20% throughput target on large
  representative workloads without meaningful scalar or small regressions.
  Remove or refresh the experimental patch when the decision is final.
- [ ] Document when to use threads with Slantpath. Compare a single broadcast
  call with splitting work across threads on GIL-enabled and free-threaded
  Python. Include an example with shared read-only inputs and separate results.

### Lower-priority follow-ups

- [ ] Automate native stack comparisons on both architectures. The current
  [memory comparison](benchmarks/p618.md#memory-per-call) includes a manual
  x86-64 check of the P.618 entry point.
- [ ] Revisit the small [ARM64 slowdowns](benchmarks/p618.md#local-x86-64-short-calls)
  for scalar and 16-frequency calls across independent runners. Include
  longer API timings with the shared type tuple.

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
