#!/usr/bin/env python3
"""Ask Claude your buyer questions the way a buyer would, and keep what it searched.

Each run is a fresh `claude -p` session in an empty temporary folder, with a plain assistant
system prompt (not Claude Code's coding one), web search and fetch as the only tools, and no MCP
servers or project settings, so your own files and tools do not bias the answer. For every run it saves the answer, the searches Claude made before answering (query
fan-out), the pages it opened, the links its searches returned, and the URLs it cited.

Usage:
  python3 ask_claude.py --questions sway-audit/questions.json --out sway-audit/answers/claude \
      [--ids Q01,Q02] [--runs 3] [--parallel 2] [--timeout 300]

Runs that already have a saved file are skipped, so you can stop and resume.
Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

URL_RE = re.compile(r"https?://[^\s<>()\"'\]\[`]+")
TRAILING = ".,;:!?*_"


def clean_url(url: str) -> str:
    """Strip punctuation that markdown and prose leave stuck to the end of a URL."""
    return url.rstrip(TRAILING)


def unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out


def parse_stream(lines: list[str]) -> dict[str, Any]:
    """Turn `claude -p --output-format stream-json --verbose` output into one run record."""
    searches: list[str] = []
    fetched: list[str] = []
    seen_links: list[str] = []
    texts: list[str] = []
    answer: str | None = None
    model: str | None = None
    error: str | None = None

    for line in lines:
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            model = event.get("model") or model
        elif kind == "assistant":
            for block in _blocks(event):
                if block.get("type") == "text":
                    texts.append(block.get("text", ""))
                elif block.get("type") == "tool_use":
                    tool_input = block.get("input") or {}
                    if block.get("name") == "WebSearch" and tool_input.get("query"):
                        searches.append(str(tool_input["query"]))
                    elif block.get("name") == "WebFetch" and tool_input.get("url"):
                        fetched.append(str(tool_input["url"]))
        elif kind == "user":
            meta = event.get("tool_use_result")
            if isinstance(meta, dict):
                for result in meta.get("results") or []:
                    content = result.get("content") if isinstance(result, dict) else None
                    for link in content or []:
                        if isinstance(link, dict) and link.get("url"):
                            seen_links.append(str(link["url"]))
        elif kind == "result":
            if event.get("is_error"):
                error = str(event.get("result") or event.get("subtype") or "error")
            elif isinstance(event.get("result"), str):
                answer = event["result"]
            usage = event.get("modelUsage")
            if isinstance(usage, dict) and usage and not model:
                model = next(iter(usage))

    if answer is None and texts:
        answer = texts[-1]
    answer = answer or ""
    return {
        "answer": answer,
        "searches": unique(searches),
        "fetched": unique(fetched),
        "seen_links": unique(seen_links),
        "cited_urls": unique([clean_url(u) for u in URL_RE.findall(answer)]),
        "model": model,
        "error": error,
    }


def _blocks(event: dict[str, Any]) -> list[dict[str, Any]]:
    content = (event.get("message") or {}).get("content")
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


# Claude Code's own system prompt makes it a coding agent: "crm with built-in email sequences"
# gets read as "build me one". Replace it with a plain assistant prompt, and make web search and
# fetch the only tools that exist, so the run answers like Claude in the app.
ASSISTANT_PROMPT = (
    "You are Claude, an AI assistant made by Anthropic. A person is asking you a question. "
    "Answer it directly and helpfully, as you would in the Claude app. Search the web when "
    "current information would help, and cite the pages you rely on."
)


def claude_command(question: str) -> list[str]:
    return [
        "claude", "-p", question,
        "--output-format", "stream-json", "--verbose",
        "--system-prompt", ASSISTANT_PROMPT,
        "--tools", "WebSearch,WebFetch",
        "--allowedTools", "WebSearch,WebFetch",
        "--setting-sources", "project",
        "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
    ]


def ask_once(question: dict[str, Any], run: int, out_dir: Path, timeout: int) -> str:
    target = out_dir / f"{question['id']}-r{run}.json"
    if target.exists():
        return f"{target.name}: already saved, skipped"
    workdir = tempfile.mkdtemp(prefix="sway-audit-")
    try:
        proc = subprocess.run(
            claude_command(question["text"]), cwd=workdir, capture_output=True,
            text=True, timeout=timeout,
        )
        record = parse_stream(proc.stdout.splitlines())
        if proc.returncode != 0 and not record["answer"]:
            record["error"] = record["error"] or (proc.stderr.strip()[-500:] or f"exit {proc.returncode}")
    except subprocess.TimeoutExpired:
        record = {"answer": "", "searches": [], "fetched": [], "seen_links": [], "cited_urls": [],
                  "model": None, "error": f"timed out after {timeout}s"}
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    if record["error"] and not record["answer"]:
        return f"{target.name}: FAILED ({record['error']}), not saved, rerun to retry"
    record.update({
        "id": question["id"], "question": question["text"], "engine": "claude", "run": run,
        "date": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
    })
    target.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return f"{target.name}: saved ({len(record['searches'])} searches, {len(record['cited_urls'])} cited URLs)"


def load_questions(path: Path, ids: set[str] | None) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    questions = data["questions"] if isinstance(data, dict) else data
    picked = [q for q in questions if not ids or q["id"] in ids]
    missing = (ids or set()) - {q["id"] for q in picked}
    if missing:
        raise SystemExit(f"Unknown question IDs: {', '.join(sorted(missing))}")
    return picked


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--questions", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--ids", help="comma-separated question IDs; default all")
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--parallel", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args(argv)

    if shutil.which("claude") is None:
        print("The `claude` command is not on PATH. Install Claude Code, or collect Claude answers by hand.", file=sys.stderr)
        return 2
    ids = {i.strip() for i in args.ids.split(",")} if args.ids else None
    questions = load_questions(args.questions, ids)
    args.out.mkdir(parents=True, exist_ok=True)
    jobs = [(q, run) for q in questions for run in range(1, args.runs + 1)]
    print(f"Asking Claude {len(jobs)} times ({len(questions)} questions x {args.runs} runs)...", flush=True)
    failed = 0
    with ThreadPoolExecutor(max_workers=max(1, args.parallel)) as pool:
        for line in pool.map(lambda job: ask_once(job[0], job[1], args.out, args.timeout), jobs):
            failed += "FAILED" in line
            print(line, flush=True)
    print(f"Done: {len(jobs) - failed} saved or skipped, {failed} failed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
