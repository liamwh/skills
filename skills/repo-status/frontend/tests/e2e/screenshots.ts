// Review images for each area in both themes, written to docs/repo-status/screenshots.
import { test } from '@playwright/test';
import { fileURLToPath } from 'node:url';
import { open } from './reports';

const out = fileURLToPath(new URL('../../../../../docs/repo-status/screenshots/', import.meta.url));
const areas = ['attention', 'agents', 'pull-requests', 'ci', 'integration', 'release', 'worktrees'];

for (const scheme of ['light', 'dark'] as const) {
  test(`${scheme} screenshots`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: scheme, reducedMotion: 'reduce' });
    await open(page, 'busy');
    await page.screenshot({ path: `${out}overview-${scheme}.png` });
    for (const area of areas) {
      const section = page.locator(`#${area}`);
      const box = (await section.boundingBox())!;
      // Long inventories are cropped to their first screen and a half; the rest repeats the same rows.
      await page.screenshot({ path: `${out}${area}-${scheme}.png`, fullPage: true, clip: { ...box, y: box.y + (await page.evaluate(() => scrollY)), height: Math.min(box.height, 1300) } });
    }
    await page.setViewportSize({ width: 390, height: 844 });
    await page.evaluate(() => scrollTo(0, 0));
    await page.screenshot({ path: `${out}mobile-overview-${scheme}.png` });
  });
}
