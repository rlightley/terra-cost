from __future__ import annotations

from pathlib import Path


def discover_terraform_files(root: Path) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*.tf")
        if path.is_file() and ".terraform" not in path.parts and ".git" not in path.parts
    )