# Integration and release

## Dependencies and waves

Start from the digest's shared-file pairs, then read the diffs: overlapping contracts, migrations, generated files, lockfiles, CI and shared infrastructure. Shared files alone are not a dependency.

`kind` is `verified` when code or a stacked base proves it, `declared` when a description or agent says so, `inferred` when you reasoned it. A pull request goes in a later wave than everything it depends on.

Look for a plan the agents already hold (coordination records, pull request descriptions, repository instructions) and record it in `existing_plan`. Mark each wave that departs from it with `deviates_from_plan` and explain why in `rationale`. Green pull requests are not green together: list what to re-run after each wave.

## Release

Set `release` when the repository releases. Read its release instructions first.

Judge each stage of `progression` on its own evidence: merged, version bumped, tagged, built, published, deployed, verified. A bumped version is not a tag, a tag is not a build, a published release is not a deployment, and a successful deployment status is not verification (`latest_deployed.state` stays `deployed_unverified` without a post-deploy check).

Before any advice about a tag, compare its local target, remote target and the intended commit, and record a `tag_checks` entry. A tag that exists and points elsewhere is a `mismatch`: say which commits, and never recommend pushing it.

`gates` are the conditions still open, each with an owner when there is one. Check the real migration directories and any registry before writing `risks`. Finish with `post_merge_validation` and an ordered `sequence`.
