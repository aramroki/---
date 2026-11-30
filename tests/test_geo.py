# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты азимута и условия «ветер несёт к месту»."""

import pytest

from stepsignal.geo import angular_difference, bearing_deg, wind_carries_to


@pytest.mark.parametrize(
    ("target", "expected"),
    [((1.0, 0.0), 0.0), ((0.0, 1.0), 90.0), ((-1.0, 0.0), 180.0), ((0.0, -1.0), 270.0)],
)
def test_bearing_cardinal_directions(target: tuple[float, float], expected: float) -> None:
    """Азимут: север 0°, восток 90°, юг 180°, запад 270°."""
    assert bearing_deg(0.0, 0.0, *target) == pytest.approx(expected, abs=1e-6)


def test_angular_difference_wraps_around_north() -> None:
    """Разница 350° и 10° — всего 20°."""
    assert angular_difference(350.0, 10.0) == pytest.approx(20.0)


def test_wind_from_north_carries_fire_south() -> None:
    """Ветер с севера (0°) дует на юг (180°)."""
    fire = (50.0, 80.0)
    assert wind_carries_to(*fire, 49.5, 80.0, wind_from_deg=0.0) is True
    assert wind_carries_to(*fire, 50.5, 80.0, wind_from_deg=0.0) is False


def test_wind_from_east_carries_fire_west() -> None:
    """Ветер с востока (90°) дует на запад (270°)."""
    assert wind_carries_to(50.0, 80.0, 50.0, 79.5, wind_from_deg=90.0) is True


def test_calm_wind_does_not_carry() -> None:
    """Штиль не переносит огонь, даже если направление совпало."""
    assert (
        wind_carries_to(
            50.0, 80.0, 49.5, 80.0, wind_from_deg=0.0, wind_speed_kmh=0.0
        )
        is False
    )


def test_tolerance_limits_direction() -> None:
    """Допуск 45°: 40° подходит, 50° — нет."""
    assert (
        wind_carries_to(
            50.0, 80.0, 49.5, 80.0, wind_from_deg=40.0, tolerance_deg=45.0
        )
        is True
    )
    assert (
        wind_carries_to(
            50.0, 80.0, 49.5, 80.0, wind_from_deg=50.0, tolerance_deg=45.0
        )
        is False
    )
