// The analysis contract: what the agent writes after reading the snapshot.
// This file is the single source of truth. `bun run emit-schema` turns it into
// schemas/analysis.v3.schema.json, which the Python renderer validates against.
// Everything the dashboard needs to decide, group, colour or link is a field here,
// so the frontend never parses prose to find out what state something is in.
import { z } from 'zod';

export const ANALYSIS_VERSION = 3;

/** How well the claim is backed. `verified` needs at least one evidence entry. */
export const Confidence = z.enum(['verified', 'reported', 'inferred', 'unknown']);
export type Confidence = z.infer<typeof Confidence>;

/** Snapshot field paths ("open_prs[number=134].checks"), commands, https URLs or agent messages. */
const Evidence = z.array(z.string().min(1)).default([]);

const judged = { confidence: Confidence, evidence: Evidence };

export const Priority = z.enum(['P0', 'P1', 'P2', 'P3']);
export type Priority = z.infer<typeof Priority>;

/** Who should do what next. `leave_alone` means the owner is on a good trajectory. */
export const Interaction = z.enum(['existing_agent', 'new_agent', 'decide', 'wait', 'leave_alone']);
export type Interaction = z.infer<typeof Interaction>;

export const Lane = z.enum(['decision', 'intervention', 'new_agent', 'waiting', 'progressing', 'deferred']);
export type Lane = z.infer<typeof Lane>;

export const Owner = z.strictObject({
  kind: z.enum(['agent', 'human', 'unknown']),
  /** Agent id from `agents[].id` when kind is agent. */
  id: z.string().optional(),
  name: z.string().optional(),
});
export type Owner = z.infer<typeof Owner>;

/** A steering prompt. The dashboard composes the final text from these fields, so every prompt has the same shape. */
export const Prompt = z.strictObject({
  recipient: z.strictObject({
    mode: z.enum(['existing', 'new']),
    agent_id: z.string().optional(),
    label: z.string().optional(),
  }),
  task: z.string().min(1),
  pr: z.number().int().optional(),
  observed_issue: z.string().min(1),
  proposed_solution: z.string().min(1),
  validation: z.array(z.string().min(1)).min(1),
  expected_outcome: z.string().min(1),
});
export type Prompt = z.infer<typeof Prompt>;

export const Refs = z.strictObject({
  prs: z.array(z.number().int()).default([]),
  branches: z.array(z.string()).default([]),
  /** Worktree paths exactly as they appear in the snapshot. */
  worktrees: z.array(z.string()).default([]),
  runs: z.array(z.number().int()).default([]),
  release: z.string().optional(),
});
export type Refs = z.infer<typeof Refs>;

export const Agent = z.strictObject({
  id: z.string().min(1),
  name: z.string().min(1),
  /** Harness, e.g. omp, claude-code, codex. */
  kind: z.string().optional(),
  task: z.string(),
  prs: z.array(z.number().int()).default([]),
  branches: z.array(z.string()).default([]),
  worktrees: z.array(z.string()).default([]),
  /** What the agent said about itself, with its source (hcom, concord, transcript). */
  reported: z.strictObject({
    state: z.enum(['working', 'blocked', 'waiting', 'idle', 'done', 'unknown']),
    text: z.string().optional(),
    at: z.string().optional(),
    source: z.string().optional(),
  }),
  /** What was independently observed (process, recent commit, workflow run). Never inferred from a worktree existing. */
  verified: z.strictObject({
    state: z.enum(['active', 'inactive', 'unknown']),
    text: z.string().optional(),
    at: z.string().optional(),
    evidence: Evidence,
  }),
  blocker: z.string().nullable().optional(),
  depends_on_agents: z.array(z.string()).default([]),
  interaction: Interaction,
  interaction_reason: z.string(),
  prompt: Prompt.optional(),
  ...judged,
});
export type Agent = z.infer<typeof Agent>;

export const AttentionItem = z.strictObject({
  id: z.string().min(1),
  priority: Priority,
  title: z.string().min(1),
  lane: Lane,
  owner: Owner,
  refs: Refs.default({ prs: [], branches: [], worktrees: [], runs: [] }),
  reason: z.string(),
  consequence: z.string(),
  blocks: z.array(z.enum(['integration', 'release'])).default([]),
  action: z.string(),
  interaction: Interaction,
  prompt: Prompt.optional(),
  ...judged,
});
export type AttentionItem = z.infer<typeof AttentionItem>;

export const Readiness = z.enum([
  'ready', 'awaiting_ci', 'awaiting_review', 'awaiting_dependency', 'requires_changes', 'wip', 'blocked', 'unknown',
]);
export type Readiness = z.infer<typeof Readiness>;

export const PullRequestAssessment = z.strictObject({
  number: z.number().int(),
  purpose: z.string().optional(),
  agent_id: z.string().optional(),
  owner: z.string().optional(),
  /** `ready` means policy is verified satisfied for the current head, not merely mergeable. */
  readiness: Readiness,
  readiness_reason: z.string(),
  required_ci: z.enum(['passing', 'failing', 'running', 'queued', 'none', 'unknown']),
  review: z.enum(['approved', 'changes_requested', 'review_required', 'not_required', 'unknown']),
  depends_on: z.array(z.number().int()).default([]),
  integration_risk: z.enum(['low', 'medium', 'high', 'unknown']),
  risk_reason: z.string().optional(),
  release: z.enum(['included', 'excluded', 'undecided', 'not_applicable']).default('undecided'),
  last_activity_at: z.string().optional(),
  next_action: z.string(),
  ...judged,
});
export type PullRequestAssessment = z.infer<typeof PullRequestAssessment>;

export const Dependency = z.strictObject({
  /** PR that cannot merge first. */
  from: z.number().int(),
  /** PR it waits for. */
  on: z.number().int(),
  kind: z.enum(['verified', 'inferred', 'declared']),
  reason: z.string(),
  ...judged,
});
export type Dependency = z.infer<typeof Dependency>;

export const Wave = z.strictObject({
  wave: z.number().int().min(1),
  prs: z.array(z.number().int()).min(1),
  prerequisites: z.array(z.string()).default([]),
  revalidation: z.array(z.string()).default([]),
  rationale: z.string(),
  /** True when this wave departs from the plan the agents already agreed. */
  deviates_from_plan: z.boolean().default(false),
});
export type Wave = z.infer<typeof Wave>;

export const Integration = z.strictObject({
  existing_plan: z.strictObject({ source: z.string(), summary: z.string(), ...judged }).nullable().default(null),
  dependencies: z.array(Dependency).default([]),
  waves: z.array(Wave).default([]),
  semantic_conflicts: z.array(z.strictObject({
    prs: z.array(z.number().int()).min(2),
    text: z.string(),
    ...judged,
  })).default([]),
});
export type Integration = z.infer<typeof Integration>;

export const ReleaseStage = z.enum(['merged', 'version_bumped', 'tagged', 'built', 'published', 'deployed', 'verified']);
export type ReleaseStage = z.infer<typeof ReleaseStage>;

export const GateState = z.enum(['passed', 'failed', 'pending', 'blocked', 'unknown', 'not_applicable']);
export type GateState = z.infer<typeof GateState>;

export const Release = z.strictObject({
  scope: z.enum(['planned', 'not_planned', 'unknown']),
  latest_published: z.strictObject({ version: z.string(), at: z.string().optional(), url: z.string().optional() }).nullable().default(null),
  /** Deployment evidence only. `verified` needs a post-deploy check, not a successful deployment status. */
  latest_deployed: z.strictObject({
    version: z.string().optional(),
    environment: z.string().optional(),
    at: z.string().optional(),
    state: z.enum(['verified', 'deployed_unverified', 'unknown']),
    note: z.string().optional(),
    ...judged,
  }).nullable().default(null),
  intended: z.strictObject({ version: z.string().optional(), commit: z.string().optional(), note: z.string().optional() }).nullable().default(null),
  /** Findings on tag targets, e.g. "v0.14.0 local tag points at X, remote at Y". */
  tag_checks: z.array(z.strictObject({
    tag: z.string(),
    text: z.string(),
    state: z.enum(['ok', 'mismatch', 'missing', 'unknown']),
    ...judged,
  })).default([]),
  /** Progress along merge to verified. Each stage is judged on its own evidence; a bump or tag never implies the next stage. */
  progression: z.array(z.strictObject({
    stage: ReleaseStage,
    state: z.enum(['done', 'pending', 'blocked', 'unknown']),
    detail: z.string().optional(),
    ...judged,
  })).default([]),
  gates: z.array(z.strictObject({
    id: z.string(),
    label: z.string(),
    stage: z.enum(['merge', 'build', 'publish', 'deploy', 'verify']),
    state: GateState,
    detail: z.string().optional(),
    owner: z.string().optional(),
    ...judged,
  })).default([]),
  included_prs: z.array(z.number().int()).default([]),
  excluded_prs: z.array(z.strictObject({ number: z.number().int(), reason: z.string() })).default([]),
  risks: z.array(z.strictObject({
    kind: z.enum(['migration', 'compatibility', 'rollback', 'other']),
    text: z.string(),
    severity: z.enum(['low', 'medium', 'high']),
    ...judged,
  })).default([]),
  post_merge_validation: z.array(z.string()).default([]),
  sequence: z.array(z.strictObject({ step: z.string(), detail: z.string().optional() })).default([]),
});
export type Release = z.infer<typeof Release>;

export const WorktreeAssessment = z.strictObject({
  /** Path exactly as in the snapshot. */
  path: z.string(),
  pr: z.number().int().optional(),
  agent_id: z.string().optional(),
  disposition: z.enum(['active', 'keep', 'recovery', 'review_before_removal', 'safe_to_remove', 'unknown']),
  reason: z.string(),
  ...judged,
});
export type WorktreeAssessment = z.infer<typeof WorktreeAssessment>;

export const CiAnalysis = z.strictObject({
  bottlenecks: z.array(z.strictObject({ text: z.string(), severity: z.enum(['low', 'medium', 'high']), ...judged })).default([]),
  /** Superseded or duplicate runs. Always state the consequence of cancelling; this skill never cancels. */
  redundant_runs: z.array(z.strictObject({
    run_id: z.number().int(),
    superseded_by: z.number().int().optional(),
    reason: z.string(),
    consequence: z.string(),
    ...judged,
  })).default([]),
  failures: z.array(z.strictObject({
    run_id: z.number().int().optional(),
    pr: z.number().int().optional(),
    attribution: z.enum(['implementation', 'flaky', 'pre_existing', 'infrastructure', 'unknown']),
    summary: z.string(),
    ...judged,
  })).default([]),
});
export type CiAnalysis = z.infer<typeof CiAnalysis>;

export const Finding = z.strictObject({
  title: z.string().optional(),
  text: z.string(),
  ...judged,
});
export type Finding = z.infer<typeof Finding>;

export const AnalysisV3 = z.strictObject({
  schema_version: z.literal(3),
  generated_at: z.string().optional(),
  summary: z.strictObject({
    /** One sentence: the state of the effort, for someone with ten seconds. */
    headline: z.string().min(1),
    /** `attention[].id` of the single highest-leverage action. Required when attention is not empty. */
    next_action_id: z.string().optional(),
    next_action_rationale: z.string().optional(),
  }),
  agents: z.array(Agent).default([]),
  attention: z.array(AttentionItem).default([]),
  pull_requests: z.array(PullRequestAssessment).default([]),
  ci: CiAnalysis.default({ bottlenecks: [], redundant_runs: [], failures: [] }),
  integration: Integration.default({ existing_plan: null, dependencies: [], waves: [], semantic_conflicts: [] }),
  release: Release.optional(),
  worktrees: z.array(WorktreeAssessment).default([]),
  /** Anything that does not fit above. Shown under Evidence and diagnostics. */
  findings: z.array(Finding).default([]),
  limitations: z.array(z.string()).default([]),
});
export type AnalysisV3 = z.infer<typeof AnalysisV3>;

/** The v2 shape: prose findings only. Still accepted; shown as legacy findings. */
export const AnalysisV2 = z.strictObject({
  schema_version: z.literal(2),
  sections: z.array(z.strictObject({
    title: z.string(),
    findings: z.array(z.strictObject({ text: z.string(), ...judged })),
  })),
});
export type AnalysisV2 = z.infer<typeof AnalysisV2>;
