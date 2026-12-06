"""Delete explicitly rejected non-map previews from a selected scratch directory."""

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PREVIEW_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
MAP_COMPONENT = re.compile(r"(map|world|terrain|scenery|environment|rtpacks)", re.I)
PROTECTED_COMPONENTS = {".git", "project", "resource", "resources"}


def is_link(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


def no_links(root, relative):
    current = root
    for part in relative.parts:
        current = current / part
        if is_link(current):
            raise ValueError(f"Linked path is not allowed: {current}")
    return current


def tracked(path):
    try:
        relative = path.relative_to(REPO)
    except ValueError:
        return False
    result = subprocess.run(
        ["git", "-C", str(REPO), "ls-files", "--error-unmatch", "--", relative.as_posix()],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    if result.returncode not in (0, 1):
        raise RuntimeError("Unable to check whether the preview is tracked")
    return result.returncode == 0


def cleanup(root, records, apply=False):
    root = Path(root).absolute()
    for ancestor in (root, *root.parents):
        if is_link(ancestor):
            raise ValueError(f"Scratch root cannot traverse a link: {ancestor}")
    root = root.resolve(strict=True)
    if not root.is_dir() or root == Path(root.anchor) or root == REPO:
        raise ValueError("Choose a specific scratch directory, not a filesystem or repository root")
    if any(MAP_COMPONENT.search(part) or part.lower() in PROTECTED_COMPONENTS for part in root.parts):
        raise ValueError("Map and project asset directories are protected")
    probe = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    if probe.returncode == 0:
        raise ValueError("Scratch root must be outside a Git working tree")
    if probe.returncode != 128:
        raise RuntimeError("Unable to check scratch root for Git work")
    targets = []
    seen = set()
    for item in records:
        if item.get("status") != "rejected":
            continue
        if item.get("kind") != "non-map-preview":
            raise ValueError("Rejected maps and other asset types require separate review")
        raw = item.get("path")
        if not isinstance(raw, str) or not raw:
            raise ValueError("Rejected preview requires a relative path")
        relative = Path(raw)
        if relative.anchor or relative.drive or any(part in (".", "..") for part in relative.parts):
            raise ValueError(f"Unsafe relative path: {raw}")
        if any(MAP_COMPONENT.search(part) or part.lower() in PROTECTED_COMPONENTS for part in relative.parts):
            raise ValueError(f"Map-related path is protected: {raw}")
        path = no_links(root, relative)
        if path.suffix.lower() not in PREVIEW_SUFFIXES or not path.is_file():
            raise ValueError(f"Not a preview image: {raw}")
        if os.stat(path).st_nlink > 1:
            raise ValueError(f"Hard-linked preview is protected: {raw}")
        if path in seen or tracked(path):
            raise ValueError(f"Duplicate or tracked preview: {raw}")
        seen.add(path)
        expected = item.get("sha256")
        if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
            raise ValueError(f"Missing SHA-256 for rejected preview: {raw}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Rejected preview changed: {raw}")
        targets.append((path, expected))
    if apply:
        for path, expected in targets:
            no_links(root, path.relative_to(root))
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError(f"Rejected preview changed before deletion: {path}")
            path.unlink()
    return [path.relative_to(root).as_posix() for path, _ in targets]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch_root", help="Specific directory containing review candidates")
    parser.add_argument("receipt", help="JSON file containing a list of review records")
    parser.add_argument("--apply", action="store_true", help="Delete checked previews; default is dry run")
    args = parser.parse_args()
    records = json.loads(Path(args.receipt).read_text(encoding="utf-8"))
    if not isinstance(records, list) or not all(isinstance(item, dict) for item in records):
        raise ValueError("Review receipt must be a list of records")
    for path in cleanup(args.scratch_root, records, args.apply):
        print(("deleted " if args.apply else "would delete ") + path)


if __name__ == "__main__":
    main()
