# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты статичной карты подписки на фиктивных тайлах."""

import io

import httpx
from PIL import Image

from stepsignal.maps import choose_zoom, render_subscription_map
from stepsignal.maps.tiles import TileClient, global_pixel


def _tile_png() -> bytes:
    """Одно серое изображение 256×256 вместо реального тайла."""
    buffer = io.BytesIO()
    Image.new("RGB", (256, 256), (210, 215, 220)).save(buffer, format="PNG")
    return buffer.getvalue()


def test_global_pixel_and_zoom() -> None:
    """Координаты и zoom остаются в разумных пределах."""
    x, y = global_pixel(50.0, 80.0, 9)
    assert 0 < x < 256 * 512
    assert 0 < y < 256 * 512
    assert 6 <= choose_zoom(50.0, 25.0, 640) <= 12


def test_render_map_returns_png_with_attribution_strip() -> None:
    """Карта рисуется с кругом и белой полосой атрибуции."""
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, content=_tile_png())

    client = TileClient()
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))

    png = render_subscription_map(
        49.95, 80.0, 25.0, size=320, client=client
    )
    client.close()

    assert png.startswith(b"\x89PNG")
    assert requests
    image = Image.open(io.BytesIO(png))
    assert image.height == 320 + 24
    assert image.width == 320
