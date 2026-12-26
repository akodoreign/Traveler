"""Stage a departing hireling when a successful recruitment replaces them.

Use the branch shape instead of its narration. The characters' original
lines, conditions, order of payments and awards remain in the map data.
"""
from kudo_staging import code, flag


def blocks(cmds):
    for item in cmds:
        for branch in item.get("cmdblocks") or ():
            yield from blocks(branch)
    yield cmds


def offers(maps):
    for mid, area in maps.items():
        if not isinstance(area, dict):
            continue
        for eid, event in (area.get("event") or {}).items():
            if not any(r.get("lvar") == "G293" and r["op"] == "!=" for r in event.get("reqs0") or ()):
                continue
            for pg in event.get("page") or ():
                for body in blocks(pg["cmdblock"]):
                    for i, cmd in enumerate(body[:-2]):
                        if (cmd["cmd"] == "cmd_if" and cmd["reqs"] == [flag("G293", 1, ">=")]
                                and body[i+1].get("lvar") == "G293" and body[i+2].get("lvar") == "G294"):
                            yield mid, eid, cmd["cmdblocks"][0], body[i+1]["rvar"], body[i+2]["rvar"]


def apply(maps):
    for mid, eid, branch, hire, charges in offers(maps):
        messages = [c for c in branch if c["cmd"] == "cmd_showmsg"]
        if len(messages) != 1 or hire <= 0 or charges <= 0:
            raise ValueError(f"Review the handoff at {mid} {eid}")
        staged = [code("::Rokugan.hireFarewell(false);"), messages[0],
                  code("::Rokugan.hireFarewell(true);")]
        if branch not in (messages, staged):
            raise ValueError(f"Unrecognized departure at {mid} {eid}")
        branch[:] = staged
