# Development Guide

Welcome to **`catholic-readings-english-api` (CREA)** — a free, static JSON REST API and GitHub Pages explorer for daily English Catholic Mass readings (NABRE) sourced from USCCB (`bible.usccb.org`).

> **Keep documentation in sync.** If you make a significant change to the architecture, workflows, paths, or conventions, update `DEVELOPMENT.md` and `AGENTS.md` in the same pull request.

---

## Project Overview

The repository is organized into four main areas:

- **`src/`** — Python USCCB scraper, HTML parser, liturgical season calculator, citation/URL overrides, data validator, yearly generator CLIs, and `pytest` unit tests.
- **`mappings/`** — Canonical 73-book Catholic Bible metadata (`bible_books.json`) mapping USCCB book names and aliases to USFM codes and Psalm numbering metadata.
- **`readings/`** — Generated static JSON API payloads organized by year and date (`<YYYY>/<MM-DD>.json`), plus the auto-generated coverage manifest (`index.json`).
- **`static/` & `index.html`** — Static GitHub Pages landing page and Live API Explorer powered by `readings/index.json` and daily JSON endpoints.
- **`.github/workflows/`** — GitHub Actions pipelines for CI checks and scheduled weekly reading syncs.

---

- **Python 3.12**
- **Dependencies** (pinned in `requirements.txt`): `requests`, `beautifulsoup4`, `pytest`, and `ruff`.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Common Commands

```bash
# Run yearly generators (skips already-cached dates unless --force is passed)
PYTHONPATH=. .venv/bin/python src/generate_2025_readings.py
PYTHONPATH=. .venv/bin/python src/generate_2026_readings.py
PYTHONPATH=. .venv/bin/python src/generate_2027_readings.py

# Format, lint, test, and validate
make fmt-check
make lint-check
make test
PYTHONPATH=. .venv/bin/python src/validate.py
```

---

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

---

## Coding Conventions

- **Version Tagging:** Use semantic versioning (`vMAJOR.MINOR.PATCH`) for tagged releases on `main` (`MAJOR` for breaking JSON schema changes, `MINOR` for new fields/years/features, `PATCH` for parser/override/bug fixes).
- **Formatting & Linting (`ruff`):**
  - Configured in `pyproject.toml` (`line-length = 120`, `quote-style = "double"`, `line-ending = "lf"`, 4-space indentation, lint rules `F`, `W`, `I`).
  - Run `make fmt` / `make fmt-check` and `make lint-check` before pushing.
- **File Naming:**
  - Python modules & tests: `snake_case.py` (`generate_<YYYY>_readings.py` for yearly scripts, `test_<module>.py` for tests).
  - Generated reading payloads: `readings/<YYYY>/<MM-DD>.json`.
  - Web assets & workflows: `kebab-case` (`front-page.html`, `update-readings.yml`).
- **Python Best Practices:**
  - Prefer explicit `is not None` / `is None` over `!= None` / `== None`.
  - Avoid ambiguous implicit truthy checks on optional values or collections.
  - Avoid `Any` in type annotations wherever concrete types are known.
  - Preserve existing docstrings, comments, and `overrides.json` entries unless intentionally fixing them.

---

## Data & Manifest Hygiene

- **Always validate after data or parser changes:** Run `PYTHONPATH=. python src/validate.py` whenever you modify `src/scraper.py`, `src/overrides.json`, `mappings/bible_books.json`, or any file under `readings/`.
- **Never hand-edit `readings/index.json`:** Regenerate it via `rebuild_index()` in `src/scraper.py` so it stays in sync with `readings/` on disk.
- **Keep `mappings/bible_books.json` canonical:** Maintain all 73 Catholic Bible books with unique USFM codes and `PSA` numbering metadata.

---

## Pull Request & Git Workflow

1. **Create a feature branch** — never push directly to `main`:
   - Branch naming: `catholic-readings-english-api-####` (or `catholic-readings-english-api-####-<short-slug>`)
2. **Verify locally before pushing:**
   - Run `make fmt-check`, `make lint-check`, `make test`, and `PYTHONPATH=. python src/validate.py`.
   - If you changed `static/` or `index.html`, verify the Live API Explorer in a browser and include screenshots in your PR.
3. **Open a Pull Request:**
   - **Title:** `[CREA-####] <feature title>`
   - **Description:** Briefly summarize all tasks completed in the PR.
   - Update `AGENTS.md`, `DEVELOPMENT.md`, and `README.md` if you added new yearly generators, workflows, or endpoints.
4. **Merge requirements:** Ensure all GitHub CI checks pass and obtain a PR approval before merging into `main`.
