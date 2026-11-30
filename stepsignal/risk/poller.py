# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Один цикл опроса FIRMS → погода → подписки → очередь рассылки."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

from stepsignal.bot.queue import BroadcastQueue, OutgoingMessage
from stepsignal.config import PROJECT_ROOT, Settings
from stepsignal.firms.client import FirmsClient
from stepsignal.firms.models import FireCluster
from stepsignal.firms.service import fetch_clusters
from stepsignal.geo import SubscriptionIndex
from stepsignal.i18n.translator import Translator
from stepsignal.monitoring import Monitor
from stepsignal.risk.engine import evaluate
from stepsignal.risk.industrial import load_industrial
from stepsignal.risk.message import format_alert
from stepsignal.spread.model import estimate_time_range
from stepsignal.spread.params import SpreadParams
from stepsignal.storage import Repository
from stepsignal.weather.client import WeatherClient
from stepsignal.weather.models import WeatherSnapshot
from stepsignal.weather.service import weather_for_clusters

LOG = logging.getLogger(__name__)
INDUSTRIAL_PATH = PROJECT_ROOT / "data" / "industrial.yaml"
CALIBRATION_PATH = PROJECT_ROOT / "data" / "calibrated_params.json"


def _spread_params(settings: Settings) -> SpreadParams:
    """Использовать калиброванные параметры, если они уже есть."""
    if CALIBRATION_PATH.exists():
        try:
            report = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
            return SpreadParams.from_dict(report["params"])
        except (OSError, ValueError, KeyError, TypeError) as exc:
            LOG.warning("Не удалось прочитать калибровку: %s", type(exc).__name__)
    return SpreadParams.from_settings(settings)


def _fetch_clusters_sync(settings: Settings) -> list[FireCluster]:
    """Синхронная загрузка кластеров (вызывается в отдельном потоке)."""
    with FirmsClient(
        settings.firms_map_key,
        settings.firms_sources,
        day_range=settings.firms_day_range,
        buffer_km=settings.firms_buffer_km,
    ) as client:
        return fetch_clusters(client, radius_km=settings.cluster_radius_km)


def _fetch_weather_sync(
    clusters: list[FireCluster], settings: Settings
) -> dict[str, WeatherSnapshot]:
    """Синхронная загрузка погоды для центров кластеров."""
    with WeatherClient(
        cache_minutes=settings.weather_cache_minutes,
        grid_deg=settings.weather_grid_deg,
    ) as client:
        return weather_for_clusters(client, clusters)


async def poll_once(
    settings: Settings,
    repo: Repository,
    translators: Mapping[str, Translator],
    queue: BroadcastQueue,
    *,
    industrial_path: Path = INDUSTRIAL_PATH,
    monitor: Monitor | None = None,
) -> int:
    """Выполнить один опрос и вернуть число поставленных в очередь alerts."""
    if not settings.firms_map_key or "PLACEHOLDER" in settings.firms_map_key:
        LOG.warning("FIRMS_MAP_KEY не задан, опрос пропущен")
        return 0

    subscriptions = repo.all_subscriptions()
    if not subscriptions:
        LOG.info("Нет активных подписок, FIRMS не запрашиваем")
        return 0
    index = SubscriptionIndex(subscriptions)
    industrial = load_industrial(industrial_path)

    try:
        clusters = await asyncio.to_thread(_fetch_clusters_sync, settings)
    except (RuntimeError, ValueError, OSError) as exc:
        if monitor:
            monitor.inc("api_errors")
        LOG.warning("Не удалось получить FIRMS: %s", type(exc).__name__)
        return 0
    if not clusters:
        LOG.info("FIRMS: активных пожаров нет")
        return 0

    weather = await asyncio.to_thread(_fetch_weather_sync, clusters, settings)
    now = datetime.now(UTC)
    queued = 0

    for cluster in clusters:
        snapshot = weather.get(cluster.cluster_id)
        if snapshot is None:
            continue
        for subscription in index.near(cluster.lat, cluster.lon):
            decision = evaluate(
                cluster,
                snapshot,
                subscription,
                settings,
                industrial=industrial,
                now=now,
            )
            if not decision.should_alert:
                continue
            if repo.alert_exists(subscription.chat_id, cluster.cluster_id, settings.dedupe_hours):
                continue
            language = repo.get_language(subscription.chat_id) or "ru"
            t = translators.get(language, translators["ru"])
            params = _spread_params(settings)
            eta = estimate_time_range(
                decision.distance_km,
                snapshot.wind_speed_kmh,
                snapshot.relative_humidity_pct,
                settings.fuel_type,
                params,
            )
            text = format_alert(cluster, decision, snapshot, subscription, t, eta=eta)
            if await queue.enqueue(OutgoingMessage(subscription.chat_id, text)):
                repo.record_alert(subscription.chat_id, cluster.cluster_id, subscription.name)
                if monitor:
                    monitor.inc("alerts_enqueued")
                queued += 1

    LOG.info("Опрос завершён: пожаров %s, в очередь alerts %s", len(clusters), queued)
    return queued
