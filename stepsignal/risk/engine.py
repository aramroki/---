# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Правило релевантности: радиус, ветер, ночной режим, промфильтр."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from stepsignal.config import Settings
from stepsignal.firms.models import FireCluster
from stepsignal.geo import bearing_deg, haversine_km, wind_carries_to
from stepsignal.risk.industrial import IndustrialSource, is_industrial
from stepsignal.storage import SubscriptionView
from stepsignal.weather.models import WeatherSnapshot


@dataclass(frozen=True)
class RiskDecision:
    """Итог проверки одного кластера для одной подписки."""

    should_alert: bool
    reason: str
    distance_km: float
    bearing: float
    is_night: bool
    is_serious: bool


def _local_hour(now: datetime, settings: Settings) -> int:
    """Час местного времени (по умолчанию Asia/Almaty)."""
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    try:
        return now.astimezone(ZoneInfo(settings.local_timezone)).hour
    except ZoneInfoNotFoundError:
        return now.astimezone(UTC).hour


def is_night(now: datetime, settings: Settings) -> bool:
    """Ночь по местному времени: 22:00–07:00 (границы настраиваются)."""
    hour = _local_hour(now, settings)
    if settings.night_start_hour > settings.night_end_hour:
        return hour >= settings.night_start_hour or hour < settings.night_end_hour
    return settings.night_start_hour <= hour < settings.night_end_hour


def is_serious(
    cluster: FireCluster,
    weather: WeatherSnapshot,
    distance_km: float,
    settings: Settings,
) -> bool:
    """Грубый критерий «серьёзной угрозы» для ночного режима.

    Пороги — примерные и требуют калибровки по архиву (см. METHODOLOGY.md).
    """
    frp = cluster.max_frp or 0.0
    return (
        frp >= settings.serious_frp_mw
        and weather.wind_speed_kmh >= settings.serious_wind_kmh
        and distance_km <= settings.serious_distance_km
    )


def evaluate(
    cluster: FireCluster,
    weather: WeatherSnapshot | None,
    subscription: SubscriptionView,
    settings: Settings,
    *,
    industrial: list[IndustrialSource] | None = None,
    now: datetime | None = None,
) -> RiskDecision:
    """Решить, слать ли оповещение об этом кластере этой подписке."""
    distance = haversine_km(cluster.lat, cluster.lon, subscription.lat, subscription.lon)
    bearing = bearing_deg(cluster.lat, cluster.lon, subscription.lat, subscription.lon)
    current = now or datetime.now(UTC)
    night = is_night(current, settings)
    serious = (
        is_serious(cluster, weather, distance, settings) if weather is not None else False
    )

    def decision(should: bool, reason: str) -> RiskDecision:
        return RiskDecision(should, reason, distance, bearing, night, serious)

    if distance > subscription.radius_km:
        return decision(False, "outside_radius")
    if industrial and is_industrial(cluster, industrial):
        return decision(False, "industrial")
    if weather is None:
        return decision(False, "no_weather")
    if not wind_carries_to(
        cluster.lat,
        cluster.lon,
        subscription.lat,
        subscription.lon,
        weather.wind_direction_from_deg,
        tolerance_deg=settings.wind_tolerance_deg,
        wind_speed_kmh=weather.wind_speed_kmh,
    ):
        return decision(False, "wrong_wind")
    if night and not serious:
        return decision(False, "night_too_weak")
    return decision(True, "ok")
