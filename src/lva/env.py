"""What a run ran on: library versions and hardware. No user names, host names or paths."""

from __future__ import annotations

import importlib.metadata
import os
import platform
import subprocess
from pathlib import Path
from typing import Any


def _version(package: str) -> str | None:
    try:
        return importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        return None


def _git_commit() -> str | None:
    """Commit of this project's checkout, with '+changes' when files are modified."""
    root = Path(__file__).resolve().parents[2]
    if not (root / ".git").exists():
        return None
    try:
        commit = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return commit + ("+changes" if dirty else "")


def describe_environment() -> dict[str, Any]:
    info: dict[str, Any] = {
        "python": platform.python_version(),
        "platform": platform.system().lower(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "code_commit": _git_commit(),
        "packages": {
            name: _version(name)
            for name in ("live-video-assistant", "av", "pillow", "torch", "transformers")
        },
    }
    try:
        import torch

        if torch.cuda.is_available():
            properties = torch.cuda.get_device_properties(0)
            info["gpu"] = {
                "name": properties.name,
                "memory_gb": round(properties.total_memory / 2**30, 1),
                "count": torch.cuda.device_count(),
            }
    except ImportError:
        pass
    return info
