const std = @import("std");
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

test {
    _ = @import("p838.zig");
    _ = @import("p618.zig");
}
