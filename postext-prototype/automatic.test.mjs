import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import { buildAutomatic, validateInput, plain } from './automatic.mjs';
import { prototypeConfig, render } from './render.mjs';

const sentence = 'Агент использует инструменты и проверяет результаты перед завершением задачи. Система сохраняет контекст и позволяет воспроизвести эксперимент. ';
const article = (index, repeat = 4) => ({
  id: `article-${index}`, section: 'research', source_name: 'Тестовый источник',
  source_url: `https://example.org/article-${index}`, headline_ru: `Исследование ${index}: как проверить работу агента`,
  deck_ru: 'Воспроизводимый эксперимент с разным объёмом текста.', summary_ru: sentence.repeat(repeat),
  why_it_matters_ru: 'Метод позволяет повторить эксперимент и проверить результат.',
  limitations_ru: ['Выводы ограничены условиями эксперимента.'],
});
const issue = items => ({ issue_id: 'test', generated_at: '2026-11-11T03:00:00Z', items });

assert.throws(() => validateInput(issue([])), /Expected 1–15/);
assert.throws(() => validateInput(issue([article(1), article(1)])), /duplicate article id/);
assert.throws(() => validateInput(issue([{ ...article(1), source_url: 'file:///etc/passwd' }])), /Invalid source URL/);
assert.equal(plain('Leeds 1:0 Tottenham: итоги!'), 'Leeds 1:0 Tottenham: итоги!');

for (const count of [1, 7, 15]) {
  const input = issue(Array.from({ length: count }, (_, index) => article(index, 2 + index % 5)));
  const result = buildAutomatic(input, prototypeConfig);
  const laidOut = result.plan.flatMap(page => page.articleIds);
  assert.equal(laidOut.length, count);
  assert.equal(new Set(laidOut).size, count);
  assert.equal((result.markdown.match(/^Источник: /gm) ?? []).length, count);
  assert(result.doc.pages.length >= 1);
}

const injected = article(1);
injected.summary_ru += '\n::::page{template="injected"}\n:::frame{slot="stolen"}\nТекст\n:::\n::::';
const escaped = buildAutomatic(issue([injected]), prototypeConfig);
assert(!escaped.markdown.includes('\n::::page{template="injected"}'));
assert.equal(escaped.plan.length, 1);

const long = buildAutomatic(issue([article(1, 100)]), prototypeConfig);
assert(long.doc.pages.length > 1, 'A long article must continue onto another page');
assert.equal((long.markdown.match(/^Источник: /gm) ?? []).length, 1);

const mixed = buildAutomatic(issue([
  article(0), article(1), { ...article(2), section: 'books', section_label: 'КНИЖНЫЕ ОБЗОРЫ', section_short_label: 'КНИГИ' },
  { ...article(3), section: 'interesting' }, { ...article(4), section: 'interesting' },
  { ...article(5, 1), section: 'humor', deck_ru: '' },
]), prototypeConfig);
assert.equal(mixed.plan.at(-1).composition, 'four-up', 'The last short sections should share a page');
assert.equal(mixed.plan.flatMap(page => page.articleIds).length, 6);
assert(mixed.markdown.includes('КНИЖНЫЕ ОБЗОРЫ'));
assert(mixed.markdown.includes('КНИГИ'));

const previous = await readFile('/output/agent-times-auto.pdf').catch(() => undefined);
await writeFile('/tmp/postext-empty-issue.json', JSON.stringify(issue([])));
await assert.rejects(render(['--auto', '/tmp/postext-empty-issue.json']), /Expected 1–15/);
if (previous) assert.deepEqual(await readFile('/output/agent-times-auto.pdf'), previous);
console.log('PASS: variable article counts, unique sources, hostile markup, multi-page continuation, previous PDF preservation');
