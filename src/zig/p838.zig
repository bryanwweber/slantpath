//! ITU-R P.838-3 (2005), specific rain attenuation in dB/km.
const std = @import("std");
const math = std.math;

pub const Coefficients = CoefficientsFor(f64);

/// Use one set of P.838 equations and Gaussian tables for individual
/// frequencies and for groups of independent P.618 paths.
pub fn CoefficientsFor(comptime T: type) type {
    return struct {
        const Self = @This();
        horizontal: PowerLaw,
        vertical: PowerLaw,

        inline fn constant(x: f64) T {
            return if (T == f64) x else @splat(x);
        }

        const Gaussian = struct { f64, f64, f64 };

        fn fit(x: T, terms: []const Gaussian, slope: f64, intercept: f64) T {
            var sum = constant(0);
            for (terms) |term| {
                const a, const b, const c = term;
                const z = (x - constant(b)) / constant(c);
                sum += constant(a) * @exp(-z * z);
            }
            return sum + constant(slope) * x + constant(intercept);
        }

        const PowerLaw = struct {
            k: T,
            alpha: T,

            /// Equation (1). Handle dry paths before taking log, preserving NaN
            /// from invalid geometry even when the rain rate is zero.
            pub fn at(self: PowerLaw, rate: f64) f64 {
                if (!math.isFinite(rate) or rate < 0) return math.nan(f64);
                if (rate == 0) return self.k * 0;
                return self.atPositiveRate(rate);
            }

            pub fn atPositiveRate(self: PowerLaw, rate: T) T {
                return self.k * @exp(self.alpha * @log(rate));
            }
        };

        /// Equations (2) and (3), with constants from Tables 1 through 4.
        pub fn init(frequency: f64) ?Self {
            // Callers enforce their own recommendation limits. The logarithmic
            // fit itself requires a positive, finite frequency.
            if (!math.isFinite(frequency) or frequency <= 0) return null;
            return fromPositiveFrequency(frequency);
        }

        pub fn broadcast(c: Coefficients) Self {
            return .{
                .horizontal = .{ .k = constant(c.horizontal.k), .alpha = constant(c.horizontal.alpha) },
                .vertical = .{ .k = constant(c.vertical.k), .alpha = constant(c.vertical.alpha) },
            };
        }

        pub fn fromPositiveFrequency(frequency: T) Self {
            const x = @log10(frequency);
            const log_kh = fit(x, &.{
                .{ -5.33980, -0.10008, 1.13098 },
                .{ -0.35351, 1.26970, 0.45400 },
                .{ -0.23789, 0.86036, 0.15354 },
                .{ -0.94158, 0.64552, 0.16817 },
            }, -0.18961, 0.71147);
            const log_kv = fit(x, &.{
                .{ -3.80595, 0.56934, 0.81061 },
                .{ -3.44965, -0.22911, 0.51059 },
                .{ -0.39902, 0.73042, 0.11899 },
                .{ 0.50167, 1.07319, 0.27195 },
            }, -0.16398, 0.63297);
            const ah = fit(x, &.{
                .{ -0.14318, 1.82442, -0.55187 },
                .{ 0.29591, 0.77564, 0.19822 },
                .{ 0.32177, 0.63773, 0.13164 },
                .{ -5.37610, -0.96230, 1.47828 },
                .{ 16.1721, -3.29980, 3.43990 },
            }, 0.67849, -1.95537);
            const av = fit(x, &.{
                .{ -0.07771, 2.33840, -0.76284 },
                .{ 0.56727, 0.95545, 0.54039 },
                .{ -0.20238, 1.14520, 0.26809 },
                .{ -48.2991, 0.791669, 0.116226 },
                .{ 48.5833, 0.791459, 0.116479 },
            }, -0.053739, 0.83433);
            return .{
                .horizontal = .{ .k = @exp(constant(math.ln10) * log_kh), .alpha = ah },
                .vertical = .{ .k = @exp(constant(math.ln10) * log_kv), .alpha = av },
            };
        }

        // Both angular factors repeat every 180 degrees. Reduce before converting
        // to radians so large angles retain their position within the period.
        fn periodicRadians(degrees: f64) f64 {
            const reduced = if (@abs(degrees) < 180) degrees else @rem(degrees, 180);
            return math.degreesToRadians(reduced);
        }

        pub fn polarizationFactor(tilt: f64) f64 {
            return @cos(2 * periodicRadians(tilt));
        }

        /// Equations (4) and (5). Both angles are in degrees.
        pub fn powerLaw(self: Self, elevation: f64, polarization: f64) PowerLaw {
            if (!math.isFinite(elevation) or !math.isFinite(polarization)) {
                return .{ .k = math.nan(f64), .alpha = math.nan(f64) };
            }
            return self.powerLawFromCosines(@cos(periodicRadians(elevation)), polarizationFactor(polarization));
        }

        /// P.618 already needs cos(θ) for its horizontal path length.
        pub fn powerLawFromCosines(self: Self, cos_theta: T, cos_2tau: T) PowerLaw {
            const h = self.horizontal;
            const v = self.vertical;
            const weight = cos_theta * cos_theta * cos_2tau;
            const kh = h.k * (constant(1) + weight);
            const kv = v.k * (constant(1) - weight);
            return .{
                .k = (kh + kv) / constant(2),
                .alpha = (kh * h.alpha + kv * v.alpha) / (kh + kv),
            };
        }
    };
}

test "Table 5 horizontal and vertical coefficients to printed precision" {
    // GHz, kH, alphaH, kV, alphaV, half a unit in the last printed digit of k
    const cases = [_][6]f64{
        .{ 1, 0.0000259, 0.9691, 0.0000308, 0.8592, 5e-8 },
        .{ 5, 0.0002162, 1.6969, 0.0002428, 1.5317, 5e-8 },
        .{ 20, 0.09164, 1.0568, 0.09611, 0.9847, 5e-6 },
        .{ 1000, 1.3795, 0.6396, 1.3822, 0.6365, 5e-5 },
    };
    for (cases) |row| {
        const c = Coefficients.init(row[0]).?;
        try std.testing.expectApproxEqAbs(row[1], c.horizontal.k, row[5]);
        try std.testing.expectApproxEqAbs(row[2], c.horizontal.alpha, 5e-5);
        try std.testing.expectApproxEqAbs(row[3], c.vertical.k, row[5]);
        try std.testing.expectApproxEqAbs(row[4], c.vertical.alpha, 5e-5);
    }
}

test "horizontal, vertical, circular, and zenith paths" {
    const c = Coefficients.init(20).?;
    try std.testing.expectApproxEqRel(c.horizontal.at(25), c.powerLaw(0, 0).at(25), 1e-14);
    try std.testing.expectApproxEqRel(c.vertical.at(25), c.powerLaw(0, 90).at(25), 1e-14);
    try std.testing.expectApproxEqRel(c.powerLaw(35, 45).at(25), c.powerLaw(90, 0).at(25), 1e-14);
    try std.testing.expectEqual(0.0, c.powerLaw(45, 0).at(0));
}

test "invalid model inputs" {
    for ([_]f64{ -1, 0, math.nan(f64), math.inf(f64) }) |f| {
        try std.testing.expect(Coefficients.init(f) == null);
    }
    const c = Coefficients.init(20).?;
    try std.testing.expect(math.isNan(c.powerLaw(35, 0).at(-1)));
    try std.testing.expect(math.isNan(c.powerLaw(math.inf(f64), 0).at(1)));
}
