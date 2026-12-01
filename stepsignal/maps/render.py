# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Статичная карта подписки с кругом радиуса и атрибуцией OSM."""

from __future__ import annotations

import io
import math

from PIL import Image, ImageDraw

from stepsignal.maps.tiles import TileClient, global_pixel, stitch

ATTRIBUTION = "© OpenStreetMap contributors"
METERS_PER_PIXEL_AT_EQUATOR = 156543.03392


def choose_zoom(lat: float, radius_km: float, size: int) -> int:
    """Подобрать zoom, чтобы круг радиуса помещался в карту."""
    usable = size * 0.65
    meters_per_pixel_limit = max(radius_km * 1000 * 2 / usable, 1.0)
    scale = METERS_PER_PIXEL_AT_EQUATOR * max(math.cos(math.radians(lat)), 0.1)
    zoom = math.floor(math.log2(scale / meters_per_pixel_limit))
    return max(6, min(12, int(zoom)))


def render_subscription_map(
    lat: float,
    lon: float,
    radius_km: float,
    *,
    size: int = 640,
    client: TileClient | None = None,
) -> bytes:
    """Нарисовать PNG-карту с областью подписки; вернуть байты изображения."""
    zoom = choose_zoom(lat, radius_km, size)
    owns_client = client is None
    tile_client = client or TileClient()
    try:
        base = stitch(lat, lon, zoom, size, tile_client)
    finally:
        if owns_client:
            tile_client.close()

    cx, cy = global_pixel(lat, lon, zoom)
    left, top = cx - size / 2, cy - size / 2
    center_x, center_y = int(cx - left), int(cy - top)
    meters_per_pixel = METERS_PER_PIXEL_AT_EQUATOR * math.cos(math.radians(lat)) / 2**zoom
    radius_px = max(radius_km * 1000 / meters_per_pixel, 2.0)

    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.ellipse(
        (
            center_x - radius_px,
            center_y - radius_px,
            center_x + radius_px,
            center_y + radius_px,
        ),
        fill=(220, 30, 30, 70),
        outline=(200, 20, 20, 255),
        width=3,
    )
    draw.ellipse(
        (center_x - 5, center_y - 5, center_x + 5, center_y + 5),
        fill=(200, 20, 20, 255),
    )
    result = Image.alpha_composite(base.convert("RGBA"), overlay).convert("RGB")

    with_attribution = Image.new("RGB", (size, size + 24), "white")
    with_attribution.paste(result, (0, 0))
    ImageDraw.Draw(with_attribution).text((8, size + 5), ATTRIBUTION, fill=(60, 60, 60))

    buffer = io.BytesIO()
    with_attribution.save(buffer, format="PNG")
    return buffer.getvalue()
