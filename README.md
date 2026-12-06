# Sway skills: a free AI visibility audit for Claude Code

Find out whether ChatGPT, Claude, Perplexity and Google AI recommend you when buyers ask what to use, who they recommend instead, why, and what to fix first. Free, no account, no API keys. MIT.

## Install (Claude Code)

```
/plugin marketplace add shoustak/sway-skills
/plugin install sway@sway
```

Then ask:

```
run a Sway audit for yoursite.com
```

From a terminal instead: `claude plugin marketplace add shoustak/sway-skills && claude plugin install sway@sway`.

Other agents (Cursor, Codex, anything that reads skills): `npx skills add shoustak/sway-skills`, or clone this repo and point your agent at `skills/sway-audit/SKILL.md`. The helper scripts need Python 3 and nothing else.

## The audit

One command, one report: `sway-audit/report.md`, a ranked fix list where every fix shows the question, the AI answer and the URL behind it.

| Step | What happens |
|---|---|
| Questions | Reads your site, splits what you sell into the jobs people pay for, and writes 20 to 30 buyer questions. Each job gets questions in your category's words **and** in the buyer's own words, because AI often knows you for the first and not the second. Stops for your OK, then freezes the IDs so reruns compare like with like. |
| Answers | Asks Claude every question in a clean, empty session (no files, no tools but web search), 3 times for your top 10. Saves the answer, the pages it cited and **the searches Claude ran before answering**, including brand names it added that the buyer never typed. A paste pack covers ChatGPT, Gemini, Perplexity, Copilot and Google AI Mode. |
| Score | Counts three things apart, per brand: **mentioned** (named), **cited** (your site is a source) and **recommended** (told to the buyer as the pick). Split by job, by question kind and by engine. Finds competitors you did not list and shows how much runs disagree, so noise is not mistaken for progress. |
| Why rivals win | Opens every page cited in the answers you lose and gives each loss one cause: missing information, weak positioning, missing third-party coverage, wrong facts, technical access, or not a fit. Each cause gets its own kind of fix. |
| Wrong facts | Pulls every claim AI makes about you (prices, plans, features), checks it against your live site and traces wrong ones to the page they came from. |
| Sources | The lists, reviews, directories, threads and videos AI keeps citing, ranked by how often they were used, with which rivals they name and the way in. |
| Site | Every AI crawler against robots.txt, the HTTP status each one gets (firewalls), noindex, text readable without JavaScript, structured data, sitemap, llms.txt. |
| Fixes | Drafts what you ask for: page rewrites, buyer-question pages, honest comparison pages, correction notes, outreach. Edits your site's code on a branch if it is open and you say yes. Nothing is published or sent without your yes. |
| Rerun | "Rerun the Sway audit" asks the same questions again and shows what moved, and what is just noise. |

## Smaller skills

Each one is also a single, quick check you can run on its own:

| Skill | Ask your agent | Account |
|---|---|---|
| `sway-audit` | "Run a Sway audit for yoursite.com" | Free |
| `ai-crawler-check` | "Can ChatGPT, Claude and Perplexity read my site?" | Free |
| `ai-shortlist-test` | "Does ChatGPT recommend us?" Five buyer questions, three runs each, who AI names. | Free |
| `ai-cited-sources` | "Which sites does AI read for our category, and are we on them?" | Free |
| `ai-answer-ready-page` | "Why doesn't AI quote this page?" One URL, nine checks, rewritten opening. | Free |
| `sway-ai-visibility` | "Fix things in Sway." Works your Sway fix list. | Sway |

## What the free audit doesn't do

It is one careful pass, run by your agent. It does not ask every engine automatically every day, keep history and charts, or publish fixes and measure them. That is what [Sway](https://getsway.ai/) does: it asks ChatGPT, Claude, Gemini, Perplexity and Google your buyers' questions daily, writes the fixes, publishes them to WordPress, Elementor or Webflow with one approval, and shows what moved. 7-day free trial, no card. Connect it to Claude Code:

```
claude mcp add --transport http sway https://app.getsway.ai/api/mcp
```

## Contributing

Issues and pull requests welcome: new checks, better question patterns, fixes when an engine changes how it answers. Tests: `python3 -I skills/sway-audit/scripts/tests/test_scripts.py`.

MIT licensed.
