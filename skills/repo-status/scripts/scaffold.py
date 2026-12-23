#!/usr/bin/env python3
"""Write an analysis skeleton from a snapshot and print the facts that need judgement.

Read the digest instead of the raw snapshot; open the snapshot only for what it points to.
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import overlaps  # noqa: E402
from validate import GREEN  # noqa: E402

REVIEW = {"APPROVED": "approved", "CHANGES_REQUESTED": "changes_requested", "REVIEW_REQUIRED": "review_required"}


def required_ci(pr: Dict[str, Any]) -> str:
    checks = pr["checks"]
    if checks is None or pr["required_checks"] is None:
        return "unknown"
    wanted = [c for c in checks if c["required"]] if pr["required_checks"] else checks
    if set(pr["required_checks"]) - {c["name"] for c in checks}:
        return "queued"
    if not wanted:
        return "none"
    if any(c["status"] == "completed" and c["conclusion"] not in GREEN for c in wanted):
        return "failing"
    if any(c["status"] == "in_progress" for c in wanted):
        return "running"
    return "passing" if all(c["status"] == "completed" for c in wanted) else "queued"


def scaffold(snapshot: Dict[str, Any]) -> Dict[str, Any]:
    pulls = [{
        "number": p["number"], "readiness": "unknown", "readiness_reason": "Not yet assessed", "required_ci": required_ci(p),
        "review": REVIEW.get(p["review_decision"], "unknown"), "depends_on": [], "integration_risk": "unknown",
        "release": "undecided", "next_action": "Assess this pull request", "confidence": "unknown", "evidence": [],
    } for p in snapshot["pull_requests"] or []]
    gaps = [f"{c['source']}: {c['state']}" for c in snapshot["coverage"] if c["state"] in ("partial", "unavailable")]
    return {
        "schema_version": 3, "generated_at": snapshot["timestamp"],
        "summary": {"headline": "TODO: one sentence on the state of the effort"},
        "agents": [], "attention": [], "pull_requests": pulls,
        "ci": {"bottlenecks": [], "redundant_runs": [], "failures": []},
        "integration": {"existing_plan": None, "dependencies": [], "waves": [], "semantic_conflicts": []},
        "worktrees": [], "findings": [], "limitations": gaps,
    }


def digest(snapshot: Dict[str, Any], limit: int = 25) -> str:
    out: List[str] = []

    def block(title: str, lines) -> None:
        lines = list(lines)
        if lines:
            out.append(f"\n## {title} ({len(lines)})")
            out.extend(f"- {line}" for line in lines[:limit])
            if len(lines) > limit:
                out.append(f"- ... {len(lines) - limit} more in snapshot.json")

    repo = snapshot["repository"]
    out.append(f"# {repo['name_with_owner'] if repo else 'repository unverified'} at {snapshot['timestamp']}")
    block("Coverage gaps: absence here is not health", (f"{c['source']} {c['state']}: {c['detail'] or ''}" for c in snapshot["coverage"] if c["state"] in ("partial", "unavailable")))

    def pr_line(p):
        bad = [c["name"] for c in p["checks"] or [] if c["status"] == "completed" and c["conclusion"] not in GREEN]
        pending = [c["name"] for c in p["checks"] or [] if c["status"] != "completed"]
        facts = [
            "draft" if p["draft"] else "", f"base {p['base']}", f"merge {p['mergeable_state']}", f"review {p['review_decision']}",
            f"threads {p['unresolved_threads']}", f"failing {bad[:3]}" if bad else "", f"pending {len(pending)}" if pending else "",
            f"required {p['required_checks']}",
        ]
        return f"#{p['number']} {p['title'][:90]} [{p['branch']}] " + ", ".join(f for f in facts if f)

    block("Open pull requests", map(pr_line, snapshot["pull_requests"] or []))
    block("Shared files between open pull requests (candidates)", (f"#{o['prs'][0]} and #{o['prs'][1]}: {', '.join(o['files'][:4])}" for o in overlaps(snapshot)))
    block("Active runs", (f"{r['id']} {r['name']} on {r['head_branch']} {r['status']}: " + "; ".join(f"{j['name']}={j['status']}@{j['runner_name']}" for j in (r["jobs"] or [])[:5]) for r in snapshot["active_runs"] or []))
    heads = {p["head_sha"] for p in snapshot["pull_requests"] or []} | {snapshot["default_sha"]}
    block("Failed runs on current heads", (f"{r['id']} {r['name']} on {r['head_branch']}: " + ", ".join(f"{j['name']} at {j['step']}" for j in r["jobs"] or [] if j["conclusion"] == "failure") for r in snapshot["recent_runs"] or [] if r["conclusion"] == "failure" and r["head_sha"] in heads))
    block("Runners", (f"{r['name']} {r['status']} {'busy' if r['busy'] else 'idle'} {r['labels']}" for r in snapshot["runners"] or []))
    trees = snapshot["worktrees"] or []
    notable = [t for t in trees if t["dirty"] is not False or (t["vs_remote"] or {}).get("ahead") or t["detached"]]
    block(f"Worktrees with unsaved, detached or unreadable state (of {len(trees)})", (
        f"{t['path']} [{(t['branch'] or 'detached').replace('refs/heads/', '')}] "
        f"dirty={t['dirty']} unpushed={(t['vs_remote'] or {}).get('ahead', '?')} remote={t['remote_branch']} last={t['last_commit_at']}"
        for t in sorted(notable, key=lambda t: t["last_commit_at"] or "", reverse=True)))
    seen = [f"{a['source']} {a['name']} ({a['tool']}) {a['status']} in {a['worktree']}" for a in snapshot["coordination_agents"] or []]
    seen += [f"process {p['command']} {p['pid']} in {p['worktree']}" for p in snapshot["processes"] or []]
    block("Agents seen on this machine", seen)
    block("Published releases", (f"{r['tag_name']} {r['published_at']}{' draft' if r['draft'] else ''}" for r in (snapshot["releases"] or [])[:5]))
    local = {t["name"]: t["commit"] for t in snapshot["local_tags"] or []}
    remote = {t["name"]: t["commit"] for t in snapshot["remote_tags"] or []}
    block("Tags that differ between local and remote", (f"{n}: local {local.get(n)} remote {remote.get(n)}" for n in sorted(set(local) | set(remote)) if snapshot["local_tags"] is not None and snapshot["remote_tags"] is not None and local.get(n) != remote.get(n)))
    block("Recent deployments", (f"{d['environment']} {d['ref']} {d['sha'][:8]} {d['state']} {d['created_at']}" for d in itertools.islice(snapshot["deployments"] or [], 6)))
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--out", required=True, help="analysis.json to create")
    parser.add_argument("--force", action="store_true", help="replace an existing analysis")
    args = parser.parse_args()
    out = Path(args.out)
    if out.exists() and not args.force:
        print(f"scaffold: {out} exists; pass --force to replace it", file=sys.stderr)
        return 1
    snapshot = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    if snapshot.get("schema_version") != 3:
        print("scaffold: needs a version 3 snapshot; collect a new one with snapshot.py", file=sys.stderr)
        return 1
    out.write_text(json.dumps(scaffold(snapshot), indent=1) + "\n", encoding="utf-8")
    print(digest(snapshot))
    return 0


if __name__ == "__main__":
    sys.exit(main())
