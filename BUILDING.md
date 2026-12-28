# Building DWG3Recomp

| You want to... | Read |
| --- | --- |
| Play the game | [README.md](README.md). Nothing here needs to be built. |
| Change the launcher, setup flow, controls, or updater | [Path 1 — Build the launcher](#path-1--build-the-launcher-no-sdk) |
| Change the host layer, PPC hooks, Recomp Menu, or SDK patches | [Path 2 — Build a local runtime](#path-2--build-a-local-runtime) |
| Assemble a portable preparation capsule for other players | [Path 3 — Portable preparation capsule](#path-3--portable-preparation-capsule) |

**No game content belongs in this repository.** Never place an ISO, `default.xex`, generated
title code, compiled objects, caches, saves, or logs in Git. The game executable is generated
locally on the machine that owns a supported copy.

## What you need

Common to every path:
- Windows 10 or 11 (64-bit), .NET Framework 4.x (`csc.exe` ships with Windows), Python 3.11+, Git.

Additionally required for Path 2 and Path 3:
- [llvm-mingw 20261006 UCRT x86_64](https://github.com/mstorsjo/llvm-mingw/releases/tag/20261006)
  (LLVM 23.1.3), archive SHA-256
  `317492c456aa27ee607a5919f1d2d38dcdc1112516a24d0bf4b00d078f52d17a`.
  Do not mix this GNU C++ ABI with MSVC-built host libraries.
- CMake 3.25+ and Ninja.
- Pinned [ReXGlue SDK](https://github.com/rexglue/rexglue-sdk) at commit
  `c94f5ebdcb3c9d1a460ca48e04f9758448f8d518` with submodules initialized (`config/compiler.json`
  pins this revision; `prepare-portable-sdk.py` refuses any other checkout).
- Your own legally obtained, unmodified **USA/Europe** Xbox 360 ISO of
  *Dynasty Warriors: Gundam 3* (Title ID `4E4D0834`). Supported `default.xex` SHA-256:
  `c5a34f15e444b3e5bb9858e463623c004d246fa3ae1585c0fbc536774d6cb5c3`.
  Japanese (*Gundam Musou 3*), title updates, and modified images are rejected.

## Repository layout

```
config/               codegen config (dwg3.toml), compile/link recipes, pinned SDK rev
dwg3.toml             runtime cvar config (shipped to bin/dwg3.toml; NOT codegen config)
settings.default.ini  default settings embedded into DWG3R.exe
launcher/             C# launcher: setup, ISO import, settings, controls, updates
scripts/              build, patch, capsule, update, and verification helpers
src/                  host layer (main.cpp, headers, icon) and 74 exact-context SDK patches
docs/                 ARCHITECTURE.md
```

`src/*.patch` and `src/portable-sdk/*.patch` are exact-context unified diffs applied to a
private SDK copy — never hand-edit the vanilla SDK checkout.

## Path 1 — Build the launcher (no SDK)

The C# launcher (`DWG3R.exe`) handles first-time ISO import, local preparation, settings,
controls, shortcuts, and GitHub update checks. It needs no SDK and no game data.

```powershell
powershell -ExecutionPolicy Bypass -File scripts/build-launcher.ps1 -Output .\DWG3R.exe
```

`build-launcher.ps1` compiles the 7 launcher `.cs` files with `.NET Framework 4.x` `csc.exe`,
embedding `settings.default.ini` (`SettingsDefaults.ini`) and `src/dwg3.ico`. Pass
`-UpdateProgressOutput .\maintenance\UpdateProgress.exe` to also build the update progress UI.

Safe non-launching CLI verification:

```powershell
.\DWG3R.exe --version
.\DWG3R.exe --help
```

Test end-to-end in a **separate copy** of an installation alongside `preparation/`, `bin/`,
`game-data/`, and `settings.ini`. Fork constants: `Version` in `launcher/Launcher.cs`
(`"1.0.0"`) and `UpdateService.Repository` in `launcher/UpdateService.cs`
(`"Adeelshah001/DWG3Recomp"`).

## Path 2 — Build a local runtime

Produces `dwg3.exe` plus runtime DLLs from your extracted game data. Keep generated files,
objects, caches, and logs outside Git (e.g., `C:\dwg3\...`; `build/` is also gitignored).

### 1. Clone the pinned ReXGlue SDK

```powershell
git clone https://github.com/rexglue/rexglue-sdk.git C:\dwg3\sdk
git -C C:\dwg3\sdk checkout c94f5ebdcb3c9d1a460ca48e04f9758448f8d518
git -C C:\dwg3\sdk submodule update --init --recursive
```

### 2. Prepare a patched private SDK copy

```powershell
python scripts/prepare-portable-sdk.py --sdk-source C:\dwg3\sdk --output C:\dwg3\sdk-patched
```

Verifies the pinned commit, copies the SDK, **automatically materializes Windows thirdparty
git pseudo-symlinks** (so clones without Developer Mode build cleanly), applies `src/*.patch`
and `src/portable-sdk/*.patch`, copies host headers into `include/`, and places `src/` at
`dwg3-host/src`. `--output` must not exist yet and must not sit inside the vanilla SDK tree.

### 3. Configure and build the SDK

```powershell
cmake -S C:\dwg3\sdk-patched -B C:\dwg3\sdk-build -G Ninja `
  -DCMAKE_BUILD_TYPE=Release `
  -DCMAKE_C_COMPILER=C:\dwg3\llvm-mingw\bin\clang.exe `
  -DCMAKE_CXX_COMPILER=C:\dwg3\llvm-mingw\bin\clang++.exe `
  -DCMAKE_SYSTEM_PROCESSOR=AMD64 `
  -DCMAKE_EXPORT_COMPILE_COMMANDS=ON `
  -DREXGLUE_BUILD_TESTS=OFF -DREXGLUE_ENABLE_TRACY=OFF `
  -DREXGLUE_USE_VULKAN=OFF -DREXGLUE_USE_D3D12=ON

cmake --build C:\dwg3\sdk-build --target rexruntime rexgpu-xenos dwg3-generator --parallel 4
```

`dwg3-generator.exe` is built from `src/generator.cpp` (`src/portable-sdk/CMakeLists.txt.patch`).
`compile_commands.json` is required later by `build-local.py` to locate patched SDK `.obj` files.

### 4. Stage built archives into `sdk-build\artifacts`

CMake writes built archives and exes into `C:\dwg3\sdk-patched\out\win-amd64\`, whereas
`config/compiler.json`, `config/engine-link.json`, and `config/gpu-link.json` link against
`C:\dwg3\sdk-build\artifacts\*.lib`. Copy these 11 archives after building (and whenever
thirdparty/SDK static libs are rebuilt):

```powershell
$src = 'C:\dwg3\sdk-patched\out\win-amd64'
$dst = 'C:\dwg3\sdk-build\artifacts'
New-Item -ItemType Directory -Force -Path $dst | Out-Null
@{
  'librexruntime.dll.a'='rexruntime.lib'; 'libSDL3.a'='SDL3-static.lib'
  'libaes128.a'='aes128.lib'; 'libdisasm.a'='disasm.lib'; 'libfmt.a'='fmt.lib'
  'liblibavcodec.a'='libavcodec.lib'; 'liblibavutil.a'='libavutil.lib'
  'libmspack.a'='mspack.lib'; 'libo1heap.a'='o1heap.lib'
  'libspdlog.a'='spdlog.lib'; 'libxxhash.a'='xxhash.lib'
}.GetEnumerator() | ForEach-Object { Copy-Item (Join-Path $src $_.Key) (Join-Path $dst $_.Value) -Force }
```

### 5. Build the host library (required for Path 3)

```powershell
python scripts/build-host-library.py `
  --toolchain C:\dwg3\llvm-mingw --sdk-source C:\dwg3\sdk-patched `
  --sdk-build C:\dwg3\sdk-build --output C:\dwg3\host-build\libdwg3-host.a
```

Compiles `src/main.cpp`, `rex_app.cpp`, and `windowed_app_main_sdl.cpp` into `libdwg3-host.a`
and `src/dwg3.rc` into `dwg3_icon.res` (no game code). `--output` must sit outside this repo.

### 6. Build the local runtime

Copy `toolchain.example.json` to `toolchain.local.json` (gitignored) — note `generator` sits
under `sdk-patched/out/win-amd64/`, not `sdk-build/`:

```json
{
  "clang": "C:/dwg3/llvm-mingw/bin/clang++.exe",
  "sdk_source": "C:/dwg3/sdk-patched",
  "sdk_build": "C:/dwg3/sdk-build",
  "generator": "C:/dwg3/sdk-patched/out/win-amd64/dwg3-generator.exe",
  "work": "C:/dwg3/work"
}
```

```powershell
python scripts/build-local.py --profile toolchain.local.json `
  --game-data C:\dwg3\game-data --output C:\dwg3\out
```

`--game-data` must contain `default.xex` (hash-verified against USA/Europe `4E4D0834`).
Output in `C:\dwg3\out\`: `dwg3.exe`, `rexruntime.dll`, `rexgpu-xenos.dll`, `libc++.dll`,
and `libunwind.dll` (`TracyClient.dll` is not built when `REXGLUE_ENABLE_TRACY=OFF`). For
host-header or SDK-only edits, sync modified `src/*.h` into `sdk-patched\include\`, rebuild
affected Ninja targets in `sdk-build`, and pass `--engine-only` to relink only the DLLs.
To test, place those 5 files plus root `dwg3.toml` inside `bin/` of a **copy** of a player
installation and launch via `DWG3R.exe` (note `DWG3R.exe` re-prepares if `bin/portable-build.txt`
no longer matches `preparation/build.json`).

## Path 3 — Portable preparation capsule

Assembles the game-free toolchain, headers, libraries, `dwg3-generator.exe`, runtime DLLs,
and `dwg3.toml` that `DWG3R.exe` uses to prepare `bin/dwg3.exe` locally on a player's PC:

```powershell
python scripts/assemble-portable.py `
  --sdk-source C:\dwg3\sdk-patched --sdk-build C:\dwg3\sdk-build `
  --toolchain C:\dwg3\llvm-mingw --host-library C:\dwg3\host-build\libdwg3-host.a `
  --output C:\dwg3\portable-stage --pack C:\dwg3\preparation
```

`--output` must be a new non-existent directory outside the repo, SDK, and toolchain.
`--pack` writes `tools.zip`, `build.json` (format 1, zero absolute paths, content-hashed
`buildId`), and `package.json`.

## Verification before committing

```powershell
python scripts/check_no_game_data.py
python scripts/selftest_apply_patch.py
powershell -ExecutionPolicy Bypass -File scripts/build-launcher.ps1 -Output .\DWG3R.exe
git diff --check
```

## Things that break player installs

- **Do not add or remove paths under `include/` or `headers/` casually:** `PortableBuild.cs`
  hashes those path lists into its compile cache key, forcing every player to recompile.
- **Do not change portable compile/link flags without expecting a `buildId` bump.**
- **Do not rename `DWG2_*` IPC env vars or `"DWG2.UpdatePrompt"` on one side only.**
- **Do not weaken `scripts/apply-portable-update.ps1`:** preserve hash verification,
  reparse-point refusal, allow-list checks, and `settings.ini` / `user-data/` protection.

## License

Project source is **GPL-3.0** ([LICENSE](LICENSE)). Third-party components keep their own
licenses ([THIRD_PARTY_LICENSE.txt](THIRD_PARTY_LICENSE.txt)) and must accompany any
distributed build.
