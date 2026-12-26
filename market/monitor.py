"""Пересчёт по сохранённым отчётам. Без доступа к сайтам или аккаунтам."""
import argparse
import json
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
        return isinstance(price, (float, int)) and 0 < price <= s['max_price']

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
    buy = []
    for key, check in checks.items():
        candidate = current.get(key)
        if not (candidate and within(candidate['price']) and check.get('evidence')
                and (check['evidence'] == 'Купить с доставкой' or check.get('direct_equivalent') is True)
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
    pending = [i for i in dict.fromkeys(s['ids']) if i not in done]
    # Порядок задаётся после сравнения конфигураций. Цены берём из проверенных карточек.
    work = {}
    for pc in s.get('work', []):
        key = pc['id']
        obs = latest.get(key)
        if (not obs or obs['receipt'] != pc['receipt'] or obs.get('status') != 'Прочитано'
                or not within(obs.get('rubles')) or obs['rubles'] < s['work_min_price']
                or any(x.get('rubles') != obs['rubles'] for x in observations[key]
                       if local(x['timestamp']) > local(obs['timestamp']))):
            continue
        work.setdefault(key, dict(pc, price=obs['rubles'], at=obs['timestamp']))
    return dict(history=sorted(lows.values(), key=lambda o: (o['price'], o['id']))[:s['limit']],
                work=list(work.values())[:s['limit']],
                buy=sorted(buy, key=rank)[:s['limit']], pending=pending,
                prompt=bool(pending and s.get('last_prompt') != day))

def rub(value):
    return 'н/д' if value is None else f'{value:,.0f} ₽'.replace(',', ' ')


def report(s, data, result, day):
    db = data['listings']
    def link(key, label):
        return f"[{label}]({db[key]['url']})" if key in db else label + ' · ' + key
    def model(row):
        return link(row['id'], row['name']) + f" · {row['ram']} ГБ · {row['disk']}"
    n = len(set(s['ids']))
    remain = len(result['pending'])
    end = s.get('last_full_check') or 'ещё не было'
    entries = len({v['id'] for v in s['offers']})
    lines = [f"# {s['category']} до {rub(s['max_price'])} · {day}",
             '', f"Срез на указанную дату, {s['timezone']}. "
             f"Уникальных объявлений в реестре — {len(db)}, "
             f"с подробными карточками — {sum(any(o['stage']=='detail' for o in r['observations']) for r in db.values())}. "
             f"Для сравнения вручную отобрано конфигураций — {entries}.",
             '', s.get('notes',''), '',
             f"Проверено за день по очереди **{n-remain} из {n}**. Последний полный обход — {end}.",
             '', ('[Проверить оставшиеся карточки](check.txt) · ' if remain else '') +
             '[Новые предложения](scan.txt) · [Правила расчёта](../README.md) · [Журнал](state.json)',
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
    lines += ['', 'По одному или двум аналогам вывод предварительный. Разница в цене не равна прибыли.',
              '', f"## ТОП-{s['limit']} рынка по цене", '',
              'Минимальные цены предложений за базовый комплект по каждому ID. '
              'Учитываются и снятые лоты. Порядок по цене, без оценки быстродействия. '
              'Дата относится к наблюдению цены, наличие сейчас не подтверждает.', '',
              '| № | Системник | Цена | Дата | Оговорка |', '|---:|---|---:|---|---|']
    for i, item in enumerate(result['history'], 1):
        when = (datetime.fromisoformat(item['at'].replace('Z','+00:00')).astimezone(
                ZoneInfo(s['timezone'])).date() if item.get('at') else item.get('price_recorded_on') or 'н/д')
        lines.append(f"| {i} | {model(item)} | {rub(item['price'])} | {when} | "
                     f"{item.get('comment','Архив')} |")
    if 'work' in s:
        lines += ['', f"## ТОП-{s['limit']} для работы", '',
                  'Сначала оцениваем процессор, затем память, накопители и платформу с учётом цены. '
                  'Позиция в списке не подтверждает возможность покупки с доставкой.', '']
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
            lines.append('Подходящих проверенных конфигураций пока нет.')
    if s['archive']:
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
    queue = command(data['listings'], result['pending'])
    scan = (f"WEB_HANDS_V3\nКатегория: {s['category']}\nЦена до: {s['max_price']}\n"
            f"Количество: {s['scan_count']}\nСо страницы: 1\nEND_WEB_HANDS")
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
