"""New surfaces for the whole world with tools/cpp/surface_forge.cpp (which picture is what: tools/surface_kinds.py).
Tiling materials are built anew in the colours of the old picture; painted atlases keep their picture and gain relief and shine.

    venv/Scripts/python -X utf8 -E tools/surface_forge.py [pictures] [materials]
pictures   -> remaster/out/resource/native_environment/tex (same names; relief and shine of the built ones are shared: sf_<kind><variant>_n/_s.png)
materials  -> every .pm that uses them (run again after models were remade: it starts from the newest .pm)
Pictures are stored as WebP under their old names: the game looks at a file's content."""
from concurrent.futures import ProcessPoolExecutor
import io
from pathlib import Path
import re
import subprocess
import sys
import zlib

import numpy as np
from PIL import Image

import human_fit as hf
import surface_kinds

HERE = Path(__file__).resolve().parent
WORK = Path("E:/TravelerStage/remaster")
FOLDER = surface_kinds.FOLDER
OUT = WORK / "out" / FOLDER
TMP = WORK / "surf_tmp"
WHOLE_MAP = r"^m\d+_.*(floor|grade|greenway|atlas|trail|route|ground|road)|_atlas|grade$|greenway|^crpe_m\d+_floor|^phoenix_(evergreen|moss|overland)_floor|court_gravel_raked"     # one picture painted over a whole map
VARIANTS = 3
LOST = {"dragon_inn_cream": ("plaster", (226, 208, 168)), "dragon_inn_heartwood": ("wood", (122, 72, 42)), "dragon_inn_iron": ("iron", (66, 66, 72)),
        "inn_cotton": ("cloth", (214, 200, 172)), "iuchi_bronze": ("gold", (168, 122, 60)), "ojatara_canvas_offwhite": ("cloth", (228, 220, 200))}


MASTER = {"rs1_detail_paving": "sett", "rs1_detail_rock": "rock", "rs1_detail_earth": "earth", "rs1_detail_meadow": "grass", "rs1_detail_snow": "snow"}
#  pictures that say or show something (shop signs, clan rugs, a sail's crest, the go board, a mask's face, Shiro Hiruma's own drawn stones): the drawing stays, it only gets its relief
DESIGN = r"^hiruma2_|^mini_(rug|carpet)_|^mini_(board|m_cedar)$|^(fish|egg|tea|wall_watch|wall_garrison|bayushi_\w+|floating_flowers_wanted)_board$|notice|_first_sail|torii_snow|phx_path|crabeast_m180_ground|sluice_flow|andon_paper"
HOUSES = r"^bdr_(roof_|ridge_|gold)"                                           # painted by tools/house_forge.py, with a relief of their own
SURE = {"door_stoop": "sett", "snake_den_damp_floor": "rock", "harbour_tunnel_floor_vivid": "earth", "harbour_tunnel_floor": "earth", "beiden_woodland_green": "grass", "cloak_slate_ledge": "rock", "early_arena_fern_floor": "moss", "tower_screen": "paper", "pei_stone": "sett", "zumiki_polished_ice_floor": "snow", "hoshi_harbor_v2_glazed_blue": "lacquer", "gusai_worn_arch": "sett"}
LAID = (("roof", "roof|kawara|indigo_tile"), ("wood", "hull|wood|cedar"), ("floor", "deck|floor|plank"), ("cloth", "indigo|cloth|navy|fiber|rope|sail"), ("rock", "volcanic|basalt"),
        ("sett", "paver|_pav"), ("earth", "path|trail|earth"), ("gold", "gold|gilt|brass"), ("plaster", "ochre|plaster"), ("lacquer", "lacquer|vermil|paint|accent|red$|scarlet"))
LEAVES = r"(leaf|leaves|foliage|_tree|canopy|bush|_pine|bamboo$|reed|maple|cherry|willow$|willow_red|sakura|blossom|flower_planter|fern|hedge)(?!.*(service|shelter|log|cart|floor))"   # matt: relief made them glitter


KEEP = r"^hiruma2_(ishi|cap|walk|ivy)|^m101_|banner|barrel|^rb_|^mini_(cook_(?!counter)|g_|ar_(?!floor|deck))|castle_bayushi_stone|hedge|ember|amber|emblem|crest|_paper|ceramic|_tea$|legend|curtain|sign|map|chart|scroll|book|page"
#  what a picture is when its name was no help so far, or when an old noise picture with a relief of noise stood for it
WORDS = (("sett", "dressed_stone|flagstone|courtstone"), ("sand", "ochre_ash|_ash(_|$)|dune"), ("earth", "waste_earth|waste_trail|silt|mud|loam|_trail"), ("snow", "snow"), ("gravel", "scree|gravel"),
         ("floor", "board|deck|plank|_floor$"), ("wood", "rail|frame|walnut|cedar|counter|^mini_dark|timber|wood|beam"), ("lacquer", "accent|_red$|lacquer|vermil"), ("cloth", "weave|fiber|_blue$|crab_blue|crane_blue|cloth|rope|silk"),
         ("rock", "stone|slate|shale|cliff|rock|recess|lip$|ledge|ridge|wall|cobalt|navy|taint|pitch|dark|basalt|limestone|granite|bluff|crag|face|cave|cavern|ice|arch|boulder"), ("plaster", "plaster|clay"))


def everything(end):
    """Names of this folder's files, packed or loose (tried ones leave the pack's list)."""
    return sorted({x for x in hf.packs()[1] if x.startswith(FOLDER) and x.endswith(end)} | {FOLDER + p.name for p in (hf.PROJECT / FOLDER).glob("*" + end)})


def plan():
    """picture -> (kind, variant, turn) for the built ones, or ("relief", wrap)"""
    out = {}
    for t, v in surface_kinds.kinds().items():
        name = t.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        if re.search(HOUSES, name):
            continue
        if name in LOST:
            out[t] = (LOST[name][0], zlib.crc32(name.encode()) % VARIANTS, 0)
            continue
        if name in MASTER:                                                  # the greys that lie under nearly every map's own colours
            out[t] = (MASTER[name], 0, 0)
            continue
        if re.search(LEAVES, name) or not v["lit"] or (v["relief"] and (v["look"] not in ("tile", "laid") or re.search(KEEP, name) or v["m"] > 9)) or v["look"] in ("card", "still", "gone"):
            continue
        kind, laid = v["kind"], v["look"] == "laid"
        if kind == "still" and v["look"] == "tile":
            kind = "wood" if re.search("board|cedar|cypress", name) else "floor" if "deck" in name else "plaster" if "plaster" in name else ""
        if laid:                                                            # one photo of cedar boards or of a roof stood in for everything
            kind = next((k for k, words in LAID if re.search(words, name)), kind if kind not in ("", "still") else "lacquer")
        if v["look"] in ("tile", "laid") and kind in ("", "still") and not re.search(KEEP, name):
            kind = next((k for k, words in WORDS if re.search(words, re.sub("_(story|daylight|coastal|palette|dried|lit|relief|vivid|alt).*$", "", name))), kind)
        shoji = re.search("^castle_.*_paper|shoji", name)
        if re.search(DESIGN, name):
            out[t] = ("relief", int(bool(re.search("^hiruma2_|_carpet_", name))))
            continue
        if v["look"] == "atlas" or shoji or not kind or kind == "still" or re.search(WHOLE_MAP, name) or v["m"] > 9:
            out[t] = ("relief", int((v["look"] == "tile" or bool(shoji)) and not re.search(WHOLE_MAP, name) and v["m"] < 9))
            continue
        if re.search("cave.*(wall|floor)|mine_floor|warmwall|wall_silt", name):
            kind = "rock"
        elif kind == "rock" and re.search("jade|ivory|bone", name):
            kind = "lacquer"
        elif kind == "rock" and re.search("^castle_.*stone|courtstone|steps", name):
            kind = "sett"
        kind = SURE.get(re.sub("_(story|daylight|coastal|lit).*$", "", name), kind)
        kind = {"wood": "floor" if "floor" in name else "wood", "roof": "shingle" if re.search("cedar|shingle|thatch", name) else "roof",
                "moss": "grass" if re.search("grass|meadow|lawn|turf", name) else "moss", "sett": "cobble" if "cobble" in name else "sett"}.get(kind, kind)
        a = np.asarray(Image.open(io.BytesIO(hf.read(FOLDER + t))).convert("L").resize((256, 256))).astype(float)
        across, down = np.abs(np.diff(a, axis=1)).mean() + .3, np.abs(np.diff(a, axis=0)).mean() + .3
        turn = {"wood": across > down * 1.15, "floor": across > down * 1.15, "tatami": across > down * 1.4, "bark": down > across * 1.4, "roof": False}.get(kind, False)
        out[t] = (kind, zlib.crc32(re.sub("^(castle|m[0-9]+)_", "", name).encode()) % (5 if kind == "rock" else VARIANTS), int(turn))
    return out


def keep(job):
    src, dst, how = job
    im = Image.open(src).convert("RGB")
    dst.parent.mkdir(parents=True, exist_ok=True)
    if how == "exact":
        im.save(dst, format="WEBP", lossless=True, quality=70, method=4)
    else:
        if how[1] and max(im.size) > how[1]:
            im.thumbnail((how[1], how[1]), Image.LANCZOS)
        im.save(dst, format="WEBP", quality=how[0], method=5)
    Path(src).unlink()
    return dst.stat().st_size


def pictures():
    """Run it again if it was interrupted."""
    TMP.mkdir(exist_ok=True)
    built, lines, save = {}, [], []
    for t, p in sorted(plan().items()):
        name = t.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        old = WORK / "surf_in" / (name + ".png")
        if not old.exists():
            old.parent.mkdir(exist_ok=True)
            if name in LOST:
                Image.new("RGB", (64, 64), LOST[name][1]).save(old)
            else:
                old.write_bytes(hf.read(FOLDER + t))
        if p[0] == "relief":
            soft = re.search(WHOLE_MAP, name)
            lines.append(f"relief\t{old}\t{TMP}/{name}_n.png\t{TMP}/{name}_s.png\t{.35 if soft else .55}\t.86\t0\t{p[1]}")
            save += [(f"{TMP}/{name}_n.png", OUT / "tex" / f"{name}_sfn.png", (88, 1024)), (f"{TMP}/{name}_s.png", OUT / "tex" / f"{name}_sfs.png", (80, 512))]
        else:
            if name in MASTER:                                              # calm: half the contrast, the same middle grey
                grey = np.asarray(Image.open(old).convert("RGB")).astype(float)
                old = TMP / f"{name}_calm.png"
                Image.fromarray((grey.mean() + (grey - grey.mean()) * .5).clip(0, 255).astype("uint8")).save(old)
            built.setdefault(p, []).append(f"{old}>{TMP}/{name}.png")
            save.append((f"{TMP}/{name}.png", OUT / t, (90, 0)))
    building = {t.rsplit("/", 1)[-1] for t, p in plan().items() if p[0] != "relief"}
    for old in (WORK / "surf_in").glob("*.png"):                            # judged differently than last time: the first picture back
        if old.name not in building and not re.search(HOUSES, old.name) and (OUT / "tex" / old.name).exists():
            (OUT / "tex" / old.name).write_bytes(old.read_bytes())
    for (kind, variant, turn), olds in built.items():
        code = f"sf_{kind}{variant}{'t' * turn}"
        lines.append("\t".join(["make", kind, str(variant), str(turn), f"{TMP}/{code}_n.png", f"{TMP}/{code}_s.png", *olds]))
        save += [(f"{TMP}/{code}_n.png", OUT / "tex" / f"{code}_n.png", "exact"), (f"{TMP}/{code}_s.png", OUT / "tex" / f"{code}_s.png", (92, 0))]
    lines = {line.replace("\\", "/") for line in lines} | {f"detail\t{(OUT / 'tex/sf_ground.png').as_posix()}\t-\t-\t-\t-"}
    log = WORK / "surf_done.txt"                                            # what was made already (by this very tool): only new or changed work runs
    stamp = re.search(r"surfaces version (\d+)", (HERE / "cpp/surface_forge.cpp").read_text(encoding="utf8"))[1] + "\t"
    done = set(log.read_text(encoding="utf8").splitlines()) if log.exists() else set()
    lines = sorted(line for line in lines if stamp + line not in done)
    if lines:
        (WORK / "surf_jobs.txt").write_text("\n".join(lines) + "\n", encoding="utf8")
        print(subprocess.run([HERE / "cpp/bin/surface_forge.exe", WORK / "surf_jobs.txt", "7"], capture_output=True, text=True).stdout[-900:])
        log.write_text("\n".join(sorted(done | {stamp + line for line in lines})) + "\n", encoding="utf8")
    save = [job for job in save if Path(job[0]).exists()]                   # (a stored picture leaves the work folder: an interrupted run goes on here)
    with ProcessPoolExecutor(7) as pool:
        print(len(save), "pictures,", round(sum(pool.map(keep, save, chunksize=8)) / 1e6), "MB")


def materials():
    todo, n, used = plan(), 0, set()
    for x in everything(".pm"):
        done = WORK / "out" / x
        text = (done.read_bytes() if done.exists() else hf.read(x)).decode("utf8")

        def dress(m):
            b = m[0]
            t = re.search(r'texture0 = "([^"]+)"', b)
            if t and t[1] not in todo and re.search(r"_sfn\.png|/sf_[a-z0-9]+_n\.png", b):      # leaves, moving water ...: not ours any more
                for key, value in (("texture1", "null"), ("texture2", "null"), ("texmap", "0"), ("rough", "0.95"), ("metal", "0.0")):
                    b = re.sub(rf"(\b{key} = )[^\n,]+", lambda q: q[1] + value, b)
                return b
            if not t or t[1] not in todo or "blend" in b or "alphatest" in b or 'tec = "pbr.basic' not in b:
                return b
            if todo[t[1]][0] == "relief" and not re.search(r"texture1 = (null|\"[^\"]*(_sfn|/sf_[a-z0-9]+_n|/rs1_detail_[a-z]+_n)\.png\")", b):
                return b
            p, name = todo[t[1]], t[1].rsplit("/", 1)[-1].rsplit(".", 1)[0]
            normal, shine = (f"tex/{name}_sfn.png", f"tex/{name}_sfs.png") if p[0] == "relief" else tuple(f"tex/sf_{p[0]}{p[1]}{'t' * p[2]}_{q}.png" for q in "ns")
            used.add(t[1])
            for key, value in (("texture1", f'"{normal}"'), ("texture2", f'"{shine}"'), ("texmap", "0x00020300"), ("rough", "1.0"), ("metal", "1.0")):
                b = re.sub(rf"(\b{key} = )[^\n,]+", lambda q: q[1] + value, b)
            return b
        new = re.sub(r"  \{\n.*?\n  \}", dress, text, flags=re.S)
        if new != text:
            done.parent.mkdir(parents=True, exist_ok=True)
            done.write_bytes(new.encode("utf8"))
            n += 1
    print(n, "models dressed in", len(used), "surfaces")


if __name__ == "__main__":
    what = sys.argv[1:] or ["pictures", "materials"]
    if "pictures" in what:
        pictures()
    if "materials" in what:
        materials()
