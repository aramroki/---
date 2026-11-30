# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Формирование текста оповещения с обязательной пометкой про 112."""

from __future__ import annotations

from stepsignal.firms.models import FireCluster
from stepsignal.i18n.translator import Translator
from stepsignal.risk.engine import RiskDecision
from stepsignal.spread.model import TimeRange
from stepsignal.storage import SubscriptionView
from stepsignal.weather.models import WeatherSnapshot

DIRECTION_KEYS = (
    "dir_n",
    "dir_ne",
    "dir_e",
    "dir_se",
    "dir_s",
    "dir_sw",
    "dir_w",
    "dir_nw",
)


def direction_key(bearing: float) -> str:
    """Восемь сторон света по азимуту."""
    return DIRECTION_KEYS[round(bearing / 45.0) % 8]


def format_alert(
    cluster: FireCluster,
    decision: RiskDecision,
    weather: WeatherSnapshot,
    subscription: SubscriptionView,
    t: Translator,
    eta: TimeRange | None = None,
) -> str:
    """Текст одного оповещения для одной подписки."""
    lines = [
        t("alert_title", place=subscription.name),
        t("alert_coords", lat=cluster.lat, lon=cluster.lon),
        t(
            "alert_distance",
            distance=decision.distance_km,
            side=t(direction_key(decision.bearing)),
            bearing=decision.bearing,
        ),
        t(
            "alert_weather",
            wind=weather.wind_speed_kmh,
            wind_to=weather.wind_direction_to_deg,
            humidity=weather.relative_humidity_pct,
        ),
        t("alert_time", timestamp=cluster.acquired_utc.strftime("%Y-%m-%d %H:%M")),
        *(
            [
                t("alert_eta", min_h=eta.min_hours, max_h=eta.max_hours)
            ]
            if eta is not None
            else []
        ),
        t("alert_radius", radius=subscription.radius_km),
        t("disclaimer"),
    ]
    return "\n".join(lines)
