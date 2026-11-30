# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты учёта отправленных оповещений (защита от дублей)."""

from pathlib import Path

from stepsignal.storage import Repository


def test_alert_dedupe_and_delete_user(tmp_path: Path) -> None:
    """Один пожар — одно оповещение; /stop удаляет и историю alerts."""
    repo = Repository.from_url(f"sqlite:///{tmp_path.as_posix()}/alerts.sqlite")
    repo.ensure_user(42)
    cluster_id = "20260615T0945Z-50.000-80.000"

    assert repo.alert_exists(42, cluster_id, 6) is False
    repo.record_alert(42, cluster_id, "Село")
    assert repo.alert_exists(42, cluster_id, 6) is True
    assert repo.alert_exists(43, cluster_id, 6) is False

    repo.delete_user(42)
    assert repo.alert_exists(42, cluster_id, 6) is False
