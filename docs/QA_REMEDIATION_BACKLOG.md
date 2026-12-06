## Vercel Preview ENOENT follow-up — 6 декабря 2026

- [x] Root cause confirmed from Preview event: prebuild cleanup removed a tracked hashed bundle while Vercel still packaged the source snapshot, causing ENOENT.
- [x] Build/Release agent added VERCEL=1 mode: validate the generated-asset allowlist but preserve existing bundles and index.html during Vercel build. Local builds continue cleaning recognized generated bundles.
- [x] Verifier distinguishes referenced bundles from validated but unreferenced bundles; unreferenced does not imply HTTP 404.
- [x] QA follow-up added explicit process.env.VERCEL=1 coverage and fail-closed coverage with both a valid sibling bundle and unknown/manual file; unit suite 28 passed.
- [x] Local build passed with 7 references / 0 unreferenced. VERCEL=1 simulation preserved a test legacy bundle (7 references / 8 files / 1 unreferenced); subsequent local build removed it (7 files / 0 unreferenced).
- [x] Full local Playwright suite: 41 passed. Backend suite remains 172 passed from the preceding unchanged backend revision.
- [!] Security reviewer: PASS. QA final reviewer: code-level PASS.
- [!] Vercel fix is committed locally as 3da9299; PR #75 still points to 05c665f. Push/update the PR branch and run a fresh Vercel Preview on the exact new head SHA. The previous Preview failed ENOENT; do not mark hosted acceptance complete until the new Preview is READY and smoke-tested.
- [ ] Determine a separate safe approach to remove stale unreferenced hashed bundles from Vercel artifacts; do not claim they return 404 until checked over HTTP.

# DUO — QA, polish & product backlog

**Дата аудита:** 6 декабря 2026

**Ветка:** `agents/p0-route-reliability`, local HEAD `851e15a` (3 commits ahead); remote branch ref ещё на base `5777879`, локальные commits не pushed. После последнего commit изменены 6 файлов документации/отчётов.
**Правило релиза:** только Preview; Production не менять без отдельного решения.  
**Назначение:** рабочее ТЗ для следующих крупных итераций. Это не список пожеланий «на будущее»: каждый пункт должен завершаться проверкой и доказательством.

> Все старые CI run IDs, Preview deployment IDs и отмеченные ниже результаты — исторические evidence snapshots на дату соответствующей записи. Они не подтверждают текущую ветку или текущий Production. Текущий commit/PR/CI/Preview state сверяется только с актуальным GitHub API snapshot в PROJECT_STATUS.md.

## P0 code implementation — retry recovery and shared-plan version validation (6 декабря 2026)

- [x] Backend P0.2: PlanUpdate.expected_updated_at теперь требует timezone-aware timestamp. Naive ISO datetime возвращает HTTP 422 до обращения к БД; добавлен regression test в backend/tests/test_api.py.
- [x] Frontend P0.4: retry каталога и account data повторяет соответствующий loading effect без window.location.reload(); текущий URL/экран остаётся на месте.
- [x] Добавлены Playwright regressions: /api/cities 503→retry; /api/places 503→retry с повторным запросом cities/places/events/updates и исчезновением loading banner; authenticated /api/me 503→success с сохранением planner prompt/route и без document reload.
- [x] Полная локальная проверка после изменений: Vite build PASS; frontend unit 24 passed; Playwright 41 passed; backend pytest 172 passed; git diff --check PASS.
- [!] Это локальные результаты текущей рабочей копии. Новый commit/push/PR/CI/Preview ещё не выполнены; не переносить эти результаты на GitHub или Preview.
- [!] Добавлен authenticated Playwright сценарий account-data retry: mock session, первый /api/me ответ 503, повторный успешен; AI prompt, URL /planner и единственная main-frame navigation сохраняются. Полный suite 41 passed локально; GitHub CI/Preview ещё не подтверждены.
- [ ] P1: E2E logout/session switch while /api/me is pending; late response must not restore previous-owner data.
- [ ] P1: verify idempotency and partial-write behavior if account sync fails after guest activity migration begins.
- [ ] P1: verify city changes and concurrent retries cancel stale requests and do not duplicate results.
- [ ] После публикации Draft PR проверить все jobs и Preview строго на PR head SHA.
- [ ] Провести non-production Supabase Auth/two-account E2E; Primary DB не использовать.

## Platform, agent workflow and build hygiene audit (6 декабря 2026)

- [x] Architect, Backend, Security, QA и AI/Product выполнили отдельные read-only Codex CLI процессы; каждый завершился с exit code 0. Их выводы сохранены в локальных JSONL артефактах и итоговом synthesis report.
- [x] Два отдельных task-scoped Codex процесса выполнили изменения: frontend build cleanup и документация/agent workflow. Это не были PR или merge операции.
- [x] `npm run build` прошёл дважды подряд; `npm run test:unit` — **24 passed** (включая cleanup/verification tests). `verify-generated-assets.js` подтвердил 7 HTML `src`/`href` `/assets/` references → 7 существующих bundles; сохранены `duo-features.js`, `minsk-auth.js`, `favicon.ico`.
- [x] Повторный полный Playwright suite на текущем working tree: **41 passed**.
- [x] Пять подтверждённо устаревших hashed bundle files удалены из локального production output; добавлен prebuild cleanup только для `public/assets/` и `public/index.html`.
- [x] CI trigger расширен на все Pull Requests, включая PR к feature branches. Проверка YAML/diff локальная; GitHub CI для текущего HEAD ещё не запускался.
- [x] Обновлены README, SECURITY, ARCHITECTURE, FRONTEND, agent workflow, 10/10 standard, production spec и project handover; зафиксировано решение modular monorepo.
- [!] Нет PR, push, CI или Preview для текущего локального HEAD; remote branch ref всё ещё указывает на base commit. Merge и Production deploy не выполнялись.
- [ ] Следующий архитектурный этап: выделить FastAPI routers/services из backend/app/main.py и разбить frontend/src/main.jsx на route/state/components без смены фреймворка.
- [ ] Следующие release gates: свежие two-account Supabase/Auth проверки, data-quality sample audit, versioned AI evaluation, secret scanning/branch protection evidence и пользовательские usability sessions.

## Предыдущая проверенная итерация — P0.3 / P0.4 (6 декабря 2026)

> Исторический snapshot до следующей P0 retry/account-validation итерации. Для актуальных результатов см. верхний раздел P0 code implementation и P0 report.

**Рабочая ветка:** `agents/p0-route-reliability`, основана на `main` commit `5777879`.

- [x] Добавлена owner-scoped видимость `profile`, `activity`, `plans`, `preferences` и `health`: состояние показывается только когда загруженный owner совпадает с текущей Supabase session.
- [x] Действия с активностью и планами блокируются до загрузки данных текущего владельца; асинхронные ответы проверяют владельца перед обновлением UI.
- [x] При фактической смене user ID очищаются временные данные предыдущего аккаунта (выбранное место/заметка, редактор плана, AI-результат, парная аналитика и предпочтения); refresh токена того же пользователя не сбрасывает экран.
- [x] `MatchScreen` перемонтируется при смене user ID; guest и per-account localStorage namespaces сохранены.
- [x] Добавлены unit tests для owner-scoped state и guest fallback. Локально: `npm run test:unit` — **18 passed**, `npm run build` — passed.
- [x] Добавлена Playwright матрица прямого открытия и reload для 13 путей (`/`, `/planner`, `/calendar`, `/map`, `/match`, `/events`, `/places`, `/favorites`, `/history`, `/notes`, `/analytics`, `/profile`, `/couple`). Проверяется route-specific content, а не только URL.
- [x] Добавлена проверка browser Back/Forward через клики внутри SPA; URL, активная вкладка и содержимое экрана сверяются после каждого перехода. Локальный полный Playwright suite — **41 passed**.
- [x] Убрана зависимость attribution E2E от доступности стороннего image host: тест проверяет автора и лицензию; загрузка реального изображения не считается доказанной этим тестом.
- [!] GitHub Actions run `47586734351` на базовом `main` commit `5777879`: backend/RLS CI, frontend build/unit/audit и Playwright jobs — успешно. Это проверка `main`, не текущей feature branch.
- [!] Локальный feature commit создан. GitHub CLI не авторизован: feature commit не удалось отправить; удалённая ветка `agents/p0-route-reliability` создана, но пока указывает на base `main`. PR, branch CI и Preview ещё отсутствуют.
- [!] Реальный Supabase lifecycle (confirmation email, refresh/expiry, logout) и приватность двух настоящих аккаунтов не проверены. Primary DB не использовалась; migrations, writes и deploy не выполнялись.

## Аудит seed-каталога и API-контрактов (5 декабря 2026)

- [x] Добавлены backend contract tests: неизвестный город, верхняя граница лимита мест, метаданные источника события и фильтрация событий по локальной дате города.
- [x] Добавлены seed integrity tests: уникальность slug, диапазон координат для подтверждённых точек, допустимые значения risk/difficulty и отказ от импорта фото без полной атрибуции. CI #377: backend 148 passed.
- [!] Актуальный `backend/seed/places.json` содержит **182 записи** (это seed-файл, не live Preview): 0 дубликатов slug; 1 место без координат; 39 точек с координатами, но без подтверждения точности; 116 записей без официального сайта; 47 без подтверждённого рейтинга.
- [x] В seed есть 18 URL изображений с неполной атрибуцией; они намеренно не импортируются политикой `photo_seed_values`, проверенной backend tests. Для каждого требуется найти и записать автора и лицензию либо удалить старую ссылку.
- [x] CI #377 для commit `2ca3289`: backend **148 passed**, frontend unit tests + `npm audit` + production build прошли, Playwright **25 passed**.
- [ ] Следующий этап каталога: верификация 39 координат, проверка 116 официальных сайтов, 47 оценок и актуальных цен по источникам; автоматическая проверка URL не заменяет ручную проверку содержимого.

## Последнее подтверждение календаря и Preview (5 декабря 2026)

- [x] CI `#368` для `1f6c147`: backend tests, frontend production build, unit tests, npm audit и Playwright browser smoke прошли; **25 Playwright tests passed**.
- [x] Гостевой дневник: избранное → посещение → оценка → заметка → reload; сценарий проходит в CI.
- [x] Гостевой план: создание → редактирование → сохранение → reload; сценарий проходит в CI.
- [x] Календарь: сохранённый план отображается на своей дате; кнопка «Сегодня» возвращает текущую дату; удаление очищает localStorage и запись не возвращается после reload.
- [x] Исправлена реальная ошибка календаря: редактирование плана из календаря теперь переключает вкладку на планировщик и показывает редактор (commit `ddb49b6`); E2E подтверждает изменение и повторное отображение в календаре.
- [x] Исправлены E2E fixtures: тестовый каталог теперь содержит обязательные `level` и `risk`; fixture календаря создаётся один раз за browser session, а не восстанавливает удалённую запись на reload.
- [x] Preview deployment `dpl_HwKm9oYLSsiTkKnF685RRAKp8QLp` для `1f6c147` — READY; главная, `/calendar`, `/planner` и `/api/health` вернули HTTP 200.
- [x] API smoke на Preview: `/api/health`, `/api/cities`, `/api/places`, `/api/events`, `/api/ai/status` ответили HTTP 200.
- [!] Срез каталога Preview: 150 мест и 35 событий; только 7 из 150 мест имеют фото с полной атрибуцией (URL, источник, автор и лицензия). Остальные места явно показывают состояние «ФОТО НЕ ДОБАВЛЕНО» — фальшивыми фото покрытие не маскируется.
- [!] `/api/ai/status` на Preview возвращает `available: false`; генерация через внешний AI-провайдер в этом окружении пока не подтверждена.
- [!] CI всё ещё выводит ожидаемые Vite proxy warnings для `/api/ai/status` в отдельных тестах, запускающих frontend без backend; сами 25 browser tests прошли.

## Последнее подтверждение CI и auth audit (5 декабря 2026)

- [x] CI `#357` для commit `45bb752`: backend tests, frontend unit tests, `npm audit`, production build и browser smoke прошли; Playwright `21 passed`.
- [x] Исправление analytics overflow подтверждено повторным viewport matrix: `/analytics` больше не расширяет страницу на 1440px.
- [x] Password recovery mock E2E прошёл: endpoint `/auth/v1/recover` получает email, redirect ведёт на origin deployment, ответ не раскрывает существование аккаунта.

- [!] CI `#354` для docs-only commit `b5408cb` выявил дополнительный реальный overflow: `/analytics` при viewport `1440px` расширял document до `1513px` (19 browser tests passed, 1 failed). Backend и frontend build/unit/audit прошли.
- [x] Исправлены потенциальные intrinsic-width причины в analytics grid: `min-width: 0`, `minmax(0, …)` для колонок и согласованные responsive breakpoints. E2E диагностика теперь выводит конкретные элементы, выходящие за viewport. CI `#357` подтвердил исправление: viewport matrix и password recovery mock E2E прошли; всего `21 passed`.
- [x] Добавлен password recovery UI: запрос письма с `redirectTo` на текущий deployment origin, generic response без раскрытия существования аккаунта, обработка `PASSWORD_RECOVERY` и установка нового пароля через Supabase `updateUser`. Добавлен Playwright тест на recover endpoint; CI `#357` подтвердил сценарий (`21 passed`).

- [x] CI run `#346` для `6b9b9cd`: backend `135 passed`; frontend unit tests, `npm audit` и production build прошли; Playwright browser smoke — `20 passed`.
- [x] CI run `#353` для `534d4bb`: backend `135 passed`, frontend unit tests/audit/production build прошли, Playwright browser smoke — `20 passed`; Preview deployment `dpl_9xHfHpr8dxyTmRanwcsL34aMUXjQ` — READY.
- [x] Исправлена прокрутка fixed sidebar: нижняя кнопка аккаунта доступна на коротком desktop viewport; E2E проверяет именно `.user-mini`.
- [!] Browser smoke пишет ожидаемые proxy warnings для `/api/ai/status`, поскольку тестовый frontend запускается без backend; AI API сценарии должны мокировать endpoint или запускать backend.
- [!] Исторический CI snapshot `#346` сообщал пропуск live PostgreSQL RLS из-за отсутствовавшего тогда test DB URL. Текущий workflow использует ephemeral PostgreSQL 17 service; статус конкретной ветки подтверждается только свежим GitHub run/check для её SHA.
- [x] В текущей auth-итерации добавлена защита от смешивания клиентских данных при переключении аккаунта: activity cache записывается только после загрузки данных владельца; при смене user ID старые profile/activity/plans очищаются до загрузки нового аккаунта. Preferences и health settings хранятся в отдельных localStorage namespaces для каждого пользователя.
- [x] Начальная загрузка Supabase session больше не может перезаписать более свежее событие auth state.
- [!] Реальная доставка confirmation email и recovery email, callback allow-list, refresh/expiry и тестирование двумя настоящими аккаунтами по-прежнему не подтверждены. Password recovery flow покрыт mock E2E, не live email.

## 0. Что уже сделано в этой итерации

- [x] Зафиксирована новая арт-дирекция: светлый городской editorial-интерфейс, Space Grotesk + DM Sans, фиолетовый primary.
- [x] Основные реальные React-селекторы получили новую светлую тему.
- [x] Исправлены отдельные правила AI-планировщика: `.planner-mode-switch`, `.ai-prompt-field textarea`, `.ai-revision-panel textarea`, состояния focus/placeholder/error.
- [x] Исправление планировщика собрано в Preview: deployment `dpl_9JMsNU41HizSmBwvYD5h7bwWDms2`, commit `75d365f`, статус READY.
- [x] Описаны продуктовые и визуальные критерии в `PRODUCT_REDESIGN_SPEC.md`.

**Важно:** READY подтверждает сборку и публикацию Preview, но не подтверждает визуальную корректность всех экранов, работу авторизации, AI-провайдера или пользовательских сценариев.

## 1. P0 — обязательные исправления до объединения PR

### P0.1. Единая тема без «просачивания» старого дизайна
- [ ] Проверить все экраны и модальные окна на остатки старого dark-green/lime и терракотового оформления.
- [x] Убрать найденные жёстко заданные lime-акценты из маркеров карты, линии маршрута и графиков; подсказки графиков перевести на светлую поверхность (коммит `7981f84`).
- [ ] Провести полный проход по оставшимся стилям и компонентам: найдено 273 CSS-класса, таблица стилей около 143 КБ и несколько исторических font-family — требуется аккуратная консолидация без регрессий.
- [ ] Удалить дублирующие и конфликтующие CSS-слои после сверки с JSX; не добавлять новые override вслепую.
- [ ] Вынести цвета, границы, радиусы, тени и focus-ring в единые design tokens.
- [ ] Проверить состояния hover, active, disabled, loading, error, empty и keyboard focus.
- [ ] Особое внимание: auth/modal, карточки мест, календарь, карта, профиль, редактор плана, заметки и AI revision.

### P0.2. Планировщик DUO
- [x] Исправить тёмный AI-переключатель и тёмное поле запроса на светлую тему.
- [ ] Проверить Quick plan и AI plan на desktop 1440 px, tablet 900 px, mobile 390/320 px.
- [ ] Проверить все поля: дата не раньше сегодняшней даты города, время, длительность, размер компании, настроение, бюджет.
- [ ] Проверить, что переключение Classic/AI не стирает введённые значения и не оставляет устаревшую ошибку.
- [ ] Проверить состояния AI: загрузка статуса, недоступность провайдера, отсутствие входа, генерация, timeout, серверная ошибка, пустой результат, успешный результат.
- [x] Гостевой сценарий сохранения, повторного редактирования после reload, отображения и удаления плана в календаре покрыт CI #368 (25 passed).
- [ ] Повторить сохранение/редактирование/удаление через API в пространстве пары с двумя реальными аккаунтами.
- [ ] Проверить координаты: точки без координат не должны превращаться в выдуманные маркеры; подпись схемы маршрута должна оставаться честной.
- [ ] Проверить построение внешней навигации для 1, 2 и 3+ остановок, включая адреса без координат.
- [ ] Улучшить UX: явно показывать лимит 1200 символов, количество остановок и итоговый бюджет; кнопка генерации должна объяснять, почему она недоступна.

### P0.3. Авторизация и персональные данные
- [ ] Полный сценарий: регистрация → подтверждение email → возврат в приложение → вход → выход.
- [ ] Проверить redirect URL для Preview и Production отдельно; исключить localhost в production flow.
- [x] Добавлены backend regression tests для отказа JWT при неверных issuer/audience, истёкшем токене и неверной подписи (проверка кода; полный Supabase auth flow остаётся ручным блокером).
- [x] Защищена initial session hydration от перезаписи более свежего auth event; [ ] проверить реальное обновление/истечение Supabase session и обработку сетевой ошибки.
- [x] Добавлен owner guard для local activity persistence и очистка старого account state при смене user ID; покрыто unit-тестами. [ ] Проверить миграцию гостевых избранного/истории на реальном Supabase без дубликатов.
- [ ] Проверить приватность пары: два тестовых аккаунта, приглашение, принятие, разрыв связи, доступ к общим данным.
- [ ] Не показывать успешное сохранение до подтверждения API.

### P0.4. Стабильность загрузки и навигации
- [x] Добавлена прокрутка fixed sidebar на коротких экранах; доступность `.user-mini` подтверждена CI `#346`.
- [ ] Проверить прямое открытие и обновление всех путей: `/`, `/planner`, `/calendar`, `/map`, `/match`, `/events`, `/places`, `/history`, `/notes`, `/analytics`, `/profile`, `/couple`.
- [!] Локальный Playwright проверяет browser Back/Forward, URL и активную вкладку; 39 тестов полного suite прошли. Требуется повторить на CI/Preview текущего PR.
- [ ] Проверить загрузку городов, мест, событий и обновлений при медленной сети, частичном отказе API и пустом ответе.
- [!] Retry для каталога и account data повторяет запрос без полной перезагрузки; E2E подтверждает восстановление каталога на /planner. Полное покрытие retry для всех сетевых блоков остаётся открытым; authenticated account retry покрыт mock E2E.
- [ ] Проверить отсутствие белого/чёрного экрана при исключении в React.

## 2. P1 — продуктовые улучшения с высоким эффектом

### P1.1. Discovery и каталог
- [ ] Сделать поиск предсказуемым: Enter и кнопка «Найти» должны вести в каталог с тем же запросом и видимым результатом.
- [ ] Добавить debounce для поиска, очистку запроса и понятное пустое состояние.
- [ ] Уточнить сортировки: релевантность, рейтинг, цена, близость (только если есть координаты).
- [ ] У карточек единый набор полезных фактов: район, цена, рейтинг/количество отзывов — только если значения реально известны.
- [ ] Не выдавать иллюстрацию/градиент категории за фото конкретного заведения.
- [ ] Проверить битые изображения, lazy loading, aspect-ratio и отсутствие скачков layout.
- [ ] Убрать повторяющиеся рекомендации и обеспечить разнообразие категорий.

### P1.2. Карта
- [x] Согласовать цвета маркеров и линии маршрута с новой фиолетовой темой; подтверждённые точки — фиолетовые, ориентировочные — остаются отдельным тёплым оттенком.
- [ ] Проверить фильтры по категории/району, поиск по месту/улице, спутник, очистку фильтров и nearby radius.
- [ ] Проверить группировку филиалов: один бизнес с несколькими адресами не должен терять филиалы или дублировать карточки.
- [ ] Сделать различие подтверждённых и ориентировочных координат понятным, но не перегружать карту.
- [ ] Проверить пустые/невалидные координаты, нулевые значения и корректность fitBounds.
- [ ] Проверить мобильную высоту карты, popup, список результатов и взаимодействие с нижней навигацией.
- [ ] Не включать тяжёлые анимации маркеров и бесконечные эффекты.

### P1.3. Избранное, история, заметки, оценки
- [ ] Проверить независимость режимов «один» и «вдвоём».
- [ ] Проверить сохранение статусов «хочу посетить», «посетил», оценки и заметок после перезагрузки.
- [ ] Проверить переход от оценки 5 к предложению оставить отзыв; не блокировать остальные оценки.
- [ ] Добавить полезные действия в пустые состояния: открыть каталог, создать план, добавить заметку.
- [ ] Проверить, что удаление заметки/оценки/избранного синхронизируется с API и не восстанавливается после reload.
- [ ] Проверить отображение заметок в профиле и истории.

### P1.4. Календарь и события
- [ ] Проверить границы месяца, переходы назад/вперёд, кнопку «Сегодня», часовой пояс города.
- [ ] Проверить события без времени, отменённые/перенесённые события и даты в прошлом.
- [x] Гостевой режим: редактирование плана из календаря, сохранение, отображение обновлённого названия; удаление и отсутствие записи после reload — CI #368.
- [ ] Проверить конкурентное редактирование и удаление планов в пространстве пары.
- [ ] Не создавать fake-события и не подменять неизвестные часы работы догадками.

### P1.5. Match и совместный режим
- [ ] Пройти сценарий двумя реальными тестовыми аккаунтами: создать сессию → присоединиться → выбрать независимо → увидеть совпадения.
- [ ] Проверить повторное открытие сессии, истечение, отсутствие партнёра и конфликтующие ответы.
- [ ] На карте и в каталоге выделять совпадения только при наличии реального результата матча.
- [ ] Дать пользователю ясное объяснение, какие предпочтения общие, а какие личные.

## 3. P1 — визуальная полировка

- [x] Заменить старые зелёные акценты графиков и тёмные tooltip на фиолетовые акценты и светлые tooltip.
- [ ] Привести все экраны к одной шкале отступов и размеров заголовков.
- [ ] Увеличить мелкие подписи, которые сейчас теряются на 1440 px и особенно на мобильном.
- [ ] Проверить длину русского текста: длинные названия, адреса, ошибки, кнопки и пустые состояния.
- [ ] Убрать декоративные карточки, которые не дают действия или информации.
- [ ] Не добавлять анимацию там, где она мешает сканированию или задерживает интерфейс.
- [ ] Проверить reduced motion и управление с клавиатуры.
- [ ] Проверить контраст WCAG AA для обычного текста и видимость focus ring.
- [ ] Убедиться, что touch targets основных действий около 44×44 px.

## 4. P2 — что добавить после стабилизации

- [ ] DUO Match: быстрый совместный выбор карточек с независимым голосованием и списком совпадений.
- [ ] Более качественные AI-рекомендации: обоснование каждого места, фактические данные каталога, ограничения и fallback без LLM.
- [ ] Персональные коллекции: «на выходные», «недорого», «активно», «новые места».
- [ ] Экспорт плана и ссылки-приглашения для партнёра.
- [ ] Поддержка сезонности, часов работы и актуальности событий с явной датой обновления источника.
- [ ] После завершения Минска — архитектурная подготовка к новым городам; не распыляться на кино/игры до качества основного сценария.

## 5. Что убрать / не делать

- Не добавлять ещё один слой CSS override вместо исправления источника конфликта.
- Не добавлять новые библиотеки анимаций, WebGL, Three.js или canvas ради декоративного эффекта.
- Не использовать fake-рейтинги, fake-отзывы, fake-аналитику, выдуманные координаты и несуществующие часы работы.
- Не показывать placeholder-фото так, будто это фотография конкретного места.
- Не делать новые PR ради одного мелкого CSS изменения; объединять связанные исправления в логические этапы.
- Не менять Production, секреты, Supabase schema или настройки авторизации без отдельной проверки и согласования.

## 6. План проверки каждого релизного кандидата

### Автоматические проверки
- [ ] `npm ci && npm run build` для frontend.
- [ ] Frontend unit/component tests (если отсутствуют — добавить минимальный набор для критичных утилит/состояний).
- [ ] `pytest` для backend.
- [x] Расширен `supabase/tests/database/rls_isolation.sql`: добавлена проверка, что personal activity видна/изменяема только владельцу. На момент этой исторической записи CI execution ещё не был подтверждён; текущий workflow запускает suite на ephemeral PostgreSQL 17 service, и результат проверяется по exact head SHA.
- [ ] Отдельно проверить hosted Supabase Auth/Realtime lifecycle двумя реальными тестовыми аккаунтами; это не заменяется disposable PostgreSQL CI harness.
- [ ] Playwright smoke: открытие главной, каталога, карты, планировщика, профиля; ошибки console/page; отсутствие горизонтального overflow.
- [ ] Проверка API: `/api/health`, `/api/cities`, `/api/places`, `/api/events`, `/api/ai/status`.

### Ручная матрица
| Экран | Desktop 1440 | Tablet 900 | Mobile 390 | Mobile 320 |
|---|---:|---:|---:|---:|
| Discovery | [ ] | [ ] | [ ] | [ ] |
| Каталог / избранное | [ ] | [ ] | [ ] | [ ] |
| Карта | [ ] | [ ] | [ ] | [ ] |
| Планировщик Quick | [ ] | [ ] | [ ] | [ ] |
| Планировщик AI | [ ] | [ ] | [ ] | [ ] |
| Календарь | [ ] | [ ] | [ ] | [ ] |
| Профиль / auth | [ ] | [ ] | [ ] | [ ] |
| История / заметки | [ ] | [ ] | [ ] | [ ] |
| Match / Couple | [ ] | [ ] | [ ] | [ ] |
| Модальные окна | [ ] | [ ] | [ ] | [ ] |

## 7. Definition of Done

Работа считается завершённой только если:
1. Изменение проверено на реальной разметке и реальном Preview.
2. Сборка завершилась READY, а автоматические проверки прошли.
3. Критичный пользовательский сценарий проверен end-to-end.
4. Нет новых console errors, критичных network failures и горизонтального скролла.
5. Изменения сгруппированы в осмысленный коммит/PR.
6. В описании результата отдельно указано: что изменено, что проверено, что не удалось проверить.
7. PR #69 остаётся открытым до явного разрешения на merge.


## Киноафиша: фильмы и сеансы по кинотеатрам (5 декабря 2026)

- [x] Добавлена группировка кинопоказов по нормализованному названию фильма: один фильм — одна карточка, даже если у него несколько кинотеатров и сеансов.
- [x] В карточке показывается количество площадок и сеансов; в деталях — адрес, дата, время и ссылка на билеты каждого сеанса.
- [x] Календарь и планировщик продолжают получать исходные записи сеансов, не схлопывая разные даты/время.
- [x] Подключён источник киноафиши Hubl (https://hubl.by/minsk/kino) к allow-list event importer; записи из этого feed классифицируются как «Кино».
- [x] Добавлены frontend unit tests для нескольких кинотеатров, нормализации названий, сохранения ticket URL и защиты обычных событий от группировки.
- [x] Добавлен backend test для структурированного JSON-LD ScreeningEvent.
- [x] Справочник расширен до 25 кинотеатров/киноплощадок Минска по каталогам KinoBest и Hubl; добавлены Синемариум, SKYLINE Cinema, Prizma cinema и 3D-Кино в Корона-Сити. Замок уточнён как 3D-Кино (ТЦ Замок).
- [!] Новые cinema seed-записи пока находятся в Git; их импорт в подключённую БД не выполнялся, поэтому не считать их уже опубликованными на Preview/Production.
- [!] SQL migration для duo_event_sources и обновление Edge Function закоммичены, но не применялись/не деплоились в Supabase; Production и подключённая БД не изменялись.
- [!] Hubl подтверждён как действующая киноафиша с 29 площадками в своём каталоге; DUO seed содержит 25 отобранных кинотеатров/киноплощадок Минска. Сам факт наличия каталога не означает, что парсер уже получает реальные сеансы.
- [!] Нужно подтвердить live ingestion на Preview. Текущий importer Hubl пока проверен на JSON-LD фикстуре, а не на фактической HTML-разметке страницы; до такой проверки нельзя считать live расписание подключённым.
- [!] Не добавлять статические сеансы с придуманными датами/ценами. Цены и билеты показывать только из источника.
- [ ] Расширить покрытие кинотеатров официальными билетными системами и источниками расписания после проверки условий доступа и стабильности.


## Качество кино-каталога: расширение источников (5 декабря 2026)

- [x] Проверен каталог Hubl: он перечисляет 29 кинотеатров/площадок в Минске и предоставляет отдельные страницы фильмов с сеансами по площадкам.
- [x] Seed дополнен 4 площадками с адресами из Hubl: Синемариум, SKYLINE Cinema (Galileo), Prizma cinema и 3D-Кино (Корона-Сити). Итого в DUO seed — 25 записей кинотеатров/площадок.
- [x] Для новых площадок не выдумывались координаты и рейтинг: координаты null, location_verified=false, рейтинг/отзывы не заданы.
- [x] Добавлены тесты на новые записи, source URL и неподтверждённые координаты.
- [!] Из 29 Hubl объектов не все автоматически являются кинотеатрами Минска (например, в каталоге встречаются объекты из других городов и нестандартные площадки); 25 — отобранные подтверждённые записи, а не заявление о полном охвате.
- [!] Live HTML ingestion остаётся отдельной задачей: текущий JSON-LD importer не доказал, что извлекает реальные Hubl screening records.
- [x] Синхронизация теперь явно возвращает ошибку, если Hubl cinema feed не дал ни одного структурированного сеанса; пустая выдача больше не выглядит как успешный импорт с нулём событий.
- [x] Добавлен backend regression test для этого сценария.


## Сеть mooon: филиалы и единая карточка (5 декабря 2026)

- [x] Проверены три действующие площадки mooon в Минске: Minsk City Mall, Dana Mall и Palazzo; адреса подтверждаются KinoBest.
- [x] Все три филиала имеют единый официальный сайт сети и в каталоге DUO группируются в одну карточку с тремя адресами.
- [x] Добавлены ориентировочные координаты зданий: Minsk City Mall и Dana Mall — по адресным карточкам Яндекс Карт; Palazzo — по карточке BestBelarus с GPS. `location_verified=false`, потому что координата обозначает здание, а не проверенный вход в кинотеатр. Источники: https://yandex.by/maps/157/minsk/house/Zk4YcwNlT00PQFtpfXR5eHthZA%3D%3D/inside/ · https://yandex.by/maps/157/minsk/house/Zk4YcAJiSEAAQFtpfXVycnphYA%3D%3D/inside/?page=8 · https://bestbelarus.by/services/all/kinoprostarnstvo-mooon-v-palazzo/
- [x] Логика объединения сетей вынесена из монолитного main.jsx в отдельный модуль frontend/src/place-groups.js; добавлены unit-тесты для mooon (3 филиала), АртКинотеатра (2 филиала), alias-групп и защиты от ложного объединения.
- [!] mooon в ТРК Triniti не добавляется в Минск: проверка страницы Hubl показывает, что эта площадка находится в Гродно, несмотря на появление ссылки в фильтре минской страницы.
- [ ] Проверить поведение объединённой карточки и сохранение активности на Preview после завершения CI.


## Защита группировки сетей и E2E mooon (5 декабря 2026)

- [x] Ограничено объединение филиалов одинаковым городом и категорией: одинаковое название кинотеатра и кафе или филиалы из разных городов не схлопываются.
- [x] Повторные строки одного slug не создают дубли филиалов.
- [x] Добавлены unit-тесты для разделения городов/категорий и дедупликации slug.
- [x] Добавлен Playwright сценарий: три записи mooon дают одну карточку, в деталях доступны все три адреса и официальный сайт.
- [ ] Дождаться CI и проверить сценарий на Preview; тест использует контролируемый API fixture и не подтверждает импорт seed в live DB.


## Аналитика: горизонтальное переполнение графика (5 декабря 2026)

- [x] Browser matrix выявил выход графика Recharts за viewport на маршруте /analytics при ширине 1440 px (SVG доходил до x=1513).
- [x] Ограничена ширина grid/chart контейнеров; добавлены clipping и inline-size containment для графика, чтобы intrinsic-размер SVG не расширял страницу.
- [x] Повторный Playwright прогон CI #406 прошёл: browser smoke, backend и frontend build/unit tests завершились успешно. Отдельный тест на tooltip clipping пока не добавлен.


## Карта: независимые филиалы mooon (5 декабря 2026)

- [x] Добавлен Playwright сценарий с тремя адресными точками mooon: Minsk City Mall, Dana Mall и Palazzo.
- [x] Тест проверяет три независимых результата списка, три Leaflet CircleMarker и явную маркировку координат как ориентировочных.
- [ ] CI #410 проверяет актуальную версию E2E; предыдущий прогон #408 отменён после обновления тестовой фикстуры. Фикстура проверяет UI/геометрию, но не подтверждает импорт seed в live DB.


## Внешняя проверка источника киноафиши Hubl (5 декабря 2026)

- [x] Публичная киноафиша Hubl открывается и показывает актуальный каталог событий Минска; на страницах отдельных фильмов есть сеансы, разбитые по площадкам, адресам, датам и времени.
- [x] Подтверждено, что Hubl публикует отдельные страницы фильмов и расписание по нескольким кинотеатрам: https://hubl.by/minsk/kino · https://hubl.by/minsk/kino/golodnye-igry-rassvet-zhatvy-1
- [!] Это подтверждает пригодность Hubl как внешнего источника, но не формат JSON-LD в HTML и не работу DUO importer. Live parser validation остаётся незакрытой задачей.


## Карта mooon и приоритеты владельца — 5 декабря 2026

- [x] Playwright E2E проверяет три отдельных адресных результата и три Leaflet Canvas marker для филиалов mooon; все координаты обозначены ориентировочными.
- [x] CI #411 завершился успешно: backend, frontend production build/unit tests и browser smoke прошли.
- [!] E2E использует API fixture и не доказывает импорт филиалов/координат в подключённую БД.
- [x] В основном Production Readiness Spec добавлена политика P0–P3: новые пожелания владельца получают приоритет и критерий приёмки, но не вытесняют P0 release blockers.
- [x] Киноафиша Минска зафиксирована как ограниченное P1-исключение по прямому требованию владельца; другие новые вертикали остаются вне ближайшего релиза.
- [!] PR #69 уже merged в main (объединение произошло до этой итерации); дальнейшие изменения ведутся отдельными коммитами от main.

## Следующая техническая проверка: live cinema feed

- [ ] Проверить реальный HTML Hubl и доказать, что в нём присутствуют JSON-LD ScreeningEvent с корректными датами/площадками либо документировать фактический формат.
- [ ] Не считать JSON-LD фикстуры доказательством работы live importer.
- [ ] Проверить timezone: локальные даты/время Минска должны сохраняться без смещения.
- [ ] Проверить, что исчезнувшие/отменённые сеансы не остаются бессрочно активными и что частичный отказ источника не удаляет корректные данные.
- [ ] Проверить live feed на Preview только после наличия безопасной тестовой БД/окружения; Production/Supabase не менять без отдельного разрешения.


## Киноафиша: часовой пояс и временные метки (6 декабря 2026)

- [x] Парсер интерпретирует timestamps без timezone как локальное время Минска (Europe/Minsk), а не как UTC.
- [x] Явные UTC/offset timestamps сохраняют исходный момент времени.
- [x] startDate/endDate проходят единый parser; невалидные даты отбрасываются.
- [x] Добавлены backend regression tests для naive Minsk time, UTC offset, invalid values и полного ScreeningEvent.
- [!] Это исправляет нормализацию времени, но не доказывает live Hubl JSON-LD ingestion: фактическая разметка Hubl всё ещё должна быть проверена на backend Preview.


## RLS integration test syntax audit (6 декабря 2026)

- [x] Исправлен некорректный dollar-quote в `supabase/tests/database/rls_isolation.sql`: `DO $test$ ... END $test$;`.
- [x] Добавлен backend regression test, проверяющий корректность dollar-quote delimiters во всех SQL-файлах Supabase и отклоняющий одиночный `$`.
- [x] Regression test: 2 passed.
- [x] PostgreSQL parser (`pglast`) принял все 48 SQL migrations/tests.
- [x] CI выводит GitHub Actions warning `RLS integration unverified`, если секрет подключения отсутствует; зелёный job больше не выглядит как подтверждение RLS.
- [!] Это подтверждает SQL outer syntax и баланс dollar-quote delimiters, но не исполняет PL/pgSQL тела и не заменяет тест на реальном Supabase PostgreSQL.
- [x] Историческое требование отдельного CI secret superseded: текущий workflow создаёт ephemeral PostgreSQL 17 service и задаёт job-local `DUO_RLS_TEST_DATABASE_URL`. Проверять фактический запуск и результат на каждом точном PR head SHA.


## Live RLS CI: disposable PostgreSQL runner (6 декабря 2026)

- [x] Добавлен test-only schema baseline `supabase/tests/database/bootstrap_schema.sql`, построенный по разрешённой read-only инспекции структуры Primary DB; production rows и secrets не экспортируются.
- [x] Добавлен `scripts/run_rls_integration.sh`: bootstrap → security migration → `rls_isolation.sql`; все fixture-изменения находятся внутри тестовых транзакций.
- [x] CI обновлён на одноразовый PostgreSQL 17.12 service container; для RLS suite больше не нужен внешний `DUO_RLS_TEST_DATABASE_URL` secret или отдельная облачная тестовая БД.
- [ ] Дождаться CI на коммите с новым runner и подтвердить, что полный RLS suite завершился успешно, а не skipped.
- [!] Disposable PostgreSQL baseline моделирует необходимые DUO schema/roles/auth.uid/RLS поведение, но не является полным hosted Supabase Auth stack; отдельные Preview/hosted Auth проверки остаются обязательными.
- [x] Primary DB использовалась только для чтения метаданных таблиц, колонок, constraints, RLS policies и функций. Никаких записей, миграций, настроек или deploy-операций в Primary/Production не выполнялось.

## RLS ownership-transfer regression correction (6 декабря 2026)

- [x] Повторная проверка выявила инвертированные assertions в двух новых SQL attack cases: прежний вариант принимал успешный перенос personal activity и couple activity как допустимый результат.
- [x] Исправлено: успешный UPDATE теперь приводит к явному падению теста; 0 изменённых строк (RLS USING) или `insufficient_privilege` (RLS WITH CHECK) считаются корректной блокировкой.
- [x] Для personal activity используется User C без существующей записи, чтобы уникальный индекс не маскировал отсутствие RLS.
- [x] Для couple activity используется Couple C без activity fixture, в которой User A не состоит, чтобы конфликт уникальности не маскировал отсутствие RLS.
- [x] Добавлены два backend regression tests, фиксирующие направление assertions и тестовые цели.
- [!] Это исправляет логику SQL-проверок. Историческая запись о том, что отдельной тестовой БД не было, superseded текущим ephemeral PostgreSQL 17 CI harness; текущий branch result остаётся NOT VERIFIED до свежего run на его SHA.


## Shared date-plan creator integrity (6 декабря 2026)

- [x] Статический аудит выявил, что RLS policy для UPDATE проверяла couple membership и `updated_by`, но не защищала `created_by` от подмены.
- [x] Добавлена миграция `20261206000100_prevent_plan_creator_reassignment.sql`: BEFORE UPDATE trigger запрещает менять автора плана с SQLSTATE `42501`; оба участника по-прежнему могут редактировать остальные поля и указывать собственного `updated_by`.
- [x] RLS integration script содержит attack case на попытку заменить автора и проверяет, что исходный `created_by` сохранился.
- [x] Backend regression test фиксирует trigger, SQLSTATE и сценарий атаки.
- [!] Миграция не применялась к Primary/Production. SQL/RLS/trigger execution покрывается ephemeral PostgreSQL 17 CI harness; hosted Supabase migration/Auth/Realtime behavior остаётся отдельной непроверенной проверкой.


## Shared date-plan editor positive-path coverage (6 декабря 2026)

- [x] Добавлен положительный SQL integration case для второго участника пары: User F редактирует общий план Couple A, меняет title и записывает собственный `updated_by`.
- [x] Проверяется, что `created_by` остаётся User A, а `updated_by` становится User F после успешного UPDATE.
- [x] Добавлен backend regression test, фиксирующий субъект второго участника, успешное изменение одной строки и обе audit identity.
- [!] Это расширяет проверку сценария в SQL suite. PostgreSQL execution выполняется через ephemeral PostgreSQL 17 CI service; успешный результат подтверждается только свежим workflow run на exact head SHA, а не наличием SQL assertion в файле.


## Couple membership DELETE isolation (6 декабря 2026)

- [x] Обнаружен P0-риск для проверки: authenticated имеет прямой SQL DELETE grant на `public.couple_members`, поэтому безопасность полностью зависит от row-level DELETE policy.
- [x] Добавлен SQL attack case: User A пытается удалить членство User F из Couple A; допустимы только 0 изменённых строк или `insufficient_privilege`.
- [x] После атаки проверяется, что членство User F всё ещё существует.
- [x] Добавлен backend regression test, фиксирующий субъект, цель и направление assertion.
- [!] Это добавляет проверку в integration suite, но не подтверждает реальное поведение policy до запуска на отдельной disposable PostgreSQL/Supabase БД.

## Privileged RPC and Match-role hardening audit (6 декабря 2026)

- [x] Повторно проверены migration definitions для `private.join_couple` и `private.set_couple_member_preferences`: SECURITY DEFINER, пустой `search_path`, проверка `auth.uid()` и членства пары, явные EXECUTE grants.
- [x] Проверена цепочка ролей Match: `duo_match_backend` — NOLOGIN/INHERIT, получает authenticated membership; browser role лишён прямого доступа к candidates/votes; `duo_api` может принять роль на транзакцию Match endpoint.
- [x] В PostgreSQL RLS integration suite добавлены проверки `has_function_privilege`, `pg_proc.prosecdef` и пустого `search_path` для privileged RPCs.
- [x] Добавлены backend static regression tests для миграций, role grants и runtime role switching.
- [!] Это статические и SQL integration assertions; фактическое исполнение на disposable Supabase PostgreSQL остаётся непроверенным до восстановления полного test baseline.

## Couple member-preferences RPC isolation (6 декабря 2026)

- [x] Добавлен live SQL positive path: участник сохраняет только собственный preferences JSON под `preferences.members[auth.uid()]`.
- [x] Проверяется, что запись не создаёт/не перезаписывает preferences второго участника.
- [x] Добавлены negative cases: нельзя изменить preferences чужой пары; payload с более чем 7 interests отклоняется SQLSTATE `22023`.
- [x] Добавлен backend static regression test для направлений и результатов integration assertions.
- [!] Live выполнение остаётся непроверенным без disposable Supabase-compatible schema.

## Couple self-leave positive path (6 декабря 2026)

- [x] Дополнен RLS suite положительным сценарием: пользователь удаляет только собственное членство в паре.
- [x] Проверяется, что DELETE затронул ровно одну строку и второй участник остался в `couple_members`.
- [x] Добавлен backend regression test, фиксирующий actor/target и ожидаемую cardinality.
- [!] Live PostgreSQL execution остаётся заблокирован отсутствием полного disposable test baseline.

## Local PostgreSQL function/trigger runtime probes (6 декабря 2026)

- [x] На изолированном PostgreSQL 17.12 контейнере применена фактическая migration `20261121173259_validate_couple_member_preferences.sql` поверх минимального mock Auth/table schema; проверены успешная запись собственного preferences, отказ для чужой пары, сохранность partner JSON и отклонение 8 interests с SQLSTATE `22023`; транзакция завершена `ROLLBACK`.
- [x] На том же изолированном контейнере применена фактическая migration `20261206000100_prevent_plan_creator_reassignment.sql`; проверено, что второй участник может изменить title/`updated_by`, а попытка изменить `created_by` завершается `42501`; тестовые данные откачены.
- [!] Это локальные runtime probes тел функций/триггера на минимальной схеме, а не полное доказательство Supabase RLS, ролей и Auth integration. Полный suite остаётся заблокирован отсутствием воспроизводимого начального schema baseline.

## Match mutual-vote RLS fixture correction (6 декабря 2026)

- [x] Исправлена последовательность live SQL suite: после negative/positive update-isolation проверки голос User A восстанавливается через JWT identity самого User A, затем User F обновляет только собственный голос.
- [x] Добавлен backend static regression test, который фиксирует смену actor identity и positive update обоих собственных голосов до mutual-match assertion.
- [!] Это исправление тестовой последовательности, не изменение production RLS policies.

 
## Couple self-leave RLS assertion context correction (6 декабря 2026)

- [x] Исправлена проверка сохранности второго участника после self-leave: до выхода SELECT policy разрешает видеть членов пары, но после выхода удаливший себя пользователь больше не имеет такой видимости.
- [x] Сам DELETE и проверка ROW_COUNT = 1 остаются под ролью authenticated; проверка наличия партнёра перенесена в отдельный assertion под привилегированной тестовой ролью после RESET ROLE.
- [x] Backend static regression test фиксирует разделение actor-context и privileged postcondition.
- [!] Это тестовый контекстный баг, а не проблема RLS политики удаления.

## Latest CI finding — 6 December 2026

- [x] Disposable PostgreSQL 17 service starts in GitHub Actions; the test-only schema bootstrap executes through its fixture inserts and reaches `COMMIT`.
- [!] Historical CI run #473 exposed a stray local-device diagnostic line appended after `COMMIT` in `supabase/tests/database/bootstrap_schema.sql`; PostgreSQL stopped at line 745. In that run, backend pytest, frontend audit/unit/build and browser smoke passed, but the backend job remained red because RLS integration failed.
- [x] The diagnostic line was removed. GitHub Actions run `47586734351` later passed on `main` SHA `5777879`, including the disposable PostgreSQL/RLS job. This is evidence for that SHA only, not for the current unpushed feature head.
- [ ] Do not infer hosted Supabase Auth/Realtime or two-real-account verification from the disposable PostgreSQL harness; those remain separate release gates.
- Safety: no Primary/Production database, credentials, settings, or deployments were used or changed.
