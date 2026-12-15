# Fluxion — Руководство владельца

Инструкция по запуску и управлению продуктом: деплой сервера, домен и HTTPS,
Stripe-биллинг, смена цен, публикация документации, бэкапы и обновления.
Секреты в этот файл не кладём — только названия переменных окружения.

---

## 1. Что вы управляете

| Компонент | Где живёт | Назначение |
|-----------|-----------|------------|
| Локальное ядро (CLI/агент/RAG) | машина пользователя | бесплатное open-source ядро |
| Pro-лицензии (десктоп) | офлайн, без сервера | одноразовые Ed25519-ключи (раздел 6) |
| Web-приложение (`server/`) | ваш сервер (VPS) | аккаунты, сессии, тарифы, биллинг |
| Ollama + модель | ваш сервер или API-бэкенд | инференс для web-чата |
| Stripe | dashboard.stripe.com | приём платежей |
| Документация | GitHub Pages | публичный сайт |

Схема: пользователь → ваш домен (HTTPS) → Caddy/Nginx → контейнер `fluxion-app` (:8000) → PostgreSQL; Ollama на хосте или облачный API.

---

## 2. Деплой сервера на VPS

### 2.1. Выбор сервера

- **Бюджетный старт (рекомендую)**: VPS 2–4 ГБ RAM без GPU + **API-бэкенд**
  (OpenRouter/Groq) — модель в облаке, платите за токены. `FLUXION_API_KEY`.
- **Полностью свой инференс**: VPS/сервер с ≥16 ГБ RAM (CPU-инференс Qwen-7B
  медленный) или GPU. Ollama на хосте, контейнер достучится сам через
  `host.docker.internal`.
- ОС: Ubuntu 22.04/24.04.

### 2.2. Подготовка VPS

```bash
ssh root@<IP>
adduser fluxion && usermod -aG sudo,docker fluxion
ufw allow OpenSSH && ufw allow 80 && ufw allow 443 && ufw enable

# Docker
curl -fsSL https://get.docker.com | sh

# Код (после публикации репо; до неё — scp/rsync папки проекта)
git clone https://github.com/djonros/fluxion.git /opt/fluxion
cd /opt/fluxion
```

### 2.3. Конфигурация — `.env` рядом с compose

```bash
cd /opt/fluxion
cp config/.env.example .env
nano .env
```

Обязательное и важное:

```ini
# Сгенерируйте: openssl rand -hex 32  (не короче 32 символов — иначе сервер не стартует)
FLUXION_JWT_SECRET=<длинная случайная строка>

# База (пароль придумайте; compose создаст БД сам). Обязателен.
POSTGRES_PASSWORD=<сильный пароль>

# Адреса сайтов, которым можно обращаться к API из браузера (через запятую)
FLUXION_CORS_ORIGINS=https://fluxion.app

# Инференс — вариант А: API-бэкенд
FLUXION_BACKEND=api
FLUXION_API_KEY=sk-or-...
FLUXION_API_BASE_URL=https://openrouter.ai/api/v1
FLUXION_API_MODEL=qwen/qwen2.5-coder-7b-instruct

# Инференс — вариант Б: Ollama на хосте (раскомментируйте)
# OLLAMA_HOST=http://host.docker.internal:11434

# Stripe (см. раздел 4)
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_PRICE_PRO=price_...
STRIPE_PRICE_TEAM=price_...
STRIPE_PRICE_ENTERPRISE=price_...
```

### 2.4. Запуск и проверка

```bash
cd /opt/fluxion
docker compose -f docker-compose.prod.yml --env-file .env up -d --build

docker compose -f docker-compose.prod.yml ps        # оба healthy
curl -fsS http://localhost:8000/api/health          # {"status": "ok", ...}

# Smoke: регистрация + создание сессии
TOKEN=$(curl -s -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "smoke@example.com", "password": "smoke-test-123", "name": "Smoke"}' \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
curl -s -X POST http://localhost:8000/api/sessions \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{}'
```

Логи: `docker compose -f docker-compose.prod.yml logs -f app`.

---

## 3. Домен и доступ из интернета (HTTPS)

### 3.1. DNS

У регистратора домена (например, `fluxion.app`) создайте A-запись:

```
@     A     <IP вашего VPS>
www   A     <IP вашего VPS>
docs  A     <IP вашего VPS>     # если документация будет на своём поддомене
```

### 3.2. Caddy — HTTPS автоматически (рекомендую)

```bash
# на VPS
apt install -y caddy
nano /etc/caddy/Caddyfile
```

```
fluxion.app {
    reverse_proxy localhost:8000
}
```

```bash
systemctl reload caddy
```

Caddy сам получит сертификат Let's Encrypt и будет продлевать его.
Проверка: `curl -fsS https://fluxion.app/api/health`.

Альтернатива — Nginx + certbot (`apt install nginx certbot python3-certbot-nginx`;
`certbot --nginx -d fluxion.app`), но конфиг руками длиннее.

### 3.3. Firewall

Извне открыты только 80/443. Порт 8000 и 5432 наружу не открывать
(`ufw deny 8000` при необходимости) — Caddy проксирует локально.

---

## 4. Stripe — приём платежей

### 4.1. Первый запуск (test-режим)

1. Аккаунт на [dashboard.stripe.com](https://dashboard.stripe.com).
2. **Developers → API keys**: скопируйте `sk_test_...` → `STRIPE_SECRET_KEY`.
3. **Product catalog → Products**: создайте продукты Pro / Team / Enterprise,
   каждому — рекуррентная цена $19 / $49 / $199 в месяц.
   Из цены скопируйте ID `price_...` → `STRIPE_PRICE_PRO` / `_TEAM` / `_ENTERPRISE`.
4. **Developers → Webhooks → Add endpoint**:
   - URL: `https://fluxion.app/api/billing/webhook`
   - События: `checkout.session.completed`,
     `customer.subscription.updated`, `customer.subscription.deleted`,
     `invoice.payment_failed`
   - Signing secret `whsec_...` → `STRIPE_WEBHOOK_SECRET`.
5. Пересоздайте контейнер: `docker compose -f docker-compose.prod.yml --env-file .env up -d`.
6. Тест: зарегистрируйтесь на своём сайте, `GET /api/billing/plans` — тарифы на месте;
   `POST /api/billing/checkout {"plan_id": "pro"}` → перейдите по ссылке и оплатите
   тестовой картой `4242 4242 4242 4242` (любой срок/CVC).
   После оплаты `GET /api/billing/subscription` покажет план `pro`, `active`.

### 4.2. Переход в live

1. В dashboard переключитесь **Live mode** (переключатель Test/Live).
2. Live-ключи `sk_live_...` и создайте live-продукты/цены и live-webhook —
   это *отдельные* ID, не тестовые.
3. Обновите `.env` live-значениями, перезапустите контейнер.

---

## 5. Как менять цены и лимиты

Цена живёт в **двух местах**, их надо синхронизировать:

| Место | Что задаёт | Файл |
|-------|-----------|------|
| `PLANS` в `server/billing/plans.py` | цифру в API (`GET /api/billing/plans`), лимиты запросов/мин | репозиторий |
| Stripe Dashboard → Products | реальное списание денег | Stripe |

Порядок смены цены (пример: Pro $19 → $24):

1. В Stripe создайте **новую Price** ($24) у того же продукта — старую
   заархивируйте (существующие подписки продолжат списания по старой цене,
   новые пойдут по новой).
2. `STRIPE_PRICE_PRO` в `.env` → новый `price_...`.
3. В `server/billing/plans.py` поправьте `price_monthly_usd=24` (это то, что
   сайт показывает пользователям).
4. Лимиты (запросов/мин по категориям `chat`/`crud`/`usage`/`billing`/`default`)
   — только в `plans.py`, поле `limits`.
5. Тесты: `python -m pytest tests/test_w5_billing.py -q`.
6. Деплой заново: `docker compose -f docker-compose.prod.yml --env-file .env up -d --build`.

Чтобы цена менялась без релиза кода — вынесите `price_monthly_usd` в env
(задача на будущее; сейчас значение статическое в `plans.py`).

---

## 6. Продажа Pro-лицензий (десктоп, офлайн)

Монетизация локального ядра — **одноразовые ключи**. Цены (в рублях):

| | Цена | Ключ |
|---|---|---|
| Fluxion Pro | 1 990 ₽ разово | `issue-key.bat <почта> perpetual` |
| Стартовая цена | 990 ₽ — первым 30 покупателям за отзыв | тот же ключ |
| Продление обновлений | 990 ₽ в год | новый ключ: `issue-key.bat <почта> perpetual` |

Цены и текст стартовой скидки задаются в `website/site.json` (блок `pricing`);
сайт пересобирается сам после отправки изменений. Чтобы выключить скидку,
поставьте `launch_price: 0`. Те же цифры продублированы в `README.md`,
`USER_GUIDE.md` и `docs/guides/licensing.md` — при смене цены поправьте и их.

Порядок продажи: покупатель присылает заявку письмом с сайта → вы отвечаете
реквизитами или счётом → после оплаты формируете чек в «Мой налог» →
выпускаете ключ и отправляете файл `.key`. Счётчик стартовых продаж ведите по
журналу `keys\issued\registry.jsonl`.

«Обновления — год» проверяет сама программа. В ключе записана дата выдачи, в
сборке — дата её выпуска (`licensing/release.py`, `RELEASE_DATE`). Pro включён,
если сборка выпущена не позже чем через 365 дней после выдачи ключа; такие
сборки работают у покупателя всегда. Более новая сборка покажет «PRO
(обновления закончились)» и предложит продление. Продление — это просто новый
ключ: год отсчитывается от дня его выдачи. Сроковые ключи — по договорённости. Проверка полностью офлайн: подпись Ed25519,
сервер и телеметрии нет. Веб-биллинг Stripe (раздел 4) — отдельная система
для хостинг-версии.

### 6.1. Ключевая пара

Пара уже сгенерирована: `keys/private.pem` (приватный, только у вас) и
`keys/public.pem`. Проверка, что приватный ключ на месте и валиден:

```bash
python -c "from licensing.issuer import load_private_key; load_private_key(); print('ok')"
```

`keys/` не публикуется (проверьте `.gitignore`). Новая пара — только при
ротации скомпрометированного ключа:

```python
# python - <<EOF
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

key = Ed25519PrivateKey.generate()
Path("keys/private.pem").write_bytes(
    key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
)
pub = key.public_key().public_bytes(
    serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
)
import base64
print(base64.b64encode(pub).decode())  # вставить в licensing/verifier.py -> PUBLIC_KEY_B64
```

**Важно:** после ротации ключа все ранее выданные ключи перестанут проходить
проверку — выпускайте их заново. Публичный ключ живёт в `licensing/verifier.py`
(`PUBLIC_KEY_B64`, DER SPKI в base64) и попадает в релиз.

### 6.2. Выпуск ключа покупателю

Ключ выпускается **только с кодом устройства покупателя** — привязка
обязательна, непривязанных («переносимых») ключей больше нет. Код устройства
клиент присылает вместе с заявкой: в программе — **Помощь → Лицензия…**
(«Код устройства» + кнопка «Копировать») или командой
`python -m licensing.fingerprint` из папки программы.

Проще всего — `issue-key.bat`: спросит почту, срок и код устройства, сохранит
ключ в `keys\issued\<почта>-<дата>.key`, запишет его в журнал и откроет файл в
проводнике, чтобы сразу прикрепить к письму:

```bat
issue-key.bat client@mail.com perpetual AB12-CD34-EF56-7890
```

Вручную:

```bash
# бессрочная (perpetual), привязанная к устройству клиента
python -m licensing.issuer --email customer@example.com --device AB12-CD34-EF56-7890

# годовая
python -m licensing.issuer --email customer@example.com --expires 2027-08-20 --device AB12-CD34-EF56-7890

# в файл сразу
python -m licensing.issuer --email customer@example.com --device AB12-CD34-EF56-7890 > fluxion-license.key
```

Без `--device` выпуск завершится ошибкой: инструмент не выпустит ключ, не
привязанный к компьютеру клиента.

**Отправляйте покупателю файл ключа**, а не строку: в программе он выбирает
**Помощь → Лицензия… → «Загрузить файл ключа…»** или просто перетаскивает
файл в окно, а если файл лежит в «Загрузках», программа сама предложит
активировать его одной кнопкой. Ключ в теле письма тоже сработает — вставкой в
то же окно или командой `/license activate` в CLI. Проверить выданный ключ
можно так же, как это делает приложение:

```bash
python -c "from licensing.verifier import verify_license; print(verify_license('<ключ>'))"
```

### 6.3. Учёт и правила

- Ведите список выданных ключей (email → дата → срок) хотя бы в таблице;
  сами ключи не восстанавливаются из публичного ключа.
- `plan=pro` — единственный платный план локальной лицензии (`free` тоже
  существует для тестов).
- Истёкшая лицензия просто переводит пользователя на free — блокировок нет.
- Приватный ключ не кладите ни в репозиторий, ни в релизные сборки, ни в
  облачные бэкапы без шифрования.

### 6.4. Выпуск ключа с телефона (Android, Termux)

Выпускать ключи можно и без компьютера — с Android-телефона через **Termux**.
Всё бесплатно: Termux — свободный эмулятор терминала, python и библиотека
`cryptography` — свободные, сервера нет (ключ подписывается на телефоне тем
же `licensing.issuer`). Ставьте Termux с F-Droid или из GitHub-релизов, не из
Google Play (там устаревшая сборка).

Разовая настройка:

1. Установите Termux (F-Droid или GitHub), затем в Termux:
   ```bash
   pkg update && pkg install python
   pip install cryptography
   ```
2. Перенесите на телефон два файла: папку `licensing/` из репозитория и
   `keys/private.pem`. Проще всего по USB-кабелю (MTP) или локальной сетью
   (например, `termux-setup-storage`, затем копирование из «Downloads»):
   ```bash
   mkdir -p ~/fluxion/keys
   cp /sdcard/Download/licensing/*.py ~/fluxion/licensing/   # сначала mkdir
   cp /sdcard/Download/private.pem ~/fluxion/keys/
   ```
   Скопируйте и `issue-key-termux.sh` в домашний каталог (`~/issue-key-termux.sh`).
3. Права на запуск и проверка окружения:
   ```bash
   chmod +x ~/issue-key-termux.sh
   cd ~/fluxion && python -c "from licensing.issuer import load_private_key; load_private_key(); print('ok')"
   ```

**Приватный ключ — по кабелю или локальной сети, не через облачные хранилища
и не по публичным каналам** (тот же запрет, что и в 6.3: облачный бэкап —
только с шифрованием). После настройки телефон хранит `private.pem` локально;
папку Termux чужим приложениям не показывайте.

Выпуск ключа:

```bash
~/issue-key-termux.sh
```

Скрипт спросит email клиента, срок (1/3/12/0) и код устройства — как
`issue-key.bat` на компьютере. Код устройства покупатель присылает в заявке
(см. 6.2). Готовый ключ сохраняется в `~/fluxion/keys/issued/` и печатается на
экране; файл клиенту удобно отправить прямо из Termux (`termux-share` откроет
меню «Поделиться» — почта, мессенджер):

```bash
termux-share -a android.intent.action.SEND ~/fluxion/keys/issued/<файл>.key
```

Журнал выдачи тот же: `~/fluxion/keys/issued/registry.jsonl`. Если выпускаете
и с компьютера, и с телефона — журнал на каждом устройстве свой; сводный
список ведите как в 6.3 (email → дата → срок).

---

## 6а. Выпуск новой версии программы

Установленные программы проверяют обновления по последнему релизу на GitHub
(`core/update.py`): тег `vX.Y.Z` сравнивается с `APP_VERSION`.

1. **Версия.** Поставьте дату выпуска в `RELEASE_DATE` (`licensing/release.py`):
   от неё считается период обновлений лицензий; тест проверит, что она совпадает
   с датой раздела в `CHANGELOG.md`. Увеличьте `APP_VERSION` в `desktop_browser/__init__.py` и
   добавьте раздел `## [X.Y.Z] — дата` в `CHANGELOG.md`; первую строку
   `RELEASE_NOTES_RU.md` — «Fluxion X.Y.Z — что нового» (это текст релиза).
   Тест `tests/test_release.py` не даст выпустить версию без этих правок.
2. **Сборка.** `fluxion-build.bat` — Lite (и при желании Full); без вопроса — `fluxion-build.bat --lite` или `--full`.
   Архивы появятся в `dist\artifacts`, с Inno Setup
   (`winget install JRSoftware.InnoSetup --scope user`) — и установщик
   `FluxionSetup-<версия>.exe` с `.sha256`. Без `.sha256` в релизе обновление
   одним кликом в программе откажется ставить установщик.
3. **Проверка без изменений:** `fluxion-release.bat --check` — репозиторий,
   свободен ли тег, тесты.
4. **Выпуск:** `fluxion-release.bat` — покажет изменения, спросит про ваши
   локальные настройки в `config` (обычно их не публикуют), сделает коммит и
   тег, отправит на GitHub и создаст релиз с самыми свежими архивами Lite и Full.
   Для релиза нужен GitHub CLI (`winget install GitHub.cli`, затем
   `gh auth login`); без него батник подскажет, как оформить релиз на сайте.
5. После отправки CI прогонит тесты: вкладка **Actions** на GitHub.

GitHub не принимает файлы релиза больше 2 ГБ: Full-сборка (~2,9 ГБ) такой
лимит превышает, батник её пропустит. Её можно выложить отдельно (облако,
свой сервер) и дать ссылку в тексте релиза, или разбить архив на тома
(`7z a -v1900m`).

Если папка проекта скачана архивом (без `.git`), батник предложит подключить
её к репозиторию: файлы не меняются, git только сравнит их с версией на GitHub.

### Подпись кода (необязательно)

Без подписи Windows SmartScreen предупреждает «Неизвестный издатель». Подпись
включается переменными окружения перед `fluxion-build.bat`; без них сборка
идёт как обычно, без подписи. Подписываются `FluxionBrowserLite.exe` (до
упаковки `.7z`), установщик и его деинсталлятор (через `SignTool` Inno Setup).

| Переменная | Что это |
|------------|---------|
| `FLUXION_SIGN_THUMBPRINT` | SHA1-отпечаток сертификата подписи кода в хранилище пользователя или на токене: подписывает `signtool` |
| `FLUXION_SIGNTOOL_CMD` | Своя команда подписи (облачная подпись Certum SimplySign, SSL.com eSigner и т. п.); `{file}` заменяется путём к файлу |
| `FLUXION_SIGN_TIMESTAMP` | Сервер метки времени, по умолчанию `http://timestamp.digicert.com` |
| `SIGNTOOL` | Путь к `signtool.exe`, если его нет в PATH и в Windows Kits (`winget install Microsoft.WindowsSDK.10.0.26100`) |

```
set FLUXION_SIGN_THUMBPRINT=0123456789ABCDEF0123456789ABCDEF01234567
fluxion-build.bat --lite
```

Проверить подпись: свойства файла → «Цифровые подписи», или
`powershell Get-AuthenticodeSignature dist\artifacts\FluxionSetup-*.exe`.
Сертификат с подписью ещё не убирает предупреждение сразу: SmartScreen
доверяет издателю, когда у него накопится репутация.

## 7. Сайт: загрузки и документация

Сайт публикуется на GitHub Pages автоматически
(`.github/workflows/pages.yml`) при каждой отправке в `main`, если изменились
сайт, документация, пресеты или каталог моделей:

- `https://djonros.github.io/Fluxion/` — страница загрузки: программа, модели,
  пресеты обучения (`website/`, собирается `scripts/build_site.py`);
- `https://djonros.github.io/Fluxion/docs/` — документация (MkDocs).

**Один раз:** на GitHub **Settings → Pages → Build and deployment → Source:
GitHub Actions**. Если раньше документация публиковалась через
`mkdocs gh-deploy` в ветку `gh-pages`, эту ветку можно удалить. Запустить
публикацию вручную: вкладка **Actions → Website → Run workflow**.

Откуда берутся данные:

- **Кнопки загрузки** страница берёт из последнего релиза на GitHub прямо в
  браузере посетителя: новый релиз появляется на сайте без пересборки.
  Файлы ищутся по именам `FluxionBrowser-Lite-*.7z` и `FluxionBrowser-Full-*.7z`.
- **Full-сборка больше лимита GitHub (2 ГБ).** Выложите её в облако или на свой
  сервер и укажите ссылку в `website/site.json` (`full_download_url`); без неё
  кнопка Full ведёт на страницу выпуска.
- **Модели** — из каталога программы (`core/model_manager.py`),
  **пресеты** — из `presets/training/*.json`. Новый пресет: добавьте файл
  (формат — в `docs/guides/finetune.md`), тест `tests/test_training_presets.py`
  проверит его, а сайт опубликует после отправки.

Проверить локально:

```bash
python scripts/build_site.py --out _site           # страница загрузки
python -m mkdocs build --site-dir _site/docs       # документация (pip install mkdocs-material)
python -m http.server -d _site 8000                # открыть http://localhost:8000
```

Свой домен (например, `fluxion.app`): DNS — CNAME на `djonros.github.io`, в
Settings → Pages укажите custom domain, GitHub выдаст HTTPS. После этого
поменяйте `site_url` в `website/site.json`: от него зависит картинка при
пересылке ссылки в мессенджерах.

---

## 8. Эксплуатация

### Бэкапы (главное — база)

```bash
# ежедневный дамп, cron в 3:00
crontab -e
0 3 * * * docker exec fluxion-db-prod pg_dump -U fluxion fluxion | gzip > /var/backups/fluxion-$(date +\%F).sql.gz
```

Восстановление: `gunzip -c dump.sql.gz | docker exec -i fluxion-db-prod psql -U fluxion fluxion`.

### Обновление на новую версию

```bash
cd /opt/fluxion
git pull
docker compose -f docker-compose.prod.yml --env-file .env up -d --build
```

Перед большим обновлением — дамп базы (команда выше).

### Мониторинг

- `GET /api/health` — статус приложения, Ollama, RAG, web (ставьте
  uptime-проверку: UptimeRobot / Better Stack — бесплатно).
- `docker compose -f docker-compose.prod.yml logs -f app` — логи;
  ошибки и usage пишутся в базу (таблица usage logs).
- Место на диске: `docker system df`, образы ~0.5 ГБ + том Postgres.

### Частые проблемы

| Симптом | Причина / решение |
|---------|-------------------|
| `/api/health` → `ollama_available: false` | Ollama не запущен на хосте или `OLLAMA_HOST` неверный; либо переключитесь на API-бэкенд |
| 429 у пользователей | Лимиты тарифа (`plans.py`); это норма — проверьте, какой тариф |
| Webhook не доходит | URL недоступен из интернета (DNS/HTTPS), неверный `STRIPE_WEBHOOK_SECRET`, порт 8000 закрыт прокси |
| Оплата прошла, план не сменился | Смотрите `logs app` на `_handle_event`; проверьте события вебхука в dashboard |
| Контейнер БД не healthy | Неверный `POSTGRES_PASSWORD` при первом старте (том уже инициализирован) — поправьте или пересоздайте том |

---

## 9. Чек-лист запуска в прод (сводно)

1. [ ] VPS создан, ufw: 22/80/443
2. [ ] Репо склонировано, `.env` заполнен (`FLUXION_JWT_SECRET`, `POSTGRES_PASSWORD`, инференс)
3. [ ] `docker compose -f docker-compose.prod.yml up -d --build`, health OK
4. [ ] DNS A-запись → IP, Caddy настроен, `https://<домен>/api/health` отвечает
5. [ ] Stripe: продукты/цены, webhook, test-оплата `4242…` прошла, план сменился
6. [ ] Live-ключи включены, тестовый юзер не имеет доступа
7. [ ] Cron-бэкап базы настроен, uptime-мониторинг добавлен
8. [ ] Сайт и документация опубликованы (раздел 7: Pages → GitHub Actions, вкладка Actions → Website)
