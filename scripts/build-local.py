"""Local-only recompilation. Never uploads inputs, generated code or binaries."""
from pathlib import Path
import argparse, concurrent.futures, ctypes, hashlib, json, os, re, shutil, subprocess, threading

REPO = Path(__file__).resolve().parents[1]

def split_windows(command):
    count = ctypes.c_int()
    parse = ctypes.windll.shell32.CommandLineToArgvW
    parse.restype = ctypes.POINTER(ctypes.c_wchar_p)
    ptr = parse(command, ctypes.byref(count))
    try:
        return [ptr[i] for i in range(count.value)]
    finally:
        ctypes.windll.kernel32.LocalFree(ptr)

def apply_patch(source, patch):
    """Apply reviewed exact-context unified diffs to an isolated source copy."""
    original = source.splitlines(True)
    lines = patch.splitlines(True)
    result, cursor, i = [], 0, 2
    while i < len(lines):
        match = re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', lines[i])
        if not match:
            raise ValueError('Invalid source patch header')
        start = max(0, int(match.group(1)) - 1)
        if start < cursor:
            raise ValueError('Overlapping source patch')
        result.extend(original[cursor:start]); cursor = start; i += 1
        while i < len(lines) and not lines[i].startswith('@@ '):
            line = lines[i]; i += 1
            if line.startswith('\\'):
                continue
            if line[0] in ' -':
                if cursor >= len(original) or original[cursor] != line[1:]:
                    raise ValueError('Source patch context differs from the pinned SDK')
                cursor += 1
            if line[0] in ' +':
                result.append(line[1:])
    result.extend(original[cursor:])  # tail emitted once: per-hunk emit duplicated gaps in multi-hunk patches
    return ''.join(result)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--profile', type=Path, required=True)
    parser.add_argument('--game-data', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--engine-only', action='store_true')
    args = parser.parse_args()
    profile = json.loads(args.profile.read_text(encoding='utf-8-sig'))
    sdk, sdk_build = Path(profile['sdk_source']), Path(profile['sdk_build'])
    clang, generator = Path(profile['clang']), Path(profile['generator'])
    recipe = json.loads((REPO / 'config/compiler.json').read_text())
    # sdk_source is the patched private SDK copy (no .git): prepare-portable-sdk.py
    # already verified the pinned revision when it produced this tree. Warn only.
    try:
        revision = subprocess.check_output(['git', '-C', str(sdk), 'rev-parse', 'HEAD'], text=True).strip()
        if revision != recipe['sdkRevision']:
            print('WARNING: sdk_source revision differs from the pinned recipe', flush=True)
    except (subprocess.CalledProcessError, OSError):
        print('WARNING: cannot verify sdk_source revision (no git metadata)', flush=True)
    xex = args.game_data.resolve() / 'default.xex'
    if hashlib.sha256(xex.read_bytes()).hexdigest() != 'c5a34f15e444b3e5bb9858e463623c004d246fa3ae1585c0fbc536774d6cb5c3':
        raise ValueError('Unsupported game executable')
    identifier = hashlib.sha256(str(REPO.resolve()).encode()).hexdigest()[:12]
    work = Path(profile.get('work', REPO.parent / '.DWG3Recomp-local' / identifier)).resolve()
    # Work dir may live inside the project folder by user directive (build/ is gitignored).
    for name in ['input', 'generated', 'objects', 'overlay', 'engine', 'logs']:
        (work / name).mkdir(parents=True, exist_ok=True)
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=True)
    values = dict(sdk_source=sdk.as_posix(), sdk_build=sdk_build.as_posix(),
                  generated=(work/'generated').as_posix(), work=work.as_posix(),
                  overlay=(work/'engine').as_posix(), repo=REPO.as_posix())
    records = []
    record_lock = threading.Lock()
    environment = os.environ.copy()
    environment['PATH'] = os.pathsep.join([str(generator.parent),str(sdk/'out/win-amd64'),str(sdk_build/'artifacts'),environment.get('PATH','')])
    def run(name, command, cwd=sdk_build):
        print(name, flush=True)
        with (work/'logs'/(name+'.stdout')).open('w') as out, (work/'logs'/(name+'.stderr')).open('w') as err:
            child = subprocess.Popen(command, cwd=cwd, env=environment, stdout=out, stderr=err)
            record = dict(name=name, command=command, cwd=str(cwd), pid=child.pid, exitCode=None)
            with record_lock:
                records.append(record)
                (work/'build.json').write_text(json.dumps(records, indent=2))
            try:
                # First codegen run analyzes the full XEX; 600s is not enough.
                code = child.wait(timeout=3600 if name == 'generate' else 600)
            except subprocess.TimeoutExpired:
                child.kill(); child.wait(); code = 'timeout'
            with record_lock:
                record['exitCode'] = code
                (work/'build.json').write_text(json.dumps(records, indent=2))
        if code:
            raise RuntimeError(name + ' failed; see ' + str(work/'logs'/(name+'.stderr')))
    def link(name, command):
        rsp = work / (name+'.rsp')
        rsp.write_text('\n'.join('"'+s.replace('\\','\\\\').replace('"','\\"')+'"' for s in command[1:]))
        run(name, [command[0], '@'+str(rsp)])
    # sdk_source is the fully patched private SDK: cmake already compiled every
    # patched TU. Resolve {overlay} link tokens to those cmake-built objects
    # instead of recompiling overlays a second time.
    entries = json.loads((sdk_build/'compile_commands.json').read_text())
    overlay_map = {}
    for patch in sorted((REPO/'src').glob('*.cpp.patch')):
        relative = patch.read_text().splitlines()[0][6:]
        entry = next((e for e in entries if Path(e['file']).resolve() == (sdk/relative).resolve()), None)
        if entry is None:
            # Patch target is not a cmake TU (dead SDK source). The patched
            # file still reaches any exe-side compile straight from sdk-patched;
            # no {overlay} link token needs it (validated below).
            print('WARNING: no compile_commands entry for ' + relative + ' (' + patch.name + '); skipping', flush=True)
            continue
        command = split_windows(entry['command'])
        obj = Path(command[command.index('-o')+1])
        if not obj.is_absolute():
            obj = Path(entry.get('directory', str(sdk_build))) / obj
        # DWG2 names overlay objects by patch filename stem; SDK filenames can
        # differ (core_seh_win.cpp.patch -> src/core/seh_win.cpp).
        overlay_map[Path(patch.name[:-len('.patch')]).stem] = obj.as_posix()
    token_stems = set()
    for recipe_path in (REPO/'config/engine-link.json', REPO/'config/gpu-link.json'):
        if recipe_path.is_file():
            for s in json.loads(recipe_path.read_text()):
                if '{overlay}/' in s:
                    token_stems.add(s.split('{overlay}/', 1)[1].removesuffix('.obj'))
    missing = token_stems - set(overlay_map)
    if missing:
        raise RuntimeError('Unresolved {overlay} link tokens: ' + ', '.join(sorted(missing)))
    def resolve_tokens(strings):
        resolved = []
        for s in strings:
            for stem, obj in overlay_map.items():
                s = s.replace('{overlay}/'+stem+'.obj', obj)
            resolved.append(s)
        return resolved
    engine_link = json.loads((REPO/'config/engine-link.json').read_text())
    command = [str(clang)] + [s.format(**values) for s in resolve_tokens(engine_link)]
    command += ['-o',str(work/'engine/rexruntime.dll'),'-Wl,--out-implib,'+str(work/'engine/rexruntime.lib')]
    link('engine-link',command)
    gpu_recipe = REPO/'config/gpu-link.json'
    if gpu_recipe.is_file():
        command = [str(clang)] + [s.format(**values) for s in resolve_tokens(json.loads(gpu_recipe.read_text()))]
        command += ['-o',str(work/'engine/rexgpu-xenos.dll'),'-Wl,--out-implib,'+str(work/'engine/rexgpu-xenos.lib')]
        link('gpu-link',command)
        shutil.copyfile(work/'engine/rexgpu-xenos.dll',output/'rexgpu-xenos.dll')
    else:
        shutil.copyfile(sdk_build/'artifacts/rexgpu-xenos.dll',output/'rexgpu-xenos.dll')
    tracy_dll = sdk_build/'artifacts/TracyClient.dll'
    if tracy_dll.is_file():
        shutil.copyfile(tracy_dll,output/'TracyClient.dll')
    # rexruntime.dll (UCRT build) imports libc++.dll + libunwind.dll from the
    # toolchain bin dir; ship them next to the exe.
    for rt in ('libc++.dll','libunwind.dll'):
        src = Path(clang).parent/rt
        if src.is_file():
            shutil.copyfile(src,output/rt)
    shutil.copyfile(work/'engine/rexruntime.dll',output/'rexruntime.dll')
    if args.engine_only:
        return
    if not generator.is_file():
        raise FileNotFoundError('Build src/generator.cpp against the pinned codegen SDK and set generator in toolchain.local.json')
    shutil.copyfile(xex,work/'input/default.xex')
    shutil.copyfile(REPO/'config/dwg3.toml',work/'dwg3.toml')
    run('generate',[str(generator),str(work/'dwg3.toml')],cwd=work)
    base = [str(clang)] + [s.format(**values) for s in recipe['compile']]
    pch = work/'objects/dwg3.pch'
    run('game-pch',base+['-x','c++-header',str(work/'generated/dwg3_pch.h'),'-o',str(pch)])
    sources = sorted((work/'generated').glob('*.cpp')) + [REPO/'src/main.cpp',sdk/'src/ui/windowed_app_main_sdl.cpp',sdk/'src/ui/rex_app.cpp']
    if len(sources) < 4:
        raise RuntimeError('No generated translation units')
    def compile_source(item):
        index,source = item
        obj = work/'objects'/(str(index)+'-'+source.stem+'.obj')
        run('game-'+str(index),base+['-include-pch',str(pch),'-c',str(source),'-o',str(obj)])
        return obj
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        objects = list(pool.map(compile_source,enumerate(sources)))
    rc = REPO / 'src/dwg3.rc'
    windres = clang.parent / 'llvm-windres.exe'
    if rc.is_file() and windres.is_file():
        res = work / 'objects/dwg3_icon.res'
        run('game-icon', [str(windres), '-O', 'coff', '-i', str(rc), '-o', str(res)])
        objects.append(res)
    command = [str(clang)] + [str(o) for o in objects] + [s.format(**values) for s in recipe['link']]
    command += ['-o',str(work/'objects/dwg3.exe'),'-Wl,--out-implib,'+str(work/'objects/dwg3.lib')]
    link('game-link',command)
    shutil.copyfile(work/'objects/dwg3.exe',output/'dwg3.exe')
    print('Local game executable created. No game content was uploaded.',flush=True)

if __name__ == '__main__':
    main()
