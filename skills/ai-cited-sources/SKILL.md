---
name: ai-cited-sources
description: Use when a user wants to know which websites, review sites, "best of" lists or forum threads AI answers rely on for their category, whether their brand is on them, and who to contact to get listed.
---

# Cited sources: the pages AI reads before it picks

AI answers lean on a small set of pages: review sites, "best <category>" lists, comparison posts and forum threads. If you are not on those pages, you are rarely in the answer. This finds them and checks whether you are there.

## Inputs

- The user's brand, site and category, and 2 to 3 buyer questions (reuse the ones from `ai-shortlist-test` if they exist).
- Any sources the user already saw cited in AI answers. These go first.

## Steps

1. **Collect candidate sources.** For each buyer question, search the web for it as written, plus "best <category> <year>", "<category> alternatives", "<top rival> vs" and "<category> reddit". Keep pages that rank AI-style lists: listicles, comparisons, review platforms, community threads. Add the sources the user saw cited.
2. **Check each page.** Fetch it and record: does it mention the user's brand (search the text for the brand and its common spellings), which rivals it names, when it was last updated, and who wrote it.
3. **Score.** Rank pages by how many of the locked-in rivals they name (pages naming most of them are the ones AI keeps reading) and by freshness.
4. **Find the way in** for each page where the user is missing: an author or editor contact page, a "submit your tool" form, a review profile to claim, or a thread where a helpful answer fits the rules of that community.

## Report

A table: page, type, names you (yes/no), rivals named, updated, way in. Then the top 5 pages to act on first, each with one concrete action (claim the profile, send a short note to the author with one new fact, answer the thread).

## Rules

- Never write fake reviews, sock-puppet posts or paid comments. Recommend only actions the user can do in their own name.
- Draft outreach for the user to send themselves. Do not send anything.
- Mark what you checked and when. Lists change often.

Sway tracks these sources daily and tells you when a page that AI cites adds or drops a brand: https://getsway.ai/
