"""Tests for the one-time GLiNER download run by run.bat / run.sh."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest
from huggingface_hub.errors import LocalEntryNotFoundError

from finance_redactor.config import DEFAULT_SETTINGS
from finance_redactor.infrastructure.detection import fetch_models


@pytest.fixture
def hub(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """Fake snapshot_download: ``hub.cached`` holds repos already on disk."""
    (tmp_path / "gliner_config.json").write_text(
        json.dumps({"model_name": "example/tokenizer"}), encoding="utf-8"
    )

    class Hub:
        cached: set[str] = set()
        downloads: list[tuple[str, str | None]] = []

    def snapshot_download(
        repo, revision=None, allow_patterns=None, local_files_only=False
    ):
        if local_files_only and repo not in Hub.cached:
            raise LocalEntryNotFoundError("not cached")
        if not local_files_only:
            Hub.downloads.append((repo, revision))
        return str(tmp_path)

    monkeypatch.setattr(fetch_models, "snapshot_download", snapshot_download)
    Hub.cached, Hub.downloads = set(), []
    return Hub


def test_nothing_is_fetched_when_gliner_is_off(hub) -> None:
    fetch_models.fetch(replace(DEFAULT_SETTINGS, gliner_model=None))

    assert hub.downloads == []


def test_cached_models_need_no_download(hub) -> None:
    hub.cached = {DEFAULT_SETTINGS.gliner_model, "example/tokenizer"}

    fetch_models.fetch(DEFAULT_SETTINGS)

    assert hub.downloads == []


def test_missing_models_download_the_pinned_revision(hub) -> None:
    fetch_models.fetch(DEFAULT_SETTINGS)

    assert hub.downloads == [
        (DEFAULT_SETTINGS.gliner_model, DEFAULT_SETTINGS.gliner_revision),
        ("example/tokenizer", None),
    ]
