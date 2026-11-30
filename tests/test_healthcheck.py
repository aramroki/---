# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты проверки здоровья окружения."""

import pytest

from scripts.healthcheck import check_health


def _prepare(root, monkeypatch: pytest.MonkeyPatch) -> None:
    """Создать минимальное здоровое окружение."""
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    (root / ".env").write_text("BOT_TOKEN=test\n", encoding="utf-8")
    (root / "data").mkdir(exist_ok=True)
    (root / "data" / "settlements.sqlite").write_bytes(b"")
    (root / "data" / "stepsignal.sqlite").write_bytes(b"")


def test_healthy_environment(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Все файлы на месте, CRITICAL в логе нет."""
    _prepare(tmp_path, monkeypatch)
    log = tmp_path / "stepsignal.log"
    log.write_text("INFO: всё хорошо\n", encoding="utf-8")
    healthy, checks = check_health(tmp_path, log)
    assert healthy is True
    assert len(checks) == 4


def test_critical_in_log_is_unhealthy(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    """CRITICAL в последних строках лога — пациент нездоров."""
    _prepare(tmp_path, monkeypatch)
    log = tmp_path / "stepsignal.log"
    log.write_text("CRITICAL: сбой\n", encoding="utf-8")
    healthy, checks = check_health(tmp_path, log)
    assert healthy is False
    assert any("CRITICAL" in line for line in checks)


def test_missing_database_is_unhealthy(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Отсутствие базы пунктов — ошибка."""
    _prepare(tmp_path, monkeypatch)
    (tmp_path / "data" / "settlements.sqlite").unlink()
    healthy, _ = check_health(tmp_path, None)
    assert healthy is False
