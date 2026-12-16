"""Comprehensive unit tests covering USCCB HTML parsing, liturgical seasons, mappings, overrides, and validator."""

from datetime import date
from pathlib import Path

import pytest

from src.scraper import (
    MAX_CONSECUTIVE_404,
    USCCBRateLimitError,
    _request_with_retry,
    advent_start,
    baptism_of_the_lord,
    book_and_chapter,
    easter_sunday,
    extract_additional_mass_links,
    extract_day_mass_link,
    is_holy_week,
    is_interstitial_html,
    liturgical_season,
    liturgical_year_cycle,
    normalize_citation,
    parse_usccb_html,
    rebuild_index,
    resolve_book,
    scrape_date,
    scrape_year,
)
from src.validate import validate_bible_books, validate_file, validate_index

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _load_fixture(name: str) -> str:
    return (FIXTURES_DIR / name).read_text(encoding="utf-8")


@pytest.mark.unit()
def test_bible_books_mapping_and_multiword_usccb():
    assert validate_bible_books() == []

    psa = resolve_book("Psalm 67:2-3, 5, 6, 8", source="usccb")
    assert psa is not None and psa["code"] == "PSA"
    assert psa["numberingSystem"]["usccb"] == "hebrew"

    # Multi-word USCCB book names, numbered books, cf. prefix, and Esther additions
    assert resolve_book("Song of Songs 2:8-14", source="usccb")["code"] == "SNG"  # type: ignore[index]
    assert resolve_book("Acts of the Apostles 2:1-11", source="usccb")["code"] == "ACT"  # type: ignore[index]
    assert resolve_book("Wisdom of Solomon 9:13-18", source="usccb")["code"] == "WIS"  # type: ignore[index]
    assert resolve_book("1 Corinthians 13:1-8", source="usccb")["code"] == "1CO"  # type: ignore[index]
    assert resolve_book("Esther C:12", source="usccb")["code"] == "EST"  # type: ignore[index]
    assert resolve_book("Cf. John 14:6", source="usccb")["code"] == "JHN"  # type: ignore[index]
    assert resolve_book("Dt 30:15-20", source="usccb")["code"] == "DEU"  # type: ignore[index]

    assert book_and_chapter("Song of Songs 2:8-14") == ("SNG", "2")
    assert book_and_chapter("1 Samuel 3:1-10") == ("1SA", "3")
    assert normalize_citation("cf.  John 14:6 ") == "Cf. John 14:6"
    assert normalize_citation("  Numbers 6:22-27\u00a0") == "Numbers 6:22-27"


@pytest.mark.unit()
def test_liturgical_calendar_and_seasons():
    assert easter_sunday(2026) == date(2026, 4, 5)
    assert easter_sunday(2027) == date(2027, 3, 28)
    assert advent_start(2026) == date(2026, 11, 29)
    assert baptism_of_the_lord(2026) == date(2026, 1, 11)
    assert baptism_of_the_lord(2027) == date(2027, 1, 10)
    assert baptism_of_the_lord(2024) == date(2024, 1, 8)  # Epiphany on Jan 7 -> Baptism on Monday Jan 8

    assert is_holy_week(date(2026, 3, 28)) is False
    assert is_holy_week(date(2026, 3, 29)) is True  # Palm Sunday
    assert is_holy_week(date(2026, 4, 4)) is True  # Holy Saturday / Easter Vigil
    assert is_holy_week(date(2026, 4, 5)) is False  # Easter Sunday

    assert liturgical_season(date(2026, 1, 1)) == "Christmas"
    assert liturgical_season(date(2026, 1, 11)) == "Christmas"
    assert liturgical_season(date(2026, 1, 12)) == "Ordinary Time"
    assert liturgical_season(date(2026, 2, 18)) == "Lent"  # Ash Wednesday
    assert liturgical_season(date(2026, 3, 29)) == "Holy Week"
    assert liturgical_season(date(2026, 4, 5)) == "Easter"
    assert liturgical_season(date(2026, 5, 24)) == "Easter"  # Pentecost
    assert liturgical_season(date(2026, 5, 25)) == "Ordinary Time"
    assert liturgical_season(date(2026, 11, 29)) == "Advent"
    assert liturgical_season(date(2026, 12, 24)) == "Advent"
    assert liturgical_season(date(2026, 12, 25)) == "Christmas"


@pytest.mark.unit()
def test_fixture_solemnity_jan_1_2026():
    rec = parse_usccb_html(_load_fixture("usccb_010126.html"), date(2026, 1, 1))
    assert rec is not None
    assert rec["date"] == "2026-01-01"
    assert rec["monthDay"] == "1/1"
    assert rec["season"] == "Christmas"
    assert rec["source"] == "usccb"
    assert rec["title"] == "Solemnity of Mary, the Holy Mother of God - The Octave Day of the Nativity of the Lord"
    assert rec["lectionary"] == "18"
    assert rec["sourceLink"] == "https://bible.usccb.org/bible/readings/010126.cfm"
    assert rec["apiEndpoint"] == (
        "https://andrewtran03.github.io/catholic-readings-english-api/readings/2026/01-01.json"
    )

    r = rec["readings"]
    assert r["firstReading"] == "Numbers 6:22-27"
    assert r["firstReadingText"].startswith("The LORD said to Moses:")
    assert r["firstReadingText"].endswith("and I will bless them.”")
    assert "\n" in r["firstReadingText"]
    assert r["psalm"] == "Psalm 67:2-3, 5, 6, 8"
    assert r["psalmRefrain"] == "May God bless us in his mercy."
    assert r["psalmText"].startswith("R. (2a) May God bless us in his mercy.")
    assert r["secondReading"] == "Galatians 4:4-7"
    assert r["secondReadingText"].startswith("Brothers and sisters:")
    assert r["secondReadingText"].endswith("and if a son then also an heir, through God.")
    assert r["gospelAcclamation"] == "Hebrews 1:1-2"
    assert "In the past God spoke to our ancestors" in r["gospelAcclamationText"]
    assert r["gospel"] == "Luke 2:16-21"
    assert r["gospelText"].startswith("The shepherds went in haste to Bethlehem")
    assert r["gospelText"].endswith("before he was conceived in the womb.")
    assert list(r.keys()) == [
        "firstReading",
        "firstReadingText",
        "psalm",
        "psalmRefrain",
        "psalmText",
        "secondReading",
        "secondReadingText",
        "gospelAcclamation",
        "gospelAcclamationText",
        "gospel",
        "gospelText",
    ]


@pytest.mark.unit()
def test_palm_sunday_skips_procession_and_sequence_and_alternates():
    html = """
    <html><head><title>Palm Sunday</title></head><body>
    <div class="b-lectionary"><h2>Palm Sunday of the Lord's Passion</h2><p>Lectionary: 37</p></div>
    <div class="b-verse"><div class="innerblock">
      <header class="content-header"><h3 class="name">Gospel at the Procession</h3><p class="address"><a>Matthew 21:1-11</a></p></header>
      <p>When Jesus and the disciples drew near Jerusalem...</p>
      <header class="content-header"><h3 class="name">At the Mass - Reading I</h3><p class="address"><a>Isaiah 50:4-7</a></p></header>
      <p>The Lord GOD has given me a well-trained tongue...</p>
      <header class="content-header"><h3 class="name">Responsorial Psalm</h3><p class="address"><a>Psalm 22:8-9, 17-18, 19-20, 23-24</a></p></header>
      <p>R. (2a) <strong>My God, my God, why have you abandoned me?</strong><br>All who see me scoff at me.</p>
      <header class="content-header"><h3 class="name">Reading II</h3><p class="address"><a>Philippians 2:6-11</a></p></header>
      <p>Christ Jesus, though he was in the form of God...</p>
      <header class="content-header"><h3 class="name">Sequence</h3><p class="address"></p></header>
      <p>Optional sequence text should not pollute readings.</p>
      <header class="content-header"><h3 class="name">Verse Before the Gospel</h3><p class="address"><a>Philippians 2:8-9</a></p></header>
      <p>Christ became obedient to the point of death.</p>
      <header class="content-header"><h3 class="name">Gospel</h3><p class="address"><a>Matthew 26:14-27:66</a></p></header>
      <p>The Passion of our Lord Jesus Christ...</p>
      <header class="content-header"><h3 class="name">Gospel</h3><p class="address"><a>Matthew 27:11-54</a></p></header>
      <p>Short form alternate should not overwrite primary Gospel.</p>
    </div></div></body></html>
    """
    rec = parse_usccb_html(html, date(2026, 3, 29))
    assert rec is not None
    assert rec["season"] == "Holy Week"
    assert rec["title"] == "Palm Sunday of the Lord's Passion"
    assert rec["lectionary"] == "37"
    r = rec["readings"]
    assert r["firstReading"] == "Isaiah 50:4-7"
    assert r["firstReadingText"] == "The Lord GOD has given me a well-trained tongue..."
    assert "Jerusalem" not in r["firstReadingText"]
    assert r["psalmRefrain"] == "My God, my God, why have you abandoned me?"
    assert r["secondReading"] == "Philippians 2:6-11"
    assert r["secondReadingText"] == "Christ Jesus, though he was in the form of God..."
    assert "sequence" not in r["secondReadingText"].lower()
    assert r["gospelAcclamation"] == "Philippians 2:8-9"
    assert "sequence" not in r["gospelAcclamationText"].lower()
    assert r["gospel"] == "Matthew 26:14-27:66"
    assert r["gospelText"] == "The Passion of our Lord Jesus Christ..."
    assert "Short form alternate" not in r["gospelText"]


@pytest.mark.unit()
def test_easter_vigil_all_seven_readings_and_epistle():
    html = """
    <html><head><title>Easter Vigil</title></head><body>
    <div class="b-lectionary"><h2>The Easter Vigil in the Holy Night</h2><p>Lectionary: 41</p></div>
    <div class="b-verse"><div class="innerblock">
      <header class="content-header"><h3 class="name">Reading I</h3><p class="address"><a>Genesis 1:1-2:2</a></p></header><p>In the beginning...</p>
      <header class="content-header"><h3 class="name">Responsorial Psalm</h3><p class="address"><a>Psalm 104:1-2, 5-6</a></p></header><p>R. Lord, send out your Spirit.</p>
      <header class="content-header"><h3 class="name">Reading II</h3><p class="address"><a>Genesis 22:1-18</a></p></header><p>God put Abraham to the test...</p>
      <header class="content-header"><h3 class="name">Responsorial Psalm</h3><p class="address"><a>Psalm 16:5, 8, 9-10, 11</a></p></header><p>R. You are my inheritance, O Lord.</p>
      <header class="content-header"><h3 class="name">Reading III</h3><p class="address"><a>Exodus 14:15-15:1</a></p></header><p>The LORD said to Moses...</p>
      <header class="content-header"><h3 class="name">Responsorial Psalm</h3><p class="address"><a>Exodus 15:1-2, 3-4</a></p></header><p>R. Let us sing to the Lord.</p>
      <header class="content-header"><h3 class="name">Reading IV</h3><p class="address"><a>Isaiah 54:5-14</a></p></header><p>The One who has become your husband...</p>
      <header class="content-header"><h3 class="name">Responsorial Psalm</h3><p class="address"><a>Psalm 30:2, 4, 5-6</a></p></header><p>R. I will praise you, Lord.</p>
      <header class="content-header"><h3 class="name">Reading V</h3><p class="address"><a>Isaiah 55:1-11</a></p></header><p>Thus says the LORD...</p>
      <header class="content-header"><h3 class="name">Responsorial Psalm</h3><p class="address"><a>Isaiah 12:2-3, 4, 5-6</a></p></header><p>R. You will draw water joyfully.</p>
      <header class="content-header"><h3 class="name">Reading VI</h3><p class="address"><a>Baruch 3:9-15, 32-4:4</a></p></header><p>Hear, O Israel...</p>
      <header class="content-header"><h3 class="name">Responsorial Psalm</h3><p class="address"><a>Psalm 19:8, 9, 10, 11</a></p></header><p>R. Lord, you have the words.</p>
      <header class="content-header"><h3 class="name">Reading VII</h3><p class="address"><a>Ezekiel 36:16-17a, 18-28</a></p></header><p>The word of the LORD came to me...</p>
      <header class="content-header"><h3 class="name">Responsorial Psalm</h3><p class="address"><a>Psalm 42:3, 5; 43:3, 4</a></p></header><p>R. Like a deer that longs.</p>
      <header class="content-header"><h3 class="name">Epistle</h3><p class="address"><a>Romans 6:3-11</a></p></header><p>Brothers and sisters...</p>
      <header class="content-header"><h3 class="name">Responsorial Psalm</h3><p class="address"><a>Psalm 118:1-2, 16-17, 22-23</a></p></header><p>R. Alleluia, alleluia, alleluia.<br>Give thanks to the LORD.</p>
      <header class="content-header"><h3 class="name">Gospel</h3><p class="address"><a>Matthew 28:1-10</a></p></header><p>After the sabbath...</p>
    </div></div></body></html>
    """
    rec = parse_usccb_html(html, date(2026, 4, 4))
    assert rec is not None
    assert rec["season"] == "Holy Week"
    r = rec["readings"]
    assert r["firstReading"] == "Genesis 1:1-2:2"
    assert r["firstReadingText"] == "In the beginning..."
    assert r["secondReading"] == "Genesis 22:1-18"
    assert r["secondReadingText"] == "God put Abraham to the test..."
    add = r["additionalReadings"]
    assert add["secondPsalm"] == "Psalm 16:5, 8, 9-10, 11"
    assert add["thirdReading"] == "Exodus 14:15-15:1"
    assert add["thirdReadingText"] == "The LORD said to Moses..."
    assert add["fourthReading"] == "Isaiah 54:5-14"
    assert add["fourthReadingText"] == "The One who has become your husband..."
    assert add["fifthReading"] == "Isaiah 55:1-11"
    assert add["fifthReadingText"] == "Thus says the LORD..."
    assert add["sixthReading"] == "Baruch 3:9-15, 32-4:4"
    assert add["sixthReadingText"] == "Hear, O Israel..."
    assert add["seventhReading"] == "Ezekiel 36:16-17a, 18-28"
    assert add["seventhReadingText"] == "The word of the LORD came to me..."
    assert add["epistle"] == "Romans 6:3-11"
    assert add["epistleText"] == "Brothers and sisters..."
    assert (
        "secondPsalm" not in r
        and "thirdReading" not in r
        and "thirdReadingText" not in r
        and "epistle" not in r
        and "epistleText" not in r
    )
    assert list(r.keys()).index("additionalReadings") < list(r.keys()).index("gospelAcclamation")
    assert r["gospelAcclamation"] == "Psalm 118:1-2, 16-17, 22-23"
    assert "Give thanks to the LORD." in r["gospelAcclamationText"]
    assert r["gospel"] == "Matthew 28:1-10"
    assert r["gospelText"] == "After the sabbath..."


@pytest.mark.unit()
def test_interstitial_detection_and_additional_mass_links():
    interstitial = (
        "<html><head><title>Checking connection</title></head><body><div class='spinner'></div></body></html>"
    )
    assert is_interstitial_html(interstitial) is True
    assert parse_usccb_html(interstitial, date(2026, 1, 14)) is None

    multi_html = """
    <html><body>
      <a href="/bible/readings/122526-Vigil.cfm">Vigil Mass</a>
      <a href="/bible/readings/122526-Night.cfm">Mass During the Night</a>
      <a href="/bible/readings/122526-Dawn.cfm">Mass at Dawn</a>
      <a href="/bible/readings/122626.cfm">Next Day</a>
    </body></html>
    """
    links = extract_additional_mass_links(multi_html, date(2026, 12, 25))
    assert links == [
        ("Vigil Mass", "https://bible.usccb.org/bible/readings/122526-Vigil.cfm"),
        ("Mass During the Night", "https://bible.usccb.org/bible/readings/122526-Night.cfm"),
        ("Mass at Dawn", "https://bible.usccb.org/bible/readings/122526-Dawn.cfm"),
    ]
    landing_html = """
    <html><body>
      <a href="/bible/readings/122526-Vigil.cfm">Vigil Mass</a>
      <a href="/bible/readings/122526-Day.cfm">Mass During the Day</a>
    </body></html>
    """
    assert extract_day_mass_link(landing_html) == "https://bible.usccb.org/bible/readings/122526-Day.cfm"


@pytest.mark.unit()
def test_403_backoff_waits_5s_times_attempt(monkeypatch):
    sleeps: list[float] = []
    monkeypatch.setattr("src.scraper.time.sleep", lambda s: sleeps.append(s))

    class FakeResponse:
        def __init__(self, status_code: int, text: str = ""):
            self.status_code = status_code
            self.text = text
            self.encoding = "utf-8"

        def raise_for_status(self) -> None:
            if self.status_code >= 400:
                raise AssertionError(f"Unexpected raise_for_status on {self.status_code}")

    valid_html = _load_fixture("usccb_010126.html")
    responses = [FakeResponse(403), FakeResponse(403), FakeResponse(200, valid_html)]

    class FakeSession:
        def request(self, method: str, url: str, **kwargs):
            return responses.pop(0)

    res = _request_with_retry(FakeSession(), "GET", "https://bible.usccb.org/bible/readings/010126.cfm")  # type: ignore[arg-type]
    assert res is not None and res.status_code == 200
    assert sleeps == [5.0, 10.0]

    sleeps.clear()
    responses = [FakeResponse(403), FakeResponse(403), FakeResponse(403)]
    with pytest.raises(USCCBRateLimitError):
        _request_with_retry(FakeSession(), "GET", "https://bible.usccb.org/bible/readings/010326.cfm")  # type: ignore[arg-type]
    assert sleeps == [5.0, 10.0]


@pytest.mark.unit()
def test_validator_catches_errors_and_index_sync(tmp_path: Path):
    bad = tmp_path / "01-03.json"
    bad.write_text(
        '{"date":"2026-01-03","monthDay":"1/3","season":"Christmas","source":"usccb",'
        '"title":"Christmas Weekday","lectionary":"206",'
        '"readings":{"firstReading":"Sirarch 2:29-3,","psalm":"Psalm 98:1-4","psalmRefrain":"A",'
        '"psalmText":"R. A","gospelAcclamationText":"Alleluia.","gospel":"John 1:29-34"},'
        '"sourceLink":"https://bible.usccb.org/bible/readings/010326.cfm",'
        '"apiEndpoint":"https://andrewtran03.github.io/catholic-readings-english-api/readings/2026/01-03.json"}',
        encoding="utf-8",
    )
    errs, _ = validate_file(2026, bad)
    assert any("Unknown Bible book" in e for e in errs)
    assert any("Malformed firstReading" in e for e in errs)

    # Index consistency check catches stale index.json
    r_dir = tmp_path / "readings"
    y_dir = r_dir / "2026"
    y_dir.mkdir(parents=True)
    (y_dir / "01-01.json").write_text(
        '{"date":"2026-01-01","monthDay":"1/1","season":"Christmas","source":"usccb",'
        '"title":"Solemnity of Mary","lectionary":"18",'
        '"readings":{"firstReading":"Numbers 6:22-27","psalm":"Psalm 67:2-3","gospel":"Luke 2:16-21"},'
        '"sourceLink":"https://bible.usccb.org/bible/readings/010126.cfm",'
        '"apiEndpoint":"https://andrewtran03.github.io/catholic-readings-english-api/readings/2026/01-01.json"}',
        encoding="utf-8",
    )
    idx_file = r_dir / "index.json"
    rebuild_index(r_dir, idx_file)
    assert validate_index(r_dir, idx_file) == []
    idx_file.write_text('{"years": {}}', encoding="utf-8")
    assert validate_index(r_dir, idx_file) != []


@pytest.mark.unit()
def test_scrape_year_stops_after_max_consecutive_404(tmp_path: Path, monkeypatch):
    calls: list[date] = []
    monkeypatch.setattr("src.scraper._new_session", lambda *args, **kwargs: None)
    monkeypatch.setattr("src.scraper.time.sleep", lambda s: None)
    monkeypatch.setattr("src.scraper.scrape_date", lambda d, **kwargs: calls.append(d) or None)

    written = scrape_year(
        year=2027,
        delay=0.0,
        start_date=date(2027, 1, 1),
        end_date=date(2027, 2, 28),
        readings_dir=tmp_path / "readings",
        index_file=tmp_path / "readings" / "index.json",
    )
    assert written == 0
    assert len(calls) == MAX_CONSECUTIVE_404


@pytest.mark.unit()
def test_scrape_date_keeps_primary_record_when_additional_mass_fails(monkeypatch):
    monkeypatch.setattr("src.scraper.time.sleep", lambda s: None)
    landing_html = """
    <html><head><title>Holy Thursday</title></head><body>
    <div class="b-lectionary"><h2>Thursday of the Lord's Supper</h2></div>
    <a href="/bible/readings/040226-chrism.cfm">Chrism Mass</a>
    <a href="/bible/readings/040226-lords-supper.cfm">Evening Mass of the Lord's Supper</a>
    </body></html>
    """
    primary_html = _load_fixture("usccb_010126.html")

    class FakeResp:
        def __init__(self, text: str):
            self.text = text

    def fake_request(session, method, url, retries=3, **kwargs):
        if url.endswith("040226.cfm"):
            return FakeResp(landing_html)
        if url.endswith("040226-lords-supper.cfm"):
            return FakeResp(primary_html)
        if url.endswith("040226-chrism.cfm"):
            raise USCCBRateLimitError(f"HTTP 403 ({url})")
        return None

    monkeypatch.setattr("src.scraper._request_with_retry", fake_request)
    rec = scrape_date(date(2026, 4, 2), session=object(), delay=0.0)  # type: ignore[arg-type]
    assert rec is not None
    assert rec["date"] == "2026-04-02"
    assert rec["readings"]["firstReading"] == "Numbers 6:22-27"
    assert "additionalMasses" not in rec


@pytest.mark.unit()
def test_refrain_variants_bare_psalm_overrides_and_404_suffix_fallback(monkeypatch, tmp_path: Path):
    # Bare "Psalm" header + "R/" refrain + "Lenten Gospel Acclamation" + 2025-02-27 Sirarch override
    html = """
    <html><head><title>Weekday</title></head><body>
    <div class="b-lectionary"><h2>Thursday of the Seventh Week in Ordinary Time</h2><p>Lectionary: 344</p></div>
    <div class="b-verse"><div class="innerblock">
      <header class="content-header"><h3 class="name">Reading I</h3><p class="address"><a>Sirarch 5:1-8</a></p></header>
      <p>Rely not on your wealth...</p>
      <header class="content-header"><h3 class="name">Responsorial</h3><p class="address"><a>Psalm 1:1-4, 6</a></p></header>
      <p>R/ (40:5a) <strong>Blessed are they who hope in the Lord.</strong><br>Blessed the man...</p>
      <div class="content-header"><h4 class="name">Verse Before the Gospel</h4><p class="address"><a>See Te Deum</a></p></div>
      <p>R. Praise to you, Lord Jesus Christ.</p>
      <header class="content-header"><h3 class="name">Gospel</h3><p class="address"><a>Mark 9:41-50</a></p></header>
      <p>Jesus said to his disciples...</p>
    </div></div></body></html>
    """
    rec = parse_usccb_html(html, date(2025, 2, 27))
    assert rec is not None
    r = rec["readings"]
    assert r["firstReading"] == "Sirach 5:1-8"
    assert r["psalm"] == "Psalm 1:1-4, 6"
    assert r["psalmRefrain"] == "Blessed are they who hope in the Lord."
    assert r["gospelAcclamation"] == "See Te Deum"
    assert "Praise to you" in r["gospelAcclamationText"]

    # Validate accepts "See Te Deum" on gospelAcclamation
    out_file = tmp_path / "02-27.json"
    import json

    out_file.write_text(json.dumps(rec), encoding="utf-8")
    errs, warns = validate_file(2025, out_file)
    assert errs == []
    assert warns == []

    # Year C Lent Scrutiny landing page selection
    assert liturgical_year_cycle(date(2025, 3, 23)) == "C"
    assert liturgical_year_cycle(date(2026, 3, 22)) == "A"
    assert liturgical_year_cycle(date(2027, 3, 7)) == "B"
    lent_landing = """
    <html><body>
      <a href="/bible/readings/032325-YearA.cfm">Third Sunday of Lent - Year A</a>
      <a href="/bible/readings/032325-YearC.cfm">Third Sunday of Lent - Year C</a>
    </body></html>
    """
    assert (
        extract_day_mass_link(lent_landing, target_date=date(2025, 3, 23))
        == "https://bible.usccb.org/bible/readings/032325-YearC.cfm"
    )

    # Explicit url_overrides passed by argument (e.g. 2026 dates published without `.cfm`)
    monkeypatch.setattr("src.scraper.time.sleep", lambda s: None)
    primary_html = _load_fixture("usccb_010126.html")

    class FakeResp:
        def __init__(self, text: str):
            self.text = text

    def fake_req(session, method, url, retries=3, **kwargs):
        if url == "https://bible.usccb.org/bible/readings/050926":
            return FakeResp(primary_html)
        return None

    monkeypatch.setattr("src.scraper._request_with_retry", fake_req)
    rec_override = scrape_date(
        date(2026, 5, 9),
        session=object(),  # type: ignore[arg-type]
        delay=0.0,
        fetch_additional_masses=False,
        url_overrides={"2026-05-09": "https://bible.usccb.org/bible/readings/050926"},
    )
    assert rec_override is not None
    assert rec_override["sourceLink"] == "https://bible.usccb.org/bible/readings/050926"


@pytest.mark.unit()
def test_inline_verse_before_gospel_split_from_psalm_body():
    html = """
    <html><head><title>Monday of the Third Week of Lent</title></head><body>
    <div class="b-lectionary"><h2>Monday of the Third Week of Lent</h2><p>Lectionary: 237</p></div>
    <div class="b-verse"><div class="innerblock">
      <header class="content-header"><h3 class="name">Reading I</h3><p class="address"><a>2 Kings 5:1-15ab</a></p></header>
      <p>Naaman, the army commander...</p>
      <header class="content-header"><h3 class="name">Responsorial Psalm</h3><p class="address"><a>Psalm 42:2, 3; 43:3, 4</a></p></header>
      <p>R. (see 42:3) Athirst is my soul for the living God.<br>When shall I go and behold the face of God?</p>
      <div><p>Verse Before the Gospel See Psalm 130:5, 7</p>
      <p>I hope in the LORD, I trust in his word;<br>with him there is kindness and plenteous redemption.</p></div>
      <header class="content-header"><h3 class="name">Gospel</h3><p class="address"><a>Luke 4:24-30</a></p></header>
      <p>Jesus said to the people in the synagogue at Nazareth...</p>
    </div></div></body></html>
    """
    rec = parse_usccb_html(html, date(2026, 3, 9))
    assert rec is not None
    r = rec["readings"]
    assert "Verse Before the Gospel" not in r["psalmText"]
    assert r["gospelAcclamation"] == "See Psalm 130:5, 7"
    assert r["gospelAcclamationText"] == (
        "I hope in the LORD, I trust in his word;\nwith him there is kindness and plenteous redemption."
    )


@pytest.mark.unit()
def test_reading_texts_skip_or_headers_preserve_nested_blocks_and_validate_warnings(tmp_path: Path):
    html = (
        "<html><head><title>Easter Vigil</title></head><body>"
        '<div class="b-lectionary"><h2>Easter Vigil</h2><p>Lectionary: 41</p></div>'
        '<div class="b-verse"><div class="innerblock">'
        '<header class="content-header"><h3 class="name">Reading I</h3>'
        '<p class="address"><a>Genesis 1:1-2:2</a></p></header>'
        '<div class="content-body"><p>In the beginning.</p><p>God created the heavens.</p></div>'
        '<header class="content-header"><h3 class="name">Or</h3>'
        '<p class="address"><a>Genesis 1:1, 26-31a</a></p></header>'
        "<p>Short form reading should be ignored.</p>"
        '<header class="content-header"><h3 class="name">Responsorial Psalm</h3>'
        '<p class="address"><a>Psalm 104:1-2</a></p></header>'
        "<p>R. Lord, send out your Spirit.<br>Bless the LORD.</p>"
        '<header class="content-header"><h3 class="name">Alleluia</h3>'
        '<p class="address"><a>Psalm 118:1-2</a></p></header>'
        "<p>R. Alleluia.</p>"
        '<header class="content-header"><h3 class="name">Gospel</h3>'
        '<p class="address"><a>Matthew 28:1-10</a></p></header>'
        "<p>After the sabbath.</p>"
        '<header class="content-header"><h3 class="name">or</h3>'
        '<p class="address"><a>Matthew 28:1-7</a></p></header>'
        "<p>Short form gospel should be ignored.</p>"
        "</div></div></body></html>"
    )
    rec = parse_usccb_html(html, date(2026, 4, 4))
    assert rec is not None
    r = rec["readings"]
    assert r["firstReadingText"] == "In the beginning.\nGod created the heavens."
    assert "Short form" not in r["firstReadingText"]
    assert r["gospelText"] == "After the sabbath."
    assert "Short form" not in r["gospelText"]

    import json

    ok_file = tmp_path / "04-04.json"
    ok_file.write_text(json.dumps(rec), encoding="utf-8")
    errs, warns = validate_file(2026, ok_file)
    assert errs == []
    assert warns == []

    # Missing reading texts produce warnings (not errors)
    del rec["readings"]["firstReadingText"]
    del rec["readings"]["gospelText"]
    ok_file.write_text(json.dumps(rec), encoding="utf-8")
    errs, warns = validate_file(2026, ok_file)
    assert errs == []
    assert "Missing firstReadingText" in warns
    assert "Missing gospelText" in warns


@pytest.mark.unit()
def test_2027_overrides_and_additional_masses_isolation(monkeypatch):
    monkeypatch.setattr("src.scraper.time.sleep", lambda s: None)
    year_b_html = (
        "<html><head><title>Fourth Sunday of Lent - Year B</title></head><body>"
        '<div class="b-lectionary"><h2>Fourth Sunday of Lent - Year B</h2><p>Lectionary: 32</p></div>'
        '<a href="/bible/readings/030727-YearA.cfm">Fourth Sunday of Lent</a>'
        '<div class="b-verse"><div class="innerblock">'
        '<header class="content-header"><h3 class="name">Reading I</h3>'
        '<p class="address"><a>2 Chronicles 36:14-16, 19-23</a></p></header><p>In those days...</p>'
        '<header class="content-header"><h3 class="name">Responsorial Psalm</h3>'
        '<p class="address"><a>137:1-2, 3, 4-5, 6</a></p></header><p>R. Let my tongue be silenced.</p>'
        '<header class="content-header"><h3 class="name">Gospel</h3>'
        '<p class="address"><a>John 3:14-21</a></p></header><p>Jesus said to Nicodemus...</p>'
        "</div></div></body></html>"
    )
    year_a_html = (
        "<html><head><title>Fourth Sunday of Lent</title></head><body>"
        '<div class="b-lectionary"><h2>Fourth Sunday of Lent</h2><p>Lectionary: 31</p></div>'
        '<div class="b-verse"><div class="innerblock">'
        '<header class="content-header"><h3 class="name">Reading I</h3>'
        '<p class="address"><a>1 Samuel 16:1b, 6-7, 10-13a</a></p></header><p>The LORD said to Samuel...</p>'
        '<header class="content-header"><h3 class="name">Responsorial Psalm</h3>'
        '<p class="address"><a>Psalm 23:1-3a, 3b-4, 5, 6</a></p></header><p>R. The Lord is my shepherd.</p>'
        '<header class="content-header"><h3 class="name">Gospel</h3>'
        '<p class="address"><a>John 9:1-41</a></p></header><p>As Jesus passed by...</p>'
        "</div></div></body></html>"
    )
    may_20_html = (
        "<html><head><title>Thursday</title></head><body>"
        '<div class="b-lectionary"><h2>Thursday of the Seventh Week in Ordinary Time</h2></div>'
        '<div class="b-verse"><div class="innerblock">'
        '<header class="content-header"><h3 class="name">Reading I</h3>'
        '<p class="address"><a>Sirarch 5:1-8</a></p></header><p>Rely not on your wealth...</p>'
        '<header class="content-header"><h3 class="name">Responsorial Psalm</h3>'
        '<p class="address"><a>Psalm 1:1-4, 6</a></p></header><p>R. Blessed are they.</p>'
        '<header class="content-header"><h3 class="name">Gospel</h3>'
        '<p class="address"><a>Mark 9:41-50</a></p></header><p>Jesus said...</p>'
        "</div></div></body></html>"
    )

    class FakeResp:
        def __init__(self, text: str):
            self.text = text

    def fake_request(session, method, url, retries=3, **kwargs):
        if url.endswith("030727.cfm"):
            return FakeResp(year_b_html)
        if url.endswith("030727-YearA.cfm"):
            return FakeResp(year_a_html)
        if url.endswith("052027.cfm"):
            return FakeResp(may_20_html)
        return None

    monkeypatch.setattr("src.scraper._request_with_retry", fake_request)

    rec_mar = scrape_date(date(2027, 3, 7), session=object(), delay=0.0)  # type: ignore[arg-type]
    assert rec_mar is not None
    assert rec_mar["readings"]["psalm"] == "Psalm 137:1-2, 3, 4-5, 6"
    assert rec_mar["additionalMasses"][0]["readings"]["psalm"] == "Psalm 23:1-3a, 3b-4, 5, 6"

    rec_may = scrape_date(date(2027, 5, 20), session=object(), delay=0.0)  # type: ignore[arg-type]
    assert rec_may is not None
    assert rec_may["readings"]["firstReading"] == "Sirach 5:1-8"
