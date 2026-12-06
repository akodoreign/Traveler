"""Remove exact staging duplicates after their replacement is complete and retained."""

import argparse
import hashlib
import json
import os
import stat
import subprocess
from pathlib import Path

PROTECTED = {".git", "profiles", "rtpacks"}


def link(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


def root_path(raw, *, staging):
    path = Path(raw).absolute()
    for ancestor in (path, *path.parents):
        if link(ancestor):
            raise ValueError(f"Linked directory is protected: {ancestor}")
    path = path.resolve(strict=True)
    if not path.is_dir() or path == Path(path.anchor):
        raise ValueError("Choose a specific directory, not a filesystem root")
    if staging and any(part.lower() in PROTECTED for part in path.parts):
        raise ValueError("Profile, pack, and Git directories are protected")
    if staging:
        result = subprocess.run(["git", "-C", str(path), "rev-parse", "--show-toplevel"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if result.returncode == 0:
            raise ValueError("Staging directory must be outside a Git working tree")
        if result.returncode != 128:
            raise RuntimeError("Unable to check staging directory for Git work")
    return path


def file_path(root, raw, *, staging):
    if not isinstance(raw, str) or not raw:
        raise ValueError("A relative file path is required")
    relative = Path(raw)
    if relative.anchor or relative.drive or any(part in (".", "..") for part in relative.parts):
        raise ValueError(f"Unsafe path: {raw}")
    if staging and any(part.lower() in PROTECTED for part in relative.parts):
        raise ValueError(f"Protected staging path: {raw}")
    path = root
    for part in relative.parts:
        path /= part
        if link(path):
            raise ValueError(f"Linked path is protected: {path}")
    if not path.is_file():
        raise ValueError(f"Not a file: {path}")
    if staging and os.stat(path).st_nlink > 1:
        raise ValueError(f"Hard-linked staging file is protected: {path}")
    return path


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def cleanup(stage, retained, receipt, apply=False):
    if receipt.get("status") != "completed" or not receipt.get("completion_evidence"):
        raise ValueError("An explicit completion and its evidence are required")
    files = receipt.get("files")
    if not isinstance(files, list) or not files:
        raise ValueError("The receipt must enumerate exact files")
    stage = root_path(stage, staging=True)
    retained = root_path(retained, staging=False)
    if stage == retained or stage in retained.parents or retained in stage.parents:
        raise ValueError("Staging and retained directories must be separate")
    targets, seen = [], set()
    for item in files:
        if not isinstance(item, dict):
            raise ValueError("Invalid file record")
        source = file_path(stage, item.get("path"), staging=True)
        copy = file_path(retained, item.get("retained_path"), staging=False)
        expected = item.get("sha256")
        if not isinstance(expected, str) or len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
            raise ValueError("Each file requires its lowercase SHA-256")
        if source in seen or source == copy:
            raise ValueError(f"Duplicate staging file: {source}")
        seen.add(source)
        if sha256(source) != expected or sha256(copy) != expected:
            raise ValueError(f"Staging or retained file changed: {source}")
        targets.append((source, copy, expected))
    if apply:
        for source, copy, expected in targets:
            file_path(stage, str(source.relative_to(stage)), staging=True)
            file_path(retained, str(copy.relative_to(retained)), staging=False)
            if sha256(source) != expected or sha256(copy) != expected:
                raise ValueError(f"Staging or retained file changed before deletion: {source}")
            source.unlink()
    return [str(source.relative_to(stage)) for source, _, _ in targets]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage")
    parser.add_argument("retained")
    parser.add_argument("receipt")
    parser.add_argument("--apply", action="store_true", help="Delete checked duplicates; default is dry run")
    args = parser.parse_args()
    receipt = json.loads(Path(args.receipt).read_text(encoding="utf-8"))
    if not isinstance(receipt, dict):
        raise ValueError("Completion receipt must be an object")
    for path in cleanup(args.stage, args.retained, receipt, args.apply):
        print(("deleted " if args.apply else "would delete ") + path, flush=True)


if __name__ == "__main__":
    main()
