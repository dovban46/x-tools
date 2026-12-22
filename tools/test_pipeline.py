"""Run: python -m unittest tools/test_pipeline.py   (offline, uses Chrome and ffmpeg)"""
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_post  # noqa: E402
import topics  # noqa: E402
import visual  # noqa: E402

GOOD = "Opus costs $4 now.\n\nThat is half of the old price, by the company's own table.\n\nWould you switch?"
NOW = datetime(2026, 12, 22, 12, tzinfo=timezone.utc)


def item(title, source="A", hours=1, points=0, url=None, primary=False):
    return {"title": title, "url": url or f"{source}/{title}", "date": NOW - timedelta(hours=hours), "source": source,
            "primary": primary, "points": points, "comments": 0, "note": ""}


class CheckPost(unittest.TestCase):
    def fails(self, text, **kw):
        return " | ".join(check_post.check_text(text, **kw)[0])

    def test_good_post_passes(self):
        self.assertEqual(check_post.check_text(GOOD, facts="price $4"), ([], []))

    def test_blockers(self):
        for bad, word in [("It works \u2014 really", "dash"), ("It works - really", "dash"), ("See https://a.com/x", "link"),
                          ("See claude.ai/code", "link"), ("This is a game-changer", "hype"), ("Repost if you agree", "bait"),
                          ("Ціна $4", "Cyrillic"), ("#ai #llm", "hashtag"), ("\U0001F680 go \U0001F525", "emoji")]:
            self.assertIn(word, self.fails(bad), bad)

    def test_ordinary_words_are_allowed(self):
        text = "It must have a built-in store for secrets, version 5.6 or v2.1.3. Settings \u2192 Usage. A two-person team."
        self.assertEqual(self.fails(text), "")

    def test_numbers_must_be_in_facts(self):
        self.assertIn("30%", self.fails("Up 30% to 1,200", facts="1200 users"))
        self.assertNotIn("1,200", self.fails("Up 30% to 1,200", facts="1200 users"))
        self.assertEqual(self.fails("1. Open it\n2. Close it", facts="nothing"), "")

    def test_experience_and_repeats_warn(self):
        self.assertIn("personal experience", " ".join(check_post.check_text("I tested it 3 times. OK?")[1]))
        self.assertIn("repeats wording", " ".join(check_post.check_text(GOOD, older=[("old", GOOD)])[1]))


class Topics(unittest.TestCase):
    def test_feeds(self):
        rss = b"<rss><channel><item><title>A &amp; B</title><link>u</link><pubDate>Tue, 22 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>"
        atom = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>T</title><link href="v"/><updated>2026-12-22T10:00:00Z</updated></entry></feed>'
        a, b = topics.parse_feed(rss, "x", True)[0], topics.parse_feed(atom, "y", False)[0]
        self.assertEqual((a["title"], a["url"], b["url"], a["date"]), ("A & B", "u", "v", b["date"]))

    def test_same_story_is_one_topic(self):
        g = topics.cluster([item("Vercel removes 9,100 malicious AI skills", "A"), item("Malicious skills: Vercel removes thousands", "B"),
                            item("Gemini gets a cheaper plan", "C")])
        self.assertEqual(sorted(len(x["items"]) for x in g), [1, 2])

    def test_score_order(self):
        s = lambda *i: topics.score(topics.cluster(list(i))[0], NOW)[0]
        self.assertGreater(s(item("Claude price drops", hours=1)), s(item("Claude price drops", hours=60)))
        self.assertGreater(s(item("Claude limits doubled")), s(item("AI startup raises $90M funding")))
        self.assertLessEqual(s(*[item("Claude email automation price free limits leak now", x, 0, 9999, primary=True) for x in "ABCDEF"]), 100)


class Visual(unittest.TestCase):
    BAR = {"type": "bars", "title": "T", "source": "S", "items": [{"label": "a", "value": 1, "display": "1", "highlight": True}, {"label": "b", "value": 2, "display": "2"}]}

    def test_bad_specs(self):
        for bad in [{}, {**self.BAR, "source": ""}, {**self.BAR, "items": [{"label": "a", "value": -1, "display": "x"}]},
                    {"type": "table", "title": "T", "source": "S", "columns": ["a"], "rows": [["1", "2"]]}]:
            with self.assertRaises(ValueError):
                visual.validate(bad)

    def test_render(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            visual.render(self.BAR, f"{d}/a.png")
            with Image.open(f"{d}/a.png") as im:
                self.assertEqual(im.size, (1600, 900))
            visual.render({**self.BAR, "type": "bars3d"}, f"{d}/a.mp4", seconds=0.5)
            self.assertGreater(Path(f"{d}/a.mp4").stat().st_size, 5000)
            with self.assertRaises(ValueError):
                visual.render({"type": "steps", "title": "T", "source": "S", "items": ["long " * 60] * 6}, f"{d}/b.png")
            self.assertEqual(sorted(p.name for p in Path(d).iterdir()), ["a.mp4", "a.png"])


if __name__ == "__main__":
    unittest.main()
