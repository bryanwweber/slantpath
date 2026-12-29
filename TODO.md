# Slantpath implementation checklist

The next [roadmap milestone](ROADMAP.md#1-predict-annual-rain-attenuation)
is fixed-path annual rain attenuation with explicit environmental inputs.
Follow the [architecture](ARCHITECTURE.md) and use the
[README verification commands](README.md#python-development).

## P.618-14 annual rain attenuation

- [ ] Define the `rain_attenuation` API and document units and bounds for
  frequency (GHz), elevation and polarization tilt (degrees), station
  latitude (degrees), station and rain heights (km above mean sea level),
  `rainfall_rate_001` (mm/h), and `time_percentage` (annual exceedance in
  percent). Distinguish the fixed one-minute rain statistic at 0.01% from
  the requested exceedance percentage. Document the 1–55 GHz range and
  0.001–5% annual exceedance range (§2.2.1.1, Step 10). The 50% upper
  limit in §2.5 applies to combined attenuation.
- [ ] Revisit whether invalid and nonfinite inputs should behave consistently
  across all bounds modes. Consider mixed batches and record the decision
  in [Bounds handling](ARCHITECTURE.md#bounds-handling) before implementation.
- [ ] Implement the [bounds modes](ARCHITECTURE.md#bounds-handling) for
  P.838 and P.618. Replace boolean `bounds_error` values with strings in
  the P.838 API, tests, README, and examples. Default to `"raise"`.
  Separate applicability checks from invalid input checks
  in Python and Zig so explicit extrapolation reaches the equations.
- [ ] Implement [P.618-14 §2.2.1.1](itu-r/pdf/P.618-14-202308-I.pdf) in
  `src/zig/p618.zig`. Compute slant length and horizontal projection, reuse
  P.838-3, apply horizontal and vertical adjustments, and derive effective
  path length, attenuation at 0.01%, and attenuation at the requested
  percentage in dB.
- [ ] Add Zig tests for both geometry branches around 5°, zenith, zero
  rainfall, stations at or above rain height, and the latitude, elevation,
  and probability branches in the extrapolation. Check model endpoints.
- [ ] Register a private NumPy ufunc through the C bindings and expose the
  typed Python wrapper. Preserve float64 scalar and array returns, signed
  strides, and broadcasting.
- [ ] Test scalar and batch agreement, pairwise vectors, frequency by
  probability grids, reversed and empty arrays, incompatible shapes,
  nonfinite values, and out-of-range inputs in all four modes. Verify
  warning behavior and invalid inputs in mixed batches. Check that boolean
  `bounds_error` values raise `TypeError`.
- [ ] Validate all 64 cases in the
  [ITU workbook](itu-r/validation/CG-3M3J-13-ValEx-Rev8.3.1.xlsx) sheet
  `P.618-14 A_Rain`, rows 23–86. Use the exact worksheet rainfall rates
  (P.837-7), heights, and elevation angles. Check intermediate quantities
  and final attenuation with documented tolerances. Record revisions and
  provenance in the tests. Keep P.837-8 map validation separate as explained
  in the [catalog](itu-r/CATALOG.md).
- [ ] Add an executable frequency by availability example and API reference.
  Show how 99.99% availability corresponds to 0.01% exceedance for rain
  alone. Run the Zig and Python suites and strict documentation build.

## Rain model performance

Evaluate SIMD after validating P.618 and before adding geographic inputs.
For P.838 on Linux x86-64, a four-lane prototype reduced the time for
100,000 fixed-geometry rates from 0.82 ms to 0.77 ms with no measurable
gain for 16 rates. Use the full rain calculation to judge whether the
additional code is worthwhile.

- [ ] Benchmark P.618 on x86-64 and ARM64 for scalar calls, batches of
  16–256 links, and batches of 100,000–1,000,000 links. Include frequency
  sweeps at fixed geometry, probability sweeps at fixed frequency and
  geometry, and grids with varying site parameters.
- [ ] Profile loop fusion and reuse of invariant calculations, especially
  attenuation at 0.01% across a probability sweep. Compare optimized scalar
  code, compiler auto-vectorization, and an explicit Zig `@Vector` prototype.
- [ ] Check all paths against the same reference cases and bounds tests.
  Cover contiguous and broadcast inputs, scalar tails, and the general
  strided fallback.
- [ ] Record hardware, build settings, timings, numerical errors, and the
  adoption decision. Target at least 20% higher throughput than the best
  baseline without explicit SIMD on representative large workloads, with
  no meaningful regression for scalar calls or small batches.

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
