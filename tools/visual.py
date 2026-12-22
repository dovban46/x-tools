"""Draw a branded picture or a short silent video for a post from a JSON spec.

  python tools/visual.py spec.json out.png          # 1600x900 picture
  python tools/visual.py spec.json out.mp4 [--seconds 6]

Every spec needs "type", "title" and "source". Types:
  table    columns[], rows[][], highlight[] (highlighted column per row, null for none)
  bars     items[{label, value, display, highlight}]          bars start at zero
  bars3d   same as bars, 2-5 items; the video rotates and loops
  steps    items["..."]
  compare  left{title, items[]}, right{title, items[]}, highlight "left"|"right"
  stat     number, label
Uses the installed Google Chrome and ffmpeg. Stops if any text does not fit.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

TEMPLATE = Path(__file__).resolve().parent / "visual_template.html"
NEEDS = {"table": ["columns", "rows"], "bars": ["items"], "bars3d": ["items"], "steps": ["items"],
         "compare": ["left", "right"], "stat": ["number", "label"]}
FPS = 30


def validate(spec):
    kind = spec.get("type")
    if kind not in NEEDS:
        raise ValueError(f"type must be one of {sorted(NEEDS)}")
    for key in ["title", "source", *NEEDS[kind]]:
        if not spec.get(key):
            raise ValueError(f"spec has no {key!r}")
    if kind == "table" and any(len(r) != len(spec["columns"]) for r in spec["rows"]):
        raise ValueError("every row must have as many cells as there are columns")
    if kind in ("bars", "bars3d"):
        for i in spec["items"]:
            if not isinstance(i.get("value"), (int, float)) or i["value"] < 0 or not i.get("display") or not i.get("label"):
                raise ValueError(f"bar needs label, display and value >= 0: {i}")
        if max(i["value"] for i in spec["items"]) == 0:
            raise ValueError("all bars are zero")
    if kind == "bars3d" and not 2 <= len(spec["items"]) <= 5:
        raise ValueError("bars3d takes 2 to 5 items")


def check(page, when):
    bad = page.evaluate("problems()")
    if bad:
        raise ValueError(f"layout problem ({when}): " + "; ".join(bad))


def render(spec, out, seconds=6.0):
    validate(spec)
    out = Path(out)
    video = out.suffix == ".mp4"
    if not video and out.suffix != ".png":
        raise ValueError("output must be .png or .mp4")
    if video and not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        try:
            page = browser.new_page(viewport={"width": 1600, "height": 900})
            page.goto(TEMPLATE.as_uri())
            page.evaluate("s => build(s)", spec)
            page.evaluate("seek(1, true)")
            check(page, "finished picture")
            if not video:
                page.screenshot(path=str(out))
                return
            frames = round(seconds * FPS)
            hold = 0 if spec["type"] == "bars3d" else FPS * 2  # reading time on the finished frame
            tmp = out.with_suffix(".part.mp4")
            ff = subprocess.Popen(
                ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                 "-vf", "scale=1280:720:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "18", "-preset", "fast",
                 "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
            try:
                for i in range(frames):
                    page.evaluate("p => seek(p, false)", i / frames)
                    if spec["type"] == "bars3d" and i % 6 == 0:
                        check(page, f"frame {i}")
                    ff.stdin.write(page.screenshot(type="jpeg", quality=93))
                if hold:
                    page.evaluate("seek(1, true)")
                    last = page.screenshot(type="jpeg", quality=93)
                    for _ in range(hold):
                        ff.stdin.write(last)
            finally:
                ff.stdin.close()
                code = ff.wait()
            if code:
                raise RuntimeError(f"ffmpeg failed with code {code}")
            tmp.replace(out)
        finally:
            browser.close()
            out.with_suffix(".part.mp4").unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("spec")
    p.add_argument("out")
    p.add_argument("--seconds", type=float, default=6)
    a = p.parse_args()
    try:
        render(json.loads(Path(a.spec).read_text(encoding="utf-8")), a.out, a.seconds)
    except (ValueError, RuntimeError) as e:
        sys.exit(f"FAIL: {e}")
    print(f"Saved: {a.out} ({Path(a.out).stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
