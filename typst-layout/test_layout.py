import json
from pathlib import Path
import tempfile
import unittest

import layout


class LayoutTests(unittest.TestCase):
    def test_pipeline_adapter_preserves_copy_and_source(self):
        raw = dict(issue_id='2026-W46', generated_at='2026-11-12T22:00:00+00:00', items=[
            dict(id='a', headline_ru='Заголовок', summary_ru='Полный подготовленный текст.',
                 source_name='Источник', source_url='https://example.com/a', section='humor', satire=True)
        ])
        issue = layout.from_pipeline(raw)
        self.assertEqual(issue['date'], '13.11.2026')
        article = issue['articles'][0]
        self.assertEqual(article['body'], raw['items'][0]['summary_ru'])
        self.assertEqual(article['url'], raw['items'][0]['source_url'])
        self.assertIn('САТИРА', article['section'])
        self.assertTrue(article['required'])

    def test_pipeline_adapter_rejects_empty_or_unprepared_issue(self):
        with self.assertRaisesRegex(ValueError, 'nonempty'):
            layout.from_pipeline(dict(items=[]))
        with self.assertRaisesRegex(ValueError, 'summary_ru'):
            layout.from_pipeline(dict(issue_id='x', generated_at='2026-11-13T00:00:00Z', items=[
                dict(id='a', headline_ru='Заголовок', source_url='https://example.com', source_name='Источник')
            ]))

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
