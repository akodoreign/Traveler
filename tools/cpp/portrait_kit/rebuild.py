"""Compile the portrait generator and verify two independent raw builds."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

KIT = Path(__file__).resolve().parent

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--carriers", type=Path, required=True)
    parser.add_argument("--portraits", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--name", action="append", help="e.g. mitsue (default all)")
    parser.add_argument("--compare", action="store_true", help="require release hashes")
    args = parser.parse_args()
    records = json.loads((KIT / "expected.json").read_text())
    inputs = {}
    for name in args.name or records:
        if name not in records:
            parser.error(f"Unknown portrait {name}")
        carrier = args.carriers.resolve() / records[name]["carrier"]
        portrait = args.portraits.resolve() / f"trav_{name}.png"
        for path, key in ((carrier, "carrier_sha256"), (portrait, "portrait_sha256")):
            if not path.is_file() or digest(path) != records[name][key]:
                parser.error(f"Missing or changed neutral input {path}")
        inputs[name] = (carrier, portrait)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    exe = out / "travelers.exe"
    includes = ["/I" + str(KIT / k) for k in
                ("cpp", "engine", "engine/realism/photogrammetry", "rig")]
    subprocess.run(["cl", "/nologo", "/std:c++20", "/O2", "/arch:AVX2", "/EHsc",
                    *includes, KIT / "cpp/travelers.cpp", "/Fe:" + str(exe)],
                   cwd=out, check=True)
    for name, (carrier, portrait) in inputs.items():
        expected = records[name]["files"]
        first = None
        for run in ("first", "repeat"):
            dest = out / run
            log = out / f"{name}-{run}.log"
            with log.open("wb") as stream:
                subprocess.run([exe, carrier, dest, "4096", "trav_" + name],
                               cwd=out, check=True, stdout=stream, stderr=subprocess.STDOUT,
                               env={**os.environ, "TRAVELER_REFERENCE": str(portrait)})
            if b"ATLAS 4096" not in log.read_bytes():
                raise RuntimeError(f"Missing 4K bake in {log}")
            current = {k: digest(dest / k) for k in expected}
            if first is not None and first != current:
                raise RuntimeError(f"Non-repeatable model or map for {name}")
            first = current
        if args.compare and first != expected:
            raise RuntimeError(f"Release mismatch for {name}: " +
                               ", ".join(k for k in expected if first[k] != expected[k]))
        print(name, len(first), "repeatable raw models and maps", flush=True)

if __name__ == "__main__":
    main()
