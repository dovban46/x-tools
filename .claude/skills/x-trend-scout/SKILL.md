---
name: x-trend-scout
description: Find trending topics and anomaly creators (small audience, unusually high reach) for the X account's niche using tools/trends.py, then turn findings into post ideas. Use when the user asks for trends, ideas, competitors, or channels with anomalous views.
---

# X trend scout

## What the tool does
`python tools/trends.py <command>` from the project root. Output goes to `data/`.

| Command | Source | Key needed |
|---|---|---|
| `hn` | Hacker News (Algolia API): recent AI/automation stories with points and comments | no |
| `yt` | YouTube Data API: videos on given queries, flags channels where views are far above subscribers | `YOUTUBE_API_KEY` |
| `x` | Official X API v2 recent search: posts with strong likes+reposts for the author's follower count | `X_BEARER_TOKEN` (paid tier may be required) |

Anomaly score = views (or engagement) divided by audience size. A small channel with a high score means the topic or format itself works.

## Workflow
1. Run `hn` (free) to see what developers and builders discuss now.
2. Run `yt` with 3-5 niche queries to find formats that work for small creators.
3. Optionally run `x` if the user has a token.
4. Read the JSON/markdown output. Pick 5 topics that fit: practical AI for solo workers, no-code automation, prompts, tool costs.
5. For each topic propose: a post angle, a format (see x-post-writer), and what real number or screenshot the user must provide.
6. Do not copy any found post. Use the topic and the format, write something original.

## Limits
- No scraping of x.com with bots or browser automation. It violates X rules and risks the account.
- Reported numbers from the tools are public data at the time of the run. Say "reported" when citing them.
- Never print API keys.
