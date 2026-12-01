"""Download the GLiNER name model once, so the app itself never goes online.

``run.bat`` and ``run.sh`` run this before every launch. When the files are
already on disk it makes no network request, so it is quick and works without
internet. ``app.py`` turns Hugging Face network access off, so a missing model
fails loudly there instead of being fetched mid-scan.

Not imported by the app: run it as
``python -m finance_redactor.infrastructure.detection.fetch_models``.
"""

from __future__ import annotations

import json
from pathlib import Path

from huggingface_hub import snapshot_download
from huggingface_hub.errors import LocalEntryNotFoundError

from finance_redactor.config import Settings, current_settings

# GLiNER loads its tokenizer from a second repository by name. Only these small
# files are needed, not that repository's own (large) model weights.
_TOKENIZER_FILES = ["*.json", "*.model"]


def _cached_or_download(
    repo: str, revision: str | None, patterns: list[str] | None = None
) -> str:
    try:
        return snapshot_download(
            repo, revision=revision, allow_patterns=patterns, local_files_only=True
        )
    except LocalEntryNotFoundError:
        print(
            f"Downloading {repo} (one-time). Please leave this window open...",
            flush=True,
        )
        return snapshot_download(repo, revision=revision, allow_patterns=patterns)


def fetch(settings: Settings) -> None:
    """Make sure the pinned GLiNER model and its tokenizer are on disk."""
    if settings.gliner_model is None:
        return
    folder = _cached_or_download(settings.gliner_model, settings.gliner_revision)
    config = json.loads(
        (Path(folder) / "gliner_config.json").read_text(encoding="utf-8")
    )
    _cached_or_download(config["model_name"], None, _TOKENIZER_FILES)


if __name__ == "__main__":
    fetch(current_settings())
