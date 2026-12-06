"""Tests for the sway-audit helper scripts. Run: python3 -I skills/sway-audit/scripts/tests/test_scripts.py"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ask_claude  # noqa: E402
import score  # noqa: E402
import site_check  # noqa: E402


def event(kind: str, **fields: object) -> str:
    return json.dumps({"type": kind, **fields})


STREAM = [
    event("system", subtype="init", model="claude-test-1"),
    event("assistant", message={"content": [{"type": "thinking", "thinking": ""},
                                            {"type": "tool_use", "name": "WebSearch", "input": {"query": "best crm for startups 2026 HubSpot vs Pipedrive"}}]}),
    event("user", message={"content": [{"type": "tool_result", "content": "..."}]},
          tool_use_result={"query": "x", "results": [{"content": [{"title": "a", "url": "https://lists.example/best-crm"}, {"title": "b", "url": "https://forum.example/t/1"}]}]}),
    event("assistant", message={"content": [{"type": "tool_use", "name": "WebFetch", "input": {"url": "https://lists.example/best-crm", "prompt": "list"}}]}),
    event("assistant", message={"content": [{"type": "tool_use", "name": "WebSearch", "input": {"query": "best crm for startups 2026 HubSpot vs Pipedrive"}}]}),
    "not json at all",
    event("result", is_error=False, result="Pick **HubSpot** ([source](https://lists.example/best-crm)). Pipedrive too: https://pipedrive.example/pricing."),
]


class AskClaudeTest(unittest.TestCase):
    def test_parse_stream(self) -> None:
        record = ask_claude.parse_stream(STREAM)
        self.assertEqual(record["model"], "claude-test-1")
        self.assertEqual(record["searches"], ["best crm for startups 2026 HubSpot vs Pipedrive"])
        self.assertEqual(record["fetched"], ["https://lists.example/best-crm"])
        self.assertEqual(record["seen_links"], ["https://lists.example/best-crm", "https://forum.example/t/1"])
        self.assertEqual(record["cited_urls"], ["https://lists.example/best-crm", "https://pipedrive.example/pricing"])
        self.assertIsNone(record["error"])

    def test_error_result(self) -> None:
        record = ask_claude.parse_stream([event("result", is_error=True, result="rate limited")])
        self.assertEqual(record["error"], "rate limited")
        self.assertEqual(record["answer"], "")

    def test_command_is_isolated(self) -> None:
        cmd = ask_claude.claude_command("q")
        self.assertIn("--strict-mcp-config", cmd)
        self.assertEqual(cmd[cmd.index("--allowedTools") + 1], "WebSearch,WebFetch")
        self.assertEqual(cmd[cmd.index("--tools") + 1], "WebSearch,WebFetch")
        self.assertIn("--system-prompt", cmd)


class RobotsTest(unittest.TestCase):
    ROBOTS = """
User-agent: *
Disallow: /admin
Allow: /admin/public

User-agent: GPTBot
User-agent: CCBot
Disallow: /

User-agent: PerplexityBot
Disallow: /*.pdf$
Disallow:

Sitemap: https://site.example/sitemap.xml
"""

    def setUp(self) -> None:
        self.groups, self.sitemaps = site_check.parse_robots(self.ROBOTS)

    def test_sitemap(self) -> None:
        self.assertEqual(self.sitemaps, ["https://site.example/sitemap.xml"])

    def test_star_group(self) -> None:
        self.assertTrue(site_check.robots_allows(self.groups, "OAI-SearchBot", "/")[0])
        self.assertFalse(site_check.robots_allows(self.groups, "OAI-SearchBot", "/admin/x")[0])
        self.assertTrue(site_check.robots_allows(self.groups, "OAI-SearchBot", "/admin/public/x")[0])

    def test_named_group_with_shared_agents(self) -> None:
        self.assertFalse(site_check.robots_allows(self.groups, "GPTBot", "/")[0])
        self.assertFalse(site_check.robots_allows(self.groups, "CCBot", "/pricing")[0])

    def test_named_group_replaces_star(self) -> None:
        # PerplexityBot has its own group, so the * rules on /admin do not apply to it
        self.assertTrue(site_check.robots_allows(self.groups, "PerplexityBot", "/admin")[0])
        self.assertFalse(site_check.robots_allows(self.groups, "PerplexityBot", "/files/a.pdf")[0])
        self.assertTrue(site_check.robots_allows(self.groups, "PerplexityBot", "/files/a.pdf?x=1")[0])

    def test_no_robots(self) -> None:
        self.assertTrue(site_check.robots_allows([], "OAI-SearchBot", "/")[0])


class PageParserTest(unittest.TestCase):
    HTML = """<html><head><meta name="robots" content="noindex, follow">
<link rel="canonical" href="https://site.example/">
<script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":"Organization"},{"@type":["Product","Thing"]}]}</script>
<script type="application/ld+json">{broken</script>
<script>var hidden = "do not count me";</script><style>.x{}</style></head>
<body><h1><span role="img" aria-label="Acme"></span> Acme CRM for <b>small teams</b></h1><p>Track deals.</p></body></html>"""

    def test_parse(self) -> None:
        parser = site_check.PageParser()
        parser.feed(self.HTML)
        self.assertEqual(parser.canonical, "https://site.example/")
        self.assertEqual(parser.meta_robots, ["noindex, follow"])
        self.assertEqual(parser.h1, ["Acme Acme CRM for small teams"])
        types, broken = site_check.jsonld_types(parser.jsonld)
        self.assertEqual(types, ["Organization", "Product", "Thing"])
        self.assertEqual(broken, 1)
        text = " ".join(parser.text_parts)
        self.assertIn("Track deals.", text)
        self.assertNotIn("do not count me", text)


class ScoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.audit = Path(self.tmp.name)
        (self.audit / "brand.json").write_text(json.dumps({
            "brand": {"name": "Acme", "aliases": ["Acme CRM"], "domain": "acme.example"},
            "competitors": [{"name": "HubSpot", "domain": "hubspot.com"}, {"name": "Pipedrive", "domain": "pipedrive.com"}],
        }))
        (self.audit / "questions.json").write_text(json.dumps({"questions": [
            {"id": "Q01", "text": "best crm for a small agency", "kind": "category", "job": "track deals", "top": True},
            {"id": "Q02", "text": "how do I stop losing track of client follow ups", "kind": "buyer", "job": "track deals"},
        ]}))
        claude = self.audit / "answers" / "claude"
        claude.mkdir(parents=True)
        for run, text, cited, searches in (
            (1, "1. HubSpot\n2. Acme CRM, see https://acme.example/pricing", ["https://acme.example/pricing", "https://lists.example/a"], ["best crm small agency 2026 HubSpot vs Pipedrive"]),
            (2, "HubSpot is the pick. Pipedrive is fine. Acme exists.", ["https://lists.example/a"], []),
            (3, "Go with HubSpot or Folk.", [], []),
        ):
            (claude / f"Q01-r{run}.json").write_text(json.dumps({"answer": text, "cited_urls": cited, "searches": searches}))
        chatgpt = self.audit / "answers" / "chatgpt"
        chatgpt.mkdir()
        (chatgpt / "Q02-r1.md").write_text("Use a shared inbox. Acme can help (https://acme.example/).")
        (chatgpt / "notes.txt").write_text("ignored")
        (self.audit / "labels.json").write_text(json.dumps({
            "claude/Q01-r1": ["HubSpot", "Acme CRM"],
            "claude/Q01-r2": ["HubSpot", "Pipedrive"],
            "claude/Q01-r3": ["HubSpot", "Folk"],
        }))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_score(self) -> None:
        scored = score.score(self.audit)
        result = scored["result"]
        acme = result["overall"]["brands"]["Acme"]
        self.assertEqual(result["overall"]["answers"], 4)
        self.assertEqual(result["overall"]["labeled"], 3)
        self.assertEqual(acme["mentioned"], 3)
        self.assertEqual(acme["cited"], 2)
        self.assertEqual(acme["recommended"], 1)
        self.assertEqual(acme["avg_rank"], 2)
        self.assertEqual(result["overall"]["brands"]["HubSpot"]["recommended"], 3)
        self.assertEqual(result["untracked_recommended"], [("Folk", 1)])
        self.assertEqual(result["brands_claude_added_to_first_search"], [("HubSpot", 1), ("Pipedrive", 1)])
        self.assertEqual(list(scored["todo"]), ["chatgpt/Q02-r1"])
        self.assertEqual(result["runs_that_disagree_on_you"], "1 of 1 multi-run questions")
        lists = [s for s in result["sources"] if s["domain"] == "lists.example"][0]
        self.assertEqual((lists["answers"], lists["owner"]), (2, "third party"))
        self.assertEqual(set(result["by_kind"]), {"category", "buyer"})

    def test_branded_and_rival_questions_not_counted(self) -> None:
        questions = json.loads((self.audit / "questions.json").read_text())
        questions["questions"] += [
            {"id": "Q03", "text": "acme vs hubspot", "kind": "compare", "job": "track deals"},
            {"id": "Q04", "text": "hubspot vs pipedrive", "kind": "rivals", "job": "track deals"},
        ]
        (self.audit / "questions.json").write_text(json.dumps(questions))
        claude = self.audit / "answers" / "claude"
        (claude / "Q03-r1.json").write_text(json.dumps({"answer": "Acme wins.", "searches": ["acme vs hubspot"]}))
        (claude / "Q04-r1.json").write_text(json.dumps({"answer": "HubSpot wins.", "searches": []}))
        result = score.score(self.audit)["result"]
        self.assertEqual(result["overall"]["answers"], 4)
        self.assertEqual(result["not_counted"], 2)
        self.assertEqual(result["overall"]["brands"]["Acme"]["mentioned"], 3)
        self.assertEqual({q["id"]: q["counted"] for q in result["questions"]}["Q03"], False)
        self.assertEqual(result["searched"]["claude"], {"answers": 5, "with_search": 2})
        self.assertNotIn("chatgpt", result["searched"])
        self.assertIn("Claude searched the web in 2 of 5 answers", score.to_markdown(result))

    def test_lookalike_names_are_not_mentions(self) -> None:
        brand = json.loads((self.audit / "brand.json").read_text())
        brand["competitors"].append({"name": "Clay", "domain": "clay.com", "not": ["clay.earth", "Clay (the personal CRM"]})
        (self.audit / "brand.json").write_text(json.dumps(brand))
        (self.audit / "answers" / "claude" / "Q02-r1.json").write_text(json.dumps(
            {"answer": "Try **Clay** (the personal CRM at clay.earth). Acme also works.", "searches": []}))
        result = score.score(self.audit)["result"]
        self.assertEqual(result["overall"]["brands"]["Clay"]["mentioned"], 0)
        self.assertEqual(result["overall"]["brands"]["Acme"]["mentioned"], 4)
        (self.audit / "answers" / "claude" / "Q02-r1.json").write_text(json.dumps(
            {"answer": "For keeping in touch, go with Dex or Clay.", "searches": []}))
        self.assertEqual(score.score(self.audit)["result"]["overall"]["brands"]["Clay"]["mentioned"], 1)
        labels = json.loads((self.audit / "labels.json").read_text())
        labels["claude/Q02-r1"] = {"recommended": [], "not_mentioned": ["Clay"]}
        (self.audit / "labels.json").write_text(json.dumps(labels))
        result = score.score(self.audit)["result"]
        self.assertEqual(result["overall"]["brands"]["Clay"]["mentioned"], 0)
        self.assertEqual(result["overall"]["labeled"], 4)

    def test_compare_and_markdown(self) -> None:
        old = score.score(self.audit)["result"]
        labels = json.loads((self.audit / "labels.json").read_text())
        labels["claude/Q01-r2"] = ["Acme", "HubSpot"]
        labels["claude/Q01-r3"] = ["Acme"]
        (self.audit / "labels.json").write_text(json.dumps(labels))
        new = score.score(self.audit)["result"]
        lines = score.compare(new, old)
        self.assertIn("| Q01 | 1/3 | 3/3 | up |", lines)
        markdown = score.to_markdown(new)
        self.assertIn("**1 answers are not labeled yet**", markdown)
        self.assertIn("labeled as recommending Acme, but the answer never names it", markdown)
        self.assertIn("Brands Claude searched for", markdown)

    def test_main_writes_files(self) -> None:
        score.main(["--audit", str(self.audit)])
        self.assertTrue((self.audit / "scores.json").exists())
        self.assertTrue((self.audit / "scores.md").exists())
        self.assertTrue((self.audit / "labels_todo.json").exists())


if __name__ == "__main__":
    unittest.main(verbosity=1)
