
# Развёртывание To-Do List API

## 1. Текущее состояние

Проект команды 404.

На текущем этапе используется локальный production-стенд
на ноутбуке разработчика (ситуация I практики №7).

- VPS отсутствует.
- Публичный домен отсутствует.
- Публичный URL отсутствует.
- Локальный адрес: `https://localhost`.
- HTTPS использует сертификат локального центра сертификации Caddy.

Развёртывание на публичном сервере и получение сертификата
Let's Encrypt пока не проверены.

Использование локального стенда вместо публичного сервера
до защиты требует согласования с преподавателем.

Архитектурные решения и их обоснование описаны в
[ADR 006](docs/adr/006-production-environment.md).

Статус ADR 006: «Предложено».

## 2. Архитектура

Production-стек находится в каталоге [`deploy/`](deploy/).

```text
Client
  |
  | HTTPS :443
  v
Caddy (proxy)
  |
  | HTTP :8000
  v
FastAPI (app, APP_ENV=prod)
  |
  | PostgreSQL :5432
  v
PostgreSQL 16 (db)
```

Приложение загружается из GitHub Container Registry (GHCR).
Сборка приложения на production-стенде не требуется.

Файлы развёртывания:

| Файл | Назначение |
|---|---|
| [`deploy/compose.yaml`](deploy/compose.yaml) | Описание production-стека |
| [`deploy/Caddyfile`](deploy/Caddyfile) | Конфигурация reverse proxy и HTTPS |
| [`deploy/.env.example`](deploy/.env.example) | Шаблон переменных окружения |
| [`deploy/deploy.sh`](deploy/deploy.sh) | Обновление и откат приложения |

Сервисы Docker Compose:

| Сервис | Назначение |
|---|---|
| `proxy` | Caddy 2.11.9, reverse proxy и HTTPS |
| `app` | FastAPI из опубликованного образа GHCR |
| `db` | PostgreSQL 16 |

## 3. Требования

Для локального стенда:

- Git;
- Docker Desktop или Docker Engine;
- Docker Compose v2 или новее;
- Git Bash или WSL для запуска `deploy.sh` в Windows;
- доступ к GitHub и GHCR;
- свободные порты 80 и 443.

Для будущего публичного сервера дополнительно необходимы:

- Linux-сервер с Docker и Docker Compose;
- настроенный SSH-доступ;
- публичный IP-адрес;
- доменное имя с DNS-записью на IP сервера;
- открытые входящие порты 80 и 443;
- доступ к опубликованным образам GHCR.

PostgreSQL и FastAPI не публикуются напрямую в интернет.
Внешние запросы проходят через Caddy.

Проверка Docker:

```bash
docker compose version
docker ps
```

Обе команды должны выполняться без ошибок.

## 4. Получение репозитория

```bash
git clone https://github.com/PArtemii/app-conf-project-todo-list.git
cd app-conf-project-todo-list
```

Если репозиторий уже существует:

```bash
git switch main
git pull --ff-only origin main
```

Проверить наличие файлов развёртывания:

```bash
ls deploy
```

Windows PowerShell:

```powershell
Get-ChildItem deploy -Force
```

Ожидаемые файлы:

```text
.env.example
compose.yaml
Caddyfile
deploy.sh
```

## 5. Настройка окружения

При первом запуске создайте файл `deploy/.env`.

macOS / Linux / Git Bash:

```bash
cp deploy/.env.example deploy/.env
chmod 600 deploy/.env
```

Windows PowerShell:

```powershell
Copy-Item deploy/.env.example deploy/.env
```

Если файл `deploy/.env` уже существует, не перезаписывайте его.

### Переменные окружения

| Переменная | Назначение | Источник значения | Кто задаёт |
|---|---|---|---|
| `DOMAIN` | Домен приложения | `localhost` для локального стенда | Ответственный за деплой |
| `PROXY_BIND` | Интерфейс Caddy | `127.0.0.1` для локального стенда | Ответственный за деплой |
| `APP_IMAGE` | Адрес образа приложения | `ghcr.io/partemii/app-conf-project-todo-list` | Шаблон окружения |
| `APP_TAG` | Тег образа приложения | Опубликованный SHA-тег коммита main в GHCR | Ответственный за деплой |
| `POSTGRES_USER` | Пользователь PostgreSQL | `postgres` | Шаблон окружения |
| `POSTGRES_DB` | Название базы данных | `app` | Шаблон окружения |
| `POSTGRES_PASSWORD` | Пароль базы данных | Случайное значение | Ответственный за деплой |
| `DB_CONNECT_TIMEOUT` | Тайм-аут подключения к БД | `3` секунды | Шаблон окружения |
| `LOG_LEVEL` | Минимальный уровень логирования | `INFO` | Шаблон окружения |
| `CURL_INSECURE` | Отключение проверки TLS при локальном деплое | `1` только для локального стенда | Ответственный за деплой |

Замените демонстрационный пароль PostgreSQL собственным
случайным паролем из латинских букв и цифр.

Для генерации пароля на Linux можно использовать:

```bash
openssl rand -hex 24
```

Для генерации пароля в Windows PowerShell:

```powershell
[guid]::NewGuid().ToString("N")
```

Полученное значение необходимо записать в `POSTGRES_PASSWORD`
файла `deploy/.env`.

Для локального стенда установите:

```dotenv
DOMAIN=localhost
PROXY_BIND=127.0.0.1
CURL_INSECURE=1
```

Переменная `APP_ENV=prod` устанавливается непосредственно
в `deploy/compose.yaml`.

Переменная `DATABASE_URL` формируется Docker Compose
из параметров PostgreSQL.

Файл `deploy/.env` содержит секреты и не добавляется в Git.

При повторном развёртывании с существующим томом PostgreSQL
не меняйте пароль базы данных без отдельной процедуры
смены пароля пользователя PostgreSQL.

## 6. Выбор версии приложения

Образы приложения публикуются в GitHub Container Registry
через GitHub Actions после изменений в основной ветке `main`.

Реестр образов:

```text
ghcr.io/partemii/app-conf-project-todo-list
```

Используйте опубликованный тег формата:

```text
sha-<полный SHA коммита>
```

Получить SHA актуального коммита основной ветки:

```bash
git fetch origin
git rev-parse origin/main
```

Перед использованием тега убедитесь, что соответствующий
образ действительно опубликован в GitHub Packages.

Проверить наличие образа можно в разделе
[Packages репозитория](https://github.com/PArtemii/app-conf-project-todo-list/pkgs/container/app-conf-project-todo-list).

Не используйте SHA коммита из рабочей ветки Pull Request,
если для него не опубликован образ.

Запишите выбранный тег в переменную `APP_TAG`
файла `deploy/.env`.

Тег должен содержать префикс `sha-` и 40 шестнадцатеричных
символов в нижнем регистре.

После заполнения всех переменных проверьте конфигурацию
без вывода секретов:

```bash
cd deploy
docker compose config --quiet
```

Ожидаемый результат: отсутствие ошибок и код выхода 0.

## 7. Первый запуск

Все следующие команды выполняются из каталога `deploy/`.

```bash
docker compose pull
docker compose up -d --wait --wait-timeout 120
docker compose ps
```

Ожидаемый результат:

| Сервис | Состояние |
|---|---|
| `app` | Up (healthy) |
| `db` | Up (healthy) |
| `proxy` | Up |

При запуске приложения автоматически выполняются миграции:

```bash
alembic upgrade head
```

После успешного выполнения миграций запускается Uvicorn.

Для первого запуска необходимо поднимать весь Compose-стек,
поскольку скрипт `deploy.sh` предназначен для обновления
приложения и не запускает сервис `proxy` самостоятельно.

Если контейнеры не запускаются, проверьте журналы:

```bash
docker compose ps
docker compose logs --tail=100 app
docker compose logs --tail=100 db
docker compose logs --tail=100 proxy
```

## 8. Проверка работоспособности

macOS / Linux / Git Bash:

```bash
curl -k -i https://localhost/health
curl -k -i https://localhost/version
```

Windows PowerShell:

```powershell
curl.exe -k -i https://localhost/health
curl.exe -k -i https://localhost/version
```

Ожидаемый ответ `/health` — HTTP 200:

```json
{"status":"healthy","database":"ok"}
```

При недоступности PostgreSQL ожидается HTTP 503:

```json
{"status":"unhealthy","database":"unavailable"}
```

Ожидаемый ответ `/version` для версии 0.2.0 — HTTP 200:

```json
{"version":"0.2.0","team":"404"}
```

В ответах приложения присутствует заголовок `X-Request-ID`.

Параметр `-k` используется исключительно на локальном стенде
с сертификатом локального центра сертификации Caddy.

На публичном сервере проверка сертификата не отключается.

### Проверка перенаправления HTTP на HTTPS

macOS / Linux / Git Bash:

```bash
curl -i http://localhost/health
```

Windows PowerShell:

```powershell
curl.exe -i http://localhost/health
```

Ожидаемый результат: HTTP 308 и перенаправление
на `https://localhost/health`.

## 9. Проверка режима production

macOS / Linux / Git Bash:

```bash
curl -k -i https://localhost/docs
curl -k -i https://localhost/redoc
curl -k -i https://localhost/openapi.json
```

Windows PowerShell:

```powershell
curl.exe -k -i https://localhost/docs
curl.exe -k -i https://localhost/redoc
curl.exe -k -i https://localhost/openapi.json
```

Ожидаемый результат для каждого адреса: HTTP 404.

В production интерактивная документация отключена.

Документация API доступна в виде отдельного файла:
[docs/openapi.json](docs/openapi.json).

Выбран вариант (а) пункта 8
[ADR 006](docs/adr/006-production-environment.md).

## 10. Обновление приложения

Используется способ A — ручной запуск `deploy.sh`.

Автоматическое развёртывание после merge не выполняется.

После merge в `main` ответственный за деплой должен:

1. Дождаться успешного прохождения CI.
2. Убедиться, что новый образ опубликован в GHCR.
3. Зафиксировать текущий рабочий `APP_TAG`.
4. Проверить совместимость миграций базы данных.
5. Запустить обновление.

Получить текущий подтверждённый тег:

macOS / Linux / Git Bash:

```bash
grep '^APP_TAG=' .env
```

Windows PowerShell:

```powershell
Select-String -Path .env -Pattern '^APP_TAG='
```

Записать полученный тег для возможного отката.

Из каталога `deploy/` выполнить:

```bash
sh deploy.sh sha-<полный SHA нового коммита>
```

В Windows команда выполняется через Git Bash или WSL
с доступом к Docker.

Скрипт выполняет следующие действия:

1. Проверяет формат SHA-тега.
2. Устанавливает блокировку от параллельного развёртывания.
3. Загружает указанный образ приложения.
4. Пересоздаёт контейнер приложения.
5. Ожидает успешного прохождения healthcheck.
6. Проверяет HTTPS-эндпоинт `/health`.
7. Записывает новый подтверждённый тег в `APP_TAG`.

Ожидаемый вывод при успешном обновлении:

```text
Previous: sha-<предыдущий SHA>
Current: sha-<новый SHA>, HTTPS /health: 200
```

Ожидаемый код выхода: 0.

Дополнительная проверка:

```bash
docker compose ps
docker compose images
curl -k -i https://localhost/health
```

В Windows PowerShell используйте `curl.exe`.

Обновление сопровождается коротким окном простоя
при пересоздании контейнера и выполнении миграций.

При неудачном обновлении скрипт завершается с ненулевым
кодом выхода и сохраняет последний подтверждённый `APP_TAG`
в файле `.env`.

Автоматический откат не выполняется.

Сохранение предыдущего тега в `.env` не гарантирует,
что предыдущий контейнер продолжает работать.

При необходимости предыдущую версию необходимо
восстановить вручную по инструкции из раздела 11.

## 11. Откат приложения

Если новая версия не проходит проверку работоспособности,
используйте ранее зафиксированный рабочий SHA-тег.

Предыдущий тег можно получить:

- из записи, сделанной перед обновлением;
- из вывода успешного запуска `deploy.sh`;
- из переменной `APP_TAG`, если обновление завершилось
  ошибкой до записи нового тега;
- из истории опубликованных образов GHCR.

Перед откатом убедитесь в совместимости предыдущего образа
с уже применёнными миграциями базы данных.

Из каталога `deploy/`:

```bash
sh deploy.sh sha-<полный SHA предыдущего коммита>
```

Проверка:

```bash
docker compose ps
docker compose images
curl -k -i https://localhost/health
```

Windows PowerShell:

```powershell
docker compose ps
docker compose images
curl.exe -k -i https://localhost/health
```

Ожидаемый результат:

- предыдущий образ приложения запущен;
- приложение находится в состоянии healthy;
- `/health` возвращает HTTP 200;
- предыдущий тег записан в `APP_TAG`;
- данные PostgreSQL сохранены.

Откат образа не означает автоматический откат схемы БД.

Не удаляйте том PostgreSQL для выполнения отката.

## 12. Логирование и диагностика

Приложение использует структурированные JSON-логи.

Минимальный уровень логирования задаётся переменной
`LOG_LEVEL` и по умолчанию равен `INFO`.

### Просмотр журналов контейнеров

```bash
docker compose logs --tail=100 app
docker compose logs --tail=100 db
docker compose logs --tail=100 proxy
```

Просмотр журнала приложения в реальном времени:

```bash
docker compose logs -f app
```

Для завершения просмотра используйте Ctrl+C.

### Идентификация запросов

Для проверки идентификатора запроса:

macOS / Linux / Git Bash:

```bash
curl -k -i -H "X-Request-ID: p8-local-check" https://localhost/health
```

Windows PowerShell:

```powershell
curl.exe -k -i -H "X-Request-ID: p8-local-check" https://localhost/health
```

Ожидаемый результат:

- HTTP 200;
- заголовок `X-Request-ID: p8-local-check`;
- соответствующая запись в журнале приложения.

Поиск записи в логах:

macOS / Linux / Git Bash:

```bash
docker compose logs --no-log-prefix app | grep p8-local-check
```

Windows PowerShell:

```powershell
docker compose logs --no-log-prefix app |
    Select-String "p8-local-check"
```

### Хранение логов

Логи приложения сохраняются в Docker-томе `app_logs`
и остаются доступны после пересоздания контейнера.

Путь к файлу внутри контейнера:

```text
/var/log/todo/app.jsonl
```

Просмотр сохранённого журнала:

```bash
docker compose exec -T app tail -n 100 /var/log/todo/app.jsonl
```

Поиск сохранённой записи по идентификатору запроса:

macOS / Linux / Git Bash:

```bash
docker compose exec -T app grep p8-local-check /var/log/todo/app.jsonl
```

Windows PowerShell:

```powershell
docker compose exec -T app cat /var/log/todo/app.jsonl |
    Select-String "p8-local-check"
```

Хранится текущий файл журнала и четыре архива,
каждый размером до 10 МиБ.

Дополнительно Docker использует драйвер логирования `local`
с ограничениями `max-size: 10m` и `max-file: 5`.

## 13. Хранение данных и перезапуск

Production-стек использует следующие именованные тома:

| Том | Назначение |
|---|---|
| `pgdata` | Данные PostgreSQL |
| `app_logs` | Сохранённые JSON-логи приложения |
| `proxy_data` | Данные Caddy и сертификаты |

Для всех сервисов установлена политика перезапуска:

```yaml
restart: unless-stopped
```

Она позволяет автоматически перезапускать контейнеры
после аварийного завершения.

Проверки автоматического перезапуска и сохранения логов
выполнены в рамках практики №7.

Результаты зафиксированы в
[ADR 006](docs/adr/006-production-environment.md).

## 14. Остановка стенда

Из каталога `deploy/`:

```bash
docker compose down
```

Проверка:

```bash
docker compose ps
```

Ожидаемый результат: работающие контейнеры стека отсутствуют.

Данные PostgreSQL, сертификаты Caddy и сохранённые логи
остаются в именованных Docker-томах.

Не используйте команду `docker compose down -v`,
если необходимо сохранить данные и журналы.

Повторный запуск:

```bash
docker compose up -d --wait --wait-timeout 120
```

## 15. Развёртывание на публичном сервере

Этот сценарий пока не проверен на реальном VPS.

### Подготовка сервера

До начала развёртывания необходимо:

- получить доступ к Linux-серверу;
- установить Git, Docker Engine и Docker Compose;
- настроить SSH-доступ для ответственного за деплой;
- добавить его открытый SSH-ключ на сервер;
- настроить DNS-запись домена;
- разрешить входящие подключения на порты 80 и 443;
- обеспечить доступ к GitHub и GHCR.

Порты приложения 8000 и PostgreSQL 5432
не должны быть открыты для внешних подключений.

### Подключение и получение репозитория

```bash
ssh <пользователь>@<домен>
git clone https://github.com/PArtemii/app-conf-project-todo-list.git
cd app-conf-project-todo-list
```

Проверка:

```bash
docker compose version
docker ps
ls -la deploy
```

### Настройка production-окружения

Создайте файл окружения:

```bash
cp deploy/.env.example deploy/.env
chmod 600 deploy/.env
```

Заполните переменные согласно разделу 5.

Для публичного сервера необходимо:

- указать реальное DNS-имя в `DOMAIN`;
- установить `PROXY_BIND=0.0.0.0`;
- указать опубликованный SHA-тег в `APP_TAG`;
- заменить демонстрационный пароль PostgreSQL;
- удалить настройку `CURL_INSECURE=1`, если она присутствует.

Проверка конфигурации:

```bash
cd deploy
docker compose config --quiet
```

### Запуск

```bash
docker compose pull
docker compose up -d --wait --wait-timeout 120
docker compose ps
```

При корректно настроенных DNS и сетевом доступе Caddy
должен автоматически получить публичный TLS-сертификат.

### Проверка публичного HTTPS

```bash
curl -i https://<домен>/health
curl -i https://<домен>/version
curl -i https://<домен>/docs
```

Ожидаемый результат:

- `/health` — HTTP 200;
- `/version` — HTTP 200;
- `/docs` — HTTP 404;
- TLS-сертификат проходит обычную проверку.

Параметр `-k` на публичном сервере не используется.

Обновление и откат выполняются через `deploy.sh`
по разделам 10 и 11 с использованием реального домена
в командах проверки.

До фактического выполнения этих действий публичное
развёртывание не считается подтверждённым.

## 16. Результаты предыдущих проверок

В рамках практики №7 на локальном production-стенде
проверены следующие сценарии:

| Проверка | Результат |
|---|---|
| Запуск опубликованного образа GHCR | Пройдено |
| Доступность `/health` | HTTP 200 |
| Перенаправление HTTP на HTTPS | HTTP 308 |
| Обновление приложения | Пройдено |
| Откат на предыдущий образ | Пройдено |
| Автоматический перезапуск контейнера | Пройдено |
| Наличие `X-Request-ID` | Пройдено |
| Структурированное логирование | Пройдено |
| Сохранение логов после пересоздания контейнера | Пройдено |
| Отключение `/docs` в production | HTTP 404 |
| Отключение `/openapi.json` в production | HTTP 404 |
| Публичный HTTPS | Не проверено |
| Публичный TLS-сертификат | Не проверено |

### Измерения практики №7

| Операция | Время |
|---|---:|
| Первоначальная загрузка образов | 71,3 с |
| Первоначальный запуск стека | 15,3 с |
| Обновление приложения | 12,0 с |
| Простой при обновлении | 6,1 с |
| Откат приложения | 12,2 с |
| Простой при откате | 6,3 с |
| Возврат на актуальную версию | 11,6 с |
| Простой при возврате | 6,3 с |
| Автоматический перезапуск | 7,6 с |

Команды, результаты и измерения приведены в
[ADR 006](docs/adr/006-production-environment.md).

Повторная приёмка после merge документационного Pull Request
выполняется в рамках завершения воркшопа №8.

## 17. Связанные документы

- [README.md](README.md) — описание проекта и локальный запуск.
- [CONTRIBUTING.md](CONTRIBUTING.md) — правила работы с репозиторием.
- [ADR 003](docs/adr/003-config-security-docker.md) — конфигурация и безопасность.
- [ADR 004](docs/adr/004-ci-pipeline.md) — CI-пайплайн.
- [ADR 005](docs/adr/005-testing-and-build.md) — тестирование и сборка.
- [ADR 006](docs/adr/006-production-environment.md) — развёртывание и наблюдаемость.
- [OpenAPI](docs/openapi.json) — сохранённая схема API.
- [Шаблон окружения](deploy/.env.example) — переменные production-стека.
