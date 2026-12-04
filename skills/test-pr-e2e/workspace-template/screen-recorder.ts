import { execFile, spawn } from 'node:child_process';
import fs from 'node:fs/promises';
import path from 'node:path';
import { promisify } from 'node:util';

import type { Page } from '@playwright/test';

// screen: headed Google Chrome; its window (address bar included) is recorded with macOS screencapture.
// page: headless, Playwright's own video of the page only.
export const recordMode: 'screen' | 'page' =
  process.env.E2E_RECORD === 'page' || process.platform !== 'darwin' ? 'page' : 'screen';

export const screenWindow = { width: 1280, height: 800 };

// screencapture needs a moment after it starts before frames are written.
const recorderStartupMs = 1000;
const execFileAsync = promisify(execFile);
const windowFinderSource = path.join(__dirname, 'scripts', 'find-browser-window-id.swift');
const windowFinder = path.join(__dirname, '.bin', 'find-browser-window-id');

export type ScreenRecording = {
  screenshot: (file: string) => Promise<void>;
  stop: () => Promise<void>;
};

async function ensureWindowFinder() {
  try {
    await fs.access(windowFinder);
  } catch {
    await fs.mkdir(path.dirname(windowFinder), { recursive: true });
    await execFileAsync('swiftc', ['-O', '-o', windowFinder, windowFinderSource]);
  }
}

async function browserProcessId(page: Page): Promise<number> {
  const browser = page.context().browser();
  if (!browser) throw new Error('Screen recording needs a launched browser');
  const session = await browser.newBrowserCDPSession();
  const { processInfo } = await session.send('SystemInfo.getProcessInfo');
  await session.detach();
  const pid = processInfo.find((p) => p.type === 'browser')?.id;
  if (!pid) throw new Error('Could not find the browser process');
  return pid;
}

// The window is captured by its id, so only this window is recorded, even if another one covers it.
async function prepareWindow(page: Page): Promise<string> {
  const cdp = await page.context().newCDPSession(page);
  const { windowId } = await cdp.send('Browser.getWindowForTarget');
  await cdp.send('Browser.setWindowBounds', {
    windowId,
    bounds: { left: 0, top: 0, ...screenWindow, windowState: 'normal' },
  });
  await cdp.detach();
  await page.bringToFront();

  await ensureWindowFinder();
  const { stdout } = await execFileAsync(windowFinder, [String(await browserProcessId(page))]);
  return stdout.trim();
}

export async function startScreenRecording(page: Page, videoFile: string): Promise<ScreenRecording> {
  const windowArg = `-l${await prepareWindow(page)}`;
  await fs.mkdir(path.dirname(videoFile), { recursive: true });

  // stdin stays open: screencapture -v stops on input, and an empty stdin would stop it at once.
  const recorder = spawn('screencapture', ['-v', '-x', '-o', windowArg, videoFile], {
    stdio: ['pipe', 'ignore', 'pipe'],
  });
  let stderr = '';
  recorder.stderr?.on('data', (chunk) => (stderr += chunk));
  const exited = new Promise<number | null>((resolve) => recorder.on('exit', resolve));

  await new Promise((resolve) => setTimeout(resolve, recorderStartupMs));
  if (recorder.exitCode !== null) {
    throw new Error(
      `screencapture stopped at once (${stderr.trim() || `exit ${recorder.exitCode}`}). Is Screen Recording allowed for this app?`,
    );
  }

  return {
    screenshot: async (file) => {
      await execFileAsync('screencapture', ['-x', '-o', windowArg, file]);
    },
    stop: async () => {
      recorder.kill('SIGINT');
      const code = await exited;
      if (code !== 0) throw new Error(`screencapture exited with ${code}: ${stderr.trim()}`);
    },
  };
}
