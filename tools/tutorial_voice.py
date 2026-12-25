"""Audit the downloadable lesson. --add-missing takes the local recording directory."""
import argparse
import json
from pathlib import Path

import pack_voices
import tutorial_lines

ROOT = Path(pack_voices.OUT)


def inventory():
    return {pack_voices.key(row["name"], row["text"]): row for row in tutorial_lines.rows()}


def recording(path, entry):
    pack, offset, size = entry
    if offset < 0 or size <= 0:
        raise ValueError(f"Invalid clip range {entry}")
    with (path / f"voice{pack:02d}.pak").open("rb") as stream:
        stream.seek(offset)
        data = stream.read(size)
    if len(data) != size or not data.startswith(b"OggS") or b"vorbis" not in data[:128]:
        raise ValueError(f"Missing, truncated or invalid lesson recording {entry}")
    return data


def audit(root=ROOT):
    index = json.loads((root / "index.json").read_bytes())["lines"]
    rows = inventory()
    for key, row in rows.items():
        if key not in index:
            raise ValueError(f"Missing {row['name']} {key}: {row['text'][:48]}")
        recording(root, index[key])
    return len(rows)


def add_missing(source, root=ROOT):
    path = root / "index.json"
    obj = json.loads(path.read_bytes())
    idx = obj["lines"]
    rows = inventory()
    pending = rows.keys() - idx.keys()
    if not pending:
        return
    pack = 1 + max(int(file.stem[5:]) for file in root.glob("voice[0-9][0-9].pak"))
    data = bytearray()
    for row in json.loads((source / "tut_lines.json").read_bytes()):
        key = pack_voices.key(row["name"], row["text"])
        if key not in pending:
            continue
        for field in ("name", "text", "voice"):
            if rows[key][field] != row[field]:
                raise ValueError(f"Review speaker/text match at {key}")
        clip = (source / "out_vox" / (row["id"] + ".ogg")).read_bytes()
        if not clip.startswith(b"OggS") or b"vorbis" not in clip[:128]:
            raise ValueError(f"Invalid recording {row['id']}")
        idx[key] = [pack, len(data), len(clip)]
        data.extend(clip)
        pending.remove(key)
    if pending or len(data) > pack_voices.LIMIT or pack >= 100:
        raise ValueError(f"Cannot publish tutorial clips, missing {sorted(pending)} or over pack capacity")
    with (root / f"voice{pack:02d}.pak").open("xb") as stream:
        stream.write(data)
    path.write_bytes(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--add-missing", type=Path)
    args = parser.parse_args()
    if args.add_missing:
        add_missing(args.add_missing)
    print(f"Verified {audit()} lesson recordings in the game packs.")
