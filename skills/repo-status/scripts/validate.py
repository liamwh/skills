#!/usr/bin/env python3
"""Check an analysis against its schema and against the evidence in the snapshot.

The rules here are the guardrails the report depends on: a pull request cannot be called
ready, or a worktree safe to remove, when the collected evidence says otherwise.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, Iterator, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

GREEN = {"success", "neutral", "skipped"}
LANE_INTERACTION = {
    "decision": "decide", "intervention": "existing_agent", "new_agent": "new_agent",
    "waiting": "wait", "progressing": "leave_alone",
}
STEER = {"existing_agent": "existing", "new_agent": "new"}


def _claims(value: Any, path: str = "$") -> Iterator[Tuple[str, Dict[str, Any]]]:
    """Every object that states a confidence."""
    if isinstance(value, dict):
        if "confidence" in value:
            yield path, value
        for key, item in value.items():
            yield from _claims(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _claims(item, f"{path}[{index}]")


def _duplicates(values) -> List[Any]:
    seen, repeated = set(), []
    for value in values:
        if value in seen:
            repeated.append(value)
        seen.add(value)
    return repeated


def not_ready_reasons(pr: Dict[str, Any], assessment: Dict[str, Any], open_numbers: set, depends_on: set) -> List[str]:
    """Why the evidence does not support calling this pull request ready."""
    reasons = []
    if pr["draft"]:
        reasons.append("it is a draft")
    if pr["mergeable"] is not True:
        reasons.append("GitHub does not report it as mergeable")
    if pr["mergeable_state"] in ("dirty", "blocked", "behind", "unknown", None):
        reasons.append(f"its merge state is {pr['mergeable_state'] or 'unknown'}")
    if pr["checks"] is None:
        reasons.append("its checks were not collected")
    else:
        bad = [c["name"] for c in pr["checks"] if c["status"] != "completed" or c["conclusion"] not in GREEN]
        if bad:
            reasons.append(f"checks are failing or unfinished: {', '.join(bad[:4])}")
    if pr["required_checks"] is None:
        reasons.append("the required checks could not be read")
    elif pr["checks"] is not None:
        missing = set(pr["required_checks"]) - {c["name"] for c in pr["checks"]}
        if missing:
            reasons.append(f"required checks have not reported: {', '.join(sorted(missing))}")
    if pr["review_decision"] in ("CHANGES_REQUESTED", "REVIEW_REQUIRED"):
        reasons.append(f"review decision is {pr['review_decision'].lower()}")
    if pr["unresolved_threads"] is None:
        reasons.append("review threads were not collected")
    elif pr["unresolved_threads"]:
        reasons.append(f"{pr['unresolved_threads']} review threads are unresolved")
    waiting = sorted(depends_on & open_numbers)
    if waiting:
        reasons.append(f"it depends on open pull requests {waiting}")
    if assessment["required_ci"] not in ("passing", "none"):
        reasons.append(f"required_ci says {assessment['required_ci']}")
    if assessment["review"] not in ("approved", "not_required"):
        reasons.append(f"review says {assessment['review']}")
    return reasons


def rules(snapshot: Dict[str, Any], analysis: Dict[str, Any]) -> List[str]:
    """Cross-reference rules. Assumes both documents already match their schemas."""
    errors: List[str] = []
    fail = errors.append
    prs = snapshot["pull_requests"]
    by_number = {p["number"]: p for p in prs or []}
    trees = {t["path"]: t for t in snapshot["worktrees"] or []}
    agents = analysis.get("agents", [])
    agent_ids = {a["id"] for a in agents}
    attention = analysis.get("attention", [])
    assessments = analysis.get("pull_requests", [])
    integration = analysis.get("integration", {})

    for label, values in (
        ("agents[].id", [a["id"] for a in agents]), ("attention[].id", [a["id"] for a in attention]),
        ("pull_requests[].number", [p["number"] for p in assessments]),
        ("worktrees[].path", [w["path"] for w in analysis.get("worktrees", [])]),
    ):
        for value in _duplicates(values):
            fail(f"{label}: {value!r} appears twice; keep one entry")

    headline = analysis["summary"]["headline"]
    if headline.startswith("TODO"):
        fail("summary.headline: still the scaffold placeholder; write one sentence on the state of the effort")

    if prs is not None:
        assessed = {p["number"] for p in assessments}
        for number in sorted(set(by_number) - assessed):
            fail(f"pull_requests: open #{number} has no assessment; add one (readiness unknown is allowed)")
        for number in sorted(assessed - set(by_number)):
            fail(f"pull_requests: #{number} is not an open pull request in the snapshot; remove it")

    def known_agent(value, where):
        if value is not None and value not in agent_ids:
            fail(f"{where}: {value!r} is not in agents[].id; add the agent or drop the reference")

    for agent in agents:
        for other in agent.get("depends_on_agents", []):
            known_agent(other, f"agents[{agent['id']}].depends_on_agents")
    for item in assessments:
        known_agent(item.get("agent_id"), f"pull_requests[#{item['number']}].agent_id")
    for item in analysis.get("worktrees", []):
        known_agent(item.get("agent_id"), f"worktrees[{item['path']}].agent_id")

    def check_prompt(owner: Dict[str, Any], where: str) -> None:
        prompt, interaction = owner.get("prompt"), owner["interaction"]
        if interaction in STEER:
            if not prompt:
                fail(f"{where}.prompt: required when interaction is {interaction}")
                return
            recipient = prompt["recipient"]
            if recipient["mode"] != STEER[interaction]:
                fail(f"{where}.prompt.recipient.mode: must be {STEER[interaction]} to match interaction {interaction}")
            if recipient["mode"] == "existing" and not (recipient.get("agent_id") or recipient.get("label")):
                fail(f"{where}.prompt.recipient: name the existing agent with agent_id or label")
            known_agent(recipient.get("agent_id"), f"{where}.prompt.recipient.agent_id")
        elif prompt and interaction in ("wait", "leave_alone"):
            fail(f"{where}.prompt: remove it; interaction {interaction} means nothing should be sent")

    for agent in agents:
        check_prompt(agent, f"agents[{agent['id']}]")
    for item in attention:
        where = f"attention[{item['id']}]"
        check_prompt(item, where)
        expected = LANE_INTERACTION.get(item["lane"])
        if expected and item["interaction"] != expected:
            fail(f"{where}: lane {item['lane']} goes with interaction {expected}, not {item['interaction']}")
        owner = item["owner"]
        if owner["kind"] == "agent":
            known_agent(owner.get("id"), f"{where}.owner.id")
        for path in item.get("refs", {}).get("worktrees", []):
            if path not in trees:
                fail(f"{where}.refs.worktrees: {path!r} is not a worktree path in the snapshot")

    next_id = analysis["summary"].get("next_action_id")
    actionable = [a for a in attention if a["lane"] not in ("progressing", "deferred", "waiting")]
    if actionable and not next_id:
        fail("summary.next_action_id: required; name the single highest-leverage attention item")
    if next_id:
        chosen = next((a for a in attention if a["id"] == next_id), None)
        if chosen is None:
            fail(f"summary.next_action_id: {next_id!r} is not an attention[].id")
        elif chosen not in actionable:
            fail(f"summary.next_action_id: {next_id!r} is in lane {chosen['lane']}; pick something the lead can act on")

    for path, claim in _claims(analysis):
        if claim["confidence"] == "verified" and not claim.get("evidence"):
            fail(f"{path}: confidence verified needs evidence; cite it or lower the confidence")

    declared = {(d["from"], d["on"]) for d in integration.get("dependencies", [])}
    for item in assessments:
        number = item["number"]
        if item["readiness"] != "ready" or number not in by_number:
            continue
        depends_on = set(item.get("depends_on", [])) | {on for source, on in declared if source == number}
        reasons = not_ready_reasons(by_number[number], item, set(by_number), depends_on)
        if reasons:
            fail(f"pull_requests[#{number}].readiness: cannot be ready because {'; '.join(reasons)}")

    wave_of: Dict[int, int] = {}
    for wave in integration.get("waves", []):
        for number in wave["prs"]:
            if number in wave_of:
                fail(f"integration.waves: #{number} is in two waves")
            wave_of[number] = wave["wave"]
            if prs is not None and number not in by_number:
                fail(f"integration.waves: #{number} is not an open pull request")
    all_dependencies = declared | {(p["number"], on) for p in assessments for on in p.get("depends_on", [])}
    for source, on in sorted(all_dependencies):
        if source in wave_of and on in wave_of and wave_of[source] <= wave_of[on]:
            fail(f"integration.waves: #{source} depends on #{on}, so it must be in a later wave")

    release = analysis.get("release")
    if release:
        errors += _release_rules(snapshot, release)

    for item in analysis.get("worktrees", []):
        where = f"worktrees[{item['path']}]"
        tree = trees.get(item["path"])
        if snapshot["worktrees"] is not None and tree is None:
            fail(f"{where}: not a worktree path in the snapshot")
            continue
        if tree and item["disposition"] == "safe_to_remove":
            unpushed_unknown = tree["vs_remote"] is None and (tree["vs_default"] is None or tree["vs_default"]["ahead"] > 0)
            if tree["dirty"] is not False or not tree["available"] or tree["locked"]:
                fail(f"{where}.disposition: cannot be safe_to_remove; it is dirty, unreadable or locked")
            elif (tree["vs_remote"] and tree["vs_remote"]["ahead"] > 0) or unpushed_unknown:
                fail(f"{where}.disposition: cannot be safe_to_remove; it may hold unpushed commits")

    gaps = [c["source"] for c in snapshot["coverage"] if c["state"] in ("partial", "unavailable")]
    if gaps and not analysis.get("limitations"):
        fail(f"limitations: state what the coverage gaps mean for the advice ({', '.join(gaps)})")
    return errors


def _release_rules(snapshot: Dict[str, Any], release: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    fail = errors.append
    for label, values in (("release.gates[].id", [g["id"] for g in release.get("gates", [])]),
                          ("release.progression[].stage", [p["stage"] for p in release.get("progression", [])])):
        for value in _duplicates(values):
            fail(f"{label}: {value!r} appears twice")
    intended = release.get("intended") or {}
    version = intended.get("version")
    names = {version, f"v{version}", version[1:] if version and version.startswith("v") else version} if version else set()
    done = {p["stage"] for p in release.get("progression", []) if p["state"] == "done"}
    remote = snapshot["remote_tags"]
    if "tagged" in done and version and remote is not None and not any(t["name"] in names for t in remote):
        fail(f"release.progression: tagged is done but no remote tag for {version} exists; mark it pending")
    releases = snapshot["releases"]
    if "published" in done and version and releases is not None and not any(r["tag_name"] in names and not r["draft"] for r in releases):
        fail(f"release.progression: published is done but GitHub has no published release for {version}")
    deployed = release.get("latest_deployed") or {}
    if "verified" in done and deployed.get("state") != "verified":
        fail("release.progression: verified is done but latest_deployed.state is not verified")
    for check in release.get("tag_checks", []):
        if check["state"] != "ok":
            continue
        local = next((t["commit"] for t in snapshot["local_tags"] or [] if t["name"] == check["tag"]), None)
        there = next((t["commit"] for t in remote or [] if t["name"] == check["tag"]), None)
        commit = intended.get("commit")
        if there is None or (local is not None and local != there) or (commit and version and check["tag"] in names and there != commit):
            fail(f"release.tag_checks[{check['tag']}]: cannot be ok; local, remote and intended commits do not agree")
    return errors


def validate(snapshot: Dict[str, Any], analysis: Dict[str, Any], legacy: bool = False) -> List[str]:
    errors = [f"snapshot{e[1:]}" for e in schema.check(snapshot, schema.load("snapshot"))]
    errors += [f"analysis{e[1:]}" for e in schema.check(analysis, schema.load("analysis"))]
    if errors or legacy:
        return errors
    return rules(snapshot, analysis)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--analysis", required=True)
    args = parser.parse_args()
    try:
        snapshot, analysis = (json.loads(Path(p).read_text(encoding="utf-8")) for p in (args.snapshot, args.analysis))
    except (OSError, ValueError) as error:
        print(f"validate: {error}", file=sys.stderr)
        return 1
    errors = validate(snapshot, analysis)
    for error in errors:
        print(error, file=sys.stderr)
    print(f"{len(errors)} problem(s)" if errors else "analysis is valid")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
