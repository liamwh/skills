# Verification

The snapshot already holds worktrees, branches, tags, pull requests with checks, reviews and unresolved thread counts, runs, jobs, runners, releases and deployments. Go to GitHub or git only for what it cannot answer.

- **Failed checks**: read the failing step's log (`gh run view <run> --log-failed`). Compare with the default branch before calling a failure pre-existing or flaky. Quote the error, not the log, and never copy secrets.
- **Reviews**: an approval on an older commit does not cover the head. Read unresolved threads when they decide readiness.
- **Required checks**: `required_checks: null` means the rules could not be read, not that there are none.
- **Runs**: an old green run says nothing about a newer head. A run on a replaced commit is superseded; check no deployment or artefact depends on it before calling it redundant.
- **Queues**: blame runners only when every matching runner is busy or offline. Approval and concurrency waits are different problems.
- **Worktrees**: `vs_remote: null` means unpushed work cannot be ruled out. Squash merges defeat ancestry checks, so use pull request history before calling a branch merged.
- **Coverage**: a source marked `partial` or `unavailable` is a blind spot. Say what it hides.
