"""New bodies and pictures for every beast, oni, goblin and ghost (C++: tools/cpp/creature_forge.cpp; build: tools/cpp/build.bat).

    python -X utf8 -E tools/creature_forge.py extract              the released models -> E:/TravelerStage/remaster/creatures_in (once, the source for good)
    python -X utf8 -E tools/creature_forge.py fit [EP110 ...]      evens out the ties to the bones where a skin tears in some pose -> creatures_mid
    python -X utf8 -E tools/creature_forge.py run [EP110 ...]      paints them -> remaster/out  (human_remaster.py try native_foe / route_repack.py append)
    python -X utf8 -E tools/creature_forge.py sheet NAME EP110,EP100 [--views 35,90] [--clip walk@.5] [--old] [--face] [--mats] [--cols 4] [--size 480]
                                                                   pictures without the game: _art/preview/studio/NAME.png

What every creature is made of stands in tools/creature_recipes.py.
"""
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402

WORK = Path("E:/TravelerStage/remaster")
IN, MID, OUT, TMP = WORK / "creatures_in", WORK / "creatures_mid", WORK / "out", WORK / "creatures_tmp"
FOE = "resource/native_foe"
EXE = HERE / "cpp/bin"
OTHERS = {"horse_bay": "resource/native_steed", "horse_dun": "resource/native_steed", "horse_gold": "resource/native_steed",
          "tattoo_dragon": "resource/native_effects/tattoo_dragon",
          "EP2690_resin": "resource/native_foe"}       # animals that are not foes

SKINS = {"EP351": "ep351_squeak", "EP354": "ep354_young_nezumi", "EP357": "ep357_stichkik"}       # other colours on the ratling's body: a picture only


def home(key):
    return OTHERS.get(key, FOE)


def index():
    return hf.table("native_foe/index.json")


def keys():
    return [k for k, v in index().items() if not v.get("human")]


def extract():
    known, n = index(), 0
    for name in sorted(hf.packs()[1]):
        key = name.split("/")[-1].split(".")[0]
        if not name.startswith((FOE + "/", "resource/native_effects/tattoo")) or known.get(key, {}).get("human"):
            continue                                                    # (people among the foes are put together from native_human)
        if re.search(r"/ep\d+_skin", name) and known.get(key.split("_")[0].upper(), {}).get("human"):
            continue
        file = IN / name
        if not file.exists():
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(hf.read(name))
            n += 1
    for key in OTHERS:
        for file in (hf.PROJECT / OTHERS[key]).glob("**/horse*"):
            out = IN / OTHERS[key] / file.relative_to(hf.PROJECT / OTHERS[key])
            if not out.exists():
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(file.read_bytes())
                n += 1
    for key in ("EP2690_resin",):
        texts_ = hf.read(f"{OTHERS[key]}/{key}.pm").decode("utf8")
        for name in [f"{key}.pm"] + re.findall(r'"([^"]+\.(?:mdl|png|webp))"', texts_):
            out = IN / OTHERS[key] / name
            if not out.exists():
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(hf.read(f"{OTHERS[key]}/{name}"))
                n += 1
    print(n, "files kept")


def clips(key):
    if key in index():
        return index()[key]["animap"]
    if key.startswith("horse"):
        return [{"id": n, "st": a, "en": b} for n, a, b in (("stand", 0, 59), ("walk", 60, 89), ("canter", 90, 107), ("gallop", 108, 121), ("rear", 122, 170), ("jump", 171, 201))]
    return [{"id": "stand", "st": 0, "en": 0}]


def picture(key):
    """The colour picture a model's .pm names."""
    key = "EP101" if key in SKINS else key
    text = (IN / home(key) / f"{key}.pm").read_text(encoding="utf8")
    found = re.search(r'texture0 = "tex/([^"]+)"', text)
    return found[1]


def body_file(key):
    """The body the work starts from: a rebuilt or refitted one wins over the game's old one."""
    key = "EP101" if key in SKINS else key
    mid = MID / home(key) / f"{key}.mdl"
    return mid if mid.exists() else IN / home(key) / f"{key}.mdl"


def colour_file(key):
    mid = MID / home(key) / "tex" / picture(key)
    return mid if mid.exists() else IN / home(key) / "tex" / picture(key)


def motion(key):
    import motfile
    return motfile.load(IN / home(key) / ("horse.mot" if key.startswith("horse") else f"{key}.mot"))["parts"]


def write_poses(key):
    """Bones' names and, for every pose, the matrix from the resting body into the pose (as garment_fit.cpp reads them)."""
    file = TMP / f"{key}.poses"
    parts = motion(key)
    count = max(len(p["keys"]) for p in parts)
    inverse = [np.linalg.inv(p["bind"]) for p in parts]
    rows = []
    for i in range(count):
        done = {}
        for p, inv in zip(parts, inverse):
            m = hf.matrix(p["keys"][min(i, len(p["keys"]) - 1)])
            if p["parent"] >= 0:
                m = m @ done[p["parent"]]
            done[p["id"]] = m
            rows.append((inv @ m)[:, :3].astype("<f4").tobytes())
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(struct.pack("<i", len(parts)) + b"".join(p["name"].encode()[:31].ljust(32, b"\0") for p in parts) + struct.pack("<i", count) + b"".join(rows))
    return file


def fit(names):
    """Skin that tears in motion: tools/cpp/creature_tie.cpp evens out its ties to the bones; the work goes on from that body."""
    for key in names:
        if key in SKINS or key == "EP2690_resin" or "sculpt" in (recipe(key) or {}):
            continue
        out = MID / home(key) / f"{key}.mdl"
        out.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run([str(EXE / "creature_tie.exe"), str(out if key.startswith("horse") else IN / home(key) / f"{key}.mdl"), str(write_poses(key)), str(TMP / f"{key}.tied.mdl"), "4"], capture_output=True, text=True)
        print(key, r.stdout.strip(), r.stderr.strip(), r.returncode or "", flush=True)
        if not r.returncode:
            (TMP / f"{key}.tied.mdl").replace(out)


def shape(key, source=None):
    """Points, bones and the middle of the head of the resting body."""
    model = hf.Mesh((source or body_file(key)).read_bytes())
    points, weights = model.points[:, :3], model.weights()
    head = points[weights[:, model.bones.index("head")] > .6] if "head" in model.bones else points[points[:, 1] > np.percentile(points[:, 1], 85)]
    if len(head) < 20:
        head = points
    return points, (head.min(0) + head.max(0)) / 2, head


def recipe(key):
    import creature_recipes as cr
    r = cr.RECIPES.get(key)
    while isinstance(r, str):                                           # the same body with other bones
        r = cr.RECIPES.get(r)
    return r


PLACE = re.compile(r"@(-?\d+)([fu]?):(\d+),(\d+)")
SHEET = re.compile(r"@(\d+),(\d+)")


def plain_place(m):
    """@X,Y = a point of the labelling sheets (8 creatures of 480 pixels, bodies from 35 degrees above, faces from 20 degrees below)."""
    x, y = int(m[1]) % 480, int(m[2])
    return f"@{'20f' if y >= 960 else '35'}:{round(x / .48)},{round(y % 480 / .48)}"


def places(key, lines):
    """Recipes point at places in the sheets: @35:310,250 = view from 35 degrees, thousandths of the picture; f = the face. Sizes of eyes, glows
    and at=PLACE:SIZE are in pixels of a 480 pixel sheet."""
    file = TMP / "places.json"
    known = json.loads(file.read_text()) if file.exists() else {}
    lines = [SHEET.sub(plain_place, t) for t in lines]
    wanted = {m[0] for text in lines for m in PLACE.finditer(text)}
    todo = [w for w in sorted(wanted) if f"{key}{w}" not in known]
    if todo:
        jobs = []
        for w in todo:
            yaw, face, x, y = PLACE.match(w).groups()
            v = views(key, [float(yaw)], old=True, face=bool(face), pitch=-12 if face == "u" else 8)[0].split()
            jobs.append(" ".join(["pick", key + w, v[1], v[2], *v[5:11], str(int(x) / 1000), str(int(y) / 1000)]))
        for line in forge(jobs, "pick", False).splitlines():
            a = line.split()
            if a[0] != "PICK" or len(a) < 6:
                print("not on the body:", line)
                continue
            known[a[1]] = a[2:]
        file.write_text(json.dumps(known))
    grain = {f: float(views(key, [0], old=True, face=bool(f))[0].split()[10]) / 480 for f in ("", "f", "u")}
    out = []
    for text in lines:
        if any(key + m[0] not in known for m in PLACE.finditer(text)):
            print("left out:", key, text)
            continue
        text = re.sub(r"at=(@-?\d+([fu]?):\d+,\d+):([\d.]+)", lambda m: f"at={','.join(known[key + m[1]][:3])},{float(m[3]) * grain[m[2]]:.2f}", text)
        if text.startswith(("eye", "glow")):
            m = PLACE.search(text)
            text = re.sub(r"(@\S+) ([\d.]+)", lambda q: f"{' '.join(known[key + q[1]][:3])} {float(q[2]) * grain[m[2]]:.3f}", text)
        out.append(PLACE.sub(lambda m: known[key + m[0]][3], text))
    return out


def texts(key):
    """Names of the four results."""
    low = key.lower()
    return f"{key}.mdl", f"tex/{low}_forge_srgb.webp", f"tex/{low}_forge_normal.webp", f"tex/{low}_forge_matter.webp"


def loose(name):
    """The C++ painter writes PNG here; the game gets WebP (a tenth of the size)."""
    return TMP / Path(name).with_suffix(".png").name


def pack(key):
    from PIL import Image
    for name in texts(key)[1:]:
        im = Image.open(loose(name))
        im.save(OUT / home(key) / name, quality=92 if "normal" in name else 90, method=4, exact=True)


def block(key, debug=False):
    r = recipe(key)
    points, head, _ = shape(key)
    root = OUT / home(key)
    names = texts(key)
    (root / "tex").mkdir(parents=True, exist_ok=True)
    size = float(np.ptp(points, axis=0).max())
    lines = [f"creature {key}", f"in {body_file(key)} {colour_file(key)}",
             "out " + " ".join(str(root / n if n.endswith(".mdl") and key not in SKINS else loose(n)) for n in names), f"set detail {r.get('detail', size / 80):.3f}", f"set longest {.8 * size / 80 * r.get('longest', 1):.3f}"]
    lines += [f"set {k} {r[k]}" for k in ("mid", "sat", "contrast", "relief", "size", "even") if k in r]
    if "sculpt" in r:
        lines.append(f"sculpt {r['sculpt']}")
    f = r.get("flow", ())
    lines.append("flow " + " ".join(f"{v:.2f}" for v in (f[:3] if len(f) >= 3 else head)) + f" {f[3] if len(f) > 3 else f[0] if len(f) == 1 else .6}")
    lines += places(key, ["mat " + m for m in r["mats"]] + ["eye " + e for e in r.get("eyes", [])] + ["glow " + g for g in r.get("glows", [])])
    if debug:
        lines.append(f"debug {TMP / (key + '_mats.mdl')}")
    return "\n".join(lines + ["end"])


def write_pm(key):
    r = recipe(key)
    text = (IN / home(key) / f"{key}.pm").read_text(encoding="utf8").replace("\r", "")
    names = texts(key)
    head = text[:text.index("material")]
    head = re.sub(r'modeldata = "[^"]+"', f'modeldata = "{names[0]}"', head)
    glow = int(r.get("glow", 60))
    (OUT / home(key) / f"{key}.pm").write_text(head + f"""material = [
	{{
		name = "creature"
		tec = "pbr.basic"
		mtype = 3
		basecol = 0xffffffff
		rough = 1.000000
		metal = 1.000000
		mparam = 0xff{glow:02x}0000
		texmap = 0x02030405
		texture0 = "{names[1]}"
		texture1 = "{names[2]}"
		texture2 = "{names[3]}"
	}}
]
}}
""", encoding="utf8", newline="\n")


def forge(jobs, name="jobs", say=True):
    TMP.mkdir(parents=True, exist_ok=True)
    file = TMP / f"{name}.txt"
    file.write_text("\n".join(jobs), encoding="utf8")
    r = subprocess.run([str(EXE / "creature_forge.exe"), str(file), "4"], capture_output=True, text=True)
    if say:
        print(r.stdout.strip(), r.stderr.strip(), flush=True)
    return r.stdout


def run(names):
    for key in names:
        if key in SKINS:
            from PIL import Image
            forge([block(key)], "run")
            Image.open(loose(texts(key)[1])).resize((2048, 2048), Image.LANCZOS).save(OUT / FOE / "tex" / f"{SKINS[key]}_srgb.webp", quality=90, method=4)
        elif recipe(key):
            forge([block(key, True)], "run")
            write_pm(key)
            pack(key)


def option(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def views(key, yaws, old=False, face=False, clip=None, plain=None, pitch=None):
    points, head, held = shape(key)
    lo, hi = points.min(0), points.max(0)
    middle, zoom = (lo + hi) / 2, float(max(hi[1] - lo[1], np.linalg.norm((hi - lo)[[0, 2]]) * .8)) * 1.12
    if face:
        middle, zoom = head, float(np.ptp(held, axis=0).max()) * float(option("--zoom", 1.15))
    if option("--at"):
        middle = [float(v) for v in option("--at").split(",")]
    root = OUT / home(key)
    files = [str(body_file(key)), str(colour_file(key)), "-", "-"] if old else [str(root / n if n.endswith('.mdl') and key not in SKINS else loose(n)) for n in texts(key)]
    if plain:
        files = [str(plain), "-", "-", "-"]
    pose, frame = "-", 0
    if clip:
        name, at = (clip.split("@") + ["0.5"])[:2]
        spec = {c["id"]: c for c in clips(key)}.get(name)
        if spec:
            pose, frame = write_poses(key), 0
            part = motion(key)[0]
            fine = len(part["keys"]) / max(1, max(c["en"] for c in clips(key)) + 1)
            frame = int(round((spec["st"] + (spec["en"] - spec["st"]) * float(at)) * max(1, round(fine))))
    return [f"view {' '.join(files)} {y} {pitch if pitch is not None else option("--pitch", 8)} {middle[0]:.2f} {middle[1]:.2f} {middle[2]:.2f} {zoom:.2f} {pose} {frame}" + (" plain" if plain else "") for y in yaws]


def sheet(name, names):
    from PIL import Image, ImageDraw
    yaws = [float(v) for v in option("--views", "35").split(",")]
    clips = option("--clip", "").split(",") if "--clip" in sys.argv else [None]
    size, cols = int(option("--size", 480)), int(option("--cols", 4))
    rows, labels = [], []
    for key in names:
        for clip in clips:
            got = views(key, yaws, "--old" in sys.argv, "--face" in sys.argv, clip, TMP / f"{key}_mats.mdl" if "--mats" in sys.argv else None)
            rows += got
            labels += [f"{key} {clip or ''}"] * len(got)
    out = HERE.parent / "_art/preview/studio" / f"{name}.png"
    forge([f"draw {out} {size} {size} {cols}"] + rows + ["end"], "sheet")
    im = Image.open(out).convert("RGB")
    d = ImageDraw.Draw(im)
    for i, t in enumerate(labels):
        d.text((i % cols * size + 5, i // cols * size + 4), t, fill=(255, 255, 90))
    im.save(out)


def cluster(names):
    """The main colours of each creature, painted over it: the base of its recipe."""
    jobs = [f"cluster {body_file(k)} {colour_file(k)} {option('--k', 6)} {TMP / (k + '_mats.mdl')}" for k in names]
    print(forge(jobs, "cluster"))


if __name__ == "__main__":
    what = (sys.argv + [""])[1]
    given = [k for a in sys.argv[2:] if not a.startswith("--") for k in a.split(",") if re.match(r"EP\d+$", k) or k in OTHERS]
    chosen = given or keys()
    TMP.mkdir(parents=True, exist_ok=True)
    if what == "sheet":
        sheet(sys.argv[2], chosen)
    else:
        {"extract": lambda _: extract(), "fit": fit, "run": run, "check": lambda n: [block(k) for k in n if recipe(k)], "cluster": cluster}.get(what, lambda _: print(__doc__))(chosen)
