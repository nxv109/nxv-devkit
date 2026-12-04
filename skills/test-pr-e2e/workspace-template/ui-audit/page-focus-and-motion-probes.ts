// Both functions run inside the page through page.evaluate, so they must not use anything defined
// outside themselves.

export type FocusStop = { id: number; label: string; opaque: boolean; obscuredBy: string | null };
export type LeftStop = { label: string; indicator: boolean };
export type FocusProbe = { current: FocusStop | null; left: LeftStop | null };

// Called after every Tab press. The focus indicator of a stop is judged once Tab has moved on: its
// style while focused is compared with its style now, so the page only ever sees real Tab presses.
// Transitions must be off (the caller injects a style) or the "after" style is still mid-way.
export function probeFocus(): FocusProbe {
  const describe = (node: Element) => {
    const id = node.id ? `#${node.id}` : '';
    const classes = typeof node.className === 'string' ? node.className.trim().split(/\s+/).filter(Boolean) : [];
    return `${node.tagName.toLowerCase()}${id}${classes.slice(0, 2).map((c) => `.${c}`).join('')}`.slice(0, 80);
  };
  const props = ['outlineStyle', 'outlineWidth', 'outlineColor', 'boxShadow', 'backgroundColor', 'borderColor', 'color', 'textDecorationLine'] as const;
  const snapshot = (el: Element) =>
    [getComputedStyle(el), getComputedStyle(el, '::before'), getComputedStyle(el, '::after'), el.parentElement ? getComputedStyle(el.parentElement) : null]
      .map((style) => (style ? props.map((p) => style[p]).join('|') : ''))
      .join('#');

  const store = window as unknown as {
    uiAuditIds?: WeakMap<Element, number>;
    uiAuditNext?: number;
    uiAuditPrevious?: { el: Element; focused: string };
  };
  store.uiAuditIds ??= new WeakMap();

  let left: LeftStop | null = null;
  if (store.uiAuditPrevious) {
    const { el, focused } = store.uiAuditPrevious;
    left = { label: describe(el), indicator: !el.isConnected || snapshot(el) !== focused };
    store.uiAuditPrevious = undefined;
  }

  let el = document.activeElement;
  while (el?.shadowRoot?.activeElement) el = el.shadowRoot.activeElement;
  if (!el || el === document.body || el === document.documentElement) return { current: null, left };

  // Focus inside an iframe, or inside the Next.js dev overlay, cannot be followed from here.
  const opaque = el.tagName === 'IFRAME' || !!el.closest('nextjs-portal, [data-nextjs-toast], [data-nextjs-dialog-overlay]');
  if (!store.uiAuditIds.has(el)) store.uiAuditIds.set(el, (store.uiAuditNext = (store.uiAuditNext ?? 0) + 1));
  if (!opaque) store.uiAuditPrevious = { el, focused: snapshot(el) };

  // WCAG 2.4.11 fails only when the focused element is entirely hidden, so all five points must be
  // covered by a fixed or sticky element.
  let obscuredBy: string | null = null;
  const box = el.getBoundingClientRect();
  if (!opaque && box.width > 0 && box.height > 0) {
    const points = [
      [box.left + box.width / 2, box.top + box.height / 2],
      [box.left + 1, box.top + 1],
      [box.right - 1, box.top + 1],
      [box.left + 1, box.bottom - 1],
      [box.right - 1, box.bottom - 1],
    ].filter(([x, y]) => x >= 0 && y >= 0 && x < innerWidth && y < innerHeight);
    const coverOf = ([x, y]: number[]) => {
      const hit = document.elementFromPoint(x, y);
      if (!hit || hit === el || el.contains(hit) || hit.contains(el)) return null;
      for (let node: Element | null = hit; node; node = node.parentElement) {
        const position = getComputedStyle(node).position;
        if (position === 'fixed' || position === 'sticky') return node;
      }
      return null;
    };
    const covers = points.map(coverOf);
    if (covers.length > 0 && covers.every(Boolean)) obscuredBy = describe(covers[0] as Element);
  }

  return { current: { id: store.uiAuditIds.get(el) ?? 0, label: describe(el), opaque, obscuredBy }, left };
}

// Endless animations still running under prefers-reduced-motion: reduce. Loading indicators
// (progress bars, busy regions, small spinners) are left out.
export function infiniteAnimationTargets(): string[] {
  return document
    .getAnimations()
    .filter((animation) => animation.playState === 'running' && animation.effect?.getTiming().iterations === Infinity)
    .map((animation) => (animation.effect as KeyframeEffect | null)?.target ?? null)
    .filter((target): target is Element => {
      if (!target) return false;
      if (target.closest('[role="progressbar"], [aria-busy="true"], [role="status"]')) return false;
      const box = target.getBoundingClientRect();
      return box.width > 48 || box.height > 48;
    })
    .map((target) => {
      const classes = typeof target.className === 'string' ? target.className.trim().split(/\s+/).filter(Boolean) : [];
      return `${target.tagName.toLowerCase()}${classes.slice(0, 2).map((c) => `.${c}`).join('')}`;
    });
}
