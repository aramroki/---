# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тест полного цикла: FIRMS → погода → подписка → очередь (без сети)."""

import asyncio
from dataclasses import dataclass, field
from pathlib import Path

from stepsignal.bot.queue import OutgoingMessage
from stepsignal.config import Settings
from stepsignal.firms.models import FireCluster, FirePoint
from stepsignal.i18n import Translator
from stepsignal.risk import poller
from stepsignal.storage import Repository
from stepsignal.weather.models import WeatherSnapshot


@dataclass
class RecordingQueue:
    """Очередь, которая просто запоминает сообщения."""

    messages: list[OutgoingMessage] = field(default_factory=list)

    async def enqueue(self, message: OutgoingMessage) -> bool:
        """Принять сообщение."""
        self.messages.append(message)
        return True


def _settings() -> Settings:
    """Настройки с фиктивным (но не заглушечным) ключом FIRMS."""
    return Settings(
        bot_token="test",
        database_url="sqlite:///:memory:",
        settlements_db=Path("data/settlements.sqlite"),
        firms_map_key="TEST_KEY",
    )


def _cluster() -> FireCluster:
    point = FirePoint(
        lat=50.0,
        lon=80.0,
        acq_date="2026-06-15",
        acq_time="0945",
        satellite="N20",
        confidence="nominal",
        frp=30,
    )
    return FireCluster(
        "test-cluster",
        50.0,
        80.0,
        (point,),
        point.acquired_utc,
        30.0,
        "test",
    )


def _weather() -> WeatherSnapshot:
    return WeatherSnapshot.now(
        lat=50.0,
        lon=80.0,
        wind_speed_kmh=20,
        wind_direction_from_deg=0,
        relative_humidity_pct=40,
    )


def test_poll_once_queues_alert_and_dedupes(tmp_path: Path, monkeypatch: object) -> None:
    """Первый опрос ставит alert в очередь, второй — не дублирует его."""
    repo = Repository.from_url(f"sqlite:///{tmp_path.as_posix()}/users.sqlite")
    repo.ensure_user(1)
    repo.set_language(1, "ru")
    repo.add_subscription(1, name="Село", lat=49.95, lon=80.0, radius_km=25)

    industrial = tmp_path / "industrial.yaml"
    industrial.write_text("industrial_sources: []\n", encoding="utf-8")

    monkeypatch.setattr(poller, "_fetch_clusters_sync", lambda settings: [_cluster()])
    monkeypatch.setattr(
        poller, "_fetch_weather_sync", lambda clusters, settings: {"test-cluster": _weather()}
    )

    queue = RecordingQueue()
    translators = Translator.load_all()

    first = asyncio.run(
        poller.poll_once(
            _settings(), repo, translators, queue, industrial_path=industrial  # type: ignore[arg-type]
        )
    )
    second = asyncio.run(
        poller.poll_once(
            _settings(), repo, translators, queue, industrial_path=industrial  # type: ignore[arg-type]
        )
    )

    assert first == 1
    assert second == 0
    assert len(queue.messages) == 1
    assert "112" in queue.messages[0].text
    assert queue.messages[0].chat_id == 1
