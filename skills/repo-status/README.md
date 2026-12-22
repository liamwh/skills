# repo-status

Install the entire folder in your harness's skills directory (for example `.agents/skills/repo-status` if supported). Invoke `/repo-status` where supported, or explicitly ask the agent to use the repo-status skill.

Requirements: Python 3.9+, Git, authenticated GitHub CLI. The collector assumes origin is the GitHub repository selected by gh; verify this before interpreting divergence. It emits JSON to stdout, does not fetch or write repository state, and uses bounded concurrency. GitHub API permissions and search limits may constrain coverage; the agent must verify missing data and interpret the snapshot. No HCOM/Concord dependency is hard-coded. Do not share raw JSON outside trusted contexts: PR bodies and local paths may be private.

Design inspiration: Matt Pocock's writing-for-agents (https://github.com/mattpocock/skills), with a short ordered skill and separate reference material. This is an original skill, not a redistribution of his skill.

## Version 2
The skill writes snapshot.json, analysis.json, report.html and report.md outside the repository. HTML is offline, searchable, sortable, responsive and print-friendly. Optional previous snapshot comparison reports additions and removals. The agent still verifies required checks, review threads, migration registries, tag inclusion, deployment status and coordination; these are not fully automated. Recent runs and deployments are bounded samples. No live authenticated smoke test has been performed. Run `python3 -m unittest discover -s tests` from the skill directory.

## v3 dashboard

The Svelte 5 / TanStack Table core / Tailwind CSS 4 dashboard source is in `frontend/`, and its build output, `templates/index.html`, ships with the skill. Vite singlefile emits that one file with inline assets. The Python renderer embeds escaped JSON into it, so generating a report needs no Node or network. If the template is absent, the renderer warns and uses the v2 HTML fallback.

Rebuild only after changing `frontend/`, on a network-enabled development machine:

```sh
cd frontend
bun install
bun run build
```

`npm install` and `npm run build` also work. Keep the generated lockfile for subsequent builds. Print output currently includes the visible page of each table; full data remains in JSON and Markdown.
