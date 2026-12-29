"""Upload, Review and Download in a real browser, for each file format.

Each test unticks one finding on the Review step and checks the downloaded
file: the two names are gone and the unticked word is still there. That
proves the whole chain - the UI's requests, the API, the background job and
the rebuilt file - agrees on what the user chose. All names are made up.
"""

from __future__ import annotations

import io
from collections.abc import Callable
from pathlib import Path

import docx
import fitz
import openpyxl
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

# The fake detector (tests/presentation/api_fakes.py) flags all three; the
# test unticks the last one, a false positive.
NAMES = ("Jane Doe", "Acme Widgets")
FALSE_POSITIVE = "salaries"
LINES = [f"Paid to {NAMES[0]}", f"Supplier {NAMES[1]}", f"Monthly {FALSE_POSITIVE}"]


def _xlsx(path: Path) -> None:
    book = openpyxl.Workbook()
    sheet = book.active
    assert sheet is not None
    sheet.append(["Memo"])
    for line in LINES:
        sheet.append([line])
    book.save(path)


def _docx(path: Path) -> None:
    document = docx.Document()
    for line in LINES:
        document.add_paragraph(line)
    document.save(str(path))


def _pdf(path: Path) -> None:
    document = fitz.open()
    page = document.new_page()
    for index, line in enumerate(LINES):
        page.insert_text((72, 72 + 20 * index), line, fontsize=11)
    document.save(str(path))


def _xlsx_text(data: bytes) -> str:
    book = openpyxl.load_workbook(io.BytesIO(data))
    return "\n".join(
        str(cell)
        for sheet in book
        for row in sheet.iter_rows(values_only=True)
        for cell in row
        if cell is not None
    )


def _docx_text(data: bytes) -> str:
    return "\n".join(p.text for p in docx.Document(io.BytesIO(data)).paragraphs)


def _pdf_text(data: bytes) -> str:
    return "".join(page.get_text() for page in fitz.open(stream=data, filetype="pdf"))


FORMATS = {
    "excel": (".xlsx", _xlsx, _xlsx_text, "Download redacted workbook"),
    "word": (".docx", _docx, _docx_text, "Download redacted Word document"),
    "pdf": (".pdf", _pdf, _pdf_text, "Download redacted PDF"),
}


@pytest.mark.parametrize("kind", FORMATS)
def test_upload_review_download(
    kind: str, page: Page, live_server: str, tmp_path: Path
) -> None:
    suffix, build, read_text, download_label = FORMATS[kind]
    build_file: Callable[[Path], None] = build
    source = tmp_path / f"payments{suffix}"
    build_file(source)

    page.goto(live_server)
    page.get_by_label("Choose a file to redact").set_input_files(source)
    page.get_by_role("button", name="Redact with recommended settings").click()

    # Review: every term is found; keep the false positive.
    for term in (*NAMES, FALSE_POSITIVE):
        expect(page.get_by_label(f"Hide {term}")).to_be_checked(timeout=30_000)
    page.get_by_label(f"Hide {FALSE_POSITIVE}").uncheck()
    page.get_by_role("button", name="Apply changes (1)").click()
    continue_button = page.get_by_role("button", name="Continue to download")
    expect(continue_button).to_be_enabled(timeout=30_000)
    continue_button.click()

    with page.expect_download() as download_info:
        page.get_by_role("button", name=download_label).click()
    download = download_info.value
    assert download.suggested_filename.startswith("redacted-")
    assert download.suggested_filename.endswith(suffix)
    saved = tmp_path / download.suggested_filename
    download.save_as(saved)
    expect(page.get_by_text("Downloaded.").first).to_be_visible()

    text = read_text(saved.read_bytes())
    for name in NAMES:
        assert name not in text, f"{name!r} left in the {kind} download"
    assert FALSE_POSITIVE in text, "the unticked word was redacted anyway"
