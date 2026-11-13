import { readFile, writeFile } from 'node:fs/promises';
import assert from 'node:assert/strict';
import { buildDocument } from 'postext';
import { renderToPdf } from 'postext-pdf';
import { prototypeConfig } from './render.mjs';
import { fontBytes } from './metrics.mjs';

const mm = value => ({ value, unit: 'mm' });
const pt = value => ({ value, unit: 'pt' });
const at = (x, y, to = 'container', edge = 'top-left') => ({ anchor: { to, edge }, offset: { x: mm(x), y: mm(y) } });
const frame = (name, width, placement, extra = {}) => ({ name, width: mm(width), height: 'auto', placement, fit: { shrinkText: false }, ...extra });
const styled = (style, text) => `:::paragraphs{style="${style}"}\n${text}\n:::`;
const slot = (name, text) => `:::frame{slot="${name}"}\n${text}\n:::`;
const rule = (id, x, y, width = 190) => ({ kind: 'rule', id, color: { hex: '#777777', model: 'hex' }, thickness: pt(0.4), placement: { ...at(x, y), size: { width: mm(width) } } });
export const normalize = text => text.replace(/\r\n?/g, '\n').trim();
export const chars = text => Array.from(normalize(text)).length;
// Test fixtures are edited only at sentence boundaries; sources and caveats stay intact.
const sentences = text => Array.from(new Intl.Segmenter('ru', { granularity: 'sentence' }).segment(normalize(text)), part => part.segment);
const prefix = (item, count) => normalize(sentences(item.body).slice(0, count).join(''));
const spec = (id, article, x, y, width, height, columns = 1, level = 3) => ({ id, article, x, y, width, height, columns, level });
export const layouts = [
  { id: 'front', title: 'ПЕРВАЯ ПОЛОСА', slots: [
    spec('lead', 'robot', 0, 33, 124, 145, 2, 1),
    spec('side', 'memory', 130, 33, 60, 145),
    spec('brief-a', 'beos', 0, 189, 60, 73),
    spec('brief-b', 'cosmos', 65, 189, 60, 73),
    spec('brief-c', 'codex', 130, 189, 60, 73),
  ], rules: [rule('lower', 0, 183)] },
  { id: 'features', title: 'ИНЖЕНЕРИЯ / МЕТОДЫ', slots: [
    spec('left', 'workflow', 0, 17, 92, 151, 1, 2),
    spec('right', 'reward', 98, 17, 92, 151, 1, 2),
    spec('lower-left', 'skills', 0, 180, 92, 82),
    spec('lower-right', 'data', 98, 180, 92, 82),
  ], rules: [rule('lower', 0, 174)] },
  { id: 'briefs', title: 'ПРАКТИКА / КОРОТКО', slots: [
    spec('one', 'quantization', 0, 17, 60, 118),
    spec('two', 'procurement', 65, 17, 60, 118),
    spec('three', 'heat', 130, 17, 60, 118),
    spec('four', 'coach', 0, 147, 60, 115),
    spec('five', 'squad', 65, 147, 60, 115),
    spec('six', 'skills', 130, 147, 60, 115),
  ], rules: [rule('lower', 0, 141)] },
];
const config = {
  ...prototypeConfig,
  bodyText: { ...prototypeConfig.bodyText, fontSize: pt(9.5), maxWordSpacing: 1.7, lineHeight: { value: 1.32, unit: 'em' }, paragraphSpacing: { value: 0.4, unit: 'em' } },
  headings: { ...prototypeConfig.headings, levels: [
    { level: 1, fontSize: pt(24), breakBefore: { enabled: false } },
    { level: 2, fontSize: pt(18), breakBefore: { enabled: false } },
    { level: 3, fontSize: pt(13), breakBefore: { enabled: false } },
  ] },
  paragraphStyles: [...prototypeConfig.paragraphStyles,
    { id: 'note', fontFamily: 'Arial', fontSize: pt(6.8), lineHeight: { value: 1.2, unit: 'em' }, color: { hex: '#555555', model: 'hex' }, marginTop: mm(1.5) }],
  footer: { ...prototypeConfig.footer, elements: prototypeConfig.footer.elements.map(e => e.id === 'footer-name' ? { ...e, content: 'THE AGENT TIMES / МАКЕТЫ / ТЕСТОВОЕ НАПОЛНЕНИЕ' } : e) },
};
function template(layout) {
  const front = layout.id === 'front';
  return { id: layout.id, frames: [
    ...(front ? [frame('masthead', 190, at(0, 1)), frame('issue', 190, at(0, 22))] : [frame('running', 190, at(0, 0))]),
    ...layout.slots.flatMap(s => [
      frame(`${s.id}-head`, s.width, at(s.x, s.y)),
      frame(`${s.id}-body`, s.width, at(0, 2, `#${s.id}-head`, 'below'), { columns: s.columns, columnGap: mm(4) }),
    ]),
  ], decoration: { elements: [...(front ? [rule('top', 0, 0), rule('mast-bottom', 0, 20), rule('meta-bottom', 0, 28)] : [rule('running-rule', 0, 9)]), ...layout.rules] } };
}
function markdown(layout, entries) {
  const header = layout.id === 'front' ? [slot('masthead', styled('masthead', 'THE AGENT TIMES')), slot('issue', styled('meta', '11 НОЯБРЯ 2026 / ПРОБНЫЙ МАКЕТ / AI · ИНЖЕНЕРИЯ · ИССЛЕДОВАНИЯ'))] : [slot('running', styled('meta', `THE AGENT TIMES / ${layout.title} / 11 НОЯБРЯ 2026`))];
  return `::::page{template="${layout.id}"}\n\n${[...header, ...layout.slots.flatMap(s => {
    const item = entries[s.id];
    return [slot(`${s.id}-head`, `${styled('label', item.label)}\n\n${'#'.repeat(s.level)} ${item.title}`),
      slot(`${s.id}-body`, `${normalize(item.body)}\n\n${item.note ? styled('note', item.note) + '\n\n' : ''}${styled('source', `Источник: [${item.source}](${item.url})`)}`)];
  })].join('\n\n')}\n\n::::\n`;
}
export function compose(layout, entries) {
  return buildDocument({ markdown: markdown(layout, entries) }, { ...config, pageTemplates: [template(layout)] });
}
const failures = doc => (doc.contentWarnings ?? []).filter(w => w.kind !== 'raggedLine');
function dimensions(doc, s) {
  const frames = doc.pages[0].composed.frames;
  const head = frames.find(f => f.name === `${s.id}-head`).rect;
  const body = frames.find(f => f.name === `${s.id}-body`).rect;
  const height = (body.y + body.height - head.y) * 25.4 / 96;
  return { height, headHeight: head.height * 25.4 / 96, gap: s.height - height };
}
function fits(doc, layout, reserve = 0) {
  return doc.pages.length === 1 && failures(doc).length === 0 && layout.slots.every(s => dimensions(doc, s).gap >= reserve);
}
async function pdf(name, doc) {
  assert.equal(failures(doc).length, 0, JSON.stringify(failures(doc)));
  const warnings = [];
  const bytes = await renderToPdf(doc, { fontProvider: async (family, weight, style) => {
    const font = fontBytes.get(`${family}|${weight >= 600 ? 700 : 400}|${style}`);
    assert(font, `Missing font ${family}`);
    return font;
  }, onWarning: w => warnings.push(w) });
  assert.deepEqual(warnings, []);
  await writeFile(`/output/${name}.pdf`, bytes);
}

export async function calibrate() {
  const fixtures = JSON.parse(await readFile(new URL('./layout-fixtures.json', import.meta.url), 'utf8'));
  const reports = [], samples = [], verification = [];
  for (const layout of layouts) {
    const entries = Object.fromEntries(layout.slots.map(s => [s.id, { ...fixtures.find(i => i.id === s.article), body: prefix(fixtures.find(i => i.id === s.article), 1) }]));
    const rows = [];
    for (const s of layout.slots) {
      const full = fixtures.find(i => i.id === s.article);
      const candidates = [];
      for (let n = 1; n <= sentences(full.body).length; n++) {
        const item = { ...full, body: prefix(full, n) };
        entries[s.id] = item;
        const doc = compose(layout, entries);
        const d = dimensions(doc, s);
        if (doc.pages.length === 1 && failures(doc).length === 0 && d.gap >= 3) candidates.push({ item, ...d });
      }
      assert(candidates.length, `No fitting copy: ${layout.id}/${s.id}`);
      const best = candidates.at(-1);
      entries[s.id] = best.item;
      rows.push({ slot: s.id, article: s.article, width: s.width, allocatedHeight: s.height, columns: s.columns, target: chars(best.item.body), measuredHeight: +best.height.toFixed(2), gap: +best.gap.toFixed(2), headHeight: +best.headHeight.toFixed(2), sentenceOptions: candidates.map(c => ({ chars: chars(c.item.body), gap: +c.gap.toFixed(2) })) });
    }
    const doc = compose(layout, entries);
    assert(fits(doc, layout, 3), `${layout.id}: sample does not fit`);
    samples.push(markdown(layout, entries));
    // Boundaries are empirical: probe different original articles at word boundaries.
    for (const row of rows) {
      const s = layout.slots.find(s => s.id === row.slot);
      const base = entries[s.id];
      const probes = [];
      for (const fixture of [fixtures.find(i => i.id === base.id), ...fixtures.filter(i => i.id !== base.id).sort((a, b) => b.body.length - a.body.length).slice(0, 2)]) {
        const text = normalize(fixture.body);
        const ends = Array.from(text.matchAll(/\S+/gu), m => m.index + m[0].length);
        const words = ends;
        const copy = n => text.slice(0, ends[n - 1]);
        let low = 1, high = words.length;
        const measure = n => {
          const item = { ...base, body: copy(n) };
          return dimensions(compose(layout, { ...entries, [s.id]: item }), s);
        };
        while (low < high) {
          const mid = Math.ceil((low + high) / 2);
          if (measure(mid).gap >= 5) low = mid; else high = mid - 1;
        }
        const upper = chars(copy(low));
        const maxDimension = measure(low);
        high = low; low = 1;
        while (low < high) {
          const mid = Math.floor((low + high) / 2);
          if (measure(mid).gap <= 22) high = mid; else low = mid + 1;
        }
        probes.push({ fixture: fixture.id, min: chars(copy(low)), max: upper, gapAtMax: +maxDimension.gap.toFixed(2), limitedBySource: maxDimension.gap > 10 });
      }
      row.probes = probes;
      row.min = Math.max(...probes.map(p => p.min));
      row.max = Math.min(...probes.map(p => p.max));
      row.rangeReliable = row.min <= row.max && !probes.some(p => p.limitedBySource);
      assert(row.rangeReliable, `No usable range: ${layout.id}/${s.id}`);
      row.requestTarget = Math.round((row.min + row.max) / 2);
    }
    for (const mode of ['minimum', 'maximum', 'long-headline']) {
      const testEntries = structuredClone(entries);
      for (const s of layout.slots) {
        const row = rows.find(r => r.slot === s.id);
        const original = fixtures.find(i => i.id === s.article);
        const words = Array.from(normalize(original.body).matchAll(/\S+/gu), m => m.index + m[0].length);
        if (mode === 'long-headline') testEntries[s.id].title += ': результаты и ограничения';
        let low = 1, high = words.length;
        const itemAt = n => ({ ...testEntries[s.id], body: normalize(original.body).slice(0, words[n - 1]) });
        while (low < high) {
          const mid = Math.ceil((low + high) / 2);
          const d = dimensions(compose(layout, { ...testEntries, [s.id]: itemAt(mid) }), s);
          if (d.gap >= (mode === 'minimum' ? 20 : 5)) low = mid; else high = mid - 1;
        }
        testEntries[s.id] = itemAt(low);
        const d = dimensions(compose(layout, testEntries), s);
        if (mode === 'long-headline') row.longHeadlineTest = { title: testEntries[s.id].title, chars: chars(testEntries[s.id].body), headHeight: +d.headHeight.toFixed(2), gap: +d.gap.toFixed(2) };
      }
      const checked = compose(layout, testEntries);
      assert(fits(checked, layout, 3), `${layout.id}/${mode}: boundary does not fit`);
      verification.push(markdown(layout, testEntries));
    }
    // Excess content must be detected rather than clipped or silently accepted.
    for (const s of layout.slots) {
      const overflowing = { ...entries, [s.id]: { ...entries[s.id], body: (entries[s.id].body + '\n\n').repeat(6) } };
      assert(!fits(compose(layout, overflowing), layout), `Overflow went undetected: ${s.id}`);
    }
    reports.push({ layout: layout.id, rows, warnings: doc.contentWarnings ?? [] });
  }
  const templates = layouts.map(template);
  const doc = buildDocument({ markdown: samples.join('\n') }, { ...config, pageTemplates: templates });
  assert.equal(doc.pages.length, 3);
  await pdf('calibrated-layouts', doc);
  const boundaryDoc = buildDocument({ markdown: verification.join('\n') }, { ...config, pageTemplates: templates });
  assert.equal(boundaryDoc.pages.length, 9);
  await pdf('calibrated-boundaries', boundaryDoc);
  await writeFile('/output/calibrated-layouts.md', samples.join('\n'));
  await writeFile('/output/calibration-report.json', JSON.stringify(reports, null, 2));
  console.log(JSON.stringify(reports.map(r => ({ layout: r.layout, slots: r.rows.map(r => ({ slot: r.slot, chars: r.target, gap: r.gap, min: r.min, max: r.max, reliable: r.rangeReliable })) })), null, 2));
}
await calibrate();
