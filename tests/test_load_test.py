# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты нагрузочного скрипта на фиктивных подписчиках."""

from scripts.load_test import fake_subscriptions, measure_index, run_load_test


def test_fake_subscriptions_are_deterministic() -> None:
    """Фиктивные точки создаются в нужном количестве и в пределах страны."""
    items = fake_subscriptions(12)
    assert len(items) == 12
    assert items[0] == fake_subscriptions(12)[0]
    assert all(41 <= item.lat <= 56 and 47 <= item.lon <= 88 for item in items)


def test_measure_index_returns_non_negative_values() -> None:
    """Индекс строится и отвечает; попадания не отрицательные."""
    build_s, query_s, hits = measure_index(fake_subscriptions(20), 5)
    assert build_s >= 0
    assert query_s >= 0
    assert hits >= 0


def test_run_load_test_writes_csv(tmp_path) -> None:
    """CSV создаётся с метриками и честной пометкой."""
    output = tmp_path / "load_test.csv"
    metrics = run_load_test(
        subscribers=20,
        clusters=5,
        messages=5,
        max_per_second=1000,
        output=output,
    )
    text = output.read_text(encoding="utf-8-sig")
    assert metrics["subscribers"] == 20
    assert "локальный тест" in text
