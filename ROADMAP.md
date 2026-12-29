# Slantpath roadmap

Slantpath aims to compute Earth–space RF link budgets for individual paths
and grids of sites, frequencies, and availability targets. Each propagation
model should remain usable on its own so engineers can combine predictions
with measured site data and equipment specifications.

## Current capability

Slantpath computes specific rain attenuation in dB/km using ITU-R P.838-3.
The Python API supports scalar and broadcast inputs through a compiled NumPy
ufunc. The next milestone converts that rate into a rain loss in dB along a
specific path. See [TODO.md](TODO.md) for the active checklist and
[ARCHITECTURE.md](ARCHITECTURE.md) for implementation principles.

## Planned progression

### 1. Predict annual rain attenuation

Implement [P.618-14 §2.2.1.1](itu-r/pdf/P.618-14-202308-I.pdf) for a fixed
path with explicit station height, rain height, and one-minute rainfall rate
exceeded for 0.01% of an average year. Reuse P.838-3 and validate against all
64 fixed-path rain cases in the ITU workbook. A caller should be able to
estimate the rain fade margin for 99.99% availability by requesting 0.01%
annual exceedance.

**Performance checkpoint.** After validating P.618 and before adding map
lookups, [benchmark the rain model](TODO.md#rain-model-performance) on
x86-64 and ARM64. Measure the gains from reusing calculations across
broadcast inputs and from explicit SIMD with Zig `@Vector`. Record the
decision even if the scalar implementation remains the best choice.

### 2. Derive environmental inputs from site coordinates

Start with shared interpolation routines guided by P.1144-13 and each
recommendation's grid conventions. Add P.839-4 rain height, the precomputed
P.837-8 rainfall map, then P.1511-3 terrain height for stations of unknown
altitude. Keep explicit inputs available as overrides. Document how users
obtain and cache datasets and how to reproduce a calculation by map revision.
See the [ITU-R catalog](itu-r/CATALOG.md) for sources and validation caveats.

### 3. Compute path geometry and free-space loss

Derive elevation, azimuth, and slant range from station and satellite
positions. Use range and frequency to compute free-space path loss and
establish a baseline for the link budget. Define how to handle satellites
below the horizon.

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
The components have different exceedance statistics, so use the prescribed
combination rules and check each model's limits. Validate the total against
the ITU workbook with consistent input revisions.

### 8. Compute a complete RF link budget

Combine transmit power, antenna gains, system losses, propagation losses,
and receiver noise temperature. Report EIRP, G/T, carrier-to-noise density
ratio (C/N₀), energy per bit to noise density ratio (Eb/N₀), and margin
against a specified receiver requirement. Allow measured losses to replace
individual predictions.

### 9. Extend coverage to advanced link designs

Add time-varying non-geostationary path statistics, site diversity, and
cross-polarization discrimination. Validate each extension against the
corresponding P.618 examples.

## Later performance checkpoints

| After milestone | What to measure |
| --- | --- |
| 2. Geographic inputs | Interpolation throughput, memory locality, and dataset caching |
| 4. Gases | Vectorization across frequencies and atmospheric parameters |
| 7. Combined losses | End-to-end throughput and temporary allocations across models |
| 8. Link budget | Scaling on representative link budgets and large site grids |
