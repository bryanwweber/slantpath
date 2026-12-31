const std = @import("std");
const p618 = @import("p618.zig");
const Coefficients = @import("p838.zig").Coefficients;

// NumPy supplies signed byte strides. The offset from the first element
// can be negative, and a view need not be aligned to a double boundary.
fn element(base: [*]u8, stride: isize, i: usize) *align(1) f64 {
    const offset = stride * @as(isize, @intCast(i));
    return @ptrFromInt(@intFromPtr(base) +% @as(usize, @bitCast(offset)));
}

export fn slantpath_p838(args: [*]const [*]u8, count: isize, strides: [*]const isize) void {
    if (count <= 0) return;
    // A frequency broadcast over rain rates or angles needs just one fit.
    const fixed = if (strides[0] == 0) Coefficients.init(element(args[0], 0, 0).*) else null;
    if (fixed != null and strides[2] == 0 and strides[3] == 0) {
        const law = fixed.?.powerLaw(element(args[2], 0, 0).*, element(args[3], 0, 0).*);
        for (0..@intCast(count)) |i| {
            element(args[4], strides[4], i).* = law.at(element(args[1], strides[1], i).*);
        }
        return;
    }
    for (0..@intCast(count)) |i| {
        const coeff = if (strides[0] == 0) fixed else Coefficients.init(element(args[0], strides[0], i).*);
        element(args[4], strides[4], i).* = if (coeff) |c| c.powerLaw(
            element(args[2], strides[2], i).*,
            element(args[3], strides[3], i).*,
        ).at(element(args[1], strides[1], i).*) else std.math.nan(f64);
    }
}

fn pathAt(args: [*]const [*]u8, strides: [*]const isize, i: usize) p618.Path {
    return .{
        .frequency = element(args[0], strides[0], i).*,
        .elevation = element(args[1], strides[1], i).*,
        .polarization = element(args[2], strides[2], i).*,
        .latitude = element(args[3], strides[3], i).*,
        .station_height = element(args[4], strides[4], i).*,
        .rain_height = element(args[5], strides[5], i).*,
        .rainfall_rate_001 = element(args[6], strides[6], i).*,
    };
}

export fn slantpath_p618(args: [*]const [*]u8, count: isize, strides: [*]const isize) void {
    if (count <= 0) return;
    const n: usize = @intCast(count);
    var shared: p618.SharedTerms = .{
        .fixed_frequency = n > 1 and strides[0] == 0,
        .fixed_elevation = n > 1 and strides[1] == 0,
        .fixed_polarization = n > 1 and strides[2] == 0,
        .fixed_percentage = n > 1 and strides[7] == 0,
    };
    var first: usize = 0;
    // Only the exceedance percentage may vary within this inner loop.
    if (n > 1 and std.mem.allEqual(isize, strides[0..7], 0)) {
        // A fully masked sweep must skip even the path calculations.
        while (first < n and !p618.validPercentage(element(args[7], strides[7], first).*)) : (first += 1) {
            element(args[8], strides[8], first).* = std.math.nan(f64);
        }
        if (first == n) return;
        const fixed = pathAt(args, strides, first).prepare(&shared);
        // Keep zero loss on the scalar shortcut so the optimizer cannot hoist
        // log(0) above the loop and signal a NumPy floating-point error.
        if (fixed != null and fixed.?.base.attenuation_001 != 0) {
            if (strides[7] == 8 and strides[8] == 8 and n - first >= p618.lanes) {
                const log_a = @log(fixed.?.base.attenuation_001);
                while (n - first >= p618.lanes) : (first += p618.lanes) {
                    var percentages: p618.Batch = undefined;
                    inline for (0..p618.lanes) |i| percentages[i] = element(args[7], 8, first + i).*;
                    const batch = p618.sweepBatch(fixed.?, log_a, percentages) orelse break;
                    inline for (0..p618.lanes) |i| element(args[8], 8, first + i).* = batch[i];
                }
            }
            for (first..n) |i| {
                const result = fixed.?.predict(element(args[7], strides[7], i).*, &shared);
                element(args[8], strides[8], i).* = if (result) |r| r.attenuation else std.math.nan(f64);
            }
            return;
        }
    }
    // Each batch reads contiguous or broadcast inputs. At the first
    // unsupported group, finish the row (including any tail) below.
    if (n - first >= p618.lanes and shared.fixed_percentage and strides[8] == 8) batches: {
        for (strides[0..7]) |stride| {
            if (stride != 0 and stride != 8) break :batches;
        }
        const p = element(args[7], 0, 0).*;
        // Extrapolation stays scalar. In particular, a subnormal p can
        // signal underflow if the compiler hoists percentage math on dry rows.
        if (!(p >= 0.001 and p <= 5)) break :batches;
        while (n - first >= p618.lanes) : (first += p618.lanes) {
            var paths: [p618.lanes]p618.Path = undefined;
            inline for (0..p618.lanes) |i| paths[i] = pathAt(args, strides, first + i);
            const batch = p618.pathBatch(paths, p, &shared) orelse break;
            inline for (0..p618.lanes) |i| element(args[8], 8, first + i).* = batch[i];
        }
    }
    for (first..n) |i| {
        const path = pathAt(args, strides, i);
        const result = path.predictWith(element(args[7], strides[7], i).*, &shared);
        element(args[8], strides[8], i).* = if (result) |r| r.attenuation else std.math.nan(f64);
    }
}

test {
    _ = @import("p838.zig");
    _ = @import("p618.zig");
}
