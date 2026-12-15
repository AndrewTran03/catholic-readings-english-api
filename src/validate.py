"""Validate `mappings/bible_books.json` and all generated reading JSON files under `readings/`."""

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.scraper import (
    ADDITIONAL_READING_KEYS,
    API_BASE,
    BIBLE_BOOKS_FILE,
    CITATION_FIELDS,
    INDEX_FILE,
    READING_SLOTS,
    READINGS_DIR,
    build_index_manifest,
    resolve_book,
)

VALID_SEASONS = {"Advent", "Christmas", "Lent", "Holy Week", "Easter", "Ordinary Time"}
VALID_SOURCES = {"usccb"}
BAD_SUFFIX_RE = re.compile(r"[,;\-–]$")
NON_BIBLICAL_ACCLAMATION_RE = re.compile(r"\bte\s+deum\b", re.I)


def validate_bible_books(path: Path = BIBLE_BOOKS_FILE) -> List[str]:
    if not path.exists():
        return [f"Missing {path}"]
    data = json.loads(path.read_text(encoding="utf-8"))
    books = data.get("books", [])
    errors: List[str] = []
    if len(books) != 73:
        errors.append(f"Expected 73 books, found {len(books)}")
    if len({b["code"] for b in books}) != len(books):
        errors.append("Duplicate USFM book code in bible_books.json")
    psa = next((b for b in books if b["code"] == "PSA"), None)
    if not psa or not psa.get("numberingSystem"):
        errors.append("PSA entry missing numberingSystem metadata")
    return errors


def _validate_citations(
    block: Dict[str, Any],
    fields_to_check: Tuple[str, ...],
    source: str,
    prefix: str,
    errors: List[str],
) -> None:
    for field in fields_to_check:
        val = block.get(field)
        if not val:
            continue
        if field == "gospelAcclamation" and NON_BIBLICAL_ACCLAMATION_RE.search(val):
            continue
        if not re.search(r"\d", val) or BAD_SUFFIX_RE.search(val):
            errors.append(f"Malformed {prefix}{field}: {val!r}")
        if resolve_book(val, source=source) is None:
            errors.append(f"Unknown Bible book in {prefix}{field}: {val!r}")


def _validate_readings_block(
    readings: Dict[str, Any],
    source: str,
    prefix: str,
    errors: List[str],
    warnings: List[str],
) -> None:
    for req in ("firstReading", "psalm", "gospel"):
        if not readings.get(req):
            errors.append(f"Missing {prefix}{req}")
    for opt in ("firstReadingText", "psalmRefrain", "psalmText", "gospelAcclamationText", "gospelText"):
        if not readings.get(opt):
            warnings.append(f"Missing {prefix}{opt}")
    if readings.get("secondReading") and not readings.get("secondReadingText"):
        warnings.append(f"Missing {prefix}secondReadingText")

    for field in ADDITIONAL_READING_KEYS:
        if field in readings:
            errors.append(f"{prefix}{field} must be nested under additionalReadings")

    top_citation_fields = tuple(f for f in CITATION_FIELDS if f not in ADDITIONAL_READING_KEYS)
    _validate_citations(readings, top_citation_fields, source, prefix, errors)

    additional = readings.get("additionalReadings")
    if additional is not None:
        if not isinstance(additional, dict):
            errors.append(f"{prefix}additionalReadings must be a JSON object")
            return
        add_prefix = f"{prefix}additionalReadings."
        add_citation_fields = tuple(f for f in CITATION_FIELDS if f in ADDITIONAL_READING_KEYS)
        _validate_citations(additional, add_citation_fields, source, add_prefix, errors)
        for slot_idx in range(3, 8):
            slot = READING_SLOTS[slot_idx]
            if additional.get(slot.reading):
                if not additional.get(slot.reading_text):
                    warnings.append(f"Missing text for {add_prefix}{slot.reading}")
                if not additional.get(slot.psalm):
                    errors.append(f"Missing {add_prefix}{slot.psalm} for {slot.reading}")
                if not additional.get(slot.psalm_refrain) or not additional.get(slot.psalm_text):
                    warnings.append(f"Missing refrain/text for {add_prefix}{slot.reading}")
        if additional.get("epistle") and not additional.get("epistleText"):
            warnings.append(f"Missing text for {add_prefix}epistle")


def validate_file(year: int, path: Path) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []
    data = json.loads(path.read_text(encoding="utf-8"))
    parsed_date = date.fromisoformat(data["date"])

    expected_name = f"{parsed_date.month:02d}-{parsed_date.day:02d}.json"
    if path.name != expected_name or parsed_date.year != year:
        errors.append(f"Filename/date mismatch: {path.name} vs {data['date']}")
    if data.get("monthDay") != f"{parsed_date.month}/{parsed_date.day}":
        errors.append(f"monthDay mismatch: {data.get('monthDay')}")
    if data.get("season") not in VALID_SEASONS:
        errors.append(f"Invalid season: {data.get('season')}")
    if data.get("source") not in VALID_SOURCES:
        errors.append(f"Invalid source: {data.get('source')}")
    if data.get("apiEndpoint") != f"{API_BASE}/readings/{year}/{expected_name}":
        errors.append(f"apiEndpoint mismatch: {data.get('apiEndpoint')}")
    if not data.get("title"):
        warnings.append("Missing title")
    if not data.get("lectionary"):
        warnings.append("Missing lectionary")

    source = data.get("source", "usccb")
    readings = data.get("readings") or {}
    _validate_readings_block(readings, source, "", errors, warnings)

    for idx, extra in enumerate(data.get("additionalMasses") or []):
        if not extra.get("name"):
            errors.append(f"additionalMasses[{idx}] missing name")
        _validate_readings_block(extra.get("readings") or {}, source, f"additionalMasses[{idx}].", errors, warnings)

    if parsed_date.weekday() == 6 and not readings.get("secondReading"):
        warnings.append("Sunday missing secondReading")
    return errors, warnings


def validate_index(readings_dir: Path = READINGS_DIR, index_file: Path = INDEX_FILE) -> List[str]:
    if not index_file.exists():
        return [f"Missing {index_file}"]
    actual = json.loads(index_file.read_text(encoding="utf-8"))
    expected = build_index_manifest(readings_dir)
    if actual != expected:
        return ["readings/index.json is out of sync with readings/ on disk (run generator or rebuild_index)"]
    return []


def main(year: Optional[int] = None) -> int:
    book_errors = validate_bible_books()
    if book_errors:
        print("bible_books.json errors:", book_errors, file=sys.stderr)
        return 1

    years = (
        [year]
        if year
        else (
            sorted(int(p.name) for p in READINGS_DIR.iterdir() if p.is_dir() and p.name.isdigit())
            if READINGS_DIR.exists()
            else []
        )
    )
    total, err_count, warn_count = 0, 0, 0
    for y in years:
        y_dir = READINGS_DIR / str(y)
        if not y_dir.exists():
            continue
        for f in sorted(y_dir.glob("*.json")):
            total += 1
            errs, warns = validate_file(y, f)
            if errs:
                err_count += 1
                print(f"ERROR {y}/{f.name}: {', '.join(errs)}")
            if warns:
                warn_count += 1
                print(f"WARN  {y}/{f.name}: {', '.join(warns)}")

    if year is None and (years or INDEX_FILE.exists()):
        index_errors = validate_index()
        if index_errors:
            err_count += len(index_errors)
            for err in index_errors:
                print(f"ERROR index.json: {err}")

    print(
        f"Validated bible_books.json (73 books), index.json, and {total} file(s) across {years}: "
        f"{err_count} error(s), {warn_count} warning(s)."
    )
    return 1 if err_count else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate mappings and generated English reading JSON files.")
    parser.add_argument("--year", type=int, default=None, help="Optional single year to validate (default: all).")
    sys.exit(main(parser.parse_args().year))
