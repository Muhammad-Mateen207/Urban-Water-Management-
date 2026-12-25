"""Cross-project checks for a local Git checkout."""

import hashlib
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_private_sources_are_excluded():
    paths = [f"docs/source/{name}" for _, name in source_manifest()]
    ignored = subprocess.check_output(
        ["git", "check-ignore", "--", *paths], cwd=ROOT, text=True,
    )
    assert ignored.splitlines() == paths
    assert subprocess.check_output(
        ["git", "ls-files", "--", "docs/source"], cwd=ROOT, text=True,
    ).splitlines() == ["docs/source/SHA256SUMS"]


def source_manifest():
    source = ROOT / "docs/source"
    lines = (source / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    return [line.split("  ", 1) for line in lines]


def test_research_sources_unchanged():
    source = ROOT / "docs/source"
    entries = source_manifest()
    if not any((source / name).exists() for _, name in entries):
        pytest.skip("Private course documents are absent from public checkouts")
    for digest, filename in entries:
        assert hashlib.sha256((source / filename).read_bytes()).hexdigest() == digest, filename


def test_project_layout():
    expected = {
        "backend/app": "domain simulation policies agents orchestration providers optimization validation research persistence api",
        "backend/tests": "fixtures unit integration research",
        "frontend/src": "city views api state components",
        "frontend": "tests public/assets",
        "data": "synthetic provenance",
        "experiments": "configs outputs analysis",
        "docs": "source",
    }
    for parent, names in expected.items():
        for name in names.split():
            path = ROOT / parent / name
            assert path.is_dir(), path


def test_git_excludes_private_and_generated_files():
    paths = [
        ".env", "backend/.env", "frontend/.env.local", ".tools/version",
        "backend/.venv/pyvenv.cfg", "frontend/node_modules/typescript/package.json",
        "backend/state.sqlite3", "experiments/outputs/run.json",
    ]
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", "--", *paths, ".env.example",
         "experiments/outputs/.gitkeep", "backend/uv.lock", "frontend/package-lock.json"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    assert result.stdout.splitlines() == paths
