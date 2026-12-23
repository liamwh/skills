// The JSON that scripts/render.py embeds in templates/index.html.
// Python has already upgraded older inputs, so the dashboard sees one shape.
import { z } from 'zod';
import { AnalysisV3 } from './analysis';
import { SnapshotV3 } from './snapshot';

export const Change = z.object({
  kind: z.enum(['pr', 'worktree', 'run', 'release', 'branch', 'default_branch']),
  /** PR number, worktree path, run id, tag or branch name, as a string. */
  key: z.string(),
  label: z.string(),
  change: z.enum(['added', 'removed', 'changed']),
  field: z.string().nullable(),
  before: z.string().nullable(),
  after: z.string().nullable(),
});
export type Change = z.infer<typeof Change>;

/** Two open PRs touching the same files. A candidate to inspect, not proof of conflict. */
export const Overlap = z.object({ prs: z.tuple([z.number().int(), z.number().int()]), files: z.array(z.string()) });
export type Overlap = z.infer<typeof Overlap>;

export const Payload = z.object({
  generator_version: z.string(),
  snapshot: SnapshotV3,
  analysis: AnalysisV3,
  /** True when the input analysis was v2 prose, so there is no coordination analysis to show. */
  legacy_analysis: z.boolean(),
  previous: z.object({ timestamp: z.string() }).nullable(),
  changes: z.array(Change).nullable(),
  overlaps: z.array(Overlap),
});
export type Payload = z.infer<typeof Payload>;
