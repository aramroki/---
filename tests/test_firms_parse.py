# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты разбора CSV FIRMS: NRT (14 колонок) и архив с полем type."""

from pathlib import Path

from stepsignal.firms.parse import parse_csv

FIXTURES = Path(__file__).resolve().parent / "data"


def test_nrt_csv_unpadded_time_and_confidence() -> None:
    """Area API отдаёт HHMM без ведущего нуля и однобуквенный confidence."""
    text = (FIXTURES / "firms_nrt_sample.csv").read_text(encoding="utf-8")
    result = parse_csv(text, source="VIIRS_NOAA20_NRT")

    assert len(result.points) == 3
    assert result.skipped == 2  # широта 91 и время 2460
    first = result.points[0]
    assert first.acq_time == "0945"
    assert first.acquired_utc.hour == 9 and first.acquired_utc.minute == 45
    assert first.confidence == "nominal"
    assert first.source == "VIIRS_NOAA20_NRT"
    assert [point.confidence for point in result.points] == ["nominal", "high", "low"]


def test_archive_type_is_optional_but_parsed() -> None:
    """В архиве есть type; в NRT его нет — код не падает."""
    text = (FIXTURES / "firms_archive_with_type.csv").read_text(encoding="utf-8")
    result = parse_csv(text, source="archive")
    assert [point.hotspot_type for point in result.points] == [0, 2]
    assert result.points[0].confidence == "nominal"


def test_empty_and_broken_csv() -> None:
    """Пустой и битый ответ API не роняют программу."""
    assert parse_csv("").points == []
    broken = "latitude,longitude,acq_date,acq_time\nfoo,bar,нет,утро\n"
    result = parse_csv(broken)
    assert result.points == []
    assert result.skipped == 1
