# DUO — Vercel Preview build fix (6 декабря 2026)

**PR:** #75 — P0: improve route recovery, plan validation and build hygiene
**Branch:** agents/p0-route-reliability
**Проверенный исходный head:** 05c665ffec1f7e84ad616054bc6010e96c96014b
**Статус:** локальный commit 3da9299 создан; PR #75 пока указывает на старый head 05c665f. Push и новый Vercel Preview ещё не выполнены.

## Причина сбоя

Первый Vercel Preview для PR #75 завершился ошибкой ENOENT при попытке прочитать public/assets/charts-BTtt3e2B.js. Vercel выполнил npm ci и npm run build; Vite успешно создал новые bundles, но prebuild cleanup удалил старый tracked hashed bundle, который Vercel builder ещё пытался упаковать из source snapshot.

## Что исправлено

- scripts/clean-generated-assets.js: перед любым действием проверяется allowlist. В локальной сборке старые generated bundles и index.html очищаются, как раньше. При VERCEL=1 существующие валидированные bundles и index.html сохраняются, чтобы не удалять файлы из source snapshot во время упаковки.
- scripts/verify-generated-assets.js: проверяет все ссылки из текущего HTML, продолжает fail closed на неизвестных файлах и отдельно возвращает unreferenced — валидные hashed файлы, не используемые новым HTML.
- scripts/clean-generated-assets.test.js: добавлены проверки Vercel preservation, process.env.VERCEL=1 без явной опции и fail-closed сценарий, где рядом с неизвестным файлом есть валидный bundle. Проверяется, что при отказе не меняются ни bundle, ни unknown asset, ни index.html.
- scripts/verify-generated-assets.test.js: добавлена проверка, что устаревший hashed bundle честно маркируется unreferenced, а новый HTML reference проверяется на существование.

Старые bundles, сохранённые в Vercel source snapshot, могут остаться в deployment как неиспользуемые файлы. Статус unreferenced не означает HTTP 404. Удаление их из Vercel artifact пока не заявляется.

## Проверки после исправления

| Проверка | Результат |
|---|---:|
| npm run test:unit | 28 passed |
| npm run build (локально) | PASS; 7 ссылок, 7 файлов, 0 unreferenced |
| VERCEL=1 npm run build с тестовым legacy bundle | PASS; 7 ссылок, 8 файлов, 1 unreferenced; старый файл сохранён |
| Повторный локальный npm run build | PASS; 7 файлов, 0 unreferenced; тестовый legacy bundle удалён |
| npx playwright test | 41 passed |
| Backend pytest | 172 passed на предыдущем кодовом SHA; backend после этого не менялся |
| git diff --check | PASS |

Полные локальные логи: /tmp/duo-agents-live/reports/20261206-vercel-fix-final-verification.log. Отдельная симуляция Vercel preserve + local cleanup завершилась exit code 0.

## Работа агентов и review

- Frontend Build/Release (PID 27014): реализовал snapshot-preservation fix и тесты.
- Security reviewer (PID 28023): PASS. Allowlist выполняется до Vercel preservation; проверенные имена не позволяют выйти за пределы public/assets; verifier не делает ложного заявления про HTTP 404.
- Первичный QA reviewer (PID 28024): нашёл отсутствие явной проверки VERCEL=1 и сохранения валидного sibling asset при fail-closed. Замечания переданы исполнителю.
- Frontend Test Engineer (PID 28746): добавил обе регрессионные проверки; npm run test:unit — 28 passed.
- Финальный QA reviewer (PID 29959): PASS на уровне кода; свежий Vercel Preview остаётся обязательным hosted acceptance gate.

## GitHub и Preview

На PR #75 head SHA 05c665f GitHub Actions прошёл:
- Backend tests, включая RLS на ephemeral PostgreSQL;
- Frontend production build, unit tests и dependency audit;
- Browser smoke tests.

Первый Vercel Preview на том же SHA завершился ERROR / ENOENT. Локальный commit с исправлением — 3da9299; он ещё не отправлен в PR #75. Следовательно, новый GitHub CI и Preview пока не подтверждены.

## Следующий приоритет

1. Получить финальный QA PASS по новым тестам.
2. Обновить FRONTEND.md, README, Production Readiness Spec, QA backlog и Project Status.
3. Создать commit и обновить PR #75.
4. Дождаться GitHub Actions и нового Vercel Preview на точном новом head SHA.
5. Если Preview READY — проверить главную страницу, прямые SPA routes и /assets/ ссылки. Отдельно выяснить, можно ли удалить старые неиспользуемые bundles из Vercel artifact без нарушения snapshot packaging.

## Ограничения

- PR #75 остаётся Draft.
- Merge и Production deploy не выполнялись.
- Supabase Primary DB не использовалась; migrations, seeds и writes отсутствуют.
- Production settings и secrets не менялись.
