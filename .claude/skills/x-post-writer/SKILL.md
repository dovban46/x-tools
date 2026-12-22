---
name: x-post-writer
description: Draft English posts, short threads and screenshot captions for the @QuietSignalDail X account (practical AI workflows and no-code automation for solo workers). Use when the user asks for a post, thread, hook, content plan or a rewrite of a draft.
---

# X post writer

Audience: freelancers, solo founders, small-business owners who want to save time with AI. Not developers-only, not AI news.

## Voice
- Plain English, short sentences, concrete nouns. One idea per post.
- Practical and a bit dry. No hype words (game-changer, insane, 10x, secret). No "unlock", "dive in", "leverage".
- No em dashes or en dashes. Use periods, commas, colons.
- 0 hashtags by default, max 1. No emoji spam (0-1 emoji).
- No links in the main post. Put a link, if any, in a reply.

## Truth rules (non-negotiable)
- Only write results the user actually got. If the user has not tested it, write it as "worth testing" or ask for the numbers.
- Never invent screenshots, income, followers, time saved. Ask the user for real numbers: tokens, minutes, dollars.
- Facts from other people or from closed communities: rewrite generically, no names, no quotes. Mark uncertain facts as "reported".
- AI-generated images are illustrations. Do not present them as real screenshots.

## Formats (pick one per post)
1. **Before / after**: "Task. Old way: X minutes. New way: Y minutes. How."
2. **Tiny workflow**: 3-5 numbered steps, each a verb, one tool per step.
3. **Cost reality check**: what a setup actually costs per month, with the real numbers.
4. **Mistake I made**: what went wrong, what fixed it, what to do instead.
5. **Prompt of the day**: the exact prompt in a code-like block plus one line on when it works.
6. **Hot take with proof**: one claim, one reason, one example, ends with a question.
7. **Short thread (3-6 posts)**: hook, 3-4 steps with proof, one-line summary. No 20-post threads.

## Hook rules (first line, under 12 words)
Use one: a number ("I cut one weekly report from 90 to 8 minutes."), a result, a contradiction ("Most prompts fail for one boring reason."), or a specific question. The first line must work alone.

## Structure
Hook. Blank line. 2-4 short lines of value. Blank line. One light closing line (question or "save this"). Max ~240 characters for single posts unless it is a deliberate longer post.

## Process
1. Ask for the topic, or pull one from `data/` trend output or the user's own work.
2. Write 3 variants with different hooks.
3. Mark which claims need the user's real numbers.
4. Save it. Posts: one folder per post, post/DD.MM.YYYY/slug/ (date folder = day the post is published or planned; unfinished ideas: post/чернетки/slug/). The folder holds ONLY пост.txt, <english-name>.png (if any) and коментар.txt (if any). No notes, metadata or duplicate formats. Never move a post folder after publishing. Profile images live in profile/.
5. Suggest an image idea when it helps (screenshot of a real result preferred; otherwise a clean illustration for Flow).

## Posting cadence
Warm-up ended 2026-12-11. Start with 1-2 posts a day, then 2-4. Reply to the user's own post comments for the first hour (user does it, Claude can draft).

## Never
Spam links, engagement bait ("like if"), copy other posts, promise income, give financial advice.

## Before writing a post
- Collect fresh material: `python tools/tg_public.py --days 3`, `python tools/trends.py hn`, YouTube search, official AI blogs.
- Offer 3 topics with a concrete fact each; verify the chosen fact at its primary source.
- A post must carry a concrete number, step or news item. No empty opinion posts.
- Add a picture only if it proves or explains something. No decorative images.

