# Agent skills

Public agent skills, each a directory under `skills/`, shipped together as one plugin (`liamwh-skills`) and individually through skills.sh. Read this before adding or changing a skill.

## Layout

- `skills/<name>/SKILL.md` is the skill. The frontmatter `name` matches the directory. Files the skill consults live beside it and are reached by relative link from `SKILL.md`.
- `skills/<name>/agents/openai.yaml` carries the Codex picker metadata: `interface.display_name` and `interface.short_description`.
- `.claude-plugin/marketplace.json` names the marketplace (`liamwh`) and its plugin, whose `source` is the repository root.
- `.claude-plugin/plugin.json` lists every shipped skill under `skills` and carries the plugin `version`.
- `README.md` lists every shipped skill in its table, with the name linked to its `SKILL.md`.

Every directory under `skills/` ships.

## Invocation

A skill is model-invoked by default. Its `description` is written for the model and names the situations that should trigger it. A user-invoked skill sets `disable-model-invocation: true` in its frontmatter and `policy.allow_implicit_invocation: false` in `agents/openai.yaml`, and its `description` becomes a one-line summary for a person. Set both or neither.

## Adding or removing a skill

1. Create `skills/<name>/` with `SKILL.md` and `agents/openai.yaml`, or delete it.
2. Add or remove `"./skills/<name>"` in the `skills` array of `.claude-plugin/plugin.json`.
3. Add or remove its row in the `README.md` table.
4. Bump `version` in `.claude-plugin/plugin.json`. Plugin installs update only when it changes.
5. Run `bun install && bun run check`. It fails on any missed step above.

## Writing a skill

- Follow [writing-for-agents](https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-for-agents/SKILL.md): steps in order, each ending in a completion criterion the agent can check, with reference material below the steps.
- British English.
- No em dashes. Rewrite the sentence with a comma, colon, period or conjunction.
