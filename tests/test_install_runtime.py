"""Regression: an installed pack must carry its complete runtime import closure."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
INSTALL_SCRIPT = REPO_ROOT / "scripts" / "install.sh"
IMPORT_TARGETS = ("src.pipeline", "scripts.translate_book")
SRC_MODULES = (
    "arabic.py", "book.py", "book_formats.py", "dictionary.py",
    "evaluation.py", "glossary.py", "pipeline.py",
)

BASE_ENV = {
    key: value for key, value in os.environ.items()
    if key not in {"PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP"}
}
BASE_ENV["PYTHONNOUSERSITE"] = "1"


def _installed_root(tmp_path: Path) -> Path:
    home, dest = tmp_path / "home", tmp_path / "dest"
    home.mkdir()
    dest.mkdir()
    proc = subprocess.run(
        ["bash", str(INSTALL_SCRIPT), "--host", "generic", "--dest", str(dest)],
        env={**BASE_ENV, "HOME": str(home)},
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    installed = dest / ".agents"
    assert installed.is_dir()
    return installed


def test_installer_copies_every_src_runtime_module(tmp_path: Path) -> None:
    installed = _installed_root(tmp_path)
    names = sorted(p.name for p in (installed / "src").glob("*.py"))
    assert names == sorted(SRC_MODULES), names


def test_installed_pack_imports_from_neutral_cwd(tmp_path: Path) -> None:
    installed = _installed_root(tmp_path)
    neutral = tmp_path / "neutral"
    neutral.mkdir()
    env = {**BASE_ENV, "PYTHONPATH": str(installed)}
    for module in IMPORT_TARGETS:
        proc = subprocess.run(
            [sys.executable, "-c", f"import {module}; print({module!r}, 'OK')"],
            env=env,
            cwd=str(neutral),
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, (
            f"import {module} failed from installed pack\n"
            f"stdout: {proc.stdout}\nstderr: {proc.stderr}"
        )
        assert "OK" in proc.stdout
