---
name: ai-answer-ready-page
description: Use when a user asks why AI answers do not quote or cite a page on their site, how to make a page easier for ChatGPT, Claude, Perplexity or Google AI Overviews to use, or wants a GEO / AEO audit of one URL.
---

# Answer-ready page: make one page easy for AI to quote

AI answers quote pages that answer the question fast, in plain text, with specific facts. This audits one page against that and rewrites what fails.

## Inputs

- The URL, and the one buyer question this page should win (ask; a page cannot win everything).

## Checks

Fetch the raw HTML (no browser), then the rendered page if you can. Score each item pass / fail with the evidence:

1. **Answer first.** The question is answered in the first two sentences under the main heading, in words a buyer uses. No intro paragraph before it.
2. **In the HTML.** The main text is present without JavaScript.
3. **Question headings.** Sections use the buyer's questions as H2/H3 ("How much does it cost?", "Is it good for small teams?").
4. **Specifics.** Prices, numbers, limits, dates and named use cases, not adjectives. Count them.
5. **Comparison.** For a "best" or "vs" question: a plain table against the alternatives buyers consider, fair to them.
6. **Proof.** Named customers, reviews or data with a source.
7. **Freshness.** A visible "Updated" date and `dateModified` in structured data, within the last 6 months.
8. **Structured data.** JSON-LD for what the page is (`Organization`, `Product` or `SoftwareApplication`, `Service`, `FAQPage` only for real FAQs, `Article` with author). Validate the JSON parses.
9. **Who wrote it.** An author or company name with a reason to trust them.

## Output

- The score (x of 9) and the failed checks with evidence.
- A rewritten opening: the main heading and the first two sentences, ready to paste.
- 3 to 5 question headings to add, with a one-line answer under each, using only facts found on the site. If a fact is missing, ask for it; do not invent numbers, prices or customers.
- The JSON-LD block to add, filled with facts from the page.

## Rules

- Never invent facts about the business.
- Keep the brand's voice. Change structure and specificity, not personality.

Sway writes these changes, publishes them to WordPress, Elementor or Webflow with one approval, and measures whether AI answers changed: https://getsway.ai/
