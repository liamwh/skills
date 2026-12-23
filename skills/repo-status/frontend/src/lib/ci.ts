// Turns collected runs, jobs and runners into what an operator needs: what is waiting, why, and for how long.
import type { CiAnalysis } from './schema/analysis';
import type { Job, PullRequest, Run, Runner, SnapshotV3 } from './schema/snapshot';
import { secondsBetween } from './time';

export type RunState = 'failed' | 'running' | 'queued' | 'waiting';

export interface Eta { median: number; samples: number; remaining: number }

export interface RunRow {
  run: Run;
  state: RunState;
  pr: PullRequest | undefined;
  job: Job | null;
  /** Why it is not running, or what failed, in plain words. */
  reason: string | null;
  seconds: number | null;
  eta: Eta | null;
  superseded: string | null;
  /** Jobs that have already failed while the run is still going. */
  failedJobs: string[];
}

const MIN_SAMPLES = 3;

/** Reusable workflows prefix every job ("ci / validation / Lint"); the last part tells jobs apart. */
export const shortJob = (name: string) => name.split(' / ').at(-1) ?? name;

export function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[mid]! : (sorted[mid - 1]! + sorted[mid]!) / 2;
}

/** Remaining time from successful runs of the same workflow. Null without enough comparable history. */
export function estimate(run: Run, history: Run[] | null, elapsed: number | null): Eta | null {
  if (elapsed === null || run.workflow_id === null || !history) return null;
  const durations = history
    .filter((r) => r.workflow_id === run.workflow_id && r.conclusion === 'success' && r.id !== run.id)
    .map((r) => secondsBetween(r.started_at ?? r.created_at, r.updated_at))
    .filter((s): s is number => s !== null && s > 0);
  if (durations.length < MIN_SAMPLES) return null;
  const mid = median(durations);
  return { median: mid, samples: durations.length, remaining: mid - elapsed };
}

function matches(runner: Runner, labels: string[]) {
  const have = new Set(runner.labels.map((l) => l.toLowerCase()));
  return labels.every((label) => have.has(label.toLowerCase()));
}

export function queueReason(job: Job, runners: Runner[] | null): string {
  if (job.status === 'waiting') return 'Waiting for approval or a deployment protection rule';
  if (job.status === 'pending') return 'Held by a concurrency group';
  if (!runners) return 'Queued; runner availability was not collected';
  const able = runners.filter((r) => matches(r, job.labels));
  if (!able.length) return 'Queued; no self-hosted runner has these labels';
  const online = able.filter((r) => r.status === 'online');
  if (!online.length) return 'Waiting for a runner: every matching runner is offline';
  if (online.every((r) => r.busy === true)) return 'Waiting for a runner: every matching runner is busy';
  return 'Queued although a matching runner is idle';
}

function stateOf(run: Run): RunState {
  if (run.status === 'completed') return 'failed';
  const jobs = run.jobs ?? [];
  if (run.status === 'in_progress' || jobs.some((j) => j.status === 'in_progress')) return 'running';
  if (run.status === 'waiting' || jobs.some((j) => j.status === 'waiting')) return 'waiting';
  return 'queued';
}

function supersededBy(run: Run, all: Run[], pr: PullRequest | undefined): string | null {
  if (pr && pr.head_sha !== run.head_sha) return 'The pull request has a newer commit';
  const newer = all.find(
    (r) => r.id !== run.id && r.workflow_id === run.workflow_id && r.head_branch === run.head_branch &&
      r.workflow_id !== null && (r.created_at ?? '') > (run.created_at ?? '') && r.head_sha !== run.head_sha,
  );
  return newer ? 'A newer run exists for this branch' : null;
}

const FAILED = new Set(['failure', 'timed_out', 'startup_failure', 'action_required']);

export function runRows(snapshot: SnapshotV3, analysis: CiAnalysis): RunRow[] {
  const prs = snapshot.pull_requests ?? [];
  const prFor = (run: Run) =>
    prs.find((p) => run.pr_numbers.includes(p.number)) ?? prs.find((p) => p.branch === run.head_branch && p.head_repo === snapshot.repository?.name_with_owner);
  const active = snapshot.active_runs ?? [];
  // A failure matters while it is still the newest result for an open pull request head or the default branch.
  const failed = (snapshot.recent_runs ?? []).filter((run) => {
    if (!FAILED.has(run.conclusion ?? '')) return false;
    const current = prs.some((p) => p.head_sha === run.head_sha) || run.head_sha === snapshot.default_sha;
    const retried = [...active, ...(snapshot.recent_runs ?? [])].some(
      (r) => r.id !== run.id && r.workflow_id === run.workflow_id && r.head_sha === run.head_sha && (r.created_at ?? '') > (run.created_at ?? ''),
    );
    return current && !retried;
  });
  return [...failed, ...active].map((run) => {
    const state = stateOf(run);
    const pr = prFor(run);
    const jobs = run.jobs ?? [];
    const job =
      (state === 'failed' ? jobs.find((j) => FAILED.has(j.conclusion ?? '')) : jobs.find((j) => j.status === 'in_progress') ?? jobs.find((j) => j.status !== 'completed')) ?? null;
    const since = state === 'running' ? (run.started_at ?? run.created_at) : state === 'failed' ? run.updated_at : (job?.created_at ?? run.created_at);
    const seconds = secondsBetween(since, snapshot.timestamp);
    let reason: string | null = null;
    if (state === 'failed') {
      reason = analysis.failures.find((f) => f.run_id === run.id)?.summary ?? (job?.step ? `Failed at step ${job.step}` : 'Failure reason not collected');
    } else if (state !== 'running') {
      reason = job ? queueReason(job, snapshot.runners) : run.status === 'waiting' ? 'Waiting for approval or a deployment protection rule' : run.status === 'pending' ? 'Held by a concurrency group' : 'Queued; jobs not listed yet';
    }
    const broken = state === 'failed' ? [] : jobs.filter((j) => FAILED.has(j.conclusion ?? ''));
    return {
      run, state, pr, job, reason, seconds,
      failedJobs: broken.map((j) => j.name),
      eta: state === 'running' ? estimate(run, snapshot.recent_runs, seconds) : null,
      superseded: state === 'failed' ? null : supersededBy(run, active, pr),
    };
  });
}

export interface Bar { job: Job; run: Run; start: number; end: number; queued: boolean }
export interface Lane { runner: string; bars: Bar[] }

/** Jobs of active runs on a shared time axis (seconds before the snapshot), one lane per runner. */
export function timeline(snapshot: SnapshotV3): { lanes: Lane[]; span: number } {
  const bars: (Bar & { runner: string })[] = [];
  for (const run of snapshot.active_runs ?? []) {
    for (const job of run.jobs ?? []) {
      const queued = !job.started_at || job.status === 'queued' || job.status === 'waiting' || job.status === 'pending';
      const from = secondsBetween(queued ? job.created_at : job.started_at, snapshot.timestamp);
      if (from === null || from < 0) continue;
      const to = job.completed_at && job.status === 'completed' ? (secondsBetween(job.completed_at, snapshot.timestamp) ?? 0) : 0;
      const hosted = job.runner_name?.startsWith('GitHub Actions') ? 'GitHub-hosted' : job.runner_name;
      bars.push({ job, run, start: from, end: Math.max(0, to), queued, runner: queued ? 'Not yet on a runner' : (hosted ?? 'Runner not reported') });
    }
  }
  const names = [...new Set(bars.map((b) => b.runner))].sort((a, b) => Number(a === 'Not yet on a runner') - Number(b === 'Not yet on a runner') || a.localeCompare(b));
  return { lanes: names.map((runner) => ({ runner, bars: bars.filter((b) => b.runner === runner) })), span: Math.max(60, ...bars.map((b) => b.start)) };
}

export function runnerSummary(runners: Runner[] | null) {
  if (!runners) return null;
  const online = runners.filter((r) => r.status === 'online');
  return { total: runners.length, online: online.length, busy: online.filter((r) => r.busy === true).length };
}
