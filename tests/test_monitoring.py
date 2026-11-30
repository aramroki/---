# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты счётчиков мониторинга."""

from stepsignal.monitoring import Monitor


def test_counters_increment_and_snapshot_is_copy() -> None:
    """Снимок не меняется при последующих увеличениях счётчиков."""
    monitor = Monitor()
    monitor.inc("alerts_enqueued")
    monitor.inc("messages_sent", 3)
    monitor.inc("нет_такого_счётчика")

    snapshot = monitor.snapshot()
    assert snapshot.alerts_enqueued == 1
    assert snapshot.messages_sent == 3

    monitor.inc("messages_sent", 5)
    assert snapshot.messages_sent == 3
    assert monitor.snapshot().messages_sent == 8
