// Renders every fixture through the real Python renderer, so the tests exercise the shipped template.
import { execFileSync } from 'node:child_process';
import { mkdirSync, rmSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

export default function setup() {
  const skill = fileURLToPath(new URL('../../../', import.meta.url));
  const out = fileURLToPath(new URL('../../test-results/reports/', import.meta.url));
  rmSync(out, { recursive: true, force: true });
  mkdirSync(out, { recursive: true });
  for (const scenario of ['healthy', 'blocked', 'busy', 'partial', 'hostile', 'legacy-v2']) {
    const fixtures = `${skill}tests/fixtures/${scenario}/`;
    const previous = scenario === 'busy' ? ['--previous', `${fixtures}previous.json`] : [];
    execFileSync('python3', [`${skill}scripts/render.py`, '--snapshot', `${fixtures}snapshot.json`, '--analysis', `${fixtures}analysis.json`, ...previous, '--out', `${out}${scenario}`], {
      env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' },
    });
  }
}
