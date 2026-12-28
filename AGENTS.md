# AGENTS.md — DWG3Recomp Repository Invariants

This file is the single source of truth for any AI agent working in `DWG3Recomp`.

## Permanent Launch Rule (Mandatory)
- **Never launch `dwg3.exe`**, and **never launch `DWG3R.exe` without a safe non-launching CLI flag** (`--no-launch`, `--validate`, `--dry-run`, `--version`, or `--help`), **without asking or telling the user first.** The user runs in-game testing themselves.

## Project Scope & Baseline
- **Post-`v1.0.0` recompilation plus features** for **Dynasty Warriors: Gundam 3 (Xbox 360, USA/Europe, Title ID `4E4D0834`)** built on the **ReXGlue SDK** (Clang/LLVM C++23 + D3D12) plus a C# `.NET Framework 4.x` launcher (`DWG3R.exe`), in-game Recomp Menu (5 languages: EN/FR/DE/IT/ES), live EN/JP voice switching, FOV scaling, skip-intros, portable build capsule, and GitHub auto-updater.
- **Single-region target:** Unmodified retail USA/Europe `default.xex`, SHA-256 `c5a34f15e444b3e5bb9858e463623c004d246fa3ae1585c0fbc536774d6cb5c3`. Japanese (*Gundam Musou 3*), title updates, and modified images are intentionally rejected. Never guess hashes, addresses, or kernel ordinals.
- **No byte-exact decompilation:** Do not submit reconstructed guest routines or "matches original instructions" patches.
- **Zero game content in Git:** The repository contains only host/launcher code, reviewed SDK patches, build recipes/scripts, and docs.
- **Sibling reference:** `https://github.com/Adeelshah001/DWG2Recomp` (read-only prior art for Koei/Omega Force patterns; do not assume a local sibling checkout exists).

## Repository Layout

```
config/
  compiler.json            pinned SDK revision, local compile/link flags
  dwg3.toml                codegen config (registers, [functions] split points)
  engine-link.json         rexruntime.dll link recipe
  gpu-link.json            rexgpu-xenos.dll link recipe
dwg3.toml                  runtime cvar config (copied to bin/dwg3.toml; NOT codegen)
settings.default.ini       default player settings (embedded into DWG3R.exe)
toolchain.example.json     template for gitignored toolchain.local.json
launcher/                  C# launcher (setup, ISO import, controls, settings, updates)
  Launcher.cs              entry point, CLI flags, version string, setup flow
  PortableBuild.cs         capsule validation, incremental build cache, codegen/link
  UpdateService.cs         GitHub release checks, anonymous SHA-256 verification
  GameSession.cs           process launch, restart/quit/update IPC handling
  PlayerSettings.cs        settings.ini validation and control bindings
  SetupProgress.cs         first-time setup UI
  UpdateInstallProgress.cs standalone update progress UI
  DesktopShortcut.cs       optional desktop shortcut creation
scripts/                   build, patch, capsule, update, and CI gate scripts
  build-launcher.ps1       launcher-only build (.NET 4.x csc.exe; no SDK needed)
  prepare-portable-sdk.py  copy pinned SDK, fix pseudo-symlinks, apply patches
  build-host-library.py    compile main.cpp + SDK app files -> libdwg3-host.a + icon
  build-local.py           local runtime build (--engine-only for DLLs only)
  assemble-portable.py     stage/pack game-free portable preparation capsule
  apply-portable-update.ps1  player-side updater (hash/stamp/reparse/save guards)
  Apply-DownloadedUpdate.ps1 / apply-update.ps1  updater bootstrap wrappers
  check_no_game_data.py    CI gate: blocks game data, binaries, personal paths
  selftest_apply_patch.py  regression test for multi-hunk apply_patch
src/                       host entry, guest hooks, headers, icon, and 74 SDK patches
  main.cpp                 host entry, 9 PPC hooks (8 FOV/near + skip-intros), thunk
  generator.cpp            dwg3-generator codegen front-end
  dwg3.rc / dwg3.ico       executable icon resource
  *.h / *.inc / *.hlsl     host/runtime headers and shader sources
  *.patch / portable-sdk/*.patch  exact-context diffs against pinned ReXGlue SDK
docs/
  ARCHITECTURE.md          system pipeline, hooks, codegen invariants, gotchas
.github/                   CI workflow and bug-report issue template
```

## Invariants

### Portable Cache Key (`preparation/build.json` & `launcher/PortableBuild.cs`)
- `PortableBuild.cs` hashes toolchain binaries, compile flags, prefix maps, PCH dependencies, `generated/*.h`, and the **`include/` + `headers/` path lists**. `assemble-portable.py` hashes all capsule files + compile/link flags into `buildId`.
- **Adding or removing a path under `include/` or `headers/` invalidates every player's compile cache.** Editing content inside an existing header is safe for path-list invariants (only recompiling affected TUs); avoid changing header path lists outside cache-busting releases.

### Updater & IPC Compatibility
- `UpdateService.Repository` is hard-coded to `"Adeelshah001/DWG3Recomp"`. Only `github.com` hosts and releases with GitHub `sha256:` digests are accepted (`DWG3Recomp.zip` or `DWG3Recomp-*-player.zip`).
- `scripts/apply-portable-update.ps1` verifies `default.xex` SHA-256 (`c5a34f15...`), refuses reparse-point paths, enforces an explicit file allow-list, validates `bin/portable-build.txt` on compatible updates, and preserves `settings.ini`, `user-data/`, and `game-data/`.
- **Keep `DWG2_*` IPC names in sync:** `launcher/` and `rexruntime.dll` share `DWG2_RESTART_EVENT`, `DWG2_UPDATE_EVENT`, `DWG2_UPDATE_MODAL_EVENT`, `DWG2_RELEASE_VERSION`, `DWG2_LAUNCHER_PID`, `DWG2_GAME_DATA_ROOT`, and the `"DWG2.UpdatePrompt"` window property. Never rename one side without rebuilding and shipping the other.

### Save, Settings & Build Isolation
- Player saves live only in external `user-data/` and settings in `settings.ini` — never enter Git, preserved across updates, and a failed save must never be reported as success.
- Keep all generated code, objects, caches, logs, and binaries outside Git (external dir such as `C:\dwg3\work`, or gitignored `build/`). `scripts/build-host-library.py` and `scripts/assemble-portable.py` strictly refuse paths inside the repo; `scripts/prepare-portable-sdk.py` and `scripts/build-local.py` allow gitignored `build/`.

### Engineering & Debugging Protocol
1. **No shotgun debugging:** Capture the exact crash address/log first, inspect generated C++ / decrypted XEX / `discovery.tsv` (or Ghidra if installed), and cross-check `Adeelshah001/DWG2Recomp` before patching.
2. **Verify honestly:** Compile and run safe automated checks (`check_no_game_data.py`, `selftest_apply_patch.py`, launcher build + safe CLI flags); never claim in-game runtime behavior without observed verification, and obey the Permanent Launch Rule above.
3. **Keep changes minimal and surgical:** One root cause per patch; keep exact-context unified diffs (`n=3`, LF) intact.
4. **Context hygiene:** Read local `MEMORY.md` (if present, gitignored) at session start and keep it concise (`<= 3 KB`) on handoff; put durable architecture/gotchas in `docs/ARCHITECTURE.md`.

## Verification Commands

```powershell
# 1. Zero game data, disallowed binaries, or personal paths (runs in CI)
python scripts/check_no_game_data.py

# 2. Patcher regression self-test (runs in CI)
python scripts/selftest_apply_patch.py

# 3. Launcher build + safe non-launching CLI checks (runs in CI)
powershell -ExecutionPolicy Bypass -File scripts/build-launcher.ps1 -Output .\DWG3R.exe
.\DWG3R.exe --version
.\DWG3R.exe --help
.\DWG3R.exe --no-launch

# 4. Whitespace / line-ending hygiene (runs in CI)
git diff --check

# 5. Local runtime build (needs pinned SDK, llvm-mingw, toolchain.local.json, extracted ISO)
python scripts/build-local.py --profile toolchain.local.json --game-data C:\dwg3\game-data --output C:\dwg3\out
# Fast host/SDK-DLL-only rebuild:
python scripts/build-local.py --profile toolchain.local.json --game-data C:\dwg3\game-data --output C:\dwg3\out --engine-only
```

## Paths That Must Never Enter Git
- `*.iso`, `*.xex`, `*.xexp`, `*.elf`, `*.zip`, `*.7z`, `*.rar`
- `generated/`, `objects/`, `cache/`, `logs/`, `bin/`, `bin-backups/`, `user-data/`, `tools/`, `game/`, `game-data*/`, `build/`, `preparation/`, `maintenance/`, `.local-build/`, `.updates/`, `.update-backup/`
- `*.pdb`, `*.obj`, `*.pch`, `*.exe`, `*.dll`, `*.lib`, `*.a`, `*.o`, `*.log`, `*.pyc`, `*.res`
- `*_recomp.*`, `*_funcs.*`, `*_init.*`, `*_register.*`, `*shader*` (except `src/portable-sdk/*shader*.patch`)
- `settings.ini`, `controls.ini*`, `display.ini*`, `camera.ini*`, `prompts.ini*`, `installed.txt`, `launcher-error.txt`, `launch-preview.txt`, `desktop-shortcut.txt`, `toolchain.local.json`, `MEMORY.md`

## Where Changes Belong

| Change | Location |
| :--- | :--- |
| Setup, ISO import, controls, updater, shortcuts | `launcher/` |
| Host entry point, PPC hooks, Recomp Menu headers, icon | `src/` (`main.cpp`, `*.h`, `*.inc`, `dwg3.rc`) |
| ReXGlue / Xenia engine, renderer, audio, input, kernel patches | `src/*.patch`, `src/portable-sdk/*.patch` |
| Codegen config, compile/link recipes, runtime cvars | `config/`, root `dwg3.toml` |
| Build, patch, capsule, update, and CI scripts | `scripts/`, `.github/` |
| Setup, architecture, and agent guidance | `README.md`, `BUILDING.md`, `docs/ARCHITECTURE.md`, `AGENTS.md` |

## License & AI Disclosure
- Project source is licensed under **GPL-3.0** (`LICENSE`); third-party notices live in `THIRD_PARTY_LICENSE.txt` and must accompany any distributed build.
- Disclose AI assistance in pull requests and verify builds and claimed behavior before submitting.
