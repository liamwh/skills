import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { estimate, queueReason, runRows } from '../../src/lib/ci';
import { prRows, worktreeRows } from '../../src/lib/model';
import { composePrompt } from '../../src/lib/prompt';
import { AnalysisV3 } from '../../src/lib/schema/analysis';
import type { Payload } from '../../src/lib/schema/payload';
import { SnapshotV3, type Job, type Run, type Runner } from '../../src/lib/schema/snapshot';
import { safeHref } from '../../src/lib/text';
import { age } from '../../src/lib/time';

const fixture = (scenario: string, name: string) => JSON.parse(readFileSync(new URL(`../../../tests/fixtures/${scenario}/${name}.json`, import.meta.url), 'utf8'));
const load = (scenario: string): Payload => ({
  generator_version: 'test',
  snapshot: SnapshotV3.parse(fixture(scenario, 'snapshot')),
  analysis: AnalysisV3.parse(fixture(scenario, 'analysis')),
  legacy_analysis: false, previous: null, changes: null, overlaps: [],
});

test('times are measured from the snapshot, not from now', () => {
  expect(age('2020-01-01T10:00:00Z', '2020-01-01T13:05:00Z')).toBe('3h 5m ago');
  expect(age(null, '2020-01-01T13:05:00Z')).toBeNull();
});

test('only https links without credentials are followed', () => {
  expect(safeHref('javascript:alert(1)')).toBeNull();
  expect(safeHref('data:text/html,x')).toBeNull();
  expect(safeHref('http://example.com')).toBeNull();
  const login = new URL('https://example.com');
  [login.username, login.password] = ['someone', 'pw'];
  expect(safeHref(login.href)).toBeNull();
  expect(safeHref('https://example.com/x')).toBe('https://example.com/x');
});

describe('queue reasons come from runner evidence', () => {
  const job = { status: 'queued', labels: ['self-hosted', 'linux'] } as Job;
  const runner = (status: string, busy: boolean) => ({ name: 'r', os: null, status, busy, labels: ['self-hosted', 'Linux'] }) as Runner;
  test('all matching runners busy', () => expect(queueReason(job, [runner('online', true)])).toContain('every matching runner is busy'));
  test('idle runner available', () => expect(queueReason(job, [runner('online', false)])).toContain('idle'));
  test('offline', () => expect(queueReason(job, [runner('offline', false)])).toContain('offline'));
  test('unknown is said to be unknown', () => expect(queueReason(job, null)).toContain('not collected'));
  test('approval is not a runner problem', () => expect(queueReason({ ...job, status: 'waiting' }, [])).toContain('approval'));
});

test('no estimate without three comparable successful runs', () => {
  const run = (id: number) => ({ id, workflow_id: 1, conclusion: 'success', started_at: '2020-01-01T10:00:00Z', created_at: null, updated_at: '2020-01-01T10:20:00Z' }) as Run;
  expect(estimate(run(1), [run(2), run(3)], 60)).toBeNull();
  expect(estimate(run(1), [run(2), run(3), run(4)], 60)).toEqual({ median: 1200, samples: 3, remaining: 1140 });
});

test('pull requests are ordered by what can be acted on, not by number', () => {
  const rows = prRows(load('busy'));
  expect(rows.slice(0, 2).map((r) => r.readiness)).toEqual(['ready', 'ready']);
  expect(rows.at(-1)!.readiness).toBe('wip');
});

test('an unassessed pull request is never shown as ready', () => {
  const payload = load('healthy');
  payload.analysis.pull_requests = [];
  expect(prRows(payload).map((r) => r.readiness)).toEqual(['unknown', 'unknown']);
});

test('uncommitted work is not grouped as finished or unassessed', () => {
  const rows = worktreeRows(load('blocked'));
  expect(rows.find((r) => r.tree.path === '/work/orphan')!.group).toBe('recovery');
  expect(rows.find((r) => r.tree.path === '/work/ledger')!.group).toBe('current');
});

test('current failures and superseded runs are identified', () => {
  const payload = load('busy');
  const rows = runRows(payload.snapshot, payload.analysis.ci);
  expect(rows.filter((r) => r.state === 'failed').map((r) => r.run.id)).toEqual([699]);
  expect(rows.find((r) => r.run.id === 701)!.superseded).toContain('newer commit');
});

test('a failed job is shown while its run is still going', () => {
  const payload = load('busy');
  payload.snapshot.active_runs![0]!.jobs![1]!.conclusion = 'failure';
  const row = runRows(payload.snapshot, payload.analysis.ci).find((r) => r.run.id === 700)!;
  expect(row.state).toBe('running');
  expect(row.failedJobs).toEqual(['browser']);
});

test('a copied prompt stands alone', () => {
  const payload = load('busy');
  const item = payload.analysis.attention.find((a) => a.id === 'rounding')!;
  const text = composePrompt(item.prompt!, payload.analysis.agents, payload.snapshot.pull_requests, payload.snapshot.timestamp);
  for (const part of ['To: Existing agent marten (id a-marten)', 'Task: Settlement rounding', 'Pull request: #203', 'https://github.com/acme/ledger-platform/pull/203', 'Observed issue:', 'Proposed approach:', 'Required validation:', 'Expected outcome:', payload.snapshot.timestamp]) {
    expect(text).toContain(part);
  }
});
