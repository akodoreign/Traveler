"""Capture 21 real companion loadouts and the Kafu source NPC in the hidden native engine.

    python tools/test_companion_rig.py --check-only   # roster, no engine
    python tools/test_companion_rig.py                # hidden playbot and contact sheets
    python tools/test_companion_rig.py --review       # inspect existing captures

Full frames, paired contact sheets, and the native log go to _art/preview/bot/companion514.
"""
import argparse
import json
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NAME = "companion514"
OUT = ROOT / "_art/preview/bot" / NAME
SCRIPT = Path(__file__).with_suffix(".sk")
VIEWS = ("front", "profile")


def roster():
    people = json.loads((HERE / "cast514.json").read_bytes())["companions"]
    ids = re.findall(r'"(P\d{3}(?:source)?)"', SCRIPT.read_text().split("local ids = ")[1].split(";")[0])
    if ids != list(people):
        raise ValueError("Native capture order disagrees with the companion manifests")
    return people


def sheets(people, fresh):
    # Four pairs per row would cut away the shoulders. Use two pairs by four.
    tw, th, label = 440, 430, 30
    font = ImageFont.truetype("segoeui.ttf", 17)
    for start in range(0, len(people), 8):
        group = list(people)[start:start+8]
        canvas = Image.new("RGB", (tw*4, (th+label)*((len(group)+1)//2)), "#18202b")
        draw = ImageDraw.Draw(canvas)
        for i, pid in enumerate(group):
            x, y = i%2*tw*2, i//2*(th+label)
            draw.text((x+8, y+2), f"{pid}    {people[pid]['key']}", font=font, fill="#eef5ff")
            for j, view in enumerate(VIEWS):
                file = OUT / f"{NAME}_{pid}_{view}.png"
                if file not in fresh:
                    continue
                with Image.open(file) as im:
                    w, h = im.size
                    im = im.crop((w//2-h//2, int(.03*h), w//2+h//2, int(.03*h)+round(h*th/tw)))
                    canvas.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x+j*tw, y+label))
        canvas.save(OUT / f"fit-{1+start//8}.png")


def review(people):
    log = (OUT / "log.txt").read_text(errors="replace")
    models = {}
    for line in log.splitlines():
        if "[COMPANION] MODEL " in line:
            pid, key, path, outfit, count, face_bones, outfit_bones = line.split("[COMPANION] MODEL ")[1].split()
            models[pid] = (key, path.rsplit("/", 1)[-1], outfit, int(count), face_bones, outfit_bones)
    passed = set(re.findall(r"\[COMPANION\] PASS (\w+)", log))
    problems, fresh = [], set()
    for pid, info in people.items():
        if pid not in passed:
            problems.append(f"{pid} native binding or expression failure")
        if pid in models:
            key, face, outfit, count, fb, ob = models[pid]
            variants = dict(zip(info["variants"], info["counts"]))
            if variants.get(face) != count:
                problems.append(f"{pid} {key} loaded {face} ({count} vertices), expected {variants}")
            print(f"{pid:11} {key:20} {face:48} {count:7} {outfit}   bones {fb}/{ob}")
        else:
            problems.append(f"{pid} missing native model details")
        for view in VIEWS:
            stem = f"{NAME}_{pid}_{view}"
            path = OUT / (stem+".png")
            # Playbot retains earlier PNGs. Require a receipt in this run as well.
            if not path.exists() or f"bot_{stem}.raw " not in log:
                problems.append(f"{pid} missing {view}")
            else:
                fresh.add(path)
    sheets(people, fresh)
    print(f"{len(passed)}/{len(people)} routes passed speech and binding, {len(fresh)} frames in {OUT}")
    for problem in problems:
        print("FAIL", problem)
    if problems or f"[COMPANION] DONE {len(people)}" not in log:
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-only", action="store_true")
    mode.add_argument("--review", action="store_true")
    args = parser.parse_args()
    people = roster()
    if args.check_only:
        print("Verified 21 companion IDs and the additional Kafu NPC route")
        return
    if not args.review:
        import playbot
        steps = ["wait 1200", f"evalf ../../tools/{SCRIPT.name}", "wait 100000"]
        _, timeout = playbot.launch(NAME, "M501", 52, 16, steps, vars_="G209", lv="22",
                                    hidden=True, quiet=True, secs=135)
        if timeout:
            raise RuntimeError(f"Companion rig timeout. See {OUT / 'log.txt'}")
    review(people)


if __name__ == "__main__":
    main()
