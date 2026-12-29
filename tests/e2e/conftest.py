"""A live server for the browser tests: the real UI bundle and API, fake detection.

The app is served by uvicorn on a free local port with the committed bundle,
so the browser exercises exactly what users run. Detection is the fake from
``tests/presentation/api_fakes.py`` (made-up terms, no models to download),
while the Excel, Word and PDF services and the background jobs are real.
"""

from __future__ import annotations

import socket
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
import uvicorn

from finance_redactor.presentation.api import STATIC_DIR, build_api
from finance_redactor.presentation.jobs import JobStore
from tests.presentation.api_fakes import Fake


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


@pytest.fixture(scope="session")
def live_server(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    """Serve the app in a background thread; yield its base URL."""
    assert (STATIC_DIR / "index.html").is_file(), "Run `just web-build` first."
    fake = Fake(Path(tmp_path_factory.mktemp("master")), {"Staff": 2})
    # Real background threads, as in the app, not the inline runner the API
    # tests use: the UI's progress polling is part of what is under test.
    fake.jobs = JobStore()
    port = _free_port()
    config = uvicorn.Config(
        build_api(fake.context(), port=port),
        host="127.0.0.1",
        port=port,
        log_level="warning",
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        if time.monotonic() > deadline:
            raise RuntimeError("The test server did not start.")
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)
