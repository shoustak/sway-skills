---
name: ai-crawler-check
description: Use when a user asks whether ChatGPT, Claude, Perplexity, Gemini or Google's AI can read their website, why AI answers never cite their pages, or wants to check robots.txt, firewall or noindex rules for AI crawlers.
---

# AI crawler check: can AI answers read your site?

If an AI search crawler is blocked, nothing else you do for AI visibility counts. This check takes two minutes and needs no account.

## Inputs

- The site's domain (ask if not given).
- Optional: 2 to 3 important pages (pricing, a top product or service page, a top blog post). Default to the home page.

## Steps

1. **robots.txt.** Fetch `https://<domain>/robots.txt` (follow redirects). For each user agent below, decide whether the important pages are allowed, using the most specific matching group, and falling back to `User-agent: *`.

   | Company | User agent | What it is for |
   |---|---|---|
   | OpenAI | `OAI-SearchBot` | ChatGPT search results and citations. The one that matters most. |
   | OpenAI | `ChatGPT-User` | Pages a ChatGPT user asks it to open. |
   | OpenAI | `GPTBot` | Model training. Blocking it does not remove you from ChatGPT search. |
   | Anthropic | `Claude-SearchBot`, `Claude-User` | Claude's search and user-requested fetches. |
   | Anthropic | `ClaudeBot` | Model training. |
   | Perplexity | `PerplexityBot`, `Perplexity-User` | Perplexity answers and citations. |
   | Google | `Googlebot` | Google Search and AI Overviews / AI Mode (they use the normal index). |
   | Google | `Google-Extended` | Gemini training and grounding opt-out. Does not affect AI Overviews. |
   | Microsoft | `bingbot` | Bing and Copilot. Many AI answers lean on Bing's index too. |

2. **Firewall / CDN.** Robots.txt can say yes while a firewall says no (Cloudflare's "Block AI bots" switch is the usual cause). For each page and each of `OAI-SearchBot`, `ChatGPT-User`, `Claude-SearchBot`, `PerplexityBot`, `bingbot`, request it with that user agent and record the HTTP status:

   ```
   curl -s -o /dev/null -w "%{http_code}" -A "Mozilla/5.0 (compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)" https://<domain>/
   ```

   A 403, 429 or a challenge page for a bot, when a normal browser user agent gets 200, means the firewall blocks it. Note: some CDNs verify bots by IP, so a block here is a strong hint, not proof. Say so.

3. **noindex.** For each page, check the `X-Robots-Tag` header and `<meta name="robots">` for `noindex` or `none`.

4. **Text without JavaScript.** Fetch the raw HTML (no browser) and check that the page's main heading and first paragraph are in it. Many AI crawlers do not run JavaScript; a page that only renders in the browser is empty to them.

## Report

A short table: crawler, robots.txt, HTTP status, verdict (open / blocked / check). Then the fixes, in order of impact:

- Exact robots.txt lines to add or remove, for example:
  ```
  User-agent: OAI-SearchBot
  Allow: /
  ```
- Where to turn off a firewall bot block (name the setting if the CDN is identifiable from headers such as `server: cloudflare` or `cf-ray`).
- Pages that need server-side rendering.

## Rules

- Never recommend blocking or allowing training bots (`GPTBot`, `ClaudeBot`, `Google-Extended`) as an AI visibility fix: it is the owner's choice and does not change search answers. Explain the difference and let them decide.
- Report what you measured. Do not guess a status you did not fetch.

To run this check on a schedule with alerts when something gets blocked, see https://getsway.ai/
