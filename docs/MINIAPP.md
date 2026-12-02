# Telegram Mini App: карта подписок

Синяя кнопка **Menu** в чате с ботом открывает веб-приложение
`https://stepsignal-aramroki.fly.dev/`.

## Что умеет

- показывает все подписки пользователя (до 5) на интерактивной карте Leaflet;
- круг радиуса каждого места;
- клик по строке списка плавно переводит карту к этому месту;
- кнопка «Все подписки» показывает все места сразу;
- кнопка «Удалить» удаляет подписку;
- интерфейс RU/KZ определяется из `user.language_code` Telegram.

Это не замена 112: внизу страницы есть обязательная пометка.

## Как устроено

- `stepsignal/miniapp/app.py` — FastAPI: раздаёт HTML и API `/api/subscriptions`,
  `/api/subscriptions/{id}/delete`, `/health`.
- `stepsignal/miniapp/auth.py` — проверка `initData` по алгоритму Telegram:
  `HMAC-SHA256(sha256(BOT_TOKEN), data_check_string)`. Подпись проверяется на сервере,
  токен в браузер не попадает.
- `stepsignal/miniapp/static/index.html` — Leaflet + OSM-тайлы, атрибуция сохранена.
- `stepsignal/run_all.py` — один процесс запускает и бота, и uvicorn на порту 8080.
  Это важно: бот и Mini App используют **одну SQLite-базу** на одном томе Fly.

## Локальный запуск

```bash
python -m stepsignal.run_all
```

Mini App внутри Telegram требует HTTPS. Для локального теста понадобится туннель
(например ngrok) и `MINIAPP_URL` в `.env` с публичным HTTPS-адресом.

## Проверка

```bash
python -m pytest -q
ruff check .
curl https://stepsignal-aramroki.fly.dev/health
```

Ожидаемый ответ: `{"ok":true}`.

## Ограничения

- Это карта подписок, а не карта пожаров в реальном времени.
- Точность оповещений по-прежнему не проверена: нет архива FIRMS и пилотных мест.
- Данные пользователя передаются только доверенным Telegram WebApp после проверки подписи.
