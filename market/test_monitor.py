import unittest
from monitor import evaluate, command, report

DAY = '2026-12-26'

class TestMarket(unittest.TestCase):
    def setUp(self):
        self.s = dict(timezone='Asia/Qyzylorda', max_price=15000, limit=10,
                      comparable_days=30, min_other_sellers=3, ids=['101'],
                      checks=[], offers=[], archive=[], last_prompt=None)
        self.r = {}
        for n, value in enumerate([8000, 9000, 10000, 11500], 101):
            key = str(n)
            obs = dict(stage='detail', timestamp=DAY+'T11:00:00Z', receipt=key,
                       rubles=value, status='Прочитано')
            self.r[key] = dict(url='https://www.avito.ru/test/unit_'+key, observations=[obs])
            self.s['offers'].append(dict(id=key, price=value, at=obs['timestamp'], receipt=key,
                                         group='like', seller=key))
        self.check = dict(id='101', receipt='101', active=True, verified=True,
                          direct=True, evidence='Купить с доставкой', costs=700)
        self.s['checks'].append(self.check)

    def run_day(self, day=DAY):
        return evaluate(self.s, self.r, day)

    def test_available_and_margin(self):
        result = self.run_day()
        self.assertEqual(len(result['buy']), 1)
        self.assertEqual(result['buy'][0]['net_gap'], 1300)
        self.assertEqual(result['pending'], [])
        self.assertEqual(command(self.r, []), '')

    def test_local_midnight(self):
        self.assertFalse(self.run_day('2026-12-27')['buy'])
        self.assertEqual(self.run_day('2026-12-27')['pending'], ['101'])
        self.r['101']['observations'][0]['timestamp'] = '2026-12-26T19:00:00Z'
        self.s['offers'][0]['at'] = '2026-12-26T19:00:00Z'
        self.assertTrue(self.run_day('2026-12-27')['buy'])

    def test_removal_preserves_price(self):
        self.r['101']['observations'].append(dict(timestamp=DAY+'T13:00:00Z',
            stage='detail', receipt='removed', status='Снято', rubles=None))
        self.assertFalse(self.run_day()['buy'])
        self.assertEqual(self.run_day()['history'][0]['price'], 8000)

    def test_no_assumptions(self):
        for field in ('direct', 'active', 'verified', 'evidence'):
            self.check[field] = False
            self.assertFalse(self.run_day()['buy'])
            self.check[field] = 'Купить с доставкой' if field == 'evidence' else True
        self.check.pop('costs')
        self.assertIsNone(self.run_day()['buy'][0]['net_gap'])
        self.check['receipt'] = 'wrong'
        self.assertEqual(self.run_day()['pending'], ['101'])

    def test_dedup_and_price_change(self):
        self.s['offers'].append(self.s['offers'][0].copy())
        self.s['offers'][2]['seller'] = '102'
        self.assertEqual(len(self.run_day()['history']), 4)
        self.assertIsNone(self.run_day()['buy'][0]['net_gap'])
        self.r['101']['observations'].append(dict(timestamp=DAY+'T13:00:00Z',
            stage='filtered', receipt='other', status='Выдача', rubles=15500))
        self.assertFalse(self.run_day()['buy'])

    def test_queue_and_limit(self):
        self.s['ids'] = ['101', '102', '102']
        self.s['limit'] = 2
        self.assertEqual(len(self.run_day()['history']), 2)
        self.assertEqual(self.run_day()['pending'], ['102'])
        self.assertEqual(command(self.r, self.run_day()['pending']).count('https://'),1)
        self.s['max_price'] = 7999
        self.assertFalse(self.run_day()['history'])
        self.assertFalse(self.run_day()['buy'])

    def test_request_or_unresolved_is_not_purchase(self):
        self.check['evidence'] = 'Запросить доставку'
        self.assertFalse(self.run_day()['buy'])
        self.check['resolved'] = False
        self.assertTrue(self.run_day()['prompt'])
        self.s['last_prompt'] = DAY
        self.assertFalse(self.run_day()['prompt'])
        self.assertEqual(self.run_day()['pending'], ['101'])

    def test_old_peer_and_receipt_mismatch(self):
        old = '2026-11-25T18:59:59Z'
        self.s['offers'][-1]['at'] = old
        self.r['104']['observations'][0]['timestamp'] = old
        self.assertIsNone(self.run_day()['buy'][0]['reference'])
        self.s['offers'][0]['price'] = 3200
        with self.assertRaises(ValueError):
            self.run_day()

    def test_work_is_separate_from_price_and_delivery(self):
        self.s.update(work=[dict(id=k, name='ПК '+k, receipt=k, ram=16, disk='SSD 256',
                            comment='Проверить БП') for k in ('103','102','101')],
                      work_min_price=8000, category='Системные блоки', announced=[])
        for entry in self.s['offers']:
            entry.update(name=entry['id'],ram=8,disk='SSD 128')
        result = self.run_day()
        self.assertEqual([x['id'] for x in result['work']], ['103','102','101'])
        self.assertEqual(result['history'][0]['id'], '101')
        self.assertEqual([x['id'] for x in result['buy']], ['101'])
        output = report(self.s, {'listings':self.r}, result, DAY)
        self.assertIn('ТОП-10 рынка по цене', output)
        self.assertIn('ТОП-10 для работы', output)
        self.assertIn('[ПК 103](https://www.avito.ru/test/unit_103)', output)
        self.assertIn('Проверить БП', output)

    def test_work_excludes_unavailable_changed_and_duplicate_lots(self):
        self.s['work'] = [dict(id=k, receipt=k) for k in ('103','103','101','102','104')]
        self.s['work_min_price'] = 8500
        self.r['102']['observations'].append(dict(stage='detail', timestamp=DAY+'T11:10:00Z',
            receipt='gone', rubles=None, status='Недоступно'))
        self.r['104']['observations'].append(dict(stage='filtered', timestamp=DAY+'T11:20:00Z',
            receipt='other', rubles=12500, status='Выдача'))
        result = self.run_day()
        self.assertEqual([x['id'] for x in result['work']], ['103'])
        self.assertEqual(len(result['history']), 4)
