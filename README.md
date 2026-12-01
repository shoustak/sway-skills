# Sway agent skills

Free skills that teach Claude Code (or Cursor, Codex, any agent that reads skills) to check whether AI answers can find, read and recommend your brand. The first four need no account.

## Install

```
npx skills add shoustak/sway-skills
```

Or copy by hand:

```
git clone https://github.com/shoustak/sway-skills
cp -r sway-skills/skills/* ~/.claude/skills/
```

## Skills

| Skill | Ask your agent | Account |
|---|---|---|
| `ai-crawler-check` | "Can ChatGPT, Claude and Perplexity read my site?" Checks robots.txt, firewall blocks and noindex for each AI crawler, and gives the exact fix. | Free |
| `ai-shortlist-test` | "Does ChatGPT recommend us?" Writes 5 buyer questions, runs them 3 times in fresh chats, and tallies who AI names, who is locked in and where the open slot is. | Free |
| `ai-cited-sources` | "Which sites does AI read for our category, and are we on them?" Finds the review sites, lists and threads behind the answers, checks each for your brand, and finds the way in. | Free |
| `ai-answer-ready-page` | "Why doesn't AI quote this page?" Audits one URL in 9 checks and rewrites the opening, headings and structured data. | Free |
| `sway-ai-visibility` | "Fix things in Sway." Works your Sway list of fixes: which prompts a rival wins, the fix, and the proof it worked. | Sway |

## Run it every day

The free skills are a one-off check. Sway asks ChatGPT, Claude, Gemini, Perplexity and Google your buyers' questions every day, writes the fixes, publishes them to WordPress, Elementor or Webflow with one approval, and measures what moved. Connect it to Claude Code:

```
claude mcp add --transport http sway https://app.getsway.ai/api/mcp
```

Then type `/mcp`, pick sway and sign in. 7-day free trial, no card: https://getsway.ai/

MIT licensed.
