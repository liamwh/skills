# Integration and release

Inspect PR file lists and diffs for overlapping contracts, migrations, generated artefacts, lockfiles, CI and shared infrastructure. File overlap alone is not a dependency. Check base branches and explicit dependency declarations; stacked PRs require special handling. Do not assume independent green PRs remain green after integration.

Inspect available coordination mechanisms (HCOM, Concord or equivalent) using read-only discovery; record agent/task/branch, activity evidence and blockers. A worktree does not establish agent liveness. Check repository release instructions, PR descriptions and coordination records for an existing plan. Separate that plan from your recommendation and explain deviations.

Recommend ordered integration waves, prerequisites, revalidation and deferrals. Identify migration ordering, compatibility across clients, acceptance checks and rollback risks. Verify latest release/tag, deployed version and production verification separately; GitHub release publication is not deployment evidence. Compare release tag and default branch when objects are available. If deployment access is absent, mark unknown. Recommend smaller releases where appropriate; never execute the plan.
