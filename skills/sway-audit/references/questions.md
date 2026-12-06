# Building the question set

The question set decides what the audit measures. A set built from SEO keywords measures words that sound related; a set built from what the product does measures the market that pays.

## Start from jobs, not keywords

List the separate things people pay the product to do (`jobs` in brand.json). A CRM might be "track deals", "send follow ups", "report pipeline". A dental clinic might be "emergency appointment", "implants", "kids' checkups". Each job gets its own small group of questions.

## Two kinds for every job

| Kind | Sounds like | Example |
|---|---|---|
| `category` | The buyer already knows the category name | "best CRM for a 10 person agency" |
| `buyer` | The buyer describes the problem in their own words, no category name | "how do I stop forgetting to follow up with clients after a proposal" |

Write both. AI often connects a product to its category words but not to the problem a buyer describes, and the two kinds are answered from different sources: category questions lean more on vendor sites and lists, buyer questions lean more on forums, videos and how-to pages. The gap between the two is one of the most useful findings an audit produces.

For a `buyer` question, check it is one where a product is a reasonable answer. "How do I write a follow-up email" may be answered with a template and no product; keep it only if the user's product genuinely solves it, and mark it so the report does not call it a loss.

## Angles to mix inside each job

- best for an audience: "best X for <team size / industry / role>"
- a constraint: budget, "free", "without <pain>", country or language, integration with a tool they already use
- a use case: "X for <specific workflow>"
- comparison: "<user> vs <rival>", "alternatives to <market leader>"
- price: "how much does X cost for <size>"
- local (local businesses): "<service> near <area>", "<service> in <city> open Saturday"

## Rules

- 20 to 30 questions in total. Coverage across jobs beats 20 versions of "best X".
- Real wording: lowercase is fine, one question per line, no keyword stuffing, the market's language and spelling.
- At most 2 comparison questions naming the user, and they do not count toward the visibility score (they are branded). Mark them `"kind": "compare"`.
- A comparison of two rivals ("pipedrive vs attio") shows whether AI offers the user as a third option, but the user is not expected there. Mark it `"kind": "rivals"`; it is not counted either. At most 1.
- Mark the 10 most commercially important as `"top": true`. These get 3 runs each and go to the user for ChatGPT pasting.
- IDs `Q01`, `Q02`... are frozen after approval. New questions get new IDs at the end. Never regenerate the set between runs: it breaks the comparison with the last audit.

## Show it like this

| ID | Job | Kind | Top | Question |
|---|---|---|---|---|
| Q01 | track deals | category | yes | best crm for a small marketing agency |
| Q02 | track deals | buyer | yes | how do I keep track of which clients I sent proposals to |

Then ask: "Is this how your buyers talk? Remove, edit or add before I start collecting answers."
