"""Trend and anomaly finder for the X account project.

Commands (run from project root):
  python tools/trends.py hn  [--days 7] [--top 25]
  python tools/trends.py yt  --q "claude workflow" --q "n8n automation" [--days 60] [--max-subs 50000] [--top 25]
  python tools/trends.py x   --q "AI automation freelancer" [--top 25]

Only official APIs are used. No scraping of x.com.
Keys are read from environment or ./.env (YOUTUBE_API_KEY, X_BEARER_TOKEN).
"""
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

HN_QUERIES = [
    "AI agent", "Claude", "LLM workflow", "automation", "n8n", "prompt",
    "no-code", "AI productivity", "Claude Code", "MCP",
]


RELEVANT = re.compile(
    r"\b(ai|llm|claude|gpt|chatgpt|openai|anthropic|gemini|agent|agents|prompt|automation|n8n|mcp|no-code|copilot|cursor|workflow)\b",
    re.I,
)


def load_env():
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def stamp():
    return datetime.now().strftime("%Y%m%d-%H%M")


def save(name, rows, md_lines):
    jpath = DATA / f"{name}-{stamp()}.json"
    mpath = DATA / f"{name}-{stamp()}.md"
    jpath.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    mpath.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"Saved: {mpath}")
    print(f"Saved: {jpath}")


def cmd_hn(args):
    since = int((datetime.now(timezone.utc) - timedelta(days=args.days)).timestamp())
    seen = {}
    for q in HN_QUERIES:
        r = requests.get(
            "https://hn.algolia.com/api/v1/search",
            params={
                "query": q,
                "tags": "story",
                "numericFilters": f"created_at_i>{since},points>20",
                "hitsPerPage": 30,
            },
            timeout=30,
        )
        r.raise_for_status()
        for h in r.json().get("hits", []):
            oid = h["objectID"]
            if oid in seen or not RELEVANT.search(h.get("title") or ""):
                continue
            seen[oid] = {
                "title": h.get("title"),
                "points": h.get("points", 0),
                "comments": h.get("num_comments", 0),
                "url": h.get("url") or f"https://news.ycombinator.com/item?id={oid}",
                "discussion": f"https://news.ycombinator.com/item?id={oid}",
                "created": h.get("created_at"),
                "matched_query": q,
            }
        time.sleep(0.3)
    rows = sorted(seen.values(), key=lambda x: x["points"] + 2 * x["comments"], reverse=True)[: args.top]
    md = [f"# Hacker News: AI/automation stories, last {args.days} days", ""]
    for i, r in enumerate(rows, 1):
        md.append(f"{i}. **{r['title']}** ({r['points']} pts, {r['comments']} comments)")
        md.append(f"   - {r['url']}")
        md.append(f"   - discussion: {r['discussion']}")
    save("hn", rows, md)
    for r in rows[:10]:
        print(f"{r['points']:>4} pts  {r['title']}")


def cmd_yt(args):
    key = os.environ.get("YOUTUBE_API_KEY")
    if not key:
        sys.exit("YOUTUBE_API_KEY is missing. Copy it into .env (see .env.example).")
    after = (datetime.now(timezone.utc) - timedelta(days=args.days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    video_ids = []
    for q in args.q:
        r = requests.get(
            "https://www.googleapis.com/youtube/v3/search",
            params={
                "part": "snippet", "q": q, "type": "video", "order": "viewCount",
                "publishedAfter": after, "maxResults": 50, "relevanceLanguage": "en", "key": key,
            },
            timeout=30,
        )
        if r.status_code != 200:
            sys.exit(f"YouTube search error {r.status_code}: {r.text[:300]}")
        video_ids += [i["id"]["videoId"] for i in r.json().get("items", [])]
    video_ids = list(dict.fromkeys(video_ids))
    videos = {}
    for i in range(0, len(video_ids), 50):
        r = requests.get(
            "https://www.googleapis.com/youtube/v3/videos",
            params={"part": "snippet,statistics", "id": ",".join(video_ids[i:i + 50]), "key": key},
            timeout=30,
        )
        r.raise_for_status()
        for v in r.json().get("items", []):
            videos[v["id"]] = v
    chan_ids = list({v["snippet"]["channelId"] for v in videos.values()})
    subs = {}
    for i in range(0, len(chan_ids), 50):
        r = requests.get(
            "https://www.googleapis.com/youtube/v3/channels",
            params={"part": "statistics", "id": ",".join(chan_ids[i:i + 50]), "key": key},
            timeout=30,
        )
        r.raise_for_status()
        for c in r.json().get("items", []):
            st = c["statistics"]
            subs[c["id"]] = None if st.get("hiddenSubscriberCount") else int(st.get("subscriberCount", 0))
    rows = []
    for vid, v in videos.items():
        s = subs.get(v["snippet"]["channelId"])
        views = int(v["statistics"].get("viewCount", 0))
        if not s or s < 100 or s > args.max_subs:
            continue
        rows.append({
            "title": v["snippet"]["title"],
            "channel": v["snippet"]["channelTitle"],
            "subscribers": s,
            "views": views,
            "anomaly_score": round(views / s, 2),
            "published": v["snippet"]["publishedAt"][:10],
            "url": f"https://www.youtube.com/watch?v={vid}",
        })
    rows.sort(key=lambda x: x["anomaly_score"], reverse=True)
    rows = rows[: args.top]
    md = [f"# YouTube anomalies (views / subscribers), queries: {', '.join(args.q)}", ""]
    for i, r in enumerate(rows, 1):
        md.append(f"{i}. **{r['title']}** by {r['channel']}: {r['views']} views, {r['subscribers']} subs, score {r['anomaly_score']}")
        md.append(f"   - {r['url']} ({r['published']})")
    save("yt", rows, md)
    for r in rows[:10]:
        print(f"{r['anomaly_score']:>6}  {r['views']:>8} v / {r['subscribers']:>6} subs  {r['title'][:70]}")


def cmd_x(args):
    token = os.environ.get("X_BEARER_TOKEN")
    if not token:
        sys.exit("X_BEARER_TOKEN is missing. Official X API access may require a paid plan. Add it to .env.")
    rows = []
    for q in args.q:
        r = requests.get(
            "https://api.x.com/2/tweets/search/recent",
            headers={"Authorization": f"Bearer {token}"},
            params={
                "query": f"{q} lang:en -is:retweet -is:reply",
                "max_results": 100,
                "tweet.fields": "public_metrics,created_at,author_id",
                "expansions": "author_id",
                "user.fields": "public_metrics,username",
            },
            timeout=30,
        )
        if r.status_code != 200:
            sys.exit(f"X API error {r.status_code}: {r.text[:300]}")
        body = r.json()
        users = {u["id"]: u for u in body.get("includes", {}).get("users", [])}
        for t in body.get("data", []):
            u = users.get(t["author_id"], {})
            followers = u.get("public_metrics", {}).get("followers_count", 0)
            m = t["public_metrics"]
            eng = m["like_count"] + 2 * m["retweet_count"] + m["reply_count"]
            if followers < 50 or eng < 20:
                continue
            rows.append({
                "author": u.get("username"),
                "followers": followers,
                "engagement": eng,
                "anomaly_score": round(eng / max(followers, 100), 3),
                "text": t["text"][:240],
                "url": f"https://x.com/{u.get('username')}/status/{t['id']}",
                "created": t["created_at"][:10],
            })
    rows.sort(key=lambda x: x["anomaly_score"], reverse=True)
    rows = rows[: args.top]
    md = [f"# X anomalies (engagement / followers), queries: {', '.join(args.q)}", ""]
    for i, r in enumerate(rows, 1):
        md.append(f"{i}. @{r['author']} ({r['followers']} followers): engagement {r['engagement']}, score {r['anomaly_score']}")
        md.append(f"   - {r['text']}")
        md.append(f"   - {r['url']}")
    save("x", rows, md)
    for r in rows[:10]:
        print(f"{r['anomaly_score']:>6}  @{r['author']} ({r['followers']})  {r['text'][:70]}")


def main():
    load_env()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("hn"); a.add_argument("--days", type=int, default=7); a.add_argument("--top", type=int, default=25)
    b = sub.add_parser("yt")
    b.add_argument("--q", action="append", required=True)
    b.add_argument("--days", type=int, default=60)
    b.add_argument("--max-subs", type=int, default=50000)
    b.add_argument("--top", type=int, default=25)
    c = sub.add_parser("x"); c.add_argument("--q", action="append", required=True); c.add_argument("--top", type=int, default=25)
    args = p.parse_args()
    {"hn": cmd_hn, "yt": cmd_yt, "x": cmd_x}[args.cmd](args)


if __name__ == "__main__":
    main()
