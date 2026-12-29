const std = @import("std");

pub fn build(b: *std.Build) void {
    const target = b.standardTargetOptions(.{});
    const optimize = b.standardOptimizeOption(.{});
    const core = b.createModule(.{
        .root_source_file = b.path("src/zig/root.zig"),
        .target = target,
        .optimize = optimize,
        .pic = true,
    });
    const lib = b.addLibrary(.{
        .name = "slantpath",
        .root_module = core,
        .linkage = .static,
    });
    b.installArtifact(lib);

    const bench = b.addExecutable(.{
        .name = "p618-benchmark",
        .root_module = b.createModule(.{
            .root_source_file = b.path("benchmarks/p618.zig"),
            .link_libc = true,
            .target = target,
            .optimize = optimize,
        }),
    });
    bench.root_module.linkLibrary(lib);
    // Use the system libm like the extension. Zig's bundled runtime supplies
    // its own implementations of exp, log and the trigonometric functions.
    bench.bundle_compiler_rt = false;
    const run_bench = b.addRunArtifact(bench);
    b.step("bench", "Time the native P.618 loop").dependOn(&run_bench.step);

    const tests = b.addTest(.{ .root_module = core });
    const run_tests = b.addRunArtifact(tests);
    b.step("test", "Run the numerical tests").dependOn(&run_tests.step);
}
