"""Upgrade version 2 snapshot and analysis files. Missing information stays null; nothing is invented."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from snapshot import SOURCES, worktree_name

NOTE = "converted from a version 2 snapshot, which recorded less"


def _divergence(value) -> Optional[Dict[str, int]]:
    return {"ahead": value[0], "behind": value[1]} if value else None


def _tags(text: Optional[str], remote: bool) -> Optional[List[Dict[str, str]]]:
    if text is None:
        return None
    targets: Dict[str, str] = {}
    for line in text.splitlines():
        if remote:
            sha, _, ref = line.partition("\t")
            name = ref[len("refs/tags/"):]
            if name.endswith("^{}"):
                targets[name[:-3]] = sha
            else:
                targets.setdefault(name, sha)
        else:
            name, sha, peeled = (line.split("\t") + ["", ""])[:3]
            targets[name] = peeled or sha
    return [{"name": n, "commit": s} for n, s in targets.items()]


def _run(raw: Dict[str, Any]) -> Dict[str, Any]:
    jobs = raw.get("jobs")
    return {
        "id": raw["id"], "name": raw.get("name") or str(raw["id"]), "status": raw.get("status") or "completed",
        "conclusion": raw.get("conclusion"), "event": None, "attempt": None, "workflow_id": None,
        "head_branch": raw.get("head_branch"), "head_sha": raw.get("head_sha") or "", "url": raw.get("html_url"),
        "created_at": raw.get("created_at"), "started_at": None, "updated_at": raw.get("updated_at"), "pr_numbers": [],
        "jobs": None if jobs is None else [{
            "id": j["id"], "name": j["name"], "status": j["status"], "conclusion": j.get("conclusion"),
            "created_at": j.get("created_at"), "started_at": j.get("started_at"), "completed_at": j.get("completed_at"),
            "runner_name": j.get("runner_name") or None, "runner_group": j.get("runner_group_name"),
            "labels": j.get("labels") or [], "url": j.get("html_url"), "step": None,
        } for j in jobs],
    }


def snapshot_v2(old: Dict[str, Any]) -> Dict[str, Any]:
    repo = old.get("repository")
    raw_trees = old.get("worktrees")
    paths = [t["path"] for t in raw_trees or []]
    trees = None if raw_trees is None else [{
        "path": t["path"], "name": worktree_name(t["path"], paths), "head": t.get("HEAD"), "branch": t.get("branch"),
        "detached": bool(t.get("detached")), "locked": "locked" in t, "prunable": "prunable" in t,
        "available": t.get("dirty") is not None, "dirty": t.get("dirty"), "changes": None,
        "last_commit_at": (t.get("last_commit") or "").strip() or None, "last_commit_subject": None, "remote_branch": "unknown",
        "vs_default": _divergence(t.get("ahead_behind_default")), "vs_remote": _divergence(t.get("ahead_behind_remote")),
    } for t in raw_trees]
    refs = old.get("local_refs")
    branches = None if refs is None else [{
        "name": n, "sha": sha, "committed_at": at or None, "upstream": up or None,
        "remote_sha": (old.get("remote_heads") or {}).get(n),
        "worktree": next((t["path"] for t in trees or [] if t["branch"] == f"refs/heads/{n}"), None),
        "vs_default": None, "vs_remote": None,
    } for n, sha, at, up in ((line.split("\t") + ["", "", ""])[:4] for line in refs.splitlines())]
    open_prs = old.get("open_prs")
    pulls = None if open_prs is None else [{
        "number": p["number"], "title": p.get("title") or "", "url": p.get("url") or p.get("html_url") or "", "author": None,
        "branch": p.get("branch") or "", "base": p.get("base") if isinstance(p.get("base"), str) else "",
        "head_sha": p.get("head_sha") or "", "head_repo": p.get("head_repo"), "draft": bool(p.get("draft")),
        "mergeable": p.get("mergeable"), "mergeable_state": p.get("mergeable_state"), "review_decision": None,
        "created_at": None, "updated_at": None, "additions": None, "deletions": None, "labels": [], "requested_reviewers": [],
        "changed_files": p.get("changed_files"),
        "checks": None if p.get("checks") is None else [{
            "name": c.get("name") or "", "status": c.get("status") or "", "conclusion": c.get("conclusion"), "url": c.get("html_url"),
            "started_at": None, "completed_at": None, "required": None,
        } for c in p["checks"]],
        "reviews": None if p.get("reviews") is None else [{
            "state": r.get("state") or "", "commit_id": r.get("commit_id"), "submitted_at": r.get("submitted_at"), "author": None,
        } for r in p["reviews"]],
        "required_checks": None, "unresolved_threads": None,
    } for p in open_prs]
    released = old.get("latest_releases")
    deployments = old.get("deployments")
    converted = {
        "schema_version": 3, "timestamp": old.get("timestamp") or "", "hostname": old.get("hostname") or "unknown",
        "repository": None if not repo else {
            "name_with_owner": repo["nameWithOwner"], "url": repo.get("url"),
            "default_branch": (repo.get("defaultBranchRef") or {}).get("name"),
        },
        "default_sha": old.get("default_sha"), "worktrees": trees, "branches": branches, "remote_heads": old.get("remote_heads"),
        "local_tags": _tags(old.get("local_tags"), False), "remote_tags": _tags(old.get("remote_tags"), True),
        "pull_requests": pulls,
        "active_runs": None if old.get("active_runs") is None else [_run(r) for r in old["active_runs"]],
        "recent_runs": None if old.get("recent_runs") is None else [_run(r) for r in old["recent_runs"]],
        "runners": None if old.get("runners") is None else [{
            "name": r["name"], "os": r.get("os"), "status": r.get("status") or "unknown", "busy": r.get("busy"),
            "labels": [l["name"] if isinstance(l, dict) else l for l in r.get("labels", [])],
        } for r in old["runners"]],
        "releases": None if released is None else [{
            "tag_name": r["tag_name"], "published_at": r.get("published_at"), "draft": bool(r.get("draft")),
            "prerelease": bool(r.get("prerelease")), "url": r.get("html_url"),
        } for r in released],
        "deployments": None if deployments is None else [{
            "id": d["id"], "sha": d["sha"], "ref": d["ref"], "environment": d["environment"], "created_at": d.get("created_at"),
            "state": None, "url": None,
        } for d in deployments],
        "processes": None, "coordination_agents": None,
        "errors": [{"source": "version 2 collector", "message": str(e.get("error"))} for e in old.get("errors", [])],
    }
    have = {"repository": "repository", "worktrees": "worktrees", "branches": "branches", "remote_heads": "remote_heads",
            "tags": "remote_tags", "pull_requests": "pull_requests", "pr_details": "pull_requests", "active_runs": "active_runs",
            "jobs": "active_runs", "recent_runs": "recent_runs", "runners": "runners", "releases": "releases", "deployments": "deployments"}
    converted["coverage"] = [{
        "source": s,
        "state": "partial" if s in have and converted[have[s]] is not None else "unavailable",
        "detail": NOTE,
    } for s in SOURCES]
    return converted


def analysis_v2(old: Dict[str, Any]) -> Dict[str, Any]:
    """Prose sections become findings. No status, owner or priority is derived from prose."""
    return {
        "schema_version": 3,
        "summary": {"headline": "No coordination analysis: this report was built from a version 2 analysis."},
        "findings": [
            {"title": section.get("title"), "text": f.get("text"), "confidence": f.get("confidence"), "evidence": f.get("evidence")}
            for section in old.get("sections", []) for f in section.get("findings", [])
        ],
    }
