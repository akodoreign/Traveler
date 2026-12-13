"""Print a readable script of the dialogue in one or more maps of the RPG-Cobo game, as reference for rebuilding it.

Reads main's map.json; writes nothing into the Unreal project. The dialogue is re-authored in Unreal by hand (with the
exposition pass); this only makes the original easy to read.

Usage: python -I dump_dialogue.py <main checkout> M100 [M101 ...] > out.md
"""
import json
import sys
from pathlib import Path


def text_of(cmd):
    t = cmd.get("text", "")
    return " ".join(t) if isinstance(t, list) else str(t)


def cond_of(c):
    if not isinstance(c, dict):
        return json.dumps(c, ensure_ascii=False)
    kind = c.get("cmd") or c.get("type") or ""
    keys = {k: v for k, v in c.items() if k not in ("cmd", "type")}
    return f"{kind} {json.dumps(keys, ensure_ascii=False)}"


def walk(cmds, out, depth):
    pad = "  " * depth
    for cmd in cmds or []:
        if not isinstance(cmd, dict):
            continue
        kind = cmd.get("cmd", "")
        if kind == "cmd_showmsg":
            name = cmd.get("name") or ""
            emo = f" [{cmd['emo']}]" if cmd.get("emo") else ""
            who = f"**{name}**{emo}: " if name else "_(narration)_ "
            out.append(f"{pad}- {who}{text_of(cmd)}")
        elif kind == "cmd_if":
            blocks = cmd.get("cmdblocks") or []
            conds = cmd.get("conds") or cmd.get("reqs") or cmd.get("cond")
            out.append(f"{pad}- IF {cond_of(conds) if conds else json.dumps({k: v for k, v in cmd.items() if k not in ('cmd', 'cmdblocks')}, ensure_ascii=False)[:200]}")
            for i, block in enumerate(blocks):
                if i > 0:
                    out.append(f"{pad}- ELSE")
                walk(block, out, depth + 1)
        elif kind == "cmd_choices":
            labels = [cmd.get(f"text{i}") for i in range(len(cmd.get("cmdblocks") or []))]
            blocks = cmd.get("cmdblocks") or []
            out.append(f"{pad}- CHOICE")
            for i, block in enumerate(blocks):
                label = labels[i] or f"#{i}"
                out.append(f"{pad}  - > {label}")
                walk(block, out, depth + 2)
        elif kind == "cmd_compute":
            out.append(f"{pad}- `set {cmd.get('lvar')} {cmd.get('op')} {json.dumps(cmd.get('rvar'))}`")
        elif kind == "cmd_memberop":
            action = "joins" if cmd.get("slot") is not None else "leaves"
            out.append(f"{pad}- `party: {cmd.get('playerid')} {action}`")
        elif kind.startswith("cmd_battle"):
            out.append(f"{pad}- `BATTLE group {cmd.get('gid')} on {cmd.get('mapid')}`")
        elif kind == "cmd_script":
            out.append(f"{pad}- `script: {cmd.get('code', '').strip()[:160]}`")
        elif kind in ("cmd_itemop", "cmd_moneyop", "cmd_mapmove"):
            fields = {k: v for k, v in cmd.items() if k != "cmd"}
            out.append(f"{pad}- `{kind[4:]} {json.dumps(fields, ensure_ascii=False)[:200]}`")
        elif "cmdblocks" in cmd:
            out.append(f"{pad}- `{kind}`")
            for block in cmd["cmdblocks"]:
                walk(block, out, depth + 1)
        elif "cmdblock" in cmd:
            out.append(f"{pad}- `{kind}`")
            walk(cmd["cmdblock"], out, depth + 1)


def main():
    root = Path(sys.argv[1])
    maps = json.loads((root / "_tools/rpgcobo-tool/project/data/map.json").read_text(encoding="utf-8"))
    for map_id in sys.argv[2:]:
        m = maps[map_id]
        print(f"# {map_id} — {m.get('name')}\n")
        print(f"camwork: `{json.dumps(m.get('camwork'))}` · weather: `{json.dumps(m.get('weather'))}`\n")
        events = m.get("event") or {}
        for key, ev in (events.items() if isinstance(events, dict) else enumerate(events)):
            pages = ev.get("page") or []
            lines = []
            for p, page in enumerate(pages):
                body = []
                walk(page.get("cmdblock"), body, 1)
                if any("cmd_showmsg" in json.dumps(c) for c in page.get("cmdblock") or []) and body:
                    reqs = page.get("reqs")
                    lines.append(f"- page {p} (trigger {page.get('trigger')}){' when ' + cond_of(reqs) if reqs else ''}")
                    lines.extend(body)
            if lines:
                print(f"## event {key} `{ev.get('name')}` at {json.dumps(ev.get('pos'))}\n")
                print("\n".join(lines))
                print()


if __name__ == "__main__":
    main()
