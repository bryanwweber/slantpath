# P.618 SIMD experiment on Linux x86-64

**Keep the scalar release loop for now.** At fixed frequency the two-lane
prototype improved API throughput by 22% across 100,000 paths at one
percentage and 21% at four. Varying frequency gained 12% in both cases.
The fixed-frequency result warrants an ARM64 comparison. Check small grids
and stack use before deciding whether to ship the extra code.

## Scalar control

Zig 0.16.0 compiled the P.618 loop at `cdbc0ee` to process **one prediction
per iteration** with the project's `ReleaseFast` and baseline CPU settings.
This applies to both the fixed-path probability sweep and the general
strided loop. This is the control for the [paired comparison](#paired-comparison).

## Inspect the release code

From the repository root, emit optimized LLVM IR and x86 assembly with
the same target, position-independent code and optimization settings as
the [static library](../build.zig). Run on Linux x86-64.

```sh
out=$(mktemp -d)
uv run --locked python-zig build-lib src/zig/root.zig -static \
  -O ReleaseFast -mcpu baseline -fPIC -femit-bin="$out/core.a" \
  -femit-llvm-ir="$out/core.ll" -femit-asm="$out/core.s"

sed -n '/^define .*@root.slantpath_p618(/,/^}/p' "$out/core.ll" \
  > "$out/p618.ll"
grep -E 'store double .*align 1,|add nuw i64|<[0-9]+ x double>' "$out/p618.ll"
grep -E '^(root[.]|p838[.])|[[:space:]](mulpd|call)[[:space:]]' "$out/core.s"
```

Read the loop bodies in `p618.ll` alongside [root.zig](../src/zig/root.zig).
The filters above locate the relevant instructions. The inspection build's
machine code in the `.text` section matched the normal release archive.

- Each output store writes one `double`, and both prediction loops advance
  the output index by one. A third scalar store handles leading masked
  percentages. Neither prediction loop contains vector arithmetic on doubles.
- The assembly uses scalar instructions such as `mulsd` and `sqrtsd`.
  XMM register use alone does not establish parallel evaluation of links.
  The one packed multiply (`mulpd`) occurs inside `root.slantpath_p838`,
  combining terms of one power law. P.618 calls `p838.Coefficients.init`
  and computes the power law inline.
- The fixed-path loop computes `log(A_0.01)` before iterating. The loop
  still calls scalar `log` and `exp` for the percentage extrapolation.
  The general loop also calls scalar math functions. This inspection
  establishes what the compiler emitted, without identifying a single
  reason it chose scalar code.

## Work per batch

The [P.838 fit](../src/zig/p838.zig) has 18 Gaussian terms plus two
exponentials for the horizontal and vertical coefficients. Its compiled
body contains 20 calls to `exp` and one to `log10`. A broadcast frequency
lets the loop pay that cost once per row.

The table counts calls from the native loop to the system math library
for one batch of 100,000 predictions. A separate
local build used GNU linker `--wrap` counters around one untimed
[benchmark](p618.zig) prediction, excluding input setup and scalar checks.

| Layout | Coefficient fits | exp | log | log10 |
| --- | ---: | ---: | ---: | ---: |
| frequency, low_angle or varying | 100,000 | 2,400,000 | 200,002 | 100,000 |
| rainfall, fixed_freq, fixed_tilt or fixed_angles | 1 | 400,020 | 200,002 | 1 |
| Site grid (100 rows) | 100 | 402,000 | 200,200 | 100 |
| Probability or strided | 1 | 100,023 | 200,002 | 1 |

For example, `fixed_freq` evaluates four exponentials per path for specific
attenuation, the two path corrections and extrapolation. The probability
sweep prepares one path with 23 exponentials including the fit, then uses
one per percentage. These counts depend on the benchmark inputs. Dry
paths and the exact 0.01% shortcut can skip work. Call counts do not
measure the fraction of execution time spent in each function.

## Paired comparison

The [experimental patch](p618-simd.patch) applies to the scalar source in
this revision. Normal builds ignore it. Zig `@Vector(2, f64)` fits two
doubles in one baseline x86-64 SSE2 register. The prototype pairs paths
with a shared percentage from 0.001% to 5% and contiguous or broadcast
inputs. It keeps angle calculations and the P.838 power law scalar, then
packs the path lengths, reductions and extrapolation. At 0.01% it returns
the paired base attenuation directly. A separate loop pairs contiguous
percentages for a fixed path, reusing the logarithm of its base attenuation.

The first unsupported pair and the rest of that row use the scalar loop.
Examples include dry paths, masked values, elevations below 5° or at
zenith, and an exact 0.01% in a probability sweep. Odd tails and irregular
strides also use scalar code. A single such pair early in a row can
therefore remove most of the gain. The site grid starts at 1°.

Disassembly of the installed extension showed packed `sqrtpd`, `mulpd`
and `divpd` instructions. Vector logarithms and exponentials still
compiled to separate scalar libm calls per lane. Varying frequency still
pays for 20 scalar exponentials per fit, which limits the potential gain.

### Local performance baseline

Both builds used Linux x86-64 on an Intel Core i5-1240P, Zig 0.16.0,
`ReleaseFast`, baseline CPU, CPython 3.15.2 with the GIL and NumPy 2.5.5.
I pinned both programs to logical CPU 3 and alternated which build went
first over five pairs of runs. Times are microseconds per batch, taking
the median of five runs of the standard five-round benchmark. API includes
Python validation, broadcasting and output allocation. Zig measures the
native loop with preallocated buffers. Throughput ratios divide the scalar
time by SIMD time, so 1.20 means 20% more predictions per second.

| Layout | Predictions | Scalar API | SIMD API | Scalar Zig | SIMD Zig | API ratio | Zig ratio | Peak bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| scalar | 1 | 2.85 | 2.90 | 0.174 | 0.173 | 0.983 | 1.006 | 1,240 |
| frequency | 16 | 6.19 | 5.99 | 2.523 | 2.301 | 1.033 | 1.096 | 1,256 |
| probability | 16 | 4.03 | 4.02 | 0.375 | 0.363 | 1.002 | 1.033 | 1,256 |
| strided | 16 | 4.02 | 4.04 | 0.375 | 0.375 | 0.995 | 1.000 | 1,256 |
| grid | 16 | 8.07 | 8.13 | 1.432 | 1.499 | 0.993 | 0.955 | 3,816 |
| frequency | 100,000 | 15,705.56 | 14,287.30 | 15,540.863 | 14,136.842 | 1.099 | 1.099 | 801,128 |
| probability | 100,000 | 1,367.67 | 1,225.71 | 1,293.875 | 1,165.369 | 1.116 | 1.110 | 801,128 |
| strided | 100,000 | 1,432.63 | 1,404.95 | 1,291.185 | 1,291.616 | 1.020 | 1.000 | 801,128 |
| grid | 100,000 | 6,295.83 | 6,275.07 | 6,191.378 | 6,160.887 | 1.003 | 1.005 | 1,059,616 |
| low_angle | 100,000 | 15,759.61 | 15,694.42 | 15,619.140 | 15,639.332 | 1.004 | 0.999 | 801,128 |
| rainfall | 100,000 | 5,280.24 | 4,431.98 | 5,142.025 | 4,285.873 | 1.191 | 1.200 | 801,128 |
| varying | 100,000 | 17,427.81 | 15,562.76 | 17,041.910 | 15,205.732 | 1.120 | 1.121 | 800,504 |
| fixed_freq | 100,000 | 7,297.65 | 5,980.49 | 7,025.551 | 5,712.795 | 1.220 | 1.230 | 800,608 |
| fixed_tilt | 100,000 | 6,465.41 | 5,449.47 | 6,216.690 | 5,225.723 | 1.186 | 1.190 | 800,712 |
| fixed_angles | 100,000 | 5,393.57 | 4,491.30 | 5,167.210 | 4,288.141 | 1.201 | 1.205 | 800,816 |
| varying_4 | 400,000 | 66,174.35 | 59,123.26 | 65,833.457 | 58,976.335 | 1.119 | 1.116 | 3,203,272 |
| fixed_freq_4 | 400,000 | 26,220.34 | 21,622.95 | 25,820.124 | 21,278.769 | 1.213 | 1.213 | 3,203,376 |

The 16-link grid took 1.499 µs in Zig, up from 1.432 µs. Four of five
pairs were slower. The API difference was 0.06 µs. The scalar API moved
by 0.05 µs while its Zig time was nearly unchanged. Treat these short
timings as local observations.

All 29 layouts had the same median peak traced bytes in both builds.
This includes eight output bytes per prediction and excludes preallocated
inputs. Native stack space is separate. The P.618 entry point reserved
840 bytes with SIMD versus 488 bytes in the control (`sub rsp,0x348`
versus `0x1e8`), using the [same inspection method](p618.md#memory-per-call).

Both programs reported zero maximum relative error against their scalar
samples in every layout. The prototype passed the Zig and Python suites,
including bounds checks and odd batches with dry or masked lanes under
strict NumPy error handling. Grouping the 64 workbook cases by percentage
with contiguous path inputs gave a maximum relative error of 4.52 × 10⁻¹⁵
against the workbook (tolerance 10⁻¹²). The free-threaded
CPython 3.15t run also passed the concurrency test with the GIL disabled.

### Reproduce the comparison

From the repository root at this report's revision, create isolated
copies. Choose an available logical CPU. Repeat the timing loop five
times, reversing the order on even runs.

```sh
out=$(mktemp -d)
cpu=3
for variant in scalar simd; do
  mkdir "$out/$variant"
  git archive HEAD | tar -x -C "$out/$variant"
done
(cd "$out/simd" && git apply benchmarks/p618-simd.patch)
for variant in scalar simd; do
  (cd "$out/$variant" &&
    uv sync --locked --no-editable --python 3.15 &&
    uv run --no-sync python-zig build test &&
    uv run --no-sync pytest)
done

for variant in scalar simd; do
  (cd "$out/$variant" &&
    taskset -c "$cpu" uv run --no-sync python-zig build bench \
      -Doptimize=ReleaseFast -Dcpu=baseline &&
    taskset -c "$cpu" uv run --no-sync python -m benchmarks.p618)
done
```

For the free-threaded check, repeat the sync and pytest commands in
the patched copy with `--python 3.15t` on the sync command.
