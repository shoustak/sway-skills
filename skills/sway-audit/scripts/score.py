#!/usr/bin/env python3
"""Score AI answers: who is mentioned, who is cited, who is recommended, per brand.

Reads:
  sway-audit/brand.json      your brand and competitors, with aliases and domains
  sway-audit/questions.json  the frozen question set (id, text, job, kind, top)
  sway-audit/answers/<engine>/<ID>-r<run>.json   saved by ask_claude.py
  sway-audit/answers/<engine>/<ID>-r<run>.md     pasted by hand (first line may be a URL list or not)
  sway-audit/labels.json     which brands each answer actually recommends, in order (you or your agent fill it)

Writes sway-audit/scores.json and sway-audit/scores.md. If an answer has no label yet it is listed
in sway-audit/labels_todo.json with the brands it mentions, so the agent can label it and rerun.

Compare two audits (same questions):
  python3 score.py --audit sway-audit --compare old/scores.json

Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

URL_RE = re.compile(r"https?://[^\s<>()\"'\]\[`]+")
FILE_RE = re.compile(r"^(?P<id>[A-Za-z0-9_]+)-r(?P<run>\d+)\.(?P<ext>json|md)$")


# ---------- loading ----------

def load_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        if default is not None:
            return default
        raise SystemExit(f"Missing {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def domain_of(url: str) -> str:
    host = urlparse(url).netloc.lower().split("@")[-1].split(":")[0]
    return host[4:] if host.startswith("www.") else host


def load_answers(audit: Path) -> list[dict[str, Any]]:
    answers: list[dict[str, Any]] = []
    root = audit / "answers"
    if not root.exists():
        return answers
    for engine_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        for path in sorted(engine_dir.iterdir()):
            match = FILE_RE.match(path.name)
            if not match:
                continue
            if match["ext"] == "json":
                record = json.loads(path.read_text(encoding="utf-8"))
                text = record.get("answer", "")
                cited = record.get("cited_urls") or URL_RE.findall(text)
                searches = record.get("searches", [])
                collected = True
            else:
                text = path.read_text(encoding="utf-8")
                cited = [u.rstrip(".,;:!?*_") for u in URL_RE.findall(text)]
                searches = []
                collected = False
            if not text.strip():
                continue
            answers.append({
                "key": f"{engine_dir.name}/{match['id']}-r{match['run']}",
                "engine": engine_dir.name, "id": match["id"], "run": int(match["run"]),
                "text": text, "cited": cited, "searches": searches,
                "collected": collected,
            })
    return answers


# ---------- matching ----------

def brand_patterns(entry: dict[str, Any]) -> list[re.Pattern[str]]:
    names = [entry["name"], *entry.get("aliases", [])]
    return [re.compile(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])", re.IGNORECASE) for n in names if n]


def without_lookalikes(text: str, entry: dict[str, Any]) -> str:
    """Blank out phrases that look like the brand but are something else (brand.json "not"),
    e.g. Clay the enrichment tool vs "clay.earth", the personal CRM. Keeps positions stable."""
    text = re.sub(r"\*\*|__", "", text)  # "**Clay** (the personal CRM" should match "Clay (the personal CRM"
    for phrase in entry.get("not", []):
        text = re.sub(re.escape(phrase), lambda m: " " * len(m.group()), text, flags=re.IGNORECASE)
    return text


def first_position(text: str, patterns: list[re.Pattern[str]]) -> int | None:
    hits = [m.start() for p in patterns for m in [p.search(text)] if m]
    return min(hits) if hits else None


def cites(entry: dict[str, Any], cited: list[str]) -> bool:
    domains = {d.lower().removeprefix("www.") for d in entry.get("domains", [])}
    if entry.get("domain"):
        domains.add(entry["domain"].lower().removeprefix("www."))
    return any(domain_of(u) == d or domain_of(u).endswith("." + d) for u in cited for d in domains)


def norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


# ---------- scoring ----------

NOT_COUNTED = {"compare", "rivals"}

def score(audit: Path) -> dict[str, Any]:
    brand = load_json(audit / "brand.json")
    questions_raw = load_json(audit / "questions.json")
    questions = {q["id"]: q for q in (questions_raw["questions"] if isinstance(questions_raw, dict) else questions_raw)}
    # A label is either the list of recommended brands in order, or
    # {"recommended": [...], "not_mentioned": [...]} when a tracked name in the answer means something else.
    raw_labels: dict[str, Any] = load_json(audit / "labels.json", {})
    labels = {k: (v.get("recommended", []) if isinstance(v, dict) else v) for k, v in raw_labels.items()}
    not_mentioned = {k: set(v.get("not_mentioned", [])) for k, v in raw_labels.items() if isinstance(v, dict)}
    answers = [a for a in load_answers(audit) if a["id"] in questions]

    tracked = [{**brand["brand"], "you": True}] + [{**c, "you": False} for c in brand.get("competitors", [])]
    patterns = {t["name"]: brand_patterns(t) for t in tracked}
    alias_to_name = {norm(n): t["name"] for t in tracked for n in [t["name"], *t.get("aliases", [])]}
    own_domains = {brand["brand"].get("domain", "").lower().removeprefix("www.")} - {""}
    competitor_domains = {c.get("domain", "").lower().removeprefix("www.") for c in brand.get("competitors", [])} - {""}

    todo: dict[str, dict[str, Any]] = {}
    rows: list[dict[str, Any]] = []
    untracked = Counter()
    warnings: list[str] = []
    source_counter: dict[str, dict[str, Any]] = {}

    for answer in answers:
        q = questions[answer["id"]]
        mentioned = {}
        for t in tracked:
            if t["name"] in not_mentioned.get(answer["key"], set()):
                continue
            pos = first_position(without_lookalikes(answer["text"], t), patterns[t["name"]])
            if pos is not None:
                mentioned[t["name"]] = pos
        order = sorted(mentioned, key=mentioned.get)
        label = labels.get(answer["key"])
        if label is None:
            todo[answer["key"]] = {"question": q["text"], "mentions": order}
        recommended = [alias_to_name.get(norm(n), n) for n in (label or [])]
        for name in recommended:
            if name in patterns and name not in mentioned:
                warnings.append(f"{answer['key']}: labeled as recommending {name}, but the answer never names it")
        for name in recommended:
            if name not in patterns:
                untracked[name] += 1
        for url in answer["cited"]:
            d = domain_of(url)
            entry = source_counter.setdefault(url, {"url": url, "domain": d, "answers": set(), "questions": set(),
                                                    "owner": "you" if d in own_domains else "competitor" if d in competitor_domains else "third party"})
            entry["answers"].add(answer["key"])
            entry["questions"].add(answer["id"])
        rows.append({
            "key": answer["key"], "engine": answer["engine"], "id": answer["id"], "run": answer["run"],
            "kind": q.get("kind", "other"), "job": q.get("job", "general"), "top": bool(q.get("top")),
            "labeled": label is not None,
            "brands": {t["name"]: {
                "mentioned": t["name"] in mentioned,
                "cited": cites(t, answer["cited"]),
                "recommended": t["name"] in recommended,
                "rank": recommended.index(t["name"]) + 1 if t["name"] in recommended else None,
            } for t in tracked},
            "searches": answer["searches"],
            "collected": answer.get("collected", False),
            "brands_added_in_search": sorted({t["name"] for t in tracked for s in answer["searches"][:1]
                                              if first_position(s, patterns[t["name"]]) is not None
                                              and first_position(q["text"], patterns[t["name"]]) is None}),
        })

    you = brand["brand"]["name"]
    # Branded questions ("folk vs attio") and rival-vs-rival questions ("pipedrive vs attio") are
    # still shown per question, but they never count toward your visibility score.
    counted = [r for r in rows if r["kind"] not in NOT_COUNTED]

    def summarize(subset: list[dict[str, Any]]) -> dict[str, Any]:
        labeled = [r for r in subset if r["labeled"]]
        out: dict[str, Any] = {"answers": len(subset), "labeled": len(labeled), "brands": {}}
        for t in tracked:
            name = t["name"]
            ranks = [r["brands"][name]["rank"] for r in labeled if r["brands"][name]["rank"]]
            out["brands"][name] = {
                "mentioned": sum(r["brands"][name]["mentioned"] for r in subset),
                "cited": sum(r["brands"][name]["cited"] for r in subset),
                "recommended": sum(r["brands"][name]["recommended"] for r in labeled),
                "avg_rank": round(statistics.mean(ranks), 1) if ranks else None,
            }
        return out

    def by(field: str, pool: list[dict[str, Any]]) -> dict[str, Any]:
        return {k: summarize([r for r in pool if r[field] == k]) for k in sorted({r[field] for r in pool})}

    per_question = []
    for qid, q in questions.items():
        q_rows = [r for r in rows if r["id"] == qid]
        if not q_rows:
            continue
        labeled = [r for r in q_rows if r["labeled"]]
        winners = Counter(name for r in labeled for name, b in r["brands"].items() if b["recommended"])
        per_question.append({
            "id": qid, "text": q["text"], "kind": q.get("kind"), "job": q.get("job"), "top": bool(q.get("top")),
            "counted": q.get("kind") not in NOT_COUNTED, "answers": len(q_rows), "labeled": len(labeled),
            "you_mentioned": sum(r["brands"][you]["mentioned"] for r in q_rows),
            "you_cited": sum(r["brands"][you]["cited"] for r in q_rows),
            "you_recommended": sum(r["brands"][you]["recommended"] for r in labeled),
            "winners": winners.most_common(5),
            "untracked_recommended": sorted({n for r in labeled for n in labels.get(r["key"], [])
                                             if alias_to_name.get(norm(n)) is None}),
        })

    # run-to-run spread for your brand on questions with several runs on one engine
    spreads = []
    groups: dict[tuple[str, str], list[int]] = defaultdict(list)
    for r in rows:
        if r["labeled"]:
            groups[(r["engine"], r["id"])].append(int(r["brands"][you]["recommended"]))
    for values in groups.values():
        if len(values) > 1:
            spreads.append(max(values) - min(values))

    sources = sorted(({**s, "answers": len(s["answers"]), "questions": sorted(s["questions"])} for s in source_counter.values()),
                     key=lambda s: (-s["answers"], s["url"]))

    injected = Counter(name for r in rows for name in r["brands_added_in_search"])

    result = {
        "brand": you, "tracked": [t["name"] for t in tracked],
        "overall": summarize(counted), "not_counted": len(rows) - len(counted),
        "by_engine": by("engine", counted), "by_kind": by("kind", rows), "by_job": by("job", counted),
        "searched": {engine: {"answers": len(group), "with_search": sum(1 for r in group if r["searches"])}
                     for engine, group in ((e, [r for r in rows if r["engine"] == e and r["collected"]])
                                           for e in sorted({r["engine"] for r in rows})) if group},
        "questions": per_question, "sources": sources,
        "untracked_recommended": untracked.most_common(),
        "brands_claude_added_to_first_search": injected.most_common(),
        "runs_that_disagree_on_you": f"{sum(1 for s in spreads if s)} of {len(spreads)} multi-run questions",
        "unlabeled": len(todo),
        "label_warnings": warnings,
    }
    return {"result": result, "todo": todo}


# ---------- compare ----------

def compare(new: dict[str, Any], old: dict[str, Any]) -> list[str]:
    you = new["brand"]
    lines = ["## Change since last audit", "", "| Question | Recommended before | Now | Read |", "|---|---|---|---|"]
    old_q = {q["id"]: q for q in old.get("questions", [])}
    for q in new["questions"]:
        before = old_q.get(q["id"])
        if not before:
            continue
        b = f"{before['you_recommended']}/{before['labeled']}"
        n = f"{q['you_recommended']}/{q['labeled']}"
        delta = q["you_recommended"] / max(q["labeled"], 1) - before["you_recommended"] / max(before["labeled"], 1)
        # one answer either way on a 3-run question is inside normal run-to-run noise
        read = "same" if delta == 0 else ("likely noise" if abs(delta) * max(q["labeled"], 1) <= 1 else ("up" if delta > 0 else "down"))
        lines.append(f"| {q['id']} | {b} | {n} | {read} |")
    lines += ["", f"Overall {you} recommended: {old['overall']['brands'][you]['recommended']} of {old['overall']['labeled']} before, "
              f"{new['overall']['brands'][you]['recommended']} of {new['overall']['labeled']} now."]
    return lines


# ---------- markdown ----------

def pct(n: int, d: int) -> str:
    return f"{n}/{d} ({round(100 * n / d)}%)" if d else "0/0"


def brand_table(summary: dict[str, Any]) -> list[str]:
    lines = ["| Brand | Mentioned | Cited (own site) | Recommended | Avg rank when recommended |", "|---|---|---|---|---|"]
    ordered = sorted(summary["brands"].items(), key=lambda kv: -kv[1]["recommended"])
    for name, b in ordered:
        lines.append(f"| {name} | {pct(b['mentioned'], summary['answers'])} | {pct(b['cited'], summary['answers'])} | "
                     f"{pct(b['recommended'], summary['labeled'])} | {b['avg_rank'] or '-'} |")
    return lines


def to_markdown(result: dict[str, Any]) -> str:
    you = result["brand"]
    o = result["overall"]
    out = [f"# AI answer scores: {you}", "",
           f"{o['answers']} answers counted, {o['labeled']} labeled for recommendations"
           + (f" ({result['not_counted']} more answers to branded or rival-vs-rival questions are shown per question but not counted)" if result.get("not_counted") else "")
           + ". "
           "Mentioned = the name appears. Cited = the answer links the brand's own site. Recommended = the answer tells the buyer to pick it.", ""]
    if result["unlabeled"]:
        out += [f"**{result['unlabeled']} answers are not labeled yet** (see labels_todo.json). Recommended counts cover labeled answers only.", ""]
    if result["label_warnings"]:
        out += ["**Check these labels:**", "", *[f"- {w}" for w in result["label_warnings"]], ""]
    for engine, n in result.get("searched", {}).items():
        out += [f"{engine.capitalize()} searched the web in {n['with_search']} of {n['answers']} answers"
                + (". Few searches means few citations, so the source analysis has little to go on." if n["with_search"] * 2 < n["answers"] else ".")]
    if result.get("searched"):
        out.append("")
    out += ["## All answers (counted questions)", "", *brand_table(o), ""]
    for title, key in (("By question kind", "by_kind"), ("By job", "by_job"), ("By engine", "by_engine")):
        if len(result[key]) > 1:
            out += [f"## {title}", ""]
            for name, summary in result[key].items():
                b = summary["brands"][you]
                out.append(f"- **{name}** ({summary['answers']} answers): {you} mentioned {pct(b['mentioned'], summary['answers'])}, "
                           f"recommended {pct(b['recommended'], summary['labeled'])}")
            out.append("")
    out += ["## Per question", "", "| ID | Kind | Question | You: mentioned / cited / recommended | Who wins |", "|---|---|---|---|---|"]
    for q in result["questions"]:
        winners = ", ".join(f"{n} {c}" for n, c in q["winners"]) or "-"
        out.append(f"| {q['id']}{' *' if q['top'] else ''}{'' if q.get('counted', True) else ' (not counted)'} | {q['kind']} | {q['text']} | "
                   f"{q['you_mentioned']} / {q['you_cited']} / {q['you_recommended']} of {q['answers']} | {winners} |")
    out += ["", "\\* top question, asked 3 times.", ""]
    if result["untracked_recommended"]:
        out += ["## Recommended but not on your competitor list", ""]
        out += [f"- {name}: {count} answers" for name, count in result["untracked_recommended"]]
        out.append("")
    if result["brands_claude_added_to_first_search"]:
        out += ["## Brands Claude searched for before answering (not in the question)", ""]
        out += [f"- {name}: {count} runs" for name, count in result["brands_claude_added_to_first_search"]]
        out.append("")
    third = [s for s in result["sources"] if s["owner"] == "third party"][:25]
    if third:
        out += ["## Most cited third-party pages", "", "| Page | Answers | Questions |", "|---|---|---|"]
        out += [f"| {s['url']} | {s['answers']} | {', '.join(s['questions'])} |" for s in third]
        out.append("")
    out += [f"Runs that disagree about {you} being recommended: {result['runs_that_disagree_on_you']}. "
            "Treat any change smaller than that as noise.", ""]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--audit", type=Path, default=Path("sway-audit"))
    parser.add_argument("--compare", type=Path, help="an older scores.json for the same questions")
    args = parser.parse_args(argv)
    scored = score(args.audit)
    result = scored["result"]
    (args.audit / "scores.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    todo_path = args.audit / "labels_todo.json"
    if scored["todo"]:
        todo_path.write_text(json.dumps(scored["todo"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    elif todo_path.exists():
        todo_path.unlink()
    markdown = to_markdown(result)
    if args.compare:
        markdown += "\n" + "\n".join(compare(result, load_json(args.compare))) + "\n"
    (args.audit / "scores.md").write_text(markdown, encoding="utf-8")
    print(markdown)
    return 0


if __name__ == "__main__":
    sys.exit(main())
