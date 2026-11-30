# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Простые счётчики для мониторинга без персональных данных."""

from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass
class HealthSnapshot:
    """Снимок счётчиков за время работы процесса."""

    alerts_enqueued: int = 0
    messages_sent: int = 0
    retries: int = 0
    api_errors: int = 0
    blocked_users: int = 0


class Monitor:
    """Счётчики бота; работают в одном event loop, блокировки не нужны."""

    def __init__(self) -> None:
        self._counters = HealthSnapshot()

    def inc(self, name: str, value: int = 1) -> None:
        """Увеличить счётчик по имени."""
        if hasattr(self._counters, name):
            setattr(self._counters, name, getattr(self._counters, name) + value)

    def snapshot(self) -> HealthSnapshot:
        """Вернуть копию текущих счётчиков."""
        return replace(self._counters)


__all__ = ["HealthSnapshot", "Monitor"]
