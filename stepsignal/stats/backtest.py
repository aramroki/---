# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Backtest архива FIRMS: прокси-метрики и (опционально) проверка по истине.

Без архива, пилотных мест или размеченной истины результаты не выдумываются.
"""

from __future__ import annotations

import csv
import logging
import statistics
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import yaml

from stepsignal.config import Settings
from stepsignal.firms.cluster import cluster_points
from stepsignal.firms.parse import parse_csv
from stepsignal.geo import haversine_km
from stepsignal.risk.engine import evaluate
from stepsignal.risk.industrial import load_industrial
from stepsignal.settlements.search import PlaceMatch, nearest_places
from stepsignal.spread.model import estimate_time_range
from stepsignal.spread.params import SpreadParams
from stepsignal.stats.models import BacktestRow, BacktestSummary
from stepsignal.storage import SubscriptionView
from stepsignal.weather.models import WeatherSnapshot

LOG = logging.getLogger(__name__)


@dataclass(frozen=True)
class PilotPlace:
    """Пилотное место из data/pilot.yaml."""

    name: str
    region: str
    district: str
    lat: float
    lon: float
    radius_km: float


def load_pilots(path: Path) -> list[PilotPlace]:
    """Прочитать пилотные места; пустой файл даёт пустой список."""
    if not path.exists():
        return []
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        LOG.warning("Не удалось прочитать пилотные места: %s", type(exc).__name__)
        return []
    result: list[PilotPlace] = []
    for item in data.get("pilot_settlements") or []:
        if not isinstance(item, dict):
            continue
        try:
            result.append(
                PilotPlace(
                    name=str(item["name"]),
                    region=str(item.get("region", "")),
                    district=str(item.get("district", "")),
                    lat=float(item["lat"]),
                    lon=float(item["lon"]),
                    radius_km=float(item.get("radius_km", 25)),
                )
            )
        except (KeyError, TypeError, ValueError):
            LOG.warning("Пропущена битая запись пилотного места")
    return result


def load_ground_truth(
    path: Path | None,
) -> dict[tuple[str, str], tuple[bool, float | None]]:
    """Загрузить размеченную истину: cluster_id, place, actual_threat, observed_hours."""
    if path is None or not path.exists():
        return {}
    truth: dict[tuple[str, str], tuple[bool, float | None]] = {}
    with path.open(encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            cluster = (row.get("cluster_id") or "").strip()
            place = (row.get("place") or "").strip()
            raw = (row.get("actual_threat") or "").strip().lower()
            if not cluster or not place or raw not in {"true", "false"}:
                continue
            hours_raw = (row.get("observed_hours") or "").strip()
            try:
                hours = float(hours_raw) if hours_raw else None
            except ValueError:
                hours = None
            truth[(cluster, place)] = (raw == "true", hours)
    return truth


def poll_delay_hours(acquired: datetime, poll_minutes: int) -> float:
    """Задержка до ближайшего планового цикла опроса, часы."""
    if poll_minutes <= 0:
        return 0.0
    minute_of_day = acquired.hour * 60 + acquired.minute
    next_poll = ((minute_of_day // poll_minutes) + 1) * poll_minutes
    return (next_poll - minute_of_day) / 60.0


def _subscription(place: PilotPlace | PlaceMatch) -> SubscriptionView:
    """Превратить место в подписку для движка правил."""
    radius = (
        place.radius_km
        if isinstance(place, PilotPlace)
        else 25.0  # для страны используем радиус по умолчанию
    )
    return SubscriptionView(
        id=0, name=place.name, lat=place.lat, lon=place.lon, radius_km=radius
    )


def _summarize(
    scope: str,
    place: str,
    rows: list[BacktestRow],
    truth: dict[tuple[str, str], tuple[bool, float | None]],
) -> BacktestSummary:
    """Посчитать табель по одному месту."""
    alerts = [row for row in rows if row.decision == "alert"]
    delays = [row.delay_h for row in rows if row.decision == "alert" and row.delay_h is not None]
    errors = [
        abs((row.predicted_min_h + row.predicted_max_h) / 2 - row.observed_h)
        for row in rows
        if row.observed_h is not None
        and row.predicted_min_h is not None
        and row.predicted_max_h is not None
    ]

    false_alarms: int | None = None
    misses: int | None = None
    if truth:
        false_alarms = sum(
            1
            for row in alerts
            if truth.get((row.cluster_id, place), (True, None))[0] is False
        )
        misses = sum(
            1
            for row in rows
            if row.decision != "alert"
            and truth.get((row.cluster_id, place), (False, None))[0] is True
        )

    note = (
        "по размеченной истине"
        if truth
        else "прокси-оценка по правилам бота; проверенная точность не заявлена"
    )
    return BacktestSummary(
        scope=scope,
        place=place,
        candidates=len(rows),
        alerts=len(alerts),
        suppressed_night=sum(row.decision == "night_too_weak" for row in rows),
        suppressed_industrial=sum(row.decision == "industrial" for row in rows),
        suppressed_wind=sum(row.decision == "wrong_wind" for row in rows),
        suppressed_no_weather=sum(row.decision == "no_weather" for row in rows),
        false_alarms=false_alarms,
        misses=misses,
        median_delay_h=statistics.median(delays) if delays else None,
        time_error_h=statistics.median(errors) if errors else None,
        note=note,
    )


def run_backtest(
    archive_paths: list[Path],
    pilots_path: Path,
    *,
    settings: Settings,
    output_dir: Path,
    weather_lookup: object | None = None,
    ground_truth_path: Path | None = None,
    industrial_path: Path | None = None,
) -> tuple[list[BacktestRow], list[BacktestSummary]]:
    """Проиграть архив по времени и вернуть строки и сводку."""
    pilots = load_pilots(pilots_path)
    points = []
    for path in archive_paths:
        points.extend(parse_csv(path.read_text(encoding="utf-8-sig"), source="archive").points)
    clusters = cluster_points(points, settings.cluster_radius_km)
    LOG.info("Архив: точек %s, кластеров %s", len(points), len(clusters))

    truth = load_ground_truth(ground_truth_path)
    industrial = load_industrial(industrial_path or Path("data/industrial.yaml"))
    spread_params = SpreadParams()
    rows: list[BacktestRow] = []
    summaries: list[BacktestSummary] = []
    scopes: list[tuple[str, list[PilotPlace | PlaceMatch]]] = []
    if pilots:
        scopes.append(("pilot", list(pilots)))
    if clusters and settings.settlements_db.exists():
        country_places: dict[int, PlaceMatch] = {}
        for cluster in clusters:
            for place in nearest_places(settings.settlements_db, cluster.lat, cluster.lon, 1):
                country_places.setdefault(place.id, place)
        scopes.append(("country", list(country_places.values())))

    for scope, places in scopes:
        for place in places:
            subscription = _subscription(place)
            place_rows: list[BacktestRow] = []
            for cluster in clusters:
                distance = haversine_km(cluster.lat, cluster.lon, place.lat, place.lon)
                if distance > subscription.radius_km:
                    continue

                weather: WeatherSnapshot | None = None
                if weather_lookup is not None:
                    getter = getattr(weather_lookup, "get", None)
                    weather = (
                        getter(cluster.lat, cluster.lon, cluster.acquired_utc)
                        if callable(getter)
                        else None
                    )
                decision = evaluate(
                    cluster,
                    weather,
                    subscription,
                    settings,
                    industrial=industrial,
                    now=cluster.acquired_utc + timedelta(minutes=settings.poll_minutes),
                )
                delay = (
                    poll_delay_hours(cluster.acquired_utc, settings.poll_minutes)
                    if weather is not None
                    else None
                )
                eta = None
                if weather is not None:
                    eta = estimate_time_range(
                        distance,
                        weather.wind_speed_kmh,
                        weather.relative_humidity_pct,
                        settings.fuel_type,
                        spread_params,
                    )
                observed = truth.get((cluster.cluster_id, place.name), (False, None))[1]
                place_rows.append(
                    BacktestRow(
                        scope=scope,
                        place=place.name,
                        cluster_id=cluster.cluster_id,
                        acquired_utc=cluster.acquired_utc.isoformat(),
                        decision="alert" if decision.should_alert else decision.reason,
                        distance_km=distance,
                        predicted_min_h=eta.min_hours if eta else None,
                        predicted_max_h=eta.max_hours if eta else None,
                        observed_h=observed,
                        delay_h=delay,
                    )
                )
            rows.extend(place_rows)
            summaries.append(_summarize(scope, place.name, place_rows, truth))

    return rows, summaries
