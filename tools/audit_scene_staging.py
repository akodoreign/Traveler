"""Inventory installed conversations and find likely unstaged action. No game or voice writes.

python -E tools/audit_scene_staging.py [--out DIRECTORY]
See docs/story/scene-staging.md for interpretation. Page and branch indexes start at zero.
"""
import argparse
import csv
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZIP_DEFLATED

from scene_review import annotate

PROJECT = Path(__file__).resolve().parents[1] / "_tools" / "rpgcobo-tool" / "project"
PATHS = dict(zip(("P10%d" % i for i in range(8)),
                 "Crab Crane Dragon Lion Phoenix Scorpion Unicorn Ronin".split()))
# Preserve both kinds of dialogue. A line prescribing the *next* objective or
# recalling the past is still indexed but does not itself prove a skipped trip.
ELAPSED = (r"(?:moments?|minutes?|hours?|days?|nights?|weeks?) (?:later|pass(?:es)?|(?:has|have) passed)|"
           r"another (?:day|night|morning|evening) of|later that (?:day|night|morning|evening)")
CUES = {
    "hour": r"\b(?:dawn|midday|midnight|noon|dusk|morning|evening|nightfall|sundown|sunrise|sunset|tonight|"
            rf"tomorrow|that night|next day|the second night|{ELAPSED}|next week|later|"
            r"at (?:first|last) light|after dark|a while passes|a few hours|by the time|first bell|third bell)\b",
    "place": r"\b(?:inn|tavern|bridge|road|shore|harbou?r|river(?:bank)?|upstairs|downstairs|hall|office|"
             r"shrine|dojo|garden|gate|room|doorway|corridor|stairs?|cave|courtyard|castle|camp|pier|dock[s]?|"
             r"town|well|stable[s]?|kitchen|tent|temple|scriptorium|market|house|chamber|village|cellar|quay|jetty)\b",
    "walk": r"\b(?:walks?|steps?|leaves|heads?|runs?|ride[s]?|slips? (?:out|away|past|through)|reaches|wanders?|returns?|"
            r"leads?|cross(?:es)?|follows?|climbs?|sets? out|goes|escorts?|comes? back|hurries|rush(?:es)?|"
            r"gets? up|stands? up|disappears?|emerges?|strides?|stagger[s]?|flees|drags?|turns? back|"
            r"walked|followed|follow(?:ing|s)|went|climbed|rode|ran|takes? (?:his|her|their) leave|running feet|"
            r"starts? (?:up|down) the (?:ridge|hill|trail|stairs)|pulls? (?:in|up)|rises? from|lands? flat|"
            r"fall(?:s|ing)? in (?:behind|beside)|stumbles? (?:to|into|out)|trots? (?:behind|ahead)|bolts? (?:out|through)|vault(?:s|ing)?|"
            r"slid(?:es?|ing) down|roll(?:s|ing)? (?:out|up|down)|huddles? (?:at|by|in|around)|"
            r"(?:flames?|fires?|lights?|spirits?) (?:drift|float|flicker|swirl)s? (?:over|across|around|above|toward)|"
            r"(?:fires?|lights?|lamps?|lanterns?) (?:go|goes|went) out|comes? at [A-Z]\w+ sideways|"
            r"crawl(?:s|ed|ing)? (?:into|through|out of|under)|turns? to leave|back(?:s|ing)? away|"
            r"(?:roof|ceiling|tunnel) (?:falls?|collapses|comes? down|gives? way))\b",
    "meet": r"\b(?:meets?|arrives?|comes? in|comes? by|enters?|waits?|greets?|kneels?|gathers?|assembles?|riders? muster|"
            r"(?:two|three|four) bands of (?:men|soldiers|deserters|bandits)|block(?:s|ing)? the (?:[\w-]+ )?(?:gate|path|road|bridge|pass)|"
            r"is brought|is taken|is led|walks? in|finds? (?:him|her|them)|is waiting|sits? down|bows?|"
            r"arrived|whispers? to|calling for|calls? on|sends? for|appears?|visits?|joins? (?:him|her|them)|"
            r"mobs? (?:it|him|her|them|the)|crowds? (?:round|around)|surrounds? (?:him|her|them|the))\b",
    "object": r"\b(?:hand(?:s|ed)? (?:out|over|back|him|her|you)|picks? up|sets? (?:down|up)|carr(?:y|ies)|"
              r"hand closes over|(?<!who )counts on (?:her|his|their) fingers?|counts (?:her|his|the|their) \w+|on (?:(?:a|the) )?[\w-]+['’]s back|"
              r"kicks? (?:her|him|an?|the)|unwraps?|"
              r"holds? (?:a |the )?(?:[\w-]+ ){1,3}up to the light|puts (?:it|them) down|"
              r"divid(?:es?|ing) (?:one|a|the) (?:[\w-]+ ){1,5}into|"
              r"(?:lamp|lantern|torch|candle)s? (?:[\w'’-]+ ){0,6}(?:is|are) burning|"
              r"pick(?:s|ing)? through (?:the |an? )?(?:ash(?:es)?|rubble|papers|wreckage|ruins)|"
              r"iron(?:s|ing)? (?:wet |damp )?(?:pages|paper|clothes)|(?:the )?lights form a line|(?:lights|lamps|lanterns|candles|they) go out one by one|"
              r"on (?:the |its )?(?:grip|hilt|blade|handle) (?:somebody|someone) (?:has )?carved|"
              r"throw(?:s|ing)? (?:those|these|the|that|his|her)|lets? (?:the|a) [\w-]+ go into|lurch(?:es)? upright|"
              r"takes?|gives?|brings?|brought|fetch(?:es)?|delivers?|passes? (?:him|her|you)|sends?|"
              r"awarded|prize(?=:)|"
              r"(?:is|was|starts?) packing|packs? up|packs (?:his|her|the)|orders? (?:tea|food)|lays? out|opens?|pays?|places?|puts? down|drops?|draws?|serves?|"
              r"cop(?:y|ies|ying|ied) (?:an?|the|his|her|their|my|from memory)|reads? (?:it |them )?(?:twice|again)|"
              r"raises? (?:a|the|his|her) (?:torch|cup|sword|hands?)|casts? (?:a spell|Path to Inner Peace)|drinks (?:the|his|her|a)|"
              r"brushes (?:his|her|their)|buckling (?:his |her )?armou?r|"
              r"pins? (?:up|another)|offers?|cooks?|pours?|delivered|writes?|tucks? away|reads? (?:the|a)|"
              r"hold(?:s|ing)? out|grab(?:s|bing)? (?:the|his|her|a)|scoop(?:s|ing)? up|"
              r"set(?:s|ting)? (?:a|an|the|her|his) (?:\w+ ){1,3}(?:up|down)|"
              r"(?:puts?|putting) (?:a |the )?saddle on|right(?:s|ing)? (?:a|the|her|his) (?:cart|wagon|boat|barrel))\b",
    "request": r"\b(?:meet me|come with|follow me|come back|take (?:this|it|them)|bring (?:this|me|it)|"
               r"wait (?:for|until|here)|speak (?:to|with)|go to|find (?:her|him)|return to|join me|"
               r"(?:will|can|could|would) you (?:please )?look for)\b",
    # Scene headings can skip a journey without using a movement verb.
    "change": r"\b(?:upstairs|downstairs|across the street|the next (?:day|morning|evening)|"
              rf"{ELAPSED}|back (?:in|at) the|the following (?:day|morning))\b|"
              r"^(?:an? |the )?(?:temple |abandoned )?scriptorium[.:,]",
}
CUES = {k: re.compile(v, re.I) for k, v in CUES.items()}
EXCLUDE = re.compile(r"^(?:objective:|next:|got |side quest|word on the road:|chapter |odd job|"
                     r"help for |\(a memory|if |once upon|\$|.*\b(?:years? ago|used to|would have|will answer the Guest|"
                     r"joins (?:your|the) party|in battle:|restored\.|is already in your party)\b)", re.I)
# Movement, a battle and a change of set end a continuous run. A zoom, wait or
# facial expression alone does not enact a trip. Keep those in the evidence.
CUT = {"cmd_mapmove", "cmd_battle1", "cmd_battle2", "cmd_move", "cmd_macro", "cmd_ret"}
SCRIPT_CUT = re.compile(r"Rokugan\.(?:miniGame|sceneWalk|travel|waitForSceneHour|innRestQuest|tideWait|runDance)\b")
STRINGS = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:[^"\\]|\\.)*"|\x60(?:[^\x60\\]|\\.)*\x60', re.S)
AUTHORING = Path(__file__).resolve().parents[1] / "docs/story"


def load(path):
    return json.loads(path.read_bytes())


def flatten(value, key=""):
    """Independent structural census, also handles non-event sources."""
    if isinstance(value, dict):
        yield key, value
        for k, child in value.items():
            yield from flatten(child, key + "/" + k)
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from flatten(child, key + "/" + str(i))
    elif isinstance(value, str):
        yield key, value


def cues(text):
    return {k for k, regex in CUES.items() if regex.search(text)}


def reqs(rows):
    return " & ".join("%s%s%s" % (r["lvar"], r["op"], r["rvar"]) if "lvar" in r else json.dumps(r)
                      for r in rows or [])


def indexes(plugins):
    data = plugins["RokuganMarkerData.sk"]
    path = defaultdict(set)
    for mid, pid in re.findall(r'(?:MK_PATH\.)?(M\d+)\s*(?:=|<-)\s*"(P\d+)"', data):
        path[mid].add(PATHS[pid])
    shared = data.split("MK_SHARED_PATH <- {", 1)[1].split("};", 1)[0]
    for mid, parties in re.findall(r'(M\d+)\s*=\s*(\[[^]]+\])', shared):
        path[mid].update(PATHS[x] for x in json.loads(parties))
    # Shortest route in the shipped marker table is not always story ownership.
    # The tribunal is shared, and the star field through the siege is Tamotsu's.
    path["M370"].update(("Scorpion", "Unicorn"))
    for i in range(399, 413):
        path["M%d" % i] = {"Unicorn"}
    for i in range(444, 457):
        path["M%d" % i].add("Finale")
    for mid in ("M098", "M099"):
        path[mid].add("Prologue / tutorial")
    clocks = plugins["RokuganDayNightData.sk"].split("DN_SCENES <- {", 1)[1].split("};", 1)[0]
    hours = {json.loads(s): h for s, h in re.findall(r'\[("(?:[^"\\]|\\.)*")\]\s*=\s*([\d.]+)', clocks)}
    quests = {}
    for name, text in plugins.items():
        sections = re.findall(r'JOURNAL_(?:QUESTS|SIDE)\s*<-\s*\[(.*?)\n\];', text, re.S)
        sections.extend(re.findall(r'JOURNAL_(?:QUESTS|SIDE)\.append\(\s*(\{.*?\})\s*\)', text, re.S))
        for section in sections:
            for row in re.findall(r'\{\s*id\s*=.*?\}', section, re.S):
                fields = dict(re.findall(r'(\w+)\s*=\s*("(?:[^"\\]|\\.)*"|\d+|null|\[[^]]*\])', row))
                q = {k: json.loads(v) for k, v in fields.items()}
                if q['id'] in quests or not q.get("done"):
                    raise ValueError("Duplicate or malformed Journal row: " + row)
                quests[q["id"]] = dict(q, source=name)
    return path, hours, quests


def authoring_index(text_refs, source):
    # Preserve production notes as well as speech. A line break, revised
    # wording or inline direction can defeat the exact-text reference.
    for section in ("production", "scripts", "sidestories", "storyboards"):
        for file in sorted((source / section).rglob("*.md")):
            title = ""
            for n, s in enumerate(file.read_text(encoding="utf-8-sig").splitlines(), 1):
                s = s.strip()
                if not s:
                    continue
                if s.startswith("#"):
                    title = s.strip("# ")
                t = re.sub(r"^[A-Z][A-Z .'\-]+:\s*", "", s).strip("* ")
                yield dict(file=file.relative_to(source).as_posix(), line=n, heading=title,
                           text=s, tags=sorted(cues(s)), exact=sorted(text_refs.get(t, ())))


def audit(project=PROJECT, source=AUTHORING):
    maps, macros = [load(project / "data" / (n + ".json")) for n in ("map", "macro")]
    maps.pop("_meta", None)
    macros.pop("_meta", None)
    plugin = project / "plugin" / "rokugan"
    plugins = {p.name: p.read_text(encoding="utf-8-sig") for p in sorted(plugin.glob("*.sk"))}
    path, hours, quests = indexes(plugins)
    models = load(project / "resource" / "enemy_pic.json")
    pages, actors, lines, reviews, extras, progress, folk, direct = [], [], [], [], [], [], [], []
    regions, choices = [], []
    census, walked = Counter(), Counter()
    writes, mentions = defaultdict(set), defaultdict(set)
    for root in maps, macros:
        census.update(c["cmd"] for _, c in flatten(root) if isinstance(c, dict) and "cmd" in c)

    def inspect(mid, eid, n, event, page):
        origin = "%s/%s/%d" % (mid, eid, n)
        gates = reqs(event.get("reqs0")) + " | " + reqs(page.get("reqs") or page.get("runreqs"))
        road = ", ".join(sorted(path[mid])) or ("Common" if mid == "macro" else "Other / shared")
        context = dict(road=road, ref=origin, map=maps.get(mid, {}).get("name", "Macro"),
                       model=event.get("mdlid"), pos=event.get("pos"), trigger=page.get("trigger"), gates=gates)
        counts, evidence = Counter(), []
        for flag in re.findall(r"\bG\d+\b", json.dumps([gates, page])):
            mentions[flag].add(origin)

        def block(cmds, address, branch):
            run = []

            def flush():
                # Stay inside a single uninterrupted block. Never combine sibling choices.
                active = [r for r in run if r["tags"] and not r["ignore"]]
                narr = [r for r in active if not r["speaker"]]
                hits = set(t for r in narr for t in r["tags"])
                verbs = hits & {"meet", "object", "walk"}
                requests = [r for r in active if r["speaker"] and "request" in r["tags"]]
                # Speaker-only stretches can hide stage directions and completed
                # journeys in dialogue. Keep them as a separate low-confidence lead.
                spoken = [r for r in active if r["speaker"] and set(r["tags"]) & {"object", "meet", "walk"}]
                spoken_hits = set(t for r in active if r["speaker"] for t in r["tags"])
                candidate = spoken and (len(spoken) >= 2 or spoken_hits & {"place", "hour"})
                if verbs or "change" in hits or ("hour" in hits and "place" in hits) or requests or candidate:
                    kind = "narration" if narr else "request" if requests else "spoken"
                    if not narr:
                        hits = spoken_hits
                    priority = (3 * ("hour" in hits) + 2 * ("place" in hits) + 2 * len(verbs) + 3 * ("change" in hits)
                                + min(3, len(narr)) + bool(requests))
                    reviews.append(dict(context, branch=branch, start=run[0]["at"], end=run[-1]["at"],
                                        score=priority, tags=sorted(hits), hours=[r["hour"] for r in run if r["hour"]],
                                        kind=kind, cues=" | ".join(r["text"] for r in active),
                                        directed=sum(bool(r["act"]) for r in run)))
                run.clear()

            for i, cmd in enumerate(cmds or []):
                at = address + str(i)
                kind = cmd["cmd"]
                counts[kind] += 1
                walked[kind] += 1
                if kind == "cmd_choices":
                    for field, text in cmd.items():
                        if re.fullmatch(r"text\d+", field):
                            answer = int(field[4:])
                            blocks = cmd.get("cmdblocks") or []
                            choices.append(dict(context, at=at, branch=branch, answer=answer, text=text,
                                                commands=len(blocks[answer]) if answer < len(blocks) else 0,
                                                tags=sorted(cues(text or ""))))
                code = cmd.get("code", "")
                if kind == "cmd_showmsg":
                    s, t = cmd.get("name", ""), cmd.get("text", "")
                    row = dict(context, at=at, branch=branch, speaker=s, text=t, act=cmd.get("act"),
                               zoom=cmd.get("zoom"), hour=hours.get(t[:60]) if not s else None,
                               tags=sorted(cues(t)), ignore=bool(EXCLUDE.match(t)))
                    lines.append(row)
                    run.append(row)
                else:
                    if kind in CUT or SCRIPT_CUT.search(code) or "cmdblocks" in cmd or "cmdblock" in cmd:
                        flush()
                    if kind == "cmd_compute" and str(cmd.get("lvar")).startswith("G"):
                        writes[cmd["lvar"]].add(origin)
                    for flag in re.findall(r'rpgvar\[\s*"(G\d+)"\s*\]\s*=(?!=)', code):
                        writes[flag].add(origin)
                    info = {k: v for k, v in cmd.items() if k not in ("cmd", "cmdblocks", "cmdblock")}
                    progress.append(dict(ref=origin, at=at, branch=branch, cmd=kind, details=info))
                    if kind in CUT or kind in ("cmd_anime", "cmd_cammot", "cmd_script", "cmd_itemop"):
                        evidence.append(at + " " + (code or kind[4:]))
                blocks = list(cmd.get("cmdblocks") or [])
                if "cmdblock" in cmd:
                    blocks.append(cmd["cmdblock"])
                for j, child in enumerate(blocks):
                    label = cmd.get("text%d" % j) or (("if " if j == 0 else "else ") + reqs(cmd.get("reqs"))
                                                     if kind == "cmd_if" else kind[4:])
                    block(child, "%s.%d/" % (at, j), branch + " > %d %s" % (j, label))
            flush()

        block(page.get("cmdblock"), "", "")
        pages.append(dict(context, commands=sum(counts.values()), messages=counts["cmd_showmsg"],
                          choices=counts["cmd_choices"], evidence=evidence))

    for mid, m in sorted(maps.items()):
        regions.append(dict(id=mid, map=m.get("name"), road=", ".join(sorted(path[mid])) or "Other / shared",
                            events=len(m.get("event") or {}), lighting=m.get("rsetid"),
                            plugins=[n for n, s in plugins.items() if mid in s and "Data" not in n]))
        for eid, e in sorted((m.get("event") or {}).items()):
            mdl = e.get("mdlid")
            name = models.get(mdl, {}).get("name") or {}
            # Stock villagers, followers and some quest actors speak from
            # event.msg without any event page or cmd_showmsg.
            if e.get("msg"):
                direct.append(dict(road=", ".join(sorted(path[mid])) or "Other / shared",
                                   ref=mid + "/" + eid, map=m.get("name"), model=mdl,
                                   speaker=name.get("en", name.get("ja", "")), pos=e.get("pos"),
                                   role=e.get("role"), movement=e.get("moveaction"), gates=reqs(e.get("reqs0")),
                                   text=e["msg"], tags=sorted(cues(e["msg"]))))
            actors.append(dict(ref=mid + "/" + eid, model=mdl, name=name.get("en", name.get("ja", "")),
                               pos=e.get("pos"), gates=reqs(e.get("reqs0")), role=e.get("role"), dest=e.get("dest")))
            for i, pg in enumerate(e.get("page") or []):
                inspect(mid, eid, i, e, pg)
    for key, macro in sorted(macros.items()):
        inspect("macro", key, 0, {}, macro)
    if census != walked:
        raise ValueError("Unvisited or double-counted commands: %s %s" % (census - walked, walked - census))

    def extra(source, at, t):
        extras.append(dict(source=source, at=at, text=t, tags=sorted(cues(t))))

    for name, text in plugins.items():
        line, previous = 1, 0
        for match in STRINGS.finditer(text):
            line += text.count("\n", previous, match.start())
            previous = match.start()
            if match[0][0] in ('"', chr(96)):
                extra(name, line, match[0][1:-1])
    for folder in ("trial/phoenix_trial", "sadane/sadane", "sumai/mawashi"):
        p = project / "resource" / (folder + ".json")
        for at, t in flatten(load(p)):
            if isinstance(t, str):
                extra(p.name, at, t)
    town_maps = sorted((plugin / "townlife").glob("M*.json"))
    residents = 0
    for p in town_maps:
        town = load(p)
        for resident in town["folk"]:
            residents += 1
            for variant in ("say", "late", "night", "gift"):
                phrases = resident.get(variant, [])
                for i, t in enumerate(phrases):
                    if variant == "gift" and i == 0:  # item id, not speech
                        continue
                    folk.append(dict(ref="%s/%s/%s/%d" % (town["map"], resident["id"], variant, i),
                                     speaker=resident["name"], model=resident["mdl"], schedule=resident["day"],
                                     item=phrases[0] if variant == "gift" else "", text=t, tags=sorted(cues(t))))
    seam = plugins["RokuganSeamstress.sk"]
    # seamSync writes the collected and completed phases indirectly via q.flags.
    for row in re.findall(r"flags\s*=\s*(\[[^]]+\])", plugins["RokuganSeamstressData.sk"]):
        flags = json.loads(row)
        if "rpgvar[q.flags[i]] = now[i]" in seam:
            for i in (2, 3):
                writes[flags[i]].add("RokuganSeamstress.sk/seamSync")
    journal = []
    for qid, q in sorted(quests.items()):
        for phase in ("taken", "step", "hunted", "done"):
            flags = q.get(phase)
            if not flags:
                continue
            for flag in flags if isinstance(flags, list) else [flags]:
                journal.append(dict(id=qid, title=q["title"], road=PATHS.get(q.get("who"), "Any"),
                                    source=q["source"], phase=phase, flag=flag, writers=sorted(writes[flag]),
                                    references=sorted(mentions[flag]),
                                    plugins=[n for n, s in plugins.items() if flag in s and "Data" not in n]))
    coverage = Counter()
    for r in lines:
        coverage.update(r["road"].split(", "))
    if not set(PATHS.values()) <= coverage.keys() or not quests or not hours:
        raise ValueError("Story path, Journal or day/night index missing")
    reviews.sort(key=lambda r: -r["score"])
    tracked = {c["details"]["rvar"] for c in progress if c["cmd"] == "cmd_compute"
               and c["details"].get("lvar") == "G1244" and isinstance(c["details"]["rvar"], int)}
    refs = defaultdict(set)
    for row in lines + folk + direct:
        if len(row["text"]) >= 16:
            refs[row["text"]].add(row["ref"])
    authored = list(authoring_index(refs, source))
    if len(direct) != sum(bool(e.get("msg")) for m in maps.values() for e in (m.get("event") or {}).values()):
        raise ValueError("Missing direct event speech")
    if len(lines) != census["cmd_showmsg"] or len(progress) + len(lines) != sum(census.values()):
        raise ValueError("Incomplete command index")
    decisions, checked = annotate(reviews, lines, progress)
    return dict(maps=regions, pages=pages, lines=lines, commands=progress, events=actors, review=reviews, journal=journal,
                decisions=decisions,
                direct=direct, literals=extras, townfolk=folk, choices=choices, authoring=authored), dict(
                maps=len(maps), macros=len(macros), paths=dict(coverage), commands=dict(walked), review=checked,
                town_maps=len(town_maps), residents=residents, source_files=len({r["file"] for r in authored}),
                clock_hooks=sum(r["hour"] is not None for r in lines),
                distinct_direct=len({r["text"] for r in direct}), direct_types=dict(Counter(r["movement"] for r in direct)),
                distinct_townfolk=len({r["text"] for r in folk}), candidates=dict(Counter(r["kind"] for r in reviews)),
                journal=len(quests), plugins=len(plugins), unlisted_tracking_ids=sorted(tracked - quests.keys() - {0}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="write UTF-8 CSV inventories and summary.json")
    parser.add_argument("--zip", type=Path, help="package the generated inventories and review guide (requires --out)")
    parser.add_argument("--strict", action="store_true", help="also fail on orphan quest IDs or unlinked phases")
    args = parser.parse_args()
    if args.zip and not args.out:
        parser.error("--zip requires --out")
    tables, summary = audit()
    summary["rows"] = {k: len(v) for k, v in tables.items()}
    summary["check_quest_links"] = [(q["id"], q["phase"]) for q in tables["journal"] if not q["writers"]]
    report = json.dumps(summary, indent=2, ensure_ascii=False)
    print(report)
    if args.out:
        args.out.mkdir(exist_ok=True, parents=True)
        (args.out / "summary.json").write_text(report + "\n", encoding="utf8")
        for name, rows in tables.items():
            with (args.out / (name + ".csv")).open("w", encoding="utf-8-sig", newline="") as f:
                out = csv.DictWriter(f, fieldnames=rows[0].keys())
                out.writeheader()
                for row in rows:
                    out.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list))
                                  else v for k, v in row.items()})
    if args.strict and (summary["check_quest_links"] or summary["unlisted_tracking_ids"]):
        raise SystemExit("Check unresolved quest references in summary.json")
    if args.zip:
        args.zip.parent.mkdir(exist_ok=True, parents=True)
        with ZipFile(args.zip, "w", compression=ZIP_DEFLATED) as bundle:
            bundle.write(AUTHORING / "scene-staging.md", "README.md")
            bundle.write(AUTHORING / "scene-findings.md", "scene-findings.md")
            bundle.write(args.out / "summary.json", "summary.json")
            for name in tables:
                bundle.write(args.out / (name + ".csv"), name + ".csv")


if __name__ == "__main__":
    main()
