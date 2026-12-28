"""Build libdwg3-host.a and dwg3_icon.res for the portable preparation capsule.

Compiles src/main.cpp plus the two SDK app-lifetime files (no game code) and
compiles src/dwg3.rc into COFF resource format.
"""
from pathlib import Path
import argparse
import json
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]

DEFINES = [
    '-DREXGLUE_BUILD_CONFIG="Release"',
    '-DREX_PLATFORM_WINDOWS=1',
    '-DREX_HAS_D3D12=1',
    '-DWINVER=0x0A00',
    '-D_WIN32_WINNT=0x0A00',
    '-DNTDDI_VERSION=0x0A000002',
    '-DNOMINMAX',
    '-DWIN32_LEAN_AND_MEAN',
    '-DSPDLOG_FMT_EXTERNAL',
    '-DSPDLOG_COMPILED_LIB',
]
CODEGEN = [
    '-std=c++23',
    '-O3',
    '-DNDEBUG',
    '-fms-extensions',
    '-fno-char8_t',
    '-fno-strict-aliasing',
    '-ffp-model=precise',
    '-ffp-contract=fast',
    '-fno-math-errno',
    '-march=x86-64-v3',
]
SDK_INCLUDES = [
    'include',
    'thirdparty/simde',
    'thirdparty/simde/simde',
    'thirdparty/fmt/include',
    'thirdparty/spdlog/include',
    'thirdparty/sdl3/include',
    'thirdparty/tomlplusplus/include',
    'thirdparty/imgui',
    'thirdparty/dxc/include',
]
SDK_BUILD_INCLUDES = ['include', 'thirdparty/sdl3/include-revision']
HOST_SOURCES = ['src/main.cpp']
SDK_SOURCES = ['src/ui/rex_app.cpp', 'src/ui/windowed_app_main_sdl.cpp']


def run(command):
    print(' '.join(str(part) for part in command), flush=True)
    result = subprocess.run([str(part) for part in command], capture_output=True, text=True)
    if result.stdout:
        sys.stdout.write(result.stdout)
    if result.stderr:
        sys.stderr.write(result.stderr)
    if result.returncode:
        raise SystemExit('command failed: ' + str(command[0]))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--toolchain', type=Path, required=True,
                        help='llvm-mingw root; tools are taken from bin/')
    parser.add_argument('--sdk-source', type=Path, required=True,
                        help='Patched SDK source tree')
    parser.add_argument('--sdk-build', type=Path, required=True,
                        help='CMake build directory of that SDK (for generated headers)')
    parser.add_argument('--output', type=Path, required=True,
                        help='libdwg3-host.a path to write')
    parser.add_argument('--icon-out', type=Path,
                        help='dwg3_icon.res path to write (default: alongside --output)')
    parser.add_argument('--work', type=Path,
                        help='object directory (default: host-objects alongside --output)')
    parser.add_argument('--lto', action='store_true',
                        help='compile host objects with -flto=thin')
    args = parser.parse_args()

    tc_bin = args.toolchain.resolve() / 'bin'
    clang = tc_bin / 'clang++.exe'
    archiver = tc_bin / 'llvm-ar.exe'
    windres = tc_bin / 'llvm-windres.exe'
    for tool in (clang, archiver, windres):
        if not tool.is_file():
            raise SystemExit('missing tool: ' + str(tool))

    sdk, sdk_build = args.sdk_source.resolve(), args.sdk_build.resolve()
    for base in (sdk / 'include', sdk_build / 'include'):
        if not base.is_dir():
            raise SystemExit('missing SDK include directory: ' + str(base))

    output = args.output.resolve()
    icon_out = (args.icon_out or output.parent / 'dwg3_icon.res').resolve()
    work = (args.work or output.parent / 'host-objects').resolve()
    for path, label in ((work, 'work'), (output, 'output'), (icon_out, 'icon-out')):
        if path.is_relative_to(REPO):
            raise SystemExit(f'choose a {label} path outside this repository')
    output.parent.mkdir(parents=True, exist_ok=True)
    icon_out.parent.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)

    includes = ['-I' + str(sdk / part) for part in SDK_INCLUDES]
    includes += ['-I' + str(sdk_build / part) for part in SDK_BUILD_INCLUDES]
    includes.append('-I' + str(REPO / 'src'))
    prefix = ['-ffile-prefix-map=' + str(REPO / 'src') + '=dwg3-host/src']
    lto_flags = ['-flto=thin'] if args.lto else []
    common = CODEGEN + lto_flags + DEFINES + includes + prefix + [
        '-include', 'windows.h',
        '-include', 'rex/platform/exceptions.h',
    ]

    objects = []
    for relative in HOST_SOURCES + SDK_SOURCES:
        source = (REPO / relative) if relative in HOST_SOURCES else (sdk / relative)
        if not source.is_file():
            raise SystemExit('missing source: ' + str(source))
        obj = work / (source.stem + '.obj')
        flags = common + (['-Wall', '-Wextra'] if relative in HOST_SOURCES else [])
        run([clang] + flags + ['-c', str(source), '-o', str(obj)])
        objects.append(obj)

    if output.exists():
        output.unlink()
    run([archiver, 'rcs', str(output)] + objects)

    rc = REPO / 'src' / 'dwg3.rc'
    if not rc.is_file():
        raise SystemExit('missing resource script: ' + str(rc))
    run([windres, '-O', 'coff', '-i', str(rc), '-o', str(icon_out)])

    print(json.dumps({
        'archive': str(output),
        'bytes': output.stat().st_size,
        'icon': str(icon_out),
        'iconBytes': icon_out.stat().st_size,
        'lto': args.lto,
        'objects': [str(obj) for obj in objects],
    }, indent=2))


if __name__ == '__main__':
    main()
