"""Bakes the icons into what the game reads (after build_icons.py; tools/cpp/svg_forge.cpp does the drawing).

    python -X utf8 -E tools/svg/bake_icons.py            -> E:/TravelerStage/remaster/out/resource/{icon,efx/battleui,efx/rt}
                                                            and plugin/rokugan/RokuganIconData.sk

- resource/icon/usericon.*: layer 2 of the game's icon font. The conditions keep U+E400.. (tools/gen_status_icons.py), the
  engine's own codepoints that the game shows are drawn over, and every weapon, item, technique and calling has a
  codepoint of its own from U+E460 on, kept for good in codepoints.json (append only: saves never hold them, but a mod could).
- resource/icon/vkicon.*: layer 3, keys and pad buttons.
- plugin/rokugan/RokuganIconData.sk: which entry of the game's data shows which codepoint (RokuganIcons.sk puts them in)."""
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_icons as build  # noqa: E402
import emblems  # noqa: E402
import keys  # noqa: E402
import kit  # noqa: E402
import marks  # noqa: E402

PROJ = os.path.normpath(os.path.join(HERE, "..", "..", "_tools", "rpgcobo-tool", "project"))
WORK = "E:/TravelerStage/remaster"
SIZE, KEY = 64, 72                       # the icons' height in the atlas; 256 crashes the engine, 64 is clean at 16 to 40 px
FIRST, LAST = 0xE460, 0xEBFF
TABLE = os.path.join(HERE, "codepoints.json")
TAKEN = os.path.join(HERE, "taken_codepoints.json")   # letters of the engine's own sign font that its screens use


def load(name):
    return json.load(open(os.path.join(PROJ, "data", name + ".json"), encoding="utf-8"))


def assign(names):
    """name -> codepoint, old ones as they were."""
    of = json.load(open(TABLE)) if os.path.exists(TABLE) else {}
    of = {k: int(v, 16) for k, v in of.items()}
    used = set(of.values()) | {int(v, 16) for v in json.load(open(TAKEN))}
    at = FIRST
    for n in names:
        if n in of:
            continue
        while at in used:
            at += 1
        if at > LAST:
            raise SystemExit("no codepoints left")
        of[n] = at
        used.add(at)
    json.dump({k: "%X" % v for k, v in sorted(of.items(), key=lambda q: q[1])}, open(TABLE, "w"), indent=0)
    return of


def optical(names):
    """The drawings of things as the lists show them, at 16 to 24 pixels: each fills its box, and what is long and thin
    (blades, spears, arrows) grows stouter across, as small type is cut stouter than large. name -> file."""
    import numpy as np
    from PIL import Image
    tmp = os.path.join(WORK, "icons_tmp")
    os.makedirs(tmp, exist_ok=True)
    fwd = lambda *q: os.path.join(*q).replace("\\", "/")  # noqa: E731
    build.forge(["png|%s|%s|128|128" % (fwd(build.OUT, n + ".svg"), fwd(tmp, n + ".png")) for n in names])
    y, x = np.mgrid[:128, :128] + .5
    out, jobs = {}, []
    for n in names:
        a = np.asarray(Image.open(fwd(tmp, n + ".png")).convert("RGBA"))[..., 3] / 255.0
        a = np.where(a > .55, a, 0)
        s = a.sum()
        mx, my = (a * x).sum() / s, (a * y).sum() / s
        c = (a * (x - mx) * (y - my)).sum() / s
        w, v = np.linalg.eigh([[(a * (x - mx) ** 2).sum() / s, c], [c, (a * (y - my) ** 2).sum() / s]])
        thin, long_ = w ** .5
        k = min(1.75, max(1.0, 10.4 / thin)) if long_ > 2.2 * thin else 1.0
        ang = np.degrees(np.arctan2(v[1, 1], v[0, 1]))
        d = x - mx, y - my
        u, t = d[0] * v[0, 1] + d[1] * v[1, 1], (d[0] * v[0, 0] + d[1] * v[1, 0]) * k
        px, py = u * v[0, 1] + t * v[0, 0], u * v[1, 1] + t * v[1, 0]
        on = a > 0
        x0, x1, y0, y1 = px[on].min(), px[on].max(), py[on].min(), py[on].max()
        z = min(1.3, 121.0 / max(x1 - x0, y1 - y0))
        text = open(fwd(build.OUT, n + ".svg"), encoding="utf-8").read()
        head, body = re.match(r"(<svg[^>]*>)(.*)</svg>\s*$", text, re.S).groups()
        light = re.search(r'</defs>\s*(<circle [^>]*fill="url\(#d1\)"/>)', body)       # the glow behind it stays a round one
        halo = ""
        if light and "<radialGradient id=\"d1\"" in body and 'stop-opacity="0"' in body.split("</radialGradient>")[0]:
            halo = '<circle cx="64" cy="64" r="63" fill="url(#d1)"/>'
            body = body.replace(light[1], "", 1)
        with open(fwd(tmp, n + ".svg"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write('%s%s<g transform="translate(%.2f %.2f) scale(%.3f) rotate(%.2f) scale(1 %.3f) rotate(%.2f) translate(%.2f %.2f)">%s</g></svg>'
                     % (head, halo, 64 - z * (x0 + x1) / 2, 63.4 - z * (y0 + y1) / 2, z, ang, k, -ang, -mx, -my, body))
        out[n] = fwd(tmp, n + ".svg")
    return out


def main():
    dr = build.drawings()
    os.makedirs(build.OUT, exist_ok=True)
    keep = set()
    for n, s in dr.items():
        keep.add(n + ".svg")
        path = os.path.join(build.OUT, n + ".svg")
        if not os.path.exists(path) or open(path, encoding="utf-8").read() != s:
            open(path, "w", encoding="utf-8", newline="\n").write(s)
    for f in os.listdir(build.OUT):
        if f not in keep:
            os.remove(os.path.join(build.OUT, f))
    own = [n for n in dr if n[:2] != "U_" and n not in ("B_shield", "B_gem_on", "B_gem_off", "B_question", "B_unknown")]
    of = assign(own)
    small = optical([n for n in own if n[0] in "WAI"])
    svg = lambda n: small.get(n) or os.path.join(build.OUT, n + ".svg").replace("\\", "/")  # noqa: E731
    cells = {of[n]: svg(n) for n in own}
    cells.update({int(n[2:], 16): svg(n) for n in marks.ICONS if n[:2] == "U_"})
    # the engine's stock pictures that some entry still names: the first of ours that had it stands in
    for kind in ("weapon", "armor", "item"):
        for k, v in sorted(load(kind).items(), key=lambda q: q[0] not in dr):
            if k[0] != "_" and v.get("icon"):
                like = k if k in dr else {"weapon": "W100", "armor": "A124", "item": "I186"}[kind]
                cells.setdefault(ord(v["icon"][0]), svg(like))
    out = os.path.join(WORK, "out", "resource")
    for d in ("icon", "efx/battleui", "efx/rt"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
        os.makedirs(os.path.join(WORK, "icons_in", "resource", d), exist_ok=True)
    with open(os.path.join(HERE, "_user.txt"), "w", encoding="utf-8") as fh:
        fh.write("".join("%X|%s\n" % (cp, p) for cp, p in sorted(cells.items())))
    with open(os.path.join(HERE, "_vk.txt"), "w", encoding="utf-8") as fh:
        fh.write("".join("%X|%s|%s\n" % (cp, svg("U_%X" % cp), w / h) for cp, (w, h) in sorted(keys.CELLS.items())))
    jobs = ["atlas|%s/icon/usericon|%d|%s/_user.txt" % (out, SIZE, HERE), "atlas|%s/icon/vkicon|%d|%s/_vk.txt" % (out, KEY, HERE)]
    pics = {"efx/battleui/w_%s.png" % n: ("B_" + n, 96) for n in list(marks.WEAK) + ["crystal", "unknown"]}
    pics.update({"efx/battleui/shield.png": ("B_shield", 96), "efx/battleui/gem_on.png": ("B_gem_on", 64), "efx/battleui/gem_off.png": ("B_gem_off", 64), "efx/rt/side_story_question.png": ("B_question", 140)})
    pics.update({"efx/rt/clock_%s.png" % n: ("B_clock_" + n, 128) for n in ("dawn", "day", "dusk", "night")})
    for name, (n, size) in pics.items():
        jobs.append("png|%s|%s/%s|%d|0" % (svg(n), out, name, size))
    for name in list(pics) + ["icon/%s.%s" % (a, b) for a in ("usericon", "vkicon", "deficon") for b in ("bin", "json")]:
        src, dst = os.path.join(PROJ, "resource", name), os.path.join(WORK, "icons_in", "resource", name)
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)
    if build.forge([j.replace("\\", "/") for j in jobs]):
        raise SystemExit("svg_forge failed")
    for t in ("_user.txt", "_vk.txt"):
        os.remove(os.path.join(HERE, t))
    show = {k: of[k] for k in own if re.fullmatch(r"[WAIJ]\d{3}", k)}
    show.update({k: of[emblems.tname(t)] for k, t in emblems.SKILL.items()})
    rows = ["//\tWhich icon of resource/icon/usericon each entry of the data shows (made by tools/svg/bake_icons.py; RokuganIcons.sk).",
            "//\t\"id codepoint\" pairs; the elements in the order of type.json's elem.", "::RokuganIconData <- {"]
    for a, nm in (("W", "weapon"), ("A", "armor"), ("I", "item"), ("J", "job"), ("S", "skill")):
        q = ["%s %X" % (k[1:], v) for k, v in sorted(show.items()) if k[0] == a]
        rows.append("\t%s = [" % nm)
        rows += ['\t\t"%s",' % " ".join(q[i:i + 16]) for i in range(0, len(q), 16)]
        rows.append("\t],")
    elem = [e["name"].lower() for e in load("type")["elem"]]
    rows += ['\telem = "%s",' % " ".join("%X" % of["B_" + e] for e in elem), "}", ""]
    with open(os.path.join(PROJ, "plugin", "rokugan", "RokuganIconData.sk"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(rows))
    print(len(cells), "icons,", len(keys.CELLS), "keys,", len(pics), "pictures;", len(show), "entries of the data")


if __name__ == "__main__":
    main()
