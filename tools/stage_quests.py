"""Install event staging on the final map data. Safe to repeat after partial builds."""
import json
from pathlib import Path

import kudo_staging as kudo
import phoenix_rendezvous as phoenix

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent / "_tools/rpgcobo-tool/project"
STEPS = kudo.OBJECTIVES + phoenix.OBJECTIVES + ("Leave the governor's rooms by the southwest stair.", phoenix.ESCORT)


def put(path, body):
    if not path.exists() or path.read_bytes() != body:
        path.write_bytes(body)


def write_objectives(project):
    registry = HERE / "_objectives.json"
    rows = json.loads(registry.read_bytes())
    for n, text in enumerate(STEPS, 250):
        if n == len(rows) + 1:
            rows.append(text)
        if n > len(rows) or rows[n-1] != text:
            raise ValueError(f"Resolve story objective ID {n} before rebuilding")
    put(registry, json.dumps(rows, ensure_ascii=False, indent=0).replace("\n", "\r\n").encode())
    out = project / "plugin/rokugan/RokuganObjectives.sk"
    head = out.read_text(encoding="utf-8").splitlines()[:2]
    put(out, ("\r\n".join(head + ["\t" + json.dumps(t, ensure_ascii=False) + "," for t in rows] + ["];", ""])).encode())


def apply(maps, gvars):
    kudo.apply(maps, gvars)
    phoenix.apply(maps, gvars)


def register(maps, root):
    project = Path(root)
    flags = project / "data/gvar.json"
    gvars = json.loads(flags.read_bytes())
    apply(maps, gvars)
    put(flags, json.dumps(gvars, ensure_ascii=False, indent=2).encode())
    write_objectives(project)
    kudo.write_room(project)


def install(project=PROJECT):
    data = project / "data"
    files = [data / name for name in ("map.json", "gvar.json")]
    values = [json.loads(f.read_bytes()) for f in files]
    apply(*values)
    write_objectives(project)
    kudo.write_room(project)
    for path, value in zip(files, values):
        put(path, json.dumps(value, ensure_ascii=False, indent=2).encode())


if __name__ == "__main__":
    install()
