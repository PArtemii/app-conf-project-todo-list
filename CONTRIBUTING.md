# Правила работы в команде

## 1. Стратегия ветвления

В проекте используется стратегия **GitHub Flow**, зафиксированная в ADR 001.

Основная ветка проекта — `main`. Она всегда должна оставаться стабильной и готовой к деплою.

Все изменения разрабатываются в отдельных рабочих ветках и попадают в `main` только через Pull Request.

Ветка `develop` не используется.

### Схема ветвления

```text
main:     ●────────●────────●────────●────────●
           \        \        \        \
feature/    ●───●     \        \        \
                  \     \        \        \
bugfix/             ●───● \        \        \
                           \        \        \
docs/                        ●───●     \        \
                                       \        \
                                        ●───●
```

### Правила работы с ветками

1. Ветка `main` всегда стабильна и готова к деплою.
2. Каждая новая функциональность разрабатывается в отдельной ветке `feature/[название-фичи]`.
3. Исправления ошибок выполняются в отдельных ветках `bugfix/[название-исправления]`.
4. Перед merge в `main` обязателен Pull Request с минимум **1 Approve от другого участника команды**.
5. Сообщения коммитов следуют соглашению **Conventional Commits**.
6. Рабочие ветки удаляются после merge.

### Рабочий процесс

Перед началом работы необходимо получить актуальную версию `main`:

```bash
git checkout main
git pull origin main
```

Для новой задачи создаётся отдельная ветка:

```bash
git checkout -b <тип>/<название>
```

После выполнения задачи изменения фиксируются коммитом и отправляются в удалённый репозиторий:

```bash
git add .
git commit -m "<type>: <description>"
git push -u origin <имя-ветки>
```

После этого создаётся Pull Request в ветку `main`.

Прямой push в `main` запрещён. Все изменения в `main` вносятся через Pull Request после Code Review.

---

## 2. Правила именования веток

Для каждой отдельной задачи создаётся отдельная ветка.

Шаблон имени ветки:

```text
<тип>/<краткое-название-задачи>
```

Используются следующие префиксы:

- `feature/` — новая функциональность;
- `bugfix/` — исправление ошибки;
- `docs/` — изменение документации;
- `refactor/` — рефакторинг кода;
- `test/` — добавление или изменение тестов.

Название ветки должно:

- быть написано в нижнем регистре;
- кратко описывать выполняемую задачу;
- использовать дефисы для разделения слов;
- не содержать пробелов.

Примеры корректных названий:

```text
feature/version-endpoint
bugfix/task-validation
docs/contributing-rules
refactor/task-service
test/health-endpoint
```

Для задачи «добавить эндпоинт `/version`» используется ветка:

```text
feature/version-endpoint
```

---

## 3. Правила коммитов

В проекте используется соглашение **Conventional Commits**.

Формат сообщения коммита:

```text
<type>: <description>
```

Используемые типы:

- `feat` — добавление новой функциональности;
- `fix` — исправление ошибки;
- `docs` — изменение документации;
- `style` — изменение форматирования без изменения логики;
- `refactor` — рефакторинг кода;
- `test` — добавление или изменение тестов;
- `chore` — технические и инфраструктурные изменения.

Примеры:

```text
feat: add version endpoint
fix: validate empty task title
docs: update contributing rules
refactor: simplify task creation
test: add health endpoint test
```

Описание коммита должно кратко и понятно отражать выполненное изменение.

Один коммит не должен объединять несколько несвязанных задач.

### Примеры коммитов из репозитория

Примеры реальных коммитов из истории проекта:

```text
docs: add ADR 001 about Git branching strategy
feat: add initial FastAPI application with health check
```

Эти сообщения можно найти в истории репозитория с помощью команды:

```bash
git log
```

---

## 4. Регламент Code Review

Все изменения в `main` проходят через Pull Request.

Автор Pull Request не может одобрить собственный PR.

Для каждого Pull Request:

- назначается минимум один ревьюер из числа других участников команды;
- требуется минимум **1 Approve от другого участника команды**;
- должен быть заполнен PR-шаблон;
- должно быть понятно описано, что было изменено;
- должна быть указана инструкция по проверке изменений;
- все замечания ревьюеров должны быть обработаны до merge;
- PR не должен содержать неразрешённых конфликтов.

### Срок Code Review

После назначения ревьюер должен провести первичное Code Review в течение **24 часов**.

Если ревьюер оставил комментарии или выбрал **Request changes**, автор Pull Request должен:

1. Ознакомиться со всеми замечаниями.
2. Исправить замечания или ответить на комментарий, если требуется обсуждение.
3. Отправить исправления в ту же ветку Pull Request.
4. Сообщить ревьюеру о готовности изменений к повторной проверке.

После внесения исправлений ревьюер повторно проверяет Pull Request.

### Обязанности автора Pull Request

Перед отправкой PR на review автор должен:

- убедиться, что приложение запускается;
- проверить изменённую функциональность;
- убедиться, что изменение соответствует поставленной задаче;
- проверить отсутствие `.env`, токенов, паролей, ключей и других секретных данных;
- запустить локальные проверки стиля и типов (`poetry run ruff check .`, `poetry run ruff format --check .`, `poetry run mypy .`) и убедиться в зелёном статусе обязательных проверок CI (`lint`, `secrets`, `test`, `build`);
- проверить отсутствие временных и отладочных файлов;
- обновить документацию, если изменение влияет на использование проекта;
- заполнить описание Pull Request;
- указать способ проверки изменений.

### Обязанности ревьюера

Ревьюер проверяет:

- соответствует ли реализация поставленной задаче;
- запускается ли проект после изменений;
- работает ли добавленная или изменённая функциональность;
- понятен ли изменённый код;
- соблюдаются ли правила проекта;
- отсутствуют ли секретные данные;
- отсутствуют ли временные и отладочные файлы;
- обновлена ли документация, если это необходимо;
- заполнено ли описание Pull Request;
- указана ли инструкция по проверке изменений.

---

## 5. Критерии Approval

Ревьюер ставит **Approve**, если выполнены все следующие условия:

1. Изменения соответствуют поставленной задаче.
2. Проект запускается после внесённых изменений.
3. Изменённая или добавленная функциональность работает.
4. Все замечания ревьюера исправлены или закрыты после обсуждения.
5. В Pull Request отсутствуют неразрешённые конфликты с `main`.
6. В Pull Request отсутствуют секретные данные.
7. В Pull Request отсутствуют лишние, временные и отладочные файлы.
8. Документация обновлена, если изменение влияет на использование проекта.
9. Pull Request содержит понятное описание изменений.
10. В Pull Request указано, как проверить внесённые изменения.

Для merge требуется минимум **1 Approve от другого участника команды**.

Автор Pull Request не может одобрить собственный PR.

---

## 6. Разрешение конфликтов в коде

Если рабочая ветка конфликтует с `main`, автор Pull Request должен разрешить конфликт перед merge.

### Порядок действий

Получить актуальное состояние удалённого репозитория:

```bash
git fetch origin
```

Перейти в рабочую ветку:

```bash
git checkout <имя-ветки>
```

Получить изменения из актуальной ветки `main`:

```bash
git merge origin/main
```

Если Git сообщает о конфликтах:

1. Открыть конфликтующие файлы.
2. Найти участки, отмеченные Git маркерами `<<<<<<<`, `=======` и `>>>>>>>`.
3. Выбрать правильную версию или вручную объединить изменения.
4. Удалить маркеры конфликта.
5. Сохранить файлы.
6. Проверить работоспособность проекта.

После разрешения конфликтов выполнить:

```bash
git add .
git commit -m "fix: resolve merge conflicts"
git push
```

После `git push` Pull Request обновится автоматически.

Автор должен повторно проверить работоспособность проекта после разрешения конфликтов.

Если после разрешения конфликта появились новые замечания ревьюера, они обрабатываются по обычным правилам Code Review.

### Организационные разногласия

Если участники команды не могут договориться:

1. Вопрос обсуждается в командном чате или на встрече.
2. Каждый участник может предложить свой вариант решения.
3. Если договориться не удалось, проводится голосование большинством голосов.
4. Если команда не может принять решение самостоятельно, вопрос передаётся преподавателю.

---

## 7. Защита ветки main

Для защиты основной ветки `main` используется GitHub Ruleset с названием **`protect-main`**.

Ruleset применяется к ветке `main` и предназначен для защиты основной ветки от изменений, не прошедших установленный командой процесс проверки.

Изменения в `main` вносятся через Pull Request после прохождения Code Review.

### Настроенные правила защиты

В Ruleset `protect-main` для ветки `main` настроены следующие требования:

- изменения в `main` выполняются через Pull Request;
- перед merge требуется минимум **1 Approve от другого участника команды**;
- прямые изменения защищённой ветки ограничены;
- Pull Request должен соответствовать установленным требованиям перед merge.

### Проверка защиты ветки

После настройки Ruleset `protect-main` выполняется проверка невозможности прямого push в ветку `main`.

Для проверки выполняется попытка прямого push:

```bash
git push origin main
```

Прямой push должен быть отклонён правилами Ruleset `protect-main`.

Скриншот с фактическим сообщением об отказе необходимо сохранить в репозитории по пути:

```text
docs/branch-protection-check.png
```

После добавления скриншота результат проверки отображается ниже:

![Результат проверки защиты ветки main](docs/branch-protection-check.png)
```text
remote: error: GH013: Repository rule violations found for refs/heads/main.
remote: Review all repository rules at https://github.com/PArtemii/app-conf-project-todo-list/rules?ref=refs%2Fheads%2Fmain
remote:
remote: - Changes must be made through a pull request.
remote:
To https://github.com/PArtemii/app-conf-project-todo-list
 ! [remote rejected] main -> main (push declined due to repository rule violations)
error: failed to push some refs to 'https://github.com/PArtemii/app-conf-project-todo-list'
```


### Required status checks

В ruleset `protect-main` включено правило **Require status checks to pass**, а в список обязательных проверок добавлены джобы **`lint`**, **`secrets`**, **`test`** и **`build`** из GitHub Actions (`.github/workflows/ci.yml`). Без их успешного прохождения merge в `main` заблокирован.


---

## Встречи команды

- Частота встреч: **2 раза в неделю**.
- Примерное время: **вторник и пятница в 18:00**.
- Основной канал связи: **Telegram**.
- Ожидаемое время ответа на сообщения: **в течение 24 часов в рабочие дни**.

Во время встреч команда обсуждает:

- выполненные задачи;
- текущие задачи;
- возникшие проблемы;
- Pull Request и результаты Code Review;
- распределение следующих задач;
- дальнейшие действия команды.

При необходимости дополнительные вопросы обсуждаются в командном чате вне плановых встреч.

---

## 8. Контакты команды

- Тимлид: **София Нестругина**, Telegram: `@sonya_s_tortom`
- Tech Lead: **Пугач Артемий**, Telegram: `@ArtemiyOwl`
- CI/CD & Quality: **Чубаркина Екатерина**, Telegram: `@Katherinewss`
- Deployment & Documentation: **Панова Наталья**, Telegram: `@Natasha_Panova005`

**Основной канал связи:** Telegram.
**Время ответа:** в течение **24 часов в рабочие дни**.

По вопросам организации работы команды следует обращаться к **тимлиду**.

По вопросам архитектуры и технических решений — к **Tech Lead**.

По вопросам CI/CD, автоматических проверок и качества — к **CI/CD & Quality**.

По вопросам деплоя и документации — к **Deployment & Documentation**.

Вопросы по конкретным изменениям кода обсуждаются непосредственно в соответствующем **GitHub Pull Request**.


---

## 9. Как запустить тесты локально

Требуются Python 3.11 и Poetry 2.4.3. Для полного прогона нужен PostgreSQL 16. Используйте отдельную тестовую базу: в примерах Docker запускает одноразовый контейнер с портом `127.0.0.1:55432`. Подставьте вместо `<пароль>` пароль из букв и цифр. Миграции выполняются перед pytest, как в CI.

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

---

## 10. Линтеры и CI

Перед отправкой Pull Request рекомендуется локально проверить код:

```bash
poetry run ruff check .
poetry run ruff format --check .
poetry run mypy .
```

При каждом `pull_request` и `push` в ветку `main` автоматически запускается workflow `.github/workflows/ci.yml` с четырьмя обязательными джобами:

- **`lint`** — проверяет правила кода (`ruff check`), форматирование (`ruff format --check`) и типы (`mypy`);
- **`secrets`** — проверяет отслеживаемые файлы на наличие секретов с помощью `detect-secrets` и `.secrets.baseline`.
