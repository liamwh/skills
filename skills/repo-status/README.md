# repo-status

Install the entire folder in your harness's skills directory (for example `.agents/skills/repo-status` if supported). Invoke `/repo-status` where supported, or explicitly ask the agent to use the repo-status skill.

Requirements: Python 3.9+, Git, authenticated GitHub CLI. The collector assumes origin is the GitHub repository selected by gh; verify this before interpreting divergence. It emits JSON to stdout, does not fetch or write repository state, and uses bounded concurrency. GitHub API permissions and search limits may constrain coverage; the agent must verify missing data and interpret the snapshot. No HCOM/Concord dependency is hard-coded. Do not share raw JSON outside trusted contexts: PR bodies and local paths may be private.

Design inspiration: Matt Pocock's writing-for-agents (https://github.com/mattpocock/skills), with a short ordered skill and separate reference material. This is an original skill, not a redistribution of his skill.

## Version 2
The skill writes snapshot.json, analysis.json, report.html and report.md outside the repository. HTML is offline, searchable, sortable, responsive and print-friendly. Optional previous snapshot comparison reports additions and removals. The agent still verifies required checks, review threads, migration registries, tag inclusion, deployment status and coordination; these are not fully automated. Recent runs and deployments are bounded samples. No live authenticated smoke test has been performed. Run `python3 -m unittest discover -s tests` from the skill directory.
