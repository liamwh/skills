// The snapshot contract: what scripts/snapshot.py collects. Deterministic evidence only.
// `null` always means "not collected", never "zero" or "none".
import { z } from 'zod';

export const SNAPSHOT_VERSION = 3;

const Str = z.string();
const NStr = z.string().nullable();
const NInt = z.number().int().nullable();

/** Commits ahead of and behind the comparison point; null when the objects are not available locally. */
export const Divergence = z.object({ ahead: z.number().int(), behind: z.number().int() }).nullable();

export const Worktree = z.object({
  path: Str,
  /** Short display name. */
  name: Str,
  head: NStr,
  /** Canonical ref such as refs/heads/main; null when detached. */
  branch: NStr,
  detached: z.boolean(),
  locked: z.boolean(),
  prunable: z.boolean(),
  /** False when the directory is missing or git cannot read it. */
  available: z.boolean(),
  dirty: z.boolean().nullable(),
  changes: z.object({ staged: z.number().int(), unstaged: z.number().int(), untracked: z.number().int() }).nullable(),
  last_commit_at: NStr,
  last_commit_subject: NStr,
  remote_branch: z.enum(['present', 'missing', 'unknown', 'none']),
  vs_default: Divergence,
  /** ahead = unpushed commits. */
  vs_remote: Divergence,
});
export type Worktree = z.infer<typeof Worktree>;

export const Branch = z.object({
  name: Str,
  sha: Str,
  committed_at: NStr,
  upstream: NStr,
  remote_sha: NStr,
  worktree: NStr,
  vs_default: Divergence,
  vs_remote: Divergence,
});
export type Branch = z.infer<typeof Branch>;

export const Check = z.object({
  name: Str,
  status: Str,
  conclusion: NStr,
  url: NStr,
  started_at: NStr,
  completed_at: NStr,
  /** null when branch protection could not be read. */
  required: z.boolean().nullable(),
});
export type Check = z.infer<typeof Check>;

export const Review = z.object({ state: Str, commit_id: NStr, submitted_at: NStr, author: NStr });

export const PullRequest = z.object({
  number: z.number().int(),
  title: Str,
  url: Str,
  author: NStr,
  branch: Str,
  base: Str,
  head_sha: Str,
  head_repo: NStr,
  draft: z.boolean(),
  mergeable: z.boolean().nullable(),
  mergeable_state: NStr,
  review_decision: NStr,
  created_at: NStr,
  updated_at: NStr,
  additions: NInt,
  deletions: NInt,
  labels: z.array(Str),
  requested_reviewers: z.array(Str),
  changed_files: z.array(Str).nullable(),
  checks: z.array(Check).nullable(),
  reviews: z.array(Review).nullable(),
  required_checks: z.array(Str).nullable(),
  unresolved_threads: NInt,
});
export type PullRequest = z.infer<typeof PullRequest>;

export const Job = z.object({
  id: z.number().int(),
  name: Str,
  status: Str,
  conclusion: NStr,
  created_at: NStr,
  started_at: NStr,
  completed_at: NStr,
  runner_name: NStr,
  runner_group: NStr,
  labels: z.array(Str),
  url: NStr,
  /** Name of the step running now, or of the step that failed. */
  step: NStr,
});
export type Job = z.infer<typeof Job>;

export const Run = z.object({
  id: z.number().int(),
  name: Str,
  status: Str,
  conclusion: NStr,
  event: NStr,
  attempt: NInt,
  workflow_id: NInt,
  head_branch: NStr,
  head_sha: Str,
  url: NStr,
  created_at: NStr,
  started_at: NStr,
  updated_at: NStr,
  pr_numbers: z.array(z.number().int()),
  /** null when jobs could not be listed. Not collected for most completed runs. */
  jobs: z.array(Job).nullable(),
});
export type Run = z.infer<typeof Run>;

export const Runner = z.object({
  name: Str,
  os: NStr,
  status: Str,
  busy: z.boolean().nullable(),
  labels: z.array(Str),
});
export type Runner = z.infer<typeof Runner>;

export const ReleaseRecord = z.object({
  tag_name: Str,
  published_at: NStr,
  draft: z.boolean(),
  prerelease: z.boolean(),
  url: NStr,
});

export const Deployment = z.object({
  id: z.number().int(),
  sha: Str,
  ref: Str,
  environment: Str,
  created_at: NStr,
  /** Latest deployment status, e.g. success; null when not fetched. */
  state: NStr,
  url: NStr,
});

export const Tag = z.object({ name: Str, commit: Str });

/** Agent-harness processes whose working directory is inside a worktree. Command name only, never arguments. */
export const Process = z.object({ pid: z.number().int(), command: Str, worktree: Str });

/** Optional coordination sources (hcom). Self-reported status, so never proof of activity. */
export const CoordinationAgent = z.object({
  source: Str,
  name: Str,
  tool: NStr,
  status: NStr,
  status_at: NStr,
  worktree: NStr,
});

export const Coverage = z.object({
  source: z.enum([
    'repository', 'worktrees', 'branches', 'remote_heads', 'tags', 'pull_requests', 'pr_details', 'branch_protection',
    'review_threads', 'active_runs', 'jobs', 'recent_runs', 'runners', 'releases', 'deployments', 'processes', 'coordination',
  ]),
  state: z.enum(['complete', 'partial', 'unavailable', 'not_configured']),
  detail: NStr,
});
export type Coverage = z.infer<typeof Coverage>;

export const SnapshotV3 = z.object({
  schema_version: z.literal(3),
  timestamp: Str,
  hostname: Str,
  repository: z.object({ name_with_owner: Str, url: NStr, default_branch: NStr }).nullable(),
  default_sha: NStr,
  worktrees: z.array(Worktree).nullable(),
  branches: z.array(Branch).nullable(),
  remote_heads: z.record(Str, Str).nullable(),
  local_tags: z.array(Tag).nullable(),
  remote_tags: z.array(Tag).nullable(),
  pull_requests: z.array(PullRequest).nullable(),
  active_runs: z.array(Run).nullable(),
  recent_runs: z.array(Run).nullable(),
  runners: z.array(Runner).nullable(),
  releases: z.array(ReleaseRecord).nullable(),
  deployments: z.array(Deployment).nullable(),
  processes: z.array(Process).nullable(),
  coordination_agents: z.array(CoordinationAgent).nullable(),
  coverage: z.array(Coverage),
  errors: z.array(z.object({ source: Str, message: Str })),
});
export type SnapshotV3 = z.infer<typeof SnapshotV3>;
