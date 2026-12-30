//! ITU-R P.618-14 §2.2.1.1, fixed-path annual rain attenuation.
const std = @import("std");
const math = std.math;
const Coefficients = @import("p838.zig").Coefficients;

pub const Path = struct {
    frequency: f64, // GHz
    elevation: f64, // degrees above the horizon
    polarization: f64, // tilt in degrees from horizontal
    latitude: f64, // degrees north
    station_height: f64, // km above mean sea level
    rain_height: f64, // km above mean sea level (Step 1)
    rainfall_rate_001: f64, // one-minute rate exceeded for 0.01% of a year, mm/h

    /// Annual exceedance in percent. Callers enforce the recommendation
    /// limits. Reject invalid inputs before either zero-loss shortcut.
    pub fn predict(self: Path, p: f64) ?Prediction {
        var shared: SharedTerms = .{};
        return self.predictWith(p, &shared);
    }

    pub fn predictWith(self: Path, p: f64, shared: *SharedTerms) ?Prediction {
        if (!validPercentage(p)) return null;
        const prepared = self.prepare(shared) orelse return null;
        return prepared.predict(p, shared);
    }

    /// Steps 1–9 and the terms of Step 10 shared by all percentages.
    // Inline so the native loop can discard workbook-only fields.
    pub inline fn prepare(self: Path, shared: *SharedTerms) ?PreparedPath {
        const f = self.frequency;
        if (!math.isFinite(f) or f <= 0) return null;
        if (!(self.elevation >= 0 and self.elevation <= 90 and @abs(self.latitude) <= 90) or
            !math.isFinite(self.polarization) or !math.isFinite(self.station_height) or
            !math.isFinite(self.rain_height) or !math.isFinite(self.rainfall_rate_001) or
            self.rainfall_rate_001 < 0) return null;

        // Steps 2–4. Use an effective Earth radius of 8500 km below 5°.
        const height = self.rain_height - self.station_height;
        if (height <= 0 or self.rainfall_rate_001 == 0) return .{};
        const angle = shared.elevation(self.elevation);
        const sin = angle.sin;
        const slant = if (self.elevation >= 5)
            height / sin
        else
            2 * height / (@sqrt(sin * sin + 2 * height / 8500) + sin);
        const horizontal = if (self.elevation == 90) 0 else slant * angle.cos;

        // Steps 5–6.
        const tilt = shared.polarization(self.polarization);
        const law = shared.coefficients(f).powerLawFromCosines(angle.cos, tilt);
        const gamma = law.at(self.rainfall_rate_001);
        const reduction = 1 / (1 + 0.78 * @sqrt(horizontal * gamma / f) -
            0.38 * (1 - @exp(-2 * horizontal)));

        // Step 7. Comparing zeta with theta selects the shorter of the two
        // lengths. Cancel cos(theta) to avoid division by zero at zenith.
        const reduced = slant * reduction;
        const length = if (sin == 0) reduced else @min(reduced, height / sin);
        const chi = @max(0, 36 - @abs(self.latitude));
        const vertical = 1 / (1 + @sqrt(sin) * (31 * (1 - @exp(-self.elevation / (1 + chi))) *
            @sqrt(length * gamma) / (f * f) - 0.45));

        const effective = length * vertical;
        const a001 = gamma * effective;
        const beta = if (chi == 0) 0 else if (self.elevation >= 25)
            0.005 * chi
        else
            0.005 * chi + 1.8 - 4.25 * sin;
        return .{
            .base = .{
                .slant = slant,
                .horizontal = horizontal,
                .specific = gamma,
                .reduction = reduction,
                .vertical = vertical,
                .effective = effective,
                .attenuation_001 = a001,
            },
            .sin = sin,
            .beta_below_one = beta,
        };
    }
};

/// Reuse only zero-stride inputs within one NumPy inner loop. Compute
/// terms lazily so dry and masked paths skip the fit and logarithms.
pub const SharedTerms = struct {
    fixed_frequency: bool = false,
    fixed_elevation: bool = false,
    fixed_polarization: bool = false,
    fixed_percentage: bool = false,
    fit: ?Coefficients = null,
    angle: ?Elevation = null,
    cos_2tau: ?f64 = null,
    terms: ?Terms = null,

    const Elevation = struct { sin: f64, cos: f64 };

    const Terms = struct { exponent: f64, log_ratio: f64 };

    fn coefficients(self: *SharedTerms, f: f64) Coefficients {
        if (self.fit) |fit| return fit;
        const fit = Coefficients.init(f).?;
        if (self.fixed_frequency) self.fit = fit;
        return fit;
    }

    fn elevation(self: *SharedTerms, degrees: f64) Elevation {
        if (self.angle) |angle| return angle;
        const theta = math.degreesToRadians(degrees);
        const angle: Elevation = .{ .sin = @sin(theta), .cos = @cos(theta) };
        if (self.fixed_elevation) self.angle = angle;
        return angle;
    }

    fn polarization(self: *SharedTerms, degrees: f64) f64 {
        if (self.cos_2tau) |factor| return factor;
        const factor = Coefficients.polarizationFactor(degrees);
        if (self.fixed_polarization) self.cos_2tau = factor;
        return factor;
    }

    fn percentage(self: *SharedTerms, p: f64) Terms {
        if (self.terms) |terms| return terms;
        const terms: Terms = .{ .exponent = 0.655 + 0.033 * @log(p), .log_ratio = @log(p / 0.01) };
        if (self.fixed_percentage) self.terms = terms;
        return terms;
    }
};

pub fn validPercentage(p: f64) bool {
    return p > 0 and p <= 100;
}

pub const PreparedPath = struct {
    base: Prediction = .{},
    sin: f64 = 0,
    beta_below_one: f64 = 0,

    /// Step 10. Validate each percentage even for a dry path.
    pub fn predict(self: PreparedPath, p: f64, shared: *SharedTerms) ?Prediction {
        if (!validPercentage(p)) return null;
        var result = self.base;
        const a001 = result.attenuation_001;
        result.beta = if (p >= 1) 0 else self.beta_below_one;
        result.attenuation = if (p == 0.01 or a001 == 0) a001 else blk: {
            const terms = shared.percentage(p);
            const exponent = terms.exponent - 0.045 * @log(a001) - result.beta * (1 - p) * self.sin;
            break :blk a001 * @exp(-exponent * terms.log_ratio);
        };
        return result;
    }
};

/// Workbook intermediates and final loss. Skipped steps are zero on dry
/// paths and when the station is at or above the rain height.
pub const Prediction = struct {
    slant: f64 = 0, // km
    horizontal: f64 = 0, // km
    specific: f64 = 0, // dB/km
    reduction: f64 = 0,
    vertical: f64 = 0,
    effective: f64 = 0, // km
    attenuation_001: f64 = 0, // dB
    beta: f64 = 0,
    attenuation: f64 = 0, // dB
};

const example: Path = .{
    .frequency = 20,
    .elevation = 25,
    .polarization = 45,
    .latitude = -16,
    .station_height = 1,
    .rain_height = 5,
    .rainfall_rate_001 = 30,
};

test "horizon, curvature below 5 degrees, flat geometry at 5 degrees and zenith" {
    var path = example;
    for ([_]f64{ 0, 4.999, 5, 90 }, [_]f64{ 260.76809620810593, 44.563412387778065, 45.894852982679424, 4 }) |angle, expected| {
        path.elevation = angle;
        const result = path.predict(0.01).?;
        try std.testing.expectApproxEqRel(expected, result.slant, 1e-12);
        try std.testing.expectEqual(result.attenuation_001, result.attenuation);
        try std.testing.expect(result.attenuation > 0 and math.isFinite(result.attenuation));
        if (angle == 90) try std.testing.expectEqual(0, result.horizontal);
    }
}

test "Step 7 limits the adjusted path when zeta is below elevation" {
    // The workbook has no reduction factors above one. At 1 GHz and
    // 4.999°, the explicit atan in Step 7 gives zeta ≈ 3.866°. Use the
    // height / sin(theta) branch even though Step 2 used curved geometry.
    var path = example;
    path.frequency = 1;
    path.elevation = 4.999;
    const result = path.predict(0.01).?;
    try std.testing.expect(result.reduction > 1);
    try std.testing.expectApproxEqRel(45.90401047465618, result.effective / result.vertical, 1e-12);
    try std.testing.expectApproxEqRel(0.02399265965961228, result.attenuation, 1e-12);
}

test "zero loss and invalid inputs" {
    var path = example;
    path.rainfall_rate_001 = 0;
    try std.testing.expectEqual(0, path.predict(5).?.attenuation);
    try std.testing.expect(path.predict(math.nan(f64)) == null);
    path = example;
    for ([_]f64{ 5, 6 }) |height| {
        path.station_height = height;
        try std.testing.expectEqual(0, path.predict(0.001).?.attenuation);
    }
    path.rainfall_rate_001 = -1;
    try std.testing.expect(path.predict(1) == null);
}

test "frequency and probability endpoints and Step 10 thresholds" {
    var path = example;
    for ([_]f64{ 1, 55 }) |f| {
        path.frequency = f;
        try std.testing.expectEqual(0.1, path.predict(0.001).?.beta);
        try std.testing.expectEqual(0, path.predict(1).?.beta);
        try std.testing.expectEqual(0, path.predict(5).?.beta);
    }
    path.elevation = 24;
    try std.testing.expectApproxEqAbs(1.9 - 4.25 * @sin(24 * math.pi / 180.0), path.predict(0.999).?.beta, 1e-14);
    path.latitude = -36;
    try std.testing.expectEqual(0, path.predict(0.1).?.beta);
    path.frequency = 56;
    try std.testing.expect(path.predict(0.0009) != null and path.predict(5.01) != null);
    try std.testing.expect(path.predict(100) != null);
    try std.testing.expect(path.predict(0) == null and path.predict(100.01) == null);
    path.frequency = 0;
    try std.testing.expect(path.predict(1) == null);
}

test "ITU CG-3M3J-13-ValEx-Rev8.3.1.xlsx, P.618-14 A_Rain, rows 23–86" {
    // Cached numeric cells C and F–U in worksheet order, round-tripped
    // through float64. Retain P.837-7 rates and the worksheet geometry.
    var lines = std.mem.tokenizeAny(u8, @embedFile("p618_rain.csv"), "\r\n");
    _ = lines.next().?;
    for (23..87) |row| {
        var cells = std.mem.splitScalar(u8, lines.next().?, ',');
        var values: [17]f64 = undefined;
        for (&values) |*value| value.* = try std.fmt.parseFloat(f64, cells.next().?);
        try std.testing.expect(cells.next() == null);
        const path: Path = .{
            .latitude = values[0],
            .station_height = values[1],
            .frequency = values[2],
            .elevation = values[3],
            .polarization = values[4],
            .rain_height = values[6],
            .rainfall_rate_001 = values[7],
        };
        const result = path.predict(values[5]).?;
        // Columns M–U. Allow for workbook rounding and differences in
        // transcendental functions, including cancellation in P.838 Table 4.
        inline for (std.meta.fields(Prediction), values[8..]) |field, expected| {
            errdefer std.debug.print("worksheet row {d}, {s}\n", .{ row, field.name });
            try std.testing.expectApproxEqRel(expected, @field(result, field.name), 1e-12);
        }
    }
    try std.testing.expect(lines.next() == null);
}
