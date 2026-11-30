# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты backtest по архиву FIRMS (без сети)."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from stepsignal.config import Settings
from stepsignal.i18n import Translator
from stepsignal.stats.backtest import (
    load_ground_truth,
    load_pilots,
    poll_delay_hours,
    run_backtest,
)
from stepsignal.stats.report import load_summaries, write_empty_report, write_report
from stepsignal.stats.service import format_stats
from stepsignal.weather.models import WeatherSnapshot

FIXTURE = Path(__file__).resolve().parent / "data" / "firms_archive_sample.csv"


class FakeWeather:
    """Погода для всех вызовов backtest."""

    def get(self, lat: float, lon: float, acquired: datetime) -> WeatherSnapshot:
        """Ветер с севера, 20 км/ч."""
        return WeatherSnapshot.now(
            lat=lat,
            lon=lon,
            wind_speed_kmh=20,
            wind_direction_from_deg=0,
            relative_humidity_pct=40,
        )


def _settings(tmp_path: Path) -> Settings:
    """Настройки без реальной базы населённых пунктов (только пилоты)."""
    return Settings(
        bot_token="test",
        database_url="sqlite:///:memory:",
        settlements_db=tmp_path / "нет.sqlite",
    )


def _pilots(tmp_path: Path) -> Path:
    """Одно пилотное село рядом с пожаром из фикстуры."""
    path = tmp_path / "pilot.yaml"
    path.write_text(
        "pilot_settlements:\n"
        "  - name: Село\n"
        "    region: Карагандинская область\n"
        "    district: Тестовый район\n"
        "    lat: 49.95\n"
        "    lon: 80.0\n"
        "    radius_km: 25\n",
        encoding="utf-8",
    )
    return path


def test_load_pilots_and_truth(tmp_path: Path) -> None:
    """Пилоты и истина читаются; пустые файлы не выдумывают данных."""
    pilots = load_pilots(_pilots(tmp_path))
    assert len(pilots) == 1
    assert pilots[0].name == "Село"
    assert load_pilots(tmp_path / "нет.yaml") == []

    truth_path = tmp_path / "truth.csv"
    truth_path.write_text(
        "cluster_id,place,actual_threat,observed_hours\nx,Село,true,3.0\n",
        encoding="utf-8",
    )
    assert load_ground_truth(truth_path)[("x", "Село")] == (True, 3.0)
    assert load_ground_truth(None) == {}


def test_poll_delay() -> None:
    """Задержка до ближайшего опроса: 09:45 при интервале 20 мин → 15 мин."""
    acquired = datetime(2026, 6, 15, 9, 45, tzinfo=UTC)
    assert poll_delay_hours(acquired, 20) == pytest.approx(0.25)


def test_run_backtest_without_truth_leaves_blanks(tmp_path: Path) -> None:
    """Без размеченной истины ложные/пропуски остаются пустыми."""
    rows, summaries = run_backtest(
        [FIXTURE],
        _pilots(tmp_path),
        settings=_settings(tmp_path),
        output_dir=tmp_path / "results",
        weather_lookup=FakeWeather(),
    )
    assert summaries
    assert summaries[0].scope == "pilot"
    assert summaries[0].alerts == 1
    assert summaries[0].false_alarms is None
    assert summaries[0].misses is None
    assert summaries[0].median_delay_h is not None
    assert rows[0].predicted_min_h is not None


def test_run_backtest_with_truth(tmp_path: Path) -> None:
    """С истиной считаем ложные тревоги, пропуски и ошибку времени."""
    from stepsignal.firms.cluster import cluster_points
    from stepsignal.firms.parse import parse_csv

    cluster_id = cluster_points(
        parse_csv(FIXTURE.read_text(encoding="utf-8"), source="archive").points
    )[0].cluster_id
    truth = tmp_path / "truth.csv"
    truth.write_text(
        "cluster_id,place,actual_threat,observed_hours\n"
        f"{cluster_id},Село,false,3.0\n",
        encoding="utf-8",
    )
    _, summaries = run_backtest(
        [FIXTURE],
        _pilots(tmp_path),
        settings=_settings(tmp_path),
        output_dir=tmp_path / "results",
        weather_lookup=FakeWeather(),
        ground_truth_path=truth,
    )
    assert summaries[0].false_alarms == 1
    assert summaries[0].misses == 0
    assert summaries[0].time_error_h is not None


def test_empty_report_has_no_invented_numbers(tmp_path: Path) -> None:
    """Пустой отчёт содержит только заголовки и STATUS.txt."""
    output = tmp_path / "results"
    write_empty_report(output)
    assert (output / "backtest_summary.csv").read_text(encoding="utf-8-sig").count("\n") == 1
    assert "нет архива" in (output / "STATUS.txt").read_text(encoding="utf-8")


def test_report_roundtrip_and_stats_text(tmp_path: Path) -> None:
    """CSV можно прочитать обратно и показать в /stats."""
    _, summaries = run_backtest(
        [FIXTURE],
        _pilots(tmp_path),
        settings=_settings(tmp_path),
        output_dir=tmp_path / "results",
        weather_lookup=FakeWeather(),
    )
    write_report(tmp_path / "results", [], summaries)
    loaded = load_summaries(tmp_path / "results" / "backtest_summary.csv")
    assert loaded == summaries
    t = Translator.load_all()["ru"]
    text = format_stats(loaded, t)
    assert "пилот" in text
    assert "Проверенная точность не заявлена" in text
    assert "нет данных" in format_stats([], t)
