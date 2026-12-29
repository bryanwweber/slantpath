# Slantpath roadmap

Slantpath implements ITU-R propagation recommendations for Earth–space
paths. Callers supply link geometry and can provide local environmental
measurements. Orbit calculations, free-space path loss, and equipment
link budgets are outside the package scope.

## Current capability

Slantpath computes specific rain attenuation in dB/km using ITU-R P.838-3. The Python
API supports scalar and broadcast inputs through a compiled NumPy ufunc.
Callers can reject, mask, or extrapolate out-of-range frequencies. The Zig core
also predicts annual rain loss in dB for a fixed path. The next step is to expose that
calculation in Python. See [TODO.md](TODO.md) for the active checklist and
[ARCHITECTURE.md](ARCHITECTURE.md) for implementation principles.

## Planned progression

### 1. Predict annual rain attenuation

Expose [P.618-14 §2.2.1.1](itu-r/pdf/P.618-14-202308-I.pdf) for a fixed
path with explicit station height, rain height, and one-minute rainfall rate
exceeded for 0.01% of an average year. Reuse P.838-3 and validate against all
64 fixed-path rain cases in the ITU workbook. A caller should be able to
estimate the rain fade margin for 99.99% availability by requesting 0.01%
annual exceedance.

The Zig tests check intermediate quantities and final losses against rows
23–86 of the ITU workbook using its P.837-7 rainfall rates. Python bindings,
integration with the P.838 bounds modes, and public API validation remain open.

**Performance checkpoint.** After validating P.618 and before adding map
lookups, [benchmark the rain model](TODO.md#rain-model-performance) on
x86-64 and ARM64. Measure the gains from reusing calculations across
broadcast inputs and from explicit SIMD with Zig `@Vector`. Record the
decision even if the scalar implementation remains the best choice.

### 2. Provide ITU-R data at runtime

Design a [runtime data API](ARCHITECTURE.md#runtime-data) before adding map
lookups. Support first-use downloads, advance downloads for offline use,
and a configurable data directory. Ship a manifest with download URLs and
SHA-256 checksums for each model’s supported revision. Start with the
P.839-4 freezing level map.

### 3. Derive environmental inputs from site coordinates

Start with shared interpolation routines guided by P.1144-13 and each
recommendation's grid conventions. Add P.839-4 rain height, the precomputed
P.837-8 rainfall map, then P.1511-3 terrain height for stations of unknown
altitude. Keep explicit inputs available as overrides. Document how users
obtain and cache datasets and how to reproduce a calculation by map revision.
See the [ITU-R catalog](itu-r/CATALOG.md) for sources and validation caveats.

### 4. Predict gaseous attenuation

Use P.676-13 Annex 2 and P.2145-0 annual atmospheric statistics to estimate
oxygen and water vapour losses. Start with elevations of at least 5° and
document the applicable frequency and probability ranges.

### 5. Predict cloud attenuation

Use P.840-9 integrated liquid water statistics to estimate annual cloud loss
along the slant path.

### 6. Predict tropospheric scintillation

Combine P.453-14 wet refractivity with the P.618-14 scintillation method.
Account for antenna aperture and efficiency when estimating fade depth.

### 7. Combine atmospheric losses

Apply P.618-14 §2.5 to rain, gas, cloud, and scintillation predictions.
For annual exceedance from 0.001% through 5%, equation (65) includes rain.
Above 5% through 50%, equation (66) omits rain. Apply the 5% floor for
cloud and gas statistics in equations (67) and (68). Validate the total
against the ITU workbook with consistent input revisions.

### 8. Implement additional P.618 methods

Use caller-supplied elevation statistics for non-geostationary paths.
Implement the P.618 methods for site diversity and
cross-polarization discrimination. Validate each extension against the
corresponding P.618 examples.

## Later performance checkpoints

| After milestone | What to measure |
| --- | --- |
| 3. Geographic inputs | Interpolation throughput, memory locality, and dataset caching |
| 4. Gases | Vectorization across frequencies and atmospheric parameters |
| 7. Combined losses | End-to-end throughput and temporary allocations across models |
