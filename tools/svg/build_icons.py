"""Writes every icon's SVG (tools/svg/icons), renders them with tools/cpp/svg_forge.cpp, makes the review sheets.

    python tools/svg/build_icons.py [--only PREFIX] [--sheet OUT.png]"""
import importlib
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit  # noqa: E402

FORGE = os.path.join(HERE, "..", "cpp", "bin", "svg_forge.exe")
OUT = os.path.join(HERE, "icons")
GROUPS = ("weapons", "wear", "things", "emblems", "marks", "keys")


def drawings(only=""):
    """name -> svg text, of every group module that exists."""
    out = {}
    for gname in GROUPS:
        if not os.path.exists(os.path.join(HERE, gname + ".py")):
            continue
        mod = importlib.import_module(gname)
        for name, fn in mod.ICONS.items():
            if name.startswith(only):
                size = getattr(mod, "SIZES", {}).get(name, (128, 128))
                out[name] = kit.doc(fn(), *size, title=name)
    return out


def forge(jobs):
    path = os.path.join(OUT, "..", "_jobs.txt")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(jobs) + "\n")
    r = subprocess.run([FORGE, "jobs", path], capture_output=True, text=True)
    os.remove(path)
    print(r.stdout.strip()[-3000:])
    return r.returncode


def sheet(names, out, tmp, big=112, small=(28, 20), bg=((24, 26, 34), (150, 44, 40), (222, 206, 170))):
    from PIL import Image, ImageDraw
    os.makedirs(tmp, exist_ok=True)
    forge(["png|%s|%s|%d|0" % (os.path.join(OUT, n + ".svg"), os.path.join(tmp, n + ".png"), 128) for n in names])
    cols = max(1, 1900 // (big + 40))
    W, H = big + 40, big + 16
    im = Image.new("RGB", (cols * W, (len(names) + cols - 1) // cols * H), (44, 48, 62))
    d = ImageDraw.Draw(im)
    for i, n in enumerate(names):
        q = Image.open(os.path.join(tmp, n + ".png")).convert("RGBA")
        x, y = i % cols * W, i // cols * H
        b = q.resize((big, round(big * q.height / q.width)), Image.LANCZOS)
        im.paste(b, (x + 2, y + 2), b)
        for k, col in enumerate(bg):
            d.rectangle([x + big + 4, y + 4 + k * 34, x + big + 36, y + 36 + k * 34], fill=col)
            s = (28, 28, 24)[k]
            t = q.resize((s, round(s * q.height / q.width)), Image.LANCZOS)
            im.paste(t, (x + big + 20 - s // 2, y + 20 + k * 34 - t.height // 2), t)
        d.text((x + 4, y + big + 2), n, fill=(255, 230, 150))
    im.save(out)
    print("sheet", out, im.size)


def main():
    a = sys.argv[1:]
    only = a[a.index("--only") + 1] if "--only" in a else ""
    os.makedirs(OUT, exist_ok=True)
    dr = drawings(only)
    for n, s in dr.items():
        with open(os.path.join(OUT, n + ".svg"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(s)
    print(len(dr), "drawings written")
    if "--sheet" in a:
        out = a[a.index("--sheet") + 1]
        rng = [int(v) for v in a[a.index("--range") + 1].split(":")] if "--range" in a else (0, 9999)
        sheet(list(dr)[rng[0]:rng[1]], out, os.path.join(os.path.dirname(os.path.abspath(out)), "png"))


if __name__ == "__main__":
    main()
