# Slantpath roadmap

Slantpath implements ITU-R propagation recommendations for Earth–space
paths. Callers supply link geometry and can provide local environmental
measurements. Orbit calculations, free-space path loss, and equipment
link budgets are outside the package scope.

## Current capability

Slantpath predicts annual fixed-path rain attenuation in dB (P.618-14)
and specific rain attenuation in dB/km (P.838-3). Both Python functions
support scalar and broadcast inputs through compiled NumPy ufuncs.
Tests compare concurrent calls with sequential results on both GIL-enabled
and free-threaded Python.
The [P.618 benchmarks](benchmarks/p618.md) measure the public API and
the native Zig loop separately for the rain model performance checkpoint. See
[TODO.md](TODO.md) for the active checklist and
[ARCHITECTURE.md](ARCHITECTURE.md) for implementation principles.

## Planned progression

### 1. Predict annual rain attenuation

[P.618-14 §2.2.1.1](itu-r/pdf/P.618-14-202308-I.pdf) is available through
`rain_attenuation` with explicit site and rainfall inputs. The
[availability example](docs/examples.md) estimates rain fade margins
for 99.99% availability using 0.01% annual exceedance.

Zig tests check intermediate quantities and Python tests check final
losses against all 64 fixed-path workbook cases with P.837-7 rainfall rates.

**Performance checkpoint.**
[Many-path calculations](benchmarks/p618.md#reuse-across-paths) share
frequency, angle and percentage terms across broadcast inputs. Fixed-path
probability sweeps reuse the attenuation at 0.01%. The
[many-path benchmarks](benchmarks/p618.md#angle-reuse-across-paths)
cover one or four percentages per path. The
[fixed-geometry comparison](benchmarks/p618.md#fixed-geometry-sweeps)
supports keeping the existing scalar loop. The
[x86-64 compiler inspection](benchmarks/p618-vectorization.md) found
one prediction per iteration in both P.618 loops. Next, compare explicit
SIMD against that baseline. Before adding map lookups, compare promising
[rain model optimizations](TODO.md#rain-model-performance) with the baseline
on x86-64 and ARM64. Compare [memory per call](benchmarks/p618.md#memory-per-call)
alongside execution time. Record the decision even if the scalar
implementation remains the best choice.

### 2. Publish validation results

Add a [validation page](TODO.md#validation-results-page) to the documentation.
Start with P.838-3 and the 64 fixed-path P.618-14 workbook cases. Show
how closely the predictions match each reference, which tolerances apply,
and how readers can reproduce the comparisons. Identify model revisions
and input sources so readers can interpret differences.

### 3. Provide ITU-R data at runtime

Design a [runtime data API](ARCHITECTURE.md#runtime-data) before adding map
lookups. Support first-use downloads, advance downloads for offline use,
and a configurable data directory. Ship a manifest with download URLs and
SHA-256 checksums for each model’s supported revision. Start with the
P.839-4 freezing level map.

### 4. Derive environmental inputs from site coordinates

Start with shared interpolation routines guided by P.1144-13 and each
recommendation's grid conventions. Add P.839-4 rain height, the precomputed
P.837-8 rainfall map, then P.1511-3 terrain height for stations of unknown
altitude. Keep explicit inputs available as overrides. Document how users
obtain and cache datasets and how to reproduce a calculation by map revision.
See the [ITU-R catalog](itu-r/CATALOG.md) for sources and validation caveats.

### 5. Predict gaseous attenuation

Use P.676-13 Annex 2 and P.2145-0 annual atmospheric statistics to estimate
oxygen and water vapour losses. Start with elevations of at least 5° and
document the applicable frequency and probability ranges.

### 6. Predict cloud attenuation

Use P.840-9 integrated liquid water statistics to estimate annual cloud loss
along the slant path.

### 7. Predict tropospheric scintillation

Combine P.453-14 wet refractivity with the P.618-14 scintillation method.
Account for antenna aperture and efficiency when estimating fade depth.

### 8. Combine atmospheric losses

Apply P.618-14 §2.5 to rain, gas, cloud, and scintillation predictions.
For annual exceedance from 0.001% through 5%, equation (65) includes rain.
Above 5% through 50%, equation (66) omits rain. Apply the 5% floor for
cloud and gas statistics in equations (67) and (68). Validate the total
against the ITU workbook with consistent input revisions.

### 9. Implement additional P.618 methods

Use caller-supplied elevation statistics for non-geostationary paths.
Implement the P.618 methods for site diversity and
cross-polarization discrimination. Validate each extension against the
corresponding P.618 examples.

## Later performance checkpoints

| After milestone | What to measure |
| --- | --- |
| 4. Geographic inputs | Interpolation throughput, memory locality, and dataset caching |
| 5. Gases | Vectorization across frequencies and atmospheric parameters |
| 8. Combined losses | End-to-end throughput and temporary allocations across models |
