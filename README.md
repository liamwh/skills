# liamwh/skills

Agent skills for coding agents, written for my own use and published for anyone to install.

## Skills

| Skill | Invoked by | Use it for |
| --- | --- | --- |
| [`repo-status`](skills/repo-status/SKILL.md) | Model or user | Producing a read-only repository status report: worktrees, branches, pull requests, CI queues, integration order and release readiness, rendered as an offline HTML dashboard and Markdown. |
| [`rust-feature-implementation`](skills/rust-feature-implementation/SKILL.md) | Model or user | Implementing a Rust feature end to end by following the repository's own mature features: keeping their conventions, leaving their defects behind, and wiring the new feature into every boundary it needs. |
| [`zero-privilege-architecture`](skills/zero-privilege-architecture/SKILL.md) | Model or user | Designing or reviewing production infrastructure so that no person or agent needs standing privileged access: deployment pipelines, runtime immutability, operational automation, break-glass access. |

## Install

Pick one route per agent. Installing both gives you every skill twice.

The plugin route updates itself whenever the plugin version changes. The skills.sh route copies the files into your project or home directory for you to edit; re-run the command to update.

### Claude Code

```bash
claude plugin marketplace add liamwh/skills
claude plugin install liamwh-skills@liamwh
```

### Codex

```bash
codex plugin marketplace add liamwh/skills
codex plugin add liamwh-skills@liamwh
```

### Any other agent, or editable copies

```bash
npx skills add liamwh/skills                                      # current project, all skills
npx skills add liamwh/skills -g                                   # every project
npx skills add liamwh/skills --skill zero-privilege-architecture  # one skill
```

## Adding a skill

Each skill is a directory under `skills/` with a `SKILL.md`. [AGENTS.md](AGENTS.md) lists the steps, and `bun run check` fails when one is missed.

## License

[MIT](LICENSE)
