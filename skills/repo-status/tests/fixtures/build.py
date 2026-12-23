#!/usr/bin/env python3
"""Regenerate the JSON fixtures: `python3 tests/fixtures/build.py`. Output is deterministic."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from snapshot import SOURCES  # noqa: E402

NOW = dt.datetime(2026, 12, 23, 9, 30, tzinfo=dt.timezone.utc)
REPO = "acme/ledger-platform"
URL = f"https://github.com/{REPO}"


def ago(minutes: float) -> str:
    return (NOW - dt.timedelta(minutes=minutes)).isoformat()


def sha(name: str) -> str:
    return hashlib.sha1(name.encode()).hexdigest()


def check(name, conclusion="success", status="completed", required=False, mins=30):
    return {"name": name, "status": status, "conclusion": conclusion if status == "completed" else None, "url": f"{URL}/runs/{sha(name)[:8]}",
            "started_at": ago(mins), "completed_at": ago(mins - 8) if status == "completed" else None, "required": required}


GREEN_CHECKS = lambda: [check("ci / verify", required=True), check("ci / browser")]


def pr(number, title, branch, **over):
    head = sha(f"pr{number}")
    value = {
        "number": number, "title": title, "url": f"{URL}/pull/{number}", "author": "lwh", "branch": branch, "base": "main",
        "head_sha": head, "head_repo": REPO, "draft": False, "mergeable": True, "mergeable_state": "clean", "review_decision": "APPROVED",
        "created_at": ago(4000), "updated_at": ago(number), "additions": 120 + number, "deletions": 14, "labels": [],
        "requested_reviewers": [], "changed_files": [f"crates/pr{number}/src/lib.rs"], "checks": GREEN_CHECKS(),
        "reviews": [{"state": "APPROVED", "commit_id": head, "submitted_at": ago(90), "author": "reviewer"}],
        "required_checks": ["ci / verify"], "unresolved_threads": 0,
    }
    value.update(over)
    return value


def tree(path, branch="main", **over):
    value = {
        "path": path, "name": path.rsplit("/", 1)[-1], "head": sha(path), "branch": f"refs/heads/{branch}" if branch else None,
        "detached": branch is None, "locked": False, "prunable": False, "available": True, "dirty": False,
        "changes": {"staged": 0, "unstaged": 0, "untracked": 0}, "last_commit_at": ago(300), "last_commit_subject": "Adjust ledger posting",
        "remote_branch": "present" if branch else "none", "vs_default": {"ahead": 2, "behind": 1}, "vs_remote": {"ahead": 0, "behind": 0} if branch else None,
    }
    value.update(over)
    return value


def job(i, name, status="completed", conclusion="success", runner="atlas", created=25, started=22, completed=10, **over):
    value = {
        "id": i, "name": name, "status": status, "conclusion": conclusion if status == "completed" else None, "created_at": ago(created),
        "started_at": ago(started) if started is not None else None, "completed_at": ago(completed) if status == "completed" else None,
        "runner_name": runner, "runner_group": "Default" if runner else None, "labels": ["self-hosted", "linux"],
        "url": f"{URL}/actions/runs/{i}", "step": None,
    }
    value.update(over)
    return value


def run(i, name, branch, head, status="in_progress", jobs=None, created=25, workflow=1, conclusion=None, updated=1, numbers=()):
    return {"id": i, "name": name, "status": status, "conclusion": conclusion, "event": "pull_request", "attempt": 1, "workflow_id": workflow,
            "head_branch": branch, "head_sha": head, "url": f"{URL}/actions/runs/{i}", "created_at": ago(created), "started_at": ago(created - 1),
            "updated_at": ago(updated), "pr_numbers": list(numbers), "jobs": jobs}


def history(workflow=1, name="CI", minutes=(18, 21, 19, 24, 20)):
    return [run(9000 + i, name, "main", sha(f"old{i}"), "completed", None, 600 + i * 60, workflow, "success", 600 + i * 60 - m - 1) for i, m in enumerate(minutes)]


def coverage(**states):
    return [{"source": s, "state": states.get(s, ("complete", None))[0], "detail": states.get(s, ("complete", None))[1]} for s in SOURCES]


def branch(name, **over):
    value = {"name": name, "sha": sha(name), "committed_at": ago(9000), "upstream": f"origin/{name}", "remote_sha": sha(name),
             "worktree": None, "vs_default": {"ahead": 0, "behind": 12}, "vs_remote": {"ahead": 0, "behind": 0}}
    value.update(over)
    return value


def snapshot(**over):
    value = {
        "schema_version": 3, "timestamp": NOW.isoformat(), "hostname": "build-host",
        "repository": {"name_with_owner": REPO, "url": URL, "default_branch": "main"}, "default_sha": sha("main"),
        "worktrees": [tree("/work/ledger")], "branches": [], "remote_heads": {"main": sha("main")},
        "local_tags": [{"name": "v2.3.0", "commit": sha("v230")}], "remote_tags": [{"name": "v2.3.0", "commit": sha("v230")}],
        "pull_requests": [], "active_runs": [], "recent_runs": history(), "runners": [
            {"name": "atlas", "os": "Linux", "status": "online", "busy": False, "labels": ["self-hosted", "linux"]}],
        "releases": [{"tag_name": "v2.3.0", "published_at": ago(3 * 24 * 60), "draft": False, "prerelease": False, "url": f"{URL}/releases/tag/v2.3.0"}],
        "deployments": [], "processes": [], "coordination_agents": None,
        "coverage": coverage(coordination=("not_configured", "hcom is not installed")), "errors": [],
    }
    value.update(over)
    return value


def claim(confidence="verified", *evidence):
    return {"confidence": confidence, "evidence": list(evidence) or (["snapshot.pull_requests"] if confidence == "verified" else [])}


def assess(number, readiness, next_action, **over):
    value = {"number": number, "readiness": readiness, "readiness_reason": next_action, "required_ci": "passing", "review": "approved",
             "depends_on": [], "integration_risk": "low", "release": "included", "next_action": next_action, **claim()}
    value.update(over)
    return value


def prompt(mode, task, issue, solution, checks, outcome, agent_id=None, number=None, label=None):
    value = {"recipient": {"mode": mode, **({"agent_id": agent_id} if agent_id else {}), **({"label": label} if label else {})},
             "task": task, "observed_issue": issue, "proposed_solution": solution, "validation": checks, "expected_outcome": outcome}
    if number:
        value["pr"] = number
    return value


def agent(i, name, task, state, interaction, reason, **over):
    value = {"id": i, "name": name, "kind": "omp", "task": task, "prs": [], "branches": [], "worktrees": [],
             "reported": {"state": state, "text": reason, "at": ago(6), "source": "hcom"},
             "verified": {"state": "unknown", "evidence": []}, "blocker": None, "depends_on_agents": [],
             "interaction": interaction, "interaction_reason": reason, **claim("reported", "hcom transcript")}
    value.update(over)
    return value


def item(i, priority, title, lane, interaction, **over):
    value = {"id": i, "priority": priority, "title": title, "lane": lane, "owner": {"kind": "unknown"},
             "refs": {"prs": [], "branches": [], "worktrees": [], "runs": []}, "reason": title, "consequence": "Work waits.",
             "blocks": [], "action": title, "interaction": interaction, **claim()}
    value.update(over)
    return value


def analysis(headline, **over):
    value = {"schema_version": 3, "summary": {"headline": headline}, "agents": [], "attention": [], "pull_requests": [], "worktrees": [],
             "limitations": []}
    value.update(over)
    return value


def healthy():
    snap = snapshot(
        pull_requests=[pr(41, "Post settlement entries idempotently", "feat/idempotent-settlement"), pr(42, "Show reconciliation age on the ledger page", "feat/reconciliation-age")],
        worktrees=[tree("/work/ledger"), tree("/work/ledger-settlement", "feat/idempotent-settlement")],
        active_runs=[run(100, "CI", "main", sha("main"), jobs=[job(1, "verify", "in_progress", None, started=9)], created=10)],
        runners=[{"name": "atlas", "os": "Linux", "status": "online", "busy": True, "labels": ["self-hosted", "linux"]},
                 {"name": "boreas", "os": "Linux", "status": "online", "busy": False, "labels": ["self-hosted", "linux"]}])
    result = analysis(
        "Two pull requests are ready to merge and nothing is blocked.",
        agents=[agent("a-kestrel", "kestrel", "Idempotent settlement posting", "working", "leave_alone", "Finishing post-merge checks", prs=[41])],
        pull_requests=[assess(41, "ready", "Merge", agent_id="a-kestrel"), assess(42, "ready", "Merge", depends_on=[])],
        integration={"existing_plan": None, "dependencies": [], "semantic_conflicts": [], "waves": [{"wave": 1, "prs": [41, 42], "prerequisites": [], "revalidation": [], "rationale": "Independent changes", "deviates_from_plan": False}]},
        release={"scope": "not_planned", "latest_published": {"version": "v2.3.0"}, "progression": [], "gates": []})
    return snap, result


def blocked():
    failing = [check("ci / verify", "failure", required=True), check("ci / browser")]
    snap = snapshot(
        pull_requests=[
            pr(77, "Migrate balances to the append-only journal", "feat/journal-migration", checks=failing, mergeable_state="blocked"),
            pr(78, "Require idempotency keys on payment intents", "feat/idempotency-keys", review_decision="CHANGES_REQUESTED", unresolved_threads=3, mergeable_state="blocked"),
            pr(79, "Rotate webhook signing secrets without dropping deliveries", "fix/webhook-rotation", mergeable=False, mergeable_state="dirty"),
        ],
        worktrees=[tree("/work/ledger", dirty=True, changes={"staged": 0, "unstaged": 4, "untracked": 1}), tree("/work/orphan", None, vs_default={"ahead": 7, "behind": 40}, dirty=True, changes={"staged": 2, "unstaged": 0, "untracked": 0})],
        recent_runs=history() + [run(501, "CI", "feat/journal-migration", sha("pr77"), "completed", [job(5, "verify", conclusion="failure", step="Run migration rehearsal")], 90, 1, "failure", 60, (77,))],
        remote_tags=[{"name": "v2.3.0", "commit": sha("v230")}, {"name": "v2.4.0", "commit": sha("elsewhere")}],
        local_tags=[{"name": "v2.3.0", "commit": sha("v230")}, {"name": "v2.4.0", "commit": sha("v240")}])
    result = analysis(
        "The v2.4.0 release is blocked three ways: a failed migration rehearsal, a disputed API change and a tag on the wrong commit.",
        summary={"headline": "The v2.4.0 release is blocked three ways: a failed migration rehearsal, a disputed API change and a tag on the wrong commit.", "next_action_id": "tag", "next_action_rationale": "a wrong tag would ship unreviewed code"},
        attention=[
            item("tag", "P0", "Decide what the v2.4.0 tag should point at", "decision", "decide", blocks=["release"], refs={"prs": [], "branches": [], "worktrees": [], "runs": [], "release": "v2.4.0"},
                 reason="The remote tag and the local tag name different commits.", consequence="A publish job would build the wrong commit.", action="Compare both commits, then delete and recreate the tag only after you choose one.", owner={"kind": "human", "name": "you"}),
            item("rehearsal", "P0", "Fix the failing migration rehearsal on #77", "new_agent", "new_agent", blocks=["integration", "release"], refs={"prs": [77], "branches": ["feat/journal-migration"], "worktrees": [], "runs": [501]},
                 reason="Required check ci / verify fails at Run migration rehearsal.", consequence="The journal migration cannot merge.", action="Start an agent on the rehearsal failure.",
                 prompt=prompt("new", "Repair the journal migration rehearsal", "ci / verify fails at Run migration rehearsal on #77.", "Reproduce the rehearsal locally, fix the backfill ordering, and keep the migration reversible.", ["Run the rehearsal against a copy of the seed data", "All required checks pass on the new head"], "Green required checks on #77 and a note on rollback.", number=77, label="migration fixer")),
            item("review", "P1", "Answer the three open review threads on #78", "intervention", "existing_agent", blocks=["integration"], owner={"kind": "unknown"}, refs={"prs": [78], "branches": [], "worktrees": [], "runs": []},
                 reason="Changes were requested and three threads are unresolved.", consequence="Idempotency keys miss the release.", action="Find who wrote #78 and hand them the threads.",
                 prompt=prompt("existing", "Resolve review on #78", "Three review threads are unresolved.", "Address each thread or reply with the reason not to.", ["Every thread resolved", "Required checks pass"], "Approval on the current head.", number=78, label="the author of #78")),
            item("orphan", "P2", "Claim or park the detached worktree with uncommitted work", "deferred", "decide", refs={"prs": [], "branches": [], "worktrees": ["/work/orphan"], "runs": []}, reason="Detached HEAD, 2 staged files, no owner.", consequence="Work can be lost when the folder is cleaned up.", action="Commit it to a branch or discard it on purpose."),
        ],
        pull_requests=[
            assess(77, "blocked", "Repair the migration rehearsal", required_ci="failing", integration_risk="high", risk_reason="Schema migration"),
            assess(78, "requires_changes", "Resolve review threads", review="changes_requested", integration_risk="medium"),
            assess(79, "requires_changes", "Rebase onto main", integration_risk="medium", release="excluded"),
        ],
        worktrees=[{"path": "/work/orphan", "disposition": "recovery", "reason": "Uncommitted work on a detached HEAD", **claim("verified", "git status")}],
        release={
            "scope": "planned", "latest_published": {"version": "v2.3.0", "at": ago(3 * 24 * 60), "url": f"{URL}/releases/tag/v2.3.0"},
            "latest_deployed": {"version": "v2.2.1", "environment": "production", "state": "deployed_unverified", "note": "No post-deploy check recorded.", **claim("reported")},
            "intended": {"version": "v2.4.0", "commit": sha("v240")},
            "tag_checks": [{"tag": "v2.4.0", "state": "mismatch", "text": "Local and remote point at different commits. Do not push it.", **claim("verified", "git ls-remote --tags origin")}],
            "progression": [{"stage": "merged", "state": "blocked", "detail": "2 pull requests open", **claim()}, {"stage": "version_bumped", "state": "done", **claim()},
                            {"stage": "tagged", "state": "blocked", "detail": "Tag mismatch", **claim()}, {"stage": "built", "state": "pending", **claim("unknown")},
                            {"stage": "published", "state": "pending", **claim()}, {"stage": "deployed", "state": "pending", **claim("unknown")}, {"stage": "verified", "state": "unknown", **claim("unknown")}],
            "gates": [{"id": "checks", "label": "Required checks pass", "stage": "merge", "state": "failed", "detail": "ci / verify on #77", **claim()},
                      {"id": "review", "label": "Changes approved", "stage": "merge", "state": "blocked", "detail": "#78 has requested changes", **claim()},
                      {"id": "tag", "label": "Tag points at the release commit", "stage": "publish", "state": "failed", **claim("verified", "git ls-remote")},
                      {"id": "rollback", "label": "Rollback rehearsed", "stage": "deploy", "state": "unknown", **claim("unknown")}],
            "included_prs": [77, 78], "excluded_prs": [{"number": 79, "reason": "Conflicts with main"}],
            "risks": [{"kind": "migration", "severity": "high", "text": "The journal backfill is not yet reversible.", **claim("inferred")}],
            "post_merge_validation": ["Reconcile balances against the previous day", "Watch payment intent error rate for one hour"],
            "sequence": [{"step": "Repair and merge #77"}, {"step": "Merge #78"}, {"step": "Retag the merge commit"}, {"step": "Publish, deploy, verify"}],
        })
    return snap, result


AGENTS = [("a-kestrel", "kestrel"), ("a-marten", "marten"), ("a-osprey", "osprey"), ("a-lynx", "lynx"), ("a-heron", "heron")]
LONG = "Reconcile multi-currency settlement rounding between the journal, the reporting warehouse and the partner statements without restating closed periods"


def busy():
    paths = [f"/volumes/fast/agent-slots/slot-{i}/checkout" for i in range(1, 29)]
    trees = [tree("/work/ledger")] + [
        tree(p, f"agent/{AGENTS[i % 5][1]}/task-{i:02d}-with-a-deliberately-long-branch-name-for-truncation", name=f"slot-{i + 1}/checkout",
             last_commit_at=ago(20 + i * 400), dirty=i % 6 == 1, changes={"staged": 0, "unstaged": 3 if i % 6 == 1 else 0, "untracked": 0},
             vs_remote={"ahead": 2 if i % 7 == 2 else 0, "behind": 0}, vs_default={"ahead": i % 4, "behind": i}) for i, p in enumerate(paths)]
    trees += [tree("/work/detached-bisect", None, vs_default=None), tree("/work/gone", "old/removed-volume", available=False, dirty=None, changes=None, vs_default=None, vs_remote=None),
              tree("/work/never-pushed", "spike/local-only", remote_branch="missing", vs_remote=None), tree("/work/money", "feat/money-type", head=sha("pr201")),
              tree("/work/settle", "feat/settlement-rounding", head=sha("pr203"), dirty=True, changes={"staged": 1, "unstaged": 2, "untracked": 0})]
    shared = "crates/money/src/rounding.rs"
    pulls = [
        pr(201, "Introduce a Money type with explicit rounding", "feat/money-type", changed_files=[shared, "crates/money/src/lib.rs"]),
        pr(202, "Move journal writes behind the Money type", "feat/journal-money", changed_files=["crates/journal/src/write.rs", shared]),
        pr(203, LONG, "feat/settlement-rounding", checks=[check("ci / verify", "failure", required=True), check("ci / browser")], mergeable_state="blocked", changed_files=["crates/settlement/src/lib.rs", shared]),
        pr(204, "Add partner statement export", "feat/statement-export", checks=[check("ci / verify", status="in_progress", required=True)], mergeable_state="unstable", review_decision="REVIEW_REQUIRED", reviews=[]),
        pr(205, "Warehouse backfill for closed periods", "feat/warehouse-backfill", draft=True, review_decision="REVIEW_REQUIRED", reviews=[]),
        pr(206, "Fix duplicate webhook delivery on retry", "fix/webhook-duplicates"),
        pr(207, "Upgrade the job runner and pin its image", "chore/runner-image", review_decision="REVIEW_REQUIRED", reviews=[], changed_files=[".github/workflows/ci.yml"]),
        pr(208, "Rate-limit statement downloads", "feat/statement-rate-limit", checks=[check("ci / verify", status="queued", required=True)], mergeable_state="unstable"),
        pr(209, "Document the period-close runbook", "docs/period-close", changed_files=["docs/period-close.md"]),
    ]
    queued = lambda i, name: job(i, name, "queued", None, None, created=14, started=None)
    snap = snapshot(
        pull_requests=pulls, worktrees=trees,
        branches=[branch("spike/abandoned-idea"), branch("release/2.3", remote_sha=None, vs_remote=None)],
        active_runs=[
            run(700, "CI", "feat/statement-export", sha("pr204"), jobs=[job(10, "verify", "in_progress", None, "atlas", 27, 24), job(11, "browser", "completed", "success", "boreas", 27, 26, 12)], created=28, numbers=(204,)),
            run(701, "CI", "feat/settlement-rounding", sha("superseded"), jobs=[job(12, "verify", "in_progress", None, "boreas", 13, 11)], created=14, numbers=(203,)),
            run(702, "CI", "feat/statement-rate-limit", sha("pr208"), "queued", [queued(13, "verify"), queued(14, "browser")], 14, numbers=(208,)),
            run(703, "Deploy preview", "main", sha("main"), "waiting", [job(15, "preview", "waiting", None, None, 50, None)], 50, 2),
        ],
        recent_runs=history() + [run(699, "CI", "feat/settlement-rounding", sha("pr203"), "completed", [job(9, "verify", conclusion="failure", step="Property tests")], 130, 1, "failure", 100, (203,))],
        runners=[{"name": n, "os": "Linux", "status": s, "busy": b, "labels": ["self-hosted", "linux"]} for n, s, b in (("atlas", "online", True), ("boreas", "online", True), ("ceres", "offline", False))],
        processes=[{"pid": 4101, "command": "omp", "worktree": "/work/settle"}, {"pid": 4202, "command": "claude", "worktree": paths[20]}],
        deployments=[{"id": 1, "sha": sha("v230"), "ref": "v2.3.0", "environment": "production", "created_at": ago(3000), "state": "success", "url": None}],
        coverage=coverage(coordination=("complete", "hcom agents working inside this repository"), review_threads=("partial", "a pull request has more than 100 review threads")))
    agents = [
        agent("a-kestrel", "kestrel", "Money type and journal migration", "working", "leave_alone", "Rebasing #202 on #201 and revalidating", prs=[201, 202], worktrees=["/work/money"],
              verified={"state": "active", "text": "Commit on feat/money-type 20 minutes before the snapshot", "at": ago(20), "evidence": ["git log"]}),
        agent("a-marten", "marten", "Settlement rounding across journal and warehouse", "working", "existing_agent", "Pushing fixes without reproducing the failing property test", prs=[203], worktrees=["/work/settle"], blocker="Property test fails on three-decimal currencies",
              verified={"state": "active", "text": "omp process 4101 in /work/settle", "at": ago(1), "evidence": ["lsof"]},
              prompt=prompt("existing", "Settlement rounding", "Property tests fail on #203 for three-decimal currencies and the last push did not reproduce it.", "Stop pushing. Reproduce with the failing seed, then round through the Money type from #201.", ["Property test passes with the recorded seed", "ci / verify green on the new head"], "#203 green, rebased on #201, with the rounding rule written down.", "a-marten", 203)),
        agent("a-osprey", "osprey", "Partner statement export and rate limit", "waiting", "wait", "Waiting for CI", prs=[204, 208]),
        agent("a-lynx", "lynx", "Warehouse backfill", "blocked", "decide", "Needs a decision on restating closed periods", prs=[205], depends_on_agents=["a-marten"], blocker="Restate closed periods or add adjusting entries?"),
        agent("a-heron", "heron", "Runner image upgrade", "done", "leave_alone", "Waiting for review only", prs=[207], reported={"state": "done", "at": ago(200), "source": "concord"}),
    ]
    attention = [
        item("rounding", "P0", "Stop marten pushing blind fixes to settlement rounding", "intervention", "existing_agent", owner={"kind": "agent", "id": "a-marten"}, blocks=["integration", "release"],
             refs={"prs": [203], "branches": ["feat/settlement-rounding"], "worktrees": ["/work/settle"], "runs": [699]}, reason="Required check fails on property tests; a superseded run is still occupying a runner.",
             consequence="Three pull requests behind it cannot merge and CI time is wasted.", action="Send marten the reproduction-first prompt.", prompt=agents[1]["prompt"]),
        item("periods", "P1", "Choose how to correct closed accounting periods", "decision", "decide", owner={"kind": "agent", "id": "a-lynx"}, blocks=["release"], refs={"prs": [205], "branches": [], "worktrees": [], "runs": []},
             reason="lynx cannot finish the backfill until you decide.", consequence="The backfill misses v2.4.0.", action="Choose adjusting entries or restatement and tell lynx."),
        item("review", "P1", "Review #207 so the runner image can land", "decision", "decide", owner={"kind": "human", "name": "you"}, refs={"prs": [207], "branches": [], "worktrees": [], "runs": []}, reason="Only your review is missing.", consequence="The third runner stays offline.", action="Review #207."),
        item("merge", "P1", "Merge #201 to unblock the journal and settlement work", "decision", "decide", owner={"kind": "agent", "id": "a-kestrel"}, blocks=["integration"], refs={"prs": [201], "branches": [], "worktrees": [], "runs": []}, reason="#201 is ready and everything else builds on it.", consequence="kestrel and marten keep rebasing on an unmerged base.", action="Merge #201."),
        item("unowned", "P2", "Give the duplicate webhook fix an owner", "new_agent", "new_agent", refs={"prs": [206], "branches": [], "worktrees": [], "runs": []}, reason="No agent or person is recorded against #206.", consequence="Nobody will revalidate it after wave 1.", action="Start an agent to own #206 through merge.",
             prompt=prompt("new", "Own #206 to merge", "#206 has no owner.", "Rebase after #201 lands and rerun the retry tests.", ["Retry test passes", "Required checks green"], "#206 merged or a stated blocker.", number=206)),
        item("ci", "P2", "Wait for the queued rate-limit run", "waiting", "wait", owner={"kind": "agent", "id": "a-osprey"}, refs={"prs": [208], "branches": [], "worktrees": [], "runs": [702]}, reason="Both online runners are busy.", consequence="None yet.", action="Wait."),
        item("money", "P3", "Money type migration is on track", "progressing", "leave_alone", owner={"kind": "agent", "id": "a-kestrel"}, refs={"prs": [202], "branches": [], "worktrees": [], "runs": []}, reason="kestrel is revalidating on the right base.", consequence="None.", action="Leave it running."),
        item("stale", "P3", "Tidy old agent slots after the release", "deferred", "decide", reason="28 slots, several untouched for days.", consequence="Disk pressure only.", action="Review after v2.4.0."),
    ]
    dependency = lambda a, b, kind, why: {"from": a, "on": b, "kind": kind, "reason": why, **claim("verified" if kind == "verified" else "inferred", *(["git diff"] if kind == "verified" else []))}
    result = analysis(
        "Settlement rounding is the bottleneck: one intervention with marten and one merge unblock five pull requests.",
        summary={"headline": "Settlement rounding is the bottleneck: one intervention with marten and one merge unblock five pull requests.", "next_action_id": "rounding", "next_action_rationale": "it is burning runner time now"},
        agents=agents, attention=attention,
        pull_requests=[
            assess(201, "ready", "Merge now", agent_id="a-kestrel", integration_risk="medium"),
            assess(202, "awaiting_dependency", "Rebase after #201", agent_id="a-kestrel", depends_on=[201]),
            assess(203, "blocked", "Reproduce the property test failure", agent_id="a-marten", required_ci="failing", depends_on=[201], integration_risk="high", risk_reason="Touches rounding used by the journal"),
            assess(204, "awaiting_ci", "Wait, then request review", agent_id="a-osprey", required_ci="running", review="review_required"),
            assess(205, "wip", "Decide the correction method", agent_id="a-lynx", review="review_required", depends_on=[203], integration_risk="high", release="undecided"),
            assess(206, "unknown", "Assign an owner", release="undecided"),
            assess(207, "awaiting_review", "Review it", agent_id="a-heron", review="review_required"),
            assess(208, "awaiting_ci", "Wait for a runner", agent_id="a-osprey", required_ci="queued", depends_on=[204]),
            assess(209, "ready", "Merge any time", owner="lwh", release="excluded"),
        ],
        ci={"bottlenecks": [{"text": "Both online runners are busy and ceres is offline, so #208 has queued for 14 minutes.", "severity": "medium", **claim("verified", "snapshot.runners")}],
            "redundant_runs": [{"run_id": 701, "superseded_by": 699, "reason": "It builds a commit that #203 has replaced.", "consequence": "Only the stale result is lost.", **claim("verified", "snapshot.active_runs")}],
            "failures": [{"run_id": 699, "pr": 203, "attribution": "implementation", "summary": "Property test: rounding drifts for three-decimal currencies", **claim("verified", "job log")}]},
        integration={
            "existing_plan": {"source": "hcom thread release-2-4", "summary": "kestrel lands Money, then marten rebases settlement.", **claim("reported")},
            "dependencies": [dependency(202, 201, "verified", "Imports the Money type"), dependency(203, 201, "verified", "Uses the new rounding API"), dependency(203, 202, "inferred", "Both rewrite journal rounding"),
                             dependency(205, 203, "declared", "Backfill needs the final rounding rule"), dependency(208, 204, "verified", "Stacked on the export endpoint")],
            "waves": [{"wave": 1, "prs": [201, 204, 209], "prerequisites": [], "revalidation": [], "rationale": "Independent foundations", "deviates_from_plan": False},
                      {"wave": 2, "prs": [202, 208, 206, 207], "prerequisites": ["Wave 1 merged"], "revalidation": ["Rerun journal tests on main"], "rationale": "Build on Money and the export", "deviates_from_plan": False},
                      {"wave": 3, "prs": [203], "prerequisites": ["#202 merged"], "revalidation": ["Property tests with the recorded seed"], "rationale": "Settlement after the journal, not beside it", "deviates_from_plan": True},
                      {"wave": 4, "prs": [205], "prerequisites": ["Correction method decided"], "revalidation": ["Backfill rehearsal"], "rationale": "Depends on the final rounding rule", "deviates_from_plan": False}],
            "semantic_conflicts": [{"prs": [202, 203], "text": "Both define when to round: at write time and at settlement time.", **claim("inferred")}]},
        release={
            "scope": "planned", "latest_published": {"version": "v2.3.0"},
            "latest_deployed": {"version": "v2.3.0", "environment": "production", "at": ago(3000), "state": "verified", "note": "Reconciliation matched after deploy.", **claim("verified", "deployment 1", "reconciliation report")},
            "intended": {"version": "v2.4.0", "note": "Money type, journal and settlement"},
            "tag_checks": [{"tag": "v2.4.0", "state": "missing", "text": "Not created yet. Create it on the final merge commit.", **claim("verified", "git ls-remote --tags origin")}],
            "progression": [{"stage": s, "state": "pending", **claim("unknown")} for s in ("merged", "version_bumped", "tagged", "built", "published", "deployed", "verified")],
            "gates": [{"id": "settlement", "label": "Settlement property tests pass", "stage": "merge", "state": "failed", "owner": "marten", **claim()},
                      {"id": "periods", "label": "Closed-period correction decided", "stage": "merge", "state": "blocked", "owner": "you", **claim()},
                      {"id": "rehearsal", "label": "Migration rehearsal on production copy", "stage": "deploy", "state": "pending", **claim("unknown")}],
            "included_prs": [201, 202, 203, 204, 206, 207, 208], "excluded_prs": [{"number": 209, "reason": "Docs only"}],
            "risks": [{"kind": "migration", "severity": "high", "text": "Journal rows gain a currency scale column.", **claim("verified", "crates/journal/migrations")},
                      {"kind": "compatibility", "severity": "medium", "text": "Partner statements change rounding on new periods.", **claim("inferred")}],
            "post_merge_validation": ["Reconcile the previous day end to end"], "sequence": [{"step": "Merge wave 1"}, {"step": "Merge wave 2"}, {"step": "Merge settlement"}, {"step": "Tag, publish, deploy, verify"}]},
        worktrees=[{"path": "/work/detached-bisect", "disposition": "review_before_removal", "reason": "Detached bisect with no record of its result", **claim("inferred")},
                   {"path": "/work/gone", "disposition": "unknown", "reason": "The volume is not mounted", **claim("unknown")},
                   {"path": "/work/never-pushed", "disposition": "recovery", "reason": "Only copy of a local spike", **claim("verified", "git ls-remote")},
                   {"path": paths[0], "disposition": "safe_to_remove", "reason": "Clean, pushed, merged and confirmed finished by kestrel", **claim("verified", "git log", "hcom")}],
        findings=[{"title": "Cost", "text": "Superseded runs took 11 runner minutes today.", **claim("inferred")}],
        limitations=["One pull request has more than 100 review threads, so its unresolved count is unknown."])
    previous = json.loads(json.dumps(snap))
    previous["timestamp"] = ago(180)
    previous["default_sha"] = sha("previous-main")
    previous["pull_requests"] = [p for p in previous["pull_requests"] if p["number"] != 209] + [pr(198, "Remove the legacy float columns", "chore/drop-floats")]
    previous["pull_requests"][2]["checks"] = GREEN_CHECKS()
    previous["pull_requests"][0]["head_sha"] = sha("pr201-old")
    previous["active_runs"] = previous["active_runs"][:1]
    return snap, result, previous


def partial():
    snap = snapshot(
        pull_requests=[pr(12, "Cache exchange rates", "feat/rate-cache", checks=None, required_checks=None, reviews=None, changed_files=None, unresolved_threads=None, mergeable=None, mergeable_state=None, review_decision=None)],
        worktrees=[tree("/work/ledger", vs_default=None, vs_remote=None, remote_branch="unknown")],
        remote_heads=None, active_runs=None, recent_runs=None, runners=None, releases=None, deployments=None, local_tags=None, remote_tags=None, branches=None, processes=None,
        coverage=coverage(remote_heads=("unavailable", "exit 128: could not reach origin"), pr_details=("partial", "HTTP 502"), active_runs=("unavailable", "HTTP 502"), runners=("unavailable", "HTTP 403"),
                          releases=("unavailable", "HTTP 502"), coordination=("not_configured", "hcom is not installed")),
        errors=[{"source": "active_runs", "message": "exit 1: HTTP 502"}])
    result = analysis("Most of GitHub could not be read, so nothing here shows that the repository is healthy.",
                      pull_requests=[assess(12, "unknown", "Collect again", required_ci="unknown", review="unknown", integration_risk="unknown", confidence="unknown", evidence=[])],
                      limitations=["CI, releases and runners were unavailable."])
    return snap, result


def hostile():
    evil = "</script><script>window.__pwned=1</script><img src=x onerror=window.__pwned=2>"
    snap = snapshot(
        pull_requests=[pr(1, f"{evil} __REPO_STATUS_DATA__ \u2028 {{@html}}", 'feat/"><svg/onload=window.__pwned=3>', url="javascript:window.__pwned=4", checks=[check("<b>bold</b>", required=True)], required_checks=["<b>bold</b>"], changed_files=["<iframe srcdoc=x>.rs"])],
        worktrees=[tree("/work/<img src=x onerror=alert(1)>", "main", last_commit_subject="credential leaked into a subject")])
    result = analysis(f"Metadata tries to inject markup {evil}",
                      summary={"headline": f"Metadata tries to inject markup {evil}", "next_action_id": "x"},
                      attention=[item("x", "P1", evil, "decision", "decide", refs={"prs": [1], "branches": [], "worktrees": [], "runs": []}, evidence=["javascript:window.__pwned=5", "data:text/html,<script>1</script>"])],
                      pull_requests=[assess(1, "unknown", evil)])
    return snap, result


def legacy():
    snap = {"schema_version": 2, "timestamp": NOW.isoformat(), "hostname": "build-host", "repository": {"nameWithOwner": REPO, "url": URL, "defaultBranchRef": {"name": "main"}},
            "default_sha": sha("main"), "worktrees": [{"path": "/work/ledger", "HEAD": sha("main"), "branch": "refs/heads/main", "dirty": False, "last_commit": ago(60), "ahead_behind_default": [0, 0], "ahead_behind_remote": [3, 0]}],
            "remote_heads": {"main": sha("main")}, "local_refs": f"main\t{sha('main')}\t{ago(60)}\torigin/main\n", "local_tags": "", "remote_tags": "",
            "open_prs": [{"number": 5, "title": "Older format pull request", "url": f"{URL}/pull/5", "branch": "feat/old", "head_sha": sha("pr5"), "base": "main", "draft": False, "mergeable": True, "mergeable_state": "clean", "changed_files": ["a.rs"], "checks": [], "reviews": []}],
            "active_runs": [], "recent_runs": [], "runners": [], "latest_releases": [], "deployments": [], "errors": []}
    result = {"schema_version": 2, "sections": [{"title": "Summary", "findings": [{"text": "One pull request is open.", "confidence": "verified", "evidence": []}]}]}
    return snap, result


def main() -> None:
    for name, build in {"healthy": healthy, "blocked": blocked, "busy": busy, "partial": partial, "hostile": hostile, "legacy-v2": legacy}.items():
        folder = HERE / name
        folder.mkdir(exist_ok=True)
        for filename, value in zip(("snapshot.json", "analysis.json", "previous.json"), build()):
            (folder / filename).write_text(json.dumps(value, indent=1) + "\n", encoding="utf-8")
        print(name)


if __name__ == "__main__":
    main()
