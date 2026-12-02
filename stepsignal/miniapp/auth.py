# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Проверка initData Telegram WebApp (без внешних библиотек)."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from collections.abc import Mapping
from urllib.parse import parse_qsl

MAX_AGE_SECONDS = 86400


def validate_init_data(
    init_data: str, bot_token: str, *, max_age: int = MAX_AGE_SECONDS
) -> Mapping[str, object]:
    """Проверить подпись и вернуть данные пользователя.

    Алгоритм описан в документации Telegram WebApp: secret_key = HMAC-SHA256
    с ключом SHA256(BOT_TOKEN), data_check_string — отсортированные пары.
    """
    if not init_data or not bot_token:
        raise ValueError("Пустые initData или BOT_TOKEN")

    params = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = params.pop("hash", "")
    if not received_hash:
        raise ValueError("Нет hash в initData")

    check_string = "\n".join(f"{key}={value}" for key, value in sorted(params.items()))
    secret_key = hashlib.sha256(bot_token.encode("utf-8")).digest()
    expected = hmac.new(secret_key, check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received_hash):
        raise ValueError("Неверная подпись initData")

    try:
        auth_date = int(params.get("auth_date", "0"))
    except ValueError as exc:
        raise ValueError("Битый auth_date") from exc
    if auth_date <= 0 or abs(int(time.time()) - auth_date) > max_age:
        raise ValueError("Устаревшие initData")

    try:
        user = json.loads(params.get("user", "{}"))
    except json.JSONDecodeError as exc:
        raise ValueError("Битый user в initData") from exc
    if not isinstance(user, dict) or "id" not in user:
        raise ValueError("Нет user.id в initData")

    return {
        "id": int(user["id"]),
        "first_name": str(user.get("first_name", "")),
        "language_code": str(user.get("language_code", "ru")),
    }


def sign_init_data(params: Mapping[str, str], bot_token: str) -> str:
    """Подписать параметры — только для тестов."""
    check_string = "\n".join(f"{key}={value}" for key, value in sorted(params.items()))
    secret_key = hashlib.sha256(bot_token.encode("utf-8")).digest()
    digest = hmac.new(secret_key, check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    from urllib.parse import urlencode

    return urlencode({**params, "hash": digest})
