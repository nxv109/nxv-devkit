import fs from 'node:fs';
import path from 'node:path';

import { assertNotProductionURL } from './production-host-guard';

export const targets = ['stg', 'local'] as const;
export type Target = (typeof targets)[number];

process.env.E2E_TARGET ||= 'stg';
export const target = process.env.E2E_TARGET as Target;
if (!targets.includes(target)) {
  throw new Error(`E2E_TARGET must be one of: ${targets.join(', ')} (got "${target}")`);
}

try {
  process.loadEnvFile(path.join(__dirname, `.env.${target}`));
} catch {
  // No env file: values come from the shell environment.
}

type LoginForm = { path: string; email: string; password: string; submit: string };

// sites.json is written by the nxv test-pr-e2e skill from the e2e: section of .claude/nxv-devkit.yml.
type WorkspaceData = {
  locale: string;
  timezone: string;
  chromeLanguage: string;
  localPort: number;
  busySelector: string;
  sites: {
    name: string;
    label: string;
    env_prefix: string;
    login: boolean;
    login_form: LoginForm;
    local_dir: string | null;
    dev_command: string;
    dev_env: Record<string, string>;
  }[];
};

export const workspace: WorkspaceData = JSON.parse(fs.readFileSync(path.join(__dirname, 'sites.json'), 'utf8'));

export type SiteLogin = { email: string; password: string };
export type BasicAuth = { username: string; password: string };

export type Site = {
  name: string;
  label: string;
  envPrefix: string;
  baseURL?: string;
  basicAuth?: BasicAuth;
  requiresLogin: boolean;
  login?: SiteLogin;
  loginForm: LoginForm;
  maskTexts: string[];
  localRepoDir?: string;
  devCommand: string;
  devEnv: Record<string, string>;
};

const env = (prefix: string, key: string) => process.env[`${prefix}_${key}`] || undefined;

export const localPort = workspace.localPort;

export const sites: Site[] = workspace.sites.map((data) => {
  const prefix = data.env_prefix;
  const email = env(prefix, 'EMAIL');
  const password = env(prefix, 'PASSWORD');
  const login = data.login && email && password ? { email, password } : undefined;
  const basicAuthUser = env(prefix, 'BASIC_AUTH_USER');
  const extraMasks = (env(prefix, 'MASK_TEXT') ?? '')
    .split(',')
    .map((text) => text.trim())
    .filter(Boolean);
  const baseURL = env(prefix, 'URL');
  assertNotProductionURL(data.name, baseURL);
  return {
    name: data.name,
    label: data.label,
    envPrefix: prefix,
    baseURL,
    basicAuth: basicAuthUser ? { username: basicAuthUser, password: env(prefix, 'BASIC_AUTH_PASSWORD') ?? '' } : undefined,
    requiresLogin: data.login,
    login,
    loginForm: data.login_form,
    maskTexts: login ? [login.email, ...extraMasks] : extraMasks,
    localRepoDir: data.local_dir ?? undefined,
    devCommand: data.dev_command,
    devEnv: data.dev_env,
  };
});

export const storageStatePath = (siteName: string) =>
  path.join(__dirname, '.auth', target, `${siteName}.json`);

export const evidenceDir = path.join(__dirname, 'evidence', target);

export const reconOutputDir = path.join(__dirname, 'recon-output', target);

export const uiAuditOutputDir = path.join(__dirname, 'ui-audit-output', target);
