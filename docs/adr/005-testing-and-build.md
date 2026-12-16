# ADR 005: Тестирование и сборка

## Статус

Принято командой. Дата: 2026-12-16.

## Участники принятия решения

- Команда «404» — авторы тест-плана и проекта решения. Состав участников и роли уточняются в PR.
- Рецензент другой команды — после назначения преподавателем.

## Контекст и проблема

To-Do List API использует GitHub Flow, Python 3.11, Poetry 2.4.3, `pydantic-settings` и `detect-secrets`. Версия API задана в `FastAPI(version=...)` в `main.py`. По ADR 004 в `protect-main` обязательны `lint` и `secrets`, ориентиры их длительности — около 20 и 15 секунд соответственно. В локальном дереве `main` нет файла `CODEOWNERS`. В репозитории уже есть тесты в `tests/`, а автотесты этой практики должны запускаться в основном CI с зависимостями бэкенда.

При проверке импорта `main` без переменной `DATABASE_URL` Pydantic вернул `Field required` для `database_url` и с локальным `.env`, и при запуске из временного каталога без `.env`. В проверенном `.env` строки `DATABASE_URL` нет. Проверка выполнена в локальном Python 3.12.4 с временно подключённым `psycopg` 3.3.6. Целевая версия CI — Python 3.11.

Сервис `db` в `compose.yaml` использует `postgres:16`, постоянный том `db_data` и получает `POSTGRES_USER` и `POSTGRES_DB` из окружения. В `.env.example` предложены `postgres` и `app`. Порт базы на хост не проброшен.

В приложении А описаны девять проверок. Две требуют живого PostgreSQL: успешный `/health` и проверка схемы после миграции. Задача — получать результат тестов и сборки на каждом PR, проверять схему из миграций и сохранять связь опубликованного образа с коммитом в `main`.

## Рассмотренные варианты

| Критерий | A. Подмена подключения | B. Сервис-контейнер PostgreSQL | C. Testcontainers |
|---|---|---|---|
| Изоляция | Ответы задаёт тест | Чистая база для каждого джоба, отдельная локальная база | Новый контейнер для тестовой сессии |
| Реальная схема | SQL и миграции остаются без проверки | PostgreSQL 16, схема из `alembic upgrade head` | PostgreSQL 16, если закрепить образ и применить миграции в фикстуре |
| Сервис-контейнер по DoD | Потребуется добавить интеграционный джоб с сервисом | Покрывается через `services.postgres` | Для требования к сервису CI потребуется отдельный джоб с `services.postgres` |
| Локальный запуск | Достаточно Python и зависимостей | Docker или отдельная база в локальном PostgreSQL 16 | Доступный Docker для тестов, поднимающих контейнер |
| Время до результата | Без ожидания запуска базы | Старт сервиса и миграция перед pytest | Старт контейнера и миграция внутри pytest |
| Поддержка | Заглушки должны соответствовать реальному клиенту | Конфигурация сервиса в CI и команды локального запуска | Зависимость `testcontainers`, фикстуры, доступ к Docker |

### A. Подмена подключения

- **Суть.** Тесты подставляют результат обращения к PostgreSQL.
- **Плюсы.** Быстрая проверка HTTP и веток обработки ошибок.
- **Минусы.** Ошибки в миграциях и запросах выявляются только в отдельном интеграционном прогоне.
- **Подходит ли нам.** Подходит для части тестов, включая проверки без доступной базы.

### B. Сервис-контейнер PostgreSQL

- **Суть.** В GitHub Actions база запускается как сервис джоба. Локально используется отдельный контейнер или отдельная база PostgreSQL.
- **Плюсы.** Тесты выполняют настоящий запрос в PostgreSQL 16 и видят схему, созданную Alembic.
- **Минусы.** Нужно дождаться готовности сервиса и выделить отдельный локальный порт либо настроить установленный PostgreSQL.
- **Подходит ли нам.** Выбран для практики №6.

### C. Testcontainers

- **Суть.** Фикстура pytest поднимает PostgreSQL и передаёт тестам его адрес.
- **Плюсы.** Жизненный цикл тестовой базы описан в одном месте, адрес доступен фикстурам.
- **Минусы.** Нужна дополнительная зависимость и доступ тестового процесса к Docker. Для DoD потребуется сервис-контейнер в CI.
- **Подходит ли нам.** Вернёмся к варианту, если тестам понадобятся несколько конфигураций PostgreSQL в одном прогоне.

## Решение

1. **Тестовая база.** Джоб `test` работает на раннере с сервисом `postgres:16`, проверкой `pg_isready` и пробросом `5432:5432`. Он получает `APP_ENV=dev` и `DATABASE_URL` с хостом `localhost`. Локально используем одноразовый контейнер с портом `127.0.0.1:55432` или отдельную базу в установленном PostgreSQL. Приложение разработки продолжает использовать свою базу и том `db_data`.
2. **Миграции.** `alembic upgrade head` выполняется до pytest. Первая миграция создаёт `tasks` с целочисленным первичным ключом `id` и обязательным полем `title`. Тесты проверяют созданную схему. Команда контейнера `app` в Compose применяет миграции после готовности `db` и запускает Uvicorn только после успеха. Миграции и конфигурация Alembic включены в Docker-образ.
3. **Покрытие.** В отчёт основного CI входят `main.py` и `config.py`. Тесты бэкенда запускаются явно из `backend_tests/` с зависимостями основного CI. Тесты, миграции, виртуальные окружения и код помощника находятся за пределами отчёта бэкенда. В первом [прогоне `test` для PR №27](https://github.com/PArtemii/app-conf-project-todo-list/actions/runs/49821505951/job/153505337635) отчёт показал `TOTAL 37 0 100%` (измерено в CI). Локально на Python 3.11 и PostgreSQL 16 также получены 100% покрытия и `10 passed`. Цель к защите — 60% по `TOTAL`. Процент не блокирует CI.
4. **Порядок джобов и одна сборка.** `test` зависит от `lint`, а `build` — от `lint`, `secrets` и `test`. В первом [прогоне CI для PR №27](https://github.com/PArtemii/app-conf-project-todo-list/actions/runs/49821505951) `test` занял 30 с и `build` — 35 с (измерено). `test` стартовал через 40 с от запуска workflow, результат появился через 70 с (измерено). На PR `build` проверяет сборку. При `push` в `main` он также передаёт архив именно этого образа джобу `publish`. В `protect-main` включены обязательные проверки `lint`, `secrets`, `test`, `build`.
5. **Тег образа.** `docker/metadata-action` формирует `sha-<полный SHA>` через `type=sha,format=long`. В GHCR публикуется `ghcr.io/partemii/app-conf-project-todo-list:sha-<полный SHA коммита в main>`. Право `packages: write` получает только `publish`, вход выполняется через `GITHUB_TOKEN` прогона.
6. **Локальный запуск.** Требуются Python 3.11 и Poetry 2.4.3. Для одноразового контейнера нужны запущенный Docker и свободный порт 55432. Подставьте вместо `<пароль>` пароль тестового контейнера из букв и цифр и используйте его в обеих командах. Инструкция для участников также приведена в [CONTRIBUTING.md](../../CONTRIBUTING.md#9-как-запустить-тесты-локально).

   Bash (macOS, Linux, Git Bash)

   ```bash
   poetry install --no-interaction
   test_db_password='<пароль>'
   docker run --rm -d --name todo-practice6-db -p 127.0.0.1:55432:5432 \
     -e POSTGRES_USER=postgres -e "POSTGRES_PASSWORD=$test_db_password" \
     -e POSTGRES_DB=todo_test postgres:16
   for attempt in {1..20}; do
     docker exec todo-practice6-db pg_isready -h 127.0.0.1 -U postgres -d todo_test && break
     sleep 1
   done
   export APP_ENV=dev
   export DATABASE_URL="postgresql://postgres:${test_db_password}@127.0.0.1:55432/todo_test"
   docker exec todo-practice6-db pg_isready -h 127.0.0.1 -U postgres -d todo_test && \
     poetry run alembic upgrade head && \
     poetry run pytest -c pyproject.toml backend_tests --cov --cov-report=term-missing
   docker stop todo-practice6-db
   ```

   Windows PowerShell

   ```powershell
   poetry install --no-interaction
   $testDbPassword = '<пароль>'
   docker run --rm -d --name todo-practice6-db -p 127.0.0.1:55432:5432 `
     -e POSTGRES_USER=postgres -e "POSTGRES_PASSWORD=$testDbPassword" `
     -e POSTGRES_DB=todo_test postgres:16
   for ($attempt = 0; $attempt -lt 20; $attempt++) {
       docker exec todo-practice6-db pg_isready -h 127.0.0.1 -U postgres -d todo_test
       if ($LASTEXITCODE -eq 0) { break }
       Start-Sleep -Seconds 1
   }
   if ($LASTEXITCODE -ne 0) { throw 'Тестовый PostgreSQL не готов' }
   $env:APP_ENV = 'dev'
   $env:DATABASE_URL = "postgresql://postgres:${testDbPassword}@127.0.0.1:55432/todo_test"
   poetry run alembic upgrade head
   if ($LASTEXITCODE -eq 0) {
       poetry run pytest -c pyproject.toml backend_tests --cov --cov-report=term-missing
   }
   docker stop todo-practice6-db
   ```

   **Без Docker.** В установленном PostgreSQL 16 создайте отдельную базу `todo_test` и задайте `DATABASE_URL` этой базы. Затем выполните `poetry install --no-interaction`, `alembic upgrade head` и pytest через Poetry, как в блоке для вашей оболочки. Если PostgreSQL недоступен, задайте `APP_ENV=dev` и `DATABASE_URL=postgresql://127.0.0.1:1/todo_test` в синтаксисе своей оболочки. Выполните `poetry run alembic upgrade head --sql` для вывода SQL и `poetry run pytest -c pyproject.toml backend_tests -m "not postgres" --cov --cov-report=term-missing` для проверок без базы. Полный прогон с миграцией и настоящим подключением выполнит CI.

## Обоснование

Вариант B проверяет одновременно запуск приложения, подключение тем же драйвером, что используется в `/health`, и результат первой миграции. Отдельная локальная база позволяет повторять этот прогон без записи в базу разработки. Зависимость `test` от `lint` экономит запуск базы для изменения, которое уже не проходит линтинг. Передача архива сохраняет связь между сборкой прогона на `main` и тегом в GHCR.

## Последствия

- Внешний `DATABASE_URL` сохраняет вид `postgresql://`. В `migrations/env.py` Alembic получит URL через `make_url` и явно выберет драйвер `postgresql+psycopg`. Для `/health`, Compose и `.env.example` сохраняется прежний формат подключения.
- В `requirements.txt` экспортированы Alembic 1.20.1 и SQLAlchemy 2.1.10. В группу `dev` добавлены `pytest`, `pytest-cov` и `httpx2`. Локальные команды описаны в `CONTRIBUTING.md`. Конфигурация `pre-commit` сохранена.
- На чистой PostgreSQL 16 проверены `alembic upgrade head`, `alembic downgrade -1` и повторный `alembic upgrade head`. Отклонений от решения нет.
- В отдельном проекте Docker Compose проверено, что на чистом томе команда `app` применяет ревизию `6a2c01fd93e7` до запуска Uvicorn. `GET /health` вернул `200` при обоих запусках. Повторный запуск `app` с тем же томом прошёл без повторного применения миграции.
- В первом прогоне PR №27 проверки `lint`, `secrets`, `test` и `build` прошли. `publish` пропущен по условию `pull_request`. Публикация проверяется после merge по совпадению тега с полным SHA коммита в `main`.
- Отдельный `CI Assistant / assistant-test` завершился при сборе `tests/test_version.py` с `ModuleNotFoundError: No module named 'fastapi'`. Его workflow устанавливает зависимости из `requirements-ai.txt`. Устранение сбоя относится к CI помощника.

## Риски и митигация

| Риск | Что делаем |
|---|---|
| Тесты стартуют раньше готовности базы | `pg_isready` в CI и локальная проверка готовности перед Alembic |
| Миграция затрагивает базу разработки | Отдельная тестовая база, локальный контейнер без тома разработки |
| Проверка наличия таблицы пропускает новый столбец | Изменение запроса сопровождается тестом, который выполняет этот запрос на схеме из миграций |
| Политика GitHub блокирует Docker actions | Владелец проверяет Actions permissions и фиксирует результат в PR. Для ограничительного списка требуются используемые `actions/*` и `docker/*` |
| Замена обязательных проверок блокирует merge | Сохраняем `lint` и `secrets`, добавляем `test` и `build` из GitHub Actions после первого прогона |

## Связь с другими ADR и источники

- [ADR 001 — стратегия ветвления](001-git-branching-strategy.md), [ADR 002 — Poetry и Python](002-dependency-manager.md), [ADR 003 — конфигурация и Docker](003-config-security-docker.md), [ADR 004 — CI-пайплайн](004-ci-pipeline.md).
- Материалы воркшопа №6, разделы 2, 5 и 6. Практика №6, этапы 1–8 и домашние задания. Definition of Done курса, разделы 3, 4, 6 и 7.

## История изменений

| Дата | Статус | Изменения |
|---|---|---|
| 2026-12-16 | Предложено | Подготовлены тест-план, выбор тестовой базы и схема CI |
| 2026-12-16 | Предложено | Реализованы тесты, миграции Alembic и джобы `test`, `build`, `publish`. Зафиксированы результаты первого прогона PR №27 и обязательные проверки `test` и `build`. Статус ждёт ревью ADR. |
| 2026-12-16 | Принято | Команда обсудила ADR. Основной CI прошёл на коммите `9f2ed8c`. Зафиксированы трассировка и условия проверки публикации после merge. |
| 2026-12-16 | Принято | Миграции включены в команду запуска `app` в Compose. Проверены первый запуск на чистом томе и повторный запуск с тем же томом (ДЗ 2). |

## Приложение А. Тест-план

Основание — `main.py` и `config.py` в `main` (`c7b583c`), первая миграция `6a2c01fd93e7` и реализованные тесты в `backend_tests/test_main.py`.

| № | Поведение | Где в коде | Тип | Нужна база | Что проверяем | Джоб и тест |
|---|---|---|---|---|---|---|
| 1 | `GET /` | `main.root` | Integration | Нет | `200`, `message = Hello World` | `test` — `test_root` |
| 2 | `GET /version` | `main.version` | Integration | Нет | `200`, `version` совпадает с `app.version`, `team = 404` | `test` — `test_version` |
| 3 | `GET /health`, база доступна | `main.health_check` | Integration | Да | `200`, `status = healthy`, `database = ok` | `test` — `test_health_with_database` |
| 4 | `GET /health`, база недоступна | `main.health_check` | Integration | Нет, адрес недоступной базы | `503`, `status = unhealthy`, `database = unavailable` | `test` — `test_health_without_database` |
| 5 | Запуск без `DATABASE_URL` | `config.Settings`, импорт `main` | Integration | Нет | Импорт в отдельном процессе без `.env` завершается ошибкой `missing` для `database_url` | `test` — `test_startup_requires_database_url` |
| 6 | Недопустимый `APP_ENV` | `config.Settings` | Unit | Нет | При значении вне `dev` и `prod` возникает ошибка валидации для `app_env` | `test` — `test_invalid_app_env` |
| 7 | Документация API зависит от `APP_ENV` | `main.app` | Integration | Нет | `/docs`, `/redoc`, `/openapi.json` отвечают `200` в `dev` и `404` в `prod`. Для каждого режима приложение импортируется в отдельном процессе | `test` — `test_documentation_by_environment` |
| 8 | Таймаут соединения | `config.Settings`, `main.health_check` | Unit | Нет | `DB_CONNECT_TIMEOUT` по умолчанию равен 3, значения за пределами 1–60 отклоняются | `test` — `test_database_timeout_settings` |
| 9 | Миграции применились | `migrations/versions/6a2c01fd93e7_create_tasks_table.py` | Integration | Да | После `alembic upgrade head` существуют `alembic_version` и `tasks` | `test` — `test_migrations_applied` |

**За пределами тест-плана.** Текст диагностического сообщения `/health` и внутреннее состояние кэша настроек. Откат миграции и запуск Compose на чистом томе проверены отдельными локальными прогонами.

## Приложение Б. Разметка заготовки джобов `test`, `build`, `publish`

Сравнение с заготовкой `.github/workflows/ci.yml` до практики №6.

| Элемент | Пункт DoD 4 или роль | Адаптация для проекта | Открытый вопрос |
|---|---|---|---|
| `test.needs` | Вспомогательный, порядок проверок | `lint` | — |
| `test.services.postgres` | Сервис-контейнер, изоляция | `postgres:16`, одноразовые реквизиты, порт 5432, `pg_isready` | — |
| `test.env` | Вспомогательный, настройки | `APP_ENV=dev`, `DATABASE_URL` через `localhost` | — |
| Установка зависимостей | Вспомогательный, воспроизводимость | Установить Poetry 2.4.3, настроить Python 3.11 и кэш Poetry, выполнить `poetry install --no-interaction` | — |
| `Migrations` | Изолированная база со схемой проекта | `poetry run alembic upgrade head`. В исходной заготовке этого шага не было | — |
| `pytest` | Автотесты, отчёт покрытия | `poetry run pytest -c pyproject.toml backend_tests --cov --cov-report=term-missing`. В заготовке репозитория нет отчёта | — |
| `build.needs` | Сборка после проверок | `[lint, secrets, test]` | — |
| `Build image` | Автоматическая сборка | Buildx, `push: false`, `app:<SHA>`, Docker-архив `image.tar` | — |
| `Upload image` | Вспомогательный, передача образа | Только `push` в `main`, артефакт `image`, хранение 1 день | — |
| `publish.needs`, `if`, `permissions` | Публикация | После `build`, только `push` в `main`, `packages: write` | — |
| `Download image` и `Load image` | Вспомогательные, получение собранного образа | Скачать артефакт `image`, загрузить `image.tar` через `docker load` | — |
| Вход в GHCR | Публикация в GHCR | `github.actor` и `GITHUB_TOKEN` | — |
| `meta` | Тег по SHA | `ghcr.io/${{ github.repository }}`, `type=sha,format=long` | — |
| `Tag and push` | Публикация образа | `docker tag` и `docker push` загруженного `app:<SHA>`. Заменяет повторную сборку в заготовке репозитория | — |

**Путь образа.** `build` → `app:<SHA>` → `image.tar` → артефакт `image` → `publish` → `docker load` → тег `sha-<полный SHA>` → GHCR. На PR выполняется сборка, а выгрузка артефакта и публикация ждут события `push` в `main`.

## Приложение В. Ревью другой команды

Автор PR сообщил, что команда обсудила ADR. Ниже приведена трассировка по реализации, подготовленная для финального ревью. Письменный отзыв другой команды ожидается.

| Сценарий | Что запустится | Результат и шаг | Что в реестре или что нужно участнику | Пробел в ADR |
|---|---|---|---|---|
| С1. Код использует столбец без миграции | `lint`, `secrets`, затем `test` после `lint` | Шаг `Migrations` применит имеющиеся ревизии. Если тест выполнит запрос к новому столбцу, шаг `pytest` упадёт с `UndefinedColumn`, `build` будет пропущен, обязательный `test` заблокирует merge | При PR реестр остаётся на последней успешной публикации из `main` | Проверку запроса нужно добавить вместе с изменением, которое использует новый столбец |
| С2. Merge PR в `main` | `lint` и `secrets`, затем `test` после `lint`, `build` после трёх проверок, `publish` после `build` | `build` выгрузит `image.tar`, `publish` скачает архив и загрузит его через `docker load` | В GHCR появится образ из `build` этого же прогона с тегом `sha-<полный SHA коммита в main>` | Факт публикации проверяется после merge по шагам и по тегу в Packages |
| С3. Windows без Docker, `.env` из примера | Команды локального запуска из п. 6 | Для полного прогона нужны отдельная база в установленном PostgreSQL 16, её `DATABASE_URL` и `alembic upgrade head` | Без PostgreSQL доступны вывод SQL через `--sql` и pytest с `-m "not postgres"`; полный прогон выполняет CI | `.env.example` содержит пример адреса в комментарии, поэтому `DATABASE_URL` нужно задать явно |

| Критерий | Где смотреть | Оценка и комментарий |
|---|---|---|
| Эндпоинты, `200`/`503`, настройки и миграции в тест-плане | Приложение А | Все строки связаны с реализованными тестами |
| Три варианта базы, минимум пять критериев | Рассмотренные варианты | Сравнены три варианта по шести критериям |
| Миграции перед pytest и при старте стека | Решение, п. 2 | Порядок шагов в CI подтверждён, запуск миграций из Compose проверен на чистом томе |
| Состав отчёта и покрытие в CI | Решение, п. 3 | Отчёт охватывает `main.py` и `config.py`, покрытие в первом прогоне — 100% |
| Порядок джобов, единая сборка и тег | Решение, пп. 4–5 и приложение Б | Проверки PR прошли, передача образа и тег подлежат проверке на `push` в `main` |

## Приложение Г. Ответы на ревью

| Замечание или находка трассировки | Что изменили или почему не согласны |
|---|---|
| Сценарий С1. Проверка таблиц может пройти при отсутствии отдельного столбца | Для нового запроса нужен тест на схеме из миграций. Этот случай будет воспроизведён в учебном PR-поломке. |
| Сценарий С3. В `.env.example` адрес тестовой базы не настроен | Команды с явным `DATABASE_URL` приведены в п. 6 решения и `CONTRIBUTING.md`. Там же приведён запуск без PostgreSQL. |

Замечания другой команды будут добавлены после получения письменного отзыва.
