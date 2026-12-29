"""Togashi Yosai's lesson at New Game (user 2026-12-23): everything RokuganTutorial.sk plays on.

    ../venv/Scripts/python -X utf8 -E tools/build_tutorial.py [--check]

- M098, the practice village: Pleasant Eaves (M202) with its scenery and edges, and only the lesson's people in it.
- M097, the practice road: the road west (M201), with the Straw Samurai (a kakashi) standing on it.
- E186, the Straw Samurai: hates the katana, hits like straw. Its fight is group 1 of M097.
- M099, the prologue: "Begin the story" / "First, a lesson with Togashi Yosai", once per new game.
- resource/efx/tutorial/ring.png, the glowing circle.
Safe to run again: it rewrites its own maps and rows and touches nothing else.
"""
import json
import shutil
import sys
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
CHECK = "--check" in sys.argv
changed = []


def load(path):
    raw = path.read_bytes()
    return raw, json.loads(raw)


def store(path, raw, data):
    """Write in the file's own style."""
    for kw in (dict(indent=2), dict(indent=1), dict(indent=4), dict(indent="\t"), dict(separators=(",", ":")), dict(),
               dict(indent=2, sort_keys=True), dict(sort_keys=True, separators=(",", ":"))):
        for esc in (False, True):
            for tail in ("", "\n"):
                if (json.dumps(json.loads(raw), ensure_ascii=esc, **kw) + tail).encode("utf8") == raw.replace(b"\r\n", b"\n"):
                    out = (json.dumps(data, ensure_ascii=esc, **kw) + tail).encode("utf8")
                    if b"\r\n" in raw:
                        out = out.replace(b"\n", b"\r\n")
                    put(path, out)
                    return
    raise SystemExit("unknown JSON style: %s" % path)


def put(path, out):
    if path.exists() and path.read_bytes() == out:
        return
    changed.append(path.name)
    if not CHECK:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(out)


def say(name, text, **kw):
    return {"cmd": "cmd_showmsg", **kw, "key": "message_talk", "name": name, "text": text, "uiclose": 2}


def script(code):
    return {"cmd": "cmd_script", "code": code, "desc": "SCRIPT"}


def person(n, mdl, x, z, face, cmds, reqs0=None, **kw):
    e = {"col": 0, "flags": 1, "mdlid": mdl, "name": "*custom-%d" % n, "page": [{
        "ani": {"id": "stand"}, "cmdblock": cmds, "memo": "", "moveaction": "stop", "movespd": 4, "pararun": False,
        "reqs": None, "standani": None, "trigger": 2}], "pos": [x, 4, z, face], "role": "custom", "spawndist": 5}
    if reqs0:
        e["reqs0"] = reqs0
    e.update(kw)
    return e


def yosai(n, x, z):
    return {"col": 0, "flags": 1, "gap": 1.8, "lead": None, "mdlid": "EP309", "moveaction": "rt_follow", "movespd": 4,
            "msg": "", "name": "*villager-%d" % n, "pop": None, "pos": [x, 4, z, 2], "role": "villager", "spawndist": 5,
            "standani": None}


FARMER = "Farmer Daigo"
FARMER_LINES = ["Road's that way. Rain's coming. And that monk still owes me a hat."]
RONIN_LINES = ["A goose. I lost to a goose.", "Fine. One day, no charge. If anybody asks, it was a very large goose."]


def maps(mj):
    hired = [{"lvar": "G293", "op": "!=", "rvar": 12}]
    a = json.loads(json.dumps({k: v for k, v in mj["M202"].items() if k != "event"}))
    a.update(name="Yosai's Lesson", encount=[], encntrate=0.0)
    a["event"] = {
        "#1#": yosai(1, 51, 28),
        "#2#": person(2, "EP463", 57, 25, 2, [say(FARMER, FARMER_LINES[0]), script("::Rokugan.tutorialDid( \"talked\");")]),
        "#3#": person(3, "EP473", 43, 24, 2, [
            say("Ronin Yojimbo", RONIN_LINES[0]), say("Ronin Yojimbo", RONIN_LINES[1]),
            {"cmd": "cmd_compute", "lvar": "G293", "op": "=", "rvar": 12},
            {"cmd": "cmd_compute", "lvar": "G294", "op": "=", "rvar": 3},
            script("::Rokugan.tutorialDid( \"hired\");")], hired),
        "#4#": {**json.loads(json.dumps(mj["M202"]["event"]["#149#"])), "dest": {"evid": 1, "mapid": "M097"}, "name": "*portal-4"},
    }
    b = json.loads(json.dumps({k: v for k, v in mj["M201"].items() if k != "event"}))
    b.update(name="Yosai's Lesson: the road", encntrate=0.0)
    b["encount"] = [{"area": "GgAIAAj/AAAA/wAAAP8AAAD/AAAA/QAAAP8AAAD/AAAA/wAAAA==", "bgmid": "MU104",
                     "enemies": [{"id": "E186", "x": -0.4, "z": 0.0}], "escape": False, "filterbits": 127, "gid": 1,
                     "mapid": "M821", "name": "The Straw Samurai", "rate": 1}]
    landing = json.loads(json.dumps(mj["M202"]["event"]["#1#"]))
    landing.update(name="*portal-1", pos=[164, 4, 20, 3])
    fight = {"col": 0, "flags": 1, "mdl": {"r": [0, 1.0, 0, 2.2, 3.0, 2.2]}, "mdlid": "CE000", "name": "*custom-3",
             "page": [{"ani": {"id": "stand"}, "cmdblock": [
                 {"bgmid": None, "cmd": "cmd_battle1", "gid": 1, "keeprset": False, "losefunc": 1, "mapid": "M097"},
                 script("::Rokugan.tutorialDid( \"fought\");")],
                 "memo": "", "moveaction": "stop", "movespd": 4, "pararun": False, "reqs": None, "standani": None,
                 "trigger": 5}],
             "pos": [144, 4, 20, 2], "role": "custom", "spawndist": 5}
    b["event"] = {"#1#": landing, "#2#": yosai(2, 166, 20), "#3#": fight}
    mj["M098"], mj["M097"] = a, b
    # the question, right after the prologue's own once-flag
    block = mj["M099"]["event"]["#9#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
    block[:] = [c for c in block if "tutorial" not in json.dumps(c)]
    at = next(i for i, c in enumerate(block) if c.get("lvar") == "G331") + 1
    ask = {"cmd": "cmd_if", "cmdblocks": [[
        say("", "Rokugan is waiting."),
        {"backenable": False, "cmd": "cmd_choices", "cmdblocks": [[], [
            script("::Rokugan.tutorialBegin();"),
            {"cmd": "cmd_mapmove", "dest": {"mapid": "M098", "pos": [24.0, None, 10.75, 0.0]}, "remap": True, "wipe": 1},
            {"cmd": "cmd_wait", "time": 600000}]],
         "pos": {"left": 400, "right": 400, "y": 380},
         "text0": "Begin the story", "text1": "First, a lesson with Togashi Yosai"}]],
        "reqs": [{"lvar": "W", "op": "==", "rvar": True}], "memo": "tutorial"}
    block[at:at] = [script("W = ::Rokugan.tutorialAsk();"), ask]


def enemy(ej):
    e = json.loads(json.dumps(ej["E300"]))
    e.update(name="Straw Samurai", desc="Togashi Yosai's finest work: a rake, a hat, and a grudge.", LV=1, RES=2, MAXHP=4000,
             PATK=6, MATK=1, AGI=1, exp=0, jxp=0, money=0, option=[{"EDR.0": -50, "EDR.6": -50, "opttype": "opt_elemdef"}])
    ej["E186"] = e


def ring():
    import io
    import numpy as np
    from PIL import Image
    n = 256
    y, x = np.mgrid[0:n, 0:n]
    r = np.hypot(x - n / 2 + .5, y - n / 2 + .5) / (n / 2)
    line = np.exp(-((r - .80) / .028) ** 2)
    halo = .55 * np.exp(-((r - .80) / .085) ** 2)
    a = np.clip(line + halo, 0, 1) * (r < 1)
    hot = np.clip(line, 0, 1)[..., None]
    rgb = np.array([255, 190, 60]) * (1 - hot) + np.array([255, 246, 205]) * hot
    out = io.BytesIO()
    Image.fromarray(np.uint8(np.dstack([rgb, a * 255]))).save(out, "PNG", optimize=True)
    return out.getvalue()


def main():
    raw, mj = load(P / "data/map.json")
    maps(mj)
    store(P / "data/map.json", raw, mj)
    raw, ej = load(P / "data/enemy.json")
    enemy(ej)
    store(P / "data/enemy.json", raw, ej)
    env = P / "resource/native_environment"
    raw, ix = load(env / "index.json")
    ix["M098"], ix["M097"] = json.loads(json.dumps(ix["M202"])), json.loads(json.dumps(ix["M201"]))
    ix["M097"]["placements"].append(["cakon_kakashi_indigo", 72.0, 2.0, 10.0, 1.5, 3.1416, 0.0])
    store(env / "index.json", raw, ix)
    raw, bo = load(env / "borders.json")
    bo["M098"], bo["M097"] = bo["M202"], bo["M201"]
    store(env / "borders.json", raw, bo)
    for a, b in (("M202", "M098"), ("M201", "M097")):
        put(P / ("data/mapdata/%s.bw" % b), (P / ("data/mapdata/%s.bw" % a)).read_bytes())
    put(P / "resource/efx/tutorial/ring.png", ring())
    print("changed:" if changed else "up to date", ", ".join(changed))
    if CHECK and changed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
