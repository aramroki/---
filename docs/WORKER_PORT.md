# Порт на Cloudflare Workers + D1 (пошагово)

Архитектура: **Telegram webhook → Worker → D1**. Long polling не используется.

## Статус

- [x] Этап 1: каркас Worker, D1-схема, webhook, базовые команды
- [ ] Этап 2: поиск мест, подписки, радиус, лимит 5
- [x] Этап 3: FIRMS, Cron Triggers, погода, правила угрозы (нужен `FIRMS_MAP_KEY`)
- [x] Этап 4: Mini App на Worker + D1 (карта, список, удаление, initData)
- [x] Этап 5: деплой, webhook, меню, мониторинг, проверка D1
- Fly.io больше не используется: Telegram webhook смотрит на Worker.

## Этап 1: что уже есть

`worker/` — отдельный TypeScript-проект:

- `src/index.ts` — HTTP-хендлер: `/health` и `/webhook/<WEBHOOK_SECRET>`;
- `src/db.ts` — пользователи/подписки/alerts в D1;
- `src/i18n.ts` — RU/KZ и обязательная пометка про 112;
- `src/telegram.ts` — вызовы Bot API;
- `schema.sql` — таблицы `users`, `subscriptions`, `alerts`, `settlements`.

Команды этапа 1: `/start`, `/help`, `/about`, `/my`, `/stats`, `/lang`, `/map`, `/stop`.

Проверка перед деплоем:

```bash
cd worker
npm install
npm run typecheck
npm test
```

## Подготовка Cloudflare (нужен твой вход)

```bash
cd worker
npx wrangler login
npx wrangler d1 create stepsignal
```

Скопируй `database_id` из вывода в `wrangler.toml` вместо `PLACEHOLDER_D1_ID`.
Имя Worker уже выставлено в `divine-grass-5d04zeryon` — деплой заменит текущий
«Hello World» на этом же адресе.

```bash
npx wrangler d1 execute stepsignal --file=schema.sql --remote
npx wrangler secret put BOT_TOKEN
npx wrangler secret put WEBHOOK_SECRET
npx wrangler deploy
```

`WEBHOOK_SECRET` — случайная строка без пробелов; именно она будет в URL вебхука.
**Не присылай токен и секрет в чат.**

После деплоя Telegram нужно сообщить адрес вебхука:

```bash
curl -F "url=https://divine-grass-5d04zeryon.aramrokofficial.workers.dev/webhook/СЕКРЕТ" \
  https://api.telegram.org/bot<BOT_TOKEN>/setWebhook
```

Проверка:

```bash
curl https://divine-grass-5d04zeryon.aramrokofficial.workers.dev/health
```

Ожидаемо: `{"ok":true}`.

## Финальная проверка

- Worker: `https://divine-grass-5d04zeryon.aramrokofficial.workers.dev/health` → `{"ok":true}`
- Cron: `*/20 * * * *`
- D1: 16 764 пункта, пользователи и подписки создаются через бота.
- `getWebhookInfo`: `pending_update_count: 0`, ошибок нет.
- Секреты заданы: `BOT_TOKEN`, `WEBHOOK_SECRET`, `FIRMS_MAP_KEY`.
- Mini App открывается через синюю кнопку Menu и `/map`.

Если Fly-приложение ещё существует — удали его в Fly Dashboard, чтобы не платить за него:
App → Settings → Delete app. Наш `fly` CLI в этом сеансе не запускается, поэтому удаление
остаётся за тобой.

## Почему webhook, а не polling

Workers — request-driven окружение: он не может держать постоянный long polling.
Webhook приходит как HTTP POST, Worker отвечает и завершается. Опрос FIRMS будет
сделан через Cron Triggers на следующем этапе.

## Авторы

Айтхожин Амир (Aitkhozhin Amir), Матвеев Артём (Matveev Artem), 2026, Казахстан.
