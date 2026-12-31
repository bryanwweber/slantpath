# Slantpath implementation checklist

The next
[roadmap checkpoint](ROADMAP.md#3-derive-environmental-inputs-from-site-coordinates) is
P.839-4 rain height from site coordinates. Follow the [architecture](ARCHITECTURE.md)
and use the
[README verification commands](README.md#python-development).

## Geographic inputs

- [ ] Load the P.839-4 grid from the verified archive on first use through
  `_ensure(P839)`. Test missing offline data and reuse of the loaded grid
  across calls, including changes to the data directory.
- [ ] Implement interpolation following P.1144-13 and the P.839-4 grid
  conventions. Test grid points, interior locations, poles and longitude
  wrapping. Validate scalar and broadcast rain heights.
- [ ] Integrate the lookup with `rain_attenuation`. Keep explicit rain
  height independent of map access and test that it bypasses downloads.
- [ ] Follow with P.837-8 rainfall rates and P.1511-3 station heights.

## Deferred documentation

- [ ] Document when to use threads with Slantpath. Compare a single broadcast
  call with splitting work across threads on GIL-enabled and free-threaded
  Python. Include an example with shared read-only inputs and separate results.

### Validation results page

- [ ] Generate a
      [validation page](ROADMAP.md#deferred-milestone-for-publishing-validation-results)
      from the same cases used by the numerical tests. Distinguish the P.838-3 NumPy
      reference from the 64 P.618-14 ITU workbook cases. Identify the workbook revision
      and its P.837-7 rainfall rates.
- [ ] Report case counts, tolerances, and maximum absolute and relative
  errors. Show how zero reference values are handled and how to reproduce
  the results locally.
- [ ] Link the page from the documentation navigation and verify that the
  strict build reproduces the results from the installed package.

## Lower-priority performance follow-ups

- [ ] Revisit whether a build-time SIMD lane option would improve on
  [four lanes](benchmarks/p618-vectorization.md) for specific targets.
  Compare throughput and stack use before adding a build setting.
- [ ] Automate native stack comparisons on both architectures. The current
  [memory comparison](benchmarks/p618.md#memory-per-call) includes a manual
  x86-64 check of the P.618 entry point.
- [ ] Revisit the small [ARM64 slowdowns](benchmarks/p618.md#local-x86-64-short-calls)
  for scalar and 16-frequency calls across independent runners. Include
  longer API timings with the shared type tuple.

## Deferred work

- [ ] Remove the dual-ABI exception in `.ci_support/audit_wheel.py` once
  strict auditing accepts dual-tagged wheels. Track
  [abi3audit issue 215](https://github.com/pypa/abi3audit/issues/215) and
  [PR 233](https://github.com/pypa/abi3audit/pull/233).
- [ ] Evaluate multiple-output ufuncs for related components and generalized
  ufuncs for profiles with broadcast dimensions.
- [ ] Evaluate `out=` and `where=` support and define masked-output behavior.
