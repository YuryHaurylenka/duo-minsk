# DUO — отчёт о работе команды агентов
Дата: 6 декабря 2026
Проект: `YuryHaurylenka/duo-minsk`
Рабочая ветка: `agents/p0-route-reliability`
Текущий PR: [#75 — P0 reliability and build hygiene](https://github.com/YuryHaurylenka/duo-minsk/pull/75)
Текущий опубликованный code SHA: `8d811ab` (LaunchAgent/SQLite hardening поверх ранее проверенного E2E SHA `5cc2152`)

## 1. Коротко: что произошло

Команда не просто составила рекомендации. На этом цикле были реальные отдельные запуски Codex CLI, изменён код, выполнены локальные проверки, обновлена ветка GitHub, прошли GitHub Actions, собран Vercel Preview и проведены HTTP- и Playwright-проверки.

Но это **не означает, что агенты работают круглосуточно**. Локальный worker остаётся запущенным и ждёт новые подтверждённые задачи, пока Mac включён и не спит; каждый отдельный Codex task process ограничен по времени и завершается. Сон/выключение Mac останавливает локальную работу. Облачного 24/7 worker пока нет.

## 2. Что именно сделали

### P0: надёжность интерфейса и сборки

1. **Backend agent**
   - Исправил валидацию версии плана: `expected_updated_at` без timezone теперь отклоняется с HTTP 422 до обращения к БД.
   - Сохранил optimistic concurrency для корректных timezone-aware значений.

2. **Frontend agent**
   - Исправил Retry для каталога и пользовательских данных: повторяется только неудачная загрузка, без полного `window.location.reload()`.
   - Добавлены сценарии восстановления после временных 503 для городов, мест и `/api/me`, включая сохранение введённых данных планировщика.

3. **Build/Release agent**
   - Нашёл причину падения Vercel Preview: prebuild cleanup удалял hashed asset, который Vercel ещё использовал при упаковке исходного snapshot.
   - Добавил режим `VERCEL=1`: allowlist продолжает проверяться, но файлы source snapshot не удаляются во время Vercel build.
   - Локальная сборка по-прежнему очищает распознанные старые generated bundles.
   - Неизвестные/ручные файлы приводят к fail-closed, а не к опасному удалению.

4. **Security reviewer**
   - Проверил allowlist и порядок проверок до Vercel preserve.
   - Вердикт: PASS для проверенного изменения. Production и Primary DB не затрагивались.

5. **Frontend Test Engineer**
   - Добавил два regression-теста по замечаниям QA: поведение при `process.env.VERCEL=1` без опций и сохранение валидного соседнего bundle при fail-closed.
   - `npm run test:unit`: 28 passed.

6. **QA reviewer**
   - Попросил усилить два regression-теста: проверять поведение при `process.env.VERCEL=1` и сохранение валидного соседнего bundle при обнаружении неизвестного файла.
   - Дополнительные тесты добавлены; code-level review прошёл.

7. **E2E Portability agent — последняя задача**
   - Нашёл, почему три проверки Vercel Preview ошибочно падали: E2E helper разрешал только `http://127.0.0.1:4173` и блокировал любой другой origin.
   - Переделал helper и проверку загрузки JS/CSS так, чтобы разрешённый origin брался из Playwright `baseURL`.
   - API/auth/catalog fixtures и блокировка сторонних origins сохранены.
   - Изменение проверено на опубликованном Preview; теперь origin берётся из Playwright `baseURL`, что позволяет запускать один и тот же suite и на localhost, и на Vercel Preview.

## 3. Реальные GitHub-изменения

| Действие | Факт |
|---|---|
| Commit с P0-кодом | Да, опубликован в PR #75 |
| Commit с Vercel build fix | Да, входит в опубликованный PR #75 |
| E2E portability + orchestrator MVP | Да, опубликованы в PR #75 |
| Исправление неполного E2E blob | Да, итоговый SHA `5cc2152` содержит полный файл из 1044 строк |
| Push в GitHub | Да, ветка PR обновлена |
| Draft PR | Да, #75 |
| GitHub Actions на SHA `8d811ab` | 3 из 3 job — SUCCESS |
| Vercel Preview | READY |
| Merge | Нет |
| Production deploy | Нет |
| Изменение Production DB / secrets | Нет |

GitHub Actions:
- Backend tests — SUCCESS
- Frontend production build — SUCCESS
- Browser smoke tests — SUCCESS

Примечание по доставке: промежуточный API commit `25586e1` содержал укороченную копию E2E-файла из-за лимита чтения в 1000 строк; CI это обнаружил. В следующем commit `5cc2152` файл был восстановлен целиком (1044 строки), после чего GitHub Actions прошёл 3/3. Последующий code commit `8d811ab` добавил LaunchAgents и исправление закрытия SQLite connections; GitHub Actions на `8d811ab` также прошёл 3/3.

## 4. Что проверено на опубликованном Preview

- Главная страница: HTTP 200.
- 13 основных URL приложения: HTTP 200.
- 7 JS/CSS файлов, на которые ссылается текущий HTML: HTTP 200.
- Vercel Preview перестал падать с ENOENT.

Отдельно обнаружено: один старый hashed asset, на который новая страница уже не ссылается, всё ещё отвечает HTTP 200. Это не доказывает, что приложение его использует, но показывает, что старые bundles физически остаются в артефакте. Нужен отдельный безопасный способ очистки; удалять всё содержимое `public/assets` нельзя.

## 5. Повторный E2E на Preview — проблема закрыта

После исправления hardcoded localhost origin выполнены проверки на Vercel Preview:

- Полный Playwright suite на application code SHA `5cc2152`: **41 passed, 0 failed** (`--workers=1`, 1.7 минуты). Более поздний `8d811ab` меняет только orchestrator/LaunchAgent; Browser smoke на нём прошёл в GitHub Actions.
- Тест прямого открытия и перезагрузки документированных маршрутов `/match` и остальных маршрутов: **3 последовательных повтора прошли**.
- `/match` открывается напрямую, после reload остаётся на той же странице, активная ссылка навигации определяется корректно.
- Исправление приложения не потребовалось: предыдущий единичный сбой не воспроизвёлся при повторных и последовательных запусках. Нельзя утверждать точную первопричину прежнего единичного сбоя; он классифицирован как transient/flaky до появления новых доказательств.

Дополнительная локальная проверка: frontend unit **28/28**, production build PASS, asset verifier: 7 ссылок / 7 файлов / 0 неиспользуемых generated files, orchestrator unit **14/14** без ResourceWarnings, Python compile PASS, shell `bash -n` PASS, plist `plutil -lint` PASS, `git diff --check` PASS. Финальный Preview HTTP smoke на `8d811ab`: **13/13 routes + 7/7 assets — HTTP 200**.


## 6. Что такое агенты и что реально работает

В этом цикле использовались отдельные процессы Codex CLI с разными ролями и отдельными логами. Пример фактического процесса: процесс получает задачу, читает файлы, выполняет команды, изменяет ограниченный набор файлов, запускает проверки и сохраняет отчёт. Security и QA получают изменения на независимую проверку. Координатор объединяет результаты.

Это не «пять ботов, которые всё время разговаривают друг с другом». И не все роли запускаются в каждом цикле. Роли Architect, Backend, Security, QA, AI/Product, Frontend — это конфигурации/профили; фактически активны только те, для которых создан отдельный процесс и есть лог запуска.

Подтверждение реальной работы:
- PID процесса;
- JSONL лог Codex CLI;
- фактический git diff;
- тестовый вывод;
- commit SHA;
- GitHub PR/Actions;
- Preview URL и HTTP ответы.

Один изменённый файл в VS Code не означает, что остальные агенты «ничего не делали»: read-only reviewers могут не менять файлы, а отчёты и логи лежат отдельно. Но и сам факт наличия agent profile не доказывает, что агент запускался.

## 7. Оркестратор: что уже работает и что ещё нет

Добавлен локальный MVP в `ops/agent-orchestrator/`:

- Python control plane без внешних зависимостей: SQLite queue, event journal, REST API и веб-панель.
- Сервер: `http://127.0.0.1:8766`; актуальный PID worker отображается в панели.
- Codex CLI обнаружен внутри VS Code extension и подтверждён как авторизованный через ChatGPT. Отдельная глобальная установка не требуется. Worker явно выбирает `gpt-6-luna`, потому что глобальная конфигурация Mac содержала несовместимую с ChatGPT Codex модель.
- Новые задачи попадают в `awaiting_approval`; очередь по умолчанию paused. Владелец вручную подтверждает задачу и включает worker.
- Worker запускает один Codex task за раз, использует `.codex/agents/*.toml`, создаёт отдельную Git worktree/ветку, сохраняет результат и логирует статусы.
- Worker не коммитит и не пушит, не открывает PR, не делает merge/deploy, не меняет secrets и не обращается к Supabase Primary DB. Hardening после Security review: loopback-only bind, singleton worker lock, stale-task recovery, process-group timeout termination, import-safe module initialization и корректное закрытие SQLite connections. Для macOS установлены LaunchAgents: server/worker стартуют при входе пользователя и перезапускаются после сбоя; log files имеют права владельца. Отдельный QA agent проверил LaunchAgent labels, пути, Codex CLI discovery, loopback и отсутствие token в логах — PASS. Перезапуск worker был проверен фактически: после завершения PID 49560 launchd поднял новый PID 50428. Отчёты: [initial Security review](20261206-orchestrator-security-review.md) и [follow-up re-review PASS](20261206-orchestrator-security-rereview.md).
- Dashboard показывает фактическое состояние очереди, PID worker и потоковые события Codex во время работы. Полный JSONL trace хранится локально с правами владельца; SQLite и токен находятся в gitignored state directory.

Это **не 24/7**: Mac должен быть включён и не спать; оба процесса должны оставаться запущенными. Текущая версия — один worker, не peer-to-peer группа агентов. Роли — специализированные профили задач; независимый cross-review как автоматический граф стадий ещё не реализован. Проверено 14 unit-тестами.

Для настоящего 24/7 нужен persistent cloud worker, managed PostgreSQL/queue, безопасная аутентификация/TLS, секреты, мониторинг/heartbeat, бюджетные лимиты, retries, изолированные sandbox/worktrees и quality/approval gates. Production/Primary DB и облачная инфраструктура в этой итерации не менялись.

Отдельно существует ежедневная ChatGPT automation `DUO Engineering Team` (следующий запуск — 7 декабря 2026 около 08:00 Europe/Berlin; `last_run_time` пустой). Она не заменяет worker и не означает 24/7.

## 8. Что делать дальше — приоритеты по ТЗ

| Приоритет | Следующее действие | Условие закрытия |
|---|---|---|
| P0 | E2E portability + orchestrator MVP + macOS LaunchAgents в PR #75 | Закрыто на SHA `8d811ab` |
| P0 | GitHub Actions и Vercel Preview | 3/3 jobs PASS, Preview READY |
| P0 | Повторный Preview smoke + Playwright | 13/13 routes, 7/7 assets HTTP 200; Playwright 41/41 PASS |
| P0 | Довести auth/two-account проверки | Два тестовых аккаунта в отдельном Supabase project |
| P1 | Проверить сохранение favorites/history/notes/plans | Сценарии с реальными тестовыми аккаунтами |
| P1 | AI planner: schema, grounding, fallback, evaluation | Тесты на реальные catalog IDs и ошибки провайдера |
| P1 | Проверка актуальности каталога/афиши | Источники, timestamp, дубликаты, ветки заведений |
| P2 | Архитектурное разделение frontend/backend | После стабилизации контрактов и CI, не просто переносом файлов |

**Разделить frontend и backend на два отдельных GitHub-репозитория можно и это нормальная практика**, но не нужно делать это прямо сейчас ради уменьшения числа JS-файлов. React/Vite — отдельный клиент, FastAPI — отдельный backend; они уже логически разделены. Физическое разделение репозиториев требует версионирования API-контрактов, CORS, независимых CI/deploy и синхронизации изменений. Сначала стабилизируем API и тесты, затем принимаем решение по миграции.

## 9. Текущее рабочее дерево

На момент последней проверки:
- опубликованный PR #75 указывает на code SHA `8d811ab`;
- локальная ветка синхронизирована с `origin/agents/p0-route-reliability`;
- рабочее дерево чистое; временный `playwright.preview.config.mjs` удалён;
- локальный orchestrator MVP опубликован в `ops/agent-orchestrator/`;
- Production, Primary DB и merge не затронуты.

## 10. Честный итог

**Сделано реально:** код P0, тесты, Vercel build fix, E2E portability, локальный orchestrator MVP с Security review/re-review, macOS LaunchAgents с автозапуском и crash restart, commit/push, Draft PR, GitHub CI 3/3, Preview READY, HTTP smoke и Playwright 41/41.

**Не закончено:** отдельная auth/two-account проверка в non-production Supabase, решение по очистке старых Preview bundles, cloud 24/7 deployment и автоматический multi-stage review workflow.

**24/7:** сейчас нет. Есть включённый ежедневный планировщик DUO Engineering Team (следующий запуск 7 декабря, 08:00 Europe/Berlin), но у него ещё нет подтверждённого прошлого запуска. Нужен облачный orchestrator + очередь + постоянный worker + контроль бюджета + approval gates + панель наблюдаемости.

Следующая практическая задача — спроектировать облачный вариант 24/7 с managed queue/database и безопасной API-аутентификацией; для запуска понадобятся выбранный cloud provider, отдельная авторизация/бюджет и явное согласование инфраструктурных изменений. Параллельно остаётся non-production auth/two-account проверка DUO.
