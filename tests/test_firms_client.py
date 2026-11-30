# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тест клиента FIRMS на фиктивном HTTP-transport (без сети и ключа)."""

import logging
from pathlib import Path

import httpx
import pytest

from stepsignal.firms.client import FirmsClient

FIXTURE = (Path(__file__).resolve().parent / "data" / "firms_nrt_sample.csv").read_text(
    encoding="utf-8"
)
MAP_KEY = "SECRET_TEST_KEY_123"


def test_fetch_dedupes_and_never_logs_key(caplog: pytest.LogCaptureFixture) -> None:
    """Одинаковые точки из двух тайлов не дублируются; ключ не в логах."""
    client = FirmsClient(MAP_KEY, ("VIIRS_NOAA20_NRT",), day_range=1, buffer_km=10)
    client.bbox = (70.0, 48.0, 75.0, 52.0)
    client.tiles = [(70.0, 48.0, 72.0, 52.0), (72.0, 48.0, 75.0, 52.0)]
    requested_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested_urls.append(str(request.url))
        return httpx.Response(200, text=FIXTURE)

    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))

    with caplog.at_level(logging.INFO, logger="stepsignal.firms.client"):
        points = client.fetch_points(date="2026-06-15")
        client._client.close()

    assert len(points) == 3  # из двух тайлов, дубли устранены
    assert len(requested_urls) == 2
    assert MAP_KEY in requested_urls[0]  # ключ в URL, но...
    assert MAP_KEY not in caplog.text  # ...никогда не попадает в логи
    assert all(str(point.acq_date) == "2026-06-15" for point in points)
