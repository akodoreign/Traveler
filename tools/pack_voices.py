"""Pack the recorded lines for the game: resource/voice_en/voiceNN.pak (Ogg files end to end, under 48 MB each) and
index.json {"lines": {crc32 of length + "speaker|text", signed, as text: [pack, offset, length]}}. RokuganVoice.sk reads them.

Incremental input can be a subset of the cast. Keep old keys and packs, including gaps between pack
numbers. Append new or changed audio after the highest existing number. --all rebuilds from scratch.

python -E tools/pack_voices.py RECORDINGS_FOLDER [--all] [--from out]      (spoken.jsonl + out_vox/<id>.ogg, as the recorder
leaves them; "out" holds the older Qwen recordings)"""
import json
import os
import re
import sys
import tempfile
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
    with open(os.path.join(src, "spoken.jsonl"), encoding="utf-8") as stream:
        for raw in stream:
            row = json.loads(raw)
            rows[key(row["name"], row["text"], row.get("hire_id"), row.get("npc_id"))] = row

    # Pack numbers are permanent addresses. A held batch can leave gaps.
    packs = {}
    for filename in os.listdir(OUT):
        match = re.fullmatch(r"voice([0-9]{2,})\.pak", filename)
        if match and filename == "voice%02d.pak" % int(match[1]):
            packs[int(match[1])] = os.path.join(OUT, filename)
    rebuild = "--all" in sys.argv
    index = os.path.join(OUT, "index.json")
    doc = {"lines": {}}
    if not rebuild and packs and not os.path.exists(index):
        raise FileNotFoundError("Existing voice packs have no index.json. Restore the index before appending.")
    if not rebuild and os.path.exists(index):
        with open(index, encoding="utf-8") as stream:
            doc = json.load(stream)
        sizes = {n: os.path.getsize(p) for n, p in packs.items()}
        for k, (n, start, size) in doc["lines"].items():
            if n not in sizes or start < 0 or size <= 0 or start + size > sizes[n]:
                raise ValueError(f"Missing or invalid voice pack entry for {k}: {n}, {start}, {size}")
    lines = doc["lines"].copy()
    first = 0 if rebuild else max(packs, default=-1) + 1
    pack = first
    buf, where = bytearray(), {}

    def flush():
        nonlocal pack
        with open(os.path.join(OUT, "voice%02d.pak" % pack), "wb" if rebuild else "xb") as f:
            f.write(buf)
        pack += 1
        buf.clear()

    for k, row in sorted(rows.items(), key=lambda r: (r[1]["voice"], r[1]["id"])):
        clip = row["id"]
        path = os.path.join(src, folder, clip + ".ogg")
        if not os.path.exists(path):
            continue
        if clip not in where:
            with open(path, "rb") as stream:
                data = stream.read()
            if not 0 < len(data) <= LIMIT:
                raise ValueError(f"Invalid size for {path}")
            if k in lines:
                n, start, size = lines[k]
                if size == len(data):
                    with open(packs[n], "rb") as stream:
                        stream.seek(start)
                        if stream.read(size) == data:
                            where[clip] = lines[k]
            if clip not in where:
                if len(buf) + len(data) > LIMIT:
                    flush()
                where[clip] = [pack, len(buf), len(data)]
                buf += data
        lines[k] = where[clip]
    if buf:
        flush()
    if rebuild:
        for n, path in packs.items():
            if n >= pack:
                os.remove(path)

    if rebuild or lines != doc["lines"] or not os.path.exists(index):
        doc["lines"] = lines
        with tempfile.TemporaryDirectory(dir=OUT) as folder:
            staged = os.path.join(folder, "index.json")
            with open(staged, "w", encoding="utf-8") as stream:
                json.dump(doc, stream, separators=(",", ":"), sort_keys=True)
            os.replace(staged, index)
    count = pack if rebuild else len(packs) + (pack - first)
    print("%d lines in %d packs, %.1f MB" % (len(lines), count, sum(os.path.getsize(os.path.join(OUT, f))
                                                                   for f in os.listdir(OUT)) / 1e6))


if __name__ == "__main__":
    main()
