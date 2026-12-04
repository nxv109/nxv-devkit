import path from 'node:path';

import { defineConfig, type PlaywrightTestConfig } from '@playwright/test';

import { recordMode, screenWindow } from './screen-recorder';
import { localPort, sites, storageStatePath, target, workspace, type Site } from './sites';

const slowMo = Number(process.env.SLOW_MO ?? 300);
process.env.E2E_CHROME_LANGUAGE ||= workspace.chromeLanguage;

// Evidence tests in screen mode run in a visible Google Chrome window so the address bar is recorded.
const evidenceUse: NonNullable<PlaywrightTestConfig['use']> =
  recordMode === 'screen'
    ? {
        headless: false,
        viewport: null,
        video: 'off',
        launchOptions: {
          slowMo,
          executablePath: path.join(__dirname, 'scripts', 'google-chrome.sh'),
          ignoreDefaultArgs: ['--enable-automation'],
          args: ['--window-position=0,0', `--window-size=${screenWindow.width},${screenWindow.height}`],
        },
      }
    : {};

const pad = (n: number) => String(n).padStart(2, '0');
const now = new Date();
process.env.EVIDENCE_RUN_ID ||= `${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}-${pad(now.getHours())}${pad(now.getMinutes())}${pad(now.getSeconds())}`;

const isWorker = process.env.TEST_WORKER_INDEX !== undefined;
const warn = (message: string) => {
  if (!isWorker) console.warn(`[${target}] ${message}`);
};

const siteNames = sites.map((s) => s.name).join(', ');
const selectedSiteName = process.env.E2E_SITE;
if (selectedSiteName && !sites.some((s) => s.name === selectedSiteName)) {
  throw new Error(`E2E_SITE: unknown site "${selectedSiteName}". Use: ${siteNames}`);
}
if (target === 'local' && !selectedSiteName) {
  throw new Error(`Local runs one site at a time (every site uses port ${localPort}): pnpm test:local <${siteNames.replace(/, /g, '|')}>`);
}
const selectedSites = selectedSiteName ? sites.filter((s) => s.name === selectedSiteName) : sites;

const projects: NonNullable<PlaywrightTestConfig['projects']> = [];
for (const site of selectedSites) {
  if (!site.baseURL) continue;
  if (target === 'local' && new URL(site.baseURL).port !== String(localPort)) {
    throw new Error(`${site.name}: local URLs must use port ${localPort} (e2e.local_port), got ${site.baseURL}.`);
  }
  if (site.requiresLogin && !site.login) {
    warn(`${site.name} skipped: ${site.envPrefix}_EMAIL / ${site.envPrefix}_PASSWORD are not set in .env.${target}.`);
    continue;
  }

  const siteUse = {
    baseURL: site.baseURL.endsWith('/') ? site.baseURL : `${site.baseURL}/`,
    httpCredentials: site.basicAuth,
    storageState: site.login ? storageStatePath(site.name) : undefined,
  };
  const loginDependency = site.login ? [`${site.name}-login`] : [];

  if (site.login) {
    projects.push({
      name: `${site.name}-login`,
      testMatch: /auth\.setup\.ts/,
      use: { ...siteUse, storageState: undefined, video: 'off', trace: 'off', screenshot: 'off' },
      metadata: { site: site.name },
    });
  }

  projects.push({
    name: site.name,
    testDir: `./tests/${site.name}`,
    dependencies: loginDependency,
    use: { ...siteUse, ...evidenceUse },
  });

  if (process.env.RECON_PATH) {
    projects.push({
      name: `${site.name}-recon`,
      testDir: './recon',
      dependencies: loginDependency,
      use: { ...siteUse, video: 'off', screenshot: 'off', trace: 'off' },
    });
  }

  if (process.env.UI_AUDIT_PATHS) {
    projects.push({
      name: `${site.name}-ui-audit`,
      testDir: './ui-audit',
      dependencies: loginDependency,
      use: { ...siteUse, video: 'off', screenshot: 'off', trace: 'off', launchOptions: { slowMo: 0 } },
    });
  }
}

if (projects.length === 0) {
  warn(`No site to run. Fill the <SITE>_URL (and the login account) in .env.${target} (see .env.example).`);
}

function localDevServer(site: Site): PlaywrightTestConfig['webServer'] {
  if (!site.baseURL || projects.length === 0) return undefined;
  const cwd = process.env.E2E_LOCAL_REPO_DIR || site.localRepoDir;
  if (!cwd) throw new Error(`${site.name}: no local checkout (e2e.sites.${site.name}.local_dir) and no E2E_LOCAL_REPO_DIR.`);
  const origin = new URL(site.baseURL).origin;
  const fill = (text: string) => text.replace(/\{port\}/g, String(localPort)).replace(/\{origin\}/g, origin);
  return {
    name: site.name,
    command: fill(site.devCommand),
    cwd,
    url: site.baseURL,
    // Reusing whatever already listens on the port could record another app, so it is opt-in.
    reuseExistingServer: process.env.E2E_REUSE_SERVER === '1',
    timeout: 180_000,
    env: Object.fromEntries(Object.entries(site.devEnv).map(([key, value]) => [key, fill(value)])),
    stdout: 'ignore',
    stderr: 'pipe',
  };
}

export default defineConfig({
  testDir: './tests',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 60_000,
  expect: { timeout: 15_000 },
  reporter: [['list'], ['html', { open: 'never' }]],
  webServer: target === 'local' ? localDevServer(selectedSites[0]) : undefined,
  use: {
    ...(workspace.locale ? { locale: workspace.locale } : {}),
    ...(workspace.timezone ? { timezoneId: workspace.timezone } : {}),
    viewport: { width: 1280, height: 720 },
    video: { mode: 'on', size: { width: 1280, height: 720 } },
    screenshot: 'on',
    trace: 'retain-on-failure',
    launchOptions: { slowMo },
  },
  projects,
});
