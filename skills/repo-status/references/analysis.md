# Analysis contract (version 3)

The schema is [analysis.v3.schema.json](../schemas/analysis.v3.schema.json). Unknown fields are rejected, so copy names from it. The dashboard decides order, colour and grouping from these fields and never reads status out of prose.

Write for a reader with ten seconds: short titles that start with a verb, one-sentence reasons, plain words.

## Summary

- `headline`: the state of the effort in one sentence.
- `next_action_id`: the one attention item with the most leverage, usually the one that unblocks the most work or stops the most waste. `next_action_rationale` says why it beats the others, as a clause after "Why first:".

## Attention

One item per thing that needs a decision, a message, a new agent or patience. `lane` and `interaction` travel together:

| lane | interaction | prompt |
| --- | --- | --- |
| `decision` | `decide` | optional, for after the user chooses |
| `intervention` | `existing_agent` | required |
| `new_agent` | `new_agent` | required |
| `waiting` | `wait` | none |
| `progressing` | `leave_alone` | none |
| `deferred` | any | as the interaction requires |

Priority: `P0` is losing work or money now, or blocks the release; `P1` blocks integration; `P2` matters this week; `P3` is housekeeping.

Intervene only when an agent's trajectory will not get there: stuck, repeating, working from a stale base, colliding with another agent, or waiting for something it does not know has happened. An agent on a good path goes in `progressing`.

`owner.kind` is `unknown` unless a record or commit shows who it is. `blocks` lists `integration` or `release` only when it literally cannot proceed.

## Prompts

The dashboard assembles the message from the fields, with the recipient, pull request link and head commit. Each prompt must stand alone for an agent that has not seen the report:

- `observed_issue`: the specific failure or risk, with names: check, file, commit.
- `proposed_solution`: the approach or the investigation, including what to stop doing.
- `validation`: checks the agent can run and report.
- `expected_outcome`: the observable end state.

A prompt that would fit any pull request ("fix CI and rebase") is not a prompt. Leave it out and say what you still need to find out.

## Agents

List each agent once with a stable `id`. `reported` is its own account, with source and time. `verified.state` is `active` only with evidence of activity near the snapshot: a matching process, a commit, a run it triggered. Otherwise `unknown`.

## Pull requests

Assess every open one.

`ready` is a claim about the current head: not a draft, mergeable, every check finished green, every required check present, no requested changes, no unresolved threads, no open dependency. The validator enforces this. Branch rules that could not be read make readiness `unknown`.

`required_ci` and `review` arrive prefilled from the snapshot; correct them when your inspection shows more. `release` states whether it belongs in the next release.

## CI

- `failures`: attribute to `implementation`, `flaky`, `pre_existing` or `infrastructure` only with log evidence, else `unknown`.
- `redundant_runs`: give the consequence of cancelling. The user decides.
- `bottlenecks`: capacity or ordering problems visible in the evidence.

## Worktrees

Assess the ones that matter: dirty, unpushed, detached, linked to open work, or candidates for removal. `safe_to_remove` needs proof that nothing unsaved or unpushed remains and that its owner is finished. Age and a merged pull request prove neither.

## Confidence and evidence

`verified`: you checked it, and `evidence` says where (snapshot path, command, https link). `reported`: an agent or document said so. `inferred`: you reasoned it. `unknown`: not established. State coverage gaps in `limitations`.
