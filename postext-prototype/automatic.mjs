import assert from 'node:assert/strict';
import { buildDocument } from 'postext';
import { editionConfig } from './edition.mjs';

const mm = value => ({ value, unit: 'mm' });
const pt = value => ({ value, unit: 'pt' });
const at = (x, y, to = 'container', edge = 'top-left') => ({
  anchor: { to, edge }, offset: { x: mm(x), y: mm(y) },
});
const below = (name, gap = 6) => at(0, gap, `#${name}`, 'below');
const frame = (name, width, placement, extra = {}) => ({
  name, width: mm(width), height: 'auto', placement,
  fit: { shrinkText: false }, ...extra,
});
const rule = (id, placement, width = 190, direction = 'horizontal') => ({
  kind: 'rule', id, direction, color: { model: 'hex', hex: '#555555' }, thickness: pt(0.4),
  placement: { ...placement, size: direction === 'vertical'
    ? { height: { to: placement.anchor.to, edge: 'bottom' } } : { width: mm(width) } },
});
const names = {
  research: 'ИССЛЕДОВАНИЯ', engineering: 'ИНЖЕНЕРИЯ', news: 'ТЕХНОЛОГИИ',
  salavat: 'САЛАВАТ ЮЛАЕВ', tottenham: 'ТОТТЕНХЭМ', interesting: 'ЛЮБОПЫТНОЕ', humor: 'ЮМОР',
};
const group = item => item.section_group ?? (['research', 'engineering', 'news'].includes(item.section) ? 'tech' : item.section);
const isHumor = item => (item?.section_genre ?? item?.section) === 'humor';
const sectionLabel = item => item.section_label || names[item.section] || 'МАТЕРИАЛЫ';

// Feed text is data: escape Postext directives, math and inline markup.
export function plain(value) {
  return String(value ?? '').normalize('NFC')
    .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '')
    .replace(/\s+/g, ' ').trim()
    .replace(/[–—‑]/g, '-').replaceAll('₽', 'руб.').replaceAll('→', '->')
    .replaceAll('←', '<-').replaceAll('−', '-').replaceAll('…', '...')
    .replace(/:([a-z][\w-]*)(?=[\[{])/gi, ': $1')
    .replace(/^(?=:{3,}|#{1,6}\s)/, '«')
    .replace(/[*_^~+`@$]/g, '\\$&');
}

function paragraphs(value) {
  const sentences = String(value ?? '').trim().split(/(?<=[.!?])\s+(?=[А-ЯЁA-Z«])/u);
  const result = [];
  let current = '';
  for (const sentence of sentences) {
    if (current && current.length + sentence.length > 420) {
      result.push(plain(current));
      current = '';
    }
    current += `${current ? ' ' : ''}${sentence}`;
  }
  if (current) result.push(plain(current));
  return result.join('\n\n');
}

const styled = (style, text) => `:::paragraphs{style="${style}"}\n${plain(text)}\n:::`;
const slot = (name, text) => `:::frame{slot="${name}"}\n${text}\n:::`;

export function validateInput(issue) {
  assert(issue && typeof issue === 'object', 'Issue must be an object');
  assert(/^[A-Za-z0-9_-]{1,64}$/.test(issue.issue_id), 'Invalid issue identifier');
  assert(Array.isArray(issue.items) && issue.items.length >= 1 && issue.items.length <= 15,
    'Expected 1–15 prepared articles; an empty issue must not replace the previous PDF');
  const ids = new Set();
  const sources = new Set();
  for (const item of issue.items) {
    assert(typeof item.id === 'string' && item.id && !ids.has(item.id), 'Missing or duplicate article id');
    assert(typeof item.headline_ru === 'string' && item.headline_ru.trim(), 'Missing Russian headline');
    assert(typeof item.summary_ru === 'string' && item.summary_ru.trim(), 'Missing Russian article text');
    assert(item.headline_ru.length <= 1000 && item.summary_ru.length <= 100000, 'Article exceeds layout limits');
    const url = new URL(item.source_url);
    assert(['http:', 'https:'].includes(url.protocol) && !url.username && !url.password, 'Invalid source URL');
    assert(!sources.has(url.href), 'Duplicate source article');
    ids.add(item.id);
    sources.add(url.href);
  }
  assert(Number.isFinite(Date.parse(issue.generated_at)), 'Issue needs a valid generation timestamp');
  return issue;
}

function source(item) {
  const url = new URL(item.source_url);
  for (const key of [...url.searchParams.keys()]) if (key.startsWith('utm_')) url.searchParams.delete(key);
  const label = item.source_name || url.hostname;
  const safeUrl = url.href.replaceAll('(', '%28').replaceAll(')', '%29');
  const safeLabel = plain(label).replace(/[\[\]\\]/g, '');
  return `:::paragraphs{style="source"}\nИсточник: [${safeLabel}](${safeUrl})\n:::`;
}

function copy(item, index, cover, width = 190) {
  const title = item.headline_ru.trim();
  const level = cover && index === 0 ? 1 : width < 70 || title.length > 90 ? 3 : 2;
  const label = item.satire ? `${item.section_short_label || sectionLabel(item)} / САТИРА` : sectionLabel(item);
  const head = [styled('label', label), `${'#'.repeat(level)} ${plain(title)}`];
  if (item.deck_ru && !isHumor(item) && width >= 70) head.push(styled('deck', item.deck_ru));
  let body = paragraphs(item.summary_ru);
  if (!isHumor(item) && item.limitations_ru?.[0]) body += `\n\n${styled('note', item.limitations_ru[0])}`;
  body += `\n\n${source(item)}`;
  return [slot(`a${index}-head`, head.join('\n\n')), slot(`a${index}-body`, body)];
}

function articleFrames(index, width, placement, columns = 1) {
  const name = `a${index}`;
  return [
    frame(name, width, placement, { optional: true, growWith: 'children' }),
    frame(`${name}-head`, width, at(0, 0, `#${name}`)),
    frame(`${name}-body`, width, below(`${name}-head`, 2), { columns, columnGap: mm(4) }),
  ];
}

function candidate(items, kind, cover, date, issueId, topics, includeContext = true) {
  if (kind === 'asymmetric' && !cover && items[1].summary_ru.length > items[0].summary_ru.length) {
    items = [items[1], items[0]];
  }
  const top = cover ? 33 : 15;
  const frames = cover
    ? [frame('masthead', 190, at(0, 1)), frame('issue', 190, at(0, 21))]
    : [frame('running', 190, at(0, 0))];
  const elements = cover ? [rule('top', at(0, 0)), rule('mast-bottom', at(0, 19.5)), rule('meta-bottom', at(0, 27))]
    : [rule('running-rule', at(0, 8))];
  const content = cover
    ? [slot('masthead', styled('masthead', 'THE AGENT TIMES')),
      slot('issue', styled('meta', `${date} / № ${issueId} / ${topics}`))]
    : [slot('running', styled('meta', `THE AGENT TIMES / ${[...new Set(items.map(sectionLabel))].join(' · ')} / ${date}`))];
  const widths = [];

  if (kind === 'four-up') {
    frames.push(frame('upper', 190, at(0, top), { optional: true, growWith: 'children' }));
    for (let index = 0; index < 3; index++) {
      frames.push(...articleFrames(index, 60, at(index * 65, 0, '#upper')));
      widths[index] = 60;
      if (index) elements.push(rule(`vertical-${index}`, at(index * 65 - 2.5, 0, '#upper'), 0, 'vertical'));
    }
    frames.push(...articleFrames(3, 190, below('upper', 7)));
    elements.push(rule('brief-rule', at(0, -3, '#a3')));
  } else if (['asymmetric', 'parallel', 'triple', 'mosaic'].includes(kind)) {
    const balanced = kind === 'parallel' || kind === 'mosaic';
    const left = balanced ? 92 : 124;
    const rightX = balanced ? 98 : 132;
    const right = 190 - rightX;
    widths[0] = left;
    widths[1] = right;
    frames.push(frame('upper', 190, at(0, top), { optional: true, growWith: 'children' }),
      ...articleFrames(0, left, at(0, 0, '#upper'), balanced ? 1 : 2),
      ...articleFrames(1, right, at(rightX, 0, '#upper')));
    elements.push(rule('vertical', at(rightX - 4, 0, '#upper'), 0, 'vertical'));
    if (kind === 'triple' || kind === 'mosaic') {
      frames.push(...articleFrames(2, 190, below('upper', 9), isHumor(items[2]) ? 1 : 2));
      elements.push(rule('lower-rule', at(0, -4, '#a2')));
    }
  } else if (kind === 'stacked') {
    items.forEach((item, index) => {
      frames.push(...articleFrames(index, 190, index ? below(`a${index - 1}`, 9) : at(0, top),
        isHumor(item) ? 1 : 2));
      if (index) elements.push(rule(`article-rule-${index}`, at(0, -4, `#a${index}`)));
    });
  } else {
    frames.push(...articleFrames(0, 190, at(0, top), 2));
    if (includeContext && items[0].why_it_matters_ru && !isHumor(items[0])) {
      frames.push(frame('context', 190, below('a0', 9), { columns: 2, columnGap: mm(4) }));
      content.push(slot('context', `${styled('label', 'ЧТО ЭТО МЕНЯЕТ')}\n\n${paragraphs(items[0].why_it_matters_ru)}`));
      elements.push(rule('context-rule', at(0, -4, '#context')));
    }
  }
  items.forEach((item, index) => content.push(...copy(item, index, cover, widths[index])));
  return { template: { id: 'probe', frames, decoration: { elements } }, content: content.join('\n\n'), kind, items };
}

const fatalWarnings = doc => (doc.contentWarnings ?? []).filter(w => w.kind !== 'raggedLine');
const pageMarkdown = (template, content) => `::::page{template="${template}"}\n${content}\n::::\n`;

export function buildAutomatic(rawIssue, base) {
  const issue = validateInput(rawIssue);
  const date = new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Asia/Yekaterinburg' })
    .format(new Date(issue.generated_at)).toUpperCase();
  const config = editionConfig(base);
  config.footer.elements = config.footer.elements.map(element => element.id === 'footer-name'
    ? { ...element, content: `THE AGENT TIMES / № ${plain(issue.issue_id)} / ${issue.items.length} МАТЕРИАЛОВ` } : element);
  const order = [...new Set([...Object.keys(issue.run_stats?.section_targets ?? {}), ...issue.items.map(group)])];
  const topics = [...new Set(issue.items.map(item => item.section_short_label || sectionLabel(item)))].join(' · ').slice(0, 60);
  const remaining = [...issue.items].sort((a, b) => order.indexOf(group(a)) - order.indexOf(group(b)));
  const pages = [];
  while (remaining.length) {
    const cover = pages.length === 0;
    const sameGroup = remaining.findIndex(item => group(item) !== group(remaining[0]));
    let available = sameGroup < 0 ? remaining.length : sameGroup;
    if (isHumor(remaining[available]) && available + 1 === remaining.length) available++;
    // Avoid dedicating most of a page to the final lone sports story when
    // the remaining short section and joke can share a newspaper page.
    if (available === 1 && remaining.length <= 4) available = remaining.length;
    const options = [];
    const maxCount = available === 4 && isHumor(remaining[3]) ? 4 : Math.min(3, available);
    for (let count = maxCount; count >= 1; count--) {
      const kinds = count === 4 ? ['four-up'] : count === 3 ? ['triple', 'mosaic', 'stacked'] : count === 2
        ? ['asymmetric', 'parallel', 'stacked'] : ['feature'];
      for (const kind of kinds) {
        const option = candidate(remaining.slice(0, count), kind, cover, date, issue.issue_id, topics);
        const probeConfig = { ...config, pageTemplates: [option.template] };
        const doc = buildDocument({ markdown: pageMarkdown('probe', option.content) }, probeConfig);
        if (doc.pages.length !== 1 || fatalWarnings(doc).length) continue;
        const laidFrames = doc.pages[0].composed.frames;
        if (laidFrames.some(f => /^a\d-head$/.test(f.name)
          && f.rect.height / 96 * 25.4 > 60)) continue;
        const articleRects = laidFrames.filter(f => /^a\d$/.test(f.name)).map(f => f.rect);
        const bounds = laidFrames.map(f => f.rect.y + f.rect.height);
        const bottomMm = Math.max(...bounds) / 96 * 25.4;
        const ends = articleRects.map(rect => (rect.y + rect.height) / 96 * 25.4);
        const imbalance = ['asymmetric', 'parallel', 'triple', 'mosaic'].includes(kind)
          ? Math.max(...ends.slice(0, 2)) - Math.min(...ends.slice(0, 2)) : 0;
        const area = articleRects.reduce((sum, rect) => sum + rect.width * rect.height, 0);
        const density = area / ((190 * 96 / 25.4) * (273 * 96 / 25.4));
        const uses = pages.filter(page => page.kind === kind).length;
        const variety = uses ? -45 * uses : 30;
        // Keep whole articles at one readable body size; choose among measured
        // editorial arrangements rather than shrinking text to fill a box.
        option.score = count * 1000 + density * 100 + bottomMm * 0.2 - imbalance + variety;
        options.push(option);
      }
    }
    if (!options.length) {
      const option = candidate([remaining[0]], 'feature', cover, date, issue.issue_id, topics, false);
      option.template.frames = option.template.frames.map(f => f.name === 'a0-body'
        ? { ...f, overflow: { continueIn: 'template:auto-continuation', mark: 'Продолжение на стр. {page}', fromMark: 'Продолжение со стр. {page}' } } : f);
      options.push(option);
    }
    options.sort((a, b) => (b.score ?? -Infinity) - (a.score ?? -Infinity));
    const selected = options[0];
    selected.template.id = `auto-${pages.length}`;
    pages.push(selected);
    remaining.splice(0, selected.items.length);
  }
  config.pageTemplates = [
    ...pages.map(page => page.template),
    { id: 'auto-continuation', frames: [frame('a0-body', 190, at(0, 0), {
      height: 'fill', flow: true, columns: 2, columnGap: mm(4),
      overflow: { continueIn: 'next-page', mark: 'Продолжение на стр. {page}', fromMark: 'Продолжение со стр. {page}' },
    })] },
  ];
  const markdown = pages.map(page => pageMarkdown(page.template.id, page.content)).join('\n');
  const doc = buildDocument({ markdown, metadata: { title: 'THE AGENT TIMES', author: 'Редакция' } }, config);
  assert.deepEqual(fatalWarnings(doc), [], 'Automatic layout has clipping, overlap or invalid settings');
  return { config, markdown, doc, issue, plan: pages.map(page => ({
    template: page.template.id, composition: page.kind, articleIds: page.items.map(item => item.id),
  })) };
}
