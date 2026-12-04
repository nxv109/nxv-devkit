import type { Finding } from './ui-audit-report';

// Runs inside the page through page.evaluate, so it must not use anything defined outside it.
// Colors are resolved through a 1×1 canvas so oklch(), color() and named colors all work.
export function pageContrastCheck(): Finding[] {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 1;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  if (!ctx) return [];
  const cache = new Map<string, number[]>();
  const rgba = (value: string) => {
    let color = cache.get(value);
    if (!color) {
      ctx.clearRect(0, 0, 1, 1);
      ctx.fillStyle = value;
      ctx.fillRect(0, 0, 1, 1);
      const [r, g, b, a] = Array.from(ctx.getImageData(0, 0, 1, 1).data);
      color = [r, g, b, a / 255];
      cache.set(value, color);
    }
    return color;
  };
  const blend = (top: number[], base: number[]) => [0, 1, 2].map((i) => top[i] * top[3] + base[i] * (1 - top[3]));
  const backgroundOf = (el: Element) => {
    const layers: number[][] = [];
    for (let node: Element | null = el; node; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (style.backgroundImage !== 'none') return null;
      const color = rgba(style.backgroundColor);
      if (color[3] > 0) layers.push(color);
      if (color[3] >= 1) break;
    }
    const canvasColor = getComputedStyle(document.documentElement).colorScheme.includes('dark') ? [18, 18, 18] : [255, 255, 255];
    return layers.reverse().reduce((base, layer) => blend(layer, base), canvasColor);
  };
  const opacityOf = (el: Element) => {
    let opacity = 1;
    for (let node: Element | null = el; node; node = node.parentElement) opacity *= Number(getComputedStyle(node).opacity);
    return opacity;
  };
  const luminance = (rgb: number[]) => {
    const [r, g, b] = rgb.map((v) => {
      const c = v / 255;
      return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const ratio = (a: number[], b: number[]) => {
    const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
    return (hi + 0.05) / (lo + 0.05);
  };
  const describe = (el: Element) => {
    const classes = typeof el.className === 'string' ? el.className.trim().split(/\s+/).filter(Boolean) : [];
    return `${el.tagName.toLowerCase()}${classes.slice(0, 2).map((c) => `.${c}`).join('')}`.slice(0, 60);
  };

  const textElements = new Set<Element>();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node && textElements.size < 200; node = walker.nextNode()) {
    const parent = node.parentElement;
    if (!parent || !node.nodeValue?.trim() || ['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(parent.tagName)) continue;
    // Disabled controls are exempt from WCAG 1.4.3.
    if (parent.closest(':disabled, [aria-disabled="true"], [aria-hidden="true"]')) continue;
    const box = parent.getBoundingClientRect();
    const style = getComputedStyle(parent);
    if (box.width > 1 && box.height > 1 && style.visibility !== 'hidden' && opacityOf(parent) > 0.1) textElements.add(parent);
  }

  const failing: string[] = [];
  let notJudged = 0;
  for (const el of textElements) {
    const style = getComputedStyle(el);
    const background = backgroundOf(el);
    if (!background) {
      notJudged++;
      continue;
    }
    const [r, g, b, a] = rgba(style.color);
    const value = ratio(blend([r, g, b, a * opacityOf(el)], background), background);
    const size = parseFloat(style.fontSize);
    const large = size >= 24 || (size >= 18.66 && Number(style.fontWeight) >= 700);
    if (value < (large ? 3 : 4.5) - 0.05) failing.push(`${describe(el)} ${value.toFixed(1)}:1`);
  }

  const findings: Finding[] = [];
  if (failing.length) {
    findings.push({
      severity: 'medium',
      check: 'contrast',
      message: `~${failing.length} of the first ${textElements.size} text elements are below AA contrast (WCAG 1.4.3, approximate).`,
      detail: failing.slice(0, 3).join(', '),
    });
  }
  if (notJudged) {
    findings.push({ severity: 'low', check: 'contrast', message: `${notJudged} text elements sit on an image or gradient and were not judged; check them on the screenshot.` });
  }
  return findings;
}
