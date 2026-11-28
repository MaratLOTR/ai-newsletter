import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

import layout


class LayoutTests(unittest.TestCase):
    def test_pipeline_adapter_preserves_copy_and_source(self):
        raw = dict(issue_id='2026-W46', generated_at='2026-11-12T22:00:00+00:00', items=[
            dict(id='a', headline_ru='Заголовок', summary_ru='Полный подготовленный текст.',
                 source_name='Источник', source_url='https://example.com/a', section='books',
                 section_label='КНИГИ / РЕЦЕНЗИИ', section_short_label='КНИГИ', satire=True)
        ])
        issue = layout.from_pipeline(raw)
        self.assertEqual(issue['date'], '13.11.2026')
        article = issue['articles'][0]
        self.assertEqual(article['body'], raw['items'][0]['summary_ru'])
        self.assertEqual(article['url'], raw['items'][0]['source_url'])
        self.assertEqual(article['section'], 'КНИГИ / САТИРА')
        self.assertTrue(article['required'])

    def test_pipeline_adapter_rejects_empty_or_unprepared_issue(self):
        with self.assertRaisesRegex(ValueError, 'nonempty'):
            layout.from_pipeline(dict(items=[]))
        with self.assertRaisesRegex(ValueError, 'summary_ru'):
            layout.from_pipeline(dict(issue_id='x', generated_at='2026-11-13T00:00:00Z', items=[
                dict(id='a', headline_ru='Заголовок', source_url='https://example.com', source_name='Источник')
            ]))

    def test_pipeline_image_paths_caption_and_missing_file(self):
        raw = dict(issue_id='x', generated_at='2026-11-13T00:00:00Z', items=[
            dict(id='a', headline_ru='Заголовок', summary_ru='Полный текст.',
                 source_name='Источник', source_url='https://example.com/a',
                 image=dict(path='assets/photo.jpg', caption='Схема', credit='Автор'))
        ])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'issue.json'
            path.write_text(json.dumps(raw))
            with self.assertLogs(level='WARNING'):
                self.assertNotIn('image', layout.load_issue(path, pipeline_format=True)['articles'][0])
            photo = Path(folder) / 'assets/photo.jpg'
            photo.parent.mkdir()
            photo.write_bytes(b'image fixture')
            article = layout.load_issue(path, pipeline_format=True)['articles'][0]
            self.assertEqual(article['image'], str(photo.resolve()))
            self.assertEqual(article['caption'], 'Схема. Автор')
            raw['items'][0]['image'].update(caption='', credit='')
            self.assertEqual(layout.from_pipeline(raw)['articles'][0]['caption'], 'Фото: Источник')
            raw['items'][0]['image']['path'] = '../outside.jpg'
            path.write_text(json.dumps(raw))
            with self.assertLogs(level='WARNING'):
                self.assertNotIn('image', layout.load_issue(path, pipeline_format=True)['articles'][0])

    def test_collector_image_decode_failure_becomes_text(self):
        issue = dict(articles=[dict(id='a', image='/bad.jpg', caption='Фото'), dict(id='b', image='/good.jpg')])
        results = [Mock(returncode=1, stderr='invalid image'), Mock(returncode=0, stderr='')]
        with patch('layout.subprocess.run', side_effect=results), self.assertLogs(level='WARNING'):
            self.assertEqual(layout.preflight_images(issue), ['a'])
        self.assertNotIn('image', issue['articles'][0])
        self.assertIn('image', issue['articles'][1])

    def test_infeasible_image_layout_retries_without_changing_copy(self):
        issue = dict(articles=[dict(id='a', image='/a.jpg', caption='Фото', body='Весь текст.')])
        plan = dict(pages=[])
        with patch('layout.make_shapes', return_value=([], 0)), patch('layout.measure', return_value={}), patch(
                'layout.solve', side_effect=[layout.LayoutInfeasible('No layout: INFEASIBLE'), plan]) as solve:
            with self.assertLogs(level='WARNING'):
                result, _, _ = layout.compose(issue, Path('/unused'), 1, 2)
        self.assertTrue(result['image_fallback'])
        self.assertEqual(result['images_removed_for_fit'], ['a'])
        self.assertEqual(solve.call_count, 2)
        self.assertEqual(issue['articles'], [dict(id='a', body='Весь текст.')])

    def test_solver_timeout_is_not_misreported_as_images_not_fitting(self):
        issue = dict(articles=[dict(id='a', image='/a.jpg')])
        with patch('layout.make_shapes', return_value=([], 0)), patch('layout.measure', return_value={}), patch(
                'layout.solve', side_effect=RuntimeError('No layout: UNKNOWN')) as solve:
            with self.assertRaisesRegex(RuntimeError, 'UNKNOWN'):
                layout.compose(issue, Path('/unused'), 1, 2)
        self.assertEqual(solve.call_count, 1)
        self.assertIn('image', issue['articles'][0])

    def test_measure_discards_unbalanced_side_photos(self):
        shapes = [dict(width=93), dict(width=93), dict(width=93)]
        measurements = [dict(id=i, width=93, height=80, side_gap=gap) for i, gap in enumerate((0, 10, 50))]
        with tempfile.TemporaryDirectory() as folder, patch('layout.typst', side_effect=[
                measurements, [dict(first=True, height=40), dict(first=False, height=12)]]):
            layout.measure(dict(articles=[]), shapes, Path(folder))
        self.assertEqual(len(shapes), 2)

    def setUp(self):
        self.issue = dict(articles=[dict(id=str(i), priority=10-i) for i in range(3)])
        self.shapes = [dict(article=i, span=3 if i == 0 else 2, width=141.5 if i == 0 else 93, height=130,
                            headline=23 if i == 0 else 16, version='full') for i in range(3)]
        self.headers = {True: 25, False: 8}

    def test_two_pages_without_overlap_and_lead_on_cover(self):
        plan = layout.solve(self.issue, self.shapes, self.headers, 0, 2, 2)
        layout.validate_plan(self.issue, self.shapes, self.headers, plan)
        self.assertEqual(len(plan['pages']), 2)
        self.assertIn(0, [self.shapes[e['shape']]['article'] for e in plan['pages'][0]['articles']])
        self.assertEqual(plan['primary_status'], 'OPTIMAL')

    def test_cannot_silently_drop_mandatory_article(self):
        with self.assertRaisesRegex(RuntimeError, 'INFEASIBLE'):
            layout.solve(self.issue, self.shapes, self.headers, 0, 1, 2)

    def test_optional_oversized_article_is_reported(self):
        self.shapes[1].update(span=1, width=44.5)
        self.issue['articles'][2]['required'] = False
        self.shapes[2]['height'] = 400
        plan = layout.solve(self.issue, self.shapes, self.headers, 0, 1, 2)
        self.assertEqual(plan['omitted'], ['2'])
        layout.validate_plan(self.issue, self.shapes, self.headers, plan)

    def test_render_verification_rejects_shift(self):
        plan = dict(pages=[dict(articles=[dict(shape=0, x=0, y=30, width=93, height=130)])])
        actual = [dict(id=0, page=1, x=10, y=40, width=93, height=130)]
        layout.verify_render(plan, self.shapes, actual)
        actual[0]['y'] += 1
        with self.assertRaisesRegex(ValueError, 'geometry'):
            layout.verify_render(plan, self.shapes, actual)

    def test_render_verification_rejects_duplicate_identity(self):
        plan = dict(pages=[dict(articles=[
            dict(shape=i, x=i*97, y=30, width=93, height=130) for i in (1, 2)
        ])])
        actual = [dict(id=1, page=1, x=10, y=40, width=93, height=130)] * 2
        with self.assertRaisesRegex(ValueError, 'identities'):
            layout.verify_render(plan, self.shapes, actual)

    def test_sentence_partition_preserves_all_words_in_order(self):
        text = 'Первый абзац. Ещё одно предложение!\n\nДлинное объяснение с деталями. Конец.'
        for count in (1, 2, 3):
            groups = layout.split_copy(text, count)
            self.assertEqual(' '.join(groups).split(), text.split())
            self.assertTrue(all(groups))

    def test_short_lead_stays_compact_and_can_fit_a_paired_page(self):
        issue = dict(articles=[dict(id='brief', title='Коротко', body='Небольшая заметка.', priority=10)])
        shapes, lead = layout.make_shapes(issue)
        self.assertTrue(all(s['span'] <= 2 and len(s['groups']) == 1 for s in shapes))
        for shape in shapes:
            shape['height'] = 40
        plan = layout.solve(issue, shapes, self.headers, lead, 1, 2)
        layout.validate_plan(issue, shapes, self.headers, plan)
        self.assertEqual(plan['pages'][0]['template'], 'paired')

    def test_three_column_composition_fits_page_width(self):
        self.issue['articles'][0]['body'] = 'Текст ' * 250
        for shape in self.shapes:
            shape['span'] = 8 / 3 if shape['article'] == 0 else 4 / 3
            shape['width'] = (layout.WIDTH - 3 * layout.GAP) / 4 * shape['span'] + layout.GAP * (shape['span'] - 1)
            shape['height'] = 80
        plan = layout.solve(self.issue, self.shapes, self.headers, 0, 1, 2)
        layout.validate_plan(self.issue, self.shapes, self.headers, plan)
        self.assertEqual(plan['pages'][0]['template'], 'lead-thirds')

    def test_feature_gets_lead_hierarchy_instead_of_a_brief(self):
        issue = dict(articles=[
            dict(id='brief', body='Короткая заметка.', priority=10, image='/photo.jpg'),
            dict(id='feature', body='Развёрнутый материал. ' * 80, priority=7),
        ])
        shapes, lead = layout.make_shapes(issue)
        self.assertEqual(lead, 1)
        self.assertTrue(all(s['image_mode'] == 'none' and not s['lead'] for s in shapes if s['article'] == 0))
        self.assertTrue(any(s['lead'] and s['headline'] >= 26 for s in shapes))

    def test_source_logo_does_not_become_an_editorial_photo(self):
        shapes, _ = layout.make_shapes(dict(articles=[
            dict(body='Полный текст исследования. ' * 80, image='/logo.png', caption='arXiv logo'),
        ]))
        self.assertTrue(all(s['image_mode'] == 'none' for s in shapes))

    def test_input_rejects_duplicate_ids_and_missing_image(self):
        issue = json.loads((Path(__file__).parent / 'example.json').read_text())
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'issue.json'
            for article in issue['articles']:
                article.pop('image', None)
            issue['articles'][1]['id'] = issue['articles'][0]['id']
            path.write_text(json.dumps(issue))
            with self.assertRaisesRegex(ValueError, 'unique'):
                layout.load_issue(path)
            issue['articles'][1]['id'] = 'unique'
            issue['articles'][0]['image'] = 'missing.jpg'
            path.write_text(json.dumps(issue))
            with self.assertRaisesRegex(ValueError, 'Image not found'):
                layout.load_issue(path)


if __name__ == '__main__':
    unittest.main()
