import { expect, type Page } from '@playwright/test';

export const report = (scenario: string) => new URL(`../../test-results/reports/${scenario}/report.html`, import.meta.url).href;

/** Opens a report and records anything a self-contained file must never do. */
export async function open(page: Page, scenario: string) {
  const problems: string[] = [];
  page.on('console', (m) => {
    if (m.type() === 'error' || m.type() === 'warning') problems.push(m.text());
  });
  page.on('pageerror', (e) => problems.push(String(e)));
  page.on('request', (r) => {
    if (!/^(file|data):/.test(r.url())) problems.push(`network request: ${r.url()}`);
  });
  await page.goto(report(scenario));
  await expect(page.locator('main, h1').first()).toBeVisible();
  return problems;
}
