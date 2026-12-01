"""Tests for app.py, the composition root."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def test_app_turns_hugging_face_network_access_off() -> None:
    """The model must come from disk; nothing may be fetched mid-scan.

    Runs in a fresh process: the setting only works if app.py sets it before
    anything imports huggingface_hub, and this test process already has.
    """
    check = (
        "import app, huggingface_hub.constants as c, transformers.utils.hub as t; "
        "print(c.HF_HUB_OFFLINE, t.is_offline_mode())"
    )
    out = subprocess.run(
        [sys.executable, "-c", check],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=True,
    )

    assert out.stdout.split() == ["True", "True"]
