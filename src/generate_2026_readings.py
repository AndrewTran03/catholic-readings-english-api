"""Yearly generator script for 2026 English Catholic Mass readings (USCCB)."""

import argparse
from dataclasses import dataclass, field
from datetime import date
from typing import Dict

from src.scraper import REQUEST_DELAY, scrape_year


@dataclass
class CONSTANTS:
    YEAR = 2026
    URL_OVERRIDES: Dict[str, str] = field(
        default_factory=lambda: {
            "2026-05-09": "https://bible.usccb.org/bible/readings/050926",
            "2026-05-14": "https://bible.usccb.org/bible/readings/051426-Thursday",
            "2026-05-17": "https://bible.usccb.org/bible/readings/051726-Ascension",
            "2026-05-24": "https://bible.usccb.org/bible/readings/052426-Day",
            "2026-06-24": "https://bible.usccb.org/bible/readings/062426-Day",
            "2026-06-29": "https://bible.usccb.org/bible/readings/062926-Day",
            "2026-06-30": "https://bible.usccb.org/bible/readings/063026",
            "2026-08-01": "https://bible.usccb.org/bible/readings/080126",
            "2026-08-12": "https://bible.usccb.org/bible/readings/wednesday-nineteenth-week-ordinary-time",
            "2026-08-15": "https://bible.usccb.org/bible/readings/081526-Day",
            "2026-11-26": "https://bible.usccb.org/bible/readings/112626-Thanksgiving",
        }
    )


def main() -> None:
    constants = CONSTANTS()
    parser = argparse.ArgumentParser(description=f"Generate/update {CONSTANTS.YEAR} English Catholic readings.")
    parser.add_argument("--force", action="store_true", help="Re-scrape existing USCCB pages.")
    parser.add_argument("--delay", type=float, default=REQUEST_DELAY, help="Seconds between requests.")
    parser.add_argument("--start-date", type=str, default=None, help="Optional inclusive start ISO date (YYYY-MM-DD).")
    parser.add_argument("--end-date", type=str, default=None, help="Optional inclusive end ISO date (YYYY-MM-DD).")
    args = parser.parse_args()
    scrape_year(
        year=CONSTANTS.YEAR,
        force=args.force,
        delay=args.delay,
        start_date=date.fromisoformat(args.start_date) if args.start_date else None,
        end_date=date.fromisoformat(args.end_date) if args.end_date else None,
        url_overrides=constants.URL_OVERRIDES,
    )


if __name__ == "__main__":
    main()
