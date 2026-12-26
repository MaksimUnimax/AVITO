# 3D-принтеры · каталог фильтров Web Hands

[Раздел Авито по всей России](https://www.avito.ru/all/orgtehnika_i_rashodniki/printery/3d_printery-ASgBAgICAkSoAoQKhMQX3qWaAw) · 26 декабря 2026 года · UTC+5

| Этап | Время | Квитанция | Результат |
|---|---|---|---|
| Список полей | 10:54:24.710 | `73e0ab6a-c2b9-4cd0-8299-38dc755b4762` | 17 полей |
| Содержимое | 10:56:23.906 | `dc2dfdc9-8238-4e29-ba39-5151925c778d` | 68 элементов, включая 31 марку и 5 вариантов сортировки |

Оба отчёта полные. Исключений, обрезанных списков и отключённых полей нет. В этих отчётах нет объявлений. Они описывают форму на момент осмотра.

## Как выбирать производителя и цену

В режиме `AVITO_UI` в разделе «Фильтры» для производителя указывать полный `data-marker` флажка из таблицы и значение `да`. Поле «Введите название» служит для поиска внутри списка. Ввод текста в него сам по себе не подтверждает выбор марки.

Для верхней цены использовать `price-to/input`, для нижней — `price-from/input`. Значения задаются в рублях целыми числами. При отсутствии нижней границы оставить её пустой. В этом снимке обе цены и поисковая строка пустые, выбраны любое состояние, все продавцы и сортировка по умолчанию.

В отчёте выдачи сверять `filters` с заданием. Для выбранной марки ожидается `true`, для верхней цены — строка с суммой. Статус доставки и комплектность конкретного принтера проверять по карточке.

## Производители

Все 31 пункта имеют тип `checkbox`. На момент осмотра ни один производитель не выбран. Порядок соответствует отчёту.

| Производитель | Фактический data-marker |
|---|---|
| Anycubic | `params[197063]/multiselect-button-checkbox(22627176)/22627176` |
| Bambu Lab | `params[197063]/multiselect-button-checkbox(22627178)/22627178` |
| Creality | `params[197063]/multiselect-button-checkbox(22627180)/22627180` |
| Elegoo | `params[197063]/multiselect-button-checkbox(22627184)/22627184` |
| FlashForge | `params[197063]/multiselect-button-checkbox(22627185)/22627185` |
| QIDI | `params[197063]/multiselect-button-checkbox(22627193)/22627193` |
| Anet | `params[197063]/multiselect-button-checkbox(22627175)/22627175` |
| BCN3D | `params[197063]/multiselect-button-checkbox(22627177)/22627177` |
| Bresser | `params[197063]/multiselect-button-checkbox(22627179)/22627179` |
| CreateBot | `params[197063]/multiselect-button-checkbox(22627181)/22627181` |
| Dobot | `params[197063]/multiselect-button-checkbox(22627182)/22627182` |
| EasyThreed | `params[197063]/multiselect-button-checkbox(22627183)/22627183` |
| Flsun | `params[197063]/multiselect-button-checkbox(22627186)/22627186` |
| Flying Bear | `params[197063]/multiselect-button-checkbox(22627187)/22627187` |
| Formlabs | `params[197063]/multiselect-button-checkbox(22627188)/22627188` |
| Geeetech | `params[197063]/multiselect-button-checkbox(22627189)/22627189` |
| Kingroon | `params[197063]/multiselect-button-checkbox(22627190)/22627190` |
| PICASO 3D | `params[197063]/multiselect-button-checkbox(22627191)/22627191` |
| Phrozen | `params[197063]/multiselect-button-checkbox(22627192)/22627192` |
| Raise3d | `params[197063]/multiselect-button-checkbox(22627194)/22627194` |
| SIBOOR | `params[197063]/multiselect-button-checkbox(22627195)/22627195` |
| Snapmaker | `params[197063]/multiselect-button-checkbox(22627196)/22627196` |
| Sovol | `params[197063]/multiselect-button-checkbox(22627197)/22627197` |
| Two Trees | `params[197063]/multiselect-button-checkbox(22627198)/22627198` |
| UltiMaker | `params[197063]/multiselect-button-checkbox(22627199)/22627199` |
| UniFormation | `params[197063]/multiselect-button-checkbox(22627200)/22627200` |
| Wanhao | `params[197063]/multiselect-button-checkbox(22627201)/22627201` |
| ZAV | `params[197063]/multiselect-button-checkbox(22627202)/22627202` |
| ZONESTAR | `params[197063]/multiselect-button-checkbox(22627203)/22627203` |
| Zortrax | `params[197063]/multiselect-button-checkbox(22627204)/22627204` |
| Рисоваки | `params[197063]/multiselect-button-checkbox(22627206)/22627206` |

## Сортировка

| Вариант | Фактический data-marker | Состояние |
|---|---|---|
| По умолчанию | `sort/custom-option(101)` | выбрано |
| Дешевле | `sort/custom-option(1)` | не выбрано |
| Дороже | `sort/custom-option(2)` | не выбрано |
| По дате | `sort/custom-option(104)` | не выбрано |
| По размеру скидки | `sort/custom-option(172297_desc)` | не выбрано |

## Остальные элементы формы

Прочерк в столбце маркера означает, что Web Hands не получил идентификатор элемента. Подписи и заголовки нужны для чтения формы.

| Раздел | Подпись | Фактический data-marker | Тип | Значение |
|---|---|---|---|---|
| Поиск | Поиск по объявлениям | `search-form/suggest/input` | text | пусто |
| Сортировка | Сортировка | `sort/title` | button | раскрыто |
| Производитель | Производитель | — | LABEL | — |
| Производитель | Введите название | `params[197063]/multiselect-outline-input/input` | text | пусто |
| Состояние | Состояние | — | LABEL | — |
| Состояние | Любое Новое Б/у | `params[110393]` | group | — |
| Состояние | Любое | `params[110393]/option(all)` | radio | выбрано |
| Состояние | Новое | `params[110393]/option(431237)` | radio | не выбрано |
| Состояние | Б/у | `params[110393]/option(431238)` | radio | не выбрано |
| Акции | Акции | — | LABEL | — |
| Акции | Распродажа | `params[192369]/checkbox/1` | checkbox | не выбрано |
| Цена, ₽ | Цена, ₽ | — | LABEL | — |
| Цена, ₽ | От | `price-from/input` | text | пусто |
| Цена, ₽ | до | `price-to/input` | text | пусто |
| Продавцы | Продавцы | — | LABEL | — |
| Продавцы | Все | `user/option(0)` | radio | выбрано |
| Продавцы | Частные | `user/option(1)` | radio | не выбрано |
| Продавцы | Компании | `user/option(2)` | radio | не выбрано |
| Продавцы | 4 звезды и выше | `params[115385]/checkbox/1212562` | checkbox | не выбрано |
| Способы связи | Способы связи | — | LABEL | — |
| Способы связи | Все | `params[174533]/option(all)` | radio | выбрано |
| Способы связи | Звонки | `params[174533]/option(3295067)` | radio | не выбрано |
| Дополнительно | Дополнительно | — | LABEL | — |
| Дополнительно | С Авито Доставкой | `d/checkbox/1` | checkbox | не выбрано |
| Дополнительно | С Авито Самовывозом | `params[186205]/checkbox/1` | checkbox | не выбрано |
| Дополнительно | Есть возврат | `params[149578]/checkbox/1` | checkbox | не выбрано |
| Дополнительно | Уценка | `params[197010]/checkbox/1` | checkbox | не выбрано |
| Слова в описании | Слова в описании | — | LABEL | — |
| Слова в описании | Что-то важное для вас | `params[149569]/input` | text | пусто |
| Условия продажи | Условия продажи | — | LABEL | — |
| Условия продажи | Можно оптом | `params[198219]/checkbox/1` | checkbox | не выбрано |
| Кнопка списка | Свернуть | — | button | — |

## Ключи первого отчёта

Ключи `LIST_FILTERS` позволяют исключать поля при повторном осмотре через `INSPECT_FILTERS`. Для заполнения формы использовать конкретные маркеры элементов выше.

| Поле | Ключ | Тип |
|---|---|---|
| Поиск по объявлениям | `search-form/suggest/input` | text |
| Сортировка | `sort` | sort |
| Производитель | `params[197063]` | multiselect |
| Состояние | `params[110393]` | radio |
| Распродажа | `params[192369]` | checkbox |
| Цена, ₽ | `price` | range |
| Продавцы | `field:Все` | radio |
| Частные | `field:Частные` | radio |
| Компании | `field:Компании` | radio |
| 4 звезды и выше | `params[115385]` | checkbox |
| Способы связи | `params[174533]` | radio |
| С Авито Доставкой | `d` | checkbox |
| С Авито Самовывозом | `params[186205]` | checkbox |
| Есть возврат | `params[149578]` | checkbox |
| Уценка | `params[197010]` | checkbox |
| Слова в описании | `params[149569]` | text |
| Можно оптом | `params[198219]` | checkbox |
