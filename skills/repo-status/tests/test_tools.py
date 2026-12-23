"""Consumer-visible behaviour of validate.py, render.py, scaffold.py and snapshot.py."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import render  # noqa: E402
import scaffold  # noqa: E402
import snapshot as collector  # noqa: E402
from redact import redact_text  # noqa: E402
from validate import validate  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"


def load(scenario, name="analysis"):
    return json.loads((FIXTURES / scenario / f"{name}.json").read_text(encoding="utf-8"))


def pair(scenario):
    return load(scenario, "snapshot"), load(scenario)


def embedded(html):
    start = html.index(">", html.index('id="report-data"')) + 1
    return json.loads(html[start:html.index("</script>", start)])


class Fixtures(unittest.TestCase):
    def test_every_current_fixture_is_valid(self):
        for scenario in ("healthy", "blocked", "busy", "partial", "hostile"):
            with self.subTest(scenario):
                self.assertEqual(validate(*pair(scenario)), [])


class Guardrails(unittest.TestCase):
    def errors(self, scenario, change):
        snap, analysis = pair(scenario)
        change(snap, analysis)
        return "\n".join(validate(snap, analysis))

    def assessment(self, analysis, number):
        return next(p for p in analysis["pull_requests"] if p["number"] == number)

    def test_ready_is_rejected_when_evidence_disagrees(self):
        cases = {
            "draft": lambda p: p.update(draft=True),
            "not mergeable": lambda p: p.update(mergeable=False),
            "unreadable rules": lambda p: p.update(required_checks=None),
            "missing required check": lambda p: p.update(required_checks=["ci / verify", "security"]),
            "failing optional check": lambda p: p["checks"].append({"name": "lint", "status": "completed", "conclusion": "failure", "url": None, "started_at": None, "completed_at": None, "required": False}),
            "open thread": lambda p: p.update(unresolved_threads=1),
            "review pending": lambda p: p.update(review_decision="REVIEW_REQUIRED"),
        }
        for label, mutate in cases.items():
            with self.subTest(label):
                found = self.errors("healthy", lambda s, a: mutate(s["pull_requests"][0]))
                self.assertIn("pull_requests[#41].readiness: cannot be ready", found)

    def test_ready_is_rejected_while_a_dependency_is_open(self):
        found = self.errors("healthy", lambda s, a: self.assessment(a, 41).update(depends_on=[42]))
        self.assertIn("depends on open pull requests [42]", found)

    def test_every_open_pull_request_needs_an_assessment(self):
        self.assertIn("open #42 has no assessment", self.errors("healthy", lambda s, a: a["pull_requests"].pop()))

    def test_unsaved_worktree_cannot_be_safe_to_remove(self):
        def mark(s, a):
            a["worktrees"].append({"path": "/work/orphan-x", "disposition": "safe_to_remove", "reason": "old", "confidence": "inferred", "evidence": []})
            s["worktrees"].append(dict(s["worktrees"][0], path="/work/orphan-x", vs_remote={"ahead": 1, "behind": 0}, dirty=False))
        self.assertIn("may hold unpushed commits", self.errors("healthy", mark))

    def test_wait_items_must_not_carry_prompts(self):
        def add(s, a):
            wait = next(i for i in a["attention"] if i["id"] == "ci")
            wait["prompt"] = next(i for i in a["attention"] if i["id"] == "rounding")["prompt"]
        self.assertIn("nothing should be sent", self.errors("busy", add))

    def test_steering_needs_a_prompt(self):
        found = self.errors("busy", lambda s, a: next(i for i in a["attention"] if i["id"] == "rounding").pop("prompt"))
        self.assertIn("attention[rounding].prompt: required", found)

    def test_misspelt_fields_are_reported(self):
        found = self.errors("healthy", lambda s, a: self.assessment(a, 41).update(redyness="ready"))
        self.assertIn("redyness: unknown field", found)

    def test_published_requires_a_published_release(self):
        def claim_published(s, a):
            next(p for p in a["release"]["progression"] if p["stage"] == "published").update(state="done")
        self.assertIn("no published release for v2.4.0", self.errors("busy", claim_published))

    def test_mismatched_tag_cannot_be_ok(self):
        found = self.errors("blocked", lambda s, a: a["release"]["tag_checks"][0].update(state="ok"))
        self.assertIn("release.tag_checks[v2.4.0]: cannot be ok", found)

    def test_coverage_gaps_must_be_acknowledged(self):
        self.assertIn("limitations: state what the coverage gaps mean", self.errors("partial", lambda s, a: a.update(limitations=[])))


class Rendering(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.template = Path(self.dir.name) / "index.html"
        self.template.write_text('<script id="report-data" type="application/json">__REPO_STATUS_DATA__</script>')

    def test_hostile_metadata_stays_inside_the_data_element(self):
        snap, analysis = pair("hostile")
        # Assembled here so no credential-shaped literal is committed.
        token, login = "ghp_" + "a1b2" * 8, "https://user:" + "hunter22" + "@example.com/x"
        snap["worktrees"][0]["last_commit_subject"] = f"leaked {token}"
        analysis["attention"][0]["evidence"].append(login)
        payload = render.build_payload(snap, analysis)
        html = render.embed(payload, self.template)
        self.assertEqual(html.count("<"), 2)  # only the template's own tags
        self.assertEqual(embedded(html), payload)
        self.assertNotIn(token, html)
        self.assertNotIn("hunter22", html)

    def test_markdown_neutralises_markup(self):
        text = render.markdown(render.build_payload(*pair("hostile")))
        outside_fences = re.sub(r"(?ms)^(`{3,}).*?^\1$", "", text)
        self.assertNotRegex(outside_fences, r"(?<!\\)<script")

    def test_missing_or_broken_template_fails_loudly(self):
        payload = render.build_payload(*pair("healthy"))
        with self.assertRaisesRegex(render.RenderError, "missing.*--markdown-only"):
            render.embed(payload, Path(self.dir.name) / "nope.html")
        self.template.write_text("<html></html>")
        with self.assertRaisesRegex(render.RenderError, "broken"):
            render.embed(payload, self.template)

    def test_invalid_input_is_refused(self):
        snap, analysis = pair("healthy")
        analysis["pull_requests"] = []
        with self.assertRaisesRegex(render.RenderError, "has no assessment"):
            render.build_payload(snap, analysis)

    def test_version_2_inputs_render_as_legacy_without_invented_fields(self):
        payload = render.build_payload(*pair("legacy-v2"))
        self.assertTrue(payload["legacy_analysis"])
        self.assertEqual(payload["analysis"]["attention"], [])
        tree = payload["snapshot"]["worktrees"][0]
        self.assertEqual(tree["vs_remote"], {"ahead": 3, "behind": 0})
        self.assertIsNone(payload["snapshot"]["pull_requests"][0]["required_checks"])
        self.assertEqual(payload["analysis"]["findings"][0]["text"], "One pull request is open.")

    def test_changes_since_previous_snapshot(self):
        payload = render.build_payload(*pair("busy"), previous=load("busy", "previous"))
        found = {(c["kind"], c["key"], c["change"], c["field"]) for c in payload["changes"]}
        self.assertIn(("pr", "209", "added", None), found)
        self.assertIn(("pr", "198", "removed", None), found)
        self.assertIn(("pr", "203", "changed", "Failing checks"), found)
        self.assertIn(("default_branch", "default", "changed", "Commit"), found)

    def test_uncollected_data_is_not_reported_as_removed(self):
        previous, _ = pair("healthy")
        current, analysis = pair("partial")
        payload = render.build_payload(current, analysis, previous)
        self.assertNotIn("run", {c["kind"] for c in payload["changes"]})

    def test_previous_from_another_repository_is_refused(self):
        other = load("busy", "previous")
        other["repository"]["name_with_owner"] = "acme/other"
        with self.assertRaisesRegex(render.RenderError, "acme/other"):
            render.build_payload(*pair("busy"), previous=other)


class Scaffold(unittest.TestCase):
    def test_skeleton_needs_only_judgement_to_become_valid(self):
        snap, _ = pair("busy")
        draft = scaffold.scaffold(snap)
        self.assertEqual(validate(snap, draft), ["summary.headline: still the scaffold placeholder; write one sentence on the state of the effort"])
        self.assertEqual({p["readiness"] for p in draft["pull_requests"]}, {"unknown"})
        self.assertEqual(next(p for p in draft["pull_requests"] if p["number"] == 203)["required_ci"], "failing")


class Collection(unittest.TestCase):
    def test_parsing_git_output(self):
        trees = collector.parse_worktrees("worktree /r\0HEAD a\0branch refs/heads/main\0\0worktree /s/checkout\0HEAD b\0detached\0\0")
        self.assertEqual([t["path"] for t in trees], ["/r", "/s/checkout"])
        self.assertIn("detached", trees[1])
        self.assertEqual(collector.parse_status("R  new\0old\0 M a\0?? b\0"), {"staged": 1, "unstaged": 1, "untracked": 1})
        self.assertEqual(collector.worktree_name("/s/slot-1/checkout", []), "slot-1/checkout")

    def test_failed_queries_are_unavailable_not_empty(self):
        def run(args, cwd=None, check=True):
            if args[0] == "gh" and args[1] == "repo":
                return json.dumps({"nameWithOwner": "acme/x", "url": "https://github.com/acme/x", "defaultBranchRef": {"name": "main"}})
            if args[:2] == ["git", "remote"]:
                return "git@github.com:acme/x.git\n"
            if args[0] == "gh":
                raise collector.CommandError("exit 1: HTTP 502")
            if args[:2] == ["git", "rev-parse"]:
                return ".git"
            return ""
        result = collector.Collector("/nowhere", run).collect()
        states = {c["source"]: c["state"] for c in result["coverage"]}
        self.assertIsNone(result["pull_requests"])
        self.assertIsNone(result["active_runs"])
        self.assertEqual(states["pull_requests"], "unavailable")
        self.assertEqual(states["active_runs"], "unavailable")
        self.assertEqual(validate(result, scaffold.scaffold(result))[1:], [])

    def test_published_releases_are_not_crowded_out_by_drafts(self):
        entries = [{"tag_name": f"d{i}", "draft": True, "prerelease": False} for i in range(20)]
        entries += [{"tag_name": "v1", "draft": False, "prerelease": False, "published_at": "2026-01-01"}, {"tag_name": "v2", "draft": False, "prerelease": False, "published_at": "2026-02-01"}]
        found = collector.Collector("/nowhere", lambda *a, **k: json.dumps(entries)).releases("acme/x")
        self.assertEqual([r["tag_name"] for r in found[:2]], ["v2", "v1"])

    def test_redaction(self):
        for prefix, secret in (("ghp_", "a1b2" * 8), ("https://u:", "pw123456" + "@host/x"), ("token=", "abcdefgh" * 2)):
            self.assertNotIn(secret.split("@")[0], redact_text(f"error near {prefix}{secret} end"))


if __name__ == "__main__":
    unittest.main()
