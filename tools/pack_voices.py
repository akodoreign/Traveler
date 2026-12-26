"""Pack the recorded lines for the game: resource/voice_en/voiceNN.pak (Ogg files end to end, under 48 MB each) and
index.json {"lines": {crc32 of length + "speaker|text", signed, as text: [pack, offset, length]}}. RokuganVoice.sk reads them.

The packs already there stay as they are, byte for byte, and new or changed lines go in one more pack: an update then
downloads that pack only (the whole set is 270 MB). --all packs everything afresh.

python -E tools/pack_voices.py RECORDINGS_FOLDER [--all] [--from out]      (spoken.jsonl + out_vox/<id>.ogg, as the recorder
leaves them; "out" holds the older Qwen recordings)"""
import json
import os
import re
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project", "resource", "voice_en"))
LIMIT = 48 * 1024 * 1024


def event_speakers():
    """All aliases for each event actor. Share the game's map/event/page table."""
    with open(os.path.join(OUT, "events.json"), encoding="utf-8") as f:
        routes = json.load(f)
    return {(actor, name) for area in routes.values() for event in area.values()
            for page in event.values() for name, actor in page.items()}


def key(name, text, hire_id=None, npc_id=None):
    name = name.split(" (")[0] if name.find(" (") > 0 else name
    if npc_id is not None:
        if hire_id is not None or (npc_id, name) not in event_speakers():
            raise ValueError(f"Incorrect event identity {npc_id!r} for {name!r}")
        name = f"@npc/{npc_id}"
    if hire_id is not None:
        # G293 identifies a hire at home and in the field. Titles and models repeat.
        from hirelings import HIRELINGS
        if type(hire_id) is not int or not any(h["n"] == hire_id and h["name"] == name for h in HIRELINGS):
            raise ValueError(f"Incorrect hireling identity {hire_id!r} for {name!r}")
        name = f"@hire/{hire_id}/{name}"
    b = (name + "|" + text).encode("utf-8")
    c = zlib.crc32(len(b).to_bytes(2, "big") + b) & 0xffffffff             # (ByteBuffer.putt writes the length first)
    return str(c - (1 << 32) if c >= 1 << 31 else c)


def main():
    src = sys.argv[1]
    folder = sys.argv[sys.argv.index("--from") + 1] if "--from" in sys.argv else "out_vox"
    os.makedirs(OUT, exist_ok=True)
    rows = {}
    for l in open(os.path.join(src, "spoken.jsonl"), encoding="utf-8"):
        l = json.loads(l)
        rows[key(l["name"], l["text"], l.get("hire_id"), l.get("npc_id"))] = l
    lines, pack, buf, where = {}, 0, bytearray(), {}
    old, packs = {}, []
    if "--all" not in sys.argv and os.path.exists(os.path.join(OUT, "index.json")):
        old = json.load(open(os.path.join(OUT, "index.json"), encoding="utf-8"))["lines"]
        packs = [open(os.path.join(OUT, f), "rb").read() for f in sorted(os.listdir(OUT)) if re.fullmatch(r"voice\d\d\.pak", f)]
        pack = len(packs)

    def flush():
        with open(os.path.join(OUT, "voice%02d.pak" % pack), "wb") as f:
            f.write(buf)

    for k, l in sorted(rows.items(), key=lambda r: (r[1]["voice"], r[1]["id"])):
        p = os.path.join(src, folder, l["id"] + ".ogg")
        if not os.path.exists(p):
            continue
        if l["id"] not in where:
            b = open(p, "rb").read()
            if k in old and packs[old[k][0]][old[k][1]:old[k][1] + old[k][2]] == b:
                where[l["id"]] = old[k]
        if l["id"] not in where:
            if len(buf) + len(b) > LIMIT:
                flush()
                pack, buf = pack + 1, bytearray()
            where[l["id"]] = [pack, len(buf), len(b)]
            buf += b
        lines[k] = where[l["id"]]
    if buf:
        flush()
    else:
        pack -= 1
    for f in os.listdir(OUT):
        m = re.fullmatch(r"voice(\d\d)\.pak", f)
        if m and int(m.group(1)) > pack:
            os.remove(os.path.join(OUT, f))
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"lines": lines}, f, separators=(",", ":"), sort_keys=True)
    print("%d lines in %d packs, %.1f MB" % (len(lines), pack + 1, sum(os.path.getsize(os.path.join(OUT, f))
                                                                      for f in os.listdir(OUT)) / 1e6))


if __name__ == "__main__":
    main()
