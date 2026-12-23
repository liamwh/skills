#!/usr/bin/env python3
"""Collect read-only Git and GitHub evidence as a version 3 snapshot on stdout.

Python 3.9+, git and gh. Never fetches, checks out, writes to the repository, or sends
anything but GET requests and GraphQL queries. `null` in the output means "not collected".
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import os
import re
import shutil
import socket
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
from redact import redact, redact_text  # noqa: E402

SOURCES = (
    "repository", "worktrees", "branches", "remote_heads", "tags", "pull_requests", "pr_details",
    "branch_protection", "review_threads", "active_runs", "jobs", "recent_runs", "runners", "releases",
    "deployments", "processes", "coordination",
)
AGENT_COMMANDS = {"omp", "claude", "codex", "opencode", "gemini", "cursor-agent", "amp", "aider", "goose", "pi"}
ACTIVE_STATES = ("queued", "in_progress", "waiting", "pending", "requested")
FAILED = {"failure", "timed_out", "startup_failure", "action_required"}
ENV = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", GH_PROMPT_DISABLED="1", GH_NO_UPDATE_NOTIFIER="1", LC_ALL="C")


class CommandError(Exception):
    pass


def run_command(args: Sequence[str], cwd: Optional[str] = None, check: bool = True) -> str:
    try:
        done = subprocess.run(list(args), cwd=cwd, env=ENV, capture_output=True, text=True, errors="replace", timeout=90)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise CommandError(str(error)) from error
    if check and done.returncode:
        raise CommandError(f"exit {done.returncode}: {done.stderr.strip()[:400]}")
    return done.stdout


Runner = Callable[..., str]


def pooled(function: Callable[[Any], Any], items: Sequence[Any], workers: int = 6) -> List[Any]:
    if not items:
        return []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(function, items))


def parse_worktrees(raw: str) -> List[Dict[str, str]]:
    """Parse `git worktree list --porcelain -z`."""
    trees: List[Dict[str, str]] = []
    for field in raw.split("\0"):
        if not field:
            continue
        key, _, value = field.partition(" ")
        if key == "worktree":
            trees.append({"path": value})
        elif trees:
            trees[-1][key] = value
    return [tree for tree in trees if "bare" not in tree]


def parse_status(raw: str) -> Dict[str, int]:
    """Count staged, unstaged and untracked entries of `git status --porcelain=v1 -z`."""
    counts = {"staged": 0, "unstaged": 0, "untracked": 0}
    fields = iter(raw.split("\0"))
    for entry in fields:
        if len(entry) < 3:
            continue
        x, y = entry[0], entry[1]
        if x in "RC" or y in "RC":
            next(fields, None)  # the original path of a rename or copy
        if x == "?":
            counts["untracked"] += 1
            continue
        counts["staged"] += x != " "
        counts["unstaged"] += y != " "
    return counts


def worktree_name(path: str, others: Sequence[str]) -> str:
    """A short label that still tells trees apart when their folder names repeat."""
    parts = Path(path).parts
    base = parts[-1]
    ambiguous = base in {"checkout", "repo", "worktree", "src"} or sum(Path(o).name == base for o in others) > 1
    return "/".join(parts[-2:]) if ambiguous and len(parts) > 1 else base


class Collector:
    def __init__(self, repo: str, run: Runner = run_command):
        self.repo = repo
        self.run = run
        self.coverage: Dict[str, Dict[str, Optional[str]]] = {}
        self.errors: List[Dict[str, str]] = []

    # -- bookkeeping -----------------------------------------------------------------
    def cover(self, source: str, state: str, detail: Optional[str] = None) -> None:
        rank = {"complete": 0, "not_configured": 1, "partial": 2, "unavailable": 3}
        current = self.coverage.get(source)
        if current is None or rank[state] > rank[current["state"]]:
            self.coverage[source] = {"state": state, "detail": redact_text(detail) if detail else None}

    def fail(self, source: str, error: Exception, state: str = "unavailable") -> None:
        message = redact_text(str(error))
        self.errors.append({"source": source, "message": message})
        self.cover(source, state, message.splitlines()[0][:200] if message else None)

    def git(self, *args: str, cwd: Optional[str] = None) -> str:
        return self.run(["git", *args], cwd=cwd or self.repo)

    def api(self, endpoint: str) -> Any:
        return json.loads(self.run(["gh", "api", "--method", "GET", endpoint], cwd=self.repo))

    def pages(self, endpoint: str, key: Optional[str] = None) -> List[Any]:
        data = json.loads(self.run(["gh", "api", "--method", "GET", "--paginate", "--slurp", endpoint], cwd=self.repo))
        return [item for page in data for item in (page[key] if key else page)]

    def divergence(self, left: Optional[str], right: Optional[str]) -> Optional[Dict[str, int]]:
        if not left or not right:
            return None
        try:
            ahead, behind = self.git("rev-list", "--left-right", "--count", f"{left}...{right}").split()
        except (CommandError, ValueError):
            return None  # an object is missing locally; the report says "unknown"
        return {"ahead": int(ahead), "behind": int(behind)}

    # -- local git -------------------------------------------------------------------
    def repository(self) -> Optional[Dict[str, Optional[str]]]:
        try:
            view = json.loads(self.run(["gh", "repo", "view", "--json", "nameWithOwner,defaultBranchRef,url"], cwd=self.repo))
            origin = self.git("remote", "get-url", "origin").strip()
        except (CommandError, ValueError) as error:
            self.fail("repository", error)
            return None
        match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$", origin)
        if not match or match.group(1).lower() != view["nameWithOwner"].lower():
            self.fail("repository", CommandError("git origin does not match the repository GitHub CLI selected"))
            return None
        self.cover("repository", "complete")
        branch = (view.get("defaultBranchRef") or {}).get("name")
        return {"name_with_owner": view["nameWithOwner"], "url": view.get("url"), "default_branch": branch}

    def remote_heads(self) -> Optional[Dict[str, str]]:
        try:
            lines = self.git("ls-remote", "--heads", "origin").splitlines()
        except CommandError as error:
            self.fail("remote_heads", error)
            return None
        self.cover("remote_heads", "complete")
        return {ref[len("refs/heads/"):]: sha for sha, _, ref in (line.partition("\t") for line in lines) if ref.startswith("refs/heads/")}

    def tags(self):
        local = remote = None
        try:
            raw = self.git("for-each-ref", "--format=%(refname:short)%00%(objectname)%00%(*objectname)", "refs/tags")
            local = [{"name": n, "commit": peeled or sha} for n, sha, peeled in (line.split("\0") for line in raw.splitlines())]
            self.cover("tags", "complete")
        except (CommandError, ValueError) as error:
            self.fail("tags", error, "partial")
        try:
            targets: Dict[str, str] = {}
            for line in self.git("ls-remote", "--tags", "origin").splitlines():
                sha, _, ref = line.partition("\t")
                name = ref[len("refs/tags/"):]
                if name.endswith("^{}"):
                    targets[name[:-3]] = sha
                else:
                    targets.setdefault(name, sha)
            remote = [{"name": name, "commit": sha} for name, sha in targets.items()]
            self.cover("tags", "complete")
        except CommandError as error:
            self.fail("tags", error, "partial")
        return local, remote

    def branch_table(self) -> Optional[List[Dict[str, Optional[str]]]]:
        try:
            raw = self.git("for-each-ref", "--format=%(refname:short)%00%(objectname)%00%(committerdate:iso-strict)%00%(upstream:short)", "refs/heads")
        except CommandError as error:
            self.fail("branches", error)
            return None
        self.cover("branches", "complete")
        rows = (line.split("\0") for line in raw.splitlines())
        return [{"name": n, "sha": sha, "committed_at": at or None, "upstream": up or None} for n, sha, at, up in rows]

    @staticmethod
    def remote_name(branch: str, upstream: Optional[str]) -> str:
        return upstream[len("origin/"):] if upstream and upstream.startswith("origin/") else branch

    def worktrees(self, heads, base: Optional[str], upstreams: Dict[str, Optional[str]]) -> Optional[List[Dict[str, Any]]]:
        try:
            trees = parse_worktrees(self.git("worktree", "list", "--porcelain", "-z"))
        except CommandError as error:
            self.fail("worktrees", error)
            return None
        self.cover("worktrees", "complete")
        paths = [tree["path"] for tree in trees]

        def inspect(tree: Dict[str, str]) -> Dict[str, Any]:
            path, head = tree["path"], tree.get("HEAD")
            ref = tree.get("branch")
            branch = ref[len("refs/heads/"):] if ref else None
            changes = None
            if Path(path).is_dir():
                try:
                    changes = parse_status(self.git("status", "--porcelain=v1", "-z", cwd=path))
                except CommandError as error:
                    self.fail("worktrees", error, "partial")
            else:
                self.cover("worktrees", "partial", "at least one worktree directory is not reachable")
            at = subject = None
            if head:
                try:
                    at, _, subject = self.git("log", "-1", "--format=%cI%x00%s", head).strip().partition("\0")
                except CommandError:
                    pass
            remote_sha = None
            presence = "none"
            if branch:
                name = self.remote_name(branch, upstreams.get(branch))
                remote_sha = (heads or {}).get(name)
                presence = "unknown" if heads is None else "present" if remote_sha else "missing"
            return {
                "path": path, "name": worktree_name(path, paths), "head": head, "branch": ref,
                "detached": "detached" in tree, "locked": "locked" in tree, "prunable": "prunable" in tree,
                "available": changes is not None, "dirty": None if changes is None else any(changes.values()),
                "changes": changes, "last_commit_at": at or None, "last_commit_subject": subject or None,
                "remote_branch": presence, "vs_default": self.divergence(head, base), "vs_remote": self.divergence(head, remote_sha),
            }

        return pooled(inspect, trees)

    def branches(self, table, trees, heads, base):
        if table is None:
            return None
        checked_out = {t["branch"][len("refs/heads/"):]: t["path"] for t in (trees or []) if t["branch"]}

        def describe(row):
            remote_sha = (heads or {}).get(self.remote_name(row["name"], row["upstream"]))
            return dict(row, remote_sha=remote_sha, worktree=checked_out.get(row["name"]),
                        vs_default=self.divergence(row["sha"], base), vs_remote=self.divergence(row["sha"], remote_sha))

        return pooled(describe, table)

    # -- GitHub ----------------------------------------------------------------------
    def required_checks(self, slug: str, branch: str) -> Optional[List[str]]:
        """Required status checks from rulesets and classic protection; None if either cannot be read."""
        names: List[str] = []
        try:
            for rule in self.api(f"repos/{slug}/rules/branches/{branch}"):
                if rule.get("type") == "required_status_checks":
                    names += [c["context"] for c in rule.get("parameters", {}).get("required_status_checks", [])]
        except (CommandError, ValueError) as error:
            self.fail("branch_protection", error, "partial")
            return None
        try:
            classic = self.api(f"repos/{slug}/branches/{branch}/protection/required_status_checks")
            names += [c["context"] for c in classic.get("checks", [])] or classic.get("contexts", [])
        except (CommandError, ValueError) as error:
            if "HTTP 404" not in str(error):
                self.fail("branch_protection", error, "partial")
                return None
        self.cover("branch_protection", "complete")
        return sorted(set(names))

    def review_state(self, slug: str) -> Dict[int, Dict[str, Any]]:
        owner, name = slug.split("/")
        query = (
            "query($owner:String!,$name:String!,$cursor:String){repository(owner:$owner,name:$name){"
            "pullRequests(states:OPEN,first:50,after:$cursor){pageInfo{hasNextPage endCursor} nodes{number reviewDecision "
            "reviewThreads(first:100){pageInfo{hasNextPage} nodes{isResolved}}}}}}"
        )
        found: Dict[int, Dict[str, Any]] = {}
        cursor = None
        try:
            while True:
                args = ["gh", "api", "graphql", "-f", f"query={query}", "-f", f"owner={owner}", "-f", f"name={name}"]
                if cursor:
                    args += ["-f", f"cursor={cursor}"]
                page = json.loads(self.run(args, cwd=self.repo))["data"]["repository"]["pullRequests"]
                for node in page["nodes"]:
                    threads = node["reviewThreads"]
                    truncated = threads["pageInfo"]["hasNextPage"]
                    if truncated:
                        self.cover("review_threads", "partial", "a pull request has more than 100 review threads")
                    found[node["number"]] = {
                        "review_decision": node["reviewDecision"],
                        "unresolved_threads": None if truncated else sum(not t["isResolved"] for t in threads["nodes"]),
                    }
                if not page["pageInfo"]["hasNextPage"]:
                    break
                cursor = page["pageInfo"]["endCursor"]
            self.cover("review_threads", "complete")
        except (CommandError, ValueError, KeyError, TypeError) as error:
            self.fail("review_threads", error)
        return found

    def optional(self, source: str, fetch: Callable[[], Any], state: str = "unavailable") -> Any:
        try:
            value = fetch()
        except (CommandError, ValueError, KeyError, TypeError) as error:
            self.fail(source, error, state)
            return None
        self.cover(source, "complete")
        return value

    def pull_requests(self, slug: str) -> Optional[List[Dict[str, Any]]]:
        listed = self.optional("pull_requests", lambda: self.pages(f"repos/{slug}/pulls?state=open&per_page=100"))
        if listed is None:
            return None
        reviews_by_pr = self.review_state(slug) if listed else {}
        required = {base: self.required_checks(slug, base) for base in {p["base"]["ref"] for p in listed}}
        self.cover("pr_details", "complete")

        def inspect(item: Dict[str, Any]) -> Dict[str, Any]:
            number, sha, base = item["number"], item["head"]["sha"], item["base"]["ref"]
            root = f"repos/{slug}/pulls/{number}"
            detail = self.optional("pr_details", lambda: self.api(root), "partial") or {}
            files = self.optional("pr_details", lambda: self.pages(f"{root}/files?per_page=100"), "partial")
            runs = self.optional("pr_details", lambda: self.pages(f"repos/{slug}/commits/{sha}/check-runs?per_page=100", "check_runs"), "partial")
            statuses = self.optional("pr_details", lambda: self.api(f"repos/{slug}/commits/{sha}/status?per_page=100")["statuses"], "partial")
            reviews = self.optional("pr_details", lambda: self.pages(f"{root}/reviews?per_page=100"), "partial")
            need = required[base]
            checks = None
            if runs is not None and statuses is not None:
                checks = [
                    {"name": c["name"], "status": c["status"], "conclusion": c.get("conclusion"), "url": c.get("html_url"),
                     "started_at": c.get("started_at"), "completed_at": c.get("completed_at")} for c in runs
                ] + [
                    {"name": c["context"], "status": "pending" if c["state"] == "pending" else "completed",
                     "conclusion": None if c["state"] == "pending" else c["state"], "url": c.get("target_url"),
                     "started_at": c.get("created_at"), "completed_at": c.get("updated_at")} for c in statuses
                ]
                for check in checks:
                    check["required"] = None if need is None else check["name"] in need
            extra = reviews_by_pr.get(number, {})
            return {
                "number": number, "title": item["title"], "url": item["html_url"], "author": (item.get("user") or {}).get("login"),
                "branch": item["head"]["ref"], "base": base, "head_sha": sha,
                "head_repo": (item["head"].get("repo") or {}).get("full_name"), "draft": bool(item["draft"]),
                "mergeable": detail.get("mergeable"), "mergeable_state": detail.get("mergeable_state"),
                "review_decision": extra.get("review_decision"), "created_at": item.get("created_at"), "updated_at": item.get("updated_at"),
                "additions": detail.get("additions"), "deletions": detail.get("deletions"),
                "labels": [label["name"] for label in item.get("labels", [])],
                "requested_reviewers": [r["login"] for r in item.get("requested_reviewers", [])],
                "changed_files": None if files is None else [f["filename"] for f in files], "checks": checks,
                "reviews": None if reviews is None else [
                    {"state": r["state"], "commit_id": r.get("commit_id"), "submitted_at": r.get("submitted_at"),
                     "author": (r.get("user") or {}).get("login")} for r in reviews
                ],
                "required_checks": need, "unresolved_threads": extra.get("unresolved_threads"),
            }

        return pooled(inspect, listed, workers=4)

    def jobs(self, slug: str, run_id: int) -> Optional[List[Dict[str, Any]]]:
        raw = self.optional("jobs", lambda: self.pages(f"repos/{slug}/actions/runs/{run_id}/jobs?per_page=100&filter=latest", "jobs"), "partial")
        if raw is None:
            return None

        def step(job):
            steps = job.get("steps") or []
            wanted = [s for s in steps if s.get("status") == "in_progress" or s.get("conclusion") in FAILED]
            return wanted[0]["name"] if wanted else None

        return [{
            "id": j["id"], "name": j["name"], "status": j["status"], "conclusion": j.get("conclusion"),
            "created_at": j.get("created_at"), "started_at": j.get("started_at"), "completed_at": j.get("completed_at"),
            "runner_name": j.get("runner_name") or None, "runner_group": j.get("runner_group_name") or None,
            "labels": j.get("labels") or [], "url": j.get("html_url"), "step": step(j),
        } for j in raw]

    @staticmethod
    def run_record(raw: Dict[str, Any], jobs) -> Dict[str, Any]:
        return {
            "id": raw["id"], "name": raw.get("name") or raw.get("display_title") or str(raw["id"]), "status": raw["status"],
            "conclusion": raw.get("conclusion"), "event": raw.get("event"), "attempt": raw.get("run_attempt"),
            "workflow_id": raw.get("workflow_id"), "head_branch": raw.get("head_branch"), "head_sha": raw["head_sha"],
            "url": raw.get("html_url"), "created_at": raw.get("created_at"), "started_at": raw.get("run_started_at"),
            "updated_at": raw.get("updated_at"), "pr_numbers": [p["number"] for p in raw.get("pull_requests") or []], "jobs": jobs,
        }

    def active_runs(self, slug: str):
        batches = pooled(lambda s: self.optional("active_runs", lambda: self.pages(f"repos/{slug}/actions/runs?status={s}&per_page=100", "workflow_runs"), "partial"), ACTIVE_STATES, 5)
        if all(batch is None for batch in batches):
            self.coverage["active_runs"]["state"] = "unavailable"
            return None
        unique = {r["id"]: r for batch in batches if batch is not None for r in batch}
        self.cover("jobs", "complete")
        return pooled(lambda r: self.run_record(r, self.jobs(slug, r["id"])), list(unique.values()), 4)

    def recent_runs(self, slug: str, current: set):
        raw = self.optional("recent_runs", lambda: self.api(f"repos/{slug}/actions/runs?status=completed&per_page=100")["workflow_runs"])
        if raw is None:
            return None
        # A busy repository pushes a head's own runs out of the newest 100, so each current head is asked for directly.
        by_head = pooled(lambda sha: self.optional("recent_runs", lambda: self.api(f"repos/{slug}/actions/runs?head_sha={sha}&per_page=30")["workflow_runs"], "partial") or [], sorted(current))
        extra = [r for batch in by_head for r in batch if r["status"] == "completed"]
        raw = list({r["id"]: r for r in raw + extra}.values())
        wanted = [r["id"] for r in raw if r.get("conclusion") in FAILED and r["head_sha"] in current][:20]
        jobs = dict(zip(wanted, pooled(lambda i: self.jobs(slug, i), wanted, 4)))
        return [self.run_record(r, jobs.get(r["id"])) for r in raw]

    def runners(self, slug: str):
        raw = self.optional("runners", lambda: self.pages(f"repos/{slug}/actions/runners?per_page=100", "runners"))
        return None if raw is None else [
            {"name": r["name"], "os": r.get("os"), "status": r["status"], "busy": r.get("busy"), "labels": [l["name"] for l in r.get("labels", [])]} for r in raw
        ]

    def releases(self, slug: str):
        raw = self.optional("releases", lambda: self.api(f"repos/{slug}/releases?per_page=50"))
        if raw is None:
            return None
        # GitHub lists drafts first; keep the newest published releases in front of them.
        published = sorted((r for r in raw if not r["draft"]), key=lambda r: r.get("published_at") or "", reverse=True)
        drafts = [r for r in raw if r["draft"]]
        return [
            {"tag_name": r["tag_name"], "published_at": r.get("published_at"), "draft": r["draft"], "prerelease": r["prerelease"], "url": r.get("html_url")}
            for r in published[:10] + drafts[:5]
        ]

    def deployments(self, slug: str):
        raw = self.optional("deployments", lambda: self.api(f"repos/{slug}/deployments?per_page=20"))
        if raw is None:
            return None

        def describe(pair):
            index, item = pair
            status = None
            if index < 10:
                found = self.optional("deployments", lambda: self.api(f"repos/{slug}/deployments/{item['id']}/statuses?per_page=1"), "partial")
                status = found[0] if found else None
            return {"id": item["id"], "sha": item["sha"], "ref": item["ref"], "environment": item["environment"], "created_at": item.get("created_at"),
                    "state": status["state"] if status else None, "url": (status or {}).get("environment_url") or (status or {}).get("log_url") or None}

        return pooled(describe, list(enumerate(raw)), 4)

    # -- this machine ----------------------------------------------------------------
    @staticmethod
    def containing(path: str, roots: Sequence[str]) -> Optional[str]:
        inside = [r for r in roots if path == r or path.startswith(r.rstrip("/") + "/")]
        return max(inside, key=len) if inside else None

    def processes(self, roots: Sequence[str]):
        if not shutil.which("lsof"):
            self.cover("processes", "unavailable", "lsof is not installed")
            return None
        try:
            # lsof exits 1 when any process is unreadable, so the output is used regardless.
            raw = self.run(["lsof", "-a", "-d", "cwd", "-Fpcn"], cwd=self.repo, check=False)
        except CommandError as error:
            self.fail("processes", error)
            return None
        found, pid, command = [], None, ""
        for line in raw.splitlines():
            kind, value = line[:1], line[1:]
            if kind == "p":
                pid = int(value)
            elif kind == "c":
                command = value
            elif kind == "n" and pid is not None and command in AGENT_COMMANDS:
                tree = self.containing(value, roots)
                if tree:
                    found.append({"pid": pid, "command": command, "worktree": tree})
        self.cover("processes", "complete", "matches known agent command names only")
        return found

    def coordination(self, roots: Sequence[str], now: dt.datetime):
        if not shutil.which("hcom"):
            self.cover("coordination", "not_configured", "hcom is not installed; agent records come from the analysis")
            return None
        try:
            raw = json.loads(self.run(["hcom", "list", "--json"], cwd=self.repo))
            found = []
            for agent in raw:
                tree = self.containing(str(agent.get("directory") or ""), roots)
                if not tree:
                    continue
                age = agent.get("status_age_seconds")
                at = None if age is None else (now - dt.timedelta(seconds=age)).isoformat()
                found.append({"source": "hcom", "name": str(agent["name"]), "tool": agent.get("tool"), "status": agent.get("status"), "status_at": at, "worktree": tree})
        except (CommandError, ValueError, KeyError, TypeError, AttributeError) as error:
            self.fail("coordination", error)
            return None
        self.cover("coordination", "complete", "hcom agents working inside this repository; status is self-reported")
        return found

    # -- assembly --------------------------------------------------------------------
    def collect(self) -> Dict[str, Any]:
        now = dt.datetime.now(dt.timezone.utc)
        self.git("rev-parse", "--git-dir")  # fail loudly outside a repository
        repository = self.repository()
        heads = self.remote_heads()
        default = (repository or {}).get("default_branch")
        base = (heads or {}).get(default) if default else None
        table = self.branch_table()
        upstreams = {row["name"]: row["upstream"] for row in table or []}
        trees = self.worktrees(heads, base, upstreams)
        local_tags, remote_tags = self.tags()
        roots = [t["path"] for t in trees or []]

        slug = repository["name_with_owner"] if repository else None
        remote: Dict[str, Any] = dict.fromkeys(("pull_requests", "active_runs", "recent_runs", "runners", "releases", "deployments"))
        if slug:
            remote["pull_requests"] = self.pull_requests(slug)
            current = {p["head_sha"] for p in remote["pull_requests"] or []} | ({base} if base else set())
            remote["active_runs"] = self.active_runs(slug)
            remote["recent_runs"] = self.recent_runs(slug, current)
            remote["runners"] = self.runners(slug)
            remote["releases"] = self.releases(slug)
            remote["deployments"] = self.deployments(slug)

        branches = self.branches(table, trees, heads, base)
        processes = self.processes(roots)
        coordination = self.coordination(roots, now)
        for source in SOURCES:
            self.coverage.setdefault(source, {"state": "unavailable", "detail": "not collected: repository identity is unverified"})
        snapshot = {
            "schema_version": 3, "timestamp": now.isoformat(), "hostname": socket.gethostname(), "repository": repository,
            "default_sha": base, "worktrees": trees, "branches": branches, "remote_heads": heads,
            "local_tags": local_tags, "remote_tags": remote_tags, **remote,
            "processes": processes, "coordination_agents": coordination,
            "coverage": [{"source": s, **self.coverage[s]} for s in SOURCES], "errors": self.errors,
        }
        return redact(snapshot)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", default=".", help="path inside the repository (default: current directory)")
    args = parser.parse_args()
    try:
        snapshot = Collector(str(Path(args.repo).resolve())).collect()
    except CommandError as error:
        print(f"snapshot: {args.repo} is not a readable git repository ({redact_text(str(error))})", file=sys.stderr)
        return 1
    json.dump(snapshot, sys.stdout, indent=1)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
