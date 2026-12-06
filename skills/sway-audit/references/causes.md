# Why a rival won: one cause, one fix

For each lost question (the user is not recommended), give exactly one cause. The same lost answer can look alike on a dashboard and need completely different work, so do not give every loss the same "write more content" fix.

## Investigate first

For each lost answer:

1. Quote the sentence or list item that makes the pick, and the reason it gives.
2. List the recommended brands in order, and whether the user was mentioned, cited or absent.
3. Open every cited URL. Record who owns it (the user, a rival, a publisher, a community, a directory or review site) and what it contributed (the list the answer copied, a price, a feature claim, a review quote).
4. Read the searches Claude ran (`searches` in the answer JSON). Note brand names Claude added that the buyer never typed, and follow-up searches (pricing, "vs", "reviews"). Pages behind those follow-ups count too.
5. Check the user's site for a page that covers the same subject. Give its URL or "none".

## The six causes

| Cause | Looks like | Fix |
|---|---|---|
| **Missing information** | The answer needs a fact, workflow or use case that is not on the user's site, or only in a PDF, an image or behind JavaScript. | Add it to the page that should answer the question (or one new page if none fits): the question as a heading, the answer in the first two sentences, specifics (prices, limits, steps, screenshots of the real product). |
| **Weak positioning** | The user is mentioned but a rival is picked, and the stated reason is something the user also has or could claim with proof. | Rewrite the page's opening and comparison so the deciding point is stated plainly with proof. An honest comparison or alternatives page when buyers ask "X vs Y". |
| **Missing third-party coverage** | The cited pages are lists, reviews, forums or videos that name rivals and not the user. | Get onto those exact pages: see sources.md. More pages on the user's own site will not fix this. |
| **Wrong facts** | The answer states something false about the user (old price, missing feature, wrong location), often as the reason to pick someone else. | Find the source of the claim. If it is the user's own old page, update or redirect it. If external, send a short correction with proof to the page owner. Then make the true fact easy to find on the main page. |
| **Technical access** | AI cannot read the page that should answer: blocked crawler, firewall, noindex, JavaScript-only text, wrong canonical, page missing from the sitemap. | The exact site fix from site_check. Do this before anything else; nothing else counts until it is done. |
| **Not a fit** | The question is outside what the user sells, or the buyer needs something the product does not do. | No fix. Mark it and remove it from the lost count in the report. |

## Evidence rule

Every proposed fix must cite: the question ID, the answer key (`claude/Q04-r2`) or pasted answer, and the URL or quote behind the cause. A fix that cannot point at evidence does not go in the report. If several losses share one cause and one page (for example, the same list cited in 5 answers), merge them into one fix and list all the question IDs.

After the first pass, go back over findings that produced no fix and ask whether one was missed: a cited page nobody owns, a rival named in the searches, a fact that is half right.

## Wrong facts check

From every answer (not only lost ones), list each claim about the user's product with the answer key. Compare each to the live site:

| Claim | Answers | True? | Live page | Likely source |
|---|---|---|---|---|
| "free plan limited to 3 users" | claude/Q02-r1, chatgpt/Q05-r1 | No, 10 users since 2025 | /pricing | /blog/2023-free-plan (still live) |

## losses.md format

```
## Q04: best crm for a small marketing agency (top)
Picked: HubSpot, Pipedrive (claude 3 of 3). Acme: mentioned 1 of 3, never recommended.
Why it picked HubSpot: "free CRM with marketing tools built in" (claude/Q04-r1)
Cited: https://example-list.com/best-crm (publisher, list of 8, no Acme, cited in 3 of 3)
Searches: "best crm small agency 2026 HubSpot vs Pipedrive" (HubSpot and Pipedrive added by Claude)
Acme page for this: none
Cause: missing third-party coverage
Fix: get onto example-list.com/best-crm (author contact on page); also Q07, Q11 cite it.
```

List pages that would not load under "Could not check" at the end. Never describe a page you did not open.
