# Developer commands. Run `just` to list recipes (install: winget install
# Casey.Just). Without a system just, `uv run just` works too.
# End users don't need this - they use run.bat / run.sh.

set windows-shell := ["powershell.exe", "-NoLogo", "-Command"]

# Paths the lint and format recipes cover.
src := "app.py finance_redactor/ tests/ eval/"

default:
    @just --list

# Install runtime and dev dependencies from uv.lock
setup:
    uv sync --python 3.12
    uv run python -m finance_redactor.infrastructure.detection.fetch_models

# Ctrl+C makes the server exit non-zero; don't report that as a recipe failure.
# Start the app on localhost (serves the committed UI bundle)
[no-exit-message]
run:
    uv run python app.py

# Install the frontend's dependencies (needs Node; end users never do)
web-setup:
    npm --prefix frontend ci

# Rebuild the UI bundle into finance_redactor/presentation/static/ (commit it)
web-build:
    npm --prefix frontend run build

# Frontend type check and tests
web-test:
    npm --prefix frontend run typecheck
    npm --prefix frontend test

# UI dev server with hot reload on :5173; run `just run` alongside for the API
web-dev:
    npm --prefix frontend run dev

lint:
    uv run ruff check {{src}}

# Format code in place
fmt:
    uv run ruff format {{src}}

fmt-check:
    uv run ruff format --check {{src}}

typecheck:
    uv run mypy app.py finance_redactor/ eval/

# Tests with the 80% coverage gate
test:
    uv run pytest

# Upload, Review and Download in a real browser, per format. Uses the
# committed bundle, so run `just web-build` first if frontend/ changed.
# First time only: uv run playwright install chromium
e2e:
    uv run pytest tests/e2e -m e2e --no-cov

# Detection test harness: synthetic corpus through the real pipeline (slow)
eval *args:
    uv run python -m eval.run {{args}}

spell:
    uv run codespell

# Advisories pip-audit skips on purpose. transformers stays below 5 for GLiNER
# (pyproject.toml), and every advisory here is in code this app never runs:
# training (Trainer), the `transformers serve` server, checkpoint conversion
# scripts, remote model code and save_pretrained. The app only loads one
# pinned model, offline. Re-check each new one; drop these when GLiNER can
# use transformers 5.
# pillow (via rapidocr): CVE-2026-137940 is in ImageMath's integer divide,
# which neither rapidocr nor PyMuPDF calls. Drop it once pillow ships a fix.
audit_ignore := "--ignore-vuln CVE-2026-137940 --ignore-vuln PYSEC-2025-217 --ignore-vuln PYSEC-2026-2288 --ignore-vuln PYSEC-2026-2289 --ignore-vuln PYSEC-2026-2290 --ignore-vuln PYSEC-2026-3929 --ignore-vuln PYSEC-2026-4174 --ignore-vuln CVE-2026-145808"

# Known vulnerabilities in the locked Python and npm dependencies (needs internet)
audit:
    uv export --frozen --no-emit-project --all-groups --quiet -o build/audit-requirements.txt
    uv run --only-group dev pip-audit --disable-pip --require-hashes --progress-spinner off -r build/audit-requirements.txt {{audit_ignore}}
    npm --prefix frontend audit --audit-level=moderate

# Prose lint (needs Vale installed separately)
docs:
    vale README.md docs/ data/README.md

# Everything CI runs (.github/workflows/ci.yml calls this recipe)
check: lint fmt-check typecheck test spell
