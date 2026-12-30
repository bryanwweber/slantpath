# P.618 auto-vectorization on Linux x86-64

Zig 0.16.0 compiled the P.618 loop at `cdbc0ee` to process **one prediction
per iteration** with the project's `ReleaseFast` and baseline CPU settings.
This applies to both the fixed-path probability sweep and the general
strided loop. Use this build as the control for the explicit SIMD experiment.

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

## Local performance baseline

Use the [standard timing and memory commands](../README.md#python-development)
to rerun the control alongside any candidate. The measurements here used
one pinned logical CPU on an Intel Core i5-1240P with Linux x86-64, Zig
0.16.0, CPython 3.15.2 with the GIL and NumPy 2.5.5. The uninstrumented
release build ran three times. Each entry is the median of the three
five-round medians. Times cover a whole batch in microseconds. Peak
bytes include the API output and exclude preallocated inputs.

| Layout | Predictions | API µs | Zig µs | Peak bytes |
| --- | ---: | ---: | ---: | ---: |
| Scalar | 1 | 2.89 | 0.173 | 1,240 |
| Frequency | 16 | 6.21 | 2.512 | 1,256 |
| Probability | 16 | 4.04 | 0.375 | 1,256 |
| Site grid | 16 | 8.11 | 1.432 | 3,816 |
| Frequency | 100,000 | 15,643.48 | 15,522.212 | 801,128 |
| Low angle | 100,000 | 15,772.13 | 15,639.057 | 801,128 |
| Rainfall | 100,000 | 5,272.04 | 5,139.695 | 801,128 |
| Probability | 100,000 | 1,358.22 | 1,289.004 | 801,128 |
| Strided | 100,000 | 1,402.88 | 1,289.164 | 801,128 |
| Site grid | 100,000 | 6,295.70 | 6,184.836 | 1,059,616 |
| `varying` | 100,000 | 17,452.28 | 17,010.168 | 800,504 |
| `fixed_freq` | 100,000 | 7,255.09 | 7,012.108 | 800,608 |
| `fixed_tilt` | 100,000 | 6,449.53 | 6,192.985 | 800,712 |
| `fixed_angles` | 100,000 | 5,379.95 | 5,156.717 | 800,816 |
| `varying_4` | 400,000 | 65,933.49 | 65,768.979 | 3,203,272 |
| `fixed_freq_4` | 400,000 | 25,930.28 | 25,640.623 | 3,203,376 |

All 29 layouts matched their scalar samples exactly in both programs.
The installed P.618 entry point reserved 488 stack bytes, measured as
in the [memory comparison](p618.md#memory-per-call).

For the first explicit SIMD experiment, compare `fixed_freq` and
`varying` on the same machine. These cases differ only in frequency
input, so they expose how coefficient reuse changes the work per link.
Include the probability sweep to test Step 10 on its own prepared path.
Check small batches and non-multiple lengths before considering adoption.
