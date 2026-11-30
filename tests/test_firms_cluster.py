# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты кластеризации соседних точек FIRMS в один пожар."""

from pathlib import Path

from stepsignal.firms.service import clusters_from_csv

FIXTURES = Path(__file__).resolve().parent / "data"


def test_nearby_points_become_one_cluster() -> None:
    """Два соседних пикселя — один пожар, далёкий — другой."""
    text = (FIXTURES / "firms_nrt_sample.csv").read_text(encoding="utf-8")
    clusters = clusters_from_csv(text, source="test", radius_km=5.0)
    assert len(clusters) == 2
    assert clusters[0].size == 2  # первые две точки в 60 м друг от друга
    assert clusters[1].size == 1


def test_cluster_timestamp_and_id_are_stable() -> None:
    """Время кластера — раньше засечка, id не меняется при повторе."""
    text = (FIXTURES / "firms_nrt_sample.csv").read_text(encoding="utf-8")
    first = clusters_from_csv(text, source="test")[0]
    second = clusters_from_csv(text, source="test")[0]
    assert first.acquired_utc.hour == 9
    assert first.cluster_id == second.cluster_id
    assert first.max_frp == 18.0
    assert first.satellites == ("N20",)
