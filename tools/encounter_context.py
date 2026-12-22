"""Who fights each random-encounter row, and at what level: every (map, group index) in gen_maps.ENCOUNTERS gets one
or more contexts (lead, companions, level, rtvar flags, foes, with or without Togashi Yosai), each value with a
source string. A value nothing in the project states is marked "guess". tools/balance_encounters.py plans its fights
from here; its hand-typed PARTY table wins wherever it applies.

python -E tools/encounter_context.py [--summary] [--compare] [--csv PATH] [--outliers PATH]"""
import contextlib
import csv
import io
import json
import math
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project", "data"))
sys.path.insert(0, HERE)
with contextlib.redirect_stdout(io.StringIO()):
    import gen_maps as gm  # noqa: E402
import ladders  # noqa: E402

ALL8 = ["P%d" % i for i in range(100, 108)]
YOSAI = "P132"
GUARD = {"P104": "P131", "P106": "P140"}      # user rule: Haruki / Tamotsu are never without their guard


def _load(name):
    with open(os.path.join(DATA, name + ".json"), encoding="utf-8-sig") as f:
        return json.load(f)


ENEMY, WEAPON, ARMOR, STORE, PLAYER = (_load(n) for n in ("enemy", "weapon", "armor", "store", "player"))

# ------------------------------------------------------------------------------------------- ladders
# done flag -> (path, stage 1-4, {map: (lo, hi)})
STAGES = {}
for _i, (_path, _done, _maps) in enumerate(ladders.LADDERS):
    _stage = 1 if _i < 8 else 2 if _i < 15 else 3 if _i < 23 else 4
    STAGES[_done] = (_path, _stage, {m: (lo, hi) for m, lo, hi in _maps})
PATH_PID = gm.LADDER_PID_EARLY
PID_PATH = {v: k for k, v in PATH_PID.items()}


def stage_flag(pid, stage):
    return next((f for f, (p, s, _m) in STAGES.items() if p == PID_PATH[pid] and s == stage), None)


def band(flag):
    maps = STAGES[flag][2]
    return min(v[0] for v in maps.values()), max(v[1] for v in maps.values())


# ------------------------------------------------------------------------------------------- the chapter maps
# Chapter title cards in gen_maps ("Recommended level N"); Lion Ch2 has no card (ladders.py: Ch2 recommends 18-20).
CARD = {"P100": {2: 18, 3: 25, 4: 34}, "P101": {2: 20, 3: 30, 4: 41}, "P102": {2: 20, 3: 30, 4: 41},
        "P103": {2: 20, 3: 30, 4: 41}, "P104": {2: 20, 3: 30, 4: 41}, "P105": {2: 20, 3: 30, 4: 40},
        "P106": {2: 22, 3: 30, 4: 41}, "P107": {2: 20, 3: 30, 4: 40}}
CHAPTER = {}                 # (map, lead) -> (stage, level step, companions, party evidence, suffix, view flags)


def _ch(lead, stage, maps, comps=(), why="no join() in this chapter", suffix="", flags=None, steps=None):
    for k, mid in enumerate(maps.split()):
        step = steps[k] if steps else min(k, 3)
        CHAPTER[(mid, lead)] = (stage, step, list(comps), why, suffix, dict(flags or {}))


# Togashi Yosai (P132) is never listed here: yosai_rule() adds him. Ch1 has no title card: the "step" is the level
# itself, estimated from the road's order (guess).
_ch("P100", 1, "M102 M130 M131 M132", steps=[2, 5, 6, 7])
_ch("P101", 1, "M201 M203 M204", steps=[2, 4, 5])
_ch("P102", 1, "M309 M310 M311 M312", steps=[3, 4, 5, 5])
_ch("P103", 1, "M250 M251", ["P104"], "cross_join P104 S02_CL1..S07_CL1", steps=[5, 6])
_ch("P104", 1, "M251", ["P131"], "join P131 S03_PHX1", ":phx", {"G585": 1, "G588": 1}, [2])
_ch("P104", 1, "M250", ["P131"], "join P131 S03_PHX1", ":phx", {"G585": 1, "G588": 1}, [3])
_ch("P104", 1, "M278 M279", ["P131", "P103"], "join P131 S03_PHX1; cross_join P103 ARRIVE_PHX1..S08_PHX1", "",
    {"G585": 1, "G588": 1}, [5, 6])
_ch("P105", 1, "M348 M350", steps=[2, 4])
_ch("P105", 1, "M356 M357", ["P136"], "join P136 S05_JOIN", steps=[6, 7])
_ch("P106", 1, "M390", ["P140"], "join P140 S01_UNI1", steps=[4])
_ch("P106", 1, "M397", ["P140", "P138"], "join P140 S01_UNI1; join P138 after the bombing", steps=[7])
_ch("P107", 1, "M419 M420", flags={"G1039": 1}, steps=[5, 6])

_ch("P100", 2, "M140", ["P123"], "join P123 S01 Ch2")
_ch("P100", 2, "M148 M149", ["P123", "P124", "P120"], "join P123/P124, P120 if G208 (S07)", steps=[1, 2])
_ch("P101", 2, "M216")
_ch("P101", 2, "M212", ["P100", "P123"], "cross_join P100 + join P123 at S02_BRIDGE", steps=[1])
_ch("P101", 2, "M214", ["P100"], "cross_join P100 S02_BRIDGE..S07_CR2 (P123 may have left)", steps=[2])
_ch("P102", 2, "M318 M319")
_ch("P103", 2, "M254 M261")
_ch("P104", 2, "M283 M284", ["P131"], "join P131 S01_PHX2")
_ch("P105", 2, "M359 M361")
_ch("P105", 2, "M365 M366", ["P137"], "join P137 S05_JOIN2", steps=[2, 3])
_ch("P106", 2, "M368 M374 M377", ["P140", "P138", "P105"], "Ryuko, Rin; cross_join P105 S01_UNI2..VERDICT_U2", ":uni",
    {"G967": 1})
_ch("P107", 2, "M422 M425 M428", flags={"G1039": 1})

_ch("P100", 3, "M171 M172", ["P122"], "join P122 (or P125 Gonta: player's pick)", steps=[0, 0])
_ch("P100", 3, "M173", ["P122"], "join P122 (or P125 Gonta)", steps=[1])
_ch("P100", 3, "M176", ["P122", "P126"], "join P122, P126 (boss road)", steps=[2])
_ch("P101", 3, "M222 M225 M226")
_ch("P102", 3, "M333 M334 M335", why="Ushimo only on G793 rows")
_ch("P103", 3, "M266 M269 M270")
_ch("P104", 3, "M289 M291 M292 M293", ["P131"], "join P131 S01_PHX3")
_ch("P105", 3, "M368 M374 M377", ["P138", "P106"], "join P138 + cross_join P106 S01_JOIN3..VERDICT")
_ch("P106", 3, "M399 M400 M401 M405 M406", ["P140", "P138"], "Ryuko and Rin", "", {"G967": 1},
    steps=[0, 1, 1, 2, 3])
_ch("P107", 3, "M429 M431 M432 M433 M434 M435", flags={"G1039": 1}, steps=[0, 1, 1, 2, 3, 3])

_ch("P100", 4, "M152", ["P120", "P123"], "join P120/P123 Ch4")
_ch("P101", 4, "M231 M232 M233")
_ch("P102", 4, "M340")
_ch("P103", 4, "M272")
_ch("P104", 4, "M298 M299", ["P133"], "join P133 S01_PHX4")
_ch("P105", 4, "M380 M382 M384 M385", ["P102"], "cross_join P102 S02_SCP4..S08_SCP4")
_ch("P106", 4, "M409 M410", ["P140", "P138"], "Ryuko and Rin", "", {"G967": 1, "G999": 1})
_ch("P107", 4, "M437", flags={"G1039": 1, "G1092": 4})

SEA = {"M490": "P101", "M491": "P101", "M492": "P102", "M493": "P101", "M494": "P101"}
MAZE = list(gm.MAZE)
FINALE = {"M444": (51, "PARTY table level"), "M447": (56, "PARTY table level"),
          "M448": (56, "same rows as M447 (PARTY level)"), "M449": (57, "M447 + road order, guess"),
          "M450": (58, "M447 + road order, guess")}
POSTGAME = {"M458": 61, "M459": 63, "M460": 65, "M461": 69, "M462": 72}
DRAGON_INK = ("M333", "M334", "M335")


# ------------------------------------------------------------------------------------------- rows
def rows():
    for mid in sorted(gm.ENCOUNTERS):
        for i, row in enumerate(gm.ENCOUNTERS[mid][1]):
            yield mid, i + 1, row


def cond(row):
    return row[3] if len(row) > 3 else {}


def required(row):
    return {cond(row)[k] for k in ("rt_if", "rt_if2") if k in cond(row)}


def forbidden(row):
    return {cond(row)[k] for k in ("rt_ifnot", "rt_ifnot2") if k in cond(row)}


def satisfied(row, on):
    """RokuganField raiseEncounter: every rt_if* set, every rt_ifnot* clear."""
    return required(row) <= on and not (forbidden(row) & on)


def unreachable(row):
    """A path's later done flag implies its earlier ones; a row needing what it forbids never rolls."""
    need = set(required(row))
    for f in list(need):
        if f in STAGES:
            path, stage, _m = STAGES[f]
            need |= {g for g, (p, s, _x) in STAGES.items() if p == path and s < stage}
    return sorted(need & forbidden(row))


def _lv_in_name(name):
    m = re.search(r"\(Lv (\d+)\)", name)
    return int(m.group(1)) if m else None


def foe_level(eid):
    return int(ENEMY[eid]["LV"])


def _ctx(mid, gid, row, kind, key, lead, comps, level, flags, src_level, src_party, src_flags):
    flags, comps = dict(flags), list(comps)
    for f in sorted(required(row)):
        flags.setdefault(f, 1)
    return {"map": mid, "gid": gid, "key": key, "name": row[0], "kind": kind, "lead": lead, "party": comps,
            "level": level, "flags": flags, "foes": list(row[1]), "foe_lv": [foe_level(e) for e in row[1]],
            "src_level": src_level, "src_party": src_party, "src_flags": src_flags}


def _guarded(c):
    """Haruki and Tamotsu never travel without their guard (user rule; the full-party finale maps are exempt)."""
    g = GUARD.get(c["lead"])
    if g and g not in c["party"] and len(c["party"]) < 7:
        c["party"].insert(0, g)
        c["src_party"] += "; %s added by user rule (the script has leave() between chapters)" % g
    return c


def _chapter_level(lead, stage, step):
    if stage == 1:
        return step, "Ch1 road order, guess"
    base = CARD[lead][stage]
    if step:
        return base + step, "chapter card Lv %d + %d for road order, guess" % (base, step)
    if lead == "P103" and stage == 2:
        return base, "no Lion Ch2 card: ladders.py Ch2 recommends 18-20, guess"
    return base, "chapter card Lv %d (gen_maps)" % base


def _lead_for(mid, row):
    """Which path's view of a map a row belongs to."""
    leads = [p for (m, p) in CHAPTER if m == mid]
    if not leads:
        return None
    if mid in ("M250", "M251"):
        return "P104" if "G585" in required(row) else "P103"
    if mid in ("M368", "M374", "M377"):
        return "P106" if "G967" in required(row) else "P105"
    return leads[0]


def _chapter_ctx(mid, gid, row):
    lead = _lead_for(mid, row)
    stage, step, comps, why, suffix, view = CHAPTER[(mid, lead)]
    flags, kind, src_party = dict(view), "story", "%s Ch%d map; %s" % (PID_PATH[lead], stage, why)
    done = [f for f in required(row) if f in STAGES]
    lv_name = _lv_in_name(row[0])
    if done:                                                                        # a ladder (post-chapter) row
        flag, kind = done[0], "ladder"
        lo, hi = STAGES[flag][2].get(mid, band(flag))
        if lv_name:
            level, src_level = lv_name, "ladders.py LADDERS %s %d-%d" % (flag, lo, hi)
        else:
            level, src_level = (lo + hi) // 2, "ladders.py LADDERS %s mid of %d-%d" % (flag, lo, hi)
        comps, src_party = [], "chapter done: companions and guests have left (leave/cross_leave)"
    elif "G049" in required(row):
        kind, level = "ladder", max(foe_level(e) for e in row[1])
        src_level = "Egg Caves ladder (G049): its foes' level, guess"
    else:
        level, src_level = _chapter_level(lead, stage, step)
    if mid in DRAGON_INK:
        if "G793" in required(row):
            comps, src_party = ["P134"], "rt_if G793: Ushimo joined (USHIMO_JOINS)"
        elif "G793" in forbidden(row):
            comps, src_party, suffix = [], "rt_ifnot G793: Gendo without Ushimo", ":solo"
    return _ctx(mid, gid, row, kind, mid + suffix, lead, comps, level, flags, src_level, src_party,
                "row conditions + path view flags")


def _source_index():
    """row name -> [(map, gid, row)] over the chapter maps: routes and caves re-use those rows."""
    out = {}
    for mid, gid, row in rows():
        if _lead_for(mid, row):
            out.setdefault(row[0], []).append((mid, gid, row))
    return out


SOURCE = _source_index()


def _route_ctx(mid, gid, row):
    pids = [p for end in gm.ROUTE_PATHS[mid] for p in end]
    kind = "route" if mid <= "M479" else "cave"
    tier = gm.ROUTE_START_TIER[mid]
    lv_name, out = _lv_in_name(row[0]), []

    def add(pid, level, src_level, why):
        out.append(_ctx(mid, gid, row, kind, mid, pid, [], level, {}, src_level,
                        "ROUTES hub pids; %s, chapter companions not counted" % why, "row conditions"))

    hits = [h for h in SOURCE.get(row[0], []) if _lead_for(h[0], h[2]) in pids]
    if hits:                                                                        # a chapter row, re-used
        smid, sgid, srow = hits[0]
        pid = _lead_for(smid, srow)
        if lv_name:
            add(pid, lv_name, "ladders.py LADDERS level in the row name", "row from %s" % smid)
        else:
            base = _chapter_ctx(smid, sgid, srow)
            add(pid, base["level"], "as %s: %s" % (smid, base["src_level"]), "row from %s" % smid)
        return out
    done = [f for f in required(row) if f in STAGES and PATH_PID[STAGES[f][0]] in pids]
    if done:                                                                        # a route's own foes (new_foes)
        lo, hi = band(done[0])
        add(PATH_PID[STAGES[done[0]][0]], (lo + hi) // 2, "ladders.py band %d-%d of %s, mid" % (lo, hi, done[0]),
            "path of rt_if")
        return out
    for pid in pids:
        flag = stage_flag(pid, max(tier, 1))
        if flag:
            lo, hi = band(flag)
            add(pid, (lo + hi) // 2, "route tier %d: ladders.py band %d-%d of %s, mid, guess" % (tier, lo, hi, flag),
                "either hub's path")
    if not out:
        add(pids[0], max(foe_level(e) for e in row[1]), "no ladder band: the foes' level, guess", "first hub")
    return out


def _base(mid, gid, row):
    if mid in gm.ROUTE_PATHS:
        return _route_ctx(mid, gid, row)
    if mid in SEA:
        lead = SEA[mid]
        return [_ctx(mid, gid, row, "sea", mid, lead, [], 21 if lead == "P102" else 30, {},
                     "sea chapter (Crane Ch3 card 30 / Mantis ferry Dragon Ch2), guess",
                     "crane_port helm / mantis_sea docstring; who sails is inferred, guess", "none")]
    if mid == "M796":
        return [_ctx(mid, gid, row, "story", mid, "P104", ["P131"], 22, {},
                     "Phoenix Ch2 card 20, late on the mountain path, guess", "join P131 S01_PHX2", "none")]
    if mid in FINALE:
        level, why = FINALE[mid]
        return [_ctx(mid, gid, row, "story", mid, "P100", ALL8[1:], level, {"G1162": 1, "G1363": 1}, why,
                     "fJoinAll puts all 8 travelers in members (G1363)", "G1162 as PARTY")]
    if mid in POSTGAME or mid in MAZE:
        level = POSTGAME.get(mid, POSTGAME["M459"])
        if "G1218" in required(row):                             # deep_foes.py: after the castle, at the foes' level
            level = max(foe_level(e) for e in row[1])
        why = "PARTY table level (post-game card Lv 61+)" if mid in POSTGAME else "shared table with M459 (PARTY level)"
        return [_ctx(mid, gid, row, "postgame", mid, "P100", ALL8[1:], level, {"G1162": 1, "G1363": 1}, why,
                     "clear save: fJoinAll, all 8 travelers", "G1162 as PARTY")]
    if _lead_for(mid, row):
        return [_chapter_ctx(mid, gid, row)]
    lv = max(foe_level(e) for e in row[1])
    return [_ctx(mid, gid, row, "story", mid, "P100", [], lv, {}, "nothing known: foe level, guess", "guess", "guess")]


def derive(mid, gid, row):
    """Contexts from the project's own data (no Yosai yet), without the harness's PARTY table (except the finale and
    post-game levels)."""
    return [_guarded(c) for c in _base(mid, gid, row)]


# ------------------------------------------------------------------------------------------- Togashi Yosai
def yosai_rule(c):
    """(variants the game allows: ("with", "without"), ("with",) or () for n/a, reason)."""
    mid, lead, ladder = c["map"], c["lead"], c["kind"] == "ladder"
    size = 1 + len([p for p in c["party"] if p != YOSAI])
    if mid in FINALE or mid in POSTGAME or mid in MAZE:
        return (), "finale onward: the travelers fill the party; he waits at the shrine (gen_maps JOURNEY_GATHER)"
    if lead == "P102":
        if mid in DRAGON_INK and not ladder:
            return (), "lost in the ink, G759 (gen_maps leave P132 PORTAL_DGN2 until S01_DGN4 rejoin)"
        if ladder and mid != "M340":
            return ("with", "without"), ("post-chapter: with him, or without while G759 is set (lost in the ink, "
                                         "Ch2 portal to Ch4)")
        return ("with",), ("mandatory: joins at the dump (S03_DGN1) / rejoins (S01_DGN4); no dismiss, "
                           "YOSAI_STEPS_OUT only above 4")
    if size >= 4:
        return (), "party already full (%d): he steps out above 4 (YOSAI_STEPS_OUT)" % size
    if mid == "M201" and not ladder:
        return (), "before the first Yosai inn on the Crane road (M202 Pleasant Eaves)"
    if lead == "P105" and mid in ("M380", "M382", "M384", "M385") and not ladder:
        return ("with", "without"), "story join YOSAI_COMES at S02_SCP4 (skipped if G963)"
    if lead in ("P105", "P106", "P107"):
        return ("with", "without"), "optional: inn hire (yosai_inn) needs G607, so only once met on another road"
    return ("with", "without"), "optional: inn hire (yosai_inn), first met on this road's Ch1 inn (YOSAI_MEET)"


def variants(c):
    """c (with or without Yosai already in it) and the other legal variant(s); c keeps "as_written"."""
    legal, why = yosai_rule(c)
    others = [p for p in c["party"] if p != YOSAI]
    has = YOSAI in c["party"]
    out = [dict(c, yosai="with" if has else "without" if legal else "n/a", yosai_reason=why, as_written=True)]
    for v in legal:
        if (v == "with") != has:
            x = {k: val for k, val in out[0].items() if k not in ("party_spec",)}
            x.update(party=others + ([YOSAI] if v == "with" else []), yosai=v, as_written=False)
            out.append(x)
    return out


def _derived_variants(c):
    """A derived context has no "as written" form: exactly the legal variants."""
    legal, why = yosai_rule(c)
    if not legal:
        return [dict(c, yosai="n/a", yosai_reason=why, as_written=False)]
    return [dict(c, party=c["party"] + ([YOSAI] if v == "with" else []), yosai=v, yosai_reason=why, as_written=False)
            for v in legal]


# ------------------------------------------------------------------------------------------- party specs
def parse_spec(spec):
    """'lead P101;party P123;equip P101+0+W130' -> (lead, [companions], {(pid, slot): item})"""
    lead, party, equip = "P100", [], {}
    for part in filter(None, (p.strip() for p in spec.split(";"))):
        word, _, rest = part.partition(" ")
        if not rest:
            party += word.split(",")
        elif word == "lead":
            lead = rest
        elif word == "party":
            party += rest.split(",")
        elif word == "equip":
            for e in rest.split(","):
                pid, slot, item = e.split("+")
                equip[(pid, int(slot))] = item
    return lead, party, equip


def format_spec(lead, party, equip):
    parts = ([] if lead == "P100" else ["lead " + lead]) + (["party " + ",".join(party)] if party else [])
    if equip:
        parts.append("equip " + ",".join("%s+%d+%s" % (p, s, i) for (p, s), i in sorted(equip.items())))
    return ";".join(parts)


# Jobs (user 2026-12-21: the fights were "not considering job and traits from jobs in combat, everyone is just getting
# fast strike and extra exp"): a traveler wears their own job (job.json rt_owner) at the level that job has by then, and
# the trait it teaches at job Lv 10 beside Strike First. Companions join wearing theirs at the same levels
# (RokuganJobs.sk companionJob, JOB_AT = JOB_LEVELS). JOB_LEVELS: the character level each job level is reached at, from the engine's EXP curves and the EXP / job EXP
# of the encounter groups around each level (own job worn from the start; bosses and quest EXP not counted).
JOB_LEVELS = [(50, 10), (39, 9), (30, 8), (23, 7), (17, 6), (13, 5), (10, 4), (6, 3), (4, 2), (1, 1)]
JOB = json.load(open(os.path.join(DATA, "job.json"), encoding="utf-8"))
OWN_JOB = {pid: jid for jid, j in JOB.items() if jid[0] == "J" for pid in j.get("rt_owner") or []}


def job_level(level):
    return next(jl for lv, jl in JOB_LEVELS if level >= lv)


def jobs_spec(spec, level):
    """The -rt party spec with the party's jobs and traits added: '...;job P100+J010+6'."""
    lead, party, _equip = parse_spec(spec)
    jl, out = job_level(level), []
    for pid in [lead] + party:
        jid = OWN_JOB.get(pid)
        if not jid:
            continue
        out.append("%s+%s+%d" % (pid, jid, jl))
        trait = [o["jobid"] for o in JOB[jid]["lvoption"] if o["opttype"] == "opt_getjob" and jl >= int(o["LV"])]
        out += ["%s+%s+1+2" % (pid, t) for t in trait]
    if party and not spec.startswith(("lead", "party", "equip")):
        spec = "party " + spec
    return ";".join(filter(None, [spec, "job " + ",".join(out) if out else ""]))


# Story gear the existing PARTY entries already give a lead: (from level, slot, item).
STORY_GEAR = {"P101": [(30, 0, "W130")], "P103": [(22, 0, "W137"), (27, 4, "A119"), (41, 0, "W138")],
              "P107": [(41, 0, "W134")]}
# RokuganField FKIT: the arrival kit (weapon slot 0, body slot 3) a guest or an unwalked traveler gets.
FKIT = {"P100": ("W127", "A116"), "P101": ("W131", "A141"), "P102": ("W144", "A141"), "P103": ("W134", "A135"),
        "P104": ("W144", "A140"), "P105": ("W147", "A180"), "P106": ("W135", "A159"), "P107": ("W134", "A141")}
# store.json ids by (path, shop tier) - the tags gen_data's store() names and the storyboards give them.
SHOPS = {"Crab": {1: "R100 R102", 2: "R110 R111 R118", 3: "R113", 4: "R114"},
         "Crane": {1: "R115", 2: "R116", 3: "R119", 4: "R123 R124"},
         "Lion": {1: "R126", 2: "R129", 3: "R166", 4: "R132"},
         "Phoenix": {1: "R128", 2: "R134 R135", 3: "R136", 4: "R137"},
         "Dragon": {1: "R138", 2: "R139", 3: "R141", 4: "R142 R143"},
         "Scorpion": {1: "R144 R146", 2: "R151", 3: "R152", 4: "R154"},
         "Unicorn": {1: "R156", 2: "R149", 3: "R153 R158", 4: "R159"},
         "Ronin": {1: "R162", 2: "R164", 3: "R166", 4: "R168"},
         "Finale": {5: "R170"}}


def gear_tier(level):
    return 1 if level < 18 else 2 if level < 28 else 3 if level < 40 else 4 if level < 54 else 5


def _item(iid):
    return WEAPON.get(iid) or ARMOR.get(iid)


def _power(iid):
    x = _item(iid) if iid else None
    return 0 if not x else (x.get("PATK", 0) if iid[0] == "W" else x.get("PDEF", 0))


def _shop_items(path, tier):
    own = [r for t, ids in SHOPS[path].items() if t <= tier for r in ids.split()]
    if tier >= 5:
        own += SHOPS["Finale"][5].split()
    return {x["dataid"] for r in own if r in STORE for x in STORE[r].get("items", [])}


def _any_items(tier):
    return set().union(*(_shop_items(p, tier) for p in SHOPS if p != "Finale"))


def _best(path, tier, types, cur):
    for pool in (_shop_items(path, tier), _any_items(tier)):
        ok = [i for i in pool if _item(i) and _item(i)["eqtype"] in types]
        if ok:
            top = max(ok, key=lambda i: (_power(i), i))
            return top if _power(top) > _power(cur) else None
    return None


def typical_equip(lead, party, level, equip):
    """Shop gear of the lead's road up to this level's tier, never worse than what the minimum build holds."""
    out, tier, path = dict(equip), gear_tier(level), PID_PATH[lead]
    for pid in [lead] + party:
        start = (PLAYER[pid]["equips"] + [None] * 5)[:5]
        heavy_ok = PLAYER[pid].get("eqtypebits", -1) >> 15 & 1
        weapon = out.get((pid, 0), start[0])
        wtype = WEAPON[weapon]["eqtype"]
        if pid == "P102":                                      # a katana, even where the bo has the higher number
            top = _best(path, tier, (2,), weapon if wtype == 2 else None)
        else:
            top = _best(path, tier, (wtype,), weapon)
        if top:
            out[(pid, 0)] = top
        body = _best(path, tier, (13, 14, 15) if heavy_ok else (13, 14), out.get((pid, 3), start[3]))
        if body:
            out[(pid, 3)] = body
        if pid != "P105":                                      # (Mitsue's head slot carries her mask)
            head = _best(path, tier, (10, 11, 12), out.get((pid, 2), start[2]))
            if head:
                out[(pid, 2)] = head
    return out


def min_equip(c):
    """Starting kit plus what the main road hands over."""
    out, lead = {}, c["lead"]
    for lv, slot, item in STORY_GEAR.get(lead, []):
        if c["level"] >= lv:
            out[(lead, slot)] = item
    full = c["map"] in FINALE or c["kind"] == "postgame"
    for pid in ([lead] + c["party"] if full else [p for p in c["party"] if p in FKIT]):
        out[(pid, 0)], out[(pid, 3)] = FKIT[pid]
    return out


def spec(c, build="min"):
    """The harness's -rt party spec for a context. A PARTY entry's equipment is its minimum."""
    if build == "min" and "party_spec" in c:
        return c["party_spec"]
    equip = c["base_equip"] if "base_equip" in c else min_equip(c)
    equip = {k: v for k, v in equip.items() if k[0] == c["lead"] or k[0] in c["party"]}
    if build == "typical":
        equip = typical_equip(c["lead"], c["party"], c["level"], equip)
    return format_spec(c["lead"], c["party"], equip)


def rtvar(c):
    if "party_rtvar" in c:
        return c["party_rtvar"]
    return ",".join("%s=%s" % kv for kv in sorted(c["flags"].items()))


# ------------------------------------------------------------------------------------------- the plan
def guard_breaks(entries):
    """[(label, lead, companions)] that leave Haruki or Tamotsu without their guard."""
    return [(label, lead, comps) for label, lead, comps in entries
            if lead in GUARD and GUARD[lead] not in comps and len(comps) < 7]


def check_guards(contexts, party_table):
    bad = guard_breaks([("PARTY[%r]" % k,) + parse_spec(v[1])[:2] for k, v in party_table.items()])
    bad += guard_breaks([("%s g%d %s" % (c["key"], c["gid"], c["yosai"]), c["lead"], c["party"]) for c in contexts])
    if bad:
        raise RuntimeError("guard rule broken (P104 needs P131, P106 needs P140):\n" +
                           "\n".join("  %s: lead %s, party %s" % b for b in bad))


def plan(party_table):
    """Every context to fight, in map order: the PARTY table's rows as it has them (plus their other Yosai variant),
    then derived contexts for every row (and view) it does not cover."""
    out = []
    for mid, gid, row in rows():
        if unreachable(row):
            continue
        taken = set()
        for key, entry in party_table.items():
            if key.split(":")[0] != mid:
                continue
            lv, pspec, flags = entry[0], entry[1], entry[2] if len(entry) > 2 else ""
            on = {v.split("=")[0] for v in flags.split(",") if v}
            if not satisfied(row, on):
                continue
            lead, comps, equip = parse_spec(pspec)
            c = _ctx(mid, gid, row, derive(mid, gid, row)[0]["kind"], key, lead, comps, lv, {f: 1 for f in on},
                     "PARTY table", "PARTY table", "PARTY table")
            c.update(party_spec=pspec, party_rtvar=flags, base_equip=equip, covered=True)
            out += variants(c)
            taken.add(key)
        for d in derive(mid, gid, row):
            if d["key"] not in taken:
                out += _derived_variants(dict(d, covered=False))
    check_guards(out, party_table)
    return sorted(out, key=lambda c: (c["key"], c["gid"], c["lead"], c["yosai"]))


def is_guess(c):
    return any("guess" in c[k] for k in ("src_level", "src_party", "src_flags"))


def compare(party_table):
    """PARTY entries against what the project data says (Yosai aside), one line per key."""
    out = []
    for key, entry in party_table.items():
        mid, lv = key.split(":")[0], entry[0]
        on = {v.split("=")[0] for v in (entry[2] if len(entry) > 2 else "").split(",") if v}
        lead, comps, _e = parse_spec(entry[1])
        base = [(g, r) for g, r in enumerate(gm.ENCOUNTERS[mid][1], 1) if satisfied(r, on)]
        if not base:
            out.append((key, "no row can roll with this entry's flags"))
            continue
        d, msgs = derive(mid, *base[0])[0], []
        if d["lead"] != lead:
            msgs.append("lead %s, derived %s" % (lead, d["lead"]))
        if set(d["party"]) - {YOSAI} != set(comps) - {YOSAI}:
            msgs.append("companions %s, derived %s (%s)" % (
                ",".join(comps) or "none", ",".join(d["party"]) or "none", d["src_party"]))
        legal, why = yosai_rule(d)
        if YOSAI in comps and not legal:
            msgs.append("has Yosai, but " + why)
        if YOSAI not in comps and legal == ("with",):
            msgs.append("lacks Yosai, but " + why)
        if abs(d["level"] - lv) >= 3:
            msgs.append("level %d, derived %d (%s)" % (lv, d["level"], d["src_level"]))
        solo = [r[0] for g, r in base if "G793" in forbidden(r) and "P134" in comps]
        if solo:
            msgs.append("%d rt_ifnot G793 rows (Ushimo absent) are fought with Ushimo" % len(solo))
        if msgs:
            out.append((key, "; ".join(msgs)))
    return out


CSV_HEAD = ("map,key,group,name,kind,level,lead,companions,yosai,yosai_reason,in_party_table,rtvar,foes,foe_levels,"
            "spec_min,spec_typical,confidence,source_level,source_party,source_flags").split(",")


def write_csv(path, contexts):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(CSV_HEAD)
        for c in contexts:
            w.writerow([c["map"], c["key"], c["gid"], c["name"], c["kind"], c["level"], c["lead"],
                        " ".join(c["party"]), c["yosai"], c["yosai_reason"],
                        "as written" if "party_spec" in c else "variant" if c["covered"] else "no", rtvar(c),
                        " ".join(c["foes"]), " ".join(map(str, c["foe_lv"])), spec(c, "min"), spec(c, "typical"),
                        "guess" if is_guess(c) else "derived", c["src_level"], c["src_party"], c["src_flags"]])
        for mid, gid, row in rows():
            bad = unreachable(row)
            if bad:
                out = dict.fromkeys(CSV_HEAD, "")
                out.update(map=mid, key=mid, group=gid, name=row[0], kind="unreachable", foes=" ".join(row[1]),
                           source_flags="needs and forbids " + " ".join(bad))
                w.writerow([out[h] for h in CSV_HEAD])


def _num(x):
    return float(x) if isinstance(x, (int, float)) else 0.0


def outliers(contexts):
    """No engine: foe level vs party level, foes per party member, total foe HP and attack against the region's norm
    (the median of the same road's rows within 4 levels; all roads' when it has under 12; full parties apart)."""
    stats, peers = [], []
    for c in contexts:
        hp = sum(_num(ENEMY[e].get("MAXHP")) for e in c["foes"])
        atk = sum(max(_num(ENEMY[e].get("PATK")), _num(ENEMY[e].get("MATK"))) for e in c["foes"])
        stats.append((c, hp, atk))
        if c["yosai"] != "with" or yosai_rule(c)[0] == ("with",):               # one variant per row in the norm
            peers.append((c["lead"], c["level"], len(c["party"]) >= 7, hp, atk))
    norms = {}

    def norm(lead, level, full):
        if (lead, level, full) not in norms:
            near = [p for p in peers if p[2] == full and abs(p[1] - level) <= 4]
            own = [p for p in near if p[0] == lead]
            use = own if len(own) >= 12 else near
            norms[lead, level, full] = (statistics.median(p[3] for p in use), statistics.median(p[4] for p in use))
        return norms[lead, level, full]

    out = []
    for c, hp, atk in stats:
        med_hp, med_atk = norm(c["lead"], c["level"], len(c["party"]) >= 7)
        size, nf = len(c["party"]) + 1, len(c["foes"])
        delta = max(c["foe_lv"]) - c["level"]
        rh, ra = hp / max(1, med_hp), atk / max(1, med_atk)
        score, why = 0.0, []
        if abs(delta) >= 4:
            score += abs(delta) / 4
            why.append("foe Lv %+d vs party" % delta)
        if rh >= 2 or rh <= 0.5:
            score += abs(math.log2(max(rh, 0.01)))
            why.append("HP x%.2f of region" % rh)
        if ra >= 1.75 or ra <= 0.5:
            score += abs(math.log2(max(ra, 0.01)))
            why.append("attack x%.2f of region" % ra)
        if nf >= size + 2 or nf * 4 <= size:
            score += max(nf / size, size / nf) / 2
            why.append("%d foes vs %d" % (nf, size))
        if why:
            out.append({"score": round(score, 2), "map": c["map"], "key": c["key"], "group": c["gid"],
                        "name": c["name"], "kind": c["kind"], "lead": c["lead"], "yosai": c["yosai"],
                        "party_size": size, "level": c["level"], "foe_level": max(c["foe_lv"]), "foes": nf,
                        "foe_hp": int(hp), "foe_atk": int(atk), "hp_ratio": round(rh, 2), "atk_ratio": round(ra, 2),
                        "confidence": "guess" if is_guess(c) else "derived", "why": "; ".join(why)})
    return sorted(out, key=lambda r: (-r["score"], r["map"], r["group"], r["yosai"]))


def main():
    import balance_encounters as be
    args = sys.argv[1:]
    contexts = plan(be.PARTY)

    def value(flag):
        return args[args.index(flag) + 1] if flag in args else ""
    if value("--csv"):
        write_csv(value("--csv"), contexts)
    if value("--outliers"):
        out = outliers(contexts)
        with open(value("--outliers"), "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, list(out[0]))
            w.writeheader()
            w.writerows(out)
        print("outliers: %d contexts flagged" % len(out))
    if "--compare" in args:
        for key, msg in compare(be.PARTY):
            print("%-10s %s" % (key, msg))
    if "--summary" in args or not args:
        allrows = list(rows())
        done = {(c["map"], c["gid"]) for c in contexts}
        bad = [(m, g, r[0]) for m, g, r in allrows if unreachable(r)]
        print("maps %d/%d, rows %d/%d, contexts %d" % (
            len({m for m, _g in done}), len(gm.ENCOUNTERS), len(done), len(allrows), len(contexts)))
        fall = [c for c in contexts if not c["covered"]]
        print("PARTY as written %d, PARTY other Yosai variant %d, fallback derived %d, fallback with a guess %d" % (
            sum("party_spec" in c for c in contexts), sum(c["covered"] and "party_spec" not in c for c in contexts),
            sum(not is_guess(c) for c in fall), sum(map(is_guess, fall))))
        for kind in ("story", "ladder", "route", "cave", "sea", "postgame"):
            sel = [c for c in contexts if c["kind"] == kind]
            print("  %-8s %4d contexts, %4d with a guess" % (kind, len(sel), sum(map(is_guess, sel))))
        pairs = {}
        for c in contexts:
            pairs.setdefault((c["key"], c["gid"], c["lead"]), set()).add(c["yosai"])
        by = {}
        for (_k, _g, lead), v in pairs.items():
            x = "both" if v >= {"with", "without"} else "+".join(sorted(v))
            by.setdefault(PID_PATH[lead], {}).setdefault(x, 0)
            by[PID_PATH[lead]][x] += 1
        print("Yosai variants per (row, lead):")
        for path, v in sorted(by.items()):
            print("  %-8s %s" % (path, v))
        print("unreachable rows: %d %s" % (len(bad), bad[:12]))


if __name__ == "__main__":
    main()
