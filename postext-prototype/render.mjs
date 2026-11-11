import { readFile, writeFile, rename } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';
import { fontBytes } from './metrics.mjs';
import { buildDocument } from 'postext';
import { renderToPdf } from 'postext-pdf';

const mm = value => ({ value, unit: 'mm' });
const pt = value => ({ value, unit: 'pt' });
const em = value => ({ value, unit: 'em' });
const color = hex => ({ hex, model: 'hex' });
const ink = color('#191919');
const muted = color('#555555');
const accent = color('#963f32');
const at = (x, y, to = 'container', edge = 'top-left') => ({
  anchor: { to, edge }, offset: { x: mm(x), y: mm(y) },
});
const frame = (name, x, y, width, extra = {}) => ({
  name, width: mm(width), height: 'auto', placement: at(x, y),
  fit: { shrinkText: false }, ...extra,
});
const rule = (id, x, y, width, thickness = 0.4, to = 'container') => ({
  kind: 'rule', id, color: muted, thickness: pt(thickness),
  placement: { ...at(x, y, to), size: { width: mm(width) } },
});
export const prototypeConfig = {
  locale: 'ru',
  page: {
    sizePreset: 'custom', width: mm(210), height: mm(297), dpi: 96,
    margins: { top: mm(9), bottom: mm(15), left: mm(10), right: mm(10) },
  },
  layout: { layoutType: 'multiple', columnCount: 3, gutterWidth: mm(4) },
  header: { elements: [] },
  bodyText: {
    fontFamily: 'Georgia', fontSize: pt(9.2), lineHeight: em(1.36),
    textAlign: 'justify', color: ink, paragraphSpacing: em(0.55),
    firstLineIndent: mm(0),
    hyphenation: { enabled: false },
  },
  headings: {
    fontFamily: 'Georgia', color: ink, fontWeight: 700, textAlign: 'left',
    lineHeight: em(1.06), marginTop: mm(0), marginBottom: mm(2.3),
    keepWithNext: true, snapToGrid: false,
    balancing: { enabled: false },
    levels: [
      { level: 1, fontSize: pt(25), breakBefore: { enabled: false } },
      { level: 2, fontSize: pt(15.5), breakBefore: { enabled: false } },
      { level: 3, fontSize: pt(12), breakBefore: { enabled: false } },
    ],
  },
  paragraphStyles: [
    { id: 'masthead', fontSize: pt(37), fontWeight: 700, textAlign: 'center', lineHeight: em(1.08), marginBottom: mm(0) },
    { id: 'meta', fontFamily: 'Arial', fontSize: pt(7), lineHeight: em(1.2), color: muted, textAlign: 'left', firstLineIndent: mm(0) },
    { id: 'label', fontFamily: 'Arial', fontSize: pt(7.2), fontWeight: 700, color: accent, textAlign: 'left', marginBottom: mm(2), firstLineIndent: mm(0) },
    { id: 'deck', fontSize: pt(10.7), lineHeight: em(1.3), textAlign: 'left', marginBottom: mm(2) },
    { id: 'source', fontFamily: 'Arial', fontSize: pt(6.6), color: muted, textAlign: 'left', marginTop: mm(1.5) },
    { id: 'quote', fontSize: pt(18), italic: true, lineHeight: em(1.14), textAlign: 'left', color: accent },
    { id: 'number', fontSize: pt(26), lineHeight: em(1), color: accent, textAlign: 'left' },
  ],
  calloutStyles: [{
    id: 'analysis-body', backgroundEnabled: false,
    padding: { top: mm(0), right: mm(0), bottom: mm(0), left: mm(0) },
    body: { fontSize: pt(10.4), lineHeight: em(1.43) },
  }],
  footer: { elements: [
    rule('footer-rule', 0, 0, 190),
    { kind: 'text', id: 'footer-name', content: 'THE AGENT TIMES  /  № 2026-W39',
      fontFamily: 'Arial', fontSize: pt(7), color: muted, align: 'left',
      placement: { ...at(0, 2), size: { width: mm(190) } } },
    { kind: 'text', id: 'folio', content: '{pageNumber}',
      fontFamily: 'Arial', fontSize: pt(7), color: muted, align: 'right',
      placement: { ...at(0, 2), size: { width: mm(190) } } },
  ] },
  pageTemplates: [
    {
      id: 'front',
      frames: [
        frame('masthead', 0, 1, 190), frame('issue', 0, 21, 190),
        frame('lead-title', 0, 32, 124),
        frame('lead-body', 0, 2, 124, {
          placement: at(0, 2, '#lead-title', 'below'),
          columns: 2, columnGap: mm(4),
        }),
        frame('sidebar', 130, 32, 60),
        frame('brief-left', 0, 219, 92),
        frame('brief-right', 98, 219, 92),
      ],
      decoration: { elements: [
        rule('mast-top', 0, 0, 190, 1.1), rule('mast-bottom', 0, 19.5, 190, 0.7),
        rule('issue-bottom', 0, 27, 190, 1.1), rule('brief-rule', 0, 214, 190, 0.8),
      ] },
    },
    {
      id: 'analysis',
      frames: [
        frame('running', 0, 0, 190), frame('title', 0, 13, 190),
        frame('intro', 0, 2, 190, { placement: at(0, 2, '#title', 'below') }),
        frame('body', 0, 5, 190, {
          placement: at(0, 5, '#intro', 'below'),
          columns: 3, columnGap: mm(4), style: 'analysis-body',
        }),
        frame('conclusion', 0, 7, 190, { placement: at(0, 7, '#body', 'below') }),
        ...['one', 'two', 'three'].map((name, index) =>
          frame(`lever-${name}`, index * 65, 10, 60, {
            placement: at(index * 65, 10, '#conclusion', 'below'),
          })),
      ],
      decoration: { elements: [
        rule('running-rule', 0, 8, 190),
        rule('conclusion-rule', 0, -3, 190, 1.1, '#conclusion'),
        rule('levers-rule', 0, -3, 190, 0.4, '#lever-one'),
      ] },
    },
  ],
};

export async function render(args = process.argv.slice(2)) {
  const automatic = args[0] === '--auto';
  const edition = args[0] === '--edition';
  const autoResult = automatic ? (await import('./automatic.mjs')).buildAutomatic(
    JSON.parse(await readFile(args[1] ?? '/input/latest.json', 'utf8')), prototypeConfig,
  ) : undefined;
  const config = autoResult?.config ?? (edition ? (await import('./edition.mjs')).editionConfig(prototypeConfig) : prototypeConfig);
  const input = edition ? new URL('./edition.md', import.meta.url)
    : args[0] ?? new URL('./issue.md', import.meta.url);
  const outputName = automatic ? 'agent-times-auto' : edition ? 'agent-times-15' : 'postext-prototype';
  const reportName = automatic ? 'auto-report' : edition ? 'edition-report' : 'layout-report';
  const articleCount = autoResult?.issue.items.length ?? (edition ? 15 : undefined);
  const metadata = autoResult ? { issueId: autoResult.issue.issue_id, generatedAt: autoResult.issue.generated_at,
    runStats: autoResult.issue.run_stats, plan: autoResult.plan } : {};
  const markdown = autoResult?.markdown ?? await readFile(input, 'utf8');
  if (edition) {
    const sources = [...markdown.matchAll(/^Источник: \[[^\]]+\]\((https?:\/\/[^)]+)\)$/gm)].map(match => match[1]);
    assert.equal(sources.length, 15, 'Edition must contain exactly 15 sourced articles');
    assert.equal(new Set(sources).size, 15, 'Edition sources must identify 15 distinct materials');
  }
  assert(fontBytes.get('Georgia|400|normal').length > 1000);
  const doc = autoResult?.doc ?? buildDocument({ markdown, metadata: { title: 'THE AGENT TIMES', author: 'Редакция' } }, config);
  assert(doc.pages.length > 0 && doc.pages.length <= (automatic ? 64 : 9), `Unexpected page count: ${doc.pages.length}`);
  const layoutFailures = (doc.contentWarnings ?? []).filter(warning =>
    ['frameOverflow', 'frameCovered', 'frameOutsideArea', 'slotUnknown', 'slotEmpty',
      'fontFallback', 'designTextTruncated', 'unknownConfigValue'].includes(warning.kind));
  await writeFile(`/output/${reportName}.json`, JSON.stringify({
    ...metadata, pages: doc.pages.length, articleCount, contentWarnings: doc.contentWarnings,
    pageSummaries: doc.pages.map(page => ({ composed: page.composed })),
  }, null, 2));
  assert.deepEqual(layoutFailures, [], 'Layout has clipping, overlap, missing content or invalid settings');
  const pdfWarnings = [];
  const bytes = await renderToPdf(doc, {
    fontProvider: async (family, weight, style) => {
      const key = `${family}|${weight >= 600 ? 700 : 400}|${style}`;
      const font = fontBytes.get(key);
      if (!font) throw new Error(`No local font: ${key}`);
      return font;
    },
    onWarning: warning => pdfWarnings.push(warning),
  });
  assert.deepEqual(pdfWarnings, [], 'PDF has missing glyphs, fonts or other rendering warnings');
  await writeFile(`/output/${outputName}.tmp.pdf`, bytes);
  await rename(`/output/${outputName}.tmp.pdf`, `/output/${outputName}.pdf`);
  if (automatic) await writeFile('/output/agent-times-auto.md', markdown);
  await writeFile(`/output/${reportName}.json`, JSON.stringify({
    ...metadata, pages: doc.pages.length, articleCount, contentWarnings: doc.contentWarnings,
    pdfWarnings, pageSummaries: doc.pages.map(page => ({
      width: page.width, height: page.height, composed: page.composed,
    })),
  }, null, 2));
  console.log(JSON.stringify({ pages: doc.pages.length, articleCount, bytes: bytes.length,
    ...(autoResult ? { compositions: autoResult.plan.map(page => page.composition) } : {}),
    warningCounts: (doc.contentWarnings ?? []).reduce((counts, warning) => {
      counts[warning.kind] = (counts[warning.kind] ?? 0) + 1;
      return counts;
    }, {}), pdfWarnings }, null, 2));
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await render();
