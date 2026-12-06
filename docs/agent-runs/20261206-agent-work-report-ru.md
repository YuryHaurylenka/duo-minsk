# DUO — итоговый отчёт команды агентов

**Запуск:** DUO-2026-12-06-PLATFORM-01
**Дата:** 6 декабря 2026
**Ветка:** agents/p0-route-reliability
**Локальный HEAD:** bdb1512
**Удалённая ветка на момент GitHub API snapshot:** 5777879
**Статус:** локальная работа завершена; Draft PR ещё не создан.

## Коротко

Да, агенты реально запускались отдельными процессами Codex CLI, анализировали файлы проекта, писали код/документацию и проверяли результаты. Но не все агенты должны писать код:

- Architect — архитектурный анализ и решения.
- Backend — реализация FastAPI, SQLAlchemy, API и backend tests, когда назначен на реализацию.
- Frontend — React/Vite, состояние, интерфейс и browser tests, когда назначен на реализацию.
- Security — read-only аудит безопасности.
- QA — read-only проверка сценариев и тестов.
- AI/Product — AI-качество, продуктовые сценарии и evaluation; реализация только в отдельной ограниченной задаче.

В этом запуске пять специалистов (Architect, Backend, Security, QA, AI/Product) выполнили отдельные аудиты. Два дополнительных task-scoped Codex процесса внесли изменения: один в build cleanup, второй в документацию и процесс. Frontend-профиль добавлен в конфигурацию после аудита, поэтому build engineer не записан задним числом как выполнение постоянного Frontend-профиля.

Всего за запуск было 14 отдельных Codex CLI исполнений: пять аудитов, два исполнителя и семь независимых Security/QA review/recheck/sign-off процессов. Их взаимодействие — обмен отчётами через координатора, а не свободный peer-to-peer чат. Это не непрерывная работа 24/7.

## Что реально изменено

### 1. Код и сборка

- Добавлен fail-closed cleanup для Vite: удаляются только файлы, соответствующие точному 8-символьному hash и allowlist расширений.
- Если в public/assets появляется неизвестный файл или каталог, сборка останавливается до удаления чего-либо.
- Добавлена проверка сгенерированного public/index.html: проверяются src/href ссылки с префиксом /assets/ и наличие соответствующих файлов.
- Добавлены unit tests для безопасного удаления, сохранения неизвестных файлов, запрета двойного .map.map, отсутствующих asset references и неизвестных output files.
- Устаревшие hashed bundles обновлены/удалены из локального build output. Корневые статические файлы duo-features.js, minsk-auth.js и favicon.ico сохранены.
- GitHub Actions теперь настроен запускать pull_request workflow для PR к любой целевой ветке, а не только к main. Изменение пока локальное — GitHub CI для него ещё не запускался.

### 2. Тесты и безопасность

- npm run test:unit — **24 passed**.
- npm run build — **3 успешных запуска**, включая два последовательных запуска с проверкой output.
- npx playwright test — **38 passed**.
- npm audit --json — **0 vulnerabilities**.
- npm audit --omit=dev --json — **0 vulnerabilities**.
- git diff --check — passed.
- Финальный Security sign-off — **PASS**.
- Финальная QA evidence recheck — **PASS**.

Проверка assets ограничена HTML src/href ссылками с /assets/. Она не заявляет проверку srcset, CSS url(), JavaScript dynamic imports или поведения старых URL после реального деплоя. Проверка, что старые прямые URL возвращают 404 после Preview, остаётся открытой.

### 3. Документация и ТЗ

Обновлены README, SECURITY, ARCHITECTURE, FRONTEND, PROJECT_STATUS, QA backlog, Production Readiness Spec, AGENT_WORKFLOW и 10/10 execution standard. Добавлены отчёт и JSON manifest в docs/agent-runs.

Зафиксировано правило обновления документации после PR:
- всегда обновлять GitHub snapshot, PROJECT_STATUS и QA backlog;
- менять ТЗ, если изменились требования, acceptance criteria или подтверждённый статус;
- менять README при изменении публичных возможностей, setup, стека или архитектуры;
- менять SECURITY при изменении auth, доступа к данным, угроз или release controls;
- не переписывать нерелевантные документы механически.

### 4. Архитектурное решение

**Сейчас оставляем один monorepo**, но разделяем frontend и backend на самостоятельные приложения внутри него:

1. Выделить routers/services из backend/app/main.py (около 777 строк).
2. Разделить frontend/src/main.jsx (около 556 строк) на routes, components и state modules.
3. Зафиксировать OpenAPI-контракт и тестировать совместимость frontend/backend.
4. Добиться независимых build/test команд из одного репозитория.
5. Только затем оценить отдельные Vercel projects.

Два Git-репозитория сейчас не нужны: они добавят синхронизацию API, версий и CI. Независимые сборки/деплой — да, два репозитория — пока нет.

## Что нашли Security и QA и как исправили

1. **Security:** первая версия cleanup удаляла целиком public/assets. Это могло удалить будущие ручные файлы. Исправлено: allowlist, проверка всех entries до удаления, fail-closed поведение и негативные tests.
2. **Security:** verifier проверяет только HTML src/href с /assets/. Документация приведена к точному scope; srcset/CSS/dynamic imports/deployed URL не заявлены как проверенные.
3. **QA:** найдены устаревшие утверждения, будто DUO_RLS_TEST_DATABASE_URL обязательно должен быть GitHub secret. Backlog исправлен: текущий CI использует ephemeral PostgreSQL 17; hosted Supabase Auth/Realtime остаётся отдельной проверкой.
4. **QA:** потребовал durable JSON manifest. Он добавлен рядом с этим отчётом.
5. **Финальный Security sign-off:** PASS. **Финальная QA evidence recheck:** PASS.

Также обнаружен старый read-only Codex smoke-test PID 71480: процесс простаивал 1 час 31 минуту, 0% CPU, без дочерних процессов и вывода. Он остановлен и не учитывается как работающий агент.

## GitHub: PR, CI и merge

GitHub public API snapshot на 6 декабря 2026, около 15:22 +0300:

- PR #70 — открыт.
- PR #71 — открыт.
- PR #74 — открыт, Draft.
- PR #72 и #73 — merged.
- PR #73 (agent team config) имел успешный CI run #47586593780 на SHA d8fa7db.
- PR #72 (RLS) имел успешный CI run #47584855953 на SHA 7edf0d2.
- Последний run main — #47586734351, success на SHA 5777879.

Это исторические PR и CI, они не относятся к текущему локальному набору изменений.

Для текущего локального HEAD bdb1512:
- отдельный commit этой итерации не создан;
- push не выполнен;
- Draft PR не создан;
- GitHub Actions и Preview для текущего набора изменений отсутствуют;
- merge и Production deploy не выполнялись.

Dashboard получает PR/branches/commits/Actions через GitHub public API и отдельно читает локальный Git. Сами Codex процессы не загружают все свои логи в GitHub автоматически; durable summary/manifest хранятся в docs/agent-runs, полные JSONL логи — локально в /tmp/duo-agents-live/runs/.

## Что ещё не доказано

- Реальный Supabase signup/email confirmation/password recovery/token refresh/logout на двух non-production аккаунтах.
- Изоляция приватных данных двух реальных аккаунтов в hosted Supabase.
- Проверка каталога на случайной выборке минимум 60 мест.
- Evaluation AI-планировщика минимум на 50 сценариях.
- Secret scanning, branch protection, required reviews/checks и protected deployment environments.
- HTTP 404 для старых asset URLs после Preview.
- Удобство DUO на реальных пользовательских сессиях.

Поэтому DUO пока нельзя называть 10/10 или production-ready.

## Следующий шаг

Подготовить один Draft PR с текущим набором изменений, дождаться CI именно на его head SHA, устранить замечания и показать результат. **Merge только после отдельного одобрения владельца.** Production не трогать.

Далее — two-account Supabase/Auth проверки, data-quality sample, AI evaluation и поэтапное разделение frontend/backend модулей.
