"""Bake trusted local face layers once onto the source skin. No renderer dependency in the game."""
import hashlib
import io
import json
from pathlib import Path

from PIL import Image
import resvg_py

def digest(data):
    return hashlib.sha256(data).hexdigest()

def apply(source, sheet, expected):
    if digest(source) != expected:
        raise ValueError(f"Expected the original undecorated atlas for {sheet.name}")
    base = Image.open(io.BytesIO(source))
    w,h = base.size
    if w != h or w not in (512, 1024, 2048, 4096) or base.mode not in ("RGB", "RGBA"):
        raise ValueError((sheet, base.size, base.mode))
    svg = sheet.read_text(encoding="utf8")
    raw = resvg_py.svg_to_bytes(svg_string=svg, width=w, height=h, skip_system_fonts=True)
    ink = Image.open(io.BytesIO(raw)).convert("RGBA")
    rect = ink.getbbox()
    if not rect or ink.size != base.size:
        raise ValueError(f"Invalid SVG coverage in {sheet.name}")
    layer = ink.crop(rect)
    alpha = layer.getchannel("A")
    if alpha.getextrema()[1] > 210:
        raise ValueError(f"Opaque mark would hide the underlying skin in {sheet.name}")
    before = base.crop(rect)
    after = Image.composite(layer.convert("RGB"), before.convert("RGB"), alpha)
    if base.mode == "RGBA":
        after.putalpha(before.getchannel("A"))
    if after.tobytes() == before.tobytes():
        raise ValueError(f"No visible features in {sheet.name}")
    base.paste(after, rect)
    buf=io.BytesIO()
    base.save(buf, format="PNG", compress_level=4)
    return buf.getvalue(), rect

if __name__ == "__main__":
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("sources",type=Path)
    ap.add_argument("output",type=Path)
    ap.add_argument("names",nargs="*")
    args=ap.parse_args()
    home=Path(__file__).resolve().parent
    records=json.loads((home/'atlas.json').read_text())
    args.output.mkdir(exist_ok=False,parents=True)
    for name in args.names or records:
        rec=records[name]
        source=(args.sources/rec["texture"]).read_bytes()
        sheet=home/'sheets'/(name+'.svg')
        data,rect=apply(source,sheet,rec['base'])
        if digest(sheet.read_bytes())==rec["svg"] and digest(data)!=rec["result"]:
            raise ValueError(f"Different renderer output for {name}")
        (args.output/rec["texture"]).write_bytes(data)
        print(name, rect)
