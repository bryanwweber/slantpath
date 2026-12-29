const std = @import("std");
const Path = @import("p618.zig").Path;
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

fn pathAt(args: [*]const [*]u8, strides: [*]const isize, i: usize) Path {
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
    // Only the exceedance percentage may vary within this inner loop.
    const fixed = if (count > 1 and std.mem.allEqual(isize, strides[0..7], 0))
        pathAt(args, strides, 0).prepare()
    else
        null;
    // Keep zero loss on the scalar shortcut so the optimizer cannot hoist
    // log(0) above the percentage loop and signal a NumPy floating-point error.
    if (fixed != null and fixed.?.base.attenuation_001 != 0) {
        for (0..@intCast(count)) |i| {
            const result = fixed.?.predict(element(args[7], strides[7], i).*);
            element(args[8], strides[8], i).* = if (result) |r| r.attenuation else std.math.nan(f64);
        }
        return;
    }
    for (0..@intCast(count)) |i| {
        const path = pathAt(args, strides, i);
        const result = path.predict(element(args[7], strides[7], i).*);
        element(args[8], strides[8], i).* = if (result) |r| r.attenuation else std.math.nan(f64);
    }
}

test {
    _ = @import("p838.zig");
    _ = @import("p618.zig");
}
