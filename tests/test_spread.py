# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты оценки времени до места (параметры-example, требуют калибровки)."""

from pathlib import Path

from stepsignal.config import Settings
from stepsignal.spread import (
    SpreadParams,
    estimate_speed_kmh,
    estimate_time_range,
)


def _settings(**overrides: object) -> Settings:
    """Тестовые настройки."""
    return Settings(
        bot_token="test",
        database_url="sqlite:///:memory:",
        settlements_db=Path("data/settlements.sqlite"),
        **overrides,  # type: ignore[arg-type]
    )


def test_time_range_is_a_range() -> None:
    """Нижняя оценка всегда меньше верхней."""
    result = estimate_time_range(10.0, 20.0, 30.0, "steppe", SpreadParams())
    assert 0 < result.min_hours < result.max_hours
    assert result.min_hours < 10.0


def test_wind_speeds_up_humidity_slows_down() -> None:
    """Ветер ускоряет, влажность замедляет (примерная модель)."""
    params = SpreadParams()
    calm = estimate_speed_kmh(0.0, 30.0, "steppe", params)
    windy = estimate_speed_kmh(30.0, 30.0, "steppe", params)
    dry = estimate_speed_kmh(10.0, 20.0, "steppe", params)
    wet = estimate_speed_kmh(10.0, 90.0, "steppe", params)
    assert windy > calm
    assert dry > wet


def test_fuel_types_and_unknown_fallback() -> None:
    """Степь быстрее леса; неизвестный тип не падает."""
    params = SpreadParams()
    assert estimate_speed_kmh(10.0, 30.0, "steppe", params) > estimate_speed_kmh(
        10.0, 30.0, "forest", params
    )
    assert estimate_speed_kmh(10.0, 30.0, "нет в таблице", params) == estimate_speed_kmh(
        10.0, 30.0, "unknown", params
    )


def test_uncertainty_from_settings() -> None:
    """Ширина диапазона управляется настройкой SPREAD_UNCERTAINTY."""
    narrow = estimate_time_range(
        10.0, 20.0, 30.0, "steppe", SpreadParams.from_settings(_settings(spread_uncertainty=0.1))
    )
    wide = estimate_time_range(
        10.0, 20.0, 30.0, "steppe", SpreadParams.from_settings(_settings(spread_uncertainty=0.8))
    )
    assert wide.max_hours - wide.min_hours > narrow.max_hours - narrow.min_hours


def test_zero_distance() -> None:
    """Нулевое расстояние даёт нулевое время."""
    result = estimate_time_range(0.0, 10.0, 30.0, "steppe", SpreadParams())
    assert result.min_hours == result.max_hours == 0.0
