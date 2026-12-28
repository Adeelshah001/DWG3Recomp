# Architecture Overview

This document describes how `DWG3Recomp` turns a retail USA/Europe Xbox 360 copy of
*Dynasty Warriors: Gundam 3* (Title ID `4E4D0834`) into a native Windows DirectX 12 build
managed by `DWG3R.exe`.

## High-Level Data Flow

```
+-----------------------------+
| USA/Europe default.xex      |  (player's legal ISO, never in Git)
| SHA-256: c5a34f15...        |
+--------------+--------------+
               |
               v
+--------------+--------------+      +------------------------------+
| ReXGlue codegen             |----->| Generated C++ TUs            |
| (dwg3-generator.exe +       |      | dwg3_recomp.N.cpp, _init,    |
|  config/dwg3.toml)          |      | _register, dwg3_pch.h        |
+--------------+--------------+      +--------------+---------------+
               |                                    |
               |                  +-----------------+-----------------+
               |                  v                                   v
               |        +---------+---------+               +---------+---------+
               |        | Host layer        |               | Patched SDK DLLs  |
               |        | (libdwg3-host.a:  |               | rexruntime.dll    |
               |        |  main.cpp + icon) |               | rexgpu-xenos.dll  |
               |        +---------+---------+               +---------+---------+
               |                  |                                   |
               v                  v                                   v
     +--------------------------------------------------------------------------+
     |               clang++ / ld.lld (llvm-mingw 20261006, C++23, AVX2)        |
     +------------------------------------+-------------------------------------+
                                          |
                                          v
                                 +--------+--------+
                                 |  bin/dwg3.exe   |  (native x64 runtime)
                                 +--------+--------+
                                          ^
                                          | launches + IPC (DWG2_* env vars)
                                 +--------+--------+
                                 |    DWG3R.exe    |  (C# .NET 4.x launcher)
                                 | ISO import,     |
                                 | local build,    |
                                 | updates, config |
                                 +-----------------+
```

## Active Host Layer Inventory

- **Host entry & PPC hooks (`src/main.cpp`):**
  - 8 FOV/near-plane hooks keeping projection, InvProj/InvViewProj, screen/LOD scale, frustum
    planes, scene culling, and CSM shadow frustums synchronized (`sub_821289B8`, `sub_82128700`,
    `sub_8223C188`, `sub_824784B0`, `sub_82127ED0`, `sub_82197248`, `sub_822420B0`,
    `sub_82145FF8`).
  - Startup logo skip hook: `sub_82256688` (Scene 2 vtable `0x82003008`), advancing phases
    `1..5 -> 6` when cvar `dwg3_skip_startup_logos` is enabled (default `true`).
  - Missing-thunk shim: `dwg3_Thunk825DFF00` appended via `Dwg3ImageInfo()` for the sole
    unregistered entry in guest function table `0x825F0300` (trampolines to `sub_82474B38`).
- **Live Voice Language mirror (`src/window_controls.h`):** Direct two-way mirror of DWG3's
  static `.bss` Audio Language byte at guest VA **`0x8267785A`** (`0x82677830 + 42`, `uint8_t`:
  `0 = English`, `1 = Japanese`), guarded by active `rex::Runtime` / executable module checks.
  Switches live without restart and persists on the next in-game save.
- **In-Game Recomp Menu (`src/recomp_menu_{state,layout,renderer,l10n}.h`):** 11 items across
  10 rows (`Pause | Restart | Quit Game`, `Fullscreen`, `Resolution`, `FOV`, `FPS Counter`,
  `VSync`, `Configure Controls`, `Voice Language`, `Language`, plus About info row) in 5
  languages (EN/FR/DE/IT/ES). Default host `present_fps = 0` lets guest 60 Hz VBlank pace
  natively (`kGuestOutputThreadImmediately` when VSync is off).
- **Runtime cvar config (`dwg3.toml` at root / `bin/dwg3.toml`):** Sets `gpu_plugin = "xenos"`,
  safe Xenia fast GPU defaults (`readback_memexport = false`, `clear_memory_page_state = false`,
  `execute_unclipped_draw_vs_on_cpu = true`, `direct_host_resolve = false`,
  `d3d12_submit_on_primary_buffer_end = false`), and dynamic VRAM-scaled texture cache limits.
  Distinct from codegen `config/dwg3.toml`.
- **Launcher/runtime IPC compatibility:** `launcher/` and `rexruntime.dll` communicate via
  `DWG2_RESTART_EVENT`, `DWG2_UPDATE_EVENT`, `DWG2_UPDATE_MODAL_EVENT`, `DWG2_RELEASE_VERSION`,
  `DWG2_LAUNCHER_PID`, `DWG2_GAME_DATA_ROOT`, and the `"DWG2.UpdatePrompt"` window property.

## Codegen & SDK Patch Invariants

- **Guest binary layout:** `REX_IMAGE_BASE = 0x82000000`, `REX_IMAGE_SIZE = 0xAE0000`,
  `REX_CODE_BASE = 0x82100000`, `REX_CODE_SIZE = 0x4E3D0C`.
- **74 reviewed SDK patches:** `63` in `src/*.patch` and `11` in `src/portable-sdk/*.patch`,
  exact-context unified diffs (`n=3`, LF) against pinned SDK `c94f5ebd...`.
- **`config/dwg3.toml`:** Enables all 6 register-localization flags (`*_as_local = true`),
  keeps `skip_lr = false` (required by `src/main.cpp` hooks inspecting `ctx.lr`), and defines
  **94** `[functions]` entries (`41` with `share_registers = true` for split stubs / VMX128
  helpers / `__chkstk`/`setjmp`/`longjmp`).
  - *Split-point rule:* An address `W` is a genuine swallowed head when referenced as a 32-bit
    pointer from data/code and the word at `W - 4` is an unconditional terminator (`blr`
    `0x4E800020` or `bctr` `0x4E800420`).
- **Any-code-region jump tables:** `detectJumpTable` validates targets against binary-derived
  `ctx.scan.codeRegions` (`allRegions`), never per-iteration `knownFunctions` snapshots (which
  depend on discovery order and cause nondeterministic truncation).
- **`lwzx` switch-key resolution (do not simplify away):**
  1. Compare `finalIndexReg`, not `indexReg` (table-base `addi`/`ori` stops `indexReg` tracing).
  2. Unscale through the `slwi`-pattern `rlwinm` source (`lwzxUnscaled`) so cases index `0..N-1`.
  3. Use first-write-wins `tableAddrReg` across all 4 table-address sites, including pending-LO
     staging (`lis` + `addi` split).
- **Nondeterministic TU partitioning:** Generated functions reshuffle across `dwg3_recomp.N.cpp`
  files between runs; compare codegen output by function content, never by file layout.

## Portable Capsule, Cache Key & Updater

- **Capsule assembly (`scripts/assemble-portable.py`):** Stages minimal x86_64 `llvm-mingw`,
  SDK + thirdparty headers, static libs, `libdwg3-host.a`, `dwg3_icon.res`,
  `dwg3-generator.exe`, runtime DLLs (`rexruntime.dll`, `rexgpu-xenos.dll`, `libc++.dll`,
  `libunwind.dll`), and `dwg3.toml`. Rejects absolute paths in flags and hashes all files +
  flags into `build.json` (`buildId`).
- **Player build cache (`launcher/PortableBuild.cs`):** Reuses codegen when `default.xex` +
  `codegen/` + `config/dwg3.toml` match, caches compiled `.obj` units keyed by toolchain, flags,
  `include/` + `headers/` path lists, `generated/*.h`, and `.d` dependencies, and stamps
  `bin/portable-build.txt` (`buildId`, `inputHash`, `dwg3.exe` hash).
- **Updater (`launcher/UpdateService.cs` + `scripts/apply-portable-update.ps1`):** Polls
  `Adeelshah001/DWG3Recomp` releases (GitHub-only, anonymous `sha256:` digest required),
  verifies USA/Europe `default.xex`, refuses reparse points, enforces an explicit allow-list
  with rollback on failure, and preserves `settings.ini`, `user-data/`, and `game-data/`.

## Build Paths

| Path | Output | Needs |
| :--- | :--- | :--- |
| **Path 1** (`build-launcher.ps1`) | `DWG3R.exe` (+ optional `UpdateProgress.exe`) | `.NET Framework 4.x` (`csc.exe`) |
| **Path 2** (`build-local.py`) | `dwg3.exe` + 4 runtime DLLs (`--engine-only` for DLLs) | Pinned SDK, `llvm-mingw`, extracted ISO |
| **Path 3** (`assemble-portable.py`) | `preparation/{tools.zip,build.json,package.json}` | Built SDK + `libdwg3-host.a` |

See [BUILDING.md](../BUILDING.md) for full commands.

## Toolchain & Debugging Gotchas

- `llvm-mingw` ships `ld.lld.exe` (no `lld-link.exe`); linker flags must be GNU-flavored
  (`-Wl,...` / `-fuse-ld=lld`).
- `-fms-extensions` is required for SEH `__try` in generated TUs; `src/main.cpp` provides
  plain `main()` forwarding to `wWinMain()` for UCRT `mainCRTStartup`.
- `rexruntime.dll` must link with `-Wl,--export-all-symbols` (otherwise `0xC0000139`).
- CMake outputs built archives/exes to `<sdk-patched>/out/win-amd64/`; `config/*.json` links
  `{sdk_build}/artifacts/*.lib` — stage the 11 archives after SDK rebuilds (see `BUILDING.md`).
- `prepare-portable-sdk.py` materializes 17 Windows thirdparty git pseudo-symlinks automatically
  and writes patched files using platform line endings (normalize CRLF/LF when diffing trees).
- Patch headers: line 1 (`--- a/...`) drives `build-local.py`'s overlay map; line 2
  (`+++ b/...`) drives `prepare-portable-sdk.py`.
- Expected harmless warnings in `build-local.py`: `"cannot verify sdk_source revision (no git
  metadata)"`, `"no compile_commands entry for src/ui/rex_app.cpp"`, and
  `d3d12_pipeline_cache.cpp.patch` (real TU is `pipeline_cache.cpp`, linked via `gpu-link.json`).
- Runtime logs rotate at ~5.24 MB under the same filename — judge stability by process liveness
  and `FATAL` scans, never by file size.

## Current Status & Open Technical Notes

- **Baseline:** `v1.0.0` published on `Adeelshah001/DWG3Recomp` (USA/Europe `4E4D0834`).
- **Queued work:** User in-game smoke test of `v1.0.0`; extracting Recomp Menu visual assets
  for custom user art edits and re-integration; optional `src/window_title.h` polish
  (`"Dynasty Warriors Gundam 2 Recomp"` -> DWG3) on next runtime rebuild.
- **Open technical hypotheses:**
  1. Recurring `Texture fetch constant ... invalid type!` warnings hit the cheap null-SRV
     fallback (log noise, not a perf bottleneck; investigate only if visual defects appear).
  2. `0x82176AD8` (`sub_8216C2E0` switch case 151) is an unregistered non-head word — add as a
     `config/dwg3.toml` `[functions]` split point if runtime dispatch ever hits it.
  3. `Stub XFileFsDeviceInformation!` / `IoDismountVolumeByFileHandle` warnings may matter only
     if DLC or extra storage paths are wired later.
