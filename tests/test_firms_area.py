# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты буфера по периметру Казахстана и разбиения на тайлы."""

from stepsignal.firms.area import (
    KZ_BBOX,
    expand_bbox_km,
    format_bbox,
    split_bbox,
    within_bbox,
)


def test_expand_bbox_adds_buffer() -> None:
    """Буфер 120 км расширяет прямоугольник примерно на 1° по широте."""
    west, south, east, north = KZ_BBOX
    expanded = expand_bbox_km(KZ_BBOX, 120.0)
    assert expanded[0] < west
    assert expanded[1] < south
    assert expanded[2] > east
    assert expanded[3] > north
    assert 1.0 < south - expanded[1] < 1.2


def test_expand_bbox_never_leaves_world() -> None:
    """Большой буфер не выводит координаты за пределы мира."""
    assert expand_bbox_km((-179, -89, 179, 89), 500) == (-180.0, -90.0, 180.0, 90.0)


def test_split_bbox_tiles() -> None:
    """Прямоугольник 25×15 делится на 6 тайлов 10×10."""
    tiles = split_bbox((0.0, 0.0, 25.0, 15.0))
    assert len(tiles) == 6
    assert tiles[0] == (0.0, 0.0, 10.0, 10.0)
    assert tiles[-1][2:] == (25.0, 15.0)


def test_format_and_within() -> None:
    """Формат Area API и проверка попадания точки."""
    assert format_bbox((1.0, 2.0, 3.0, 4.0)) == "1.0000,2.0000,3.0000,4.0000"
    assert within_bbox(50.0, 80.0, (46.0, 40.0, 88.0, 56.0)) is True
    assert within_bbox(10.0, 80.0, (46.0, 40.0, 88.0, 56.0)) is False
