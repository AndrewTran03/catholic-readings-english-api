"""Yearly generator script for 2025 English Catholic Mass readings (USCCB)."""

import argparse
from dataclasses import dataclass, field
from datetime import date
from typing import Dict

from src.scraper import REQUEST_DELAY, scrape_year


@dataclass
class CONSTANTS:
    YEAR = 2025
    URL_OVERRIDES: Dict[str, str] = field(
        default_factory=lambda: {
            "2025-03-23": "https://bible.usccb.org/bible/readings/032325-YearC.cfm",
            "2025-03-30": "https://bible.usccb.org/bible/readings/033025-YearC.cfm",
            "2025-04-06": "https://bible.usccb.org/bible/readings/040625-YearC.cfm",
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
