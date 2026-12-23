import { expect, test } from '@playwright/test';
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { open, report } from './reports';

for (const scenario of ['healthy', 'blocked', 'busy', 'partial', 'hostile', 'legacy-v2']) {
  test(`${scenario}: opens from file:// with no errors and no network`, async ({ page }) => {
    const problems = await open(page, scenario);
    await expect(page.locator('section[id]')).toHaveCount(10);
    expect(problems).toEqual([]);
  });
}

test('the overview answers who to talk to, what to ask and what is ready, above the fold', async ({ page }) => {
  await open(page, 'busy');
  const slip = page.getByTestId('next-action');
  await expect(slip).toBeInViewport();
  await expect(slip).toContainText('Tell marten');
  await expect(slip).toContainText('Reproduce with the failing seed');
  await expect(page.getByTestId('answer-merge')).toContainText('#201');
  await expect(page.getByTestId('answer-leave')).toContainText('kestrel');
  await expect(page.getByTestId('answer-leave')).not.toContainText('marten');
  await expect(page.getByTestId('answer-blocking')).toBeInViewport();
  await expect(page.getByTestId('answer-ci')).toContainText('2 of 2 online runners busy');
});

test('the attention queue puts the P0 first and offers prompts only where something should be sent', async ({ page }) => {
  await open(page, 'busy');
  const items = page.getByTestId('attention-item');
  await expect(items.first()).toContainText('P0');
  await expect(page.locator('#item-ci').getByRole('button', { name: /Copy prompt/ })).toHaveCount(0);
  await expect(page.locator('#item-rounding').getByRole('button', { name: /Copy prompt for marten/ })).toBeVisible();
  await page.getByRole('button', { name: 'By owner' }).click();
  await expect(page.getByRole('heading', { name: /^marten/ })).toBeVisible();
});

test('navigation anchors move to their sections', async ({ page }) => {
  await open(page, 'busy');
  const nav = page.getByRole('navigation', { name: 'Report sections' });
  for (const [label, id] of [['Pull requests', 'pull-requests'], ['Release', 'release'], ['Evidence', 'evidence']]) {
    await nav.getByRole('link', { name: new RegExp(`^${label}`) }).click();
    await expect(page.locator(`#${id}`)).toBeInViewport();
    await expect(page).toHaveURL(new RegExp(`#${id}$`));
  }
});

test('pull request table: actionability order, sorting, filtering, columns, resizing and details', async ({ page }) => {
  await open(page, 'busy');
  const table = page.getByTestId('table-pull-requests');
  const rows = table.locator('tbody tr[data-row]');
  await expect(rows.first()).toHaveAttribute('data-row', /20[19]/);

  await table.getByRole('button', { name: 'Pull request', exact: true }).click();
  await expect(rows.first()).toHaveAttribute('data-row', '201');
  await table.getByRole('button', { name: 'Pull request', exact: true }).click();
  await expect(rows.first()).toHaveAttribute('data-row', '209');
  await table.getByRole('button', { name: 'Agent or owner', exact: true }).click({ modifiers: ['Shift'] });
  await expect(table.locator('th[aria-sort="descending"], th[aria-sort="ascending"]')).toHaveCount(2);

  await table.locator('summary', { hasText: 'Readiness' }).click();
  await table.getByRole('checkbox', { name: 'Ready to merge' }).check();
  await expect(rows).toHaveCount(2);
  await table.getByRole('button', { name: 'Clear filters' }).click();
  await expect(rows).toHaveCount(9);

  await table.getByRole('searchbox').fill('rounding');
  await expect(rows).toHaveCount(2);
  await table.getByRole('searchbox').fill('');

  await table.locator('summary', { hasText: 'Columns' }).click();
  await table.getByRole('checkbox', { name: 'Risk' }).uncheck();
  await expect(table.locator('th', { hasText: 'Risk' })).toHaveCount(0);
  await page.keyboard.press('Escape');

  const header = table.locator('th', { hasText: 'Next action' });
  const before = (await header.boundingBox())!.width;
  const handle = header.getByRole('button', { name: /Resize/ });
  await handle.focus();
  for (let i = 0; i < 6; i++) await page.keyboard.press('ArrowRight');
  expect((await header.boundingBox())!.width).toBeGreaterThan(before + 40);

  await table.getByRole('button', { name: /Details for #203/ }).click();
  const detail = table.getByTestId('pr-detail');
  await expect(detail).toContainText('crates/money/src/rounding.rs');
  await expect(detail).toContainText('ci / verify');
  await expect(detail).toContainText(/[0-9a-f]{40}/);
  await detail.getByTestId('evidence').locator('summary').click();
  await expect(detail).toContainText('snapshot.pull_requests');
});

test('thirty-four worktrees paginate, group and show full paths on demand', async ({ page }) => {
  await open(page, 'busy');
  const table = page.getByTestId('table-worktrees');
  const rows = table.locator('tbody tr[data-row]');
  await expect(rows).toHaveCount(25);
  await table.getByRole('button', { name: 'Next' }).click();
  await expect(rows).toHaveCount(9);
  await page.locator('#worktrees').getByRole('button', { name: /^Recovery/ }).click();
  await expect(rows).toHaveCount(1);
  await expect(table).toContainText('No remote branch');
  await table.getByRole('button', { name: /Details for never-pushed/ }).click();
  await expect(table.getByTestId('worktree-detail')).toContainText('/work/never-pushed');
  await expect(table).not.toContainText('refs/heads/main');
});

test('copy prompt puts a complete prompt on the clipboard', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write']);
  await open(page, 'busy');
  await page.getByTestId('next-action').getByRole('button', { name: /Copy prompt/ }).click();
  await expect(page.getByTestId('next-action')).toContainText('Prompt copied');
  const text = await page.evaluate(() => navigator.clipboard.readText());
  expect(text).toContain('To: Existing agent marten (id a-marten)');
  expect(text).toContain('Required validation:');
});

test('without clipboard access the prompt is offered as selected text', async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'clipboard', { value: { writeText: () => Promise.reject(new Error('denied')) } });
    document.execCommand = () => false;
  });
  await open(page, 'busy');
  await page.getByTestId('next-action').getByRole('button', { name: /Copy prompt/ }).click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toContainText('blocked copying');
  const area = dialog.getByRole('textbox');
  await expect(area).toHaveValue(/Observed issue:/);
  expect(await area.evaluate((e: HTMLTextAreaElement) => e.selectionEnd - e.selectionStart === e.value.length)).toBe(true);
  await page.keyboard.press('Escape');
  await expect(dialog).toBeHidden();
});

test('theme follows the system until overridden, and the override survives a reload', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' });
  await open(page, 'healthy');
  const html = page.locator('html');
  await expect(html).toHaveAttribute('data-theme', 'dark');
  await page.getByRole('button', { name: 'Light theme' }).click();
  await expect(html).toHaveAttribute('data-theme', 'light');
  await page.reload();
  await expect(html).toHaveAttribute('data-theme', 'light');
  await page.getByRole('button', { name: 'System theme' }).click();
  await expect(html).toHaveAttribute('data-theme', 'dark');
});

test('keyboard users can skip to the queue, open rows and read prompts', async ({ page }) => {
  await open(page, 'busy');
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link', { name: 'Skip to attention queue' })).toBeFocused();
  const row = page.getByRole('button', { name: /Details for #201/ });
  await row.focus();
  await page.keyboard.press('Enter');
  await expect(row).toHaveAttribute('aria-expanded', 'true');
  const read = page.getByTestId('next-action').getByRole('button', { name: /Read the prompt/ });
  await read.focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('dialog')).toBeVisible();
});

for (const [name, width, height] of [['tablet', 820, 1180], ['mobile', 390, 844]] as const) {
  test(`${name}: no sideways page scroll, and the next action is visible`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await open(page, 'busy');
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
    await expect(page.getByTestId('next-action').getByRole('button', { name: /Copy prompt/ })).toBeInViewport();
  });
}

test('partial and unknown data never read as healthy', async ({ page }) => {
  await open(page, 'partial');
  await expect(page.locator('#overview')).toContainText('Missing data is not good news');
  await expect(page.getByTestId('next-action')).toContainText('evidence is incomplete');
  await expect(page.getByTestId('answer-ci')).toContainText('could not be collected');
  await expect(page.locator('#ci')).toContainText('CI may be busy or failing');
  await expect(page.locator('#pull-requests')).toContainText('Not assessed');
  await expect(page.getByTestId('coverage')).toContainText('Unavailable');
});

test('release facts stay separate and a mismatched tag is flagged', async ({ page }) => {
  await open(page, 'blocked');
  const release = page.locator('#release');
  await expect(release.getByTestId('tags')).toContainText('Mismatch');
  await expect(release.locator('[data-testid=progression] > li')).toHaveCount(7);
  await expect(release).toContainText('Not verified');
  await expect(release.getByTestId('gates')).toContainText('Required checks pass');
});

test('a version 2 analysis says there is no coordination analysis', async ({ page }) => {
  await open(page, 'legacy-v2');
  await expect(page.getByTestId('next-action')).toContainText('no coordination analysis');
});

test('malicious metadata is shown as text and never runs', async ({ page }) => {
  await open(page, 'hostile');
  await expect(page.locator('#pull-requests')).toContainText('<img src=x onerror=window.__pwned=2>');
  for (const button of await page.getByRole('button', { name: /^Details for/ }).all()) await button.click();
  expect(await page.evaluate(() => (window as unknown as { __pwned?: number }).__pwned)).toBeUndefined();
  expect(await page.locator('img, iframe, svg[onload]').count()).toBe(0);
  const hrefs = await page.locator('a[href]').evaluateAll((links) => links.map((a) => a.getAttribute('href')!));
  expect(hrefs.filter((h) => !h.startsWith('#') && !h.startsWith('https://'))).toEqual([]);
});

test('data that does not match the dashboard shows a diagnostic, not a blank page', async ({ page }) => {
  const html = readFileSync(fileURLToPath(report('healthy')), 'utf8').replace('"schema_version":3', '"schema_version":99');
  const broken = fileURLToPath(new URL('../../test-results/reports/broken.html', import.meta.url));
  writeFileSync(broken, html);
  await page.goto(`file://${broken}`);
  await expect(page.getByRole('heading', { name: 'This report cannot be drawn' })).toBeVisible();
});
