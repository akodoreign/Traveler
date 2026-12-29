"""Belt pendants and hand props, made anew by tools/cpp/trinket_forge.cpp.

    venv/Scripts/python -X utf8 -E tools/trinket_forge.py [WORD ...]        -> E:/TravelerStage/remaster/out

Every person's "sash" ornament (resource/native_ornament/*_sash) is one of five things on a cord: an inro, a gourd, coins,
a silk tassel or, for Rensei, two bells. Which one and in what colours is read from the old model; equal ones share a file.
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402
from weapon_forge import OUT, SOURCE, TEX, WORK, pm  # noqa: E402

ORNAMENT, CHARA = "resource/native_ornament/", "resource/native_chara/"
PROPS = {"fidget/book": ("book", {}), "fidget/map": ("map", {}), "fidget/watch": ("watch", {}), "fidget/satchel": ("satchel", {"bone": "pelvis"}),
         "field_fidget/fan": ("fan", {}), "sayo_mortar": ("mortar", {}), "sayo_pestle": ("pestle", {"bone": "handF"}), "deduce_brush": ("brush", {"bone": "handF"})}


def source(name):
    """The untouched old model's description, kept once in remaster/weapons_in."""
    file = SOURCE / (name + ".pm")
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        text = hf.read(name + ".pm")
        model = re.search(rb'modeldata = "([^"]+)"', text)[1].decode()
        file.write_bytes(text)
        file.with_name(model.split("/")[-1]).write_bytes(hf.read(name.rsplit("/", 1)[0] + "/" + model))
    return file.read_text(encoding="utf8", errors="replace")


def pendant(name):
    colours = re.findall(r'name = "c([0-9a-f]{6})', source(name))
    if name.endswith("trav_rensei_sash"):
        return "bells", {"cord": "eff3ef"}
    for body, kind in (("492f27", "inro"), ("9b6234", "gourd")):
        if body in colours:
            rest = [c for c in colours if c not in (body, "c39346", "4a372b")]
            return kind, {"cord": rest[0] if rest else "906e4b", **({"body": body} if kind == "gourd" else {})}
    rest = [c for c in colours if c != "c39346"]
    model = hf.Mesh((SOURCE / (name + ".mdl")).read_bytes())
    return "coins" if len(model.stream[hf.POSITION]) < 700 else "tassel", {"cord": rest[0] if rest else "c83c32"}


def main(words):
    names = sorted({n[:-3] for n in hf.packs()[1] if n.startswith(ORNAMENT) and n.endswith("_sash.pm")})
    todo = {n: pendant(n) for n in names} | {CHARA + n: v for n, v in PROPS.items()}
    for n in PROPS:
        source(CHARA + n)
    lines, made = [], {}
    for name, (kind, spec) in todo.items():
        if words and not any(w in name or w == kind for w in words):
            continue
        target = OUT / (name + ".mdl")
        target.parent.mkdir(parents=True, exist_ok=True)
        job = [kind] + [f"{k}={v}" for k, v in sorted(spec.items())]
        if name.startswith(ORNAMENT):                                        # named after what it is: many people wear the same
            target = target.with_name("belt_%s_%s.mdl" % (kind, spec["cord"]))
        if made.setdefault(target, job) is job:
            lines.append("\t".join([str(target)] + job))
        text = pm(target.name, [("belt_" + kind if name.startswith(ORNAMENT) else kind, TEX + "wear", 0, False)])
        (OUT / (name + ".pm")).write_text(text, encoding="utf8", newline="\n")
    jobs = WORK / "trinket_jobs.txt"
    jobs.write_text("\n".join(lines), encoding="utf8")
    r = subprocess.run([str(HERE / "cpp/bin/trinket_forge.exe"), str(jobs)], capture_output=True, text=True)
    print("\n".join(ln.replace(str(OUT), "") for ln in r.stdout.splitlines() if "FAILED" in ln or len(lines) < 30))
    print(len(lines), "models", r.stderr.strip())
    return r.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
