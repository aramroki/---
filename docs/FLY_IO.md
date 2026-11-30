# Запуск на Fly.io

Fly.io запускает наш же `Dockerfile` как контейнер-воркер. Боту **не нужен входящий порт**:
он сам подключается к Telegram API.

## Как это устроено

- `fly.toml` задаёт один процесс `bot = python -m stepsignal.bot`.
- У процесса **нет `[http_service]`**, поэтому Fly Proxy его не останавливает за отсутствие трафика —
  машина работает постоянно.
- `fly volumes create stepsignal_data` создаёт диск, смонтированный в `/app/data`.
  Там живут `settlements.sqlite`, `stepsignal.sqlite`, `pilot.yaml`, `industrial.yaml`, архив.
- `scripts/entrypoint.sh` восстанавливает `pilot.yaml` и `industrial.yaml` из образа,
  если том ещё пуст.
- Секреты задаются командой `fly secrets set` и попадают в окружение контейнера.
  В `.env` на Fly их писать не нужно.

## Стоимость (проверено по документации Fly.io на 30.11.2026)

- New account: `$1` кредит на 7 дней без карты.
- С картой: Free plan даёт **$5 в месяц**, лимит 3 Machines.
- `shared-cpu-1x / 512MB` — **$3.69/мес** при постоянной работе.
- Volume 1 ГБ — **$0.15/мес**.
- Итого ≈ **$3.84/мес**, укладывается в $5.

Если уйти выше $5, организация автоматически переходит на Pay As You Go и весь месяц
тарифицируется с первого цента — следи за Billing в дашборде. Выделенный IPv4 не нужен.

## Команды

```bash
# 1. Войти
fly auth login

# 2. Создать приложение (если `fly.toml` ещё не подхватился)
fly apps create stepsignal

# 3. Создать том (один раз)
fly volumes create stepsignal_data --size 1 --region fra

# 4. Секреты (НЕ присылай их никому)
fly secrets set BOT_TOKEN=ВАШ_ТОКЕН
fly secrets set FIRMS_MAP_KEY=ВАШ_КЛЮЧ

# 5. Деплой одной машиной (по умолчанию Fly делает 2)
fly deploy --ha=false

# 6. Построить базу пунктов внутри тома
fly ssh console --command "python scripts/build_settlements.py"

# 7. Проверка
fly status
fly logs
```

В Telegram отправь боту `/start`.

## Обновление

```bash
fly deploy --ha=false
```

Том не удаляется, база пользователей и пунктов сохраняется.

## Частые ошибки

- `Error: app name is taken` — поменяй `app = "..."` в `fly.toml` на уникальное имя.
- Бот молчит — проверь `fly secrets list` и `fly logs`; `BOT_TOKEN` должен быть настоящим.
- Нет базы пунктов — выполни команду 6 или загрузи готовый `settlements.sqlite` через `fly sftp`.
- machine не стартует — проверь `fly status`; process `bot` не должен иметь http_service.
