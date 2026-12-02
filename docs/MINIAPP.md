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

### Если браузер пишет ERR_NAME_NOT_RESOLVED

Это локальный DNS-провайдер не знает `*.fly.dev`, а не ошибка приложения.
Проверка через публичный DNS должна дать IP:

```powershell
nslookup stepsignal-aramroki.fly.dev 8.8.8.8
```

Лечение: поставить публичный DNS на устройстве или роутере — `8.8.8.8` и `1.1.1.1`,
затем `ipconfig /flushdns`. На телефоне: Wi-Fi → настройка сети → DNS вручную.
Проверка, что сервис жив, независимо от DNS:

```powershell
curl.exe -k --resolve stepsignal-aramroki.fly.dev:443:66.241.125.116 https://stepsignal-aramroki.fly.dev/health
```

Должно вернуть `{"ok":true}`.

IP-адреса выделяются один раз командами:
`fly ips allocate-v4 --shared --app stepsignal-aramroki` и
`fly ips allocate-v6 --app stepsignal-aramroki`.

## Ограничения

- Это карта подписок, а не карта пожаров в реальном времени.
- Точность оповещений по-прежнему не проверена: нет архива FIRMS и пилотных мест.
- Данные пользователя передаются только доверенным Telegram WebApp после проверки подписи.
