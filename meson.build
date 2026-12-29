project('slantpath', 'c', meson_version: '>=1.13',
  default_options: ['c_std=c11', 'python.allow_limited_api=false'])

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
  depend_files: files('src/zig/root.zig', 'src/zig/p838.zig', 'src/zig/p618.zig'),
  output: windows ? 'slantpath.lib' : 'libslantpath.a',
  command: [
    zig, 'build', '--build-file', '@INPUT@', '-Doptimize=ReleaseFast',
    target, '-Dcpu=baseline', '--prefix', meson.current_build_dir(), '--prefix-lib-dir', '.',
  ],
)
# The free-threaded stable ABI starts at 3.15. GIL-enabled builds can
# share a single extension across the entire supported Python range.
free_threaded = '@0@'.format(py.get_variable('Py_GIL_DISABLED', '0')) == '1'
py.extension_module(
  '_core', 'src/bindings/core.c',
  limited_api: free_threaded ? '3.15' : '3.12',
  c_args: ['-I' + numpy_include],
  link_with: core,
  dependencies: cc.find_library('m', required: false),
  install: true, subdir: 'slantpath',
)
py.install_sources(
  'src/slantpath/__init__.py', 'src/slantpath/_bounds.py',
  'src/slantpath/_core.pyi', 'src/slantpath/py.typed',
  subdir: 'slantpath',
)
