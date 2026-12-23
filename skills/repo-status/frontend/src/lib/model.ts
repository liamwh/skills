// Joins deterministic evidence with the agent's analysis into the rows each section draws.
import type { Agent, AttentionItem, PullRequestAssessment, Readiness, WorktreeAssessment } from './schema/analysis';
import type { Payload } from './schema/payload';
import type { PullRequest, Worktree } from './schema/snapshot';
import { branchName } from './text';
import { laneOrder } from './semantics';

export interface PrRow {
  pr: PullRequest;
  assessment: PullRequestAssessment | undefined;
  readiness: Readiness;
  ci: PullRequestAssessment['required_ci'];
  review: PullRequestAssessment['review'];
  risk: PullRequestAssessment['integration_risk'];
  owner: string;
  agent: Agent | undefined;
  dependsOn: number[];
  release: PullRequestAssessment['release'];
  lastActivity: string | null;
  nextAction: string;
  rank: number;
}

export const readinessRank: Record<Readiness, number> = {
  ready: 0, requires_changes: 1, blocked: 2, awaiting_review: 3, awaiting_dependency: 4, unknown: 5, awaiting_ci: 6, wip: 7,
};

const FAILING = new Set(['failure', 'timed_out', 'startup_failure', 'action_required', 'error', 'cancelled']);

/** CI state from collected checks, used only when the analysis has no assessment. */
export function ciFromChecks(pr: PullRequest): PullRequestAssessment['required_ci'] {
  if (pr.checks === null) return 'unknown';
  const required = pr.checks.filter((c) => c.required === true);
  const checks = required.length ? required : pr.checks;
  if (!checks.length) return 'none';
  if (checks.some((c) => FAILING.has(c.conclusion ?? ''))) return 'failing';
  if (checks.some((c) => c.status === 'in_progress')) return 'running';
  if (checks.some((c) => c.status !== 'completed')) return 'queued';
  return 'passing';
}

export function prRows({ snapshot, analysis }: Payload): PrRow[] {
  return (snapshot.pull_requests ?? []).map((pr) => {
    const assessment = analysis.pull_requests.find((a) => a.number === pr.number);
    const agent = analysis.agents.find((a) => a.id === assessment?.agent_id) ?? analysis.agents.find((a) => a.prs.includes(pr.number));
    const declared = analysis.integration.dependencies.filter((d) => d.from === pr.number).map((d) => d.on);
    const readiness = assessment?.readiness ?? 'unknown';
    return {
      pr, assessment, agent, readiness,
      ci: assessment?.required_ci ?? ciFromChecks(pr),
      review: assessment?.review ?? 'unknown',
      risk: assessment?.integration_risk ?? 'unknown',
      owner: agent?.name ?? assessment?.owner ?? 'Unknown owner',
      dependsOn: [...new Set([...(assessment?.depends_on ?? []), ...declared])].sort((a, b) => a - b),
      release: assessment?.release ?? 'undecided',
      lastActivity: assessment?.last_activity_at ?? pr.updated_at,
      nextAction: assessment?.next_action ?? 'Assess this pull request',
      rank: readinessRank[readiness],
    };
  }).sort((a, b) => a.rank - b.rank || (b.lastActivity ?? '').localeCompare(a.lastActivity ?? ''));
}

export function attentionSorted(items: AttentionItem[]): AttentionItem[] {
  return [...items].sort((a, b) => laneOrder.indexOf(a.lane) - laneOrder.indexOf(b.lane) || a.priority.localeCompare(b.priority));
}

export type WorktreeGroup = 'current' | 'recovery' | 'stale' | 'done' | 'unassessed';

export const worktreeGroups: Record<WorktreeGroup, string> = {
  current: 'In current work',
  recovery: 'Recovery',
  stale: 'Possibly stale',
  done: 'Finished',
  unassessed: 'Not assessed',
};

export interface WorktreeRow {
  tree: Worktree;
  assessment: WorktreeAssessment | undefined;
  branch: string | null;
  pr: number | null;
  agent: string | null;
  group: WorktreeGroup;
}

export function worktreeRows({ snapshot, analysis }: Payload): WorktreeRow[] {
  const repo = snapshot.repository?.name_with_owner;
  const rows = (snapshot.worktrees ?? []).map((tree): WorktreeRow => {
    const assessment = analysis.worktrees.find((a) => a.path === tree.path);
    const branch = branchName(tree.branch);
    const pr = assessment?.pr ?? snapshot.pull_requests?.find((p) => p.branch === branch && p.head_repo === repo && branch !== null)?.number ?? null;
    const agent =
      analysis.agents.find((a) => a.id === assessment?.agent_id) ?? analysis.agents.find((a) => a.worktrees.includes(tree.path));
    const d = assessment?.disposition ?? 'unknown';
    // Uncommitted or unpushed work keeps a tree in current work unless it was explicitly marked for recovery.
    const unsaved = tree.dirty === true || (tree.vs_remote?.ahead ?? 0) > 0;
    const group: WorktreeGroup =
      d === 'recovery' ? 'recovery'
      : d === 'active' || d === 'keep' || pr !== null ? 'current'
      : d === 'safe_to_remove' ? 'done'
      : d === 'review_before_removal' ? 'stale'
      : unsaved ? 'current' : 'unassessed';
    return { tree, assessment, branch, pr, agent: agent?.name ?? null, group };
  });
  const order = Object.keys(worktreeGroups);
  return rows.sort((a, b) => order.indexOf(a.group) - order.indexOf(b.group) || (b.tree.last_commit_at ?? '').localeCompare(a.tree.last_commit_at ?? ''));
}

export interface Blocker { label: string; detail: string; href: string }

export function blockers({ analysis }: Payload): Blocker[] {
  const gates = (analysis.release?.gates ?? [])
    .filter((g) => g.state === 'failed' || g.state === 'blocked')
    .map((g): Blocker => ({ label: g.label, detail: g.detail ?? 'Release gate', href: '#release' }));
  const items = analysis.attention
    .filter((a) => a.blocks.length && a.lane !== 'deferred')
    .map((a): Blocker => ({ label: a.title, detail: `Blocks ${a.blocks.join(' and ')}`, href: `#item-${a.id}` }));
  return [...items, ...gates];
}

/** Sources whose failure means an absence in the report is not evidence of health. */
export function coverageGaps({ snapshot }: Payload) {
  return snapshot.coverage.filter((c) => c.state === 'partial' || c.state === 'unavailable');
}
