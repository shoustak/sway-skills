#!/usr/bin/env python3
"""Check whether AI answer engines can reach and read your site.

For each page: robots.txt verdict per AI crawler, the HTTP status each crawler's user agent gets
(against a normal browser), noindex in headers or meta tags, whether the main text is in the raw
HTML without JavaScript, JSON-LD types, canonical. For the site: robots.txt, sitemap, llms.txt.

Usage:
  python3 site_check.py example.com [/pricing /product ...] [--out sway-audit/site.json]

A firewall block seen here is a strong hint, not proof: some CDNs verify real crawlers by IP.
Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import ssl
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin, urlparse

BROWSER_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

# name in robots.txt, full user agent string, what it does, whether it affects answers
CRAWLERS: list[tuple[str, str, str, bool]] = [
    ("OAI-SearchBot", "Mozilla/5.0 (compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)", "ChatGPT search and citations", True),
    ("ChatGPT-User", "Mozilla/5.0 (compatible; ChatGPT-User/1.0; +https://openai.com/bot)", "pages ChatGPT opens for a user", True),
    ("GPTBot", "Mozilla/5.0 (compatible; GPTBot/1.2; +https://openai.com/gptbot)", "OpenAI model training", False),
    ("Claude-SearchBot", "Mozilla/5.0 (compatible; Claude-SearchBot/1.0; +https://www.anthropic.com)", "Claude search", True),
    ("Claude-User", "Mozilla/5.0 (compatible; Claude-User/1.0; +https://www.anthropic.com)", "pages Claude opens for a user", True),
    ("ClaudeBot", "Mozilla/5.0 (compatible; ClaudeBot/1.0; +claudebot@anthropic.com)", "Anthropic model training", False),
    ("PerplexityBot", "Mozilla/5.0 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)", "Perplexity answers", True),
    ("Perplexity-User", "Mozilla/5.0 (compatible; Perplexity-User/1.0; +https://perplexity.ai/perplexity-user)", "pages Perplexity opens for a user", True),
    ("Googlebot", "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)", "Google Search, AI Overviews, AI Mode", True),
    ("Google-Extended", "", "Gemini training opt-out (robots.txt only)", False),
    ("bingbot", "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)", "Bing and Copilot", True),
]
STATUS_CHECKED = ["OAI-SearchBot", "ChatGPT-User", "Claude-SearchBot", "PerplexityBot", "Googlebot", "bingbot"]


@dataclass
class Fetched:
    status: int
    headers: dict[str, str]
    body: str
    final_url: str
    error: str | None = None


def fetch(url: str, ua: str = BROWSER_UA, timeout: int = 20, limit: int = 2_000_000) -> Fetched:
    request = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "text/html,*/*;q=0.8"})
    context = ssl.create_default_context()
    try:
        with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
            raw = response.read(limit)
            charset = response.headers.get_content_charset() or "utf-8"
            return Fetched(response.status, {k.lower(): v for k, v in response.headers.items()},
                           raw.decode(charset, errors="replace"), response.geturl())
    except urllib.error.HTTPError as error:
        body = error.read(200_000).decode("utf-8", errors="replace") if error.fp else ""
        return Fetched(error.code, {k.lower(): v for k, v in (error.headers or {}).items()}, body, url)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
        return Fetched(0, {}, "", url, error=str(getattr(error, "reason", error)))


# ---------- robots.txt ----------

@dataclass
class Group:
    agents: list[str] = field(default_factory=list)
    rules: list[tuple[bool, str]] = field(default_factory=list)  # (allow, path pattern)


def parse_robots(text: str) -> tuple[list[Group], list[str]]:
    groups: list[Group] = []
    sitemaps: list[str] = []
    current: Group | None = None
    last_was_agent = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, value = (part.strip() for part in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if current is None or not last_was_agent:
                current = Group()
                groups.append(current)
            current.agents.append(value.lower())
            last_was_agent = True
            continue
        last_was_agent = False
        if key == "sitemap":
            sitemaps.append(value)
        elif key in ("allow", "disallow") and current is not None:
            if key == "disallow" and value == "":
                continue  # "Disallow:" with nothing allows everything
            current.rules.append((key == "allow", value))
    return groups, sitemaps


def _pattern_matches(pattern: str, path: str) -> bool:
    regex = "".join(".*" if ch == "*" else ("$" if ch == "$" and i == len(pattern) - 1 else re.escape(ch))
                    for i, ch in enumerate(pattern))
    return re.match(regex, path) is not None


def robots_allows(groups: list[Group], agent: str, path: str) -> tuple[bool, str]:
    """Google's rules: the most specific user-agent group wins, then the longest matching rule,
    and Allow wins a tie. Returns (allowed, which group decided)."""
    agent = agent.lower()
    named = [g for g in groups if any(a != "*" and a in agent for a in g.agents)]
    chosen = named or [g for g in groups if "*" in g.agents]
    if not chosen:
        return True, "no group"
    best: tuple[int, bool] | None = None
    for group in chosen:
        for allow, pattern in group.rules:
            if _pattern_matches(pattern, path):
                candidate = (len(pattern), allow)
                if best is None or candidate[0] > best[0] or (candidate[0] == best[0] and allow):
                    best = candidate
    label = "named group" if named else "User-agent: *"
    return (True if best is None else best[1]), label


# ---------- page parsing ----------

class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.meta_robots: list[str] = []
        self.canonical: str | None = None
        self.h1: list[str] = []
        self.jsonld: list[str] = []
        self.text_parts: list[str] = []
        self._stack: list[str] = []
        self._in_h1 = False
        self._in_jsonld = False
        self._skip = 0
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {k.lower(): (v or "") for k, v in attrs}
        if tag == "meta" and values.get("name", "").lower() in ("robots", "googlebot"):
            self.meta_robots.append(values.get("content", "").lower())
        elif tag == "link" and "canonical" in values.get("rel", "").lower().split():
            self.canonical = values.get("href")
        elif tag == "h1":
            self._in_h1 = True
            self._buf = []
        elif self._in_h1 and values.get("role") == "img" and values.get("aria-label"):
            self._buf.append(f" {values['aria-label']} ")
        elif tag == "script":
            if values.get("type", "").lower() == "application/ld+json":
                self._in_jsonld = True
                self._buf = []
            else:
                self._skip += 1
        elif tag in ("style", "noscript", "template", "svg"):
            self._skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag == "h1" and self._in_h1:
            self._in_h1 = False
            self.h1.append(" ".join("".join(self._buf).split()))
        elif tag == "script":
            if self._in_jsonld:
                self._in_jsonld = False
                self.jsonld.append("".join(self._buf))
            elif self._skip:
                self._skip -= 1
        elif tag in ("style", "noscript", "template", "svg") and self._skip:
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if self._in_jsonld or self._in_h1:
            self._buf.append(data)
        if not self._skip and not self._in_jsonld:
            self.text_parts.append(data)


def jsonld_types(blocks: list[str]) -> tuple[list[str], int]:
    types: list[str] = []
    broken = 0

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            kind = node.get("@type")
            if isinstance(kind, str):
                types.append(kind)
            elif isinstance(kind, list):
                types.extend(str(k) for k in kind)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    for block in blocks:
        try:
            walk(json.loads(block))
        except json.JSONDecodeError:
            broken += 1
    return sorted(set(types)), broken


def check_page(base: str, path: str, groups: list[Group]) -> dict[str, Any]:
    url = urljoin(base, path)
    page = fetch(url)
    parser = PageParser()
    parser.feed(page.body)
    words = len(" ".join(parser.text_parts).split())
    types, broken = jsonld_types(parser.jsonld)
    x_robots = page.headers.get("x-robots-tag", "").lower()
    noindex = any(tok in x_robots for tok in ("noindex", "none")) or any(
        "noindex" in m or m.strip() == "none" for m in parser.meta_robots)

    crawlers: list[dict[str, Any]] = []
    url_path = urlparse(page.final_url or url).path or "/"
    for name, ua, purpose, affects in CRAWLERS:
        allowed, decided_by = robots_allows(groups, name, url_path)
        status = None
        if name in STATUS_CHECKED and ua:
            status = fetch(url, ua=ua).status
        blocked_by_firewall = status is not None and page.status == 200 and status in (401, 403, 429, 503)
        crawlers.append({
            "crawler": name, "purpose": purpose, "affects_answers": affects,
            "robots_allowed": allowed, "robots_rule_from": decided_by, "http_status": status,
            "firewall_block_likely": blocked_by_firewall,
        })

    return {
        "url": url, "final_url": page.final_url, "status": page.status, "error": page.error,
        "noindex": noindex, "x_robots_tag": x_robots or None, "meta_robots": parser.meta_robots,
        "canonical": parser.canonical, "h1": parser.h1[:3], "words_without_js": words,
        "needs_js_likely": page.status == 200 and (words < 80 or not parser.h1),
        "jsonld_types": types, "jsonld_broken_blocks": broken, "crawlers": crawlers,
    }


def check_site(domain: str, paths: list[str]) -> dict[str, Any]:
    domain = re.sub(r"^https?://", "", domain.strip()).strip("/")
    base = f"https://{domain}/"
    robots = fetch(urljoin(base, "/robots.txt"))
    robots_text = robots.body if robots.status == 200 else ""
    groups, sitemaps = parse_robots(robots_text)
    llms = fetch(urljoin(base, "/llms.txt"))
    sitemap_urls = sitemaps or [urljoin(base, "/sitemap.xml")]
    sitemap = fetch(sitemap_urls[0])
    return {
        "domain": domain,
        "robots_txt": {"status": robots.status, "found": robots.status == 200, "sitemaps": sitemaps},
        "sitemap": {"url": sitemap_urls[0], "status": sitemap.status,
                    "found": sitemap.status == 200 and "<" in sitemap.body[:500]},
        "llms_txt": {"status": llms.status,
                     "found": llms.status == 200 and not llms.body.lstrip().lower().startswith(("<!doctype", "<html"))},
        "pages": [check_page(base, p, groups) for p in (paths or ["/"])],
    }


def to_markdown(result: dict[str, Any]) -> str:
    out = [f"# Site check: {result['domain']}", ""]
    out.append(f"- robots.txt: {'found' if result['robots_txt']['found'] else 'missing (status ' + str(result['robots_txt']['status']) + ')'}")
    out.append(f"- sitemap: {'found' if result['sitemap']['found'] else 'missing'} ({result['sitemap']['url']})")
    out.append(f"- llms.txt: {'found' if result['llms_txt']['found'] else 'missing'} (optional; no engine is known to need it)")
    for page in result["pages"]:
        out += ["", f"## {page['url']}", ""]
        if page["error"] or page["status"] != 200:
            out.append(f"- Could not load it: status {page['status']} {page['error'] or ''}".rstrip())
            continue
        out.append(f"- noindex: {'YES, search engines are told not to index it' if page['noindex'] else 'no'}")
        out.append(f"- main heading in raw HTML: {page['h1'][0] if page['h1'] else 'none found'}")
        out.append(f"- words readable without JavaScript: {page['words_without_js']}"
                   + (" (likely needs JavaScript; many AI crawlers will see little)" if page["needs_js_likely"] else ""))
        out.append(f"- structured data: {', '.join(page['jsonld_types']) or 'none'}"
                   + (f" ({page['jsonld_broken_blocks']} block(s) do not parse)" if page["jsonld_broken_blocks"] else ""))
        out += ["", "| Crawler | For | robots.txt | HTTP | Verdict |", "|---|---|---|---|---|"]
        for c in page["crawlers"]:
            verdict = "open"
            if not c["robots_allowed"]:
                verdict = "blocked by robots.txt" + ("" if c["affects_answers"] else " (training only, owner's choice)")
            elif c["firewall_block_likely"]:
                verdict = "firewall likely blocks it"
            status = "" if c["http_status"] is None else str(c["http_status"])
            out.append(f"| {c['crawler']} | {c['purpose']} | {'allowed' if c['robots_allowed'] else 'disallowed'} | {status} | {verdict} |")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("domain")
    parser.add_argument("paths", nargs="*", help="paths to check, default /")
    parser.add_argument("--out", help="write JSON here and Markdown next to it")
    args = parser.parse_args(argv)
    result = check_site(args.domain, args.paths)
    markdown = to_markdown(result)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            json.dump(result, handle, indent=2)
        with open(re.sub(r"\.json$", "", args.out) + ".md", "w", encoding="utf-8") as handle:
            handle.write(markdown)
    print(markdown)
    return 0


if __name__ == "__main__":
    sys.exit(main())
