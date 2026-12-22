---
name: x-post-pipeline
description: Full post conveyor for @QuietSignalDail, from hot topic to a verified post with a picture or video and a final verdict. Use when the user asks for a new post on a hot topic, "зроби пост", "конвеєр", "знайди тему і напиши", or wants a post taken through checks. For rewording an existing draft use x-post-writer.
---

# X post pipeline

Input: nothing, a topic, or a link. Output: a post folder ready for manual publishing and one verdict.
Never publish, like, follow or comment on X. The user publishes by hand.
Voice and truth rules: `.claude/skills/x-post-writer/SKILL.md`. Read it first. Run commands from the project root.

Working notes go to `data/runs/<slug>/` (facts.md, visual.json, review.md). The post folder holds only пост.txt, коментар.txt and one <english-name>.png or .mp4.

Modes: **full** (default) uses subagents in steps 2 and 5. **fast** ("швидко", "дешево") does the same steps alone, without subagents.

## 1. Topic
- `python tools/topics.py --hours 48`. If the user gave a topic, skip to step 2.
- Read `data/results.csv`: which formats and topics got views before. With under 10 filled rows treat it as a hint, not a rule.
- Pick 3 candidates. For each: what changed, what a solo worker does differently today, how old it is. Prefer topics where the reader can check or save something in 5 minutes. Drop funding news, drama without a consequence, and anything marked ALREADY POSTED unless there is a new fact.
- Take the best one and continue without asking. Mention the other two at the end.

## 2. Facts
- Read the primary source itself: company page, docs, the researcher's report. Search summaries and headlines do not count as reading. Full mode: one `web-fetch` agent, asked for short supporting phrases, contradictions between sources, and what is NOT stated.
- Write facts.md: one line per fact, `fact | source URL | read / search summary only`. Then "Contradictions" and "Not known".
- A number that is only in a headline or search summary does not go in the post.
- No readable primary source: drop the topic and take the next one.

## 3. Draft
- Write 3 hooks of different kinds (number, contradiction, direct question). Keep the one that works alone in the feed.
- Default 500 to 900 characters. Longer only when every line carries a fact or a step. The first 280 characters must hold the point, the rest is behind "Show more".
- Order: hook, what happened, who is affected and who is not, what to do now, one honest limit, one question people can answer from experience.
- "I tested / I use" only for things the user confirmed in chat. Otherwise attribute: "JFrog found".
- коментар.txt: the primary source links and one extra useful detail.

## 4. Visual
Ask what the picture proves or explains. If nothing, publish without one. Write visual.json, then:
`python tools/visual.py data/runs/<slug>/visual.json "<post folder>/<name>.png"` (or `.mp4`)

| Content | Type |
|---|---|
| 3+ things compared on 2+ measures | table |
| one measure, several things | bars |
| one measure, 2-5 things, needs motion | bars3d as .mp4 |
| what to do | steps |
| old way and new way, safe and unsafe | compare |
| one striking number | stat |

- Prefer a real screenshot from the user over any of these when the post is about their own result.
- Video only when motion helps; otherwise the picture is easier to read in the feed.
- 3D here means 3D charts. Free-form 3D models need Blender, which is not installed. No reused frames from other people's videos.
- Open the finished file and look at it. For video, look at a few frames.

## 5. Check, at most 3 rounds
1. `python tools/check_post.py "<post folder>" --facts data/runs/<slug>/facts.md`. Fix every FAIL. Decide on every WARN.
2. Full mode: two `general-purpose` agents in parallel, fresh context, read-only. Give them the file paths, not your opinion of the draft.
   - **Fact checker**: gets пост.txt, коментар.txt, visual.json and facts.md. Lists every claim that is wrong, stronger than its source, missing a condition, or out of date. Reopens the primary source for the claims that matter most.
   - **Cold reader**: gets only пост.txt and the picture. Plays the reader this post is for (name them: chat user, Claude Code user, no-code builder), scrolling a feed. Says where they would stop reading, what is unclear, what sounds like AI or an advert, whether they would reply and with what, and scores hook, usefulness, clarity and trust 1-10.
3. Fix real problems. Ignore taste notes that make the post longer or softer. Repeat only if a fact changed, or the reader named something that hides the point. New reader each round, same fact checker (SendMessage).
4. Save what was found and changed to review.md.

## 6. Verdict
- **PUBLISH**: check passes, no open fact problem, the reader would open it and can say what to do next.
- **PUBLISH, NARROW**: the same, but only part of our audience can use it. Say which part.
- **NEEDS USER**: something only the user can supply or confirm. Name it.
- **DROP**: still weak after 3 rounds. Say why and offer the next topic.

Report the scores as they are. They come from another AI agent and move by a point or two between readers, so they are a hint, not a gate, and they do not predict views.

## 7. Hand over (Ukrainian, short)
Verdict, post text in a code block, one-line gist, the picture, how long the topic stays fresh, what is not confirmed, the two spare topics.
Add a row to `data/results.csv` (date, slug, format, topic, visual, status `ready`). When the user says it is published or gives view counts, update that row and HANDOFF.md.
