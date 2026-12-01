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
    monkeypatch.setattr(fetch_models, "_total_bytes", lambda *_: 2 * fetch_models._MB)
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


def test_download_shows_one_bar_in_megabytes(hub, capsys) -> None:
    fetch_models.fetch(DEFAULT_SETTINGS)

    out = capsys.readouterr().out
    assert "part 1 of 2" in out and "part 2 of 2" in out
    assert "100%  2 of 2 MB" in out


def test_a_failed_download_is_raised(hub, monkeypatch: pytest.MonkeyPatch) -> None:
    def offline(*_args, **kwargs):
        if kwargs.get("local_files_only"):
            raise LocalEntryNotFoundError("not cached")
        raise ConnectionError("no internet")

    monkeypatch.setattr(fetch_models, "snapshot_download", offline)

    with pytest.raises(ConnectionError):
        fetch_models.fetch(DEFAULT_SETTINGS)


def test_bar_counts_up_to_the_total_and_no_further() -> None:
    mb = fetch_models._MB
    assert fetch_models._bar(0, 4 * mb).endswith("  0%  0 of 4 MB")
    assert "#" * 15 + "-" * 15 in fetch_models._bar(2 * mb, 4 * mb)
    assert fetch_models._bar(9 * mb, 4 * mb).endswith("100%  4 of 4 MB")
    assert fetch_models._bar(3 * mb, 0) == "3 MB"


def test_bytes_on_disk_counts_partial_files(tmp_path: Path) -> None:
    (tmp_path / "blobs").mkdir()
    (tmp_path / "blobs" / "abc.incomplete").write_bytes(b"x" * 10)
    (tmp_path / "config.json").write_bytes(b"x" * 5)

    assert fetch_models._bytes_on_disk(tmp_path) == 15
    assert fetch_models._bytes_on_disk(tmp_path / "missing") == 0
