//! Time the same compiled loop that the Python extension calls.
//! Match the workloads and repetition counts in p618.py.
const std = @import("std");

fn now() i64 {
    var ts: std.c.timespec = undefined;
    if (std.c.clock_gettime(.MONOTONIC, &ts) != 0) std.c.abort();
    return ts.sec * std.time.ns_per_s + ts.nsec;
}

extern fn slantpath_p618(args: [*]const [*]u8, count: isize, strides: [*]const isize) void;

const Layout = enum {
    scalar,
    frequency,
    low_angle,
    rainfall,
    probability,
    strided,
    grid,

    varying,
    fixed_freq,
    fixed_tilt,
    fixed_angles,
    varying_4,
    fixed_freq_4,

    // Input indices that vary along a row, in model argument order.
    fn columns(layout: Layout) []const usize {
        return switch (layout) {
            .scalar => &.{},
            .frequency, .low_angle => &.{0},
            .rainfall => &.{6},
            .grid => &.{1},
            .probability, .strided => &.{7},
            .varying, .varying_4 => &.{ 0, 1, 2, 3, 4, 5, 6 },
            .fixed_freq, .fixed_freq_4 => &.{ 1, 2, 3, 4, 5, 6 },
            .fixed_tilt => &.{ 1, 3, 4, 5, 6 },
            .fixed_angles => &.{ 3, 4, 5, 6 },
        };
    }

    fn value(layout: Layout, input: usize, t: f64) f64 {
        return switch (layout) {
            .frequency, .low_angle => 1 + 54 * t,
            .grid => 1 + 89 * t,
            .probability, .strided => 0.001 * @exp(t * @log(5000.0)),
            .scalar => unreachable,
            else => switch (input) {
                0 => 5 + 45 * t,
                1 => 5 + 80 * t,
                2 => 90 * t,
                3 => -60 + 120 * t,
                4 => 2 * t,
                5 => 4 + t,
                6 => 10 + 90 * t,
                else => unreachable,
            },
        };
    }
};

const percentages = [_]f64{ 0.001, 0.01, 0.1, 1.0 };

const Row = struct {
    inputs: [8]f64 = .{ 20, 35, 45, -25, 0.5, 5, 30, 0.1 },
    args: [9][*]u8 = undefined,
};

fn fraction(i: usize, n: usize) f64 {
    return @as(f64, @floatFromInt(i)) / @as(f64, @floatFromInt(n - 1));
}

fn predict(rows: []const Row, cols: isize, strides: *const [9]isize) void {
    for (rows) |*row| slantpath_p618(&row.args, cols, strides);
}

// Reconstruct individual links without relying on the batch strides.
fn checkSamples(layout: Layout, rows: []const Row, cols: usize, output: []const f64) !f64 {
    const samples = @min(output.len, 17);
    var max_error: f64 = 0;
    for (0..samples) |i| {
        const pos = if (samples == 1) 0 else i * (output.len - 1) / (samples - 1);
        var link = rows[pos / cols].inputs;
        for (layout.columns()) |input| {
            link[input] = layout.value(input, fraction(pos % cols, cols));
        }
        var expected: f64 = undefined;
        var args: [9][*]u8 = undefined;
        for (&link, 0..) |*value, j| args[j] = @ptrCast(value);
        args[8] = @ptrCast(&expected);
        slantpath_p618(&args, 1, &([_]isize{0} ** 9));
        if (!std.math.approxEqRel(f64, expected, output[pos], 1e-12)) return error.MismatchedLoss;
        max_error = @max(max_error, @abs(output[pos] - expected) / expected);
    }
    return max_error;
}

fn measure(layout: Layout, nrows: usize, cols: usize) !void {
    const allocator = std.heap.c_allocator;
    const size = nrows * cols;
    const rows = try allocator.alloc(Row, nrows);
    defer allocator.free(rows);
    const output = try allocator.alloc(f64, size);
    defer allocator.free(output);
    const span = if (layout == .strided) cols * 2 else cols;
    const data = try allocator.alloc(f64, layout.columns().len * span);
    defer allocator.free(data);

    // Each varying input has its own contiguous buffer shared by all rows.
    var strides = [_]isize{0} ** 9;
    strides[8] = @sizeOf(f64);
    for (layout.columns(), 0..) |input, j| {
        strides[input] = if (layout == .strided) -16 else 8;
        for (0..cols) |i| {
            const index = if (layout == .strided) span - 1 - 2 * i else i;
            data[j * span + index] = layout.value(input, fraction(i, cols));
        }
    }
    for (rows, 0..) |*row, i| {
        row.* = .{};
        for (&row.inputs, 0..) |*value, j| row.args[j] = @ptrCast(value);
        row.args[8] = @ptrCast(&output[i * cols]);
        if (layout == .low_angle) {
            row.inputs[1] = 3;
        } else if (layout == .grid) {
            const t = fraction(i, nrows);
            row.inputs[3] = -60 + 120 * t;
            row.inputs[4] = 2 * t;
            row.inputs[6] = 10 + 90 * t;
        } else if (layout == .varying_4 or layout == .fixed_freq_4) {
            row.inputs[7] = percentages[i];
        }
        for (layout.columns(), 0..) |input, j| {
            const start = if (layout == .strided) span - 1 else 0;
            row.args[input] = @ptrCast(&data[j * span + start]);
        }
    }

    const count: isize = @intCast(cols);
    predict(rows, count, &strides);
    for (output) |value| {
        if (!std.math.isFinite(value) or value <= 0) return error.InvalidLoss;
    }
    const max_error = try checkSamples(layout, rows, cols, output);
    const calls = std.math.clamp(100_000 / size, 1, 1000);
    var rounds: [5]i64 = undefined;
    for (&rounds) |*elapsed| {
        const start = now();
        for (0..calls) |_| predict(rows, count, &strides);
        elapsed.* = now() - start;
    }
    std.mem.sort(i64, &rounds, {}, std.sort.asc(i64));
    const us = @as(f64, @floatFromInt(rounds[2])) / @as(f64, @floatFromInt(calls)) / 1000;
    const throughput = @as(f64, @floatFromInt(size)) / us;
    _ = std.c.printf("%-12s %8zu %6zu %10.3f %10.3f %15.2e\n", @tagName(layout).ptr, size, calls, us, throughput, max_error);
}

fn run() !void {
    _ = std.c.printf("layout          links  calls    us/call   Mlinks/s   max rel error\n");
    try measure(.scalar, 1, 1);
    for ([_][2]usize{ .{ 4, 4 }, .{ 8, 8 }, .{ 16, 16 }, .{ 100, 1000 }, .{ 1000, 1000 } }) |shape| {
        for ([_]Layout{ .frequency, .probability, .strided }) |layout| {
            try measure(layout, 1, shape[0] * shape[1]);
        }
        try measure(.grid, shape[0], shape[1]);
    }
    for ([_]Layout{ .low_angle, .rainfall, .varying, .fixed_freq, .fixed_tilt, .fixed_angles }) |layout| {
        try measure(layout, 1, 100_000);
    }
    for ([_]Layout{ .varying_4, .fixed_freq_4 }) |layout| {
        try measure(layout, percentages.len, 100_000);
    }
}

// Use the C entry point to avoid pulling Zig runtime math into this binary.
pub export fn main() c_int {
    run() catch |err| {
        _ = std.c.printf("P.618 benchmark failed: %s\n", @errorName(err).ptr);
        return 1;
    };
    return 0;
}
