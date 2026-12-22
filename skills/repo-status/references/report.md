# Report format

Start with timestamp, hostname, repository, default branch and SHA, collection coverage, counts (open/draft PRs, worktrees, active/queued runs and jobs, ready PRs), release readiness and urgent decisions.

## Worktrees
| Path | Branch | PR | Dirty | Ahead/behind default | Unpublished | Last commit | Agent/status |
List local branches without worktrees, remote branches without PRs, merged PR worktrees and detached states separately. Group inactive branches compactly; preserve counts and names.

## Pull requests
| PR/link | Purpose | Branch | Required CI | Review | Mergeability | Dependencies | Readiness |
Readiness: ready, awaiting CI, awaiting review, awaiting dependency, requires changes, WIP, blocked, unknown. Ready requires verified policy satisfaction, not merely mergeable.

## Actions
Separate running and queued/waiting runs; show jobs under each run.
| Workflow/run link | Branch/PR | Job | Runner/labels | Elapsed or queued age | State/reason |
Include relevant failures, runner constraints and superseded runs; label estimates.

## Coordination and integration
| Agent | Task | Branch/PR | Activity evidence | Blocker |
State existing plan or absence of evidence, then recommended waves:
| Wave | PR | Prerequisites | Revalidation | Rationale |
Include a dependency diagram only when helpful. Highlight semantic conflicts and independent work.

## Release
Latest published, built, deployed and production-verified versions; unreleased changes; proposed scope, blockers, migrations, compatibility and acceptance gates.

## Next actions
| Priority | Action | Owner/PR | Reason |
P0 urgent, P1 integration/release blocker, P2 important, P3 housekeeping. End with one highest-leverage action and any coverage limitations. Link PRs, runs and releases. Keep proportional to repository size.
