"""Collect recent posts from public Telegram channels listed in tools/sources.txt.

  python tools/tg_public.py [--days 3]

Reads the public web preview https://t.me/s/<channel> (no login, no key).
Channel posts are source material only: verify facts and rewrite, never copy.
"""
import argparse
import html
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
TEXT = re.compile(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', re.S)


def clean(fragment):
    fragment = re.sub(r"<br\s*/?>", "\n", fragment)
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def fetch(channel, since):
    posts, before = {}, None
    for _ in range(10):  # at most 10 pages (~200 posts) per channel
        r = requests.get(f"https://t.me/s/{channel}", params={"before": before} if before else None,
                         headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
        r.raise_for_status()
        ids, oldest = [], None
        for block in r.text.split('class="tgme_widget_message_wrap')[1:]:
            pid = re.search(r'data-post="[^"/]+/(\d+)"', block)
            when = re.search(r'<time datetime="([^"]+)" class="time"', block)
            if not pid or not when:
                continue
            num, date = int(pid.group(1)), datetime.fromisoformat(when.group(1))
            ids.append(num)
            oldest = min(oldest or date, date)
            text = TEXT.findall(block)
            views = re.search(r'tgme_widget_message_views">([^<]+)<', block)
            if date >= since and text:
                posts[num] = (date, views.group(1) if views else "?", clean(text[-1]))
        if not ids or oldest < since:
            break
        before = min(ids)
    return posts


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--days", type=int, default=3)
    since = datetime.now(timezone.utc) - timedelta(days=p.parse_args().days)
    lines = [ln.strip().rstrip("/").split("/")[-1]
             for ln in (ROOT / "tools" / "sources.txt").read_text(encoding="utf-8").splitlines()
             if ln.strip() and not ln.startswith("#")]
    out = []
    for channel in lines:
        try:
            posts = fetch(channel, since)
        except requests.RequestException as e:
            print(f"{channel}: failed ({e})")
            continue
        print(f"{channel}: {len(posts)} posts")
        out.append(f"# {channel}\n")
        for num, (date, views, text) in sorted(posts.items(), reverse=True):
            out.append(f"## {date:%d.%m %H:%M} UTC, views {views}, https://t.me/{channel}/{num}\n{text}\n")
    (ROOT / "data").mkdir(exist_ok=True)
    path = ROOT / "data" / "tg-latest.md"
    path.write_text("\n".join(out), encoding="utf-8")
    print(f"Saved: {path}")


if __name__ == "__main__":
    main()
