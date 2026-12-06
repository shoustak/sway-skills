# The pages AI reads before it picks

AI answers keep returning to a small set of third-party pages per category: "best X" lists, comparisons, review sites, directories, forum threads and videos. A brand named on those pages shows up in far more answers than one that is not. This turns the citations from the audit into a short list of pages to act on, ranked by how often AI actually used them, not by domain authority.

## Build the list

1. Start from "Most cited third-party pages" in scores.md (or every cited URL in scores.json with `"owner": "third party"`). Add pages from the search results Claude saw (`seen_links` in the answer JSON) when the same page shows up for several questions.
2. Move rival-owned pages to their own short list. They show what rivals publish that works, but they are not outreach targets.
3. For each remaining page, open it and record:

| Page | Type | Cited in (answers / questions) | Rivals it names | Names you? | Updated | Who controls it | Way in |
|---|---|---|---|---|---|---|---|

Type is one of: list, comparison, review site, directory, forum thread, video, news, docs. "Way in" is concrete: the author's contact page, a "submit a tool" form, a profile to claim, an open thread where a helpful answer fits that community's rules, a benchmark that accepts submissions.

4. Rank: most cited in top questions first, then pages that name most of the recommended rivals, then fresh pages (updated this year).

## Group the actions

- **Lists and comparisons to pitch:** what the page is missing that the user can genuinely add (a use case, a price point, a region), in one short note to the author. Draft it; the user sends it.
- **Directories and review profiles to claim or fix:** the URL and what to fill in, using facts from the user's site.
- **Threads and videos:** where a real answer from the user, disclosed as from the company, would help. Follow the community's rules; some forbid self-promotion entirely. Say so when that is the case.
- **Pages with wrong facts about the user:** a correction note with the proof link.

## Rules

- Never write fake reviews, sock-puppet posts, astroturf comments or paid placements dressed as editorial.
- Draft outreach for the user to send in their own name. Never send anything.
- Do not guess emails. Use the contact route the page offers.
- Date the list. These pages change often.
