# repo-status

An operations dashboard for one repository worked by several coding agents: which agent to steer and what to ask it, which pull requests are ready, whether CI capacity is being used, and what blocks release. The output is one self-contained `report.html` that opens from `file://` with no server and no network, plus `report.md`.

An example report and screenshots are in [docs/repo-status](https://github.com/liamwh/skills/tree/main/docs/repo-status), outside the installed skill.

## Install

Copy the folder into your harness's skills directory, or:

```sh
npx skills add liamwh/skills --skill repo-status
```

Requirements to generate reports: Python 3.9+, git, GitHub CLI signed in. Optional: `lsof` (agent processes), `hcom` (agent status). The dashboard ships prebuilt in `templates/index.html`.

## Use

Ask your agent for a repository status. By hand:

```sh
python3 scripts/snapshot.py --repo /path/to/repo > snapshot.json
python3 scripts/scaffold.py --snapshot snapshot.json --out analysis.json   # then complete analysis.json
python3 scripts/validate.py --snapshot snapshot.json --analysis analysis.json
python3 scripts/render.py --snapshot snapshot.json --analysis analysis.json --out out/ [--previous old-snapshot.json]
```

`render.py` also reads version 2 files. Their prose findings appear under Evidence, with no invented priorities or owners.

## Safety

- The collector only reads: no fetch, checkout or writes, GET requests and GraphQL queries only. Agent processes are matched by command name; arguments are never read.
- Credential-shaped strings are redacted from the snapshot and the report. Reports still contain pull request titles, branch names and local paths: share them with the same care as the repository.
- Repository content is embedded as escaped JSON and drawn as text. Links are followed only for `https`. The page's content security policy blocks all network access.

## Develop

The contract lives in `frontend/src/lib/schema/` (zod). `bun run emit-schema` writes the JSON Schemas the Python tools validate against.

```sh
cd frontend
bun install
bun run build        # emits schemas and templates/index.html; commit both
bun run check        # svelte-check
bun run test         # unit tests
bunx playwright install chromium   # once
bun run e2e          # browser tests against every fixture
bun run screenshots  # docs/repo-status/screenshots (in the source repository)
```

```sh
python3 -m unittest discover -s tests
python3 tests/fixtures/build.py     # regenerate fixtures
```

Keep `templates/index.html` under 500 kB so it passes common large-file hooks. `frontend/scripts/subset-font.sh` rebuilds the embedded Archivo subset (needs `uv`); the font is under the SIL Open Font License, see `frontend/src/assets/Archivo-LICENSE.txt`.

## Limits

- GitHub only, and `origin` must be the repository `gh` selects.
- Recent run history is the last 100 completed runs, deployments the last 20, releases the last 10.
- Self-hosted runners need repository admin access; without it capacity shows as unknown. GitHub-hosted capacity is never reported.
- Duration estimates need three successful runs of the same workflow.
- The validator checks structure and contradictions with the snapshot. It cannot check that an explanation is true.
