# 144 Claude answers to buyer questions

The raw data behind the X article "We asked Claude 144 buyer questions. It cited Reddit 0 times. #1 source: dev.to."

`answers.json` holds every answer, with the searches Claude ran, the links its search returned and the pages it cited.

- Model: Claude Opus 5.5 through `claude -p`, 6 Dec 2026, US English.
- 8 categories x 6 questions: payroll, CRM, email marketing, project management, accounting, scheduling, website builders, mattresses.
- `kind`: `best` = "best X for Y" question, `buyer` = a problem in the buyer's own words.
- `setup`: `app` = plain assistant system prompt with web tools only (2 runs each, 96 answers). `code` = the common Claude Code command with `--allowedTools "WebSearch,WebFetch"` (1 run each, 48 answers).

Fields per answer: `id`, `category`, `kind`, `setup`, `run`, `model`, `question`, `answer`, `searches`, `cited_urls`, `seen_links`, `fetched`, `tools`.

Run the same audit on your own company with the free skill in this repo (see the main README).
