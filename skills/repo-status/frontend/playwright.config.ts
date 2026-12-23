import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  globalSetup: './tests/e2e/setup.ts',
  outputDir: './test-results/output',
  reporter: [['list']],
  fullyParallel: true,
  use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 }, timezoneId: 'UTC', locale: 'en-GB' },
  projects: [
    { name: 'e2e', testMatch: /.*\.spec\.ts/ },
    { name: 'screenshots', testMatch: /screenshots\.ts/ },
  ],
});
