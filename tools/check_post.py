"""Mechanical checks for a post folder. Run before every verdict.

  python tools/check_post.py "post/чернетки/slug" [--facts data/runs/slug/facts.md]

FAIL blocks publishing. WARN needs a decision. With --facts, every number in the post
must also appear in the facts file, which lists what was verified and where.
This does not judge whether the post is interesting or the source is right.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLD = 280  # characters visible in the feed before "Show more"

HYPE = re.compile(r"\b(game[- ]?chang\w+|insane\w*|mind[- ]?blow\w+|revolution\w*|10x|unlock\w*|dive in\w*|deep dive|leverag\w+|"
                  r"secret(?!s)|unleash\w*|supercharg\w+|skyrocket\w*|next level|must-have|crazy|jaw[- ]dropping|delve\w*|seamless\w*)\b", re.I)
BAIT = re.compile(r"\b(like (if|and)|retweet|repost (if|this)|follow (me|for)|comment [\"“']?\w+[\"”']? (and|to get)|tag (a|someone)|"
                  r"drop a|link in bio|dm me|bookmark this)\b", re.I)
AI_TELLS = re.compile(r"(\bit'?s not (just|only) [^.\n]{1,60}[,;:.] ?(it'?s|but)|\bhere'?s the (thing|kicker)|\blet that sink in|"
                      r"\bin today'?s [\w-]+ world|\bthe best part\?|\bthe result\?|\bbuckle up)", re.I)
CLAIMS = re.compile(r"\b(I('ve| have)? (just |also |already |personally )?(tested|tried|measured|ran|built|used|saved|counted|checked|compared|spent|made|earned|noticed|saw)|"
                    r"my (clients?|tests?|results?|setup|numbers|logs|inbox|bill))\b", re.I)
URL = re.compile(r"https?://\S+|\bwww\.\S+|\b[\w-]+\.(com|ai|io|org|net|dev|co|app)(/\S*)?\b", re.I)
EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF]")
NUMBER = re.compile(r"(?<![\w.])\$?\d[\d,]*(?:\.\d+)?(?:%|[kKmMbB](?![a-zA-Z])|x\b)?")
ALLOWED = re.compile(r"^(пост\.txt|коментар\.txt|[a-z0-9][a-z0-9-]*\.(png|mp4))$")


def norm(num):
    return num.lower().replace(",", "").lstrip("$").rstrip("%x")


def grams(text, n=5):
    w = re.findall(r"[a-z0-9']+", text.lower())
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def check_text(text, facts=None, older=()):
    """older: iterable of (name, text). Returns (fails, warns)."""
    fails, warns = [], []
    text = text.strip()
    if not text:
        return ["the post is empty"], []

    def hits(rx):
        return sorted({m.group(0).strip() for m in rx.finditer(text)})

    if re.search(r"[\u2012-\u2015]|(?<=\w) - (?=\w)", text):
        fails.append("dash used as punctuation: use a period, comma or colon")
    if hits(URL):
        fails.append(f"link in the main post, move it to коментар.txt: {hits(URL)}")
    if re.search(r"[а-яіїєґ]", text, re.I):
        fails.append("Cyrillic letters in an English post")
    if hits(HYPE):
        fails.append(f"hype words: {hits(HYPE)}")
    if hits(BAIT):
        fails.append(f"engagement bait: {hits(BAIT)}")
    if len(re.findall(r"(?<!\w)#[A-Za-z]\w*", text)) > 1:
        fails.append("more than 1 hashtag")
    if len(EMOJI.findall(text)) > 1:
        fails.append("more than 1 emoji")
    hook = re.split(r"(?<=[.!?:])\s|\n", text)[0]
    if len(hook.split()) > 12:
        warns.append(f"hook has {len(hook.split())} words, aim for 12 or fewer: {hook!r}")
    if not re.search(r"\d", text):
        warns.append("no number in the post: add a concrete fact or step")
    if hits(AI_TELLS):
        warns.append(f"sounds machine-written: {hits(AI_TELLS)}")
    if hits(CLAIMS):
        warns.append(f"claims personal experience, the user must confirm it is true: {hits(CLAIMS)}")
    if not text.endswith("?"):
        warns.append("does not end with a question")
    if text.count("?") > 3:
        warns.append(f"{text.count('?')} question marks, one real question works better")
    long = [s for s in re.split(r"(?<=[.!?])\s+|\n+", text) if len(s.split()) > 25]
    if long:
        warns.append(f"long sentences: {long}")
    for name, old in older:
        a, b = grams(text), grams(old)
        if a and b and len(a & b) / min(len(a), len(b)) > 0.15:
            warns.append(f"repeats wording from {name}")
    if facts is not None:
        known = {norm(n) for n in NUMBER.findall(facts)}
        body = re.sub(r"(?m)^\d+[.)] ", "", text)  # list markers are not facts
        missing = sorted({n for n in NUMBER.findall(body) if norm(n) not in known})
        if missing:
            fails.append(f"numbers not found in the facts file: {missing}")
    return fails, warns


def check_folder(folder):
    fails, warns = [], []
    for f in folder.iterdir():
        if not ALLOWED.match(f.name):
            fails.append(f"unexpected file in the post folder: {f.name}")
        elif f.suffix == ".png":
            from PIL import Image
            with Image.open(f) as im:
                w, h = im.size
            if w < 1000 or not 0.74 <= w / h <= 2.0:
                warns.append(f"{f.name} is {w}x{h}: use 1600x900 or 1080x1350 for the feed")
            if f.stat().st_size > 5_000_000:
                fails.append(f"{f.name} is over 5 MB")
    return fails, warns


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder")
    p.add_argument("--facts")
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    folder = Path(a.folder).resolve()
    post = folder / "пост.txt"
    if not post.is_file():
        sys.exit(f"FAIL: {post} not found")
    text = post.read_text(encoding="utf-8")
    older = [(q.parent.name, q.read_text(encoding="utf-8")) for q in (ROOT / "post").glob("*/*/пост.txt") if q.resolve() != post]
    fails, warns = check_text(text, Path(a.facts).read_text(encoding="utf-8") if a.facts else None, older)
    f2, w2 = check_folder(folder)
    print(f"{len(text.strip())} characters, {len(text.split())} words\n--- visible in the feed ---\n{text.strip()[:FOLD]}\n---")
    for x in fails + f2:
        print("FAIL:", x)
    for x in warns + w2:
        print("WARN:", x)
    if not a.facts:
        print("WARN: no --facts file, numbers were not compared with sources")
    print("RESULT:", "FAIL" if fails + f2 else "PASS")
    sys.exit(1 if fails + f2 else 0)


if __name__ == "__main__":
    main()
