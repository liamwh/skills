#!/usr/bin/env python3
"""Render report.html (self-contained dashboard) and report.md from a snapshot and an analysis."""
from __future__ import annotations

import argparse
import itertools
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import normalise  # noqa: E402
from redact import redact  # noqa: E402
from validate import validate  # noqa: E402

GENERATOR_VERSION = "4.0.0"
TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "index.html"
MARKER = "__REPO_STATUS_DATA__"
REBUILD = "rebuild it with `cd frontend && bun install && bun run build`, or reinstall the skill"


class RenderError(Exception):
    pass


def overlaps(snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Pairs of open pull requests that change the same files."""
    pulls = [p for p in snapshot.get("pull_requests") or [] if p["changed_files"]]
    found = []
    for a, b in itertools.combinations(sorted(pulls, key=lambda p: p["number"]), 2):
        shared = sorted(set(a["changed_files"]) & set(b["changed_files"]))
        if shared:
            found.append({"prs": [a["number"], b["number"]], "files": shared})
    return sorted(found, key=lambda o: -len(o["files"]))


def _short(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, bool):
        return "yes" if value else "no"
    text = str(value)
    return text[:8] if re.fullmatch(r"[0-9a-f]{40}", text) else text


def changes(old: Dict[str, Any], new: Dict[str, Any]) -> List[Dict[str, Any]]:
    """What moved between two snapshots. Collections missing on either side are skipped, not reported as removals."""
    before_repo, after_repo = ((s["repository"] or {}).get("name_with_owner") for s in (old, new))
    if before_repo != after_repo:
        raise RenderError(f"--previous is a snapshot of {before_repo}, not {after_repo}")
    found: List[Dict[str, Any]] = []

    def add(kind, key, label, change, field=None, before=None, after=None):
        found.append({"kind": kind, "key": str(key), "label": label, "change": change, "field": field, "before": _short(before), "after": _short(after)})

    if old["default_sha"] and new["default_sha"] and old["default_sha"] != new["default_sha"]:
        add("default_branch", "default", "Default branch moved", "changed", "Commit", old["default_sha"], new["default_sha"])

    def compare(kind, collection, key, label, fields):
        if old[collection] is None or new[collection] is None:
            return
        a, b = ({item[key]: item for item in s[collection]} for s in (old, new))
        for k in b.keys() - a.keys():
            add(kind, k, label(b[k]), "added")
        for k in a.keys() - b.keys():
            add(kind, k, label(a[k]), "removed")
        for k in a.keys() & b.keys():
            for name, read in fields:
                was, now = read(a[k]), read(b[k])
                if was is not None and now is not None and was != now:
                    add(kind, k, label(b[k]), "changed", name, was, now)

    def failing(pr):
        return None if pr["checks"] is None else sum(c["conclusion"] in ("failure", "timed_out", "error") for c in pr["checks"])

    compare("pr", "pull_requests", "number", lambda p: f"#{p['number']} {p['title']}", [
        ("Head commit", lambda p: p["head_sha"]), ("Draft", lambda p: p["draft"]), ("Merge state", lambda p: p["mergeable_state"]),
        ("Review decision", lambda p: p["review_decision"]), ("Failing checks", failing),
    ])
    compare("worktree", "worktrees", "path", lambda t: t["name"], [
        ("Uncommitted changes", lambda t: t["dirty"]), ("Head commit", lambda t: t["head"]), ("Branch", lambda t: t["branch"]),
    ])
    compare("run", "active_runs", "id", lambda r: f"{r['name']} on {r['head_branch']}", [("Status", lambda r: r["status"])])
    compare("release", "releases", "tag_name", lambda r: r["tag_name"], [("Draft", lambda r: r["draft"])])
    compare("branch", "branches", "name", lambda b: b["name"], [])
    finished = {str(r["id"]): r["conclusion"] for r in new["recent_runs"] or []}
    for item in found:
        if item["kind"] == "run" and item["change"] == "removed" and finished.get(item["key"]):
            item["label"] += f" (finished: {finished[item['key']]})"
    return sorted(found, key=lambda c: (c["kind"], c["key"]))


def upgrade(snapshot: Dict[str, Any]) -> Dict[str, Any]:
    version = snapshot.get("schema_version")
    if version == 2:
        return normalise.snapshot_v2(snapshot)
    if version != 3:
        raise RenderError(f"unsupported snapshot schema_version {version!r}; this renderer reads 2 and 3")
    return snapshot


def build_payload(snapshot: Dict[str, Any], analysis: Dict[str, Any], previous: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    snapshot = upgrade(snapshot)
    version = analysis.get("schema_version")
    legacy = version == 2
    if legacy:
        analysis = normalise.analysis_v2(analysis)
    elif version != 3:
        raise RenderError(f"unsupported analysis schema_version {version!r}; this renderer reads 2 and 3")
    errors = validate(snapshot, analysis, legacy=legacy)
    if errors:
        raise RenderError("the inputs do not pass validation:\n  " + "\n  ".join(errors[:40]))
    previous = upgrade(previous) if previous else None
    # Fill optional collections so the dashboard never has to guess at absent keys.
    complete = {
        "agents": [], "attention": [], "pull_requests": [], "worktrees": [], "findings": [], "limitations": [],
        **analysis,
        "ci": {"bottlenecks": [], "redundant_runs": [], "failures": [], **analysis.get("ci", {})},
        "integration": {"existing_plan": None, "dependencies": [], "waves": [], "semantic_conflicts": [], **analysis.get("integration", {})},
    }
    return redact({
        "generator_version": GENERATOR_VERSION, "snapshot": snapshot, "analysis": complete, "legacy_analysis": legacy,
        "previous": {"timestamp": previous["timestamp"]} if previous else None,
        "changes": changes(previous, snapshot) if previous else None, "overlaps": overlaps(snapshot),
    })


def embed(payload: Dict[str, Any], template: Path = TEMPLATE) -> str:
    if not template.is_file():
        raise RenderError(f"dashboard template {template} is missing; {REBUILD}. Use --markdown-only for report.md alone.")
    source = template.read_text(encoding="utf-8")
    if source.count(MARKER) != 1:
        raise RenderError(f"dashboard template {template} is broken (data marker found {source.count(MARKER)} times); {REBUILD}")
    # ensure_ascii covers U+2028 and U+2029; escaping <, > and & keeps data from closing the script element.
    data = json.dumps(payload, ensure_ascii=True, separators=(",", ":"))
    data = data.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return source.replace(MARKER, data)


def md(value: Any) -> str:
    """Untrusted text as inert, single-line Markdown."""
    text = " ".join(str(value).split())
    return re.sub(r"([\\`*_\[\]<>|#])", r"\\\1", text)


def fenced(text: str) -> str:
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}text\n{text}\n{fence}"


def markdown(payload: Dict[str, Any]) -> str:
    s, a = payload["snapshot"], payload["analysis"]
    repo = (s["repository"] or {}).get("name_with_owner", "Unverified repository")
    out = [f"# {md(repo)} status", f"Snapshot taken {md(s['timestamp'])}. It does not update.", "", f"**{md(a['summary']['headline'])}**"]
    gaps = [c for c in s["coverage"] if c["state"] in ("partial", "unavailable")]
    if gaps:
        out += ["", "Collected partially: " + ", ".join(md(c["source"]) for c in gaps) + "."]
    attention = sorted(a["attention"], key=lambda i: i["priority"])
    chosen = next((i for i in attention if i["id"] == a["summary"].get("next_action_id")), None)
    if chosen:
        out += ["", "## Do next", f"{chosen['priority']} {md(chosen['title'])}: {md(chosen['action'])}", md(chosen["reason"])]
        prompt = chosen.get("prompt")
        if prompt:
            steps = "\n".join(f"- {v}" for v in prompt["validation"])
            out.append(fenced(f"Task: {prompt['task']}\nObserved issue: {prompt['observed_issue']}\nProposed approach: {prompt['proposed_solution']}\nRequired validation:\n{steps}\nExpected outcome: {prompt['expected_outcome']}"))
    if attention:
        out += ["", "## Attention", "| Priority | Item | Action |", "| --- | --- | --- |"]
        out += [f"| {i['priority']} | {md(i['title'])} | {md(i['action'])} |" for i in attention]
    by_number = {p["number"]: p for p in a["pull_requests"]}
    out += ["", "## Pull requests"]
    if s["pull_requests"] is None:
        out.append("Could not be collected.")
    else:
        out += ["| PR | Title | Readiness | Next action |", "| --- | --- | --- | --- |"]
        for p in s["pull_requests"]:
            note = by_number.get(p["number"], {})
            out.append(f"| #{p['number']} | {md(p['title'])} | {md(note.get('readiness', 'unknown'))} | {md(note.get('next_action', 'Assess'))} |")
    release = a.get("release")
    if release:
        out += ["", "## Release gates"] + [f"- {md(g['state'])}: {md(g['label'])}" for g in release.get("gates", [])]
    out += ["", "## Limitations"] + [f"- {md(x)}" for x in a["limitations"] or ["None recorded."]]
    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--analysis", required=True)
    parser.add_argument("--previous", help="an earlier snapshot of the same repository")
    parser.add_argument("--out", required=True, help="output directory, outside the repository")
    parser.add_argument("--markdown-only", action="store_true", help="write report.md without the HTML dashboard")
    args = parser.parse_args()

    def load(path: str) -> Dict[str, Any]:
        return json.loads(Path(path).read_text(encoding="utf-8"))

    try:
        payload = build_payload(load(args.snapshot), load(args.analysis), load(args.previous) if args.previous else None)
        html = None if args.markdown_only else embed(payload)
    except (OSError, ValueError, RenderError) as error:
        print(f"render: {error}", file=sys.stderr)
        return 1
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.md").write_text(markdown(payload), encoding="utf-8")
    written = [out / "report.md"]
    if html is not None:
        (out / "report.html").write_text(html, encoding="utf-8")
        written.insert(0, out / "report.html")
    for path in written:
        print(path.resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
