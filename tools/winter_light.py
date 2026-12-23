"""Snow looked beige: the field light has an orange sun (255, 220, 176). Adds the light "rt_hd2d_snow" (the same scene, a
white winter sun, less glow) and gives it to the snow maps; also the snowy far view for M430, which showed green
farmland. Safe to re-run; run it again after a gen_maps or gen_render rebuild.

../venv/Scripts/python -X utf8 -E tools/winter_light.py [--check]"""
import copy
import json
from pathlib import Path
import sys

P = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
MAPS = "M140 M141 M254 M282 M283 M284 M285 M287 M422 M430 M431 M432 M433 M434 M435 M473 M650 M795".split()
VIEW = {"M430": "M431"}


def rgba(r, g, b, a=255):
    v = r << 24 | g << 16 | b << 8 | a
    return v - (1 << 32) if v >= 1 << 31 else v


def main():
    check, out = "--check" in sys.argv, []
    rp, mp = P / "resource/renderset.json", P / "data/map.json"
    rs, m = json.loads(rp.read_text(encoding="utf8")), json.loads(mp.read_text(encoding="utf8"))
    L = rs["rendersets"]
    s = copy.deepcopy(next(x for x in L if x["id"] == "rt_hd2d_field"))
    s["id"], s["name"] = "rt_hd2d_snow", {"en": "HD-2D Snow (Rokugan)", "ja": "HD-2D Snow (Rokugan)"}
    s["envlights"][0].update(color=rgba(255, 249, 240), scolor=rgba(255, 249, 240), power=1480)
    s["postfx"].update(bloompow=.1, bloomthrs=.95)
    old = next((x for x in L if x["id"] == s["id"]), None)
    if old != s:
        out.append("light")
        L[:] = [x for x in L if x is not old] + [s]
    for k in MAPS:
        view = "/resource/mapbg/%s.webp" % VIEW[k] if k in VIEW else m[k]["bg"]["tex"]
        if (m[k]["rsetid"], m[k]["bg"]["tex"]) != (s["id"], view):
            m[k]["rsetid"], m[k]["bg"]["tex"] = s["id"], view
            out.append(k)
    if out and not check:
        rp.write_text(json.dumps(rs, ensure_ascii=False, separators=(",", ":")), encoding="utf8", newline="")
        mp.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf8", newline="")
    print(("would change " if check else "changed ") + " ".join(out) if out else "winter light is up to date")
    return bool(out and check)


if __name__ == "__main__":
    sys.exit(main())
