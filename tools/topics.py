"""Collect fresh AI topics from feeds, Hacker News and public Telegram previews, then rank them.

  python tools/topics.py [--hours 48] [--top 15]

Score (max 100) = freshness 30 + coverage by several sources 25 + HN attention 20 + niche fit 25.
Topics close to something already posted are marked, not hidden.
The ranking only shortlists. Facts must still be verified at the primary source.
"""
import argparse
import html
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tg_public  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# name: (url, primary source?)
FEEDS = {
    "OpenAI": ("https://openai.com/news/rss.xml", True),
    "Google AI": ("https://blog.google/technology/ai/rss/", True),
    "Google Innovation": ("https://blog.google/innovation-and-ai/rss/", True),
    "Claude status": ("https://status.claude.com/history.atom", True),
    "GitHub changelog": ("https://github.blog/changelog/feed/", True),
    "n8n": ("https://blog.n8n.io/rss/", True),
    "Zapier": ("https://zapier.com/blog/feeds/latest/", False),
    "Simon Willison": ("https://simonwillison.net/atom/everything/", False),
    "TechCrunch": ("https://techcrunch.com/category/artificial-intelligence/feed/", False),
    "The Verge": ("https://www.theverge.com/rss/ai-artificial-intelligence/index.xml", False),
    "Ars Technica": ("https://feeds.arstechnica.com/arstechnica/technology-lab", False),
    "404 Media": ("https://www.404media.co/rss/", False),
    "9to5Google": ("https://9to5google.com/feed/", False),
    "BleepingComputer": ("https://www.bleepingcomputer.com/feed/", False),
    "Product Hunt": ("https://www.producthunt.com/feed", False),
}
HN_QUERIES = ["AI", "Claude", "OpenAI", "GPT", "Gemini", "LLM", "agent", "automation", "n8n", "Codex"]

AI = re.compile(r"\b(ai|a\.i\.|llms?|claude|anthropic|opus|sonnet|fable|gpt[-\w.]*|chatgpt|openai|codex|gemini|"
                r"copilot|cursor|agents?|agentic|mcp|n8n|zapier|prompts?|automations?|no-code|chatbots?)\b", re.I)
# What a solo worker can feel this week: money, limits, risk, daily tools.
FIT = [
    (10, r"\b(price|pricing|costs?|free|limits?|usage|quota|cheaper|billing|subscription|plans?|refund)\b"),
    (9, r"\b(malicious|leak\w*|breach|stole\w*|steal\w*|scam|phishing|privacy|suspend\w*|banned?|outage|vulnerab\w*)\b"),
    (8, r"\b(freelanc\w*|solo|small business\w*|clients?|invoices?|email|inbox|gmail|outlook|sheets?|excel|calendar|meetings?)\b"),
    (8, r"\b(workflows?|automat\w*|n8n|zapier|no-code|connectors?|skills?|mcp|plugins?)\b"),
    (6, r"\b(claude|chatgpt|gemini|codex|copilot)\b"),
    (4, r"\b(launch\w*|releas\w*|introduc\w*|now|new|removes?|ends?|shut\w*)\b"),
]
OFF = re.compile(r"\b(raises|funding|series [a-e]|valuation|ipo|lawsuit|sues|court|senate|pentagon|military|"
                 r"stocks?|shares|robotaxi|isaac|best .* in 20\d\d|alternatives)\b", re.I)
STOP = set("the a an and or of to in on for with from by is are was were be its it this that how why what your you we our "
           "new now can will just has have at as about into more most after before than ai using use".split())


def words(text):
    return {w for w in re.findall(r"[a-z0-9][a-z0-9.\-]*[a-z0-9]|[a-z0-9]", text.lower()) if w not in STOP and len(w) > 1}


def parse_date(text):
    text = (text or "").strip()
    try:
        d = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        try:
            d = parsedate_to_datetime(text)
        except (TypeError, ValueError):
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def parse_feed(raw, name, primary):
    """RSS or Atom bytes -> list of items."""
    out = []
    for node in ET.fromstring(raw).iter():
        if node.tag.split("}")[-1] not in ("item", "entry"):
            continue
        f = {}
        for ch in node:
            tag = ch.tag.split("}")[-1]
            if tag == "link":
                if ch.get("rel", "alternate") == "alternate":
                    f.setdefault("link", (ch.get("href") or ch.text or "").strip())
            else:
                f.setdefault(tag, "".join(ch.itertext()).strip())
        date = parse_date(f.get("pubDate") or f.get("published") or f.get("updated"))
        if f.get("title") and date:
            body = f.get("description") or f.get("summary") or f.get("content") or ""
            out.append({"title": html.unescape(f["title"]), "url": f.get("link", ""), "date": date, "source": name,
                        "primary": primary, "points": 0, "comments": 0,
                        "note": html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(body)))[:300]})
    return out


def get_feed(entry):
    name, (url, primary) = entry
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (feed reader)"}, timeout=20)
    r.raise_for_status()
    return parse_feed(r.content, name, primary)


def get_hn(query, since):
    r = requests.get("https://hn.algolia.com/api/v1/search", timeout=20, params={
        "query": query, "tags": "story", "hitsPerPage": 50,
        "numericFilters": f"created_at_i>{int(since.timestamp())},points>15"})
    r.raise_for_status()
    return [{"title": h["title"], "url": h.get("url") or f"https://news.ycombinator.com/item?id={h['objectID']}",
             "date": parse_date(h["created_at"]), "source": "Hacker News", "primary": False, "points": h.get("points") or 0,
             "comments": h.get("num_comments") or 0, "note": ""} for h in r.json()["hits"] if h.get("title")]


def get_tg(channel, since):
    return [{"title": text.split("\n")[0][:140], "url": f"https://t.me/{channel}/{num}", "date": date,
             "source": f"TG {channel}", "primary": False, "points": 0, "comments": 0, "note": text[:300]}
            for num, (date, _, text) in tg_public.fetch(channel, since).items() if text]


def similar(a, b):
    """Share of the shorter title's words found in the other one; needs 3+ common words."""
    common = len(a & b)
    return common / min(len(a), len(b)) if common >= 3 else 0.0


def cluster(items):
    groups = []
    for it in sorted(items, key=lambda i: (-i["points"], not i["primary"])):
        w = words(it["title"])
        for g in groups:
            if it["url"] and it["url"] == g["items"][0]["url"] or similar(w, g["words"]) >= 0.5:
                g["items"].append(it)
                break
        else:
            groups.append({"words": w, "items": [it]})
    return groups


def score(group, now):
    items = group["items"]
    text = " ".join(i["title"] + " " + i["note"] for i in items)
    age = (now - max(i["date"] for i in items)).total_seconds() / 3600
    fresh = 30 * max(0.0, 1 - max(age, 0) / 72)
    coverage = min(25, 10 * (len({i["source"] for i in items}) - 1) + 5 * any(i["primary"] for i in items))
    heat = max(i["points"] + i["comments"] for i in items)
    hn = min(20, 7 * math.log10(1 + heat)) if heat else 0
    fit = min(25, sum(p for p, rx in FIT if re.search(rx, text, re.I)))
    off = 15 if OFF.search(items[0]["title"]) else 0
    return round(fresh + coverage + hn + fit - off, 1), round(age, 1)


def posted():
    out = []
    for p in (ROOT / "post").glob("*/*/пост.txt"):
        out.append((p.parent.relative_to(ROOT / "post").as_posix(), words(p.read_text(encoding="utf-8"))))
    return out


def already_posted(group, posts):
    w = {x for x in group["words"] if not AI.fullmatch(x)}
    if len(w) < 3:
        return None
    best = max(posts, key=lambda p: len(w & p[1]) / len(w), default=None)
    return best[0] if best and len(w & best[1]) / len(w) >= 0.6 else None


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--hours", type=int, default=48)
    p.add_argument("--top", type=int, default=15)
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    now = datetime.now(timezone.utc)
    since = now - timedelta(hours=a.hours)
    channels = [ln.strip().rstrip("/").split("/")[-1] for ln in
                (ROOT / "tools" / "sources.txt").read_text(encoding="utf-8").splitlines()
                if ln.strip() and not ln.startswith("#")]
    jobs = [(e[0], get_feed, (e,)) for e in FEEDS.items()]
    jobs += [(f"HN {q}", get_hn, (q, since)) for q in HN_QUERIES]
    jobs += [(f"TG {c}", get_tg, (c, since)) for c in channels]
    items, failed = {}, []
    with ThreadPoolExecutor(12) as ex:
        for name, fut in [(n, ex.submit(f, *args)) for n, f, args in jobs]:
            try:
                for it in fut.result():
                    if since <= it["date"] <= now + timedelta(hours=24) and AI.search(it["title"] + " " + it["note"]):
                        items[(it["source"], it["url"])] = it
            except Exception as e:  # one dead feed must not stop the run
                failed.append(f"{name}: {type(e).__name__}")
    posts, rows = posted(), []
    for g in cluster(list(items.values())):
        s, age = score(g, now)
        rows.append({"score": s, "age_hours": age, "title": g["items"][0]["title"], "note": g["items"][0]["note"],
                     "sources": sorted({i["source"] for i in g["items"]}), "primary": any(i["primary"] for i in g["items"]),
                     "hn_points": max(i["points"] for i in g["items"]), "urls": [i["url"] for i in g["items"]][:4],
                     "already_posted": already_posted(g, posts)})
    rows.sort(key=lambda r: -r["score"])
    rows = rows[:a.top]
    md = [f"# Topics, last {a.hours} h, collected {datetime.now():%d.%m.%Y %H:%M}", ""]
    if failed:
        md += ["Sources that failed: " + "; ".join(failed), ""]
    for i, r in enumerate(rows, 1):
        flag = f" [ALREADY POSTED? {r['already_posted']}]" if r["already_posted"] else ""
        md += [f"{i}. **{r['title']}** score {r['score']}, {r['age_hours']} h{flag}",
               f"   - {', '.join(r['sources'])}; HN {r['hn_points']} pts",
               *[f"   - {u}" for u in r["urls"]]]
    DATA.mkdir(exist_ok=True)
    (DATA / "topics-latest.md").write_text("\n".join(md), encoding="utf-8")
    (DATA / "topics-latest.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n".join(md))
    print(f"\n{len(items)} items from {len(jobs) - len(failed)}/{len(jobs)} sources. Saved: data/topics-latest.md")
    if not items:
        sys.exit("No items collected.")


if __name__ == "__main__":
    main()
