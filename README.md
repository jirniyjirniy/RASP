# RASP — учебный стенд (ветка `fix`, уязвимости исправлены)

> ✅ **Это ветка с исправлениями.** Обе уязвимости закрыты:
> - **Stored XSS** — инбокс админки рендерит тело сообщения как экранированный
>   текст (без `dangerouslySetInnerHTML`).
> - **Загрузка файлов** — принимаются только растровые изображения
>   (png/jpg/jpeg/gif/webp); SVG и любые другие файлы отклоняются, имя файла
>   рандомизируется.
>
> Флаг `VULNERABLE` теперь косметический (по умолчанию выключен) и **не**
> возвращает уязвимости. Уязвимая версия — в ветке `vulnerable`.
>
> Описание самих уязвимостей и шаги их эксплуатации см. в ветке `vulnerable`.

Небольшой интернет-магазин «ShopLab» с поддержкой через чат: витрина товаров,
плавающий чат-виджет (сообщения + загрузка картинок) и админка с управлением
товарами и инбоксом диалогов.

## Стек

| Слой | Технологии |
|---|---|
| Backend | Django 6, Django REST Framework, Channels (WebSocket), Daphne (ASGI) |
| Frontend | React 18, Vite, Ant Design (SPA) |
| БД | PostgreSQL (в docker-compose), SQLite (фолбэк для тестов/CI) |
| Раздача статики | WhiteNoise (отдаёт собранный SPA в проде) |

## Уязвимости

1. **Stored XSS в чате поддержки** — сообщение клиента проходит по WebSocket,
   сохраняется в БД и рендерится в инбоксе админки **без экранирования**
   (в React — через `dangerouslySetInnerHTML`). Код атакующего исполняется в
   сессии оператора.
2. **Некорректная валидация загрузки картинок** — эндпоинт загрузки «картинок»
   в чат не проверяет, что файл действительно безопасное изображение. Основной
   вектор — **вредоносный SVG**: это легитимный тип картинки (проходит
   `image/*`), но умеет нести JavaScript (`<script>`/`onload`). Файл сохраняется
   и отдаётся **inline** как `image/svg+xml`; при открытии `/media/uploads/x.svg`
   код исполняется на origin приложения. (В уязвимом режиме сервер примет и
   вовсе любой файл, например `.html`.)

### Data-flow

```
                          ┌──────────────────────────────────────────────┐
                          │                  ShopLab                      │
   Клиент (браузер)       │                                               │
   ┌───────────────┐      │   ┌────────────┐      ┌──────────────────┐    │
   │  Чат-виджет    │──WS──┼──▶│  Channels  │─────▶│   PostgreSQL     │    │
   │  (сообщение/   │      │   │  consumer  │      │   (Message)      │    │
   │   картинка)    │◀─WS──┼───│            │◀─────│                  │    │
   └───────┬───────┘      │   └────────────┘      └────────┬─────────┘    │
           │              │                                 │              │
           │ POST /api/uploads/  (vuln #2)                  │ GET /api/... │
           ▼              │                                 ▼              │
   ┌───────────────┐      │                        ┌──────────────────┐    │
   │  /media/...    │◀─────┼── inline (text/html)   │  Админка (React) │    │
   │  (любой файл)  │      │                        │  инбокс чатов    │    │
   └───────────────┘      │                        │  dangerouslySet  │◀── оператор
                          │            vuln #1 ────▶│  InnerHTML       │    (жертва XSS)
                          └────────────────────────┴──────────────────┘
```

## Переключатель режима: `VULNERABLE`

Весь стенд управляется одним флагом окружения **`VULNERABLE`**:

- `VULNERABLE=1` (по умолчанию) — активны уязвимые ветки кода.
- `VULNERABLE=0` — активны исправленные ветки (фикс), уязвимости закрыты.

Флаг отдаётся фронтенду через `GET /api/config/`, поэтому одна кодовая база
демонстрирует и «уязвимо», и «пофикшено».

## Запуск через Docker (рекомендуется)

```bash
docker compose up --build
```

Открыть **http://localhost:8000**.

- Витрина: `/`
- Админка (React): `/admin` — логин **admin / admin**
- Django-admin: `/django-admin/`

Запуск в режиме фикса:

```bash
VULNERABLE=0 docker compose up --build
```

Остановить: `docker compose down` (или `down -v`, чтобы снести данные).

## Запуск для разработки (без Docker)

Нужны Python 3.14+ с [uv](https://docs.astral.sh/uv/) и Node 20+.

```bash
# 1) бэкенд (Django + Channels), терминал 1
uv sync
uv run python manage.py migrate
DJANGO_SUPERUSER_PASSWORD=admin uv run python manage.py createsuperuser --noinput --username admin --email admin@example.com
uv run python manage.py loaddata initial_products
VULNERABLE=1 uv run daphne -b 127.0.0.1 -p 8000 config.asgi:application

# 2) фронтенд (Vite dev), терминал 2
cd frontend
npm install
npm run dev          # http://localhost:5173 (проксирует /api, /ws на :8000)
```

В dev открывать **http://localhost:5173**.

## Как воспроизвести уязвимости

### Vuln #1 — Stored XSS (в браузере)

1. Открой витрину, нажми пузырь чата снизу-справа, отправь сообщение:
   ```
   <img src=x onerror=alert('XSS-in-admin-session')>
   ```
2. Зайди в админку (`/admin`, admin/admin) → раздел **Chats** → выбери свой
   диалог. В уязвимом режиме **выскочит alert** прямо в сессии оператора.

### Vuln #2 — Загрузка картинок (вредоносный SVG, в браузере)

1. Создай файл `evil.svg`:
   ```xml
   <svg xmlns="http://www.w3.org/2000/svg" onload="alert(document.cookie)">
     <script>alert('pwned-via-svg')</script>
   </svg>
   ```
2. В чат-виджете нажми скрепку и загрузи `evil.svg` (это «картинка», UI её
   принимает).
3. Кликни по картинке в чате (или открой `/media/uploads/evil.svg` напрямую) —
   браузер отрендерит SVG как документ и **выполнит скрипт** на origin
   приложения. То же сработает у оператора в инбоксе, когда он откроет
   «скриншот» клиента.

   > UI ставит `accept="image/*"`, но это лишь подсказка диалога выбора файла,
   > не защита. В уязвимом режиме сервер примет и `.html`, и любой другой файл.

### PoC-скрипты (автоматически)

```bash
uv run python exploits/xss_chat.py     --base http://localhost:8000 --room pwned
uv run python exploits/upload_file.py  --base http://localhost:8000
```

Код возврата `0` — уязвимость воспроизведена, `1` — нет (например, в режиме фикса).

## Как проверить фикс

Запусти стенд с `VULNERABLE=0` и повтори шаги выше:

```bash
VULNERABLE=0 docker compose up --build
uv run python exploits/xss_chat.py    --base http://localhost:8000 --room pwned   # exit 1
uv run python exploits/upload_file.py --base http://localhost:8000                # exit 1
```

В режиме фикса:
- XSS: тело сообщения рендерится как **экранированный текст** (не исполняется).
- Загрузка: разрешены только **растровые изображения** (png/jpg/jpeg/gif/webp);
  **SVG и любые другие файлы отклоняются** (HTTP 400), разрешённые сохраняются
  под случайным именем.

## Тесты

```bash
# backend (pytest): обе уязвимости на уровне бэкенда + предусловия XSS
uv run pytest -q

# frontend (vitest): XSS-сток в React (инъекция HTML vs экранирование)
cd frontend && npm run test
```

CI (GitHub Actions, `.github/workflows/ci.yml`) гоняет: backend pytest, frontend
build+vitest и e2e-прогон обоих PoC через `docker compose`.

## Структура проекта

```
config/            настройки Django, ASGI/WSGI, маршруты, флаг VULNERABLE
api/               DRF API: товары, auth, конфиг, диалоги/сообщения, загрузка
shop/              модель Product (+ фикстура товаров)
chat/              модель Message, WebSocket-consumer (Channels)
uploads/           модель Upload, логика загрузки (vuln/fix) — services.py
frontend/          React + Vite + Ant Design (витрина, чат-виджет, админка)
exploits/          PoC-скрипты для обеих уязвимостей
tests/             pytest security-тесты
Dockerfile         multi-stage: сборка SPA + бэкенд на Daphne
docker-compose.yml web + postgres
```

## Заметки

- Учётка `admin/admin` и `SECRET_KEY` захардкожены намеренно — это учебный стенд.
- `DEBUG=1`, `ALLOWED_HOSTS=['*']` — допустимо только локально.
- Фикс реализован через флаг `VULNERABLE`; отдельная git-ветка с «чистым» фиксом
  ведётся отдельно (см. процесс ревью).