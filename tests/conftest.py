"""Shared pytest fixtures for NEXCODE test suite."""

from __future__ import annotations

import os
from pathlib import Path

import pytest


@pytest.fixture
def tmp_data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    data_dir = tmp_path / "nexcode_data"
    data_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("NEXCODE_DATA_DIR", str(data_dir))
    return data_dir
