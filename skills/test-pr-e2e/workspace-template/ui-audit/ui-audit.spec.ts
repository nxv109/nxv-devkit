import fs from 'node:fs';
import path from 'node:path';

import { test, type Page } from '@playwright/test';

import { blurElementsShowingTexts, waitUntilSettled } from '../evidence-test';
import { evidenceDir, sites, uiAuditOutputDir } from '../sites';
import { pageContrastCheck } from './page-contrast-check';
import { infiniteAnimationTargets, probeFocus } from './page-focus-and-motion-probes';
import { pageMarkupChecks } from './page-markup-checks';
import { aggregate, countBySeverity, renderMarkdown, type Finding, type ViewportRun } from './ui-audit-report';

const viewports = [
  { name: 'mobile-360', width: 360, height: 800 },
  { name: 'tablet-768', width: 768, height: 1024 },
  { name: 'laptop-1024', width: 1024, height: 768 },
  { name: 'desktop-1440', width: 1440, height: 900 },
  { name: 'wide-1920', width: 1920, height: 1080 },
];
const desktop = viewports[3];
const maxTabStops = 60;
const trapPresses = 5;
const maxScrollSteps = 40;
const noMotionCss = '*, *::before, *::after { transition: none !important; animation: none !important; }';

const auditPaths = (process.env.UI_AUDIT_PATHS || '/').split(',').map((p) => p.trim()).filter(Boolean);
const slugOf = (pagePath: string) => pagePath.replace(/[^\w-]+/g, '_').replace(/^_|_$/g, '') || 'top';
const withoutQuery = (url: string) => url.replace(/[?#].*$/, '');

async function open(page: Page, pagePath: string) {
  const response = await page.goto(pagePath.replace(/^\//, './'));
  await waitUntilSettled(page);
  return response?.status() ?? 0;
}

// Scroll-reveal and lazy content stays blank in a full-page screenshot until it has been scrolled to.
async function scrollThrough(page: Page) {
  await page.evaluate(async (maxSteps) => {
    const step = Math.max(200, Math.floor(window.innerHeight * 0.8));
    for (let i = 0; i < maxSteps && window.scrollY + window.innerHeight < document.body.scrollHeight; i++) {
      window.scrollBy(0, step);
      await new Promise((resolve) => setTimeout(resolve, 80));
    }
    window.scrollTo(0, 0);
  }, maxScrollSteps);
  await page.waitForTimeout(300);
}

async function keyboardFindings(page: Page): Promise<Finding[]> {
  await page.addStyleTag({ content: noMotionCss });
  const noIndicator = new Set<string>();
  const obscured: string[] = [];
  let firstId = 0;
  let previousId = 0;
  let repeats = 0;
  for (let i = 0; i <= maxTabStops; i++) {
    await page.keyboard.press('Tab');
    const { current, left } = await page.evaluate(probeFocus);
    if (left && !left.indicator) noIndicator.add(left.label);
    if (!current || current.id === firstId || i === maxTabStops) break;
    firstId ||= current.id;
    repeats = current.id === previousId && !current.opaque ? repeats + 1 : 0;
    if (repeats >= trapPresses) {
      return [{ severity: 'high', check: 'keyboard-trap', message: `Tab did not move focus for ${trapPresses} presses (WCAG 2.1.2).`, detail: current.label }];
    }
    previousId = current.id;
    if (current.obscuredBy) obscured.push(`${current.label} under ${current.obscuredBy}`);
  }
  const findings: Finding[] = [];
  if (noIndicator.size) {
    findings.push({ severity: 'high', check: 'focus-visible', message: `${noIndicator.size} elements reached by Tab look the same focused and unfocused (WCAG 2.4.7).`, detail: [...noIndicator].slice(0, 3).join(', ') });
  }
  if (obscured.length) {
    findings.push({ severity: 'high', check: 'focus-obscured', message: `${obscured.length} focused elements are fully hidden behind a fixed or sticky element (WCAG 2.4.11).`, detail: obscured.slice(0, 3).join(', ') });
  }
  return findings;
}

for (const pagePath of auditPaths) {
  test(`ui audit ${pagePath}`, async ({ page }, testInfo) => {
    test.setTimeout(240_000);
    const siteName = testInfo.project.name.replace(/-ui-audit$/, '');
    const maskTexts = sites.find((s) => s.name === siteName)?.maskTexts ?? [];
    if (maskTexts.length > 0) await page.addInitScript(blurElementsShowingTexts, maskTexts);
    const mask = (text: string) => maskTexts.reduce((out, secret) => out.split(secret).join('***'), text);

    const slug = slugOf(pagePath);
    const runId = process.env.EVIDENCE_RUN_ID ?? 'run';
    // Screenshots are evidence that may be shared; the report (console text, request paths) is not.
    const shotDir = path.join(evidenceDir, runId, siteName, 'ui-audit', slug);
    const reportDir = path.join(uiAuditOutputDir, runId, siteName, slug);
    fs.mkdirSync(shotDir, { recursive: true });
    fs.mkdirSync(reportDir, { recursive: true });

    const consoleErrors = new Set<string>();
    const failedRequests = new Set<string>();
    const scrub = (text: string) => mask(text.replace(/(https?:\/\/[^\s?#"')]+)[?#][^\s"')]*/g, '$1').replace(/\s+/g, ' ')).slice(0, 200);
    page.on('console', (message) => {
      if (message.type() === 'error') consoleErrors.add(scrub(message.text()));
    });
    page.on('pageerror', (error) => consoleErrors.add(`pageerror: ${scrub(error.message)}`));
    page.on('response', (response) => {
      if (response.status() >= 400) failedRequests.add(`${response.status()} ${scrub(withoutQuery(response.url()))}`);
    });

    const runs: ViewportRun[] = [];
    const pageFindings: Finding[] = [];
    for (const viewport of viewports) {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      const status = await open(page, pagePath);
      if (runs.length === 0) {
        const landed = new URL(page.url()).pathname.replace(/\/$/, '');
        const asked = new URL(pagePath.replace(/^\//, './'), testInfo.project.use.baseURL).pathname.replace(/\/$/, '');
        if (status >= 400 || landed !== asked) {
          pageFindings.push({ severity: 'high', check: 'page-load', message: `The page answered ${status} and ended at ${scrub(landed || '/')}: the audit may be of the wrong page (login expired, error page).` });
        }
      }
      await scrollThrough(page);
      const screenshot = path.join(shotDir, `${slug}_${viewport.name}.png`);
      await page.screenshot({ path: screenshot, fullPage: true });
      const findings = [...(await page.evaluate(pageMarkupChecks)), ...(await page.evaluate(pageContrastCheck))];
      runs.push({ viewport: `${viewport.width}px`, screenshot: path.relative(path.resolve(evidenceDir, '..', '..'), screenshot), findings });
    }

    await page.setViewportSize({ width: desktop.width, height: desktop.height });
    await open(page, pagePath);
    pageFindings.push(...(await keyboardFindings(page)));

    await page.emulateMedia({ reducedMotion: 'reduce' });
    await open(page, pagePath);
    await page.waitForTimeout(500);
    const looping = await page.evaluate(infiniteAnimationTargets);
    if (looping.length) {
      pageFindings.push({ severity: 'medium', check: 'reduced-motion', message: `${looping.length} endless animations keep running with prefers-reduced-motion: reduce (WCAG 2.2.2 needs a way to pause them).`, detail: looping.slice(0, 3).join(', ') });
    }

    const findings = aggregate(runs, pageFindings);
    const result = { url: scrub(withoutQuery(page.url())), runs, pageFindings, consoleErrors: [...consoleErrors], failedRequests: [...failedRequests] };
    fs.writeFileSync(path.join(reportDir, 'report.md'), renderMarkdown(result));
    fs.writeFileSync(path.join(reportDir, 'report.json'), JSON.stringify({ ...result, findings }, null, 2));

    const counts = countBySeverity(findings);
    console.log(`UI audit report: ${path.join(reportDir, 'report.md')}`);
    console.log(`Screenshots: ${shotDir}`);
    console.log(`  ${counts.high} high · ${counts.medium} medium · ${counts.low} low · ${consoleErrors.size} console errors · ${failedRequests.size} failed requests`);
  });
}
