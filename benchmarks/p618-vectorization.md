# Choosing SIMD for P.618 rain attenuation

**Keep baseline wheels and use Zig arithmetic with scalar math functions
for the proposed SIMD loop.** The main workload is many independent paths
at one or a few annual exceedance percentages. We want at least 20% more
predictions per second on large batches without sacrificing small calls,
numerical accuracy or straightforward installation.

**Eight lanes are the leading choice for dense fixed-frequency batches.**
On baseline x86-64 they delivered 72% more API throughput than scalar
at one percentage and 69% more at four. Four lanes are a credible
alternative for shorter rows or tighter stack budgets. The two widths
were within 1% on the varying-frequency workloads. The production
width is still open. These measurements cover one x86-64 machine.

The [prototype](p618-simd.patch) is a benchmark patch. The installed
library still uses the [scalar loop](../src/zig/root.zig). That loop
already shares invariant calculations, including a broadcast frequency's
P.838 fit. The comparison measures the additional benefit of processing
several predictions together.

## CPU target and lane count

A lane holds one double. Zig's `@Vector(8, f64)` groups eight independent
values in the source code. The compiler can split a logical vector across
several instructions. It can also schedule independent operations while
waiting for earlier results. A width of eight therefore makes sense to
test even on machines with two or four doubles per register.

[Meson](../meson.build) passes `-Dcpu=baseline` to `zig build`. For direct
compiler commands such as `zig build-obj`, the option is `-mcpu baseline`.
The CPU target controls which instructions the compiler may emit. The
optimization mode (`ReleaseFast`) stays the same in both builds.

| Target in this comparison | Available SIMD | Doubles per register | Groups for eight doubles |
| --- | --- | ---: | ---: |
| x86-64 baseline | SSE2 | 2 | 4 |
| Native Intel Core i5-1240P | AVX2, FMA | 4 | 2 |

The local CPU lacks AVX-512. A target with AVX-512 could process eight
doubles in one instruction for some operations. Actual code generation
depends on the operation and the compiler. Zig 0.16's
`std.simd.suggestVectorLength(f64)` returned 2 for baseline x86-64 and
ARM64, and 4 for the local native target. This compile-time heuristic
provides a starting point. It cannot account for the cost of the entire
model, the number of full groups in a row, or stack use.

## Pure Zig comparison

All widths use the same arithmetic across paths, including the Gaussian
coefficient fits when frequency varies. Each lane calls the scalar Zig
builtins for `exp`, `log`, `log10`, `sin` and `cos`. The system math
library supplies these functions on this host. Broadcast terms remain
shared. A fixed path with varying percentages only needs SIMD for the
final extrapolation.

Both tables give median **microseconds per batch** on one pinned logical
CPU. Fixed and varying each have 100,000 paths at one percentage. Only
the frequency layout changes. The ×4 columns use four percentages over
the same paths, giving 400,000 predictions. Sweep uses 100,000 percentages
on one path. The last two timing columns cover 16 predictions each.

### Public API

| Build | Fixed | Varying | Fixed ×4 | Varying ×4 | Sweep | Scalar | Freq 16 | Grid 16 | Entry bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| baseline-scalar | 7,305.920 | 17,346.740 | 25,915.690 | 66,186.230 | 1,361.190 | 2.940 | 6.230 | 8.310 | 488 |
| baseline-2 | 5,630.550 | 13,955.400 | 20,185.260 | 53,383.070 | 1,229.730 | 2.860 | 5.670 | 8.210 | 840 |
| baseline-4 | 4,625.020 | 12,620.160 | 16,621.820 | 48,250.860 | 1,126.150 | 2.900 | 5.530 | 8.180 | 1120 |
| baseline-8 | 4,238.110 | 12,542.000 | 15,313.980 | 48,405.590 | 1,152.890 | 2.850 | 5.540 | 8.130 | 2368 |
| native-scalar | 7,493.980 | 17,204.850 | 26,666.310 | 65,646.860 | 1,359.150 | 2.850 | 6.070 | 8.070 | 488 |
| native-2 | 5,634.470 | 13,937.810 | 20,178.440 | 53,213.250 | 1,220.400 | 2.840 | 5.730 | 8.130 | 872 |
| native-4 | 4,734.870 | 12,681.650 | 17,115.900 | 48,157.130 | 1,166.560 | 2.900 | 5.660 | 8.170 | 1504 |
| native-8 | 4,293.260 | 12,461.740 | 15,516.010 | 48,420.880 | 1,142.200 | 2.830 | 5.490 | 8.100 | 2816 |

### Zig loop

| Build | Fixed | Varying | Fixed ×4 | Varying ×4 | Sweep | Scalar | Freq 16 | Grid 16 | Entry bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| baseline-scalar | 6,978.196 | 17,029.989 | 25,686.499 | 66,015.667 | 1,302.416 | 0.173 | 2.552 | 1.461 | 488 |
| baseline-2 | 5,324.077 | 13,570.580 | 19,852.237 | 52,927.292 | 1,158.188 | 0.173 | 2.078 | 1.530 | 840 |
| baseline-4 | 4,311.875 | 12,127.413 | 16,640.045 | 47,497.488 | 1,058.195 | 0.173 | 1.869 | 1.548 | 1120 |
| baseline-8 | 3,944.914 | 12,129.914 | 15,082.901 | 48,001.053 | 1,090.688 | 0.173 | 1.848 | 1.452 | 2368 |
| native-scalar | 7,228.590 | 16,836.700 | 26,415.389 | 65,071.844 | 1,287.964 | 0.171 | 2.499 | 1.434 | 488 |
| native-2 | 5,352.865 | 13,572.744 | 19,910.975 | 52,800.612 | 1,159.708 | 0.171 | 2.069 | 1.532 | 872 |
| native-4 | 4,458.495 | 12,253.883 | 16,767.995 | 47,882.938 | 1,119.959 | 0.172 | 1.880 | 1.551 | 1504 |
| native-8 | 3,980.761 | 12,096.899 | 15,304.524 | 48,509.567 | 1,078.458 | 0.171 | 1.844 | 1.486 | 2816 |

The API includes validation, broadcasting and output allocation. The
Zig loop uses preallocated buffers. For equal workloads, divide the
control time by the candidate time to get the throughput ratio.

- **Width.** Even two lanes cleared 20% on all four many-path layouts
  against the baseline scalar loop. Going from four to eight lanes
  added 9.1% at fixed frequency and 8.5% with four percentages. At
  varying frequency, the small differences were below run-to-run
  variation. One of the three baseline-8 runs took 15.00 ms for
  varying frequency, compared with 12.54 ms in each of the other two.
- **Sweeps and small calls.** Four lanes led the baseline sweep by
  2.4% over eight. Scalar Zig calls stayed at 0.173 µs across baseline
  builds. The 16-link grid took 1.548 µs in Zig at four lanes versus
  1.461 µs for scalar. The API medians showed no corresponding slowdown.
- **CPU target.** At eight lanes, native took 4.29 ms versus 4.24 ms
  at fixed frequency and 12.46 ms versus 12.54 ms at varying frequency.
  For all four many-path layouts at this width the API times changed
  by less than 1.4%. Wider instructions alone gave little benefit here.

### Limits and memory

The prototype handles contiguous or broadcast path inputs with one shared
percentage in the recommendation range. It also handles contiguous
percentage sweeps. Odd tails, irregular strides and unsupported groups
use scalar code. One dry or masked lane, elevation below 5° or at zenith,
or absolute tilt of at least 180° sends the rest of a path row through
the scalar loop. The same applies to a sweep group containing exactly
0.01%. The grid starts at 1° and mostly measures fallback overhead.
Longer vectors can leave more work for this fallback.

Median peak traced bytes matched across all builds for each of the 29
layouts. For 100,000 fixed-frequency paths this was 800,608 bytes,
including 800,000 output bytes. Native stack space is separate. Entry
bytes show the stack reservation in the extension’s P.618 entry point,
excluding alignment, saved registers and callees. The baseline 8-lane
loop reserves 2,368 bytes compared with 1,120 at four lanes and 488
for scalar. See the [memory methodology](p618.md#memory-per-call).

## Should we vectorize transcendental functions too?

Varying frequency costs 20 exponentials per P.838 coefficient fit.
With fixed frequency we pay that cost once per inner loop, so the
potential benefit of a faster exponential depends on the layout.
Zig accepts vector math builtins, but the compiler can lower them to
scalar calls. An explicit vector math backend changes both the algorithms
and the cost of calling them.

The following earlier local trials used eight logical lanes. Values are
API throughput relative to the scalar control **within each trial**.
They indicate scale across separate sessions. The direct Highway
comparison below controls for that distinction.

| Math implementation | Fixed | Varying | Deployment cost |
| --- | ---: | ---: | --- |
| Zig scalar builtins | 1.71× | 1.39× | Existing toolchain and system math |
| [Highway 1.4.0](https://github.com/google/highway/tree/1.4.0) | 1.56× | 1.25× | C++ wrapper and headers |
| [xsimd 14.3.0](https://github.com/xtensor-stack/xsimd/tree/14.3.0) | 1.35× | 1.12× | C++ wrapper and headers |
| [EVE](https://github.com/jfalcou/eve/tree/132a8d2f826857452470a168217c45f97d38101c) | 1.24× | 0.98× | C++20 wrapper and headers |
| glibc libmvec, baseline | 2.24× | 2.32× | glibc-specific vector ABI |
| glibc libmvec, native | 3.26× | 4.31× | Local CPU features and glibc-specific vector ABI |

The final row also uses the baseline scalar control. The native libmvec
trial changed **two variables**. Zig could emit wider instructions, and
we switched from four two-double calls per group to two four-double calls.
glibc can also dispatch internally. The difference cannot be attributed
to the compiler flag alone. The pure Zig tables isolate that flag.

In a direct baseline comparison, Zig took 4.26 ms at fixed frequency
and 12.50 ms at varying frequency. Highway took 4.66 ms and 13.90 ms.
This includes the cost of crossing the wrapper boundary. The three C++
prototypes linked statically without adding a dynamic dependency on
Linux. They still require a C++ toolchain, dependency maintenance,
platform-specific ABI checks and validation of function ranges and
floating-point exceptions. We only ran them on Linux x86-64.

Apple Accelerate would require another platform-specific implementation.
[SLEEF](https://github.com/shibatch/sleef) would add a separate native
build. We did not benchmark either. Reconsider a math library if it can
demonstrate a substantial gain over the pure Zig loop on supported
platforms while retaining the same error handling and wheel portability.

## Why ship baseline wheels?

Users should get the improvement from an ordinary wheel installation.
`-Dcpu=native` targets the build machine. An instruction the build host
supports may fail on another machine accepted by the same platform tag.
The Zig target is fixed at build time. It does not detect the install
machine or switch implementations at import time.

Two distribution options could support newer instructions later.

- **Runtime dispatch** can ship baseline and specialized loops together in one
  conventional wheel.
  [NumPy uses this approach](https://numpy.org/doc/stable/reference/simd/build-options.html).
  We would have to maintain multiple builds of the loop, select one safely at runtime
  and test the fallback as well as every specialization.
- **Wheel variants** let installers choose between separately built artifacts. As of
  December 2026, the [format in PEP 825](https://peps.python.org/pep-0825/) is
  provisional. The [overview](https://peps.python.org/pep-0817/) and
  [provider mechanism](https://peps.python.org/pep-0850/) are drafts. This would shift
  selection to packaging while multiplying the wheels we build and test. Keep a baseline
  artifact for ordinary installers.

Neither route is needed to use eight logical lanes. Revisit specialization
if same-width results on representative CPUs justify supporting extra
binaries. Keep native builds local.

## Reproducing the lane comparison

Measurements used Linux x86-64, Intel Core i5-1240P, CPU 3, Zig 0.16.0,
CPython 3.15.2 with the GIL and NumPy 2.5.5. Each result is the median
of three runs of the standard five-round [API](p618.py) and [Zig](p618.zig)
benchmarks. The second pass reversed the order. The third pass tested
4 lanes, scalar, 8 and 2 in that order, baseline first at each width.
All 29 layouts ran in each configuration. Timing noise is most important
for small differences.

All eight configurations passed the Zig tests and the Python suite
(127 passed, one skip). Both benchmark programs matched their scalar
samples exactly. A separate check of 1,202,308 outputs per build against
the baseline scalar build also matched exactly. It included random paths,
odd lengths, dry and masked lanes and fixed-path sweeps. These results
apply to this machine and math library. The acceptance tolerance remains
a relative error of 1e-12.

From this report's revision on Linux, build in isolated copies. Choose
an available logical CPU. The temporary Meson edit ensures the Python
extension and standalone benchmark use the same CPU target. Keep the
native artifacts in the temporary directory.

```bash
out=$(mktemp -d)
cpu=3
for width in scalar 2 4 8; do
  for target in baseline native; do
    dir="$out/$target-$width"
    mkdir "$dir"
    git archive HEAD | tar -x -C "$dir"
    (
      cd "$dir" || exit 1
      if [ "$width" != scalar ]; then
        git apply benchmarks/p618-simd.patch
        sed -i "s/pub const lanes = 8;/pub const lanes = $width;/" src/zig/p618.zig
      fi
      sed -i "s/-Dcpu=baseline/-Dcpu=$target/" meson.build
      uv sync --locked --no-editable --python 3.15
      uv run --no-sync pytest
      uv run --no-sync python-zig build test -Dcpu="$target" -Doptimize=ReleaseFast
    )
  done
done

measure() (
  cd "$out/$1-$2" || exit 1
  taskset -c "$cpu" uv run --no-sync python-zig build bench \
    -Doptimize=ReleaseFast -Dcpu="$1"
  taskset -c "$cpu" uv run --no-sync python -m benchmarks.p618
)
for w in scalar 2 4 8; do measure baseline "$w"; measure native "$w"; done
for w in 8 4 2 scalar; do measure native "$w"; measure baseline "$w"; done
for w in 4 scalar 8 2; do measure baseline "$w"; measure native "$w"; done
```
