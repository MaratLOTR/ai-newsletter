import { readFileSync } from 'node:fs';
import fontkit from '@pdf-lib/fontkit';

const faces = new Map();
export const fontBytes = new Map();
for (const family of ['Georgia', 'Arial']) {
  for (const [suffix, weight, style] of [
    ['Regular', 400, 'normal'], ['Bold', 700, 'normal'],
    ['Italic', 400, 'italic'], ['BoldItalic', 700, 'italic'],
  ]) {
    const key = `${family}|${weight}|${style}`;
    const bytes = readFileSync(new URL(`./fonts/${family}-${suffix}.ttf`, import.meta.url));
    fontBytes.set(key, bytes);
    faces.set(key, fontkit.create(bytes));
  }
}

// Node has no browser canvas. Measure with the same fontkit and font files
// that postext-pdf uses for embedding; this adapter only measures text.
globalThis.OffscreenCanvas = class {
  getContext() {
    return {
      font: '12px Georgia', lang: 'ru', direction: 'ltr', letterSpacing: '0px',
      measureText(text) {
        const match = this.font.match(/^(.*?)\s*(\d+(?:\.\d+)?)px\s+(.+)$/);
        if (!match) throw new Error(`Unsupported font shorthand: ${this.font}`);
        const [, prefix, size, list] = match;
        const family = list.split(',')[0].trim().replace(/["']/g, '');
        const weight = /bold|[6-9]00/.test(prefix) ? 700 : 400;
        const style = /italic|oblique/.test(prefix) ? 'italic' : 'normal';
        const face = faces.get(`${family}|${weight}|${style}`);
        if (!face) throw new Error(`Missing local font: ${this.font}`);
        const scale = Number(size) / face.unitsPerEm;
        const run = face.layout(String(text));
        const width = run.positions.reduce((sum, p) => sum + p.xAdvance, 0) * scale
          + Array.from(String(text)).length * parseFloat(this.letterSpacing);
        return {
          width, actualBoundingBoxLeft: 0, actualBoundingBoxRight: width,
          actualBoundingBoxAscent: face.ascent * scale,
          actualBoundingBoxDescent: -face.descent * scale,
          fontBoundingBoxAscent: face.ascent * scale,
          fontBoundingBoxDescent: -face.descent * scale,
        };
      },
    };
  }
};
