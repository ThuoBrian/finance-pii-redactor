# Contributing

This covers the local dev loop for `finance_redactor`. For how to *use* the
app, see [README.md](README.md); for known issues, see
[docs/troubleshooting.md](docs/troubleshooting.md).

## Setup

Requires Python 3.12 or 3.13 and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/ThuoBrian/finance-pii-redactor.git
cd finance-pii-redactor
uv sync --python 3.12
uv run python -m finance_redactor.infrastructure.detection.fetch_models
```

The first line installs runtime and dev dependencies (`ruff`, `mypy`,
`pytest`, `codespell`, type stubs) from `uv.lock`, including the pinned
`en_core_web_lg` spaCy model. The second downloads the pinned GLiNER name
model (about 1.1 GB) once. The app never goes online, so it fails on the
first scan if this step was skipped. `just setup` runs both.

Common commands live in the `justfile`. Install [`just`](https://just.systems/)
once so you can call it directly:

```bash
winget install Casey.Just   # Windows
brew install just           # macOS
```

Run `just` to list the recipes. A copy of `just` also comes with the dev
dependencies, so `uv run just <recipe>` works without a system install (CI
uses that).

Run the app locally with:

```bash
just run
```

It serves the committed interface bundle, so Python is all you need. To work
on the interface itself you also need [Node.js](https://nodejs.org/) (LTS):

```bash
just web-setup   # install the frontend's packages (npm ci)
just web-dev     # hot-reloading UI on http://127.0.0.1:5173; keep `just run` going for the API
just web-test    # type check and Vitest
just web-build   # rebuild finance_redactor/presentation/static/ - commit the result
```

CI rebuilds the bundle and fails if it differs from the committed one, so run
`just web-build` and commit its output whenever `frontend/` changes.

## Before opening a PR

CI runs exactly this command (`.github/workflows/ci.yml` calls the
justfile's `check` recipe), so run it locally first:

```bash
just check
```

`just fmt` fixes formatting in place. If you'd rather not use
`just`, these are the underlying commands:

```bash
uv run ruff check app.py finance_redactor/ tests/ eval/
uv run ruff format --check app.py finance_redactor/ tests/ eval/
uv run mypy app.py finance_redactor/ eval/
uv run pytest
uv run codespell
```

Lint includes ruff's security rules (`S`). In app code, fix a finding
rather than silence it; a `# noqa: S...` needs a comment saying why the
code is safe.

`uv run ruff format` (without `--check`) will fix formatting in place.
`uv run pytest` enforces an 80% coverage floor on all of
`finance_redactor/`, the web API included (it is tested through FastAPI's
`TestClient`; see `tests/presentation/test_api*.py`).

If you changed `frontend/` or the web API, also run the browser tests. They
upload a made-up file in each format, untick a finding on Review, download
the result and check it. They need a browser, so they aren't part of
`just check`; CI runs them in their own job:

```bash
uv run playwright install chromium   # once
just e2e
```

If you changed detection (recognizers, thresholds, matching, the PDF or
OCR text path), run the detection harness before and after and put both
summaries in the PR. It's slow, so it isn't part of `just check`:

```bash
just eval                                   # on main: the baseline
just eval --baseline eval/results/<that file>.json   # on your branch
```

See [eval/README.md](eval/README.md) for what it measures.

If you changed `pyproject.toml`, `uv.lock` or `frontend/package-lock.json`,
check the locked packages for known vulnerabilities. CI's Security workflow
runs this on every PR and every Monday:

```bash
just audit
```

When it fails, update the package (`uv lock --upgrade-package <name>`, or
`npm --prefix frontend update <name>`). If no fixed version exists, or a
version cap such as `transformers<5` blocks it, read the advisory. If the
affected code is something this app never calls, add the ID to
`audit_ignore` in the justfile with a comment saying why, and remove it once
a fix can be installed. Two packages can't be audited: the CPU build of
torch (its `+cpu` version isn't on PyPI) and the spaCy model (installed from
a URL).

If you changed prose in `README.md`, `docs/`, or `data/README.md`, also run
[Vale](https://vale.sh/) (config in `.vale.ini`):

```bash
just docs
```

## Pull requests

Fill in `.github/PULL_REQUEST_TEMPLATE.md` — it prompts for which layer(s)
your change touches (domain / application / infrastructure / presentation),
deployment notes (e.g. "re-run `uv sync`", "set `FPR_MASTER_LIST_DIR`"), and
the same checklist above. Commit messages in this repo generally follow
`type: summary` (`feat:`, `fix:`, `docs:`, `refactor:`, `chore:`, `ci:`) —
match the existing style in `git log`.

**Never include real names, real master-list content, or any other
Confidential/Highly Confidential data in a commit, PR description, or
comment.** Use synthetic test data (see
[docs/user-testing.md](docs/user-testing.md#test-data)).

## Releasing

The installers download the latest GitHub release, not `main`, so a merge
reaches users only once it is released. To release version `X.Y.Z`:

1. On a branch, set `version = "X.Y.Z"` in `pyproject.toml`, run `uv lock`,
   and in `CHANGELOG.md` rename `[Unreleased]` to `[X.Y.Z] - <date>` above a
   new, empty `[Unreleased]`. Open a PR and merge it.
2. Tag the merge on `main` and push the tag:

   ```bash
   git checkout main && git pull
   git tag vX.Y.Z
   git push origin vX.Y.Z
   ```

The `Release` workflow (`.github/workflows/release.yml`) then publishes the
release, with that CHANGELOG section as its notes. It refuses a tag that
doesn't match `pyproject.toml` or has no CHANGELOG section. Use a patch
version (`0.2.1`) for fixes and a minor one (`0.3.0`) for new features.

## Where things live

- `finance_redactor/domain/` — pure business logic (pseudonymization, rules,
  fuzzy matching, custom words). No I/O, no web framework.
- `finance_redactor/application/` — use cases that orchestrate a redaction
  flow for one file format (`redact_excel.py`, `redact_pdf.py`,
  `redact_docx.py`).
- `finance_redactor/infrastructure/` — adapters: detection (Presidio/spaCy/GLiNER),
  document I/O (openpyxl/PyMuPDF/python-docx), and the master-list
  repository.
- `finance_redactor/presentation/` — the local web API (`api/`), the
  in-memory job store, request checks, presenters, and the built interface
  bundle (`static/`, generated; do not edit by hand).
- `frontend/` — the React + TypeScript source of the interface.
- `app.py` — the composition root: wires the adapters and serves the app.
- `tests/` — one test file per module, in folders that mirror the layers
  (`tests/domain/`, `tests/application/`, …). Cross-cutting tests
  (`test_config.py`, the layer guard, the PII guard) and `conftest.py` sit
  at the top.

For the layer rules, composition root and caching, see
[ARCHITECTURE.md](ARCHITECTURE.md).

## Maintainer

Brian Thuo, Systems Engineer — bthuo@poverty-action.org
