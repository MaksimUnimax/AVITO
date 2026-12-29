"""Пересчёт по сохранённым отчётам. Без доступа к сайтам или аккаунтам."""
import argparse
import json
import re
from datetime import datetime, date
from pathlib import Path
from statistics import median
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo


def command(registry, ids):
    links = []
    for key in dict.fromkeys(ids):
        url = registry[key]['url']
        parsed = urlsplit(url)
        if (parsed.scheme != 'https' or parsed.netloc not in ('www.avito.ru', 'avito.ru')
                or not key.isdecimal() or not parsed.path.rstrip('/').endswith('_'+key)
                or any(c.isspace() for c in url)):
            raise ValueError(f'Проверить ссылку для {key}')
        links.append(url)
    return '\n'.join(['WEB_HANDS_V3', 'Режим: AVITO_UI', 'Очередь:', *links,
                       'END_WEB_HANDS']) if links else ''


def evaluate(s, registry, day):
    zone = ZoneInfo(s['timezone'])
    today = date.fromisoformat(day)
    def local(value):
        stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if stamp.tzinfo is None:
            raise ValueError('Время без часового пояса')
        return stamp.astimezone(zone)

    def within(price):
        return (isinstance(price, (float, int)) and 0 < price <= s['max_price']
                and price >= s.get('min_price', 0))

    details, latest, observations = {}, {}, {}
    for key, listing in registry.items():
        rows = [r for r in listing['observations'] if r.get('timestamp')
                and local(r['timestamp']).date() <= today]
        observations[key] = sorted(rows, key=lambda x: local(x['timestamp']))
        for obs in observations[key]:
            if obs['stage'] == 'detail':
                details[key, obs['receipt']] = obs
                latest[key] = obs
    lows, current = {}, {}
    for item in s['archive'] + s['offers']:
        key = item['id']
        if 'receipt' in item and not item.get('at'):
            raise ValueError(f'Нет даты у записи {key}')
        if item.get('at'):
            if local(item['at']).date() > today:
                continue
            obs = details[key, item['receipt']]
            if (obs['timestamp'], obs['rubles']) != (item['at'], item['price']):
                raise ValueError(f'Цена или дата не соответствует отчёту {key}')
            if (obs is latest[key] and obs.get('status') == 'Прочитано'
                    and all(x.get('rubles') == item['price'] for x in observations[key]
                            if local(x['timestamp']) > local(item['at']))):
                current[key] = item
        if within(item['price']) and (key not in lows or item['price'] < lows[key]['price']):
            lows[key] = item
    done, checks = set(), {}
    for result in s['checks']:
        key = result['id']
        obs = latest.get(key)
        if (obs and result['receipt'] == obs['receipt']
                and local(obs['timestamp']).date() == today
                and obs is observations[key][-1]):
            if not result.get('resolved', True):
                done.discard(key)
                checks.pop(key, None)
                continue
            done.add(key)
            checks[key] = result
    units = s.get('category') == 'Системные блоки'
    candidates = s.get('work_candidates', s.get('work', [])) if units else s.get('work', [])
    buy = []
    for key, check in checks.items():
        candidate = current.get(key)
        label = ' '.join((check.get('evidence') or '').split())
        equivalent = (check.get('direct_equivalent') is True and label and
                      (not units or label in ('Заказать с доставкой', 'Оформить заказ с доставкой')))
        if not (candidate and within(candidate['price'])
                and (label == 'Купить с доставкой' or equivalent)
                and all(check.get(f) is True for f in ('active', 'verified', 'direct'))):
            continue
        peers = {}
        if candidate.get('seller') and candidate.get('group'):
            for other in current.values():
                seller = other.get('seller')
                if (other.get('group') != candidate['group'] or not seller
                        or seller == candidate['seller'] or other['price'] <= 0
                        or (today-local(other['at']).date()).days >= s['comparable_days']):
                    continue
                peers[seller] = min(other['price'], peers.get(seller, other['price']))
        reference = median(peers.values()) if len(peers) >= s['min_other_sellers'] else None
        costs = check.get('costs')
        gap = reference - candidate['price'] if reference is not None else None
        net = gap-costs if gap is not None and costs is not None and costs >= 0 else None
        buy.append(dict(candidate, n=len(peers), reference=reference, gap=gap, net_gap=net))
    def rank(row):
        net = row['net_gap']
        return (0 if net is not None and net > 0 else 1 if net is None else 2,
                -(net or row['gap'] or 0), row['price'], row['id'])
    queue = list(dict.fromkeys(s['ids']))
    batch = s.get('current_queue') or {}
    if s.get('min_price'):
        # A completed batch documents its own day. Keep it intact in the journal.
        if (batch.get('status') == 'completed' and s.get('last_full_check')
                and s['last_full_check'] < day and batch.get('ids') == s['ids']):
            leaders = [o['id'] for o in candidates]
            direct = [c['id'] for c in s['checks'] if c.get('active') and c.get('verified')
                      and c.get('direct') and c.get('resolved', True)
                      and c['id'] in latest and c.get('receipt') == latest[c['id']]['receipt']
                      and local(latest[c['id']]['timestamp']).date().isoformat() == s['last_full_check']]
            queue = list(dict.fromkeys(direct + leaders))

        def needs_read(key):
            # Keep today's resolved rows in the denominator, even after a price change.
            if key in done:
                return True
            for row in reversed(observations.get(key, [])):
                if row.get('status') in ('Недоступно', 'Снято', 'Продано', 'В архиве'):
                    return False
                if row.get('stage') == 'detail' and row.get('status') != 'Прочитано':
                    continue
                return within(row.get('rubles'))
            return False
        queue = [k for k in queue if needs_read(k)]
    pending = [i for i in queue if i not in done]
    # Порядок задаётся после сравнения конфигураций. Цены берём из проверенных карточек.
    # Both live rankings use the entire orderable set before any sorting or cutoff.
    # Historical minima are kept separately for analysis only.
    orderable = {row['id']: row for row in buy}
    market = buy if units else lows.values()
    work = {}
    for pc in candidates:
        key = pc['id']
        obs = latest.get(key)
        if units:
            offer = orderable.get(key)
            if (not offer or offer['receipt'] != pc['receipt']
                    or any(pc.get(k) != offer.get(k) for k in ('name', 'ram', 'disk'))):
                continue
        if (not obs or obs['receipt'] != pc['receipt'] or obs.get('status') != 'Прочитано'
                or not within(obs.get('rubles')) or obs['rubles'] < s['work_min_price']
                or any(x.get('rubles') != obs['rubles'] for x in observations[key]
                       if local(x['timestamp']) > local(obs['timestamp']))):
            continue
        work.setdefault(key, dict(pc, price=obs['rubles'], at=obs['timestamp']))
    def by_price(rows):
        return sorted(rows, key=lambda o: (o['price'], o['id']))[:s['limit']]
    return dict(history=by_price(lows.values()), market=by_price(market),
                work=list(work.values())[:s['limit']],
                buy=sorted(buy, key=rank)[:s['limit']], pending=pending, queue=queue,
                prompt=bool(pending and s.get('last_prompt') != day))

def rub(value):
    return 'н/д' if value is None else f'{value:,.0f} ₽'.replace(',', ' ')


def check_sort_menu(form, receipt, exclude=()):
    """Match the inspected menu to the set of options supported by Web Hands 3.3.10."""
    catalog = receipt.get('catalog', {})
    fields = [f for f in catalog.get('fields', []) if f.get('kind') == 'sort']
    controls = [c for group in receipt.get('controls', []) for c in group.get('items', [])]
    titles = [c for c in controls if c.get('marker') == 'sort/title']
    choices = [c for c in controls if c.get('group') == 'Сортировка' and c not in titles]
    expected = dict(zip(('sort/custom-option(' + k + ')' for k in ('101', '1', '2', '104', '172297_desc')),
                        ('По умолчанию', 'Дешевле', 'Дороже', 'По дате', 'По размеру скидки')))
    # A missing optional list does not invalidate a fully read menu.
    partial = (catalog.get('scope') == 'all' and catalog.get('excluded') == []
               and catalog.get('complete') is False and receipt.get('complete') is False
               and isinstance(catalog.get('issues'), list) and bool(catalog['issues'])
               and all(isinstance(issue, dict) and issue.get('key') and issue.get('reason')
                       and issue['key'] not in ('sort', 'sort/title', 'limit')
                       for issue in catalog['issues']))
    if exclude:
        # A targeted snapshot can see both a marked label and its nested input.
        # Only fold a second, complete set that agrees in every non-marker field.
        echoes = [row for row in choices if row.get('marker') == '']
        if echoes:
            marked = [row for row in choices if row.get('marker')]
            if (len(echoes) != len(expected) or len(marked) != len(expected)
                    or any(type(row.get('checked')) is not bool or row.get('disabled') is not False
                           for row in echoes)
                    or any(echoes.count(dict(row, marker='')) != 1 for row in marked)):
                raise ValueError('Не совпадают подписи или отметки вложенных флажков сортировки')
            choices = marked
        # 3.3.10 reports optional omissions in individual fields in targeted mode.
        skipped = [row.get('key') for row in catalog.get('excluded', [])]
        rows = controls + catalog.get('fields', [])
        if (catalog.get('scope') != 'targeted' or len(skipped) != len(exclude)
                or set(skipped) != set(exclude)
                or any(row.get('marker', '').split('/')[0] in exclude
                       or row.get('key') in exclude or row.get('catalogKey') in exclude for row in rows)):
            raise ValueError('Квитанция не соответствует указанным исключениям')
        missing = [row for row in catalog.get('fields', []) if row.get('complete') is not True]
        partial = (catalog.get('complete') is False and receipt.get('complete') is False
                   and bool(missing) and all(row.get('marker') and row.get('reason')
                       and row['marker'] not in ('sort', 'sort/title') for row in missing))
    # Opening another control may close an already inspected sort menu.
    # Require the full index and five independent option records in that case.
    walked = (catalog.get('scope') == 'all' and catalog.get('excluded') == []
              and [x.get('marker') for x in catalog.get('index', []) if x.get('kind') == 'sort'] == ['sort/title']
              and not any(i.get('key') in ('sort', 'sort/title') for i in catalog.get('issues', []))
              and all(c.get('catalogKey') == 'sort' for c in titles + choices))
    if (form.get('status') != 'inspected' or form.get('key') != 'sort'
            or form.get('expected_label') != 'По дате' or form.get('marker') != 'sort/custom-option(104)'
            or form.get('complete') is not True or form.get('optionCount') != len(expected)
            or not form.get('receipt') or form.get('receipt') != receipt.get('receipt')
            or receipt.get('category') != 'Системные блоки' or receipt.get('items') != []
            or (not partial and (receipt.get('complete') is not True or catalog.get('complete') is not True))
            or catalog.get('stage') != 'contents' or catalog.get('truncated') is not False
            or len(fields) != 1 or fields[0].get('marker') != 'sort/title'
            or fields[0].get('complete') is not True or fields[0].get('optionCount') != len(expected)
            or len(titles) != 1 or (titles[0].get('expanded') is not True and not walked)
            or titles[0].get('disabled') is not False or titles[0].get('type') != 'button'
            or len(choices) != len(expected) or {c.get('marker'): c.get('label') for c in choices} != expected
            or any(c.get('type') != 'checkbox' or c.get('disabled') is not False
                   or type(c.get('checked')) is not bool for c in choices)
            or sum(c['checked'] for c in choices) != 1):
        raise ValueError('Нужен полный осмотр сортировки с одной однозначной отметкой')
    return form['marker']


def scan_command(s):
    task = s.get('next_scan') or {}
    cfg = s.get('monitoring') or {}
    # These legacy commands cannot verify a price floor together with newest first.
    # Never silently replace a bounded search with an upper bound only.
    if (task.get('status') == 'awaiting_verified_price_range_and_sort'
            or s.get('min_price') or cfg.get('price_from') or task.get('price_from')):
        return ''
    if task.get('status') == 'blocked_sort_title':
        return ''
    # Either part of the new configuration identifies a guarded job. A
    # missing companion must not route this job to a legacy command.
    if (task.get('issued_for_version') == '3.3.11'
            or task.get('status') == 'inline_inspection'
            or cfg.get('preflight') == 'inline_inspection'):
        if (not cfg or task.get('status') != 'inline_inspection'
                or task.get('issued_for_version') != '3.3.11'):
            raise ValueError('Утрачена конфигурация выборочного сбора по дате')
    if not s.get('monitoring'):
        return (f"WEB_HANDS_V3\nКатегория: {s['category']}\nЦена до: {s['max_price']}\n"
                f"Количество: {s['scan_count']}\nСо страницы: 1\nEND_WEB_HANDS")
    # The priced reader removes known IDs before reaching the limit.
    # The date command verifies the current filtered tab without rebuilding the query.
    # Use the owner's selection for this category, never exclusions from an old receipt.
    exclude = s['monitoring'].get('inspection_exclude', [])
    if (not isinstance(exclude, list)
            or any(not isinstance(key, str) or not re.fullmatch(r'params\[[0-9]+\]', key) for key in exclude)
            or len(exclude) != len(set(exclude))):
        raise ValueError('Проверить ключи исключений по перечню фильтров')
    inspection = task.get('inspection', {})
    if inspection.get('scope') == 'targeted' and (not exclude or inspection.get('exclude') != exclude):
        raise ValueError('Исключения текущего задания расходятся с настройками мониторинга')
    if task.get('status') == 'inline_inspection':
        # Only a fresh same-document receipt can authorize a click.
        cfg = s['monitoring']
        if (task.get('issued_for_version') != '3.3.11' or task.get('mode') != 'AVITO_UI'
                or cfg.get('source') != 'AVITO_UI' or cfg.get('sort') != 'newest_first'
                or cfg.get('keep_known') is not True or task.get('history_exclusion') is not False
                or task.get('region') != 'Вся Россия' or task.get('category') != s['category']
                or s['category'] != 'Системные блоки' or s['max_price'] != 15000
                or task.get('price_to') != s['max_price'] or task.get('paginate') is not True
                or s['scan_count'] != 200 or task.get('target') != s['scan_count']
                or type(task.get('start')) is not int or task['start'] not in (1, 3)
                or any(task.get(k) is not None for k in ('price_from', 'ram', 'query', 'brand'))
                or inspection.get('scope') != 'targeted' or inspection.get('before_selection') is not True
                or inspection.get('receipt') is not None or task.get('sort_verified') is not False
                or exclude != ['params[160635]', 'params[166689]', 'params[159578]']):
            raise ValueError('Проверить версию, параметры замера, сортировку и исключения перед выдачей')
        return '\n'.join([
            'WEB_HANDS_V3', 'Режим: AVITO_UI', f"Категория: {s['category']}",
            'Сортировка: По дате', 'Маркер сортировки: sort/custom-option(104)',
            'Проверить меню: да', 'Исключить: ' + '; '.join(exclude),
            f"Цена до: {s['max_price']}", f"Количество: {s['scan_count']}",
            f"Со страницы: {task['start']}", 'Листать страницы: да', 'END_WEB_HANDS'])
    if task.get('status') == 'awaiting_sort_form' or (exclude and task.get('status') != 'issued'):
        return '\n'.join(['WEB_HANDS_V3', 'Режим: INSPECT_FILTERS', f"Категория: {s['category']}",
                          *(['Исключить: ' + '; '.join(exclude)] if exclude else []),
                          'END_WEB_HANDS'])
    start = s['monitoring']['default_start']
    if task.get('status') == 'issued':
        start = task.get('start', start)
    if s['monitoring'].get('source') == 'AVITO_UI':
        if s['monitoring'].get('sort') != 'newest_first':
            raise ValueError('Неизвестный порядок сортировки')
        form = task.get('sort_form', {})
        filename = form.get('file', '')
        if s['category'] != 'Системные блоки' or not re.fullmatch(r'sort-[a-f0-9]{8}\.json', filename):
            raise ValueError('Требуется квитанция открытого меню системных блоков')
        path = Path(__file__).parent / 'system-units' / filename
        if exclude and inspection.get('receipt') != form.get('receipt'):
            raise ValueError('Нужна квитанция выборочного осмотра для текущего задания')
        marker = check_sort_menu(form, json.loads(path.read_text(encoding='utf-8')), exclude)
        # Legacy 3.3.10 AVITO_UI cannot take exclusions. Its optional full scan would reopen every skipped list.
        return '\n'.join([
            'WEB_HANDS_V3', 'Режим: AVITO_UI', f"Категория: {s['category']}",
            'Сортировка: По дате', f'Маркер сортировки: {marker}',
            *([] if exclude else ['Проверить меню: да']),
            f"Цена до: {s['max_price']}", f"Количество: {s['scan_count']}",
            f"Со страницы: {start}", 'Листать страницы: да', 'END_WEB_HANDS'])
    return (f"WEB_HANDS_V3\nРежим: COLLECT_RESULTS\nКатегория: {s['category']}\n"
            f"Количество: {s['scan_count']}\nСо страницы: {start}\n"
            "Листать страницы: да\nEND_WEB_HANDS")


def listing_id(url):
    """Public Web Hands links end in the lot number, even after numeric title tokens."""
    parsed = urlsplit(url)
    slug = parsed.path.rstrip('/').rsplit('/', 1)[-1]
    _, separator, key = slug.rpartition('_')
    if (parsed.scheme != 'https' or parsed.netloc not in ('www.avito.ru', 'avito.ru')
            or not separator or not key.isascii() or not key.isdecimal() or not 6 <= len(key) <= 14):
        raise ValueError('Проверить конечный ID объявления Авито')
    return key


def sample_lines(s, reports, day):
    """Rebuild the pre-receipt ID set in append order, including older detail reports."""
    policy = s.get('monitoring')
    if not policy:
        return []
    zone = ZoneInfo(s['timezone'])
    cutoff = date.fromisoformat(day)
    seen, receipts = set(), set()
    started, previous, lines = False, None, []
    for row in reports:
        key = row['receipt']
        if key in receipts:
            continue
        receipts.add(key)
        if 'items' in row:
            ids = {listing_id(x['url']) for x in row['items']}
        else:
            ids = {str(k) for k in row['order_ids']}
        total, new = len(ids), len(ids - seen)
        seen.update(ids)
        if not started:
            started = key == policy['since_receipt']
            continue
        if row.get('stage') != 'filtered':
            continue
        stamp = datetime.fromisoformat(row['when'].replace('Z', '+00:00')).astimezone(zone)
        if stamp.date() > cutoff:
            continue
        start = row.get('firstPage')
        label = f"**Обновление выдачи {stamp:%d.%m %H:%M} UTC+5** · со страницы {start or 'н/д'}."
        share = 100 * new / total if total else None
        if total:
            pct = f"{share:.1f}".replace('.', ',')
            counts = f"Новых для базы {new} из {total} ({pct}%). Уже встречались {total-new}."
        else:
            counts = "Нет ID для расчёта доли."
        lines = [label, counts]
        same_range = (not s.get('min_price') or
                      (row.get('price_from') == s['min_price'] and row.get('price_to') == s['max_price']))
        valid = (same_range and row.get('category') == s['category'] and row.get('requested') == s['scan_count']
                 and row.get('sort_verified') is True and row.get('scope_verified') is True
                 and row.get('historySkipped') == 0 and not row.get('retained')
                 and not row.get('previousReceipt') and not row.get('minimum'))
        if not valid:
            if not same_range:
                lines.append("Сбор вне серии. Границы цены отличаются или не подтверждены.")
            else:
                lines.append("Сбор вне серии. Проверить порядок, условия и исключение известных ID.")
        elif not row.get('complete') or total != s['scan_count']:
            lines.append("Неполная или нестандартная партия. Для динамики не используется.")
        elif start != policy['default_start']:
            lines.append("Отдельный замер. Первые страницы пропущены.")
        else:
            if previous is not None:
                delta = f"{share-previous:+.1f}".replace('.', ',')
                lines.append(f"Изменение к прошлому сопоставимому сбору {delta} п. п.")
            previous = share
    return [' '.join(lines), ''] if lines else []


def report(s, data, result, day):
    db = data['listings']
    def link(key, label):
        return f"[{label}]({db[key]['url']})" if key in db else label + ' · ' + key
    def model(row):
        return link(row['id'], row['name']) + f" · {row['ram']} ГБ · {row['disk']}"
    n = len(result['queue'])
    remain = len(result['pending'])
    end = s.get('last_full_check') or 'ещё не было'
    entries = len({v['id'] for v in s['offers']})
    floor = f"от {rub(s['min_price'])} " if s.get('min_price') else ''
    if s['category'] == 'Системные блоки':
        statuses = [{o.get('status') for o in row['observations'] if o['stage'] == 'detail'}
                    for row in db.values()]
        read = sum('Прочитано' in seen for seen in statuses)
        unavailable = sum(seen == {'Недоступно'} for seen in statuses)
        details = f"хотя бы раз прочитано карточек — {read}. "
        if unavailable:
            details += f"Только статус недоступности без чтения карточки — {unavailable}. "
    else:
        count = sum(any(o['stage'] == 'detail' for o in row['observations']) for row in db.values())
        details = f"с подробными карточками — {count}. "
    lines = [f"# {s['category']} {floor}до {rub(s['max_price'])} · {day}",
             '', f"Срез на указанную дату, {s['timezone']}. "
             f"Уникальных объявлений в реестре — {len(db)}, "
             f"{details}"
             f"Для сравнения вручную отобрано конфигураций — {entries}.",
             '', *sample_lines(s, data.get('reports', []), day), s.get('notes',''), '',
             f"Проверено за день по очереди **{n-remain} из {n}**. Последний полный обход — {end}.",
             '', ('[Проверить оставшиеся карточки](check.txt) · ' if remain else '') +
             ('Сбор приостановлен · ' if s.get('min_price') or s.get('next_scan', {}).get('status') in
              ('blocked_sort_title', 'awaiting_verified_price_range_and_sort')
              else '[Текущее задание](scan.txt) · ') + '[Правила расчёта](../README.md) · [Журнал](state.json)',
             '', '## Покупка с доставкой', '']
    if result['buy']:
        lines += ['| № | Системник | Цена | Продавцов для сравнения | Медиана | Разница после затрат |',
                  '|---:|---|---:|---:|---:|---:|']
        for i, row in enumerate(result['buy'], 1):
            lines.append(f"| {i} | {model(row)} | {rub(row['price'])} | {row['n']} | "
                         f"{rub(row['reference'])} | {rub(row['net_gap'])} |")
        lines += ['', 'Разница рассчитана по ценам объявлений. Фактическая цена перепродажи неизвестна.']
    else:
        lines.append('**0 подтверждено.** Нет свежей карточки, где одновременно подтверждены '
                     'цена, исправная комплектация и прямая покупка с доставкой. Остальные лоты требуют проверки.')
    lines += ['', '## Сигналы за день', '']
    signals = [v for v in s['announced'] if v['day'] == day]
    if not signals:
        lines.append('Новых сигналов нет.')
    for alert in signals:
        base = alert['reference_price']
        gap = base - alert['price']
        ref = link(alert['reference_id'],rub(base)) if alert.get('reference_id') else rub(base)
        count = alert.get('n', 1)
        lines.append(f"- {link(alert['id'], alert['name'])} за **{rub(alert['price'])}**. "
                     f"Ориентир {ref} · аналогов {count}. Разница {rub(gap)} "
                     f"({format(gap/base, '.1%').replace('.', ',')}). {alert['note']}")
    units = s['category'] == 'Системные блоки'
    lines += ['', 'По одному или двум аналогам вывод предварительный. Разница в цене не равна прибыли.',
              '', f"## ТОП-{s['limit']} рынка по цене", '']
    if units:
        lines += ['Только доступные к заказу сегодня ПК с прямой доставкой, по текущей цене.', '']
    else:
        lines += ['Минимальные цены предложений за базовый комплект по каждому ID. '
                  'Учитываются и снятые лоты. Порядок по цене, без оценки быстродействия. '
                  'Дата относится к наблюдению цены, наличие сейчас не подтверждает.', '']
    if result['market']:
        lines += ['| № | Системник | Цена | Дата | Оговорка |', '|---:|---|---:|---|---|']
    elif units:
        lines.append('**0 позиций.** Возможность заказать с доставкой не подтверждена.')
    for i, item in enumerate(result['market'], 1):
        when = (datetime.fromisoformat(item['at'].replace('Z','+00:00')).astimezone(
                ZoneInfo(s['timezone'])).date() if item.get('at') else item.get('price_recorded_on') or 'н/д')
        lines.append(f"| {i} | {model(item)} | {rub(item['price'])} | {when} | "
                     f"{item.get('comment','Архив')} |")
    if 'work' in s or 'work_candidates' in s:
        lines += ['', f"## ТОП-{s['limit']} для работы", '',
                  'Только доступные к заказу сегодня ПК с прямой доставкой, по пригодности для работы.'
                  if units else 'Сначала оцениваем процессор, затем память, накопители и платформу с учётом цены.', '']
        if s.get('work_notes'):
            lines += [s['work_notes'], '']
        if result['work']:
            lines += ['| № | Системник | Цена в карточке | Дата | Что проверить |',
                      '|---:|---|---:|---|---|']
            for i, pc in enumerate(result['work'], 1):
                when = datetime.fromisoformat(pc['at'].replace('Z','+00:00')).astimezone(
                    ZoneInfo(s['timezone'])).date()
                lines.append(f"| {i} | {model(pc)} | {rub(pc['price'])} | {when} | {pc['comment']} |")
        else:
            lines.append('**0 позиций.** Проверенных конфигураций для заказа пока нет.' if units else
                         'Подходящих проверенных конфигураций пока нет.')
    if s['archive'] and not units:
        lines += ['', '### Снятые ориентиры', '']
        for a in s['archive']:
            lines.append(f"- {model(a)} за {rub(a['price'])}. Недоступен при проверке {a['unavailable_on']}.")
    return '\n'.join(lines)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('category', nargs='?', default='system-units')
    parser.add_argument('--day')
    parser.add_argument('--registry', type=Path)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    folder = root / args.category
    s = json.loads((folder/'state.json').read_text(encoding='utf-8'))
    day = args.day or datetime.now(ZoneInfo(s['timezone'])).date().isoformat()
    data = json.loads((args.registry or root/s['registry']).read_text(encoding='utf-8'))
    result = evaluate(s, data['listings'], day)
    queue = command(data['listings'], result['pending'][:30])
    scan = scan_command(s)
    dashboard = report(s, data, result, day)
    if args.write:
        for name, body in [('README.md', dashboard), ('check.txt', queue), ('scan.txt', scan)]:
            (folder/name).write_text(body, encoding='utf-8')
    else:
        print(dashboard)
    if result['prompt']:
        print('Нужно обновить доступность. Команда на оставшиеся карточки.')
        print(queue)


if __name__ == '__main__':
    main()
