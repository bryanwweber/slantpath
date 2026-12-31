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

- [ ] Settle the production lane count from the
  [pure Zig comparison](benchmarks/p618-vectorization.md#pure-zig-comparison).
  Weigh fixed-frequency throughput against stack use and the minimum
  batch size. Keep baseline wheels and scalar transcendental functions.
- [ ] After the width decision, integrate the selected loop in a separate
  change. Share P.838 constants with the scalar model, preserve lazy
  broadcast reuse and scalar fallback, and remove the benchmark patch
  once the implementation supersedes it. Verify the supported wheel
  targets and free-threaded tests before shipping.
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
