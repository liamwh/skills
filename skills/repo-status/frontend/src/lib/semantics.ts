// One place that turns a state into words, a colour and an icon. Colour is never the only signal.
import type { AttentionItem, Confidence, GateState, Interaction, Lane, Priority, PullRequestAssessment, Readiness, WorktreeAssessment, Agent } from './schema/analysis';
import type { Coverage } from './schema/snapshot';

export type Tone = 'pass' | 'run' | 'wait' | 'fail' | 'draft' | 'unknown';
export type Glyph =
  | 'check' | 'run' | 'clock' | 'x' | 'alert' | 'draft' | 'help' | 'pause' | 'you' | 'agent' | 'new'
  | 'eye' | 'link' | 'report' | 'infer' | 'shield' | 'minus' | 'review' | 'trash' | 'archive';

export interface Meaning { label: string; tone: Tone; glyph: Glyph }
const m = (label: string, tone: Tone, glyph: Glyph): Meaning => ({ label, tone, glyph });

export const readiness: Record<Readiness, Meaning> = {
  ready: m('Ready to merge', 'pass', 'check'),
  awaiting_ci: m('Awaiting CI', 'run', 'run'),
  awaiting_review: m('Awaiting review', 'wait', 'review'),
  awaiting_dependency: m('Awaiting dependency', 'wait', 'link'),
  requires_changes: m('Requires changes', 'fail', 'x'),
  wip: m('Work in progress', 'draft', 'draft'),
  blocked: m('Blocked', 'fail', 'alert'),
  unknown: m('Not assessed', 'unknown', 'help'),
};

export const ci: Record<PullRequestAssessment['required_ci'], Meaning> = {
  passing: m('Passing', 'pass', 'check'),
  failing: m('Failing', 'fail', 'x'),
  running: m('Running', 'run', 'run'),
  queued: m('Queued', 'wait', 'clock'),
  none: m('No checks', 'unknown', 'minus'),
  unknown: m('Unknown', 'unknown', 'help'),
};

export const review: Record<PullRequestAssessment['review'], Meaning> = {
  approved: m('Approved', 'pass', 'check'),
  changes_requested: m('Changes requested', 'fail', 'x'),
  review_required: m('Review required', 'wait', 'review'),
  not_required: m('Not required', 'unknown', 'minus'),
  unknown: m('Unknown', 'unknown', 'help'),
};

export const risk: Record<PullRequestAssessment['integration_risk'], Meaning> = {
  low: m('Low', 'unknown', 'minus'),
  medium: m('Medium', 'wait', 'alert'),
  high: m('High', 'fail', 'alert'),
  unknown: m('Unknown', 'unknown', 'help'),
};

export const lane: Record<Lane, Meaning> = {
  decision: m('Needs your decision', 'wait', 'you'),
  intervention: m('Needs agent intervention', 'fail', 'agent'),
  new_agent: m('Needs a new agent', 'wait', 'new'),
  waiting: m('Waiting for CI or something external', 'wait', 'clock'),
  progressing: m('Progressing normally', 'run', 'run'),
  deferred: m('Deferred', 'unknown', 'pause'),
};

export const interaction: Record<Interaction, Meaning> = {
  existing_agent: m('Steer the existing agent', 'fail', 'agent'),
  new_agent: m('Start a new agent', 'wait', 'new'),
  decide: m('Decide yourself', 'wait', 'you'),
  wait: m('Wait', 'unknown', 'clock'),
  leave_alone: m('Leave it running', 'run', 'eye'),
};

export const priorityTone: Record<Priority, Tone> = { P0: 'fail', P1: 'fail', P2: 'wait', P3: 'unknown' };

export const confidence: Record<Confidence, Meaning> = {
  verified: m('Verified', 'pass', 'shield'),
  reported: m('Agent reported', 'run', 'report'),
  inferred: m('Inferred', 'wait', 'infer'),
  unknown: m('Unknown', 'unknown', 'help'),
};

export const gate: Record<GateState, Meaning> = {
  passed: m('Passed', 'pass', 'check'),
  failed: m('Failed', 'fail', 'x'),
  pending: m('Pending', 'wait', 'clock'),
  blocked: m('Blocked', 'fail', 'alert'),
  unknown: m('Unknown', 'unknown', 'help'),
  not_applicable: m('Not applicable', 'unknown', 'minus'),
};

export const disposition: Record<WorktreeAssessment['disposition'], Meaning> = {
  active: m('In use', 'run', 'run'),
  keep: m('Keep', 'unknown', 'minus'),
  recovery: m('Holds recoverable work', 'wait', 'archive'),
  review_before_removal: m('Check before removing', 'wait', 'eye'),
  safe_to_remove: m('Safe to remove', 'pass', 'trash'),
  unknown: m('Not assessed', 'unknown', 'help'),
};

export const reported: Record<Agent['reported']['state'], Meaning> = {
  working: m('Says it is working', 'run', 'run'),
  blocked: m('Says it is blocked', 'fail', 'alert'),
  waiting: m('Says it is waiting', 'wait', 'clock'),
  idle: m('Says it is idle', 'unknown', 'pause'),
  done: m('Says it is done', 'pass', 'check'),
  unknown: m('No status reported', 'unknown', 'help'),
};

export const verified: Record<Agent['verified']['state'], Meaning> = {
  active: m('Activity verified', 'pass', 'shield'),
  inactive: m('No activity found', 'wait', 'pause'),
  unknown: m('Activity not verified', 'unknown', 'help'),
};

export const coverage: Record<Coverage['state'], Meaning> = {
  complete: m('Complete', 'pass', 'check'),
  partial: m('Partial', 'wait', 'alert'),
  unavailable: m('Unavailable', 'fail', 'x'),
  not_configured: m('Not configured', 'unknown', 'minus'),
};

export const coverageSource: Record<Coverage['source'], string> = {
  repository: 'Repository identity',
  worktrees: 'Worktrees',
  branches: 'Local branches',
  remote_heads: 'Remote branches',
  tags: 'Tags',
  pull_requests: 'Open pull requests',
  pr_details: 'Pull request files, checks and reviews',
  branch_protection: 'Required checks and branch rules',
  review_threads: 'Review threads',
  active_runs: 'Active workflow runs',
  jobs: 'Workflow jobs',
  recent_runs: 'Recent workflow history',
  runners: 'Self-hosted runners',
  releases: 'Published releases',
  deployments: 'Deployments',
  processes: 'Agent processes on this machine',
  coordination: 'Agent coordination tools',
};

export const laneOrder: AttentionItem['lane'][] = ['decision', 'intervention', 'new_agent', 'waiting', 'progressing', 'deferred'];
