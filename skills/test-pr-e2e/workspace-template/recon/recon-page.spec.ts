import fs from 'node:fs';
import path from 'node:path';

import { test } from '@playwright/test';

import { waitUntilSettled } from '../evidence-test';
import { reconOutputDir } from '../sites';

type ElementSummary = {
  tag: string;
  role: string;
  text: string;
  name: string;
  testId: string;
  href: string;
};

const interactiveSelector =
  'a[href], button, input, select, textarea, [role="button"], [role="link"], [role="tab"], [role="checkbox"], [data-testid]';

test('recon', async ({ page }, testInfo) => {
  const pagePath = (process.env.RECON_PATH ?? '').replace(/^\//, './');
  const siteName = testInfo.project.name.replace(/-recon$/, '');

  await page.goto(pagePath || './');
  await waitUntilSettled(page);

  const elements: ElementSummary[] = await page.locator(interactiveSelector).evaluateAll((nodes) =>
    nodes
      .filter((node) => {
        const box = (node as HTMLElement).getBoundingClientRect();
        return box.width > 0 && box.height > 0;
      })
      .slice(0, 300)
      .map((node) => {
        const el = node as HTMLElement;
        const text = (el.innerText || (el as HTMLInputElement).value || '').trim().replace(/\s+/g, ' ');
        return {
          tag: el.tagName.toLowerCase(),
          role: el.getAttribute('role') ?? '',
          text: text.slice(0, 60),
          name:
            el.getAttribute('aria-label') ??
            el.getAttribute('name') ??
            el.getAttribute('placeholder') ??
            el.getAttribute('type') ??
            '',
          testId: el.getAttribute('data-testid') ?? '',
          href: el.getAttribute('href') ?? '',
        };
      }),
  );

  const slug = (process.env.RECON_PATH || 'top').replace(/[^\w-]+/g, '_').replace(/^_|_$/g, '') || 'top';
  const outDir = path.join(reconOutputDir, siteName);
  fs.mkdirSync(outDir, { recursive: true });

  const screenshotFile = path.join(outDir, `${slug}.png`);
  await page.screenshot({ path: screenshotFile, fullPage: true });

  const escapeCell = (value: string) => value.replace(/\|/g, '\\|');
  const rows = elements.map((e) =>
    [e.tag, e.role, e.text, e.name, e.testId, e.href].map(escapeCell).join(' | '),
  );
  const report = [
    `# Recon: ${siteName} ${page.url()}`,
    '',
    `Title: ${await page.title()}`,
    `Screenshot: ${path.basename(screenshotFile)}`,
    '',
    '| tag | role | text | name/aria/placeholder/type | data-testid | href |',
    '|---|---|---|---|---|---|',
    ...rows.map((row) => `| ${row} |`),
    '',
  ].join('\n');
  const reportFile = path.join(outDir, `${slug}.md`);
  fs.writeFileSync(reportFile, report);

  console.log(`Recon saved: ${reportFile}`);
});
