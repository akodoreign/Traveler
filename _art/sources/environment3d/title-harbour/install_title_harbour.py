"""Install the title harbour (M000) built by build_title_harbour.py into the live project, with an undo receipt.

    C:/AI/comfy-3d/venv/Scripts/python.exe -E install_title_harbour.py [--files] [--preset] [--row] [--map] [--all]

--files   copy the staged models and textures to resource/native_environment, the backdrop to resource/mapbg
--preset  add or replace the render preset rt_title_harbour_dusk in resource/renderset.json (same compact format)
--row     set ONLY the M000 row of resource/native_environment/index.json (re-read right before writing; written in
          the committed format: json.dumps(index, indent=2, ensure_ascii=False), no trailing newline)
--map     targeted in-place text edits of M000 in data/map.json (backdrop, preset, cloud weather, camera marker, the
          autoexec page's camera motion); verifies that every other map parses unchanged
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
PROJ = REPO / "_tools/rpgcobo-tool/project"
LIVE = PROJ / "resource/native_environment"
STAGE = HERE / "stage"
RECEIPTS = HERE / "receipts"
RECEIPTS.mkdir(exist_ok=True)
STAMP = time.strftime("%Y%m%d-%H%M%S")
BACKDROP = "/resource/mapbg/title_harbour_dusk.webp"
PRESET_ID = "rt_title_harbour_dusk"


def rgba(r, g, b, a=255):
    v = (r << 24) | (g << 16) | (b << 8) | a
    return v - (1 << 32) if v >= 1 << 31 else v


# The dusk light: a low golden sun from the west-south-west, violet sky fill, a warm haze that thickens with
# distance (no depth-of-field blur: deep focus, not a miniature).
PRESET = {
    "envlights": [{
        "color": rgba(255, 210, 156), "head": -90, "pitch": 24, "power": 2500,
        "shadow": {"shadowdens": .62, "shadowfar": 700.0, "shadowray": 700.0, "shadowreso": 2048, "shadowsoft": .3,
                   "shadowtype": 2},
        "type": 1, "scolor": rgba(255, 210, 156)}],
    "exposure": {"autoexposure": False, "ev100": 9.1, "evrange": [-4.0, 14.0]},
    "fog": {"type": 3, "color": rgba(236, 186, 144, 180), "density": .0012, "zoffs": 220.0, "yplane": 0.0,
            "yfalloff": .006},
    "ibl": {"iblcolor": rgba(196, 206, 242), "ibldiff": 460, "ibldir": 0, "iblspec": 70,
            "ibltex": "/resource/ibltex/traveler_clear_coast_ibl.ktx"},
    "id": PRESET_ID,
    "lock": False,
    "name": {"en": "Title harbour dusk", "ja": "Title harbour dusk"},
    "postfx": {"bloomblur": 3.4, "bloompow": .2, "bloomthrs": .88, "dofblur": 0.0, "dofrange": 900.0, "dofz": 600.0},
    "renderpass": 2,
    "ss": {"aobias": .5, "aoexp": 1.1, "aopow": .7, "aoradius": 3.0, "gipow": 1.0, "gitype": 0},
}

# Map-side settings of M000.
WEATHER_CLOUD = {"cloudcol": rgba(206, 188, 200), "dens": .38, "scale": 520, "smooth": .22, "spd": [.012, .006],
           "type": "cloud"}
WEATHER = {"type": None}
MARKER = {"col": 0, "flags": 1, "fovy": 40, "hpb": [12, 23, 0], "name": "*camera-1", "pos": [-16, 0, 204, 2],
          "type": "camera", "viewport": 196.0, "yoffs": 0.0}
# The autoexec page's camera: a slow reveal, then three gentle mirror-repeat drifts (playtype 2, ease in-out) with
# unrelated periods, so the view over the bay never visibly repeats and never stops.
CAMMOTS = [
    {"cmd": "cmd_cammot", "easing": 1, "hpb": [-14, -9, 0], "playtype": 1, "pos": [0.0, 0.0, -40.0], "time": 14000,
     "type": 1, "zoom": 0},
    {"cmd": "cmd_cammot", "easing": 3, "hpb": [17, 0, 0], "playtype": 2, "pos": [0.0, 0.0, 0.0], "time": 30000,
     "type": 1, "zoom": 0},
    {"cmd": "cmd_cammot", "easing": 3, "hpb": [0, 0, 0], "playtype": 2, "pos": [-26.0, 0.0, 16.0], "time": 26000,
     "type": 1, "zoom": 0},
    {"cmd": "cmd_cammot", "easing": 3, "hpb": [0, 4, 0], "playtype": 2, "pos": [0.0, 0.0, 0.0], "time": 21000,
     "type": 1, "zoom": -10},
]


def atomic_write(path, data):
    tmp = path.with_suffix(path.suffix + ".thtmp")
    for _ in range(40):
        try:
            tmp.write_bytes(data)
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(.5)
    raise RuntimeError(f"{path} stayed locked")


def install_files(receipt):
    files = json.loads((STAGE / "files.json").read_text())
    done = {}
    for rel in files:
        src = STAGE / rel
        dst = LIVE / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        done[f"resource/native_environment/{rel}"] = sha256(dst.read_bytes()).hexdigest()
    bg = PROJ / BACKDROP.lstrip("/")
    shutil.copyfile(STAGE / "mapbg_title_harbour_dusk.webp", bg)
    done[BACKDROP.lstrip("/")] = sha256(bg.read_bytes()).hexdigest()
    receipt["files"] = done
    print("files:", len(done))


def install_preset(receipt):
    path = PROJ / "resource/renderset.json"
    raw = path.read_bytes()
    data = json.loads(raw)
    assert json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n" == raw, "format drift"
    sets = data["rendersets"]
    before = next((r for r in sets if r["id"] == PRESET_ID), None)
    if before:
        sets[sets.index(before)] = PRESET
    else:
        sets.append(PRESET)
    atomic_write(path, json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n")
    receipt["preset_before"] = before
    print("preset", PRESET_ID, "replaced" if before else "added")


def install_row(receipt):
    row = json.loads((STAGE / "row_M000.json").read_text(encoding="utf-8"))
    path = LIVE / "index.json"
    for _ in range(40):
        try:
            index = json.loads(path.read_bytes())                      # re-read right before writing
            receipt["row_before"] = index.get("M000")
            index["M000"] = row
            atomic_write(path, json.dumps(index, indent=2, ensure_ascii=False).encode("utf-8"))
            break
        except (PermissionError, json.JSONDecodeError):
            time.sleep(.5)
    check = json.loads(path.read_bytes())
    assert check["M000"] == row
    print("index row M000:", len(row["placements"]), "placements,", len(row["boats"]), "boats")


def dump(obj, base):
    text = json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True)
    return text.replace("\n", "\n" + " " * base)


def install_map(receipt):
    path = PROJ / "data/map.json"
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    before = json.loads(text)
    start = text.index('\n  "M000": {\n')
    end = text.index("\n  }", start + 10)
    block = text[start:end]
    receipt["map_M000_block_before"] = block
    m = before["M000"]
    new = block
    edits = [
        ('"bg": ' + dump(m["bg"], 4), '"bg": ' + dump({"tex": BACKDROP, "type": "tex"}, 4)),
        ('"rsetid": ' + json.dumps(m["rsetid"]), '"rsetid": ' + json.dumps(PRESET_ID)),
        ('"weather": ' + dump(m["weather"], 4), '"weather": ' + dump(WEATHER, 4)),
        ('"#2000001#": ' + dump(m["marker"]["#2000001#"], 6), '"#2000001#": ' + dump(MARKER, 6)),
    ]
    page = m["event"]["#1000001#"]["page"][0]["cmdblock"]
    mots = [c for c in page if c["cmd"] == "cmd_cammot"]
    assert len(mots) >= 1
    first = page.index(mots[0])
    old_text = ",\n              ".join(dump(c, 14) for c in mots)
    assert all(page[first + k] is mots[k] for k in range(len(mots))), "camera motions are not consecutive"
    edits.append((old_text, ",\n              ".join(dump(c, 14) for c in CAMMOTS)))
    for a, b in edits:
        assert new.count(a) == 1, ("not found once", a[:80])
        new = new.replace(a, b)
    text2 = text[:start] + new + text[end:]
    after = json.loads(text2)
    expect = json.loads(json.dumps(m))
    expect["bg"] = {"tex": BACKDROP, "type": "tex"}
    expect["rsetid"] = PRESET_ID
    expect["weather"] = WEATHER
    expect["marker"]["#2000001#"] = MARKER
    cb = expect["event"]["#1000001#"]["page"][0]["cmdblock"]
    expect["event"]["#1000001#"]["page"][0]["cmdblock"] = cb[:first] + CAMMOTS + cb[first + len(mots):]
    assert after["M000"] == expect, "M000 edit mismatch"
    assert set(after) == set(before)
    changed = [k for k in before if k != "M000" and before[k] != after[k]]
    assert not changed, changed
    # the file must not have moved under us
    assert path.read_bytes() == raw, "map.json changed while editing: rerun"
    atomic_write(path, text2.encode("utf-8"))
    receipt["map_M000_block_after"] = new
    print("map.json M000 edited; other", len(before) - 1, "maps verified unchanged")


def main():
    args = sys.argv[1:]
    every = "--all" in args
    receipt = {"stamp": STAMP}
    if every or "--files" in args:
        install_files(receipt)
    if every or "--preset" in args:
        install_preset(receipt)
    if every or "--row" in args:
        install_row(receipt)
    if every or "--map" in args:
        install_map(receipt)
    (RECEIPTS / f"install-{STAMP}.json").write_text(json.dumps(receipt, indent=1, ensure_ascii=False), encoding="utf-8")
    print("receipt", RECEIPTS / f"install-{STAMP}.json")


if __name__ == "__main__":
    main()
