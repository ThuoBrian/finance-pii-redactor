"""Download the GLiNER name model once, so the app itself never goes online.

``run.bat`` and ``run.sh`` run this before every launch. When the files are
already on disk it makes no network request, so it is quick and works without
internet. ``app.py`` turns Hugging Face network access off, so a missing model
fails loudly there instead of being fetched mid-scan.

A first download shows one progress bar in megabytes instead of Hugging Face's
own bars, which stack up and garble in the Windows console. The bar measures
the files as they grow on disk, so the download uses plain HTTP: the Xet route
writes nothing until a file is complete. Windows already used plain HTTP
(huggingface_hub never installs hf_xet there), and turning Xet off also drops
its "hf_xet is not installed" warning.

Not imported by the app: run it as
``python -m finance_redactor.infrastructure.detection.fetch_models``.
"""

from __future__ import annotations

import json
import os
import threading
import warnings
from pathlib import Path

# Read by huggingface_hub once, when it is imported, so this comes first.
os.environ["HF_HUB_DISABLE_XET"] = "1"

from huggingface_hub import HfApi, constants, snapshot_download
from huggingface_hub.errors import LocalEntryNotFoundError
from huggingface_hub.file_download import repo_folder_name
from huggingface_hub.utils import disable_progress_bars, filter_repo_objects

from finance_redactor.config import Settings, current_settings

# GLiNER loads its tokenizer from a second repository by name. Only these small
# files are needed, not that repository's own (large) model weights.
_TOKENIZER_FILES = ["*.json", "*.model"]

_BAR_WIDTH = 30
_MB = 1024 * 1024


def _total_bytes(repo: str, revision: str | None, patterns: list[str] | None) -> int:
    info = HfApi().model_info(repo, revision=revision, files_metadata=True)
    sizes = {s.rfilename: s.size or 0 for s in info.siblings or []}
    wanted = filter_repo_objects(list(sizes), allow_patterns=patterns)
    return sum(sizes[name] for name in wanted)


def _bytes_on_disk(folder: Path) -> int:
    # Partial downloads sit in the same folder (blobs/*.incomplete); links into
    # snapshots/ are skipped so a finished file is not counted twice.
    try:
        files = [p for p in folder.rglob("*") if p.is_file() and not p.is_symlink()]
        return sum(p.stat().st_size for p in files)
    except OSError:  # a file moved while we looked; the next tick catches up
        return 0


def _bar(done: int, total: int) -> str:
    if total <= 0:
        return f"{done / _MB:,.0f} MB"
    done = min(done, total)
    filled = _BAR_WIDTH * done // total
    return (
        f"[{'#' * filled}{'-' * (_BAR_WIDTH - filled)}] {100 * done // total:3d}%"
        f"  {done / _MB:,.0f} of {total / _MB:,.0f} MB"
    )


def _download(
    repo: str, revision: str | None, patterns: list[str] | None, label: str
) -> str:
    total = _total_bytes(repo, revision, patterns)
    folder = Path(constants.HF_HUB_CACHE) / repo_folder_name(
        repo_id=repo, repo_type="model"
    )
    outcome: dict[str, str | BaseException] = {}

    def work() -> None:
        try:
            outcome["path"] = snapshot_download(
                repo, revision=revision, allow_patterns=patterns
            )
        except BaseException as exc:  # handed to the main thread below
            outcome["error"] = exc

    print(
        f"      Downloading the name model, {label} (one-time)."
        " Please leave this window open...",
        flush=True,
    )
    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    while thread.is_alive():
        print(f"\r      {_bar(_bytes_on_disk(folder), total)}", end="", flush=True)
        thread.join(0.5)
    if "error" in outcome:
        print(flush=True)
        raise outcome["error"]  # type: ignore[misc]
    print(f"\r      {_bar(total, total)}", flush=True)
    return str(outcome["path"])


def _cached_or_download(
    repo: str, revision: str | None, patterns: list[str] | None, label: str
) -> str:
    try:
        return snapshot_download(
            repo, revision=revision, allow_patterns=patterns, local_files_only=True
        )
    except LocalEntryNotFoundError:
        return _download(repo, revision, patterns, label)


def fetch(settings: Settings) -> None:
    """Make sure the pinned GLiNER model and its tokenizer are on disk."""
    if settings.gliner_model is None:
        return
    folder = _cached_or_download(
        settings.gliner_model, settings.gliner_revision, None, "part 1 of 2"
    )
    config = json.loads(
        (Path(folder) / "gliner_config.json").read_text(encoding="utf-8")
    )
    _cached_or_download(config["model_name"], None, _TOKENIZER_FILES, "part 2 of 2")


if __name__ == "__main__":
    # Without Windows Developer Mode the cache copies files instead of linking
    # them. That works fine; the warning about it only alarms people.
    warnings.filterwarnings(
        "ignore", message="`huggingface_hub` cache-system uses symlinks"
    )
    disable_progress_bars()
    fetch(current_settings())
