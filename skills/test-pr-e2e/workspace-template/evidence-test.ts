import fs from 'node:fs/promises';
import path from 'node:path';

import { expect, test as base, type Page, type TestInfo } from '@playwright/test';

import { recordMode, startScreenRecording } from './screen-recorder';
import { evidenceDir, sites, workspace } from './sites';

const unsafeFileChars = /[\\/:*?"<>|\s]+/g;
const maxFileNameLength = 120;
const finalFrameHoldMs = 1500;

export async function waitUntilSettled(page: Page) {
  // Pages with a looping background video never reach network idle, so this wait is capped.
  await page.waitForLoadState('networkidle', { timeout: 10_000 }).catch(() => {});
  // e2e.busy_selector: the app's loading indicator (a spinner) that must be gone.
  if (workspace.busySelector) await expect(page.locator(workspace.busySelector)).toHaveCount(0);
}

export function blurElementsShowingTexts(texts: string[]) {
  const blur = 'blur(14px)';
  const matches = (value: string | null | undefined) => !!value && texts.some((text) => value.includes(text));

  const apply = () => {
    const root = document.body ?? document.documentElement;
    if (!root) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const element = node.parentElement;
      if (element && matches(node.nodeValue) && element.style.filter !== blur) element.style.filter = blur;
    }
    for (const field of Array.from(document.querySelectorAll<HTMLInputElement>('input, textarea'))) {
      if (matches(field.value)) {
        field.style.filter = blur;
        field.dataset.evidenceMasked = '1';
      } else if (field.dataset.evidenceMasked) {
        field.style.filter = '';
        delete field.dataset.evidenceMasked;
      }
    }
  };

  new MutationObserver(apply).observe(document, { subtree: true, childList: true, characterData: true });
  document.addEventListener('input', apply, true);
  document.addEventListener('DOMContentLoaded', apply);
}

function evidenceFileBase(testInfo: TestInfo) {
  const title = testInfo.titlePath
    .slice(1)
    .filter(Boolean)
    .join(' - ')
    .replace(unsafeFileChars, '_')
    .slice(0, maxFileNameLength);
  const retry = testInfo.retry ? `-retry${testInfo.retry}` : '';
  return path.join(evidenceDir, process.env.EVIDENCE_RUN_ID ?? 'run', testInfo.project.name, `${title}${retry}`);
}

export const test = base.extend({
  page: async ({ page }, use, testInfo) => {
    const maskTexts = sites.find((s) => s.name === testInfo.project.name)?.maskTexts ?? [];
    if (maskTexts.length > 0) await page.addInitScript(blurElementsShowingTexts, maskTexts);
    const fileBase = evidenceFileBase(testInfo);

    if (recordMode === 'screen') {
      const recording = await startScreenRecording(page, `${fileBase}.mov`);
      try {
        await use(page);
        if (testInfo.status !== 'skipped' && !page.isClosed()) {
          await page.waitForTimeout(finalFrameHoldMs);
          await recording.screenshot(`${fileBase}.png`);
        }
      } finally {
        await recording.stop();
      }
      if (testInfo.status === 'skipped') await fs.rm(`${fileBase}.mov`, { force: true });
      return;
    }

    await use(page);

    const video = page.video();
    if (!video) return;
    if (testInfo.status === 'skipped') {
      await page.close();
      await video.delete();
      return;
    }
    if (!page.isClosed()) {
      await page.waitForTimeout(finalFrameHoldMs);
      await page.screenshot({ path: `${fileBase}.png` });
      await page.close();
    }
    await video.saveAs(`${fileBase}.webm`);
  },
});

export { expect };
