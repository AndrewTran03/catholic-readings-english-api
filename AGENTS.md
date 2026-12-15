# AGENTS.md

> **Keep this file current.** If any future MR makes a significant change to the architecture, workflows, paths, or conventions, update this `AGENTS.md` file within that same MR so it accurately reflects the repository.

AI Agent Context for `catholic-readings-english-api` (CREA) — a free, static JSON REST API and GitHub Pages explorer for daily English Catholic Mass readings (NABRE) sourced from USCCB (`bible.usccb.org`), built with Python (`beautifulsoup4`, `curl_cffi`, `requests`, `pytest`, `ruff`) and vanilla HTML/CSS/JS.

## Context

The repository is organized into four main areas:

- **`src/`** — Python scraping, parsing, normalization, validation, yearly generator entrypoints, citation/URL overrides, and `pytest` unit tests (with sanitized HTML fixtures).
- **`mappings/`** — Canonical 73-book Catholic Bible metadata (`bible_books.json`) mapping USCCB book names/aliases to USFM codes and Psalm numbering metadata.
- **`readings/`** — Generated static JSON API payloads organized by year and date, plus an auto-generated coverage manifest (`index.json`).
- **`static/` & `index.html`** — Static GitHub Pages landing page and Live API Explorer powered by `readings/index.json` and daily JSON endpoints.
- **`.github/workflows/`** — GitHub Actions pipelines for CI checks and scheduled weekly reading syncs.

## Key Paths

| Path | Purpose |
|------|---------|
| `src/scraper.py` | Core USCCB scraper, HTML parser, season calculator, and manifest builder |
| `src/validate.py` | Validates `bible_books.json`, `readings/index.json`, and all daily JSONs |
| `src/overrides.json` | Declarative upstream USCCB citation and URL overrides |
| `src/generate_<YYYY>_readings.py` | Yearly generator CLI scripts (with year-specific URL overrides) |
| `src/tests/` | Unit tests (`test_scraper.py`) and sanitized USCCB HTML fixtures |
| `mappings/bible_books.json` | Canonical 73-book USCCB / USFM Bible mapping |
| `readings/index.json` | Auto-generated coverage manifest across all cached years |
| `readings/<YYYY>/<MM-DD>.json` | Daily Mass reading JSON payloads served via GitHub Pages |
| `index.html` | Root GitHub Pages entry point loading `static/front-page.html` |
| `static/` | Landing page markup (`front-page.html`), styles (`styles.css`), and explorer (`app.js`) |
| `pyproject.toml` | Ruff formatting/linting config and `pytest` markers/paths |
| `Makefile` | Developer shortcuts (`fmt`, `fmt-check`, `lint-check`, `test`, `clean`) |
| `requirements.txt` | Pinned Python runtime and development dependencies |
| `.github/workflows/ci.yml` | Automated format, lint, unit test, and validation checks |
| `.github/workflows/update-readings.yml` | Scheduled weekly sync PRs and annual new-year reminder issues |

## Coding Conventions

- **Version Tagging:** Use semantic versioning (`vMAJOR.MINOR.PATCH`) for tagged releases on `main` (increment `MAJOR` for breaking JSON schema changes, `MINOR` for new fields/years/features, and `PATCH` for parser/override/bug fixes).
- **Formatting & Linting (`ruff`):**
  - Configured in `pyproject.toml` (`line-length = 120`, `quote-style = "double"`, `line-ending = "lf"`, 4-space indentation, lint rules `F`, `W`, `I`).
  - Run `make fmt-check` (`ruff format --line-length=120 --no-cache --check`) and `make lint-check` (`ruff check`) before pushing.
- **File Naming Conventions:**
  - Python modules & tests: `snake_case.py` (`generate_<YYYY>_readings.py` for yearly scripts, `test_<module>.py` for tests).
  - Generated reading payloads: `readings/<YYYY>/<MM-DD>.json`.
  - Web assets & workflows: `kebab-case` (`front-page.html`, `update-readings.yml`).
- **Python & MR Expectations:**
  - Follow Ruff formatting and linting conventions with zero warnings or errors.
  - Use Python best practices: prefer explicit `is not None` / `is None` over `!= None` / `== None`, avoid ambiguous implicit truthy checks on optional values/collections, and avoid `Any` in type annotations wherever concrete types are known.
  - Verify functionality before opening/merging an MR: run `make test` (`pytest -m unit -vv -rA`) and `PYTHONPATH=. python src/validate.py` (and capture screenshots / manual UI checks when modifying `static/` or `index.html`).
  - Always develop on a feature branch (never push directly to `main`), ensure all CI branch checks pass, and obtain MR approval before merging into `main`.

## AI-Specific Guidance

- Always run `PYTHONPATH=. python src/validate.py` after modifying `src/scraper.py`, `src/overrides.json`, `mappings/bible_books.json`, or any file under `readings/`.
- Never hand-edit `readings/index.json`; regenerate it via `rebuild_index()` in `src/scraper.py` so it stays in sync with `readings/` on disk.
- Keep `mappings/bible_books.json` at exactly 73 canonical Catholic books with unique USFM codes and `PSA` numbering metadata.
- Preserve existing docstrings, comments, and `overrides.json` entries unless intentionally updating or fixing them.
- When adding a new yearly generator, workflow, or endpoint, update `AGENTS.md` and `README.md` in the same MR.

## Commit & MR Conventions

- **Branch Naming:** `catholic-readings-english-api-####` (or `catholic-readings-english-api-####-<short-slug>`)
- **MR Title:** `"[CREA-####] <feature title>"`
- **MR Description:** Briefly describe all tasks completed in that MR.
- **GitHub CI:** GitHub CI should run all jobs on every non-`main` branch push.
