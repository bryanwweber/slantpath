# Choosing SIMD for P.618 rain attenuation

**Slantpath uses four lanes for eligible P.618 batches**, with Zig's
built-in math functions and the `baseline` CPU target for wheels.
The main workload is many independent paths at one or a few annual
exceedance percentages. The goal was at least 20% more predictions per
second on large batches while preserving accuracy and easy installation.

Four lanes cleared that goal across all four many-path workloads on
`codex-aurora`, the Linux x86-64 development machine used for this
investigation. Four and eight lanes were within 1% at varying frequency.
Eight lanes gained another 9% at fixed frequency, but four led the
probability sweep, used less than half the stack space and could process
shorter rows. We chose one fixed width to keep the build simple.

The tables report the [prototype measurements](#reproducing-the-lane-comparison).
The [integrated loop](../src/zig/root.zig) shares the P.838 coefficient
tables and P.618 correction equations between scalar and SIMD code.
Throughout this report **scalar control** means the pre-SIMD loop with
broadcast reuse. **`baseline`** refers only to Zig's CPU target. Each
table row names the target followed by the scalar control or lane count.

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

The CPU on `codex-aurora` lacks AVX-512. A target with AVX-512 could process eight
doubles in one instruction for some operations. Actual code generation
depends on the operation and the compiler. Zig 0.16's
`std.simd.suggestVectorLength(f64)` returned 2 for baseline x86-64 and
ARM64, and 4 for `native` on `codex-aurora`. This compile-time heuristic
provides a starting point. It cannot account for the cost of the entire
model, the number of full groups in a row, or stack use.

## Pure Zig comparison

All widths use the same arithmetic across paths, including the Gaussian
coefficient fits when frequency varies. Each lane calls the scalar Zig
builtins for `exp`, `log`, `log10`, `sin` and `cos`. The system math
library on `codex-aurora` supplies these functions. Broadcast terms remain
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
  against the scalar control at `-Dcpu=baseline`. Going from four to eight lanes
  added 9.1% at fixed frequency and 8.5% with four percentages. At
  varying frequency, the small differences were below run-to-run
  variation. One of the three baseline-8 runs took 15.00 ms for
  varying frequency, compared with 12.54 ms in each of the other two.
- **Sweeps and small calls.** At `-Dcpu=baseline`, four lanes led the
  sweep by 2.4% over eight. Scalar Zig calls stayed at 0.173 µs across baseline
  builds. The 16-link grid took 1.548 µs in Zig at four lanes versus
  1.461 µs for scalar. The API medians showed no corresponding slowdown.
- **CPU target.** With four lanes the API took 4.63 ms at fixed frequency
  and 12.62 ms at varying frequency with `-Dcpu=baseline`. The same calls
  took 4.73 ms and 12.68 ms with `-Dcpu=native`. At eight lanes, the
  target change affected all four many-path API timings by less than
  1.4%. Wider instructions alone gave little benefit here.

### Limits and memory

The [four-lane implementation](../src/zig/p618.zig) handles contiguous or broadcast path
inputs with one shared percentage in the recommendation range. It also handles
contiguous percentage sweeps. Incomplete groups, irregular strides and unsupported
groups use scalar code. One dry or masked lane, elevation below 5° or at zenith, or
absolute tilt of at least 180° sends the rest of a path row through the scalar loop. The
same applies to a sweep group containing exactly 0.01%. The grid starts at 1° and mostly
measures fallback overhead. Longer vectors can leave more work for this fallback.

Median peak traced bytes matched across all builds for each of the 29
layouts. For 100,000 fixed-frequency paths this was 800,608 bytes,
including 800,000 output bytes. Native stack space is separate. Entry
bytes show the stack reservation in the extension’s P.618 entry point,
excluding alignment, saved registers and callees. At `-Dcpu=baseline` the eight-lane
prototype reserved 2,368 bytes compared with 1,120 at four lanes and 488
for scalar. See the [memory methodology](p618.md#memory-per-call).

## Should we vectorize transcendental functions too?

Keep the built-in functions. The portable vector math libraries we
tried showed too little benefit to justify the extra build complexity.
The trials were exploratory and do not establish a speed ranking.
The P.838 coefficient fit uses 20 exponentials per frequency. Reusing
one fit across a row already removes most of that work at fixed frequency.

- The [Highway](https://github.com/google/highway),
  [xsimd](https://github.com/xtensor-stack/xsimd) and
  [EVE](https://github.com/jfalcou/eve) trials required C++ wrappers.
  Shipping one would add a toolchain dependency and require validation
  of the calling convention, accuracy and floating-point exceptions on
  each platform.
- glibc's `libmvec` looked promising on Linux. The library can select
  implementations at runtime, and the native trial also changed its
  vector calling convention. We cannot attribute that gain to Zig's CPU
  flag alone. Supporting other systems would require another backend,
  such as Accelerate on Apple platforms, and a fallback.
- [SLEEF](https://github.com/shibatch/sleef) would add a native build.
  We did not test SLEEF or Accelerate. Revisit external math only if a
  portable option offers a repeatable gain over the integrated Zig loop.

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

Measurements on `codex-aurora` used Linux x86-64, Intel Core i5-1240P,
logical CPU 3, Zig 0.16.0,
CPython 3.15.2 with the GIL and NumPy 2.5.5. Each result is the median
of three runs of the standard five-round [API](p618.py) and [Zig](p618.zig)
benchmarks. The second pass reversed the order. The third pass tested
4 lanes, scalar, 8 and 2 in that order, baseline first at each width.
All 29 layouts ran in each configuration. Timing noise is most important
for small differences.

All eight configurations passed the Zig tests and the Python suite (127 passed, one
skip). Both benchmark programs matched their scalar samples exactly. A separate check of
1,202,308 outputs per build against the scalar control built with `-Dcpu=baseline` also
matched exactly. It included random paths, odd lengths, dry and masked lanes and
fixed-path sweeps. These results apply to this machine and math library. The acceptance
tolerance remains a relative error of 1e-12.

To reproduce these historical measurements, use the
[experiment revision](https://github.com/bryanwweber/slantpath/commit/154bc62624e184cbf76ee398ddeb3eb15c7cf06b895a5fd6b80da26736bae3ef)
that contains both the scalar control and the experimental patch.
The current tree already includes SIMD. Use the
[README commands](../README.md#python-development) for current timings.
For the original comparison, run the following from a Linux checkout
containing the experiment commit (available via PR #14). Choose
an available logical CPU. The temporary Meson edit ensures the Python
extension and standalone benchmark use the same CPU target. Keep the
native artifacts in the temporary directory.

```bash
set -euo pipefail
revision=154bc62624e184cbf76ee398ddeb3eb15c7cf06b895a5fd6b80da26736bae3ef
out=$(mktemp -d)
cpu=3
for width in scalar 2 4 8; do
  for target in baseline native; do
    dir="$out/$target-$width"
    mkdir "$dir"
    git archive "$revision" | tar -x -C "$dir"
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
