"""Pack the recorded lines for the game: resource/voice_en/voiceNN.pak (Ogg files end to end, under 48 MB each) and
index.json {"lines": {crc32 of length + "speaker|text", signed, as text: [pack, offset, length]}}. RokuganVoice.sk reads them.

python -E tools/pack_voices.py RECORDINGS_FOLDER      (spoken.jsonl + out/<id>.ogg, as the recorder leaves them)"""
import json
import os
import re
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project", "resource", "voice_en"))
LIMIT = 48 * 1024 * 1024


def key(name, text):
    name = name.split(" (")[0] if name.find(" (") > 0 else name
    b = (name + "|" + text).encode("utf-8")
    c = zlib.crc32(len(b).to_bytes(2, "big") + b) & 0xffffffff             # (ByteBuffer.putt writes the length first)
    return str(c - (1 << 32) if c >= 1 << 31 else c)


def main():
    src = sys.argv[1]
    os.makedirs(OUT, exist_ok=True)
    rows = {}
    for l in open(os.path.join(src, "spoken.jsonl"), encoding="utf-8"):
        l = json.loads(l)
        rows[key(l["name"], l["text"])] = l                                  # (a line recorded again: the last one counts)
    lines, pack, buf, where = {}, 0, bytearray(), {}

    def flush():
        with open(os.path.join(OUT, "voice%02d.pak" % pack), "wb") as f:
            f.write(buf)

    for k, l in sorted(rows.items(), key=lambda r: (r[1]["voice"], r[1]["id"])):
        p = os.path.join(src, "out", l["id"] + ".ogg")
        if not os.path.exists(p):
            continue
        if l["id"] not in where:
            b = open(p, "rb").read()
            if len(buf) + len(b) > LIMIT:
                flush()
                pack, buf = pack + 1, bytearray()
            where[l["id"]] = [pack, len(buf), len(b)]
            buf += b
        lines[k] = where[l["id"]]
    flush()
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
