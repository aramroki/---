# Запуск 24/7, мониторинг и нагрузочный тест

## 1. Подготовка (обязательно)

1. Скопируй `.env.example` в `.env` и вставь реальные `BOT_TOKEN` и `FIRMS_MAP_KEY`.
2. Построй базу пунктов: `python scripts/build_settlements.py`.
3. Проверь окружение: `python scripts/healthcheck.py`.

**Никогда не коммить `.env`** — он в `.gitignore` и `.dockerignore`.

## 2. Вариант A: Docker (рекомендуется)

```bash
cd StepSignal
docker compose up -d --build
docker compose ps
docker compose logs -f bot
```

Обновление:

```bash
git pull
docker compose up -d --build
docker compose image prune -f
```

`restart: unless-stopped` поднимает бота после перезагрузки сервера.
`HEALTHCHECK` раз в 5 минут запускает `scripts/healthcheck.py`.

Проверка вручную:

```bash
docker compose exec bot python scripts/healthcheck.py
```

## 3. Вариант C: облако (чтобы не зависеть от домашнего ПК)

Боту нужен сервер, работающий круглосуточно. Практические варианты:

### Oracle Cloud Always Free (почти бесплатно)

По [официальной документации Oracle](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm),
Always Free даёт ARM-VM `VM.Standard.A1.Flex` — **2 OCPU и 12 ГБ памяти**, 200 ГБ
хранилища. Лимиты 2026 года уменьшены с 4/24 до 2/12; проверяй актуальное значение
в консоли. Карта обычно нужна только для подтверждения личности. Часто бывает
«out of host capacity» — попробуй другой availability domain или зайди позже.

После создания Ubuntu-VM:

```bash
# на сервере
sudo apt update && sudo apt install -y docker.io docker-compose-plugin git
git clone <URL_вашего_репозитория> StepSignal
cd StepSignal
cp .env.example .env       # заполнить BOT_TOKEN и FIRMS_MAP_KEY
python3 scripts/build_settlements.py   # или скопировать data/settlements.sqlite
sudo docker compose up -d --build
sudo docker compose logs -f bot
```

### Платный VPS (проще и предсказуемее)

Hetzner, Timeweb, AWS Lightsail и другие дают маленький VPS примерно за несколько
долларов в месяц. Алгоритм тот же: Docker compose + `restart: unless-stopped`.

Важно: домен и веб-сайт для работы **бота не нужны** — Telegram подключается к API
сам. Для веб-панели понадобится отдельный HTTP-сервис и reverse proxy.

## 4. Вариант B: systemd (Linux без Docker)

Файл `deploy/stepsignal.service` — шаблон. Замени `User` и `WorkingDirectory` на свои,
затем:

```bash
sudo cp deploy/stepsignal.service /etc/systemd/system/stepsignal.service
sudo systemctl daemon-reload
sudo systemctl enable --now stepsignal
sudo systemctl status stepsignal
journalctl -u stepsignal -f
```

`Restart=always` и `RestartSec=10` перезапускают бота при падении.

## 5. Мониторинг

- Логи пишутся в консоль и (если задан `LOG_FILE`) в ротируемый файл `logs/stepsignal.log`
  (до 10 МБ, 3 копии).
- Токены и ключи в логи **не попадают**: httpx переведён на WARNING, а в URL FIRMS
  ключ не логируется намеренно.
- Раз в час в лог пишутся счётчики `HealthSnapshot`: `alerts_enqueued`, `messages_sent`,
  `retries`, `api_errors`, `blocked_users`.
- `python scripts/healthcheck.py` проверяет конфигурацию, обе SQLite-базы и отсутствие
  `CRITICAL` в последних 50 строках лога; код выхода 1 означает проблему.

Что делать при росте `api_errors`: проверить сеть и ключ FIRMS, посмотреть логи
`stepsignal.firms.client` / `stepsignal.weather.client`. При росте `blocked_users` —
это нормальная чистка заблокировавших бот.

## 6. Нагрузочный тест на фиктивных подписчиках

```bash
python scripts/load_test.py --subscribers 1000 --clusters 200 --messages 60
```

Скрипт:

- создаёт фиктивных пользователей и подписки во временной SQLite-базе;
- меряет время построения и запросов `SubscriptionIndex` (BallTree);
- прогоняет `BroadcastQueue` через фиктивного бота без обращения к Telegram;
- пишет результаты в `data/results/load_test.csv`.

Это **локальная оценка**, а не замер Telegram: реальная сеть и лимиты провайдера
здесь не участвуют.

## 7. Что остаётся сделать вручную

- вставить пилотные сёла в `data/pilot.yaml`;
- положить архив FIRMS в `data/archive/`;
- при наличии разметки — `data/archive/truth.csv`;
- запустить `python scripts/backtest.py` и `/stats` в боте.
