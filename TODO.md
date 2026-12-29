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
  the requested exceedance percentage. Limit frequency to 1–55 GHz and
  exceedance to 0.001–5%.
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
  strides, broadcasting, and the existing `bounds_error` behavior.
- [ ] Test scalar and batch agreement, pairwise vectors, frequency by
  probability grids, reversed and empty arrays, incompatible shapes,
  nonfinite values, and out-of-range inputs in both error modes.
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

## Deferred work

- [ ] Remove the dual-ABI exception in `.ci_support/audit_wheel.py` once
  strict auditing accepts dual-tagged wheels. Track
  [abi3audit issue 215](https://github.com/pypa/abi3audit/issues/215) and
  [PR 233](https://github.com/pypa/abi3audit/pull/233).
- [ ] Evaluate multiple-output ufuncs for related components and generalized
  ufuncs for profiles with broadcast dimensions.
- [ ] Evaluate `out=` and `where=` support and define masked-output behavior.
