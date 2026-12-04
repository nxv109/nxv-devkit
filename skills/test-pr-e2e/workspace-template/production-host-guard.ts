const PRODUCTION_HOST_PARTS = new Set(['prod', 'prd', 'production', 'live']);

export function looksLikeProductionHost(host: string): boolean {
  return host
    .toLowerCase()
    .split(/[.-]/)
    .some((part) => PRODUCTION_HOST_PARTS.has(part));
}

export function assertNotProductionURL(siteName: string, url: string | undefined): void {
  if (!url) return;
  const host = new URL(url).hostname;
  if (!looksLikeProductionHost(host)) return;
  if (host === process.env.E2E_ALLOW_HOST?.trim().toLowerCase()) return;
  throw new Error(
    `${siteName}: ${host} looks like a production host. These checks run on staging or a local build only. ` +
      `If it really is not production, set E2E_ALLOW_HOST=${host} for this run.`,
  );
}
