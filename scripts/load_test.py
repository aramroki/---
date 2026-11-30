# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Нагрузочный тест на фиктивных подписчиках (без сети и Telegram)."""

from __future__ import annotations

import argparse
import asyncio
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from stepsignal.bot.queue import BroadcastQueue, OutgoingMessage
from stepsignal.config import PROJECT_ROOT
from stepsignal.geo import SubscriptionIndex
from stepsignal.stats.report import write_csv
from stepsignal.storage import SubscriptionView


@dataclass
class _FakeBot:
    """Имитация Bot.send_message."""

    calls: int = 0

    async def send_message(self, chat_id: int, text: str) -> Any:
        """Посчитать отправку, ничего не посылая."""
        self.calls += 1
        return None


@dataclass
class _FakeRepo:
    """Имитация репозитория с удалением пользователей."""

    deleted: list[int] = field(default_factory=list)

    def delete_user(self, chat_id: int) -> None:
        """Записать удаление."""
        self.deleted.append(chat_id)


def fake_subscriptions(count: int) -> list[SubscriptionView]:
    """Сгенерировать фиктивные подписки по территории Казахстана.

    Это синтетические точки для нагрузки, а не реальные населённые пункты.
    """
    result: list[SubscriptionView] = []
    for index in range(max(count, 0)):
        lat = 41.0 + (index % 100) * 0.14
        lon = 47.0 + (index % 137) * 0.29
        result.append(
            SubscriptionView(
                id=index + 1,
                name=f"Фиктивная точка {index + 1}",
                lat=lat,
                lon=lon,
                radius_km=10 + index % 41,
                chat_id=index + 1,
            )
        )
    return result


def measure_index(
    subscriptions: list[SubscriptionView], clusters: int
) -> tuple[float, float, int]:
    """Вернуть время построения индекса, время запросов и число попаданий."""
    start = time.perf_counter()
    index = SubscriptionIndex(subscriptions)
    build_seconds = time.perf_counter() - start

    centers = [
        (42.0 + (i % 50) * 0.25, 48.0 + (i % 80) * 0.45) for i in range(max(clusters, 0))
    ]
    hits = 0
    start = time.perf_counter()
    for lat, lon in centers:
        hits += len(index.near(lat, lon))
    query_seconds = time.perf_counter() - start
    return build_seconds, query_seconds, hits


def measure_queue(messages: int, max_per_second: float) -> float:
    """Прогнать очередь через фиктивного бота и вернуть секунды."""
    bot = _FakeBot()
    repo = _FakeRepo()

    async def scenario() -> float:
        queue = BroadcastQueue(bot, repo, max_per_second=max_per_second)  # type: ignore[arg-type]
        for index in range(max(messages, 0)):
            await queue.enqueue(OutgoingMessage(index + 1, "тест"))
        await queue.start()
        start = time.perf_counter()
        await asyncio.wait_for(queue._queue.join(), timeout=120)
        elapsed = time.perf_counter() - start
        await queue.stop()
        return elapsed

    return asyncio.run(scenario())


def run_load_test(
    *,
    subscribers: int,
    clusters: int,
    messages: int,
    max_per_second: float,
    output: Path,
) -> dict[str, float | int]:
    """Выполнить тест и записать CSV с результатами."""
    subscriptions = fake_subscriptions(subscribers)
    build_s, query_s, hits = measure_index(subscriptions, clusters)
    queue_s = measure_queue(messages, max_per_second)
    metrics: dict[str, float | int] = {
        "subscribers": subscribers,
        "clusters": clusters,
        "index_hits": hits,
        "index_build_seconds": round(build_s, 4),
        "index_query_seconds": round(query_s, 4),
        "queue_messages": messages,
        "queue_seconds": round(queue_s, 4),
        "effective_messages_per_second": (
            round(messages / queue_s, 2) if queue_s > 0 else 0
        ),
    }
    write_csv(
        output,
        ["metric", "value", "note"],
        [
            [key, value, "локальный тест; не замер Telegram"]
            for key, value in metrics.items()
        ],
    )
    return metrics


def main() -> int:
    """Точка входа CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subscribers", type=int, default=1000)
    parser.add_argument("--clusters", type=int, default=200)
    parser.add_argument("--messages", type=int, default=60)
    parser.add_argument("--rate", type=float, default=30.0)
    parser.add_argument(
        "--output",
        type=lambda value: PROJECT_ROOT / value,
        default=PROJECT_ROOT / "data" / "results" / "load_test.csv",
    )
    args = parser.parse_args()

    metrics = run_load_test(
        subscribers=args.subscribers,
        clusters=args.clusters,
        messages=args.messages,
        max_per_second=args.rate,
        output=args.output,
    )
    for key, value in metrics.items():
        print(f"{key}: {value}")
    print("Результат:", args.output)
    print("Это локальный тест, а не измерение скорости Telegram.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
