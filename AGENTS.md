# Авито/Комп · мониторинг рынка с 26.12.2026

Перед каждым поиском на Авито и при приёме отчёта читать [правила поиска через Web Hands](market/WEB_HANDS_SEARCH.md) и журнал нужной категории. Сначала сверить задание, фактическую выдачу и подтверждения по карточкам. При смене цели исключить наследование прежнего региона, запроса и выбранной марки. Не отправлять повтор без проверяемого изменения. Диагностику и чужую выдачу не засчитывать за целевой сбор.

Перед выдачей любого изменения Web Hands обязательны три независимых контролёра Astra на одной и той же паре архивов. Третий лично проходит полный сценарий от получения команды до сверки сохранённого отчёта, истории и буфера. Если нет полного прогона или хотя бы одного положительного решения, выдача сборки запрещена. [Порядок допуска и границы локальной проверки](market/WEB_HANDS_SEARCH.md#три-независимые-проверки-web-hands).

Четвёртый независимый контролёр Astra проверяет соблюдение правил всей работы с Web Hands. До отправки ему передают точную редакцию каждого сообщения, каждого задания и итогов каждого сбора. При замечании исправляют и повторно предъявляют. До выдачи сборки и команды контролёр отдельно сверяет три технических заключения с той же парой архивов, фактическую форму, журнал, команду и границы доказанного. Положительные тесты стенда не подтверждают работу на сайте.

Для всех категорий собирать доступную форму целиком без заранее заданного перечня полей. `INSPECT_FILTERS` без исключений читает перечень и содержимое, включая сортировку, дочитывает появившиеся и разблокированные списки. Исключения допустимы только по явной просьбе пользователя. При недоступном списке продолжать обход, сохранять ключ и причину в отдельной квитанции. Неполное чтение необязательного поля не мешает сбору при подтверждении всех условий задания. Если подтверждения нет, сохранить проверенную часть и не засчитывать неподтверждённые объявления.

Анализировать рынок только по команде пользователя или после получения отчёта Web Hands. Не запускать фоновые проверки репозитория и аналитику по расписанию. Для подбора и оценки лотов открыть [действующие правила](market/README.md), [два ТОП-10 системных блоков](market/system-units/README.md) и state.json этой категории. При первом рабочем сообщении за день по UTC+5 сообщить о необходимости обновления доступных и дать актуальную команду Web Hands на оставшиеся карточки. Сначала учесть поступившие отчёты. Не засчитывать выдачу команды как проверку. В каждом отчёте по ПК и ответе с аналитикой всегда показывать прямо в чате оба накопительных ТОП-10 со ссылками — рыночный по цене и наш для работы (WORK). Даже если позиции не изменились. Подтверждение покупки с доставкой давать отдельно, оно не заменяет WORK. Сохранять каждую партию, обновлять оба рейтинга и историю WORK. Ценовые сигналы сообщать сразу.

Для системных блоков по указанию владельца от 26 и 27 декабря не раскрывать списки «Модель процессора» (`params[160635]`), «Видеокарта» (`params[166689]`) и «Модель материнской платы» (`params[159578]`). Производителей, ОЗУ и сортировку оставлять. Это ограничение касается вариантов в фильтрах. Оно не меняет состав объявлений. В 3.3.10 проводить отдельный выборочный осмотр до сбора. Не включать повторный полный обход в команде по дате.

**Системные блоки с 27.12.2026.** [Порядок сбора и расчёта обновления выдачи](market/README.md#новые-объявления-о-системных-блоках). Одно задание на 200 уникальных ID с перелистыванием, по дате, новые сверху. Россия, до 15 000 ₽. Текущий старт брать из `market/system-units/state.json`. Разовый старт со страницы 3, дальнейшие самостоятельные замеры со страницы 1. В выборке сохранять знакомые ID. В начале отчёта выдачи сообщать, сколько новых из 200 относительно всей базы до записи, процент и число уже известных. При недоборе указывать фактическое количество.

В ответах, таблицах и рейтингах по [3D-принтерам](market/3d-printers/README.md#обозначения-цвета) писать «многоцветная печать» только при подтверждённых отдельных печатающих головках, каждая со своим цветом, без смены прутка в одной головке. При переключении цветов в одной головке писать «подача разного цвета». Проверять, входит ли блок подачи в цену конкретного объявления.

Инструкции ниже относятся к разработке Avito Finder.

---

# Avito Finder — обязательный startup authority

Перед любой работой полностью прочитать:

1. `подбор авито расширение/PATCH_ENGINEERING_RULES.md` — постоянные **20** правил.
2. `подбор авито расширение/ТЕКУЩИЙ_ПРОГРЕСС.md`.
3. `подбор авито расширение/PRE_PATCH_FULL_HISTORY_AUDIT_2026-09-13.md` и `.json`.
4. `подбор авито расширение/PRE_PATCH_FULL_HISTORY_AUDIT_v1.0.40_2026-09-13.md/json` + remote readback.
5. `подбор авито расширение/PRE_PATCH_FULL_HISTORY_AUDIT_v1.0.41_2026-09-13.md/json` + remote readback.
6. `подбор авито расширение/PRE_PATCH_FULL_HISTORY_AUDIT_v1.0.42_2026-09-13.md/json` + remote readback.
7. `подбор авито расширение/PRE_PATCH_FULL_HISTORY_AUDIT_v1.0.43_2026-09-14.md/json` + `PRE_PATCH_FULL_HISTORY_AUDIT_v1.0.43_REMOTE_READBACK_2026-09-14.json`.
8. `подбор авито расширение/PATCH_REPORT_v1.0.43_RU.md`.
9. `подбор авито расширение/releases/v1.0.43/` — exact ZIP/source, `BUILD_v1.0.43.json`, `REMOTE_READBACK.json`, live gate/checkpoint/receipts.

## Rule 20

Для v1.0.43 выполнен `FULL_HISTORY_AUDIT=PASS` **до executable change**. Composite authority наследует без сужения полный исторический охват: 61 архивный вариант, 56 unique pre-1.0 versions, 60 exact historical runtime manifests, 54 unambiguous adjacent runtime diffs и critical state-machine / defect→regression ledger. Перед следующим executable recovery-behavior patch Rule20 снова расширить до текущего HEAD.

## Текущая main authority

**Avito Finder v1.0.43 — IP Recovery Evidence Preservation.**

ZIP:

`подбор авито расширение/releases/v1.0.43/AVITO_FINDER_v1.0.43_IP_RECOVERY_EVIDENCE_PRESERVATION_2026-09-14.zip`

- SHA-256: `593d31edfb136c68a50e4aa45a157c1e3d296f3beb395e0444c5b4de4c4aca3f`;
- bytes: `507760`;
- source files: `156`;
- PR: `#9`;
- main merge commit: `41fb015dc0eac11c4713ff7740c3d92ee396cfff`;
- exact-v1.0.42 RED workflow: `34795377879`;
- final build workflow: `34796154733`;
- targeted terminal-evidence regression: `2/2 PASS`;
- worktree grouped QA: `35/35 PASS`;
- final ZIP fresh-extract grouped QA: `35/35 PASS`;
- final ZIP targeted regression: `2/2 PASS`;
- independent branch remote readback: `PASS`;
- installed v1.0.43 live run: **NOT_RUN / LIVE_UNVERIFIED**.

Status:

`MAIN_AUTHORITY / DIAGNOSTIC_CORRECTIVE_BUILD / OFFLINE_QA_PASS / REMOTE_BYTES_VERIFIED / LIVE_UNVERIFIED`.

## Что доказано live на v1.0.42

Task `af-20260914010021-tyyl`, Mini ITX `8156773014`:

- v1.0.42 Writing Block capture patch = PASS: команда была захвачена и дошла до `AVITO_NAVIGATION`; старый capture livelock не повторился;
- затем `AVITO_IP_BLOCK_RECOVERY_EXHAUSTED` после 4 automatic attempts;
- cards read = 0;
- baseline `150/150` сохранён;
- post-failure DOM несколько раз подтверждён как `AVITO_IP_BLOCK`;
- heading `Доступ ограничен: проблема с IP`;
- concrete CAPTCHA отсутствует;
- публичная карточка не появилась;
- смена IP не заявлена.

## Почему нужен v1.0.43

Exact v1.0.42 recovery уже измерял и сохранял `probe_before/probe_after`, `probe_ip_changed`, `transport_status`, endpoint/create state/reason и provider-rotation state, но terminal report после exhaustion отбрасывал эти данные и возвращал только общий reason + attempt count.

Это делало causal recovery patch невозможным без догадки. Exact-v1.0.42 RED подтвердил evidence-loss до изменения runtime.

v1.0.43 меняет **только terminal failure reporting** в `service_worker.js`:

- `IP probe: before → after` + доказана/не доказана смена IP;
- transport `PROBES_COMPLETE/PARTIAL/UNAVAILABLE` + redacted probe errors;
- endpoint/create state, attempt, reason;
- provider-rotation state/attempt, без превращения ACK в доказательство смены IP.

**Recovery algorithm не изменён.** Byte-identical к v1.0.42: `chatgpt_content.js`, `core.js`, `proxy_manager.js`, `recovery.js`. Capture version остаётся `0.6.19`.

## Development FAIL не скрывать

Первый v1.0.43 build `34795512725` = FAIL только из-за `popup_lifecycle` external process deadline `30.002s`. Отдельный diagnostic `34796013756` доказал: unchanged v1.0.42 baseline popup test PASS за `29.608s`, v1.0.43 PASS за `9.077s`, `popup.js/html` byte-identical. Изменён только test-harness outer deadline `30s -> 45s`; assertions и production popup code не менялись.

Финальный exact build `34796154733` = SUCCESS.

## Сохраняемые границы

- Writing Block — единственная executable assistant-команда; ordinary Markdown/code block = zero commands.
- Настоящая CAPTCHA — manual.
- IP firewall не является CAPTCHA только из-за слова `капчи` в explanatory text.
- Proxy = transport layer only.
- Blind retry/resend запрещён.
- Baseline `150/150` не сбрасывать.
- TOP_REVALIDATE_PRE: Dell `4750223208`, Mini ITX `8156773014`, Lenovo `8375159229`.
- Proxy.Market API key session-scoped.
- **v1.0.43 не является исправлением `AVITO_IP_BLOCK_RECOVERY_EXHAUSTED`.**

## Следующий gate

Установить exact main v1.0.43 **поверх** текущей unpacked extension, не удаляя extension и не очищая storage/baseline. Reload extension, обновить ChatGPT/Avito, подтвердить `Версия: 1.0.43`.

Затем ровно один раз повторить Mini ITX `8156773014`. Если exhaustion повторится, terminal report обязан сам вернуть `IP probe`, transport, endpoint/create и provider rotation. После этого **не делать blind retry**: эти данные становятся causal authority для отдельного следующего recovery-behavior Rule20/RED/patch cycle.
