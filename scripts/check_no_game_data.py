#!/usr/bin/env python3
"""CI gate: reject game content, generated code, binaries and personal paths in the repository."""
from __future__ import annotations
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Fallback repo locations scanned when .git is absent.
SCOPED = ('src', 'scripts', 'config', 'docs', 'launcher', '.github', 'assets')
SCOPED_ROOT_FILES = (
    'README.md', 'BUILDING.md', 'AGENTS.md',
    '.gitignore', '.gitattributes',
    'settings.default.ini', 'dwg3.toml', 'toolchain.example.json',
    'LICENSE', 'THIRD_PARTY_LICENSE.txt', 'kofi-banner.png',
)

# Extensions and markers that indicate game content / generated artifacts / binaries
FORBIDDEN_SUFFIXES = {
    '.iso', '.xex', '.xexp', '.elf',
    '.pdb', '.obj', '.pch',
    '.exe', '.dll', '.lib', '.a', '.o',
    '.zip', '.7z', '.rar',
    '.pyc', '.res', '.log', '.lnk',
}
FORBIDDEN_SUBSTRINGS = (
    '_recomp.', '_funcs.', '_init.', '_register.',
)

BINARY_ASSET_SUFFIXES = ('.png', '.gif', '.ico', '.jpg', '.jpeg', '.webp')
ALLOWED_BINARY = frozenset({
    'src/dwg3.ico',
    'assets/logo.webp',
    'kofi-banner.png',
})

# Personal / absolute machine paths that must not appear in repo files
PERSONAL_PATH_PATTERN = re.compile(
    r'(C:[\\/]+Projects|C:[\\/]+Programs|C:[\\/]+Recomps|C:[\\/]+recomp-work|/mnt/c/|\\Users\\|/Users/|riser|AppData)',
    re.IGNORECASE,
)

# Allowlisted files that may contain personal-path patterns (docs/scripts defining detection rules)
ALLOWLIST = frozenset({
    'AGENTS.md',
    'scripts/check_no_game_data.py',
})


def is_forbidden_file(path: Path) -> str | None:
    name_lower = path.name.lower()
    for suf in FORBIDDEN_SUFFIXES:
        if name_lower.endswith(suf):
            return f'forbidden extension {suf}'
    for sub in FORBIDDEN_SUBSTRINGS:
        if sub in name_lower:
            return f'forbidden marker {sub}'
    if 'shader' in name_lower and not name_lower.endswith('.patch'):
        return 'forbidden shader file'
    if path.suffix.lower() in BINARY_ASSET_SUFFIXES:
        rel = path.relative_to(ROOT).as_posix()
        if rel not in ALLOWED_BINARY:
            return 'binary asset not in allowlist'
    return None


def scan_text_file(path: Path) -> list[tuple[int, str]]:
    """Return list of (line_number, offending_line) for personal paths."""
    try:
        text = path.read_text(encoding='utf-8', errors='replace')
    except Exception:
        return []
    hits = []
    for i, line in enumerate(text.splitlines(), 1):
        if PERSONAL_PATH_PATTERN.search(line):
            hits.append((i, line.strip()[:160]))
    return hits


def in_scope(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    parts = rel.parts
    if not parts or '__pycache__' in parts:
        return False
    if parts[0] in SCOPED:
        return True
    return len(parts) == 1 and rel.name in SCOPED_ROOT_FILES


def iter_repo_files() -> list[Path]:
    if (ROOT / '.git').exists():
        raw = subprocess.check_output(
            ['git', '-C', str(ROOT), 'ls-files', '--cached', '--others', '--exclude-standard', '-z'],
        )
        paths = []
        for entry in raw.split(b'\0'):
            if not entry:
                continue
            p = ROOT / entry.decode('utf-8', errors='surrogateescape')
            if p.is_file():
                paths.append(p)
        return paths
    return [
        p for p in ROOT.rglob('*')
        if p.is_file() and '.git' not in p.parts and in_scope(p)
    ]


def main() -> int:
    errors = 0
    for p in iter_repo_files():
        rel = p.relative_to(ROOT).as_posix()
        if rel in ALLOWLIST:
            continue

        reason = is_forbidden_file(p)
        if reason:
            print(f'ERROR: {rel}: {reason}')
            errors += 1
            continue

        if p.suffix.lower() in BINARY_ASSET_SUFFIXES:
            continue

        for line_no, line in scan_text_file(p):
            print(f'ERROR: {rel}:{line_no}: personal/absolute path detected: {line}')
            errors += 1

    if errors:
        print(f'\n{errors} violation(s) found. Repository must not contain game content, binaries, or personal paths.')
        return 1
    print('OK: no game content, binaries or personal paths detected.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
