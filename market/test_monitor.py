import unittest
from monitor import evaluate, command, report, scan_command, sample_lines, listing_id

DAY = '2026-12-26'


class TestSystemUnitMonitoring(unittest.TestCase):
    def setUp(self):
        self.state = dict(category='Системные блоки', scan_count=200, max_price=15000, timezone='Asia/Qyzylorda',
                          monitoring=dict(since_receipt='base', default_start=1),
                          next_scan=dict(status='issued', start=3))
        self.reports = [
            dict(stage='unfiltered', receipt='archive', order_ids=['1']),
            dict(stage='detail', receipt='base', order_ids=['2']),
        ]

    def batch(self, receipt, ids, **changes):
        item = dict(stage='filtered', receipt=receipt, order_ids=ids, requested=200,
                    when=DAY+'T11:00:00Z', historySkipped=0, complete=True, firstPage=1,
                    sort_verified=True, scope_verified=True, category=self.state['category'])
        self.reports.append(dict(item, **changes))

    def output(self):
        return ' '.join(sample_lines(self.state, self.reports, DAY))

    def test_floor_cannot_be_dropped_by_old_commands(self):
        self.state['min_price'] = 8000
        self.assertEqual(scan_command(self.state), '')
        self.state['next_scan'] = dict(status='awaiting_verified_price_range_and_sort',
                                       price_from=8000, price_to=15000)
        self.assertEqual(scan_command(self.state), '')
        del self.state['min_price']
        self.assertEqual(scan_command(self.state), '')
        self.state['next_scan']['status'] = 'issued'
        self.assertEqual(scan_command(self.state), '')

    def test_compare_only_verified_matching_price_ranges(self):
        self.state['min_price'] = 8000
        self.batch('old', list(range(200)), price_from=0, price_to=15000)
        self.assertIn('вне серии', self.output())
        self.batch('missing', list(range(400,600)))
        self.assertIn('вне серии', self.output())
        self.batch('first', list(range(500,700)), price_from=8000, price_to=15000)
        self.assertIn('100 из 200', self.output())
        self.assertNotIn('п. п.', self.output())
        self.batch('wrong', list(range(700,900)), price_from=8000, price_to=16000)
        self.assertIn('вне серии', self.output())
        self.batch('next', list(range(900,1100)), price_from=8000, price_to=15000)
        self.assertIn('+50,0 п. п.', self.output())

    def test_exact_paged_sample_without_history_filter(self):
        self.assertEqual(scan_command(self.state), '\n'.join([
            'WEB_HANDS_V3', 'Режим: COLLECT_RESULTS', 'Категория: Системные блоки',
            'Количество: 200', 'Со страницы: 3', 'Листать страницы: да', 'END_WEB_HANDS']))
        self.state['next_scan']['status'] = 'completed'
        self.assertIn('Со страницы: 1', scan_command(self.state))
        self.assertIn('Цена до: 50', scan_command(dict(category='Другое', scan_count=5, max_price=50)))

    def test_date_command_verifies_price_and_order(self):
        self.state['monitoring'].update(source='AVITO_UI', sort='newest_first')
        self.state['next_scan']['sort_form'] = self.inspected_sort()
        expected = """WEB_HANDS_V3
Режим: AVITO_UI
Категория: Системные блоки
Сортировка: По дате
Маркер сортировки: sort/custom-option(104)
Проверить меню: да
Цена до: 15000
Количество: 200
Со страницы: 3
Листать страницы: да
END_WEB_HANDS"""
        self.assertEqual(scan_command(self.state), expected)
        self.state['next_scan']['status'] = 'completed'
        self.assertEqual(scan_command(self.state), expected.replace('Со страницы: 3', 'Со страницы: 1'))

    def inspected_sort(self):
        return dict(status='inspected', key='sort', expected_label='По дате',
                    receipt='249d7803-471e-4682-a413-aa55a5bbcc0c', complete=True,
                    optionCount=5, marker='sort/custom-option(104)', file='sort-249d7803.json')

    def test_date_needs_actual_form(self):
        self.state['monitoring'].update(source='AVITO_UI', sort='newest_first')
        for change in (None, dict(receipt=None), dict(receipt='other'), dict(optionCount=4),
                       dict(complete=False), dict(status='unconfirmed'), dict(key='price'),
                       dict(marker='sort/custom-option(101)'), dict(expected_label='Дороже')):
            with self.subTest(change=change):
                if change is not None:
                    self.state['next_scan']['sort_form'] = dict(self.inspected_sort(), **change)
                with self.assertRaises(ValueError):
                    scan_command(self.state)

    def test_date_requires_complete_unique_checkbox_options(self):
        import copy
        import json
        from pathlib import Path
        from monitor import check_sort_menu
        form = self.inspected_sort()
        source = Path(__file__).parent / 'system-units' / form['file']
        receipt = json.loads(source.read_text(encoding='utf-8'))
        rows = receipt['controls'][0]['items']
        self.assertEqual(len(rows), 43)
        self.assertEqual(check_sort_menu(form, receipt), 'sort/custom-option(104)')
        for index, change in ((-2, dict(disabled=True)), (-2, dict(label='Выбор')),
                              (-2, dict(checked=True)), (-5, dict(checked=False)),
                              (-1, dict(marker='sort/custom-option(104)')), (1, dict(expanded=False)),
                              (-2, dict(type='radio')), (-2, dict(checked=None))):
            broken = copy.deepcopy(receipt)
            broken['controls'][0]['items'][index].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                check_sort_menu(form, broken)

    def test_failed_title_does_not_repeat_or_advance(self):
        self.state['monitoring'].update(source='AVITO_UI', sort='newest_first')
        task = self.state['next_scan']
        task.update(status='blocked_sort_title', sort_form=self.inspected_sort())
        self.assertEqual(scan_command(self.state), '')
        self.assertEqual(task['start'], 3)
        task.update(status='issued')
        self.assertIn('Со страницы: 3', scan_command(self.state))

    def test_missing_sort_must_inspect_before_scanning(self):
        self.state['monitoring'].update(source='AVITO_UI', sort='newest_first')
        task = self.state['next_scan']
        task.update(status='awaiting_sort_form',
                    sort_form=dict(key='sort', exclude=['params[160625]', 'params[160635]']))
        expected = """WEB_HANDS_V3
Режим: INSPECT_FILTERS
Категория: Системные блоки
END_WEB_HANDS"""
        self.assertEqual(scan_command(self.state), expected)
        self.assertEqual(task['start'], 3)
        for old in ([], ['sort'], None):
            task['sort_form']['exclude'] = old
            self.assertEqual(scan_command(self.state), expected)

    def selective_state(self, status='awaiting_sort_form'):
        self.state['monitoring'].update(source='AVITO_UI', sort='newest_first',
            inspection_exclude=['params[160635]', 'params[166689]', 'params[159578]'])
        self.state['next_scan'].update(status=status, sort_form=self.inspected_sort(),
            inspection=dict(receipt=None))
        return self.state

    def inline_state(self):
        from copy import deepcopy
        s = deepcopy(self.selective_state('inline_inspection'))
        s['monitoring']['keep_known'] = True
        s['next_scan'].update(issued_for_version='3.3.11', mode='AVITO_UI', history_exclusion=False,
                              region='Вся Россия', category=s['category'], price_to=15000, paginate=True,
                              target=200, sort_verified=False, inspection=dict(scope='targeted', receipt=None,
                              before_selection=True, exclude=s['monitoring']['inspection_exclude']))
        return s

    def test_inline_selective_date(self):
        s = self.inline_state()
        cmd = """WEB_HANDS_V3
Режим: AVITO_UI
Категория: Системные блоки
Сортировка: По дате
Маркер сортировки: sort/custom-option(104)
Проверить меню: да
Исключить: params[160635]; params[166689]; params[159578]
Цена до: 15000
Количество: 200
Со страницы: 3
Листать страницы: да
END_WEB_HANDS"""
        self.assertEqual(scan_command(s), cmd)
        t = s['next_scan']
        t['start'] = 1
        self.assertEqual(scan_command(s), cmd.replace('страницы: 3', 'страницы: 1'))
        t['inspection']['receipt'] = 'old'
        with self.assertRaises(ValueError):
            scan_command(s)

    def test_inline_never_downgrades(self):
        for field, value in [('issued_for_version', '3.3.10'), ('price_to', 18000), ('sort_verified', True),
                             ('start', 2), ('history_exclusion', True), ('ram', 8), ('region', 'Москва')]:
            s = self.inline_state()
            s['next_scan'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                scan_command(s)
        s['monitoring']['inspection_exclude'] = []
        s['next_scan']['inspection']['exclude'] = []
        with self.assertRaises(ValueError):
            scan_command(s)

    def test_inline_guard_precedes_all_legacy_branches(self):
        for key in ('monitoring', 'status', 'issued_for_version', 'next_scan'):
            s = self.inline_state()
            s['monitoring']['preflight'] = 'inline_inspection'
            if key in s:
                del s[key]
            else:
                del s['next_scan'][key]
            with self.subTest(field=key), self.assertRaises(ValueError):
                scan_command(s)
        s = self.inline_state()
        del s['monitoring']
        s['next_scan']['status'] = 'blocked_sort_title'
        self.assertEqual(scan_command(s), '')

    def test_selective_inspection_preserves_user_choices_across_samples(self):
        state = self.selective_state()
        expected = """WEB_HANDS_V3
Режим: INSPECT_FILTERS
Категория: Системные блоки
Исключить: params[160635]; params[166689]; params[159578]
END_WEB_HANDS"""
        self.assertEqual(scan_command(state), expected)
        state['next_scan']['status'] = 'completed'
        self.assertEqual(scan_command(state), expected)
        state['monitoring']['inspection_exclude'] = ['params[1234]']
        self.assertIn('Исключить: params[1234]\n', scan_command(state))

    def test_invalid_selection_never_falls_back_to_full_inspection(self):
        state = self.selective_state()
        for keys in (None, 'params[12]', ['sort'], ['params[1]\nЦена до: 1'], ['params[1]', 'params[1]']):
            state['monitoring']['inspection_exclude'] = keys
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                scan_command(state)

    def test_selective_request_survives_conflicting_monitoring_settings(self):
        state = self.selective_state()
        keys = state['monitoring'].pop('inspection_exclude')
        state['next_scan']['inspection'].update(scope='targeted', exclude=keys)
        with self.assertRaises(ValueError):
            scan_command(state)
        for values in ([], keys[:1]):
            state['monitoring']['inspection_exclude'] = values
            with self.assertRaises(ValueError):
                scan_command(state)

    def test_old_or_unlinked_receipt_cannot_trigger_selective_scan(self):
        state = self.selective_state('issued')
        with self.assertRaises(ValueError):
            scan_command(state)
        task = state['next_scan']
        task['inspection']['receipt'] = task['sort_form']['receipt']
        with self.assertRaises(ValueError):
            scan_command(state)  # Original capture excluded seven fields.

    def test_selective_followup_keeps_date_and_never_rescans_models(self):
        import json
        from pathlib import Path
        from unittest.mock import patch
        state = self.selective_state('issued')
        task = state['next_scan']
        form = task['sort_form']
        task['inspection']['receipt'] = form['receipt']
        receipt = json.loads((Path(__file__).parent / 'system-units' / form['file']).read_text(encoding='utf-8'))
        catalog = receipt['catalog']
        catalog.update(scope='targeted', excluded=[e for e in catalog['excluded']
                        if e['key'] in state['monitoring']['inspection_exclude']])
        for complete in (True, False):
            receipt['complete'] = catalog['complete'] = complete
            if not complete:
                catalog['fields'].append(dict(marker='params[163309]/multiselect-outline-input/input',
                    kind='multiselect', complete=False, reason='Список не раскрылся'))
            with patch.object(Path, 'read_text', return_value=json.dumps(receipt)):
                job = scan_command(state)
                self.assertIn('Маркер сортировки: sort/custom-option(104)\nЦена до: 15000', job)
                self.assertIn('Количество: 200\nСо страницы: 3\nЛистать страницы: да', job)
                self.assertNotIn('Проверить меню', job)
                self.assertNotIn('Исключить:', job)
        receipt['controls'][0]['items'].append(dict(marker='params[166689]/option(1)'))
        with patch.object(Path, 'read_text', return_value=json.dumps(receipt)), self.assertRaises(ValueError):
            scan_command(state)

    def test_selective_inspection_with_nested_checkboxes(self):
        import json
        from pathlib import Path
        from monitor import check_sort_menu
        state = self.selective_state()
        keys = state['monitoring']['inspection_exclude']
        form = state['next_scan']['sort_form']
        receipt = json.loads((Path(__file__).parent / 'system-units' / form['file']).read_text(encoding='utf-8'))
        cat = receipt['catalog']
        cat.update(scope='targeted', excluded=[e for e in cat['excluded'] if e['key'] in keys])
        rows = receipt['controls'][0]['items']
        # A labelled checkbox may also appear as a second row without its own marker.
        rows.extend([dict(row, marker='') for row in rows[-5:]])
        self.assertEqual(check_sort_menu(form, receipt, keys), form['marker'])
        for k, v in [('checked', 1), ('disabled', 0)]:
            original = rows[-5][k]
            rows[-5][k] = v
            with self.subTest(key=k), self.assertRaises(ValueError):
                check_sort_menu(form, receipt, keys)
            rows[-5][k] = original
        rows[-1]['checked'] = True
        with self.assertRaises(ValueError):
            check_sort_menu(form, receipt, keys)
        rows.pop()
        with self.assertRaises(ValueError):
            check_sort_menu(form, receipt, keys)
        rows.append(dict(rows[-1]))
        with self.assertRaises(ValueError):
            check_sort_menu(form, receipt, keys)

    def test_incomplete_optional_list_does_not_invalidate_verified_sort(self):
        import json
        from pathlib import Path
        from monitor import check_sort_menu
        form = self.inspected_sort()
        data = json.loads((Path(__file__).parent / 'system-units' / form['file']).read_text(encoding='utf-8'))
        data['complete'] = False
        cat = data['catalog']
        cat.update(scope='all', excluded=[], complete=False,
                   issues=[dict(key='params[160635]', reason='Поле отключено')])
        self.assertEqual(check_sort_menu(form, data), form['marker'])
        for key in ('sort', 'sort/title', 'limit', ''):
            cat['issues'][0]['key'] = key
            with self.assertRaises(ValueError):
                check_sort_menu(form, data)
        cat['issues'][0]['key'] = 'params[160635]'
        cat['fields'][0]['complete'] = False
        with self.assertRaises(ValueError):
            check_sort_menu(form, data)

    def test_already_read_sort_after_opening_another_list(self):
        import json
        from pathlib import Path
        from monitor import check_sort_menu
        form = self.inspected_sort()
        data = json.loads((Path(__file__).parent / 'system-units' / form['file']).read_text(encoding='utf-8'))
        rows = data['controls'][0]['items']
        rows[1]['expanded'] = False
        with self.assertRaises(ValueError):
            check_sort_menu(form, data)
        data['catalog'].update(scope='all', excluded=[], issues=[],
                               index=[dict(kind='sort', key='sort', marker='sort/title')])
        for row in rows:
            if row.get('group') == 'Сортировка':
                row['catalogKey'] = 'sort'
        self.assertEqual(check_sort_menu(form, data), form['marker'])
        rows[-1]['catalogKey'] = 'other'
        with self.assertRaises(ValueError):
            check_sort_menu(form, data)
        rows.pop()
        with self.assertRaises(ValueError):
            check_sort_menu(form, data)

    def test_no_fallback_to_default_order(self):
        self.state['monitoring'].update(source='AVITO_UI', sort='default')
        with self.assertRaises(ValueError):
            scan_command(self.state)

    def test_against_all_previous_ids_without_double_count(self):
        self.assertEqual(self.output(), '')
        self.batch('first', [str(i) for i in range(1,201)] + ['200'], firstPage=3)
        self.batch('first', ['3'])
        self.reports.append(dict(stage='detail', receipt='check', order_ids=['201']))
        self.assertIn('198 из 200', self.output())
        self.assertIn('99,0%', self.output())
        self.assertIn('страницы 3', self.output())
        self.batch('second', [str(i) for i in range(100,300)])
        self.assertIn('98 из 200', self.output())
        self.assertIn('49,0%', self.output())
        self.assertNotIn('п. п.', self.output())

    def test_only_matched_full_first_page_samples_compared(self):
        self.batch('first', [str(i) for i in range(1,201)])
        self.batch('next', [str(i) for i in range(101,301)])
        self.assertIn('100 из 200', self.output())
        self.assertIn('-49,0 п. п.', self.output())

    def test_partial_and_zero_dont_invent_200(self):
        self.batch('partial', ['1','2','3','3'], complete=False)
        self.assertIn('1 из 3', self.output())
        self.assertIn('33,3%', self.output())
        self.batch('empty', [], complete=False)
        self.assertNotIn('%', self.output())

    def test_ineligible_receipts_are_labelled(self):
        for i, change in enumerate([dict(sort_verified=False), dict(scope_verified=False),
                                    dict(historySkipped=6), dict(retained=1), dict(requested=50)]):
            self.batch(str(i), ['1','2','3'], **change)
            self.assertIn('вне серии', self.output())
        self.batch('future', ['1','2','3'], when=DAY+'T23:59:00Z')
        self.assertIn('вне серии', self.output())

    def test_numeric_title_is_not_the_listing_id(self):
        base = 'https://www.avito.ru/test/nastolnye_kompyutery/'
        url = base+'ssd_120240_8159991670'
        self.assertEqual(listing_id(url+'?x=3'), '8159991670')
        self.reports[0]['order_ids'].append('8159991670')
        self.batch('raw', ['120240'], items=[dict(url=url), dict(url=base+'pc_8159991670')])
        self.assertIn('0 из 1', self.output())
        with self.assertRaises(ValueError):
            listing_id(base+'pc_120240_ssd')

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

    def test_inclusive_range_for_history_work_and_delivery(self):
        self.s.update(min_price=8000, work_min_price=8000, work=self.s['offers'])
        for item, price in zip(self.s['offers'], (7999, 8000, 15000, 15001)):
            item['price'] = self.r[item['id']]['observations'][0]['rubles'] = price
        self.s['archive'] = [dict(id='102', price=4500)]
        result = self.run_day()
        for name in ('history', 'work'):
            self.assertEqual([x['price'] for x in result[name]], [8000, 15000])
        self.assertEqual(result['buy'], [])
        self.assertEqual(self.s['archive'][0]['price'], 4500)

    def test_completed_queue_is_not_replayed_next_day(self):
        ids = ['101', '102', '103', '104']
        self.s.update(min_price=8000, ids=ids, work_min_price=8000, work=self.s['offers'][1:],
                      current_queue=dict(status='completed', ids=ids), last_full_check=DAY)
        for key in ids[1:]:
            self.s['checks'].append(dict(id=key, receipt=key, active=key != '104', direct=False))
        self.r['103']['observations'][0]['rubles'] = self.s['offers'][2]['price'] = 7999
        self.r['104']['observations'][0]['status'] = 'Недоступно'
        self.assertEqual(self.run_day()['pending'], [])
        next_day = self.run_day('2026-12-27')
        self.assertEqual(next_day['pending'], ['101', '102'])
        self.assertEqual(self.s['ids'], ids)
        self.assertFalse(next_day['buy'])

    def test_pending_price_floor_and_partial_read(self):
        self.s.update(min_price=8000, ids=['101', '102', '103', '104'])
        self.check['resolved'] = False
        for key, price in [('102', 7999), ('103', 15001), ('104', 15000)]:
            self.r[key]['observations'].append(dict(timestamp=DAY+'T11:10:00Z',
                stage='filtered', receipt='f', status='Выдача', rubles=price))
        self.assertEqual(self.run_day()['pending'], ['101', '104'])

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

    def test_system_unit_tops_never_admit_unconfirmed_lots(self):
        self.s.update(category='Системные блоки', work_min_price=8000,
                      work_candidates=self.s['offers'], work=[], min_price=8000)
        for evidence in ('', None, 'Запросить доставку', 'Доставка от 100 ₽'):
            self.check['evidence'] = evidence
            result = self.run_day()
            self.assertEqual(len(result['history']), 4)
            self.assertEqual(result['market'], [])
            self.assertEqual(result['work'], [])
        self.check['direct_equivalent'] = True
        for label in ('Запросить доставку', 'Доставка недоступна', 'Самовывоз', 'Написать', 'Купить'):
            self.check['evidence'] = label
            for name in ('market', 'work', 'buy'):
                self.assertEqual(self.run_day()[name], [])
        self.check['evidence'] = 'Заказать с доставкой'
        self.assertEqual(len(self.run_day()['work']), 1)
        self.check['evidence'] = 'Купить с доставкой'
        for prop in ('active', 'direct', 'verified', 'resolved'):
            self.check[prop] = False
            result = self.run_day()
            for group in ('buy','market','work'):
                self.assertEqual(result[group], [])
            self.check[prop] = True
        self.check['receipt'] = 'not-the-current-detail'
        self.assertEqual(self.run_day()['market'], [])

    def test_system_unit_price_uses_today_and_drops_on_removal(self):
        self.s.update(category='Системные блоки', work_min_price=8000,
                      work_candidates=self.s['offers'], work=[], min_price=8000)
        self.s['archive'] = [dict(id='101', price=7999)]
        self.s['offers'][0]['price'] = self.r['101']['observations'][0]['rubles'] = 15000
        self.s['archive'].append(dict(id='101', price=8000))
        result = self.run_day()
        self.assertEqual(result['history'][0]['price'], 8000)
        for name in ('market', 'work', 'buy'):
            self.assertEqual([x['price'] for x in result[name]], [15000])
            self.assertEqual(self.run_day('2026-12-27')[name], [])
        self.r['101']['observations'].append(dict(timestamp=DAY+'T11:10:00Z',
            stage='detail', receipt='gone', status='Недоступно', rubles=None))
        result = self.run_day()
        self.assertTrue(result['history'])
        for name in ('market','work','buy'):
            self.assertEqual(result[name], [])

    def test_work_must_match_verified_machine(self):
        self.s['offers'][0].update(name='i3-10100', ram=8, disk='SSD 128')
        self.s.update(category='Системные блоки', work_min_price=8000, min_price=8000)
        for mismatch in (dict(name='i9-13900K'), dict(ram=64), dict(disk='SSD 512')):
            self.s['work_candidates'] = [dict(self.s['offers'][0], **mismatch)]
            result = self.run_day()
            self.assertEqual(result['market'][0]['name'], 'i3-10100')
            self.assertEqual(result['work'], [])

    def test_two_rankings_order_confirmed_population_independently(self):
        self.s.update(category='Системные блоки', work_min_price=8000, min_price=8000,
                      work_candidates=list(reversed(self.s['offers'])), work=[], limit=1)
        self.s['checks'].append(dict(self.check, id='102', receipt='102'))
        result = self.run_day()
        self.assertEqual([x['id'] for x in result['market']], ['101'])
        self.assertEqual([x['id'] for x in result['work']], ['102'])
        self.r['102']['observations'].append(dict(timestamp=DAY+'T11:10:00Z',
            stage='filtered', receipt='changed', status='Выдача', rubles=12000))
        self.assertEqual([x['id'] for x in self.run_day()['work']], ['101'])

    def test_summary_separates_successful_reads_from_status_only(self):
        self.s.update(category='Системные блоки', announced=[])
        self.check['direct'] = None
        # A later refusal does not erase the earlier read. Repeats count once.
        old = self.r['102']['observations'][0]
        self.r['102']['observations'].append(dict(old, receipt='later', status='Недоступно'))
        self.r['103']['observations'].append(dict(old, receipt='again'))
        for key in ('105', '106'):
            self.r[key] = dict(observations=[dict(old, receipt=key, status='Недоступно')])
        self.r['107'] = dict(observations=[dict(old, stage='filtered', status='Выдача')])
        output = report(self.s, {'listings':self.r}, self.run_day(), DAY)
        self.assertIn('Уникальных объявлений в реестре — 7, хотя бы раз прочитано карточек — 4.', output)
        self.assertIn('Только статус недоступности без чтения карточки — 2.', output)
        self.r['105']['observations'].append(dict(old, receipt='fresh'))
        output = report(self.s, {'listings':self.r}, self.run_day(), DAY)
        self.assertIn('хотя бы раз прочитано карточек — 5.', output)
        self.assertIn('Только статус недоступности без чтения карточки — 1.', output)

    def test_system_unit_report_has_no_unconfirmed_links(self):
        self.s.update(work=[dict(id=k, name='ПК '+k, receipt=k, ram=16, disk='SSD 256',
                            comment='Проверить БП') for k in ('103','102','101')],
                      work_min_price=8000, category='Системные блоки', announced=[])
        for entry in self.s['offers']:
            entry.update(name='ПК '+entry['id'],ram=16,disk='SSD 256')
        result = self.run_day()
        self.assertEqual([x['id'] for x in result['work']], ['101'])
        self.assertEqual(result['history'][0]['id'], '101')
        self.assertEqual([x['id'] for x in result['buy']], ['101'])
        output = report(self.s, {'listings':self.r}, result, DAY)
        self.assertIn('ТОП-10 рынка по цене', output)
        self.assertIn('ТОП-10 для работы', output)
        self.assertNotIn('unit_103', output)
        self.assertIn('[ПК 101](https://www.avito.ru/test/unit_101)', output)
        self.check['direct'] = None
        empty = report(self.s, {'listings':self.r}, self.run_day(), DAY)
        self.assertNotIn('unit_', empty)
        self.assertEqual(empty.count('**0 позиций.**'), 2)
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
