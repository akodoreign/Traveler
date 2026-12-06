"""Match legacy human battle heads to installed portrait models; remove A100 foe defaults.

Run with --dry-run to audit or --check to reject any remaining legacy human head or A100 NPC default.
Combat records, statistics, animations, weapons, masks, and encounter placements are not regenerated.
"""
import argparse
import json
from pathlib import Path
import re
import shutil

from vary_npc_outfits import plan as npc_outfits

RESOURCE = Path(__file__).resolve().parents[1] / "_tools" / "rpgcobo-tool" / "project" / "resource"

# Exact identities where generated; otherwise the closest installed age, role, and hairstyle.
MATCHES = {
    "EP122": "side_h_moto", "EP126": "side_yasurugi", "EP127": "side_sanae",
    "EP129": "side_yosuke", "EP130": "side_katsuo", "EP131": "side_masanori",
    "EP133": "side_tadaka", "EP135": "side_shogen", "EP137": "side_seppunguard",
    "EP138": "side_rokuro", "EP142": "side_mieko", "EP143": "side_ushimo",
    "EP144": "side_akuro", "EP145": "side_kumpei", "EP147": "side_munashii",
    "EP150": "side_naohida", "EP156": "side_oldpilgrim", "EP176": "side_bayushiguard",
    "EP178": "side_kisada", "EP190": "side_mutsuye",
    "EP403": "side_bayushiguard", "EP406": "side_h_yojimbo", "EP407": "side_veteran",
    "EP408": "side_drunksailor", "EP410": "side_craneduellist", "EP412": "side_h_yari",
    "EP418": "side_mbushi", "EP419": "side_yoritomo", "EP420": "side_thundermonk",
    "EP421": "side_acolyte", "EP422": "side_beggarmonk", "EP423": "side_tadaka",
    "EP424": "side_h_iuchi", "EP428": "side_noboru", "EP430": "side_craneguard",
    "EP431": "side_lionrider", "EP432": "side_beggar", "EP433": "side_hidaren",
    "EP434": "side_h_moto", "EP501": "side_sabu", "EP502": "side_craneguard",
    "EP503": "side_daidoji_general", "EP504": "side_h_shrinearcher", "EP505": "side_h_archer",
    "EP506": "side_lionrider", "EP507": "side_h_ferryarcher", "EP508": "side_h_veteran",
    "EP509": "side_gaijintrader", "EP510": "side_gaijintrader", "EP511": "side_gaijintrader",
    "EP512": "side_ryohei", "EP513": "side_h_iuchi", "EP514": "side_oldpilgrim",
    "EP515": "side_mobleader", "EP516": "side_servant", "EP517": "side_takanobu",
    "EP518": "side_nihime", "EP519": "side_riichi", "EP718": "side_ashimita",
    "EP742": "side_gonta", "EP839": "side_ozaki", "EP850": "side_yutaka",
    "EP853": "side_ikomabard", "EP854": "side_lionrider", "EP859": "side_shogen",
    "EP897": "side_mbushi", "EP939": "side_siko", "EP1033": "side_pilgrimagent",
    "EP1303": "side_hidden1", "EP1304": "side_seppunguard", "EP2604": "side_mcaptain",
    "EP2607": "side_h_iuchi", "EP2609": "side_h_yojimbo", "EP2622": "side_beggar",
    "EP2637": "side_beggar",
}

# Keep the supernatural skin rather than making undead opponents look like living townspeople.
SKIN_TINT = {
    "EP122": (0.82, 0.88, 0.84), "EP432": (0.66, 0.84, 0.58),
    "EP433": (0.78, 0.76, 0.76), "EP434": (0.82, 0.88, 0.84),
    "EP1304": (0.82, 0.94, 1.0), "EP2637": (0.60, 0.78, 0.44),
}
OUTFITS = {
    "EP130": "A124", "EP133": "A127", "EP144": "A111", "EP147": "A111",
    "EP150": "A127", "EP400": "A127", "EP403": "A127", "EP404": "A124",
    "EP406": "A124", "EP408": "A124", "EP410": "A124", "EP420": "A111",
    "EP421": "A127", "EP422": "A111", "EP423": "A127", "EP424": "A127",
    "EP429": "A124", "EP431": "A135", "EP432": "A127", "EP501": "A127",
    "EP510": "A124", "EP513": "A155", "EP514": "A155", "EP515": "A127",
    "EP516": "A124", "EP518": "A140", "EP853": "A135", "EP859": "A135",
    "EP1033": "A127", "EP1303": "A127", "EP2603": "A127", "EP2607": "A111",
    "EP2609": "A124", "EP2622": "A127", "EP2637": "A127",
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    text = json.dumps(data, indent=2) + "\n"
    if path.read_text(encoding="utf-8") != text:
        temporary = path.with_suffix(".tmp")
        temporary.write_text(text, encoding="utf-8", newline="\n")
        temporary.replace(path)


def validate(resource, humans, foes, tailoring, enemies):
    active = {enemy["mdlid"] for enemy in enemies.values()
              if enemy.get("mdlid") and not enemy.get("name", "").startswith("(unused")}
    failures = []
    for key in sorted(active):
        if not foes.get(key, {}).get("human"):
            continue
        person = humans.get(key, {})
        if "portrait" not in person.get("face", ""):
            failures.append(key + ": legacy face")
        if person.get("hatFace") and "portrait" not in person["hatFace"]:
            failures.append(key + ": legacy covered face")
        for part in ("face", "hatFace"):
            if person.get(part):
                for ext in (".pm", ".mdl"):
                    if not (resource / "native_human" / (person[part] + ext)).is_file():
                        failures.append(key + ": missing " + part + ext)
    failures += [key + ": A100 NPC default" for key, spec in tailoring["defaults"].items()
                 if not key.startswith("trav_") and spec.get("mesh") == "A100"]
    if failures:
        raise ValueError("\n".join(failures))
    return sum(bool(foes.get(key, {}).get("human")) for key in active)


def install(resource=RESOURCE, dry=False):
    human_dir = resource / "native_human"
    humans = read(human_dir / "index.json")
    tailoring = read(resource / "native_tailoring" / "index.json")
    changes = []
    for key, donor in MATCHES.items():
        person, source = humans[key], humans[donor]
        if "portrait" in person["face"]:
            continue
        if person["base"] != source["base"] or "portrait" not in source["face"]:
            raise ValueError(f"{key}: incompatible or unfinished donor {donor}")
        for suffix in (".pm", ".mdl"):
            if not (human_dir / (source["face"] + suffix)).is_file():
                raise ValueError(f"{key}: missing donor face {suffix}")
        changes.append((key, donor))
        if dry:
            continue
        face = source["face"]
        if key in SKIN_TINT:
            face = key + "_matched_portrait_face"
            original = (human_dir / (source["face"] + ".pm")).read_text(encoding="utf-8")
            def tint(match):
                value = match[1]
                rgb = [round(int(value[i:i+2], 16) * factor)
                       for i, factor in zip((0, 2, 4), SKIN_TINT[key])]
                return "basecol = 0x" + "".join(f"{x:02x}" for x in rgb) + value[6:8]
            descriptor = re.sub(r"basecol = 0x([0-9a-fA-F]{8})", tint, original)
            descriptor = descriptor.replace(source["face"] + ".mdl", face + ".mdl")
            (human_dir / (face + ".pm")).write_text(descriptor, encoding="utf-8", newline="\n")
            shutil.copyfile(human_dir / (source["face"] + ".mdl"), human_dir / (face + ".mdl"))
        body = (human_dir / (donor + ".pm")).read_text(encoding="utf-8")
        if key in SKIN_TINT:
            body = re.sub(r"basecol = 0x([0-9a-fA-F]{8})", tint, body)
        (human_dir / (key + ".pm")).write_text(body, encoding="utf-8", newline="\n")
        person["face"] = face
        if person.get("hatFace"):
            person["hatFace"] = face
        accessories = [a["mesh"] for a in source.get("portraitAccessories", []) if a.get("headwear")]
        if person.get("hat") and accessories:
            person["hat"] = accessories[0]
        if person.get("mask") and source.get("portraitMask"):
            person["mask"] = source["portraitMask"]
    replacements = npc_outfits(tailoring["defaults"])
    replacements.update(OUTFITS)
    for key, item in replacements.items():
        record = tailoring["defaults"][key]
        if record.get("mesh") != "A100":
            continue
        changes.append((key, item))
        if dry:
            continue
        replacement = dict(tailoring["items"][item], clan=record["clan"], was="A100")
        for suffix in (".pm", ".mdl"):
            if not (resource / "native_tailoring" / (replacement["mesh"] + suffix)).is_file():
                raise ValueError(f"{key}: missing outfit {item}{suffix}")
        if replacement.get("dyed"):
            texture = resource / "native_tailoring" / "tex" / record["clan"] / (replacement["mesh"] + ".png")
            if not texture.is_file():
                raise ValueError(f"{key}: missing clan dye {texture}")
        tailoring["defaults"][key] = replacement
    for key, target in changes:
        print(f"{key} -> {target}")
    if not dry:
        write(human_dir / "index.json", humans)
        write(resource / "native_tailoring" / "index.json", tailoring)
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not args.check:
        install(dry=args.dry_run)
    if not args.dry_run:
        count = validate(RESOURCE, read(RESOURCE / "native_human/index.json"),
                         read(RESOURCE / "native_foe/index.json"), read(RESOURCE / "native_tailoring/index.json"),
                         read(RESOURCE.parent / "data/enemy.json"))
        print(f"{count} active human battle appearances use portrait heads; no A100 NPC defaults.")


if __name__ == "__main__":
    main()
