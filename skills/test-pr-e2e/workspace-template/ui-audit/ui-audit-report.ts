export type Severity = 'high' | 'medium' | 'low';

export type Finding = { severity: Severity; check: string; message: string; detail?: string };

export type ViewportRun = { viewport: string; screenshot: string; findings: Finding[] };

export type Sighting = { viewport: string; message: string; detail?: string };

export type AggregatedFinding = { severity: Severity; check: string; seen: Sighting[] };

export type AuditResult = {
  url: string;
  runs: ViewportRun[];
  pageFindings: Finding[];
  consoleErrors: string[];
  failedRequests: string[];
};

const severityOrder: Record<Severity, number> = { high: 0, medium: 1, low: 2 };

export function aggregate(runs: ViewportRun[], pageFindings: Finding[]): AggregatedFinding[] {
  const byKey = new Map<string, AggregatedFinding>();
  const add = (viewport: string, finding: Finding) => {
    const key = `${finding.severity}|${finding.check}`;
    const entry = byKey.get(key) ?? { severity: finding.severity, check: finding.check, seen: [] };
    entry.seen.push({ viewport, message: finding.message, detail: finding.detail });
    byKey.set(key, entry);
  };
  for (const run of runs) for (const finding of run.findings) add(run.viewport, finding);
  for (const finding of pageFindings) add('whole page', finding);
  return [...byKey.values()].sort((a, b) => severityOrder[a.severity] - severityOrder[b.severity]);
}

export function countBySeverity(findings: AggregatedFinding[]): Record<Severity, number> {
  const counts: Record<Severity, number> = { high: 0, medium: 0, low: 0 };
  for (const finding of findings) counts[finding.severity]++;
  return counts;
}

export function renderMarkdown(result: AuditResult): string {
  const findings = aggregate(result.runs, result.pageFindings);
  const counts = countBySeverity(findings);
  const lines = [
    `# UI audit: ${result.url}`,
    '',
    'Heuristic pass. Every finding is a lead to confirm on the screenshot or in the browser, not a',
    'verdict. Contrast is approximate (text over images and gradients is not judged).',
    '',
    `Viewports: ${result.runs.map((run) => run.viewport).join(' / ')}`,
    '',
    `Findings: ${counts.high} high · ${counts.medium} medium · ${counts.low} low · ` +
      `${result.consoleErrors.length} console errors · ${result.failedRequests.length} failed requests`,
    '',
  ];

  for (const severity of ['high', 'medium', 'low'] as const) {
    const group = findings.filter((finding) => finding.severity === severity);
    if (group.length === 0) continue;
    lines.push(`## ${severity[0].toUpperCase()}${severity.slice(1)}`, '');
    for (const finding of group) {
      lines.push(`- **${finding.check}**`);
      const viewportsByText = new Map<string, string[]>();
      for (const seen of finding.seen) {
        const text = `${seen.message}${seen.detail ? ` (${seen.detail})` : ''}`;
        viewportsByText.set(text, [...(viewportsByText.get(text) ?? []), seen.viewport]);
      }
      for (const [text, viewports] of viewportsByText) lines.push(`  - ${viewports.join(', ')}: ${text}`);
    }
    lines.push('');
  }

  const listSection = (title: string, items: string[]) => {
    if (items.length === 0) return;
    lines.push(`## ${title}`, '', ...items.slice(0, 20).map((item) => `- \`${item}\``));
    if (items.length > 20) lines.push(`- … ${items.length - 20} more`);
    lines.push('');
  };
  listSection('Console errors', result.consoleErrors);
  listSection('Failed requests', result.failedRequests);

  lines.push('## Screenshots', '', ...result.runs.map((run) => `- ${run.viewport}: ${run.screenshot}`), '');
  return lines.join('\n');
}
