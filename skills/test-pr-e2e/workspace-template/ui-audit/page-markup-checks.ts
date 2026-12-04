import type { Finding, Severity } from './ui-audit-report';

// Runs inside the page through page.evaluate, so it must not use anything defined outside it.
export function pageMarkupChecks(): Finding[] {
  const findings: Finding[] = [];
  const push = (severity: Severity, check: string, message: string, detail?: string) =>
    findings.push({ severity, check, message, detail });
  const describe = (el: Element) => {
    const id = el.id ? `#${el.id}` : '';
    const classes = typeof el.className === 'string' ? el.className.trim().split(/\s+/).filter(Boolean) : [];
    return `${el.tagName.toLowerCase()}${id}${classes.slice(0, 2).map((c) => `.${c}`).join('')}`.slice(0, 80);
  };
  const sample = (els: Element[]) => els.slice(0, 3).map(describe).join(', ');
  const hiddenFromAT = (el: Element) => !!el.closest('[aria-hidden="true"], [inert]');
  const shown = (el: Element) => {
    const box = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    return box.width > 1 && box.height > 1 && style.visibility !== 'hidden' && style.display !== 'none';
  };
  const textOf = (el: Element | null) => ((el as HTMLElement | null)?.innerText ?? el?.textContent ?? '').trim();
  const textOfIds = (ids: string | null) =>
    (ids ?? '').split(/\s+/).filter(Boolean).map((id) => textOf(document.getElementById(id))).join(' ').trim();
  const vw = window.innerWidth;

  const docWidth = document.documentElement.scrollWidth;
  if (docWidth > vw + 1) {
    const offenders = Array.from(document.body.querySelectorAll('*')).filter((el) => {
      if (el.getBoundingClientRect().right <= vw + 1) return false;
      const parent = el.parentElement;
      return !parent || parent.getBoundingClientRect().right <= vw + 1;
    });
    push('high', 'horizontal-overflow', `Page is ${docWidth}px wide in a ${vw}px viewport: it scrolls sideways (WCAG 1.4.10).`, sample(offenders));
  }

  // Tracking pixels (1×1) and images hidden from assistive tech are left out.
  const images = Array.from(document.querySelectorAll('img')).filter(
    (img) => getComputedStyle(img).display !== 'none' && !hiddenFromAT(img) && !(Number(img.getAttribute('width')) === 1 || Number(img.getAttribute('height')) === 1),
  );
  const unsized = images.filter((img) => {
    const style = getComputedStyle(img);
    if (style.position === 'absolute' || style.position === 'fixed') return false;
    if (img.getAttribute('width') && img.getAttribute('height')) return false;
    return style.aspectRatio === 'auto';
  });
  if (unsized.length) push('low', 'unsized-media', `${unsized.length}/${images.length} images have no width/height or aspect-ratio (layout shift risk).`, sample(unsized));
  const noAlt = images.filter(
    (img) => img.getAttribute('alt') === null && !['presentation', 'none'].includes(img.getAttribute('role') ?? ''),
  );
  if (noAlt.length) push('high', 'img-alt', `${noAlt.length} images have no alt attribute (WCAG 1.1.1).`, sample(noAlt));

  const hasName = (el: Element) =>
    !!(
      textOf(el) ||
      el.getAttribute('aria-label')?.trim() ||
      textOfIds(el.getAttribute('aria-labelledby')) ||
      el.getAttribute('title')?.trim() ||
      el.querySelector('img[alt]:not([alt=""]), svg[aria-label], svg title, [aria-label]')
    );
  const controls = Array.from(document.querySelectorAll('button, a[href], [role="button"], [role="link"]')).filter((el) => shown(el) && !hiddenFromAT(el));
  const nameless = controls.filter((el) => !hasName(el));
  if (nameless.length) push('high', 'accessible-name', `${nameless.length} buttons/links have no accessible name (WCAG 4.1.2).`, sample(nameless));

  const skipTypes = ['hidden', 'submit', 'button', 'reset', 'image'];
  const fields = Array.from(document.querySelectorAll<HTMLInputElement>('input, select, textarea')).filter(
    (field) => shown(field) && !hiddenFromAT(field) && !skipTypes.includes(field.type),
  );
  const unlabeled = fields.filter(
    (field) =>
      !Array.from(field.labels ?? []).some((label) => textOf(label)) &&
      !field.getAttribute('aria-label')?.trim() &&
      !textOfIds(field.getAttribute('aria-labelledby')) &&
      !field.title.trim(),
  );
  if (unlabeled.length) push('high', 'form-label', `${unlabeled.length} form fields have no label; a placeholder alone does not count (WCAG 1.3.1, 3.3.2).`, sample(unlabeled));

  if (vw <= 480) {
    const targets = Array.from(
      document.querySelectorAll('a[href], button, [role="button"], input:not([type="hidden"]), select, textarea, summary'),
    ).filter((el) => {
      if (!shown(el) || hiddenFromAT(el)) return false;
      if (el.tagName === 'A' && getComputedStyle(el).display === 'inline') return false;
      // A checkbox or radio whose label is a large enough target is fine.
      const labels = Array.from((el as HTMLInputElement).labels ?? []);
      return !labels.some((label) => {
        const box = label.getBoundingClientRect();
        return box.width >= 24 && box.height >= 24;
      });
    });
    const sized = targets.map((el) => ({ el, box: el.getBoundingClientRect() }));
    const tiny = sized.filter(({ box }) => box.width < 24 || box.height < 24).map(({ el }) => el);
    const small = sized.filter(({ box }) => box.width >= 24 && box.height >= 24 && (box.width < 44 || box.height < 44)).map(({ el }) => el);
    if (tiny.length) push('medium', 'target-size', `${tiny.length} tap targets are smaller than 24×24px (WCAG 2.5.8, unless spaced apart).`, sample(tiny));
    if (small.length) push('low', 'target-size', `${small.length} tap targets are under the 44×44px touch guideline.`, sample(small));
  }

  const headings = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6')).filter(shown);
  const h1Count = headings.filter((h) => h.tagName === 'H1').length;
  if (h1Count === 0) push('medium', 'headings', 'No visible <h1>.');
  else if (h1Count > 1) push('low', 'headings', `${h1Count} visible <h1> elements (expected one).`);
  const skipped: Element[] = [];
  headings.reduce((previous, heading) => {
    const level = Number(heading.tagName[1]);
    if (previous && level > previous + 1) skipped.push(heading);
    return level;
  }, 0);
  if (skipped.length) push('low', 'headings', `${skipped.length} headings skip a level.`, sample(skipped));

  const viewportMeta = document.querySelector('meta[name="viewport"]')?.getAttribute('content');
  if (viewportMeta == null) push('high', 'viewport-meta', 'No <meta name="viewport">: mobile layout breaks.');
  else if (/user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*[01](\.\d+)?\s*(,|;|$)/i.test(viewportMeta)) {
    push('medium', 'zoom-disabled', 'The viewport meta blocks pinch zoom (WCAG 1.4.4).');
  }
  // App shells that scroll inside a container defeat the full-page screenshot and the overflow check.
  const scrollRoot = document.scrollingElement ?? document.documentElement;
  if (scrollRoot.scrollHeight <= window.innerHeight + 1) {
    const inner = Array.from(document.body.querySelectorAll('*')).find((el) => {
      const overflowY = getComputedStyle(el).overflowY;
      return (overflowY === 'auto' || overflowY === 'scroll') && el.scrollHeight > el.clientHeight + 50 && el.clientHeight > window.innerHeight / 2;
    });
    if (inner) push('low', 'inner-scroll', 'The page scrolls inside a container: the screenshot shows its first screen only, and content below was not checked.', describe(inner));
  }

  if (!document.documentElement.getAttribute('lang')) push('medium', 'html-lang', '<html> has no lang attribute (WCAG 3.1.1).');

  return findings;
}
