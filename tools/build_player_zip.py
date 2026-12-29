"""Create a verified player-only ZIP from a pinned Traveler Git release.

Keep the engine tree, runtime manifest, launchers, notices, and docs exactly
as committed. Exclude development art/tooling outside the engine, never
package a working tree or personal saves, and never publish the archive.
"""
import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tempfile
import time
import zipfile
import zlib

ENGINE = "_tools/rpgcobo-tool/"
ROOT_FILES = {
    "Play Rokugan Traveler.bat", "Play Traveler - Laptop.bat",
    "version.json", "rt_manifest.json", "HOW TO PLAY.txt",
    "README.md", "LICENSE", "NOTICE.md",
}
REQUIRED_ENGINE = {
    "rpgcobo.exe", "sakanagl.dll", "boot.sk", "project/sakana.proj",
    "project/rt_pack.sk", "project/rtpacks/active.json",
}


@dataclass(frozen=True)
class Entry:
    mode: str
    oid: str
    size: int
    name: str


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def committed_tree(repo, ref):
    commit = git(repo, "rev-parse", "--verify", "--end-of-options",
                 ref + "^{commit}").decode("ascii").strip()
    rows = git(repo, "ls-tree", "-r", "-z", "-l", commit).split(b"\0")
    tree = {}
    for row in rows:
        if not row:
            continue
        meta, path = row.split(b"\t", 1)
        mode, kind, oid, size = meta.decode("ascii").split()
        name = path.decode("utf-8")
        if kind != "blob":
            # Any selected submodule is rejected below; it cannot be silently
            # omitted by git archive.
            size = "0"
        tree[name] = Entry(mode, oid, int(size), name)
    return commit, tree


def select_player(tree):
    included = {name: e for name, e in tree.items()
                if name.startswith(ENGINE) or name.startswith("docs/") or name in ROOT_FILES}
    for name, e in included.items():
        path = PurePosixPath(name)
        if (path.as_posix() != name or name.startswith("/") or
                any(part in ("", ".", "..") or "\\" in part for part in path.parts) or
                e.mode not in ("100644", "100755")):
            raise ValueError(f"Unsafe or nonregular tracked player path: {name}")
        if name.startswith(ENGINE):
            rest = name[len(ENGINE):].lower().split("/")
            if (rest[0] in {"savedata", "tmp"} or
                    rest[0] in {"client.json", "rt_version.json", "rt_manifest.json"} or
                    rest[-1].endswith(".local")):
                raise ValueError(f"Local save/config/temp file tracked in engine: {name}")
    missing = ROOT_FILES.union(ENGINE + n for n in REQUIRED_ENGINE) - included.keys()
    if missing:
        raise ValueError(f"Missing required player files: {sorted(missing)}")
    return included


def read_json(repo, commit, path):
    return json.loads(git(repo, "show", commit + ":" + path))


def managed(name):
    # Mirrors RokuganUpdate.updPath: updates only the engine folder and
    # skips locked executables, DLLs, launchers, local settings and sakana.proj.
    return name.startswith(ENGINE) and not name.lower().endswith(
        (".exe", ".dll", ".bat", ".ps1", ".psm1", ".local", "sakana.proj"))


def plan_release(repo, ref):
    commit, tree = committed_tree(repo, ref)
    player = select_player(tree)
    version = read_json(repo, commit, "version.json")
    manifest = read_json(repo, commit, "rt_manifest.json")
    if version["version"] != manifest["version"]:
        raise ValueError("Version and release manifest disagree")
    if version["version"] >= 462:
        required = {ENGINE + "addon/traveler_fsr.dll",
                    ENGINE + "addon/amd_fidelityfx_upscaler_dx12.dll"}
        if required - player.keys():
            raise ValueError("Required graphics DLLs missing from player ZIP")
    managed_files = {name: value for name, value in manifest["files"].items() if managed(name)}
    for name, (_, size) in managed_files.items():
        if name not in player or player[name].size != size:
            raise ValueError(f"Managed release file missing or size differs: {name}")
    for name in player:
        if managed(name) and name not in managed_files:
            raise ValueError(f"Engine file absent from release manifest: {name}")
    prefix = ENGINE + "project/rtpacks/"
    active = read_json(repo, commit, prefix + "active.json")
    for name, (size, _) in active["packs"].items():
        full = prefix + active["generation"] + "/" + name
        if full not in player or player[full].size != size:
            raise ValueError(f"Active pack missing or wrong-sized: {name}")
    total = sum(e.size for e in tree.values())
    include = sum(e.size for e in player.values())
    result = {
        "commit": commit, "build": version["version"], "release": version.get("release"),
        "generation": active["generation"], "player_files": len(player),
        "excluded_files": len(tree) - len(player), "full_tree_bytes": total,
        "player_bytes": include, "excluded_bytes": total - include,
        "managed_engine_files": len(managed_files),
    }
    return result, player, managed_files


def verify_archive(path, entries, managed_files, object_format="sha1", progress=print):
    with zipfile.ZipFile(path, "r", allowZip64=True) as archive:
        files = [row for row in archive.infolist() if not row.is_dir()]
        names = [row.filename for row in files]
        if len(names) != len(set(names)) or set(names) != set(entries):
            raise ValueError("ZIP contains missing, unexpected, or duplicate files")
        for i, row in enumerate(files, 1):
            e = entries[row.filename]
            if row.file_size != e.size:
                raise ValueError(f"ZIP file size mismatch: {row.filename}")
            sha = hashlib.new(object_format)
            sha.update(f"blob {e.size}\0".encode("ascii"))
            crc = 0
            with archive.open(row) as inp:
                while block := inp.read(1 << 20):
                    sha.update(block)
                    crc = zlib.crc32(block, crc)
            if sha.hexdigest() != e.oid:
                raise ValueError(f"ZIP blob differs from commit: {row.filename}")
            if row.filename in managed_files:
                want, _ = managed_files[row.filename]
                signed = crc - (1 << 32) if crc >= 1 << 31 else crc
                if str(signed) != str(want):
                    raise ValueError(f"ZIP file differs from updater CRC: {row.filename}")
            if progress and (i == len(files) or i % 1000 == 0):
                progress(f"Verified {i}/{len(files)} files")


def build_archive(repo, ref, output, level=1, progress=print):
    repo, output = Path(repo).resolve(), Path(output).resolve()
    if output.exists() or output.suffix.lower() != ".zip":
        raise ValueError("Supply a new .zip output path")
    if not 0 <= level <= 9:
        raise ValueError("ZIP compression level must be 0–9")
    result, entries, managed_files = plan_release(repo, ref)
    if shutil.disk_usage(output.parent).free < result["player_bytes"] + (64 << 20):
        raise OSError("Insufficient disk space for player archive")
    selectors = sorted(ROOT_FILES) + [ENGINE.rstrip("/")]
    if any(n.startswith("docs/") for n in entries):
        selectors.append("docs")
    object_format = git(repo, "rev-parse", "--show-object-format").decode().strip()
    if progress:
        progress(json.dumps(result, indent=2))
    with tempfile.TemporaryDirectory(prefix=".player-zip-", dir=output.parent) as work:
        temp = Path(work) / "player.zip"
        args = ["git", "-C", str(repo), "archive", "--format=zip", f"-{level}",
                "--output=" + str(temp), result["commit"], "--", *selectors]
        proc = subprocess.Popen(args)
        try:
            while proc.poll() is None:
                time.sleep(5)
                if progress and temp.exists():
                    progress(f"Writing ZIP: {temp.stat().st_size / (1 << 30):.2f} GiB")
            if proc.returncode:
                raise subprocess.CalledProcessError(proc.returncode, args)
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait()
        if progress:
            progress("Verifying every ZIP file against its Git blob and updater manifest...")
        verify_archive(temp, entries, managed_files, object_format, progress)
        # Same-volume hard link creates the final name atomically and fails
        # rather than overwriting an existing output. The temp name is cleaned.
        os.link(temp, output)
    result["zip_bytes"] = output.stat().st_size
    result["zip"] = str(output)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--ref", required=True, help="Release commit SHA or ref")
    parser.add_argument("--output", type=Path, help="New ZIP path; omit for plan only")
    parser.add_argument("--level", type=int, choices=range(10), default=1)
    args = parser.parse_args()
    if args.output is None:
        result, _, _ = plan_release(args.repo, args.ref)
    else:
        result = build_archive(args.repo, args.ref, args.output, args.level,
                               lambda message: print(message, flush=True))
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
