"""Verify one exact submitted text against an independent line review.

Usage: python check_line_review.py MATRIX.json MATRIX_SHA256 DRAFT REVIEW.md
The caller pins the approved rule list before requesting the review.
No claims about human judgement or the identity of the reviewer are made.
"""
import json
from hashlib import sha256
from pathlib import Path
import sys
from collections import Counter


def require(cond, reason):
    if not cond:
        raise ValueError(reason)


def verify(matrix, digest, draft, review):
    require(sha256(matrix).hexdigest() == digest, 'Матрица изменилась')
    rules = json.loads(matrix)
    require(isinstance(rules, dict) and rules, 'Нет требований')
    require(all(v.get('requirement') and v.get('source') for v in rules.values()), 'Нет требования или источника')
    text = draft.decode('utf-8')
    require(text.strip(), 'Пустая редакция')
    heading, _, body = review.partition('\n')
    header = heading.split(' · ')
    n = len(rules)
    require(len(header) == 4 and header[0].startswith('# ') and header[1:3] == ['ДОПУСК', f'{n}/{n}'], 'Нет допуска')
    exact = '\n\n' + text + '\n\nSHA-256 UTF-8 без завершающего перевода строки — ' + sha256(draft).hexdigest() + '\n'
    require(body.count(exact) == 1, 'Текст редакции или хеш расходится')
    suffix = body.split(exact)[1]
    sep = '\n| ID | Требование | Решение | Основание |\n|---|---|---|---|\n'
    require(suffix.count(sep) == 1, 'Нет единственной таблицы')
    rows = suffix.split(sep)[1].splitlines()
    require(len(rows) == n, 'Неверное количество строк')
    stats = Counter()
    for (key, rule), row in zip(rules.items(), rows):
        prefix = f"| {key} | {rule['requirement']} | "
        require(row.startswith(prefix) and row.endswith(' |'), 'Пропуск, повтор или замена ' + key)
        decision, marker, reason = row[len(prefix):-2].partition(' | ')
        require(decision in ('выполнено', 'неприменимо'), 'Не пройдено ' + key)
        require(marker and reason.strip() and ' | ' not in reason, 'Нужно основание ' + key)
        stats[decision] += 1
    require(header[3] == ', '.join(f'{k} {v}' for k, v in stats.items()), 'Неверные итоги')
    return n, stats['выполнено']


if __name__ == '__main__':
    m, digest, draft, review = sys.argv[1:]
    total, applied = verify(Path(m).read_bytes(), digest, Path(draft).read_bytes(), Path(review).read_text(encoding='utf-8'))
    print(f'Проверено {total}/{total}. Применимо {applied}.')
