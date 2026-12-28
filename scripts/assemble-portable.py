"""Assemble the game-free portable preparation capsule for DWG3Recomp.

Stages minimal x86_64 llvm-mingw, SDK headers, config, host library, icon,
static libs, runtime DLLs/toml, and codegen executable into --output (outside
this repo), writes build.json (format 1), and optionally packs tools.zip,
build.json, and package.json into --pack.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import zipfile

REPO = Path(__file__).resolve().parents[1]

LIBS = [
    'librexruntime.dll.a',
    'libfmt.a',
    'libspdlog.a',
    'libSDL3.a',
    'libxxhash.a',
    'libdisasm.a',
]
# Verified via llvm-objdump -p: none of dwg3.exe, rexruntime.dll, rexgpu-xenos.dll,
# or dwg3-generator.exe import libwinpthread-1.dll.
RUNTIME_SDK = ['rexruntime.dll', 'rexgpu-xenos.dll']
RUNTIME_TC = ['libc++.dll', 'libunwind.dll']
RUNTIME_EXTRA = [('dwg3.toml', 'dwg3.toml')]

TC_BINS = {
    'clang.exe',
    'clang++.exe',
    'clang-23.exe',
    'ld.lld.exe',
    'x86_64-w64-mingw32-clang.exe',
    'x86_64-w64-mingw32-clang++.exe',
}
TC_DLLS = {
    'libLLVM-23.dll',
    'libclang-cpp.dll',
    'libc++.dll',
    'libunwind.dll',
}
TC_CFGS = {
    'mingw32-common.cfg',
    'x86_64-pc-windows-gnu.cfg',
    'x86_64-w64-windows-gnu.cfg',
}
EXCLUDE_ARCH_TOKENS = ('aarch64', 'armv7', 'i386', 'i686', 'arm64ec')
EXCLUDE_CLANG_INC_DIRS = frozenset({
    'cuda_wrappers', 'fuzzer', 'llvm_libc_wrappers', 'llvm_offload_wrappers',
    'openmp_wrappers', 'orc', 'ppc_wrappers', 'profile', 'sanitizer', 'xray',
    'zos_wrappers',
})
HEADER_EXTS = frozenset({'.h', '.hpp', '.inc', '.inl', '.def', '.natvis'})
THIRDPARTY_HEADERS = [
    'simde',
    'fmt/include',
    'spdlog/include',
    'sdl3/include',
    'tomlplusplus/include',
    'imgui',
    'dxc/include',
]

COMPILE_FLAGS = [
    '-DNOMINMAX',
    '-DREXGLUE_BUILD_CONFIG="Release"',
    '-DREX_HAS_D3D12=1',
    '-DREX_PLATFORM_WINDOWS=1',
    '-DWINVER=0x0A00',
    '-D_WIN32_WINNT=0x0A00',
    '-DNTDDI_VERSION=0x0A000002',
    '-DSPDLOG_COMPILED_LIB',
    '-DSPDLOG_FMT_EXTERNAL',
    '-DWIN32_LEAN_AND_MEAN',
    '-I{portable}/include',
    '-I{portable}/headers/simde',
    '-I{portable}/headers/simde/simde',
    '-I{portable}/headers/fmt/include',
    '-I{portable}/headers/spdlog/include',
    '-I{portable}/headers/sdl-generated',
    '-I{portable}/headers/sdl3/include',
    '-I{portable}/headers/dxc/include',
    '-isystem',
    '{portable}/headers/tomlplusplus/include',
    '-I{portable}/headers/imgui',
    '-I{generated}',
    '-march=x86-64-v3',
    '-O3',
    '-std=c++23',
    '-fno-strict-aliasing',
    '-ffp-model=precise',
    '-ffp-contract=fast',
    '-fno-math-errno',
    '-flto=thin',
    '-fno-char8_t',
    '-fms-extensions',
    '-DNDEBUG',
    '-include',
    'windows.h',
    '-include',
    'rex/platform/exceptions.h',
]

LINK_FLAGS = [
    '-march=x86-64-v3',
    '-O3',
    '-flto=thin',
    '-fuse-ld=lld',
    '-municode',
    '-mwindows',
    '{portable}/lib/dwg3_icon.res',
    '-Wl,--whole-archive',
    '{portable}/lib/libdwg3-host.a',
    '-Wl,--no-whole-archive',
    *['{portable}/lib/' + name for name in LIBS],
    '-lcomctl32', '-lws2_32', '-ldbghelp', '-ld3d12', '-ldxgi', '-ldxguid',
    '-lole32', '-loleaut32', '-lwinmm', '-limm32', '-lversion', '-luuid',
    '-ladvapi32', '-lsetupapi', '-lshell32', '-lhid', '-ldinput8',
    '-luser32', '-lgdi32', '-lkernel32',
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def should_copy_toolchain_file(rel: Path) -> bool:
    parts = rel.parts
    if any(tok in rel.name for tok in EXCLUDE_ARCH_TOKENS):
        return False
    if len(parts) == 1:
        return rel.name == 'LICENSE.TXT'
    top = parts[0]
    if top == 'bin':
        return rel.name in TC_BINS or rel.name in TC_DLLS or rel.name in TC_CFGS
    if top == 'include':
        return rel.suffix.lower() != '.idl'
    if top == 'x86_64-w64-mingw32':
        # bin/ only duplicates DLLs + unused asan/omp/winpthread.
        return len(parts) >= 2 and parts[1] in ('lib', 'share')
    if top == 'lib':
        if len(parts) >= 5 and parts[1:3] == ('clang', '23') and parts[3] == 'include':
            return parts[4] not in EXCLUDE_CLANG_INC_DIRS
        return rel.as_posix() == 'lib/clang/23/lib/windows/libclang_rt.builtins-x86_64.a'
    return False


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--sdk-source', type=Path, required=True)
    parser.add_argument('--sdk-build', type=Path, required=True)
    parser.add_argument('--toolchain', type=Path, required=True)
    parser.add_argument('--host-library', type=Path, required=True)
    parser.add_argument('--icon', type=Path, help='dwg3_icon.res (default: alongside --host-library)')
    parser.add_argument('--flags', type=Path, help='optional JSON override for compile flags')
    parser.add_argument('--output', type=Path, required=True, help='new empty staging directory outside repo')
    parser.add_argument('--pack', type=Path, help='optional directory to write tools.zip, build.json, package.json')
    parser.add_argument('--codegen-dup-dlls', action='store_true',
                        help='copy runtime DLLs into codegen/ alongside dwg3-generator.exe')
    args = parser.parse_args()

    sdk = args.sdk_source.resolve()
    sdk_build = args.sdk_build.resolve()
    tc = args.toolchain.resolve()
    sdk_out = sdk / 'out' / 'win-amd64'
    port = args.output.resolve()
    icon = (args.icon or args.host_library.parent / 'dwg3_icon.res').resolve()

    if port.exists() or any(port.is_relative_to(x) for x in (REPO, sdk, sdk_build, tc)):
        raise SystemExit('choose a new staging directory outside repo/sdk/toolchain')
    if not icon.is_file():
        raise SystemExit('missing icon resource: ' + str(icon))
    port.mkdir(parents=True)

    for src in tc.rglob('*'):
        if not src.is_file():
            continue
        rel = src.relative_to(tc)
        if should_copy_toolchain_file(rel):
            copy_file(src, port / 'toolchain' / rel)

    # Assert key compiler/linker files made it through.
    for req in ('bin/clang++.exe', 'bin/clang-23.exe', 'bin/ld.lld.exe',
                'lib/clang/23/lib/windows/libclang_rt.builtins-x86_64.a'):
        if not (port / 'toolchain' / req).is_file():
            raise SystemExit('missing required toolchain file: ' + req)

    for base in (sdk / 'include', sdk_build / 'include'):
        for src in base.rglob('*'):
            if src.is_file():
                copy_file(src, port / 'include' / src.relative_to(base))

    for name in THIRDPARTY_HEADERS:
        base = sdk / 'thirdparty' / name
        for src in base.rglob('*'):
            if src.is_file() and src.suffix.lower() in HEADER_EXTS:
                copy_file(src, port / 'headers' / name / src.relative_to(base))

    sdl_rev = sdk_build / 'thirdparty' / 'sdl3' / 'include-revision'
    for src in sdl_rev.rglob('*'):
        if src.is_file():
            copy_file(src, port / 'headers' / 'sdl-generated' / src.relative_to(sdl_rev))

    copy_file(REPO / 'config' / 'dwg3.toml', port / 'config' / 'dwg3.toml')
    copy_file(args.host_library.resolve(), port / 'lib' / 'libdwg3-host.a')
    copy_file(icon, port / 'lib' / 'dwg3_icon.res')
    for name in LIBS:
        copy_file(sdk_out / name, port / 'lib' / name)

    runtime_names = []
    for name in RUNTIME_SDK:
        copy_file(sdk_out / name, port / 'runtime' / name)
        runtime_names.append(name)
    for name in RUNTIME_TC:
        copy_file(tc / 'bin' / name, port / 'runtime' / name)
        runtime_names.append(name)
    for src_name, dst_name in RUNTIME_EXTRA:
        copy_file(REPO / src_name, port / 'runtime' / dst_name)
        runtime_names.append(dst_name)

    copy_file(sdk_out / 'dwg3-generator.exe', port / 'codegen' / 'dwg3-generator.exe')
    if args.codegen_dup_dlls:
        for name in RUNTIME_SDK + RUNTIME_TC:
            if name != 'rexgpu-xenos.dll':
                copy_file(port / 'runtime' / name, port / 'codegen' / name)

    compile_flags = json.loads(args.flags.read_text(encoding='utf-8')) if args.flags else list(COMPILE_FLAGS)
    for flag in compile_flags + LINK_FLAGS:
        if re.search(r'[A-Za-z]:[\\/]', flag):
            raise SystemExit('absolute path in build flags: ' + flag)

    files = [
        {'path': f.relative_to(port).as_posix(), 'sha256': sha256_file(f)}
        for f in sorted(port.rglob('*'))
        if f.is_file()
    ]
    id_input = {'files': files, 'compile': compile_flags, 'link': LINK_FLAGS}
    build_id = hashlib.sha256(json.dumps(id_input, sort_keys=True).encode('utf-8')).hexdigest()[:24]
    recipe = {
        'format': 1,
        'buildId': build_id,
        'compiler': 'toolchain/bin/clang++.exe',
        'generator': 'codegen/dwg3-generator.exe',
        'compile': compile_flags,
        'link': LINK_FLAGS,
        'files': files,
        'runtimeFiles': [{'source': 'runtime/' + n, 'target': n} for n in runtime_names],
    }
    build_json_path = port / 'build.json'
    build_json_path.write_text(json.dumps(recipe, indent=2), encoding='utf-8')

    summary = {
        'capsule': str(port),
        'buildId': build_id,
        'fileCount': len(files),
        'codegenDupDlls': args.codegen_dup_dlls,
        'runtimeFiles': runtime_names,
    }

    if args.pack:
        pack_dir = args.pack.resolve()
        pack_dir.mkdir(parents=True, exist_ok=True)
        zip_tmp = pack_dir / 'tools.zip.tmp'
        all_files = sorted(f for f in port.rglob('*') if f.is_file())
        expanded_bytes = 0
        with zipfile.ZipFile(zip_tmp, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for src in all_files:
                arcname = src.relative_to(port).as_posix()
                zf.write(src, arcname)
                expanded_bytes += src.stat().st_size
        zip_sha = sha256_file(zip_tmp)
        zip_bytes = zip_tmp.stat().st_size
        os.replace(zip_tmp, pack_dir / 'tools.zip')
        bj_tmp = pack_dir / 'build.json.tmp'
        shutil.copyfile(build_json_path, bj_tmp)
        os.replace(bj_tmp, pack_dir / 'build.json')
        pkg_tmp = pack_dir / 'package.json.tmp'
        pkg_tmp.write_text(
            json.dumps({'format': 1, 'sha256': zip_sha, 'expandedBytes': expanded_bytes}, indent=2),
            encoding='utf-8',
        )
        os.replace(pkg_tmp, pack_dir / 'package.json')
        summary.update({
            'packDir': str(pack_dir),
            'toolsZipBytes': zip_bytes,
            'toolsZipSha256': zip_sha,
            'expandedBytes': expanded_bytes,
            'archiveEntries': len(all_files),
        })

    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
