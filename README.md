# `Catholic Readings English` API (`CREA`)

⭐️ `Front (Landing)` Page (🏡): [`https://andrewtran03.github.io/catholic-readings-english-api/`](https://andrewtran03.github.io/catholic-readings-english-api) ⭐️

Free static JSON REST API for daily English Catholic Mass readings hosted on GitHub Pages, inspired by [cpbjr/catholic-readings-api](https://github.com/cpbjr/catholic-readings-api) and [catholic-readings-vietnamese-api](https://github.com/AndrewTran03/catholic-readings-vietnamese-api), following the US Catholic (USCCB) liturgical calendar.

- **Primary source:** [USCCB (`bible.usccb.org`)](https://bible.usccb.org/daily-bible-reading) — official daily English Mass readings (NABRE), feast titles, Lectionary numbers, responsorial psalms (refrains + stanzas), and Gospel acclamations.
- **Coverage:** Full-year daily JSON files for **2025** (`365/365`) and **2026** (`365/365`), with yearly generator support for **2027+**.
- **Stack:** Python (`beautifulsoup4` + lightweight HTTP client — no Playwright or database tooling).

## Contributors (Built to Supplement the [`Mass-Handout`](https://github.com/thatswhatsimonsaid/MassHandout) Initiative)

- **Project Lead (and Ủy Viên `Ban Phụng Vụ`):** `Tr. Simon Nguyen`
- **Software Development (Technical):** `Tr. Andrew Tran` (**`Tech-Lead`**)
- **Consultants:**
  - **Ủy Viên `Ban Ơn Gọi`:** `Tr. Dan Dinh`
  - (And) All members of `Ban Chấp Hành Trung Ương (BCHTU) Ban Phụng Vụ`

## Endpoints

Base URL: `https://andrewtran03.github.io/catholic-readings-english-api/`

- **Daily readings:** `GET /readings/{YYYY}/{MM-DD}.json`
- **73-book mapping (USCCB / USFM, with `PSA` `numberingSystem`):** `GET /mappings/bible_books.json`
- **Coverage manifest:** `GET /readings/index.json`

### Example Response (`/readings/2026/01-01.json`)

```json
{
  "date": "2026-01-01",
  "monthDay": "1/1",
  "season": "Christmas",
  "source": "usccb",
  "title": "Solemnity of Mary, the Holy Mother of God - The Octave Day of the Nativity of the Lord",
  "lectionary": "18",
  "readings": {
    "firstReading": "Numbers 6:22-27",
    "firstReadingText": "The LORD said to Moses:\n“Speak to Aaron and his sons and tell them:\n...",
    "psalm": "Psalm 67:2-3, 5, 6, 8",
    "psalmRefrain": "May God bless us in his mercy.",
    "psalmText": "R. (2a) May God bless us in his mercy.\nMay God have pity on us and bless us;\n...",
    "secondReading": "Galatians 4:4-7",
    "secondReadingText": "Brothers and sisters:\nWhen the fullness of time had come, God sent his Son,\n...",
    "gospelAcclamation": "Hebrews 1:1-2",
    "gospelAcclamationText": "R. Alleluia, alleluia.\nIn the past God spoke to our ancestors through the prophets;\n...",
    "gospel": "Luke 2:16-21",
    "gospelText": "The shepherds went in haste to Bethlehem and found Mary and Joseph,\nand the infant lying in the manger.\n..."
  },
  "sourceLink": "https://bible.usccb.org/bible/readings/010126.cfm",
  "apiEndpoint": "https://andrewtran03.github.io/catholic-readings-english-api/readings/2026/01-01.json"
}
```

### Example Response: Holy Saturday / Easter Vigil (`/readings/2026/04-04.json`)

```json
{
  "date": "2026-04-04",
  "monthDay": "4/4",
  "season": "Holy Week",
  "source": "usccb",
  "title": "Holy Saturday At the Easter Vigil in the Holy Night of Easter",
  "lectionary": "41",
  "readings": {
    "firstReading": "Genesis 1:1—2:2",
    "firstReadingText": "In the beginning, when God created the heavens and the earth,\n...",
    "psalm": "Psalm 104:1-2, 5-6, 10, 12, 13-14, 24, 35",
    "psalmRefrain": "Lord, send out your Spirit, and renew the face of the earth.",
    "psalmText": "R. (30) Lord, send out your Spirit, and renew the face of the earth.\n...",
    "secondReading": "Genesis 22:1-18",
    "secondReadingText": "God put Abraham to the test.\n...",
    "additionalReadings": {
      "secondPsalm": "Psalm 16:5, 8, 9-10, 11",
      "secondPsalmRefrain": "You are my inheritance, O Lord.",
      "secondPsalmText": "R. (1) You are my inheritance, O Lord.\n...",
      "thirdReading": "Exodus 14:15—15:1",
      "thirdReadingText": "The LORD said to Moses, “Why are you crying out to me?\n...",
      "thirdPsalm": "Exodus 15:1-2, 3-4, 5-6, 17-18",
      "thirdPsalmRefrain": "Let us sing to the Lord; he has covered himself in glory.",
      "thirdPsalmText": "R. (1b) Let us sing to the Lord; he has covered himself in glory.\n...",
      "fourthReading": "Isaiah 54:5-14",
      "fourthReadingText": "The One who has become your husband is your Maker;\n...",
      "fourthPsalm": "Psalm 30:2, 4, 5-6, 11-12, 13",
      "fourthPsalmRefrain": "I will praise you, Lord, for you have rescued me.",
      "fourthPsalmText": "R. (2a) I will praise you, Lord, for you have rescued me.\n...",
      "fifthReading": "Isaiah 55:1-11",
      "fifthReadingText": "Thus says the LORD:\nAll you who are thirsty, come to the water!\n...",
      "fifthPsalm": "Isaiah 12:2-3, 4, 5-6",
      "fifthPsalmRefrain": "You will draw water joyfully from the springs of salvation.",
      "fifthPsalmText": "R. (3) You will draw water joyfully from the springs of salvation.\n...",
      "sixthReading": "Baruch 3:9-15, 32-4:4",
      "sixthReadingText": "Hear, O Israel, the commandments of life:\n...",
      "sixthPsalm": "Psalm 19:8, 9, 10, 11",
      "sixthPsalmRefrain": "Lord, you have the words of everlasting life.",
      "sixthPsalmText": "R. (John 6:68c) Lord, you have the words of everlasting life.\n...",
      "seventhReading": "Ezekiel 36:16-17a, 18-28",
      "seventhReadingText": "The word of the LORD came to me, saying:\n...",
      "seventhPsalm": "Psalm 42:3, 5; 43:3, 4",
      "seventhPsalmRefrain": "Like a deer that longs for running streams, my soul longs for you, my God.",
      "seventhPsalmText": "When baptism is celebrated.\nR. (42:2) Like a deer that longs for running streams, my soul longs for you, my God.\n...",
      "epistle": "Romans 6:3-11",
      "epistleText": "Brothers and sisters:\nAre you unaware that we who were baptized into Christ Jesus...\n..."
    },
    "gospelAcclamation": "Psalm 118:1-2, 16-17, 22-23",
    "gospelAcclamationText": "R. Alleluia, alleluia, alleluia.\n...",
    "gospel": "Matthew 28:1-10",
    "gospelText": "After the sabbath, as the first day of the week was dawning,\n..."
  },
  "sourceLink": "https://bible.usccb.org/bible/readings/040426.cfm",
  "apiEndpoint": "https://andrewtran03.github.io/catholic-readings-english-api/readings/2026/04-04.json"
}
```

### Special Liturgical Days & Formatting
- **Liturgical Season (`season`):** `"Advent" | "Christmas" | "Lent" | "Holy Week" | "Easter" | "Ordinary Time"`.
- **Holy Week** (Palm Sunday through Holy Saturday): labeled `"season": "Holy Week"`.
- **Holy Saturday / Easter Vigil** (e.g., `/readings/2026/04-04.json`): `readings.additionalReadings` nests `secondPsalm*`, `thirdReading`/`thirdReadingText`/`thirdPsalm*` through `seventhReading`/`seventhReadingText`/`seventhPsalm*`, and `epistle`/`epistleText`.
- **Full Reading Texts:** `firstReadingText`, `secondReadingText`, `gospelText` (and `additionalReadings.*Text` / `additionalMasses[].readings.*Text`) return a single `\n`-delimited string containing the full English NABRE Mass reading text from USCCB (excluding alternate/short-form options).
- **Multi-Mass Solemnities** (e.g., Christmas Eve/Day, Pentecost, Sts. Peter & Paul, Assumption, Ascension, Thanksgiving): primary Mass during the Day is stored in `readings`, and secondary Masses (Vigil, Night, Dawn) are captured in `additionalMasses[]` when linked on the day's page.
- **Bible Book Resolution:** All citations resolve against `mappings/bible_books.json` (73 Catholic canon books with USFM codes and Hebrew Psalm numbering metadata).

## Repository Layout

```text
├── .github/workflows/
│   ├── ci.yml                              # PR/push CI: ruff, pytest, validate.py
│   └── update-readings.yml                 # Weekly sync: runs src/generate_${YEAR}_readings.py (+ Nov reminder issue)
├── mappings/bible_books.json               # 73-book USCCB / USFM canonical Bible mapping
├── src/
│   ├── overrides.json                      # Verified upstream USCCB typo/URL overrides (checked for staleness)
│   ├── scraper.py                          # Core USCCB daily readings scraper, parser, and manifest builder
│   ├── generate_2025_readings.py           # 2025 yearly generator script
│   ├── generate_2026_readings.py           # 2026 yearly generator script (with non-standard USCCB URL overrides)
│   ├── generate_2027_readings.py           # 2027 yearly generator script
│   ├── validate.py                         # Validates bible_books.json, index.json, and all reading JSONs
│   └── tests/
│       ├── fixtures/                       # Real sanitized USCCB HTML snapshots
│       └── test_scraper.py                 # Unit & fixture tests
├── readings/                               # 2025/, 2026/, index.json
├── static/                                 # Front (Landing) page
│   ├── front-page.html
│   ├── styles.css
│   └── app.js
└── index.html
```

## Usage

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# Run yearly generators
PYTHONPATH=. .venv/bin/python src/generate_2025_readings.py
PYTHONPATH=. .venv/bin/python src/generate_2026_readings.py
PYTHONPATH=. .venv/bin/python src/generate_2027_readings.py

# Validate, format, lint, and test
PYTHONPATH=. .venv/bin/python src/validate.py
.venv/bin/ruff format --line-length=120 --no-cache --check
.venv/bin/ruff check
PYTHONPATH=. .venv/bin/pytest -v
```

## GitHub Actions & Annual Maintenance

- **CI (`.github/workflows/ci.yml`):** Runs `ruff`, `pytest`, and `src/validate.py` on every push and pull request.
- **Weekly Sync (`.github/workflows/update-readings.yml`):** Runs every Sunday at `06:00 UTC` (decoupled from lint/test so style checks never block data updates). Uses Linux `date -u +%Y` to run `src/generate_${CURRENT_YEAR}_readings.py` (and `src/generate_${NEXT_YEAR}_readings.py` if present), validates with `src/validate.py`, and opens (or updates) a pull request from `bot/sync-readings` → `main` whenever `readings/` changes.
- **Annual Reminder:** Starting in **November**, if `src/generate_${NEXT_YEAR}_readings.py` is missing, the workflow opens **one** GitHub Issue with steps to add the next year's generator. If `src/generate_${CURRENT_YEAR}_readings.py` is still missing on **January 1**, the workflow fails loudly as a safety net.

## License & Liturgical Text Notice

- **Code & Tooling:** Licensed under the [MIT License](LICENSE).
- **Liturgical Texts:** Scripture citations are facts, while English reading, responsorial psalm, Gospel acclamation, and Gospel texts (NABRE / *Lectionary for Mass for Use in the Dioceses of the United States*) are cached from [bible.usccb.org](https://bible.usccb.org/) solely for personal, educational, and parish ministry reference. Those texts are **not** covered by the MIT License and remain the property of their respective copyright holders (Confraternity of Christian Doctrine / USCCB); copyright holders may open an issue to request prompt removal.
