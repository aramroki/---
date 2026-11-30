# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты правила релевантности оповещений."""

from datetime import UTC, datetime
from pathlib import Path

from stepsignal.config import Settings
from stepsignal.firms.models import FireCluster, FirePoint
from stepsignal.risk.engine import evaluate, is_night
from stepsignal.risk.industrial import IndustrialSource
from stepsignal.storage import SubscriptionView
from stepsignal.weather.models import WeatherSnapshot


def _settings(**overrides: object) -> Settings:
    """Тестовые настройки без .env."""
    return Settings(
        bot_token="test",
        database_url="sqlite:///:memory:",
        settlements_db=Path("data/settlements.sqlite"),
        **overrides,  # type: ignore[arg-type]
    )


def _cluster(frp: float = 30.0) -> FireCluster:
    """Пожар в точке 50°N 80°E с засечкой 09:45 UTC."""
    point = FirePoint(
        lat=50.0,
        lon=80.0,
        acq_date="2026-06-15",
        acq_time="0945",
        satellite="N20",
        confidence="nominal",
        frp=frp,
    )
    return FireCluster(
        cluster_id="20260615T0945Z-50.000-80.000",
        lat=50.0,
        lon=80.0,
        points=(point,),
        acquired_utc=point.acquired_utc,
        max_frp=frp,
        source="test",
    )


def _weather(wind_from: float = 0.0, speed: float = 20.0) -> WeatherSnapshot:
    """Ветер с севера по умолчанию (дует на юг)."""
    return WeatherSnapshot.now(
        lat=50.0,
        lon=80.0,
        wind_speed_kmh=speed,
        wind_direction_from_deg=wind_from,
        relative_humidity_pct=40,
    )


def _subscription() -> SubscriptionView:
    """Место в ~5.5 км южнее пожара."""
    return SubscriptionView(1, "Село", 49.95, 80.0, 25)


def test_outside_radius_is_skipped() -> None:
    """Подписка вне радиуса не получает оповещение."""
    far = SubscriptionView(2, "Далёкое", 49.0, 80.0, 25)
    decision = evaluate(_cluster(), _weather(), far, _settings())
    assert decision.should_alert is False
    assert decision.reason == "outside_radius"


def test_wind_towards_place() -> None:
    """Ветер с севера несёт огонь на южное село."""
    decision = evaluate(_cluster(), _weather(), _subscription(), _settings())
    assert decision.should_alert is True
    assert decision.reason == "ok"
    assert 175 < decision.bearing < 185
    assert decision.distance_km < 10


def test_wrong_wind_is_skipped() -> None:
    """Ветер с юга дует от села — оповещения нет."""
    decision = evaluate(_cluster(), _weather(wind_from=180), _subscription(), _settings())
    assert decision.should_alert is False
    assert decision.reason == "wrong_wind"


def test_no_weather_is_skipped() -> None:
    """Без погоды мы не можем доказать направление — не шлём."""
    decision = evaluate(_cluster(), None, _subscription(), _settings())
    assert decision.reason == "no_weather"


def test_night_mode_allows_only_serious() -> None:
    """Ночью слабое сочетание не проходит, сильное — проходит."""
    night = datetime(2026, 11, 29, 23, 0, tzinfo=UTC)  # 04:00 в Asia/Almaty
    settings = _settings()
    assert is_night(night, settings) is True

    weak = evaluate(
        _cluster(frp=5), _weather(speed=5), _subscription(), settings, now=night
    )
    assert weak.should_alert is False
    assert weak.reason == "night_too_weak"

    strong = evaluate(_cluster(), _weather(), _subscription(), settings, now=night)
    assert strong.should_alert is True


def test_day_allows_weak_threat() -> None:
    """Днём слабое сочетание уже может пройти."""
    day = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)  # 17:00 в Asia/Almaty
    settings = _settings()
    assert is_night(day, settings) is False
    decision = evaluate(
        _cluster(frp=5), _weather(speed=5), _subscription(), settings, now=day
    )
    assert decision.should_alert is True


def test_industrial_source_is_skipped() -> None:
    """Промышленная точка рядом с кластером отсекается."""
    sources = [IndustrialSource(lat=50.0, lon=80.0, radius_km=5)]
    decision = evaluate(
        _cluster(), _weather(), _subscription(), _settings(), industrial=sources
    )
    assert decision.should_alert is False
    assert decision.reason == "industrial"
