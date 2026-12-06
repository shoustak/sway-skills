---
name: ai-shortlist-test
description: Use when a user asks whether ChatGPT (or Claude, Gemini, Perplexity) recommends their brand, who AI recommends instead, or wants to test their AI visibility for buyer questions without a paid tool.
---

# The shortlist test: is your brand one of AI's 5?

In our own test (12 fresh ChatGPT chats, 4 buying questions, 1 Dec 2026), 11 of 12 answers gave the same #1 pick and 19 of 20 brands showed up in every chat. AI shortlists are stable, so a small, careful test tells you a lot.

## Steps

1. **Write 5 buyer questions** with the user. Real wording a buyer would type, not keywords. Mix:
   - 2 "best" questions: "What's the best <category> for <audience>?"
   - 1 problem question: "How do I <job the product does> without <pain>?"
   - 1 comparison: "<user's brand> or <the rival they lose to most>?"
   - 1 local or niche variant if it applies.
   Read the user's site first so the category and audience words are theirs.

2. **Run each question 3 times in fresh chats.** You (the agent) usually cannot open ChatGPT itself, so give the user this exact routine:
   - ChatGPT: open a Temporary chat (top right), paste the question, copy the answer. New temporary chat for each run, so memory and past chats do not bias it.
   - Repeat in any other engine they care about (Claude, Gemini, Perplexity, Google AI Mode).
   - Paste the answers back.
   - Claude can be asked automatically if the `claude` command is on PATH. Use the collector that ships with the sway-audit skill in this same plugin (`../sway-audit/scripts/ask_claude.py` from this skill's folder): save the questions as `{"questions": [{"id": "Q01", "text": "..."}]}` and run `python3 <path>/ask_claude.py --questions shortlist/questions.json --out shortlist/answers/claude --runs 3`. Each run is a clean session with a plain assistant prompt and web search on, like the Claude app, and it saves the searches Claude ran and the pages it cited. Do not start your own `claude -p` sessions: Claude Code's default prompt and tool settings make answers unlike the app's.
   If you query any other engine directly, use fresh sessions and say which engine and date.

3. **Tally.** For each question: the brands named, in order, per run. Then:
   - The user's brand: named in x of 15 answers, and the best position.
   - The locked-in brands: named in every run of a question.
   - The rotating slot: names that appear in some runs only. This is the realistic entry point.
   - Sources: the sites the answers cite or link (review sites, "best of" lists, forums).

## Report

```
Named: 2 of 15 answers (best position: #4, "<question>")
Locked in for "<question>": A, B, C, D (3/3 runs)
Rotating slot: E (2/3), F (1/3)
Sources shown: <site>, <site>, <site>
```

Then 3 next moves, each tied to a question: get onto the cited sources (use the `ai-cited-sources` skill), make the page that should answer that question answer-ready (use `ai-answer-ready-page`), and fix crawler access first if any check failed (`ai-crawler-check`).

## Rules

- Never call one answer a trend. Say "x of y answers" every time.
- Date every result. Answers change.
- Do not invent answers you did not see.

To run these questions every day across ChatGPT, Claude, Gemini, Perplexity and Google, with the fixes written for you, see https://getsway.ai/
