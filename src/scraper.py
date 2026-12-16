"""Core English Catholic Mass readings scraper (USCCB bible.usccb.org).

Uses only `requests` and `beautifulsoup4` (no Playwright, SQL, or ORM dependencies).
"""

import argparse
import calendar
import json
import os
import random
import re
import time
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, NamedTuple, Optional, Sequence, Tuple
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup, Comment, NavigableString, Tag
from curl_cffi import requests
from curl_cffi.requests.exceptions import RequestException

PROJECT_ROOT = Path(__file__).resolve().parents[1]
READINGS_DIR = PROJECT_ROOT / "readings"
INDEX_FILE = READINGS_DIR / "index.json"
BIBLE_BOOKS_FILE = PROJECT_ROOT / "mappings" / "bible_books.json"
OVERRIDES_FILE = PROJECT_ROOT / "src" / "overrides.json"

USCCB_BASE = "https://bible.usccb.org/bible/readings"
API_BASE = "https://andrewtran03.github.io/catholic-readings-english-api"
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
ACCEPT = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"

US_EASTERN_TZ = ZoneInfo("America/New_York")
REQUEST_TIMEOUT = 20
REQUEST_DELAY = 1.5
MAX_RETRIES = 3
RATE_LIMIT_BACKOFF_SECONDS = 5
MAX_CONSECUTIVE_RATE_LIMITS = 5
MAX_CONSECUTIVE_404 = 15


class ReadingSlot(NamedTuple):
    reading: str
    reading_text: str
    psalm: str
    psalm_refrain: str
    psalm_text: str


# Maps Easter Vigil / regular reading slot (1..7) -> ReadingSlot keys.
READING_SLOTS: Dict[int, ReadingSlot] = {
    1: ReadingSlot("firstReading", "firstReadingText", "psalm", "psalmRefrain", "psalmText"),
    2: ReadingSlot("secondReading", "secondReadingText", "secondPsalm", "secondPsalmRefrain", "secondPsalmText"),
    3: ReadingSlot("thirdReading", "thirdReadingText", "thirdPsalm", "thirdPsalmRefrain", "thirdPsalmText"),
    4: ReadingSlot("fourthReading", "fourthReadingText", "fourthPsalm", "fourthPsalmRefrain", "fourthPsalmText"),
    5: ReadingSlot("fifthReading", "fifthReadingText", "fifthPsalm", "fifthPsalmRefrain", "fifthPsalmText"),
    6: ReadingSlot("sixthReading", "sixthReadingText", "sixthPsalm", "sixthPsalmRefrain", "sixthPsalmText"),
    7: ReadingSlot("seventhReading", "seventhReadingText", "seventhPsalm", "seventhPsalmRefrain", "seventhPsalmText"),
}
CITATION_FIELDS: Tuple[str, ...] = (
    "firstReading",
    "psalm",
    "secondReading",
    "secondPsalm",
    "thirdReading",
    "thirdPsalm",
    "fourthReading",
    "fourthPsalm",
    "fifthReading",
    "fifthPsalm",
    "sixthReading",
    "sixthPsalm",
    "seventhReading",
    "seventhPsalm",
    "epistle",
    "gospelAcclamation",
    "gospel",
)
PRIMARY_READING_KEYS: Tuple[str, ...] = tuple(READING_SLOTS[1]) + (
    READING_SLOTS[2].reading,
    READING_SLOTS[2].reading_text,
)
ADDITIONAL_READING_KEYS: Tuple[str, ...] = (
    (READING_SLOTS[2].psalm, READING_SLOTS[2].psalm_refrain, READING_SLOTS[2].psalm_text)
    + tuple(k for slot in range(3, 8) for k in READING_SLOTS[slot])
    + ("epistle", "epistleText")
)
CLOSING_READING_KEYS: Tuple[str, ...] = ("gospelAcclamation", "gospelAcclamationText", "gospel", "gospelText")
ROMAN_TO_INT: Dict[str, int] = {
    "I": 1,
    "1": 1,
    "FIRST": 1,
    "II": 2,
    "2": 2,
    "SECOND": 2,
    "III": 3,
    "3": 3,
    "THIRD": 3,
    "IV": 4,
    "4": 4,
    "FOURTH": 4,
    "V": 5,
    "5": 5,
    "FIFTH": 5,
    "VI": 6,
    "6": 6,
    "SIXTH": 6,
    "VII": 7,
    "7": 7,
    "SEVENTH": 7,
}

CF_PREFIX_RE = re.compile(r"^(?:cf\.|see|cf)\s+", re.I)
BOOK_TOKEN_RE = re.compile(r"^((?:[1-3]\s*)?[A-Za-z]+\.?)(?=\s*\d|\s*$)")
CHAPTER_SPLIT_RE = re.compile(r"\s+(?=\d)")
CHAPTER_NUM_RE = re.compile(r"(\d+)")
ESTHER_LETTER_RE = re.compile(r"^([A-Za-z ]+?)\s+[A-F]:\d+")
LECTIONARY_RE = re.compile(r"Lectionary\s*:\s*(.+)", re.I)

NUMBERED_READING_RE = re.compile(
    r"\b(?:Reading\s*(VII|VI|IV|III|II|I|V|[1-7])(?![IVX0-9])|"
    r"(First|Second|Third|Fourth|Fifth|Sixth|Seventh)\s+Reading)\b",
    re.I,
)
BARE_READING_RE = re.compile(r"^Reading\s*$", re.I)
EPISTLE_RE = re.compile(r"^Epistle\b", re.I)
PSALM_HEADER_RE = re.compile(r"^(?:Responsorial(?:\s+Psalm)?|Psalm)\b", re.I)
ACCL_HEADER_RE = re.compile(
    r"^(?:Alleluia|Verse\s+Before\s+the\s+Gospel|(?:Lenten\s+)?Gospel\s+Acclamation)\b",
    re.I,
)
INLINE_ACCL_RE = re.compile(
    r"^(?:(?:Verse\s+Before\s+the\s+Gospel|(?:Lenten\s+)?Gospel\s+Acclamation)(?:\s*[:.\-–]?\s*(.*))?|"
    r"Alleluia\s+(?=[^\n]*\d)(.*))$",
    re.I,
)
SEQUENCE_RE = re.compile(r"^Sequence\b", re.I)
PROCESSION_RE = re.compile(r"^Gospel\s+at\s+the\s+Procession\b", re.I)
GOSPEL_HEADER_RE = re.compile(r"^Gospel\b", re.I)
REFRAIN_LINE_RE = re.compile(r"^R[./]?\s+(?:\([^)]+\)\s*)?(.+)$")
ALT_MASS_HREF_RE = re.compile(r"/bible/readings/(\d{6})-([A-Za-z0-9_-]+)(?:\.cfm)?$", re.I)
DAY_MASS_LINK_RE = re.compile(
    r"(?:at\s+the\s+)?mass\s+(?:during|at)\s+the\s+day|^day$|thanksgiving|lord['’]s\s+supper|ascension",
    re.I,
)
INTERSTITIAL_TITLE_RE = re.compile(r"checking\s+connection|just\s+a\s+moment", re.I)
BLOCK_TAGS = ("p", "h2", "h3", "h4", "h5", "h6", "div", "blockquote", "li")


class USCCBRateLimitError(RuntimeError):
    """Raised when USCCB returns a rate-limit / connection-check interstitial page."""


def easter_sunday(year: int) -> date:
    """Compute Gregorian Easter Sunday using the Anonymous Gregorian Computus."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    ell = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ell) // 451
    month, day = divmod(h + ell - 7 * m + 114, 31)
    return date(year, month, day + 1)


def advent_start(year: int) -> date:
    """Compute the First Sunday of Advent (4th Sunday before Dec 25)."""
    christmas = date(year, 12, 25)
    days_since_sunday = (christmas.weekday() + 1) % 7 or 7
    fourth_sunday_advent = christmas - timedelta(days=days_since_sunday)
    return fourth_sunday_advent - timedelta(days=21)


def baptism_of_the_lord(year: int) -> date:
    """Compute the Feast of the Baptism of the Lord in the US Roman calendar.

    In the United States, Epiphany is celebrated on the Sunday between Jan 2 and Jan 8 inclusive.
    Baptism of the Lord is the following Sunday, unless Epiphany falls on Jan 7 or Jan 8, in which
    case Baptism of the Lord is celebrated on the immediately following Monday.
    """
    jan2 = date(year, 1, 2)
    days_until_sunday = (6 - jan2.weekday()) % 7
    epiphany = jan2 + timedelta(days=days_until_sunday)
    if epiphany.day >= 7:
        return epiphany + timedelta(days=1)
    return epiphany + timedelta(days=7)


def is_holy_week(target_date: date) -> bool:
    """Return True for Palm Sunday (Easter - 7) through Holy Saturday / Easter Vigil (Easter - 1)."""
    easter = easter_sunday(target_date.year)
    return (easter - timedelta(days=7)) <= target_date <= (easter - timedelta(days=1))


def liturgical_season(target_date: date, title: Optional[str] = None) -> str:
    """Determine the Roman Rite (US) liturgical season for `target_date`."""
    if is_holy_week(target_date):
        return "Holy Week"
    if title and "baptism of the lord" in title.lower():
        return "Christmas"

    year = target_date.year
    if target_date <= baptism_of_the_lord(year) or target_date >= date(year, 12, 25):
        return "Christmas"
    if target_date >= advent_start(year):
        return "Advent"

    easter = easter_sunday(year)
    ash_wednesday = easter - timedelta(days=46)
    pentecost = easter + timedelta(days=49)
    if ash_wednesday <= target_date < (easter - timedelta(days=7)):
        return "Lent"
    if easter <= target_date <= pentecost:
        return "Easter"
    return "Ordinary Time"


def clean_line(text: str) -> str:
    """Normalize whitespace, NBSPs, and punctuation spacing on a single line."""
    cleaned = re.sub(r"[ \t\r\u00a0]+", " ", text).strip()
    cleaned = re.sub(r"\s+([,.;:!?])", r"\1", cleaned)
    cleaned = re.sub(r"([“\"(\[{])\s+", r"\1", cleaned)
    cleaned = re.sub(r"\s+([”\")\]}])", r"\1", cleaned)
    return cleaned


@lru_cache(maxsize=1)
def load_book_indexes(path: Path = BIBLE_BOOKS_FILE) -> Dict[str, Dict[str, Any]]:
    """Load `mappings/bible_books.json` into a lookup dict keyed by normalized USCCB book aliases."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    usccb_map: Dict[str, Dict[str, Any]] = {}

    def key(token: str) -> str:
        return re.sub(r"\s+", " ", token.strip().rstrip(".")).casefold()

    for book in raw["books"]:
        usccb = book["usccb"]
        for alias in [usccb["name"], *usccb["aliases"]]:
            usccb_map[key(alias)] = book
            usccb_map[key(alias.replace(" ", ""))] = book

    return usccb_map


def resolve_book(citation: str, source: str = "usccb") -> Optional[Dict[str, Any]]:
    """Resolve a USCCB scripture citation's book name/abbreviation (including multi-word names)."""
    _ = source  # Kept for signature compatibility with validator & cross-repo tooling.
    text = CF_PREFIX_RE.sub("", clean_line(citation))
    if not text:
        return None
    idx = load_book_indexes()

    def lookup(raw_token: str) -> Optional[Dict[str, Any]]:
        token_key = re.sub(r"\s+", " ", raw_token.strip().rstrip(".")).casefold()
        return idx.get(token_key) or idx.get(token_key.replace(" ", ""))

    # First split before the first chapter digit (handles "Song of Songs 2:8-14",
    # "Acts of the Apostles 2:1-11", "1 Samuel 3:1-10", "Wisdom of Solomon 9:13-18").
    parts = CHAPTER_SPLIT_RE.split(text, maxsplit=1)
    if parts and (found := lookup(parts[0])) is not None:
        return found

    # Handle USCCB Esther additions like "Esther C:12" where chapter is a letter A-F.
    if m_est := ESTHER_LETTER_RE.match(text):
        if (found := lookup(m_est.group(1))) is not None:
            return found

    # Fallback for compact tokens with no space before chapter (e.g. "1Cor 13:1-8").
    if m := BOOK_TOKEN_RE.match(text):
        return lookup(m.group(1))
    return None


def book_and_chapter(citation: Optional[str], source: str = "usccb") -> Optional[Tuple[str, str]]:
    """Return `(USFM_CODE, chapter_str)` for cross-source reading alignment."""
    if not citation:
        return None
    book = resolve_book(citation, source=source)
    if not book:
        return None
    text = CF_PREFIX_RE.sub("", clean_line(citation))
    parts = CHAPTER_SPLIT_RE.split(text, maxsplit=1)
    remainder = parts[1] if len(parts) > 1 else re.sub(BOOK_TOKEN_RE, "", text, count=1)
    m = CHAPTER_NUM_RE.search(remainder)
    return (book["code"], m.group(1)) if m else None


def normalize_citation(raw: str) -> Optional[str]:
    """Clean a USCCB scripture citation string."""
    cleaned = clean_line(raw).lstrip(":-–— ").strip()
    if not cleaned:
        return None
    # Normalize "Cf. ..." / "See ..." prefix spacing while preserving canonical USCCB book names.
    if m := CF_PREFIX_RE.match(cleaned):
        prefix = m.group(0).strip()
        rest = cleaned[m.end() :].strip()
        norm_prefix = "Cf." if prefix.lower().startswith("cf") else prefix
        return f"{norm_prefix} {rest}".strip() if rest else None
    return cleaned


@lru_cache(maxsize=1)
def load_override_entries(path: Path = OVERRIDES_FILE) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    return list(raw.get("usccb", []))


@lru_cache(maxsize=1)
def load_url_overrides(path: Path = OVERRIDES_FILE) -> Dict[str, str]:
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {str(k): str(v) for k, v in (raw.get("urlOverrides") or {}).items()}


def liturgical_year_cycle(target_date: date) -> str:
    """Return the Sunday liturgical cycle letter ('A', 'B', or 'C') for `target_date`."""
    cycle_year = target_date.year + 1 if target_date >= advent_start(target_date.year) else target_date.year
    return ("C", "A", "B")[cycle_year % 3]


def usccb_url_for_date(target_date: date, url_overrides: Optional[Dict[str, str]] = None) -> str:
    """Return the canonical USCCB daily readings URL for `target_date` (respecting overrides)."""
    iso = target_date.isoformat()
    if url_overrides and (custom := url_overrides.get(iso)) is not None:
        return custom
    if (custom := load_url_overrides().get(iso)) is not None:
        return custom
    return f"{USCCB_BASE}/{target_date.strftime('%m%d%y')}.cfm"


def is_interstitial_html(html: str) -> bool:
    """Return True if `html` is a rate-limit/connection-check interstitial rather than a readings page."""
    soup = BeautifulSoup(html, "html.parser")
    title_tag = soup.find("title")
    if title_tag and INTERSTITIAL_TITLE_RE.search(title_tag.get_text(" ", strip=True)):
        return True
    if soup.select_one(".content-header") is None and soup.select_one(".b-lectionary") is None:
        return True
    return False


def _request_with_retry(
    session: requests.Session,
    method: str,
    url: str,
    retries: int = MAX_RETRIES,
    **kwargs: Any,
) -> Optional[requests.Response]:
    last_exc: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        try:
            res = session.request(method, url, timeout=REQUEST_TIMEOUT, **kwargs)
            if res.status_code == 404:
                return None
            if res.status_code in (403, 429):
                last_exc = USCCBRateLimitError(f"HTTP {res.status_code} ({url})")
                if attempt < retries:
                    wait_s = RATE_LIMIT_BACKOFF_SECONDS * attempt
                    print(f"  [Attempt {attempt}/{retries}] HTTP {res.status_code}, waiting {wait_s}s before retry...")
                    time.sleep(float(wait_s))
                    continue
                raise last_exc
            res.raise_for_status()
            res.encoding = res.encoding or "utf-8"
            if is_interstitial_html(res.text):
                raise USCCBRateLimitError(f"USCCB returned connection-check interstitial ({url})")
            return res
        except USCCBRateLimitError:
            raise
        except RequestException as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(float(2 * attempt))
    raise RuntimeError(f"Request failed after {retries} attempts ({url}): {last_exc}")


# ---------------------------------------------------------------------------
# USCCB HTML Parsing
# ---------------------------------------------------------------------------


def _append_inline_segments(parts: Sequence[str], lines: List[str]) -> None:
    for seg in "".join(parts).split("\n"):
        cleaned = clean_line(seg)
        if cleaned:
            lines.append(cleaned)


def _extract_node_lines(node: Tag) -> List[str]:
    """Extract cleaned lines from a block tag, preserving `<br>` line breaks and nested blocks."""
    if node.find(BLOCK_TAGS) is not None:
        lines: List[str] = []
        inline_parts: List[str] = []
        for child in node.children:
            if isinstance(child, Comment):
                continue
            if isinstance(child, NavigableString):
                inline_parts.append(str(child))
                continue
            if not isinstance(child, Tag) or child.name in ("script", "style", "audio"):
                continue
            if child.name in BLOCK_TAGS or child.find(BLOCK_TAGS) is not None:
                if inline_parts:
                    _append_inline_segments(inline_parts, lines)
                    inline_parts.clear()
                lines.extend(_extract_node_lines(child))
            elif child.name == "br":
                inline_parts.append("\n")
            else:
                for desc in child.descendants:
                    if isinstance(desc, Comment):
                        continue
                    if isinstance(desc, Tag) and desc.name == "br":
                        inline_parts.append("\n")
                    elif isinstance(desc, NavigableString):
                        if any(isinstance(p, Tag) and p.name in ("script", "style", "audio") for p in desc.parents):
                            continue
                        inline_parts.append(str(desc))
        if inline_parts:
            _append_inline_segments(inline_parts, lines)
        return lines

    parts: List[str] = []
    for desc in node.descendants:
        if isinstance(desc, Comment):
            continue
        if isinstance(desc, Tag) and desc.name == "br":
            parts.append("\n")
        elif isinstance(desc, NavigableString):
            if any(isinstance(p, Tag) and p.name in ("script", "style", "audio") for p in desc.parents):
                continue
            parts.append(str(desc))
    lines = []
    _append_inline_segments(parts, lines)
    return lines


def _extract_following_lines(header: Tag) -> List[str]:
    """Collect cleaned text lines from sibling tags after `header` up to the next `content-header`."""
    lines: List[str] = []
    for sib in header.next_siblings:
        if isinstance(sib, NavigableString):
            cleaned = clean_line(str(sib))
            if cleaned:
                lines.append(cleaned)
            continue
        if not isinstance(sib, Tag):
            continue
        classes = sib.get("class") or []
        if sib.name == "header" or "content-header" in classes:
            break
        if sib.name in ("script", "style", "audio"):
            continue
        if sib.find(class_="content-header"):
            break
        if sib.name in BLOCK_TAGS:
            lines.extend(_extract_node_lines(sib))
        else:
            cleaned = clean_line(sib.get_text(" "))
            if cleaned:
                lines.append(cleaned)
    return lines


def _split_inline_acclamation(lines: Sequence[str]) -> Tuple[List[str], Optional[str], List[str]]:
    """Split an un-wrapped `Verse Before the Gospel` / `Alleluia <cit>` section out of psalm body lines."""
    for idx, line in enumerate(lines):
        if m := INLINE_ACCL_RE.match(line):
            raw_cit = m.group(1) or m.group(2) or ""
            return list(lines[:idx]), normalize_citation(raw_cit), list(lines[idx + 1 :])
    return list(lines), None, []


def _parse_psalm_lines(lines: Sequence[str]) -> Tuple[Optional[str], Optional[str]]:
    """Extract `(psalmRefrain, psalmText)` from USCCB responsorial psalm body lines."""
    if not lines:
        return None, None
    refrain: Optional[str] = None
    for line in lines:
        if m := REFRAIN_LINE_RE.match(line):
            refrain = clean_line(m.group(1))
            break
    return refrain, "\n".join(lines).strip() or None


def _order_readings(fields: Dict[str, Any]) -> Dict[str, Any]:
    """Order a readings dictionary canonically, nesting slots 3..7 and epistle under `additionalReadings`."""
    nested = fields.get("additionalReadings") if isinstance(fields.get("additionalReadings"), dict) else {}
    additional = {
        k: nested[k] if k in nested else fields[k] for k in ADDITIONAL_READING_KEYS if k in nested or k in fields
    }
    ordered: Dict[str, Any] = {k: fields[k] for k in PRIMARY_READING_KEYS if k in fields}
    if additional:
        ordered["additionalReadings"] = additional
    for k in CLOSING_READING_KEYS:
        if k in fields:
            ordered[k] = fields[k]
    return ordered


def _extract_title_and_lectionary(soup: BeautifulSoup) -> Tuple[Optional[str], Optional[str]]:
    """Extract `(title, lectionary)` from `div.b-lectionary`."""
    lec_block = soup.select_one(".b-lectionary")
    if lec_block is None:
        return None, None

    title: Optional[str] = None
    h2 = lec_block.select_one("h2")
    if h2 is not None:
        title_lines = _extract_node_lines(h2)
        title = " - ".join(title_lines) if title_lines else None

    lectionary: Optional[str] = None
    for p in lec_block.select("p"):
        text = clean_line(p.get_text(" "))
        if m := LECTIONARY_RE.search(text):
            lectionary = clean_line(m.group(1)) or None
            break

    return title, lectionary


def _extract_body_text(header: Tag) -> Optional[str]:
    """Return the cleaned, newline-joined body text following a reading `<header>`."""
    body_lines = _extract_following_lines(header)
    return "\n".join(body_lines).strip() or None


def _parse_readings_from_soup(soup: BeautifulSoup) -> Dict[str, Any]:
    """Parse all `<header class="content-header">` reading sections in a USCCB page."""
    container = soup.select_one("div.b-verse") or soup
    headers = container.select(".content-header")
    if not headers:
        headers = soup.select(".content-header")

    fields: Dict[str, Any] = {}
    reading_slot = 1
    seen_epistle = False

    def assign_reading(cit_key: str, text_key: str, cit: Optional[str], hdr: Tag) -> None:
        if cit_key not in fields and text_key not in fields:
            if cit:
                fields[cit_key] = cit
            if body_text := _extract_body_text(hdr):
                fields[text_key] = body_text

    for hdr in headers:
        name_el = hdr.select_one(".name") or hdr.select_one("h3, h4, h2")
        addr_el = hdr.select_one(".address")
        name = clean_line(name_el.get_text(" ")) if name_el else ""
        raw_addr = clean_line(addr_el.get_text(" ")) if addr_el else ""
        cit = normalize_citation(raw_addr) if raw_addr else None

        if not name:
            continue
        if SEQUENCE_RE.match(name) or PROCESSION_RE.match(name):
            continue

        if m := NUMBERED_READING_RE.search(name):
            token = (m.group(1) or m.group(2) or "").upper()
            reading_slot = ROMAN_TO_INT[token]
            slot = READING_SLOTS[reading_slot]
            assign_reading(slot.reading, slot.reading_text, cit, hdr)
            continue

        if BARE_READING_RE.match(name):
            reading_slot = 1
            slot = READING_SLOTS[1]
            assign_reading(slot.reading, slot.reading_text, cit, hdr)
            continue

        if EPISTLE_RE.match(name):
            seen_epistle = True
            assign_reading("epistle", "epistleText", cit, hdr)
            continue

        if PSALM_HEADER_RE.match(name):
            body_lines = _extract_following_lines(hdr)
            if seen_epistle and "gospel" not in fields and "gospelAcclamationText" not in fields:
                if cit and "gospelAcclamation" not in fields:
                    fields["gospelAcclamation"] = cit
                if body_lines:
                    fields["gospelAcclamationText"] = "\n".join(body_lines).strip()
            else:
                psalm_body, inline_accl_cit, inline_accl_lines = _split_inline_acclamation(body_lines)
                slot = READING_SLOTS[reading_slot]
                if slot.psalm not in fields and slot.psalm_text not in fields:
                    if cit:
                        fields[slot.psalm] = cit
                    refrain, psalm_text = _parse_psalm_lines(psalm_body)
                    if refrain:
                        fields[slot.psalm_refrain] = refrain
                    if psalm_text:
                        fields[slot.psalm_text] = psalm_text
                if inline_accl_cit and "gospelAcclamation" not in fields:
                    fields["gospelAcclamation"] = inline_accl_cit
                if inline_accl_lines and "gospelAcclamationText" not in fields:
                    fields["gospelAcclamationText"] = "\n".join(inline_accl_lines).strip()
            continue

        if ACCL_HEADER_RE.match(name):
            body_lines = _extract_following_lines(hdr)
            if "gospelAcclamation" not in fields and cit:
                fields["gospelAcclamation"] = cit
            if "gospelAcclamationText" not in fields and body_lines:
                fields["gospelAcclamationText"] = "\n".join(body_lines).strip()
            continue

        if GOSPEL_HEADER_RE.match(name):
            assign_reading("gospel", "gospelText", cit, hdr)
            continue

    return _order_readings(fields)


def extract_day_mass_link(html: str, target_date: Optional[date] = None) -> Optional[str]:
    """Return the primary Day Mass or cycle-matched subpage URL from a USCCB landing page, if present."""
    soup = BeautifulSoup(html, "html.parser")
    date_code = target_date.strftime("%m%d%y") if target_date else None
    cycle = liturgical_year_cycle(target_date) if target_date else None
    cycle_re = re.compile(rf"\byear\s+{cycle}\b|-year{cycle}\b", re.I) if cycle else None

    cycle_fallback: Optional[str] = None
    for a in soup.select("a[href]"):
        href = str(a.get("href") or "").strip()
        clean_href = href.split("?", 1)[0].split("#", 1)[0].rstrip("/")
        if not clean_href or "/bible/readings/" not in clean_href.lower():
            if not clean_href.lower().endswith(".cfm"):
                continue
        if date_code and f"/{date_code}" not in clean_href and not clean_href.lower().startswith(date_code):
            # Ignore unrelated navigation links (e.g. previous/next day) when target_date is known.
            if re.search(r"/bible/readings/\d{6}", clean_href, re.I):
                continue
        text = clean_line(a.get_text(" "))
        if "-day" in clean_href.lower() or DAY_MASS_LINK_RE.search(text):
            return urljoin(f"{USCCB_BASE}/", clean_href)
        if cycle_re and cycle_fallback is None and (cycle_re.search(text) or cycle_re.search(clean_href)):
            cycle_fallback = urljoin(f"{USCCB_BASE}/", clean_href)
    return cycle_fallback


def extract_additional_mass_links(html: str, target_date: date) -> List[Tuple[str, str]]:
    """Extract same-date secondary Mass links (e.g., Vigil, Night, Dawn, Day) referenced on a USCCB page."""
    soup = BeautifulSoup(html, "html.parser")
    date_code = target_date.strftime("%m%d%y")
    seen: set[str] = set()
    results: List[Tuple[str, str]] = []

    for a in soup.select("a[href]"):
        href = str(a.get("href") or "").strip()
        m = ALT_MASS_HREF_RE.search(href)
        if not m or m.group(1) != date_code:
            continue
        full_url = urljoin(f"{USCCB_BASE}/", href)
        if full_url in seen:
            continue
        seen.add(full_url)
        label = clean_line(a.get_text(" ")) or m.group(2).replace("-", " ").title()
        results.append((label, full_url))
    return results


def parse_usccb_html(
    html: str,
    target_date: date,
    source_url: Optional[str] = None,
    apply_overrides: bool = True,
) -> Optional[Dict[str, Any]]:
    """Parse a USCCB `MMDDYY.cfm` HTML page into a daily reading JSON record."""
    if is_interstitial_html(html):
        return None

    soup = BeautifulSoup(html, "html.parser")
    title, lectionary = _extract_title_and_lectionary(soup)
    readings = _parse_readings_from_soup(soup)
    if not readings:
        return None

    # Apply declarative overrides and warn if an upstream page appears to have been fixed.
    iso_date = target_date.isoformat()
    if apply_overrides:
        for entry in load_override_entries():
            if str(entry.get("date")) != iso_date:
                continue
            ov_field = str(entry["field"])
            expected_raw = entry.get("expectedRaw")
            is_additional = ov_field in ADDITIONAL_READING_KEYS
            target = readings.setdefault("additionalReadings", {}) if is_additional else readings
            current_val = target.get(ov_field)
            if expected_raw is None and current_val is not None:
                print(f"  [WARN] Stale override {iso_date}.{ov_field}: upstream now has {current_val!r}")
            elif expected_raw is not None and current_val != normalize_citation(str(expected_raw)):
                if current_val and resolve_book(current_val, source="usccb") is not None:
                    print(
                        f"  [WARN] Stale override {iso_date}.{ov_field}: "
                        f"expected {expected_raw!r}, upstream now has {current_val!r}"
                    )
            target[ov_field] = normalize_citation(str(entry["override"])) or str(entry["override"])

    readings = _order_readings(readings)
    season = liturgical_season(target_date, title=title)
    link = source_url or usccb_url_for_date(target_date)

    record: Dict[str, Any] = {
        "date": iso_date,
        "monthDay": f"{target_date.month}/{target_date.day}",
        "season": season,
        "source": "usccb",
    }
    if title:
        record["title"] = title
    if lectionary:
        record["lectionary"] = lectionary
    record["readings"] = readings
    record["sourceLink"] = link
    record["apiEndpoint"] = f"{API_BASE}/readings/{target_date.year}/{target_date.month:02d}-{target_date.day:02d}.json"
    return record


# ---------------------------------------------------------------------------
# Persistence, Manifest, and Scraping Orchestration
# ---------------------------------------------------------------------------


def _write_json(path: Path, payload: Any) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") == serialized:
        return False
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(serialized, encoding="utf-8")
    os.replace(tmp, path)
    return True


def build_index_manifest(readings_dir: Path = READINGS_DIR) -> Dict[str, Any]:
    """Build the `readings/index.json` coverage manifest from files on disk."""
    years_summary: Dict[str, Any] = {}
    if readings_dir.exists():
        for y_dir in sorted(p for p in readings_dir.iterdir() if p.is_dir() and p.name.isdigit()):
            year = int(y_dir.name)
            entries = {
                date.fromisoformat(d["date"]): d
                for f in sorted(y_dir.glob("*.json"))
                for d in [json.loads(f.read_text(encoding="utf-8"))]
            }
            if not entries:
                continue
            dates = sorted(entries)
            sources: Dict[str, int] = {}
            for e in entries.values():
                sources[e["source"]] = sources.get(e["source"], 0) + 1
            expected = 366 if calendar.isleap(year) else 365
            gaps = [
                (dates[0] + timedelta(days=i)).isoformat()
                for i in range((dates[-1] - dates[0]).days + 1)
                if (dates[0] + timedelta(days=i)) not in entries
            ]
            years_summary[str(year)] = {
                "count": len(entries),
                "expectedDays": expected,
                "missingCount": expected - len(entries),
                "complete": len(entries) == expected,
                "firstDate": dates[0].isoformat(),
                "lastDate": dates[-1].isoformat(),
                "sources": dict(sorted(sources.items())),
                "gapDates": gaps,
            }

    return {
        "primarySource": f"{USCCB_BASE}/",
        "apiBaseUrl": API_BASE,
        "bookMappingsEndpoint": f"{API_BASE}/mappings/bible_books.json",
        "years": years_summary,
    }


def rebuild_index(readings_dir: Path = READINGS_DIR, index_file: Path = INDEX_FILE) -> Dict[str, Any]:
    manifest = build_index_manifest(readings_dir)
    _write_json(index_file, manifest)
    return manifest


def scrape_date(
    target_date: date,
    session: Optional[requests.Session] = None,
    delay: float = REQUEST_DELAY,
    fetch_additional_masses: bool = True,
    url_overrides: Optional[Dict[str, str]] = None,
) -> Optional[Dict[str, Any]]:
    """Fetch and parse a single USCCB daily readings page (and any same-date additional Mass pages)."""
    sess = session or requests.Session(impersonate="chrome")
    if session is None:
        sess.headers.update({"Accept": ACCEPT})
        try:
            sess.get("https://bible.usccb.org/daily-bible-reading", timeout=REQUEST_TIMEOUT)
        except Exception:
            pass

    url = usccb_url_for_date(target_date, url_overrides=url_overrides)
    res = _request_with_retry(sess, "GET", url)
    if res is None:
        return None
    record = parse_usccb_html(res.text, target_date, source_url=url)

    # Major solemnities (Christmas, Pentecost, Assumption, Holy Thursday, Thanksgiving, Ascension)
    # and Lent Scrutiny Sundays (Year A/B/C) often render a landing page with links to subpages.
    primary_url = url
    if record is None or not record["readings"].get("firstReading"):
        day_url = extract_day_mass_link(res.text, target_date=target_date)
        if day_url and day_url != url:
            time.sleep(delay)
            day_res = _request_with_retry(sess, "GET", day_url)
            if day_res is not None:
                day_rec = parse_usccb_html(day_res.text, target_date, source_url=day_url)
                if day_rec is not None:
                    record = day_rec
                    primary_url = day_url

    if record is None:
        return None

    if fetch_additional_masses:
        alt_links = extract_additional_mass_links(res.text, target_date)
        additional: List[Dict[str, Any]] = []
        for mass_name, alt_url in alt_links:
            if alt_url == primary_url:
                continue
            time.sleep(delay)
            try:
                alt_res = _request_with_retry(sess, "GET", alt_url, retries=1)
            except Exception as exc:
                print(f"  [WARN] Skipping additional Mass '{mass_name}' ({alt_url}): {exc}")
                continue
            if alt_res is None:
                continue
            alt_rec = parse_usccb_html(alt_res.text, target_date, source_url=alt_url, apply_overrides=False)
            if alt_rec and alt_rec["readings"].get("firstReading") and alt_rec["readings"].get("gospel"):
                additional.append({"name": mass_name, "readings": alt_rec["readings"]})
        if additional:
            record["additionalMasses"] = additional

    return record


IMPERSONATE_PROFILES = ("chrome", "safari", "edge")


def _new_session(profile_idx: int = 0, warmup: bool = True) -> requests.Session:
    profile = IMPERSONATE_PROFILES[profile_idx % len(IMPERSONATE_PROFILES)]
    session = requests.Session(impersonate=profile)
    if warmup:
        try:
            session.get("https://bible.usccb.org/daily-bible-reading", timeout=REQUEST_TIMEOUT)
        except Exception:
            pass
    return session


def scrape_year(
    year: int,
    force: bool = False,
    delay: float = REQUEST_DELAY,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    url_overrides: Optional[Dict[str, str]] = None,
    readings_dir: Path = READINGS_DIR,
    index_file: Path = INDEX_FILE,
) -> int:
    """Scrape all (or a sub-range of) USCCB daily readings for `year`, skipping cached dates unless `force=True`."""
    year_dir = readings_dir / str(year)
    expected = 366 if calendar.isleap(year) else 365
    first_day = start_date or date(year, 1, 1)
    last_day = end_date or date(year, 12, 31)

    # session = requests.Session(impersonate="chrome")
    # try:
    #     session.get("https://bible.usccb.org/daily-bible-reading", timeout=REQUEST_TIMEOUT)
    # except Exception:
    #     pass

    profile_idx = 0
    session = _new_session(profile_idx)

    written = 0
    consecutive_rate_limits = 0
    consecutive_404 = 0
    current = first_day
    print(f"[{year}] Scraping USCCB readings ({first_day} .. {last_day}, delay={delay}s)...")

    while current <= last_day:
        out_path = year_dir / f"{current.month:02d}-{current.day:02d}.json"
        if out_path.exists() and not force:
            current += timedelta(days=1)
            continue

        try:
            record = scrape_date(current, session=session, delay=delay, url_overrides=url_overrides)
            consecutive_rate_limits = 0
        except USCCBRateLimitError as exc:
            consecutive_rate_limits += 1
            print(f"  [RATE-LIMIT] {current}: {exc}")
            if consecutive_rate_limits >= MAX_CONSECUTIVE_RATE_LIMITS:
                print(
                    f"  Stopping after {consecutive_rate_limits} consecutive rate-limited dates "
                    "so you can resume later."
                )
                break
            # current += timedelta(days=1)
            # time.sleep(random.uniform(delay * 0.8, delay * 1.6))

            # Cool down and rotate to a fresh session so we don't reuse a flagged cookie/fingerprint
            cooldown = 30.0 * consecutive_rate_limits
            print(f"  Cooling down {cooldown:.0f}s and rotating session before retrying {current}...")
            time.sleep(cooldown)
            profile_idx += 1
            session = _new_session(profile_idx, warmup=False)
            continue
        except Exception as exc:
            print(f"  [WARN] Error on {current}: {exc}")
            current += timedelta(days=1)
            time.sleep(random.uniform(delay * 0.8, delay * 1.6))
            continue

        if record is None:
            consecutive_404 += 1
            print(f"  [SKIP] {current}: USCCB page unavailable or empty.")
            if consecutive_404 >= MAX_CONSECUTIVE_404:
                print(f"[{year}] Stopped at {current} after {consecutive_404} consecutive unavailable/404 dates.")
                break
        else:
            consecutive_404 = 0
            if _write_json(out_path, record):
                written += 1
                r = record["readings"]
                print(
                    f"  Saved {record['date']} ({record['season']} | {r.get('firstReading', '?')} | {r.get('gospel', '?')})"
                )

        current += timedelta(days=1)
        time.sleep(random.uniform(delay * 0.8, delay * 1.6))

    if written > 0 or not index_file.exists():
        rebuild_index(readings_dir, index_file)
    total_cached = len(list(year_dir.glob("*.json"))) if year_dir.exists() else 0
    print(f"[{year}] Done. Written/updated: {written} file(s); total cached: {total_cached}/{expected}.")
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape English Catholic Mass readings from USCCB.")
    parser.add_argument("--year", type=int, help="Calendar year to scrape (e.g. 2026).")
    parser.add_argument("--date", type=str, help="Single ISO date to scrape (YYYY-MM-DD).")
    parser.add_argument("--start-date", type=str, help="Optional inclusive start ISO date (YYYY-MM-DD).")
    parser.add_argument("--end-date", type=str, help="Optional inclusive end ISO date (YYYY-MM-DD).")
    parser.add_argument("--force", action="store_true", help="Re-scrape existing cached dates.")
    parser.add_argument("--delay", type=float, default=REQUEST_DELAY, help="Seconds between requests.")
    args = parser.parse_args()

    if args.date:
        target = date.fromisoformat(args.date)
        scrape_year(
            year=target.year,
            force=args.force,
            delay=args.delay,
            start_date=target,
            end_date=target,
        )
    elif args.year:
        scrape_year(
            year=args.year,
            force=args.force,
            delay=args.delay,
            start_date=date.fromisoformat(args.start_date) if args.start_date else None,
            end_date=date.fromisoformat(args.end_date) if args.end_date else None,
        )
    else:
        parser.error("Provide either --year or --date.")


if __name__ == "__main__":
    main()
