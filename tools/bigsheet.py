"""Pictures of tools/studio.py, large: python -E tools/bigsheet.py NAME [--pick 0,3] [--box x0,y0,x1,y1 in parts] [--cols 2] [--width 900] -> _art/preview/studio/NAME_big.png"""
import argparse
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent.parent / "_art/preview/studio"
ap = argparse.ArgumentParser()
ap.add_argument("name")
ap.add_argument("--pick", default="")
ap.add_argument("--box", default="0,.12,1,.98")
ap.add_argument("--cols", type=int, default=2)
ap.add_argument("--width", type=int, default=900)
a = ap.parse_args()
files = sorted((HERE / a.name).glob("*.png"))
if a.pick:
    files = [files[int(i)] for i in a.pick.split(",")]
x0, y0, x1, y1 = map(float, a.box.split(","))
pics = []
for f in files:
    p = Image.open(f).convert("RGB")
    p = p.crop((int(p.width * x0), int(p.height * y0), int(p.width * x1), int(p.height * y1)))
    pics.append(p.resize((a.width, p.height * a.width // p.width), Image.LANCZOS))
h = pics[0].height
sheet = Image.new("RGB", (a.width * a.cols, h * -(-len(pics) // a.cols)))
for i, p in enumerate(pics):
    sheet.paste(p, (i % a.cols * a.width, i // a.cols * h))
sheet.save(HERE / f"{a.name}_big.png")
print(sheet.size)
