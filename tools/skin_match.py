"""Everybody's body wears the skin of their own face: tools/cpp/skin_match.cpp reads the tone from the painted face, this
writes it into the person's body materials (native_human/<skin>.pm: core, hands, neck, throat).
python -X utf8 -E tools/skin_match.py [--check]     -> E:/TravelerStage/remaster/out (install with human_remaster.py try / route_repack.py)
A body's flat colour is plain light, a face's *_srgb picture is not: the C++ tool answers in plain light."""
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402

WORK = Path("E:/TravelerStage/remaster")
HUMAN = "resource/native_human/"
SKIN = re.compile("core|hands|neck|throat")
# Looked at in the game one by one: elsewhere the tool takes a cream shirt or fur for skin (Tamotsu), or there is none.
NECKS = ("trav_sayo_signature", "trav_sayo_signature_fit")
LEAST = .01                                                                  # of the head's front must be living skin


def file(name):
    """The model or picture as a file: the remastered one if there is one, else as packed."""
    for root in ("out", "skin"):
        if (WORK / root / name).exists():
            return WORK / root / name
    path = WORK / "skin" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(hf.read(name))
    return path


def blocks(text):
    return re.findall(r"\{([^{}]*)\}", text[text.index("material"):])


def value(block, key):
    found = re.search(rf"^\s*{key} = (.+?),?\s*$", block, re.M)
    return found[1].strip('"') if found else ""


def text(name):
    return hf.read(name).decode("utf8", "replace").replace("\r", "")


def main():
    index = json.loads(hf.read(HUMAN + "index.json")) if hf.exists(HUMAN + "index.json") else \
        json.loads((hf.PROJECT / HUMAN / "index.json").read_text(encoding="utf8"))
    jobs, wearers = [], {}
    for key, person in index.items():
        body = person.get("skin") or key
        if not isinstance(person, dict) or not hf.exists(f"{HUMAN}{body}.pm"):
            continue
        wearers.setdefault(body, []).append(key)
        if wearers[body][0] != key:
            continue
        face, mine = text(f"{HUMAN}{person['face']}.pm"), text(f"{HUMAN}{body}.pm")
        at = next((i for i, b in enumerate(blocks(face)) if value(b, "texture0") != "null" and "hair" not in value(b, "name").lower()), None)
        if at is None:
            print("no painted face:", key)
            continue
        picture = value(blocks(face)[at], "texture0")
        neck = next(i for i, b in enumerate(blocks(mine)) if "neck" in value(b, "name"))
        jobs.append("\t".join(map(str, (body, file(HUMAN + value(face, "modeldata")), at, file(HUMAN + picture),
                                        "srgb" if picture.endswith("_srgb.png") else "linear", file(HUMAN + value(mine, "modeldata")), neck))))
    shared = {b: w for b, w in wearers.items() if len({index[k]["face"] for k in w}) > 1}
    print(len(jobs), "bodies;", len(shared), "worn with more than one face", list(shared.items())[:3])
    (WORK / "skin_jobs.txt").write_text("\n".join(jobs) + "\n", encoding="utf8")
    done = subprocess.run([HERE / "cpp/bin/skin_match.exe", WORK / "skin_jobs.txt"], capture_output=True, text=True, encoding="utf8")
    print(done.stderr[-800:], end="")
    told = {}
    for line in done.stdout.splitlines():
        body, flat, tone, found, share = line.split("\t")
        told[body] = [float(v) for v in flat.split()], [float(v) for v in tone.split()], int(found), float(share)
    (WORK / "skin.json").write_text(json.dumps(told, indent=1, sort_keys=True), encoding="utf8")
    print(len(told), "tones; no living skin seen, left as they are:", [b for b, t in told.items() if t[3] < LEAST])
    if "--check" in sys.argv:
        return
    for body, (flat, _, _, share) in told.items():
        if share < LEAST or min(flat) <= 0:
            continue
        colour = "0x" + "".join("%02x" % round(v * 255) for v in flat) + "ff"
        raw = hf.read(f"{HUMAN}{body}.pm").decode("utf8")
        new = re.sub(r"\{[^{}]*\}", lambda m: re.sub(r"basecol = 0x[0-9a-f]+", "basecol = " + colour, m[0])
                     if SKIN.search(value(m[0].replace("\r", ""), "name")) else m[0], raw)
        out = WORK / "out" / HUMAN / f"{body}.pm"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(new.encode("utf8"))

    necks(told)


def necks(told):
    """An outfit with one wearer that carries the painted throat of the figure it was made on: that part gets the wearer's skin."""
    folder = "resource/native_tailoring/"
    for stem in NECKS:
        name = f"{folder}{stem}.pm"
        if not hf.exists(name):
            continue
        wearer = next((k for k in sorted(told, key=len, reverse=True) if stem.startswith(k + "_") or stem.startswith(k.removeprefix("trav_") + "_")), None)
        if not wearer or told[wearer][3] < LEAST:
            continue
        original = text(name)
        parts = blocks(original)
        for at, block in enumerate(parts):
            picture = value(block, "texture0")
            if picture in ("null", ""):
                continue
            model = value(original, "modeldata")
            out = WORK / "out" / folder / (stem + "_skin.mdl")
            done = subprocess.run([HERE / "cpp/bin/skin_match.exe", "split", file(folder + model), str(at), file(folder + picture),
                                   "srgb" if picture.endswith("_srgb.png") else "linear", out], capture_output=True, text=True)
            print("%-34s %-14s %s" % (stem, wearer, (done.stdout + done.stderr).strip()))
            if done.stdout.startswith("0") or done.returncode:
                continue
            tone = "0x" + "".join("%02x" % round(min(1, v) * 255) for v in told[wearer][1]) + "ff"
            mine = "\t{\n\t\tname = \"wearer_skin\"\n\t\ttec = \"pbr.basic\"\n\t\tmtype = 0\n\t\tbasecol = %s\n\t\trough = 0.740000\n" \
                   "\t\tmetal = 0.000000\n\t\tmparam = 0xff000000\n\t\ttexmap = 0x00000000\n\t\ttexture0 = null\n\t\ttexture1 = null\n" \
                   "\t\ttexture2 = null\n\t}\n]\n}" % tone
            new = original.replace(f'modeldata = "{model}"', f'modeldata = "{out.name}"')
            end = new.rindex("]")
            (WORK / "out" / folder / (stem + ".pm")).write_bytes((new[:end] + mine + new[end:].split("}", 1)[1]).encode("utf8"))
            break


if __name__ == "__main__":
    main()
