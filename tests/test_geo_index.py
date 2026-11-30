# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты пространственного индекса подписок."""

from stepsignal.geo import SubscriptionIndex
from stepsignal.storage import SubscriptionView


def _subscriptions() -> list[SubscriptionView]:
    """Три подписки: близкая, средняя и очень далёкая."""
    return [
        SubscriptionView(1, "Село А", 49.80, 73.10, 25),
        SubscriptionView(2, "Село Б", 50.50, 73.50, 50),
        SubscriptionView(3, "Далёкое", 40.00, 50.00, 10),
    ]


def test_index_finds_only_subscriptions_within_own_radius() -> None:
    """Сначала ищут кандидатов по максимальному радиусу, потом фильтруют по каждому."""
    index = SubscriptionIndex(_subscriptions())
    assert [item.id for item in index.near(49.81, 73.11)] == [1]
    assert index.near(0.0, 0.0) == []


def test_index_respects_smaller_radius() -> None:
    """Точка в 30 км от подписки с радиусом 25 км не попадает в неё."""
    index = SubscriptionIndex(_subscriptions())
    found = index.near(50.07, 73.10)
    assert 1 not in [item.id for item in found]


def test_empty_index() -> None:
    """Пустой индекс не падает."""
    assert SubscriptionIndex([]).near(50.0, 80.0) == []
