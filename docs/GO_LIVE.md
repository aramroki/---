# Чек-лист: бот работает всегда, без домашнего ПК

Этот документ — пошаговый план для одного варианта: **Telegram-бот в облаке**.
Веб-сайт не нужен: Telegram подключается к Bot API сам, входящие порты открывать не надо.

## 0. Что нужно заранее

1. Репозиторий на GitHub/GitLab (публичный или с deploy key).
2. `BOT_TOKEN` от [@BotFather](https://t.me/BotFather).
3. `FIRMS_MAP_KEY` от [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/api/map_key/).
4. Локально построенная `data/settlements.sqlite` (или готовность построить её на сервере).

## 1. Сервер

Вариант A — Oracle Cloud Always Free (бесплатно постоянно):

- зарегистрироваться, создать VM `VM.Standard.A1.Flex` (ARM), Ubuntu, **2 OCPU / 12 ГБ**
  (актуальные лимиты 2026 года сверены с [официальной документацией](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm));
- если пишет «out of host capacity» — попробовать другой availability domain или позже;
- на выходе: IP-адрес и SSH-ключ.

Вариант B — любой маленький VPS (Hetzner/Timeweb/AWS Lightsail): согласовать цену заранее.

## 2. Первый запуск на сервере

> **Важно:** репозиторий должен быть **Public**, иначе сервер не сможет клонировать
> его по HTTPS, а ссылка `raw.githubusercontent.com` будет отдавать 404.
> Секретов в репозитории нет (`.env` в `.gitignore`), поэтому публичный доступ безопасен.
> Если хотите оставить репозиторий приватным — используйте deploy key или PAT на сервере.

Одной командой (скрипт сам поставит Docker, клонирует репозиторий и создаст `.env`;
требует публичного репозитория):

```bash
curl -fsSL https://raw.githubusercontent.com/aramroki/---/main/deploy/oracle_setup.sh -o setup.sh
bash setup.sh
```

Скрипт на первом запуске создаст `.env` и попросит заполнить его. После этого запусти
`bash setup.sh` второй раз — он построит базу и поднимет бота.

Если хочешь делать вручную:

```bash
sudo apt update && sudo apt install -y docker.io docker-compose-plugin git
git clone https://github.com/aramroki/--- StepSignal
cd StepSignal
cp .env.example .env
nano .env          # вставить BOT_TOKEN и FIRMS_MAP_KEY
sudo docker compose build
sudo docker compose run --rm bot python scripts/build_settlements.py
sudo docker compose up -d
sudo docker compose ps
sudo docker compose logs -f bot
```

Если строить базу на сервере не хочется, скопируй её с ПК:

```powershell
scp data\settlements.sqlite user@SERVER_IP:~/StepSignal/data/
```

## Другие варианты сервера

Если Oracle не подходит:

| Вариант | Плюсы | Минусы |
| --- | --- | --- |
| Oracle Cloud Always Free | 2 OCPU / 12 ГБ, бесплатно постоянно | нужна карта, иногда нет мощности |
| Google Cloud Free Tier | 1 `e2-micro` бесплатно постоянно | всего 1 ГБ ОЗУ, только регионы США, карта обязательна; внешний IPv4 тарифицируется отдельно, лимиты могут измениться с уведомлением |
| VPS Timeweb / VDSina / Hetzner / Lightsail | проще всего, предсказуемо | платно (~200–400 ₽/мес или несколько $) |
| Render / Fly / Vercel | деплой как сервис | бесплатные планы засыпают — боту это плохо |

### Google Cloud пошагово

1. Открой `https://console.cloud.google.com`, войди через Google-аккаунт.
2. Выбери/создай проект, например `stepsignal`.
3. **Billing → Link a billing account.** Если аккаунта нет — оформи Free Trial
   ($300 на 90 дней, нужна карта).
4. **Billing → Budgets & alerts → Create budget**: лимит `$1`, уведомления на 50% и 100%.
   Это защитит от сюрпризов.
5. **Compute Engine → VM instances → Create instance**:
   - Name: `stepsignal-bot`
   - Region: `us-central1` (Iowa) — только `us-central1`, `us-west1`, `us-east1` бесплатны;
   - Machine type: **e2-micro** (0.25 vCPU, 1 ГБ);
   - Boot disk: Ubuntu 22.04/24.04, **30 GB Standard persistent disk**;
   - Firewall: галочки HTTP/HTTPS **не нужны**;
   - SSH key: можно добавить свой публичный ключ или позже нажать кнопку **SSH** в списке VM.
6. Нажми **Create**, дождись зелёного статуса.
7. В списке VM нажми **SSH** — откроется терминал браузера.
8. Выполни те же команды, что и в разделе 2 (`curl ... setup.sh`, затем `nano .env`, затем снова `bash setup.sh`).

**Важно:** не резервируй статический IP — он платный. Эфемерного IP достаточно,
потому что бот только исходит в интернет, а не принимает подключения.

### Ошибка «No active billing accounts»

Значит, пробный период ($300 / 90 дней) закончился или billing-аккаунт закрыт.
Бесплатную VM всё равно нельзя создать без активного billing. Варианты:

1. Открой `https://console.cloud.google.com/billing` → найди закрытый аккаунт →
   **Reactivate / Upgrade to paid** (если кнопка доступна).
2. Создай **новый billing account** с картой в том же Google-аккаунте.
3. Используй другую Google-почту, которая ещё не пробовала Free Trial:
   - зайди в инкогнито/другой профиль браузера, иначе Google автоматически войдёт в старый аккаунт;
   - создай новый Gmail;
   - для подтверждения понадобится телефон и карта;
   - если карта уже использовалась в закрытом аккаунте, Google может отказать —
     тогда переходи к варианту 4.
4. Если при активации trial Google пишет про неверный CVV/срок действия
   (`OR_MIVEM_02`) — это отказ платёжной проверки: проверь CVV, месяц/год, адрес
   биллинга и что карта поддерживает онлайн-платежи за рубежом. Часто помогает другая
   карта Visa/Mastercard родителя. Не отправляй данные карты никому.
5. Если Google даёт **OR_BACR2_59** («Billing setup can't be completed») — это общий
   отказ проверки Google, а не ошибка карты конкретно. По [официальному чеклисту](https://docs.cloud.google.com/support/docs/troubleshoot-signup):
   отключи VPN/прокси и adblock/Brave Shields для сайта, открой инкогнито Chrome,
   включи 2FA на Google-аккаунте, введи имя и адрес **точно как в банке**,
   используй обычную Visa/Mastercard с международными и регулярными платежами
   (не предоплатную/виртуальную), проверь нет ли непогашенных балансов и дублей
   платежных профилей. Если за 2 попытки не проходит — переходи на VPS.
6. Если ни один вариант не подходит — переходи на Oracle Cloud или VPS:
   `deploy/oracle_setup.sh` работает и там.

> **Про Google отдельно:** $300 — это не кредит в долг и его не надо возвращать.
> Это подарочный баланс на 90 дней, который просто сгорает, если не использовать.
> Бесплатные лимиты Free Tier не расходуют эти $300. Но карта нужна всегда.

> $300 и 90 дней — это пробный период, он закончится.
> Бесплатный `e2-micro` остается и после него, если billing-аккаунт активен и вы в лимитах.
> Но карта нужна всегда, а внешний IP и трафик сверх квоты могут дать маленький счет.
> Поставь Budget alert на $1 в консоли Google, чтобы не получить сюрприз.

### Рекомендуемый платный VPS: VDSina

По данным сайта на октябрь 2026: тариф **Standard 1 vCPU / 2 ГБ / 50 ГБ NVMe**
стоит около **600 ₽/мес** (посуточно ~20 ₽/день). Этого хватает с запасом.

1. Зарегистрируйся на `https://vdsina.ru`.
2. Пополни баланс хотя бы на 600–700 ₽.
3. Создай VPS: **Standard 1/2/50**, OS **Ubuntu 22.04/24.04**, локация Россия или Нидерланды.
4. В панели после создания покажут **IP** и **пароль root**.
5. Подключись из PowerShell: `ssh root@IP` (введи пароль).
6. Выполни те же команды:

```bash
curl -fsSL https://raw.githubusercontent.com/aramroki/---/main/deploy/oracle_setup.sh -o setup.sh
bash setup.sh
```

Скрипт сам определит, что ты `root`, и не будет вызывать `sudo`.

Если карта не проходит — попробуй Timeweb или Hetzner (CX23, около €4–5/мес).

Скрипт `deploy/oracle_setup.sh` работает и на Oracle (`ubuntu` + sudo), и на VPS с `root`
(сам определяет нужен ли `sudo`).

Для Google Cloud: регион `us-central1` / `us-west1` / `us-east1`, тип `e2-micro`,
Ubuntu. Дальше те же команды из раздела 2.

## 3. Проверка

1. Написать боту `/start`, `/about`, `/search`, `/my` — должен ответить.
2. `python scripts/healthcheck.py` внутри контейнера:
   `sudo docker compose exec bot python scripts/healthcheck.py`.
3. В логах не должно быть `CRITICAL`, токенов и ключей.
4. `docker compose restart` — бот поднимается снова.

## 4. Обновление

```bash
cd StepSignal
git pull
sudo docker compose up -d --build
```

`restart: unless-stopped` поднимает контейнер после перезагрузки сервера.

## 5. Мониторинг

- `sudo docker compose logs --tail=200 bot`
- раз в час в логах счётчики `HealthSnapshot`
- `python scripts/load_test.py` — локальная нагрузка, не замер Telegram

## 6. Расширение охвата сёл

Если в базе нет нужного аула:

1. через `/coords` в боте — для одного места;
2. или пакетно: подготовить CSV с колонками `name,lat,lon` (и опционально
   `name_ru,name_kk,region,district,place,population`) и выполнить:

```bash
python scripts/merge_settlements.py data/missing_villages.csv
```

Координаты берутся только из CSV; скрипт не придумывает названия и не трогает
существующие записи OSM/GeoNames.

## 7. Честно про точность

Бот работает по всей стране для мест из базы и заданных координат, но
**проверенная точность не заявлена**, пока нет архива FIRMS, пилотных мест
и размеченной истины. См. `README.md` → «Честность охвата».
