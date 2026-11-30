# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты хранилища пользователей и подписок."""

from pathlib import Path

from stepsignal.storage import Repository


def _repo(tmp_path: Path) -> Repository:
    """Создать репозиторий на временной SQLite-базе."""
    return Repository.from_url(f"sqlite:///{tmp_path.as_posix()}/users.sqlite")


def test_user_language_lifecycle(tmp_path: Path) -> None:
    """Язык сначала не выбран, потом сохраняется."""
    repo = _repo(tmp_path)
    assert repo.get_language(100) is None
    assert repo.ensure_user(100) is None
    repo.set_language(100, "kk")
    assert repo.get_language(100) == "kk"


def test_multiple_subscriptions_with_different_radii(tmp_path: Path) -> None:
    """Один пользователь может подписаться на несколько мест."""
    repo = _repo(tmp_path)
    repo.ensure_user(1)
    first = repo.add_subscription(
        1, name="Алматы", lat=43.2, lon=76.9, radius_km=25, place_id="node/1"
    )
    second = repo.add_subscription(
        1, name="Астана", lat=51.1, lon=71.4, radius_km=50, place_id=None
    )
    subscriptions = repo.list_subscriptions(1)
    assert [item.id for item in subscriptions] == [first.id, second.id]
    assert [item.radius_km for item in subscriptions] == [25, 50]
    assert [item.name for item in subscriptions] == ["Алматы", "Астана"]


def test_delete_one_subscription_and_all_user_data(tmp_path: Path) -> None:
    """/stop удаляет пользователя вместе с подписками."""
    repo = _repo(tmp_path)
    repo.ensure_user(7)
    first = repo.add_subscription(7, name="Село", lat=50.0, lon=80.0, radius_km=10)
    repo.add_subscription(7, name="Город", lat=51.0, lon=81.0, radius_km=20)

    assert repo.delete_subscription(7, first.id) is True
    assert repo.delete_subscription(8, first.id) is False
    assert len(repo.list_subscriptions(7)) == 1

    repo.delete_user(7)
    assert repo.get_language(7) is None
    assert repo.list_subscriptions(7) == []
