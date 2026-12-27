import json
from hashlib import sha256
import unittest
from check_line_review import verify


class CheckReview(unittest.TestCase):
    def test_strict_review(self):
        matrix = json.dumps({k: dict(requirement=k, source='rules.md') for k in ('A', 'B')}).encode()
        digest = sha256(matrix).hexdigest()
        draft = b'line 1\nline 2'
        report = f"""# T · ДОПУСК · 2/2 · выполнено 1, неприменимо 1

Редакция

line 1
line 2

SHA-256 UTF-8 без завершающего перевода строки — {sha256(draft).hexdigest()}

| ID | Требование | Решение | Основание |
|---|---|---|---|
| A | A | выполнено | Тест A |
| B | B | неприменимо | Другая версия |
"""
        self.assertEqual(verify(matrix, digest, draft, report), (2, 1))
        for bad in (report.split('| B |')[0], report.replace('B | B', 'A | A'),
                    report.replace('выполнено |', 'нет подтверждения |'), report.replace('Тест A', ''),
                    report.replace('ДОПУСК', 'ВЕРНУТЬ'), report.replace('линия', '').replace('line 1', 'line x'),
                    report.replace('выполнено 1', 'выполнено 2')):
            with self.assertRaises(ValueError):
                verify(matrix, digest, draft, bad)
        with self.assertRaises(ValueError):
            verify(matrix + b' ', digest, draft, report)
        with self.assertRaises(ValueError):
            verify(matrix, digest, draft + b'\n', report)
