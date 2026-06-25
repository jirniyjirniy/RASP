# Отчёт по безопасности (ветка `fix`)

Документ описывает **где были уязвимости**, **как они эксплуатировались** и
**как исправлены**, а также перечисляет добавленные эшелонированные защиты
(defence in depth).

- Уязвимая версия — ветка `vulnerable`.
- Исправленная версия — ветка `fix` (этот документ).
- Сравнить целиком: `git diff vulnerable fix`.

---

## Уязвимость №1 — Stored XSS в чате поддержки

| | |
|---|---|
| Класс | CWE-79 (Stored / Persistent XSS) |
| Где | `frontend/src/admin/ChatInbox.jsx` (компонент `MessageRow`) |
| Поток данных | клиент → WebSocket (`chat/consumers.py`) → БД (`chat.Message.body`) → API (`/api/conversations/<room>/messages/`) → инбокс админки |

### Как было / как эксплуатировалось
Тело сообщения, полностью контролируемое клиентом, рендерилось в инбоксе
оператора как **сырой HTML**:

```jsx
// БЫЛО (уязвимо):
<span dangerouslySetInnerHTML={{ __html: msg.body }} />
```

Полезная нагрузка `"<img src=x onerror=...>"`, отправленная клиентом в чат,
исполнялась в сессии администратора при открытии диалога. Через это можно было:
читать данные админки (`fetch('/api/...')` с сессией жертвы), эксфильтровать их
на сервер атакующего и выполнять действия от имени админа — вплоть до **смены
пароля** (`/django-admin/auth/user/<id>/password/`, форма суперюзера не требует
старый пароль). PoC: `exploits/xss_chat.py`, сценарии — `exploits/PAYLOADS.md`.

### Как починили
Тело сообщения теперь рендерится **как экранированный текст** средствами React
(никакого `dangerouslySetInnerHTML`):

```jsx
// СТАЛО (безопасно):
<span style={{ whiteSpace: "pre-wrap" }}>{msg.body}</span>
```

Уязвимая ветка кода и её переключатель удалены. Бэкенд по-прежнему хранит/отдаёт
тело дословно — это корректно, фикс находится на границе вывода (output
encoding), что и подтверждают тесты.

---

## Уязвимость №2 — Загрузка картинок (Stored XSS через SVG / произвольный файл)

| | |
|---|---|
| Класс | CWE-434 (Unrestricted Upload) → CWE-79 (Stored XSS) |
| Где | `uploads/services.py` (`save_upload`), эндпоинт `POST /api/uploads/` (`api/views.py`) |
| Поток данных | чат-виджет → `/api/uploads/` → файл в `MEDIA_ROOT` → отдача inline на origin приложения |

### Как было / как эксплуатировалось
Загрузка «картинок» не проверяла, что файл — безопасное изображение: принимался
**любой** файл, в т.ч. вредоносный **SVG** (легитимный тип картинки, проходит
`image/*`, но несёт `<script>`/`onload`). Файл отдавался inline как
`image/svg+xml`; при открытии `/media/uploads/x.svg` встроенный JS исполнялся на
origin приложения (stored XSS). Атрибут `accept="image/*"` в UI — лишь подсказка,
не защита. PoC: `exploits/upload_file.py`.

### Как починили (`uploads/services.py`)
Файл принимается, только если выполнены **все** условия:
1. расширение в allow-list (`png/jpg/jpeg/gif/webp`);
2. заявленный `Content-Type` в allow-list;
3. **реальные magic-байты** соответствуют растровому изображению (проверка
   содержимого, а не доверие расширению/типу) — SVG/HTML/скрипт отклоняются;
4. размер в пределах лимита (`MAX_UPLOAD_BYTES`, по умолчанию 5 МБ).

Принятый файл сохраняется под **случайным именем** (`uuid4`). SVG исключён из
allow-list осознанно. Бывший обход по флагу `VULNERABLE` удалён — даже при
`VULNERABLE=1` загрузка остаётся защищённой.

---

## Эшелонированная защита (добавлено сверх двух фиксов)

| Защита | Что делает | Где |
|---|---|---|
| **Content-Security-Policy** | `script-src 'self'` блокирует инлайн-обработчики (даже если экранирование сломается, `<img onerror>` не выполнится); `img-src`/`connect-src` ограничены своим origin → каналы эксфильтрации (`Image().src='//attacker'`, `fetch('//attacker')`) заблокированы; `object-src/frame-ancestors 'none'` | `config/security.py` |
| **X-Content-Type-Options: nosniff** | браузер не «угадывает» тип → не превратит файл в исполняемый | глобально + на отдаче media |
| **Безопасная отдача media** | отдельная вьюха: защита от path traversal (`safe_join`), `nosniff`, корректный `Content-Type` | `config/urls.py` (`serve_media`) |
| **Проверка содержимого загрузок** | magic-байты + лимит размера (анти-spoofing) | `uploads/services.py` |
| **Origin-валидация WebSocket** | чат принимает соединения только с доверенного origin | `config/asgi.py` (`AllowedHostsOriginValidator`) + `ALLOWED_HOSTS` |
| **Referrer-Policy / Permissions-Policy** | меньше утечек referer, отключены лишние API браузера | `config/security.py` |
| **X-Frame-Options: DENY / frame-ancestors** | анти-clickjacking | settings + CSP |
| **Куки** | `SESSION_COOKIE_HTTPONLY`, `SameSite=Lax`; HTTPS-флаги (`Secure`, HSTS) включаются `SECURE_SSL=1` | `config/settings.py` |
| **DEBUG=False по умолчанию** | нет утечки трассировок/настроек | `config/settings.py` |
| **ALLOWED_HOSTS без `*`** | явный список хостов | `config/settings.py` |

> Захват аккаунта через смену пароля (см. уязв. №1) закрывается на нескольких
> уровнях: основной XSS устранён (экранирование), а CSP не даёт исполниться
> инлайн-нагрузке и заблокировал бы канал вывода кредов.

---

## Как проверить, что всё закрыто

```bash
# 1) тесты
uv run pytest -q                         # backend: загрузка/XSS-предусловия
cd frontend && npm run test              # frontend: инбокс экранирует тело

# 2) PoC против запущенного стенда (ожидается «не воспроизводится», exit 1)
uv run python exploits/xss_chat.py    --base http://localhost:8000 --room t   # exit 1
uv run python exploits/upload_file.py --base http://localhost:8000            # exit 1

# 3) заголовки безопасности
curl -sD - -o /dev/null http://localhost:8000/ | grep -i -E 'content-security|nosniff|referrer|permissions'
```

| Проверка | Уязвимая | Fix |
|---|---|---|
| `xss_chat.py` | exit 0 | exit 1 |
| `upload_file.py` | exit 0 | exit 1 |
| CSP/заголовки | нет | присутствуют |
| Загрузка SVG | принимается | 400 |
| Поддельная картинка (`.png` со скриптом) | принимается | 400 |