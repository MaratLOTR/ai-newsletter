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
const below = (name, gap = 5, x = 0) => at(x, gap, `#${name}`, 'below');
const frame = (name, width, placement, extra = {}) => ({
  name, width: mm(width), height: 'auto', placement,
  fit: { shrinkText: false }, ...extra,
});
const band = (name, placement) => frame(name, 190, placement, {
  optional: true, growWith: 'children',
});
// Empty parent frames follow their children, so the next article starts
// below the taller side of an asymmetric composition, without fixed gaps.
const story = (name, width, placement, columns = 1, style) => [
  frame(name, width, placement, { optional: true, growWith: 'children' }),
  frame(`${name}-head`, width, at(0, 0, `#${name}`)),
  frame(`${name}-body`, width, below(`${name}-head`, 2), {
    columns, columnGap: mm(4), ...(style ? { style } : {}),
  }),
];
const rule = (id, placement, width = 190, thickness = 0.45, orientation = 'horizontal') => ({
  kind: 'rule', id, color: muted, thickness: pt(thickness), direction: orientation,
  placement: { ...placement, size: orientation === 'vertical'
    ? { height: { to: placement.anchor.to, edge: 'bottom' } } : { width: mm(width) } },
});
const navigation = () => frame('running', 190, at(0, 0));
const runningRule = () => rule('running-rule', at(0, 8));

export function editionConfig(base) {
  return {
    ...base,
    bodyText: { ...base.bodyText, fontSize: pt(9.1), lineHeight: em(1.34),
      paragraphSpacing: em(0.5), maxWordSpacing: 1.7 },
    headings: { ...base.headings,
      levels: [
        { level: 1, fontSize: pt(27), breakBefore: { enabled: false } },
        { level: 2, fontSize: pt(19), breakBefore: { enabled: false } },
        { level: 3, fontSize: pt(15), breakBefore: { enabled: false } },
        { level: 4, fontSize: pt(12), breakBefore: { enabled: false } },
      ],
    },
    headingStyles: [{ id: 'climate', fontSize: pt(33), numbered: false }],
    paragraphStyles: [
      ...base.paragraphStyles.filter(style => !['masthead', 'deck', 'quote', 'number'].includes(style.id)),
      { id: 'masthead', fontSize: pt(37), fontWeight: 700, lineHeight: em(1.04), textAlign: 'center' },
      { id: 'deck', fontSize: pt(10.2), lineHeight: em(1.28), textAlign: 'left', spaceBetween: mm(0) },
      { id: 'note', fontFamily: 'Arial', fontSize: pt(7.2), lineHeight: em(1.3), color: muted, textAlign: 'left', marginTop: mm(2) },
      { id: 'quote', fontSize: pt(17), italic: true, lineHeight: em(1.16), textAlign: 'left', color: accent },
      { id: 'number', fontSize: pt(43), lineHeight: em(1.03), textAlign: 'left', color: accent },
      { id: 'large-number', fontSize: pt(57), lineHeight: em(1.02), textAlign: 'left', color: ink },
      { id: 'climate-quote', fontSize: pt(23), italic: true, lineHeight: em(1.08), textAlign: 'left', color: accent },
      { id: 'joke', fontSize: pt(12), italic: true, lineHeight: em(1.3), textAlign: 'left' },
    ],
    calloutStyles: [
      { id: 'compact', backgroundEnabled: false,
        padding: { top: mm(0), right: mm(0), bottom: mm(0), left: mm(0) },
        body: { fontSize: pt(8.8), lineHeight: em(1.33) } },
      { id: 'wide', backgroundEnabled: false,
        padding: { top: mm(0), right: mm(0), bottom: mm(0), left: mm(0) },
        body: { fontSize: pt(9.5), lineHeight: em(1.4) } },
    ],
    footer: { elements: base.footer.elements.map(element => element.id === 'footer-name'
      ? { ...element, content: 'THE AGENT TIMES / 15 МАТЕРИАЛОВ / НОЯБРЬ 2026' } : element) },
    pageTemplates: [
      {
        id: 'edition-front',
        frames: [
          frame('masthead', 190, at(0, 1)), frame('issue', 190, at(0, 21)),
          band('front-top', at(0, 33)),
          ...story('workflow', 117, at(0, 0, '#front-top'), 2),
          ...story('memory', 65, at(125, 0, '#front-top'), 1, 'compact'),
          frame('front-quote', 117, below('workflow', 7)),
          frame('front-index', 117, below('front-quote', 7)),
        ],
        decoration: { elements: [
          rule('mast-top', at(0, 0), 190, 1.1), rule('mast-bottom', at(0, 19.5), 190, 0.8),
          rule('issue-bottom', at(0, 27), 190, 1.1),
          rule('sidebar-rule', at(121, 1, '#front-top'), 162, 0.35, 'vertical'),
          rule('index-rule', at(0, -3, '#front-index'), 117, 0.8),
        ] },
      },
      {
        id: 'edition-lab',
        frames: [
          navigation(), band('robot-band', at(0, 15)),
          ...story('robot', 190, at(0, 0, '#robot-band'), 3, 'compact')
            .map(item => item.name === 'robot-head' ? { ...item, width: mm(128) } : item),
          frame('robot-fact', 52, at(138, 2, '#robot-band')),
          ...story('reward', 190, below('robot-band', 9), 3, 'compact'),
        ],
        decoration: { elements: [
          runningRule(), rule('reward-rule', at(0, -4, '#reward'), 190, 1),
          rule('fact-rule', at(-4, 0, '#robot-fact'), 108, 0.4, 'vertical'),
        ] },
      },
      {
        id: 'edition-methods',
        frames: [
          navigation(), frame('methods-title', 190, at(0, 15)),
          band('archive-band', below('methods-title', 6)),
          ...story('skills', 92, at(0, 0, '#archive-band')),
          ...story('data', 92, at(98, 0, '#archive-band')),
          frame('methods-note', 190, below('archive-band', 10)),
        ],
        decoration: { elements: [
          runningRule(), rule('archive-separator', at(95, 0, '#archive-band'), 120, 0.35, 'vertical'),
          rule('methods-note-rule', at(0, -4, '#methods-note'), 190, 1),
        ] },
      },
      {
        id: 'edition-models',
        frames: [
          navigation(), ...story('quantization', 190, at(0, 15), 2, 'wide'),
          ...story('cosmos', 190, below('quantization', 10), 2, 'wide'),
        ],
        decoration: { elements: [
          runningRule(), rule('cosmos-rule', at(0, -4, '#cosmos'), 190, 1),
        ] },
      },
      {
        id: 'edition-practice',
        frames: [
          navigation(), band('procurement-band', at(0, 15)),
          ...story('procurement', 126, at(0, 0, '#procurement-band'), 2),
          frame('procurement-facts', 54, at(136, 2, '#procurement-band')),
          ...story('beos', 190, below('procurement-band', 10), 2, 'wide'),
        ],
        decoration: { elements: [
          runningRule(), rule('beos-rule', at(0, -4, '#beos'), 190, 1),
          rule('procurement-rule', at(-5, 0, '#procurement-facts'), 150, 0.4, 'vertical'),
        ] },
      },
      {
        id: 'edition-world',
        frames: [
          navigation(), band('world-top', at(0, 15)),
          ...story('heat', 124, at(0, 0, '#world-top'), 2),
          ...story('codex', 58, at(132, 0, '#world-top'), 1, 'compact'),
          frame('heat-fact', 124, below('heat', 7)),
        ],
        decoration: { elements: [
          runningRule(), rule('codex-rule', at(128, 0, '#world-top'), 155, 0.35, 'vertical'),
        ] },
      },
      {
        id: 'edition-sport',
        frames: [
          navigation(), frame('sport-title', 190, at(0, 15)),
          band('sport-band', below('sport-title', 6)),
          ...story('coach', 92, at(0, 0, '#sport-band'), 1, 'wide'),
          ...story('squad', 92, at(98, 0, '#sport-band'), 1, 'wide'),
          frame('sport-fact', 190, below('sport-band', 9)),
          frame('joke', 190, below('sport-fact', 8)),
        ],
        decoration: { elements: [
          runningRule(), rule('sport-separator', at(95, 0, '#sport-band'), 145, 0.35, 'vertical'),
          rule('sport-fact-rule', at(0, -4, '#sport-fact'), 190, 0.8),
          rule('joke-rule', at(0, -3, '#joke'), 190, 0.4),
        ] },
      },
    ],
  };
}
