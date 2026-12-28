> [!NOTE]
> **AI usage disclosure:** This recompilation project was developed using AI.

<p align="center">
  <img src="assets/logo.webp" alt="Dynasty Warriors: Gundam 3" width="700">
</p>
<p align="center"><strong>English</strong> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <a href="README.it.md">Italiano</a> · <a href="README.es.md">Español</a></p>
<p align="center">A Windows PC recompilation of Dynasty Warriors: Gundam 3.</p>
<p align="center"><a href="https://github.com/Adeelshah001/DWG3Recomp/releases/latest"><strong>Download the latest release</strong></a></p>
<p align="center"><a href="https://ko-fi.com/adeelshah"><img src="kofi-banner.png" alt="Support me on Ko-fi" width="300"></a></p>

## Features

- **Native Windows PC Recompilation:** Runs the retail USA/Europe Xbox 360 release (*Dynasty Warriors: Gundam 3*) natively on Windows via DirectX 12, targeting smooth 60 FPS gameplay with automatic startup logo skip.
- **In-Game Recomp Menu (5 Languages):** Open anytime with **L2**, **LT**, the **PS5 touchpad**, or **F1** in English, French, German, Italian, or Spanish, with **Pause / Resume**, **Restart**, **Quit Game**, display/performance toggles, and full control remapping.
- **Built-In Dual Audio (Live Switching):** Switch between **English** and **Japanese** voices directly from the Recomp Menu (live two-way mirror of the game's built-in Audio Language setting) — instant switching with no restart and no second disc image required.
- **5 Text Languages:** Switch both the game and Recomp Menu between **English, French, German, Italian, and Spanish** with automatic restart through `DWG3R.exe`.
- **HD Resolution Scaling & Display Options:** Live **720p / 1440p / 4K** scaling, persistent **Fullscreen** (`F11` / `Alt+Enter`), **VSync**, and a top-right **FPS Counter**.
- **Expanded Field of View (FOV):** Adjustable **Default (0%) to +100% FOV slider** (5% steps) with near-plane scaling so wider camera angles render cleanly without ground clipping.
- **Custom Controls:** Full **Keyboard, PlayStation, and Xbox** profile remapping with primary and alternate bindings plus per-profile stick deadzone (`0–50%`).
- **Self-Contained Launcher & Auto-Updates:** `DWG3R.exe` handles offline first-time ISO import and local build preparation (with incremental caching), desktop shortcut creation, local saves and settings preserved across updates, and automatic GitHub update checks on launch.

## Requirements

- Windows 10 or 11, 64-bit.
- An x86-64-v3 (AVX2) CPU and a DirectX 12-capable GPU.
- Your own legally obtained, original unmodified **USA/Europe *Dynasty Warriors: Gundam 3* Xbox 360 ISO** (Title ID `4E4D0834`) or extracted folder. Japanese (*Gundam Musou 3*), title-update, and modified images are not supported.
- A writable local folder with space for imported game data and temporary setup files.

No game files are included. No separate developer tools or SDK installation is required.

## Quick start

1. Download **DWG3Recomp.zip** from the [latest release](https://github.com/Adeelshah001/DWG3Recomp/releases/latest).
2. Extract the entire ZIP into a writable folder. Keep its contents together.
3. Optionally put your supported USA/Europe Xbox 360 ISO in the **game** folder, then run **DWG3R.exe**. If no supported ISO is found there, setup asks you to choose your ISO or extracted `default.xex`.
4. Allow the first-time import and preparation to finish. Later launches reuse the prepared game.
5. Press **L2**, **LT**, the **PS5 touchpad**, or **F1** to open the Recomp Menu (`F11` or `Alt+Enter` toggles fullscreen).

Save through the game's menus before quitting or restarting. Saves (`user-data`) and settings (`settings.ini`) stay in your local installation and are preserved across updates. `DWG3R.exe` automatically checks GitHub for newer releases on launch.

## Building from source

The launcher, host layer, build scripts, and SDK patches live in this repository. **No game content is included and none is ever needed in a checkout:** the title executable is generated locally on the machine that owns a supported ISO.

- [BUILDING.md](BUILDING.md) — prerequisites, pinned ReXGlue SDK, and the three build paths (launcher only, local runtime, portable preparation capsule).
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — how codegen, host hooks, the preparation cache, and the updater fit together.
- [AGENTS.md](AGENTS.md) — repository invariants and verification commands for AI coding assistants.

Keep your own legally obtained ISO outside Git. Never commit game data, generated title code, compiled objects, caches, saves, or logs.

## Contributing

Bug reports, fixes, and improvements are welcome. Keep all game content and generated files out of Git, preserve existing player saves and settings, verify your changes with the checks in [AGENTS.md](AGENTS.md), and state clearly what you tested on real hardware.

## License

This project's own source — the host layer, launcher, scripts, and SDK patches — is licensed under the **GNU General Public License v3.0**; see [LICENSE](LICENSE).

Built with [ReXGlue](https://github.com/rexglue/rexglue-sdk), based on [Xenia](https://github.com/xenia-project/xenia). Bundled third-party components keep their own licenses (BSD-3-Clause, MIT, LGPL, and others); see [license notices](THIRD_PARTY_LICENSE.txt). Those notices are not optional and apply to any build you distribute.

This is an unofficial fan project. The original game, logo, and trademarks belong to their respective rights holders. No rights to the original game content are granted by this project, and no game code, asset, or executable is distributed here.
