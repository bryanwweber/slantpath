project('slantpath', 'c', default_options: ['c_std=c11'])

py = import('python').find_installation(pure: false)
numpy_include = run_command(
  py, '-c', 'import numpy; print(numpy.get_include())', check: true,
).stdout().strip()
cc = meson.get_compiler('c')
windows = host_machine.system() == 'windows'
target = windows ? ['-Dtarget=' + host_machine.cpu_family() + '-windows-msvc'] : []
zig = find_program('python-zig')
# Wheels must work on CPUs other than the build host.
core = custom_target(
  'slantpath',
  input: 'build.zig',
  depend_files: files('src/zig/root.zig', 'src/zig/p838.zig'),
  output: windows ? 'slantpath.lib' : 'libslantpath.a',
  command: [
    zig, 'build', '--build-file', '@INPUT@', '-Doptimize=ReleaseFast',
    target, '-Dcpu=baseline', '--prefix', meson.current_build_dir(), '--prefix-lib-dir', '.',
  ],
)
py.extension_module(
  '_core', 'src/bindings/core.c',
  c_args: ['-I' + numpy_include],
  link_with: core,
  dependencies: cc.find_library('m', required: false),
  install: true, subdir: 'slantpath',
)
py.install_sources(
  'src/slantpath/__init__.py', 'src/slantpath/_core.pyi', 'src/slantpath/py.typed',
  subdir: 'slantpath',
)
