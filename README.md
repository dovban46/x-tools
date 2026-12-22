# X project

Tools and Claude Code skills for researching, writing and checking X posts. Posting itself is always done by hand.
Account notes, drafts and collected data stay local (see .gitignore).

## Quick start
```
pip install requests
copy .env.example .env      # add keys if you have them
python tools/trends.py hn --days 7 --top 25
python tools/trends.py yt --q "claude workflow" --q "n8n automation" --days 60 --max-subs 50000
python tools/trends.py x  --q "AI automation freelancer"      # needs X_BEARER_TOKEN
```
Results land in `data/` (md + json).

## Skills (use inside Claude Code in this folder)
- x-post-pipeline: topic, facts, draft, picture or video, checks, verdict. Needs Google Chrome, ffmpeg, `pip install requests pillow playwright`.
- x-post-writer: drafts posts and short threads.
- x-reply-drafter: drafts replies for you to post by hand.
- x-trend-scout: runs the tools and turns output into post ideas.
