# Accessibility Checklist

Quick reference for WCAG 2.2 AA compliance. `nxv:ui-reviewer` reviews against it, and the UI audit
of `nxv:test-pr-e2e` (`pnpm ui-audit` in the Playwright workspace) checks the items it can measure.

WCAG 2.2 keeps every 2.1 criterion except 4.1.1 Parsing (removed) and adds six at level A / AA,
marked **(2.2)** below: 2.4.11 Focus Not Obscured, 2.5.7 Dragging Movements, 2.5.8 Target Size,
3.2.6 Consistent Help, 3.3.7 Redundant Entry, 3.3.8 Accessible Authentication. Items marked
**(AAA)** or **(recommended)** go beyond AA; apply them unless the project says otherwise.

## Table of Contents

- [Essential Checks](#essential-checks)
- [Pointer and Touch](#pointer-and-touch)
- [Motion and Media](#motion-and-media)
- [Common HTML Patterns](#common-html-patterns)
- [Testing Tools](#testing-tools)
- [Quick Reference: ARIA Live Regions](#quick-reference-aria-live-regions)
- [Common Anti-Patterns](#common-anti-patterns)

## Essential Checks

### Keyboard Navigation
- [ ] All interactive elements focusable via Tab key
- [ ] Focus order follows visual/logical order
- [ ] Focus is visible (outline/ring on focused elements), at least 3:1 against what is next to it
- [ ] A focused element is never fully hidden behind a sticky header, cookie banner or chat widget
  (use `scroll-padding-top` for sticky headers) **(2.2)**
- [ ] Custom widgets have keyboard support (Enter to activate, Escape to close)
- [ ] No keyboard traps (user can always Tab away from a component)
- [ ] Skip-to-content link at top of page - visible (at least) on keyboard focus
- [ ] Modals trap focus while open, close on Escape, return focus to the opener on close
- [ ] Tooltips and popovers that appear on hover or focus can be dismissed (Escape), can be hovered,
  and stay until dismissed

### Screen Readers
- [ ] All images have `alt` text (or `alt=""` for decorative images)
- [ ] All form inputs have associated labels (`<label>` or `aria-label`)
- [ ] Buttons and links have descriptive text (not "Click here")
- [ ] Icon-only buttons have `aria-label`
- [ ] Page has one `<h1>` and headings don't skip levels
- [ ] Dynamic content changes announced (`aria-live` regions)
- [ ] Tables have `<th>` headers with scope

### Visual
- [ ] Text contrast ≥ 4.5:1 (normal text) or ≥ 3:1 (large text, 18px+)
- [ ] UI components contrast ≥ 3:1 against background
- [ ] Color is not the only way to convey information
- [ ] Text resizable to 200% without breaking layout
- [ ] Content reflows at 320 CSS px wide (400% zoom) with no sideways scroll, except data tables,
  maps and diagrams
- [ ] Pinch zoom is not blocked (no `user-scalable=no`, no `maximum-scale=1` in the viewport meta)
- [ ] Overriding text spacing (line height 1.5, paragraph spacing 2×, letter 0.12em, word 0.16em)
  clips or hides no text
- [ ] Dark mode checked on its own: contrast, borders, focus rings and scrims (never assume the
  light theme values carry over)
- [ ] No content that flashes more than 3 times per second

### Forms
- [ ] Every input has a visible label
- [ ] Required fields indicated (not by color alone)
- [ ] Error messages specific and associated with the field
- [ ] Error state visible by more than color (icon, text, border)
- [ ] Errors linked to the field (`aria-describedby`) and announced (`role="alert"` or a live region)
- [ ] After a failed submit with several errors, focus moves to a summary at the top that links to
  each field; inline errors stay, and every value the user typed is kept
- [ ] An error disappears as soon as the field is valid; a field is not flagged before the user has
  left it (empty required fields are reported on submit) **(recommended)**
- [ ] Submit stays enabled and shows what to fix on click; it is disabled only while sending
  **(recommended)**
- [ ] Known fields use autocomplete (for example `type="email" autocomplete="email"`)
- [ ] Information given earlier in the same process is filled in or offered for selection, not asked
  for again (unless re-entry is essential, such as confirming a new password) **(2.2)**
- [ ] Login works with a password manager and paste (paste is never blocked, also for one-time
  codes); no puzzle, transcription or memory test without another way in **(2.2)**

### Content
- [ ] Language declared (`<html lang="en">`)
- [ ] Page has a descriptive `<title>`
- [ ] Links distinguish from surrounding text (not by color alone)
- [ ] Touch targets ≥ 44x44px on mobile
- [ ] Meaningful empty states (not blank screens)
- [ ] Help (contact details, chat, FAQ link) sits in the same relative place on every page that has
  it **(2.2)**
- [ ] A session timeout warns before it ends and lets the user extend it

## Pointer and Touch

- [ ] Targets are at least 24×24 CSS px, or spaced so a 24 px circle on each does not overlap
  another; links inside a sentence are exempt **(2.2)**. 44×44 px is the comfortable touch size
  **(recommended)**
- [ ] Every drag action (reorder, slider, map pan, kanban move) also works with single clicks or
  taps and with the keyboard **(2.2)**
- [ ] Pinch, swipe and other multi-finger or path gestures have a one-tap alternative
- [ ] Actions fire on release, not on press, so moving away cancels them
- [ ] The visible label text is part of the accessible name (a "Search" button is not named "Go")
- [ ] Hover-only interactions also work by tap and by keyboard

## Motion and Media

- [ ] Anything that moves, blinks or updates on its own for more than 5 s (carousel, ticker,
  auto-playing video) can be paused or stopped, and stops on focus or hover
- [ ] `prefers-reduced-motion: reduce` turns off parallax, auto-scroll and large transitions; endless
  decorative animations stop **(AAA, recommended)**
- [ ] Audio that plays on its own for more than 3 s can be stopped or muted
- [ ] Prerecorded video has captions; audio-only content has a transcript
- [ ] Animations do not move the layout (animate `transform` and `opacity`, not size or position)

## Common HTML Patterns

### Buttons vs. Links

```html
<!-- Use <button> for actions -->
<button onClick={handleDelete}>Delete Task</button>

<!-- Use <a> for navigation -->
<a href="/tasks/123">View Task</a>

<!-- NEVER use div/span as buttons -->
<div onClick={handleDelete}>Delete</div>  <!-- BAD -->
```

### Form Labels

```html
<!-- Explicit label association -->
<label htmlFor="email">Email address</label>
<input id="email" type="email" required />

<!-- Implicit wrapping -->
<label>
  Email address
  <input type="email" required />
</label>

<!-- Hidden label (visible label preferred) -->
<input type="search" aria-label="Search tasks" />
```

### ARIA Roles

```html
<!-- Navigation -->
<nav aria-label="Main navigation">...</nav>
<nav aria-label="Footer links">...</nav>

<!-- Status messages -->
<div role="status" aria-live="polite">Task saved</div>

<!-- Alert messages -->
<div role="alert">Error: Title is required</div>

<!-- Modal dialogs -->
<dialog aria-modal="true" aria-labelledby="dialog-title">
  <h2 id="dialog-title">Confirm Delete</h2>
  ...
</dialog>

<!-- Loading states -->
<div aria-busy="true" aria-label="Loading tasks">
  <Spinner />
</div>
```

### Accessible Lists

```html
<ul role="list" aria-label="Tasks">
  <li>
    <input type="checkbox" id="task-1" aria-label="Complete: Buy groceries" />
    <label htmlFor="task-1">Buy groceries</label>
  </li>
</ul>
```

## Testing Tools

```bash
# Automated audit
pnpm ui-audit <site> /path   # nxv test-pr-e2e workspace: viewports, keyboard, reduced motion
npx axe-core          # Programmatic accessibility testing
npx pa11y             # CLI accessibility checker

# In browser
# Chrome DevTools → Lighthouse → Accessibility
# Chrome DevTools → Elements → Accessibility tree

# Screen reader testing
# macOS: VoiceOver (Cmd + F5)
# Windows: NVDA (free) or JAWS
# Linux: Orca
```

## Quick Reference: ARIA Live Regions

| Value | Behavior | Use For |
|-------|----------|---------|
| `aria-live="polite"` | Announced at next pause | Status updates, saved confirmations |
| `aria-live="assertive"` | Announced immediately | Errors, time-sensitive alerts |
| `role="status"` | Same as `polite` | Status messages |
| `role="alert"` | Same as `assertive` | Error messages |

## Common Anti-Patterns

| Anti-Pattern | Problem | Fix |
|---|---|---|
| `div` as button | Not focusable, no keyboard support | Use `<button>` |
| Missing `alt` text | Images invisible to screen readers | Add descriptive `alt` |
| Color-only states | Invisible to color-blind users | Add icons, text, or patterns |
| Autoplaying media | Disorienting, can't be stopped | Add controls, don't autoplay |
| Custom dropdown with no ARIA | Unusable by keyboard/screen reader | Use native `<select>` or proper ARIA listbox |
| Removing focus outlines | Users can't see where they are | Style outlines, don't remove them |
| Empty links/buttons | "Link" announced with no description | Add text or `aria-label` |
| `tabindex > 0` | Breaks natural tab order | Use `tabindex="0"` or `-1` only |
| Sticky header over the focused element | Keyboard users lose their place (2.4.11) | `scroll-padding-top` equal to the header height |
| Paste blocked on password or code fields | Breaks password managers (3.3.8) | Allow paste everywhere |
| Drag-only reorder or slider | Unusable without fine pointer control (2.5.7) | Add move up/down buttons or arrow keys |
| `maximum-scale=1` / `user-scalable=no` | Blocks zoom for low-vision users | Remove both from the viewport meta |
| Placeholder as the only label | Disappears on typing, low contrast | Visible `<label>` above the field |
