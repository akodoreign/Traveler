"""Jobs and traits (docs/rules/progression-v2.md section 3).

User 2026-11-11: Traveler "should go from 0-50% extra exp and money. Then there should be a Job for each of them as
well like scout ... Each char should have at least one other job they can swap out to, and then you can have it pop
up those traits as you level them". User 2026-11-12: Traveler "+1% exp 1% gold (for level 1 traveler)"; "the extra
traits, should be one for each of the jobs"; Ishiken-do for the shugenja "full void at its max level and 1 ... at its
beginning level (make this a Equip able trait at max level, all should do similar) ... once they are all together
they can each level up the different jobs to get the different traits so they can mix and match a job and a trait".

So:
- Slot 1 "Job": Traveler (J000) or a personal job (J010-J017). While a job is worn, its perks work, unlocking at job
  Lv 1 / 4 / 7 (the perk ids below; plugin RokuganJobs.sk hasPerk).
- At job Lv 10 the job's ONE signature trait is learned: it can be worn in slot 2 "Trait" with any job.
- Travelers in the party together can take each other's jobs (RokuganJobs.sk ensureJobs).
"""

JOB_CURVE = [30, 0]            # engine getExpByLV: JLv 10 at ~1400 job EXP (user 2026-11-12: "a much bigger exp needed
                               # per job level"; was [8, 15] = 515)
ENEMY_JXP = 2
PERK_LEVELS = (1, 4, 7)
TRAIT_LEVEL = 10

RESIST = lambda pct, *bits: dict({"opttype": "opt_conddef"}, **{"CDR.%d" % b: pct for b in bits})  # noqa: E731
STAT = lambda prop, val, kind="totalrate": {"opttype": "opt_status", "propid": prop, "val": val,   # noqa: E731
                                            "valtype": kind}

# perk / trait id -> (name, description, data options that apply while it is in effect)
PERKS = {
    "J110": ("Surprise Round", "A chance to catch random foes unaware: they lose their first action; criticals up "
             "against foes that haven't acted yet.", []),
    "J111": ("Sneak", "Quiet feet: half as many random encounters.", []),
    "J112": ("Tracker", "Every foe's weaknesses are known at the start of a battle.", []),
    "J113": ("First Draw", "Speed up in the first turn of a battle.", []),
    "J114": ("Measure the Foe", "+20% critical hits against a lone foe.", []),
    "J115": ("Ready Blade", "Iaijutsu starts every battle with 1 Focus.", []),
    "J116": ("Read the Foe", "One foe's weaknesses are known at the start of a battle.", []),
    "J117": ("Honest Eyes", "Resists charm and confusion.", [RESIST(100, 4, 8)]),
    "J118": ("Bounty", "+20% money from battles.", []),
    "J119": ("Vanguard", "The whole party moves faster in the first turn.", []),
    "J120": ("Rally", "+1 VP at the start of every battle.", []),
    "J121": ("Banner", "While its wearer is under half HP, the party hits 15% harder.", []),
    "J122": ("Learned", "Max MP +20%.", [STAT("MAXMP", 20)]),
    "J124": ("Ward", "Resists poison, blindness, silence and sleep (50%).", [RESIST(50, 1, 2, 3, 5)]),
    "J133": ("Ishiken-do", "The Void answers at once: every battle starts with full VP.", []),
    "J103": ("Light Fingers", "Steals succeed more often.", None),           # (template trait: keeps its own options)
    "J126": ("Ambush", "A chance to catch random foes unaware; criticals up against foes that haven't acted yet.", []),
    "J127": ("Haggle", "Shop prices -10%.", []),
    "J128": ("Golden Purse", "+30% money from battles.", []),
    "J129": ("Connections", "The first hireling call each battle costs no charge.", []),
    "J130": ("Forager", "After a battle, a chance to find a Healing Herb.", []),
    "J131": ("Strong Brew", "Healing 25% stronger.", []),
    "J132": ("Wave-woman", "Flee always succeeds in random encounters.", []),
    "J134": ("Seasoned Traveler", "+25% EXP and money from battles.", []),
    "J136": ("Iron Body", "DEF +20%.", [STAT("PDEF", 20)]),
    "J137": ("Flowing Step", "+10% evasion.", [STAT("PEVA", 10, "supply")]),
    "J138": ("Tattooed Strength", "ATK +15%.", [STAT("PATK", 15)]),
    # (user 2026-11-14) the quest jobs' perks: data options, so they work wherever they are worn
    "J140": ("Stout", "Max HP +15%.", [STAT("MAXHP", 15)]),
    "J141": ("Kiai", "ATK +10%.", [STAT("PATK", 10)]),
    "J142": ("Temple Discipline", "Magic DEF +20%.", [STAT("MDEF", 20)]),
    "J144": ("Steady Nerves", "Resists poison, blindness, silence, charm, sleep and confusion (50%).",
             [RESIST(50, 1, 2, 3, 4, 5, 8)]),
}

# (job id, owner, name, description, [perks at Lv 1, 4, 7], signature trait at Lv 10)
JOBS = [
    # (user 2026-11-12: "Yosai doesn't have a job besides traveler should probably get Monk. and Squeak gets Scout")
    ("J018", ["P132"], "Monk", "The Togashi way: a body like iron, a step like water, strength in the ink.",
     ["J136", "J137", "J138"], "J137"),
    ("J010", ["P100", "P122"], "Scout", "Hiruma scout craft: ambushes, quiet roads, reading tracks.", ["J110", "J111", "J112"],
     "J110"),
    ("J011", "P101", "Duelist", "The iaijutsu duelist: the first draw, the measure, the ready blade.",
     ["J113", "J114", "J115"], "J114"),
    ("J012", "P102", "Magistrate", "Evidence over testimony - and a bounty for the guilty.", ["J116", "J117", "J118"],
     "J116"),
    ("J013", "P103", "Tactician", "The go player's war: the vanguard, the rally, the banner.", ["J119", "J120", "J121"],
     "J120"),
    ("J014", "P104", "Ishiken-do", "The Void shugenja's art. Battles start with 1 VP at job Lv 1, rising to full VP "
     "at Lv 10.", ["J124", "J122", "J120"], "J133"),
    ("J015", "P105", "Shinobi", "Quiet feet, light fingers, the knife from behind.", ["J111", "J103", "J126"], "J126"),
    ("J016", "P106", "Merchant", "The Ide trade: haggling, the purse, friends everywhere.", ["J127", "J128", "J129"],
     "J128"),
    ("J017", "P107", "Herbalist", "The wave-woman's road craft: forage, brew and slip away from danger.", ["J130", "J131",
                                                                                                    "J132"], "J132"),
]
TRAVELER_TRAIT = "J134"

# (user 2026-12-21: "Give them jobs") Every companion has one job of their own, from who they are, and joins wearing it
# at a job level that fits their level (RokuganJobs.sk companionJob). They keep Traveler and Strike First to pick from.
COMPANION_JOBS = {
    "P120": "J022",     # Hida Sachiko, a loud Wall veteran: Sergeant (first in, last out)
    "P121": "J010",     # Hiruma Ryoichi: Scout, the Hiruma craft
    "P123": "J020",     # Hiruma Goro, Kage's bodyguard: Yojimbo
    "P124": "J012",     # Isawa Michio, a Phoenix Inquisitor: Magistrate
    "P125": "J020",     # Gonta, big and patient: Yojimbo
    "P126": "J001",     # Hiruma Kage, the Hiruma daimyo: Champion
    "P127": "J022",     # Akodo Gusai, war-hungry: Sergeant
    "P128": "J022",     # a Lion rider: Sergeant
    "P129": "J013",     # Akodo Kafu, Toturi's advisor: Tactician
    "P130": "J013",     # Akodo Hiruto, calm as a go board: Tactician
    "P131": "J020",     # Shiba Ashimita, a yojimbo by school: Yojimbo
    "P133": "J012",     # Doji Hayato, a Crane yoriki: Magistrate
    "P134": "J011",     # Seppun Ushimo, whose own technique is the Seppun Draw: Duelist
    "P135": "J017",     # Isawa Sanro, a boy who tends the ward-fire: Herbalist
    "P136": "J012",     # Yoritomo Rui, a yoriki running a magistracy alone: Magistrate
    "P137": "J012",     # Isawa Kasiko, an Emerald Magistrate: Magistrate
    "P138": "J020",     # Akodo Rin, the tribunal's escort: Yojimbo
    "P139": "J023",     # Tamori Haku, a young temple monk: Sohei
    "P140": "J020",     # Shinjo Ryuko, who stands in front of things: Yojimbo
    "P141": "J001",     # Matsu Hanae, granddaughter of a legend: Champion
}

# (user 2026-11-14: side quests "for generic jobs similar to Traveler") Jobs anyone in the travelers' party can wear,
# learned from a side quest (tools/gen_maps.py SIDE_QUESTS): (job id, done flag, name, description, perks, trait).
GENERIC_JOBS = [
    ("J020", "G1255", "Yojimbo", "The bodyguard: stand in front of the cart, not behind it.", ["J136", "J140", "J141"],
     "J140"),
    ("J021", "G1261", "Courtier", "The court's weapons: a price, a straight face, friends in every house.",
     ["J127", "J117", "J129"], "J127"),
    ("J022", "G1267", "Sergeant", "First in, last out: the vanguard, the shout, the banner.", ["J119", "J141", "J121"],
     "J119"),
    ("J023", "G1273", "Sohei", "The temple's warrior monks: a light step, a still mind, nerves of jade.",
     ["J137", "J142", "J144"], "J142"),
    # (user 2026-11-14: "Sounds like a lion job to me") the Lion sergeant's last side quest (gen_maps sq_champion, the
    # 9th side quest: done flag G1250 + 3*8 + 2)
    ("J001", "G1276", "Champion", "The clan's champion: one foe, one blade, and the whole clan watching.",
     ["J114", "J120", "J136"], "J114"),
]
# (user 2026-11-14: "equip up to 4 traits") job slot 0 = the Job; slots 1-4 = Traits
JOB_SLOTS = ["Job", "Trait 1", "Trait 2", "Trait 3", "Trait 4"]
TRAIT_SLOT_BITS = 2 | 4 | 8 | 16


def traveler_pct(lv):
    """Traveler's EXP and money bonus: +1% at job Lv 1 to +50% at Lv 10 (user)."""
    return 0 if lv < 1 else int(round(1 + (min(lv, 10) - 1) * 49 / 9.0))


def _perk_line(tid, lv):
    return "Lv %d %s: %s" % (lv, PERKS[tid][0], PERKS[tid][1])


def build(jobs, template_job, template_trait):
    """Add / update job.json entries. template_*: deep copies of J000 / J105 (the caller copies)."""
    import copy
    t = jobs["J000"]
    t.update({"MAXLV": 10, "expcurv": list(JOB_CURVE), "option": [], "lvoption": [
        {"LV": TRAIT_LEVEL, "opttype": "opt_getjob", "jobid": TRAVELER_TRAIT}],
        "desc": "A traveler on the roads of Rokugan. EXP and money from battles +%d%% at job Lv 1, rising to +%d%% "
                "at Lv 10. Lv 10 trait: Seasoned Traveler." % (traveler_pct(1), traveler_pct(10))})
    for jid, pid, name, desc, perks, sig in JOBS + [(g[0], None) + g[2:] for g in GENERIC_JOBS]:
        j = copy.deepcopy(template_job)
        lvo = [{"LV": TRAIT_LEVEL, "opttype": "opt_getjob", "jobid": sig}]
        for lv, tid in zip(PERK_LEVELS, perks):                 # data-option perks apply while the job is worn
            for o in PERKS[tid][2] or []:
                lvo.append(dict(o, LV=lv))
        j.update({"name": name, "MAXLV": 10, "expcurv": list(JOB_CURVE), "jobflag": -1, "jobslotbits": 1,
                  "option": [], "learn": [], "lvoption": lvo,
                  "rt_owner": ([] if pid is None else pid if isinstance(pid, list) else [pid]) +
                  sorted(p for p, own in COMPANION_JOBS.items() if own == jid),
                  "rt_unlock": next((g[1] for g in GENERIC_JOBS if g[0] == jid), None),
                  "rt_perks": [[tid, lv] for lv, tid in zip(PERK_LEVELS, perks)],
                  "desc": desc + " " + " ".join(_perk_line(t_, lv) for lv, t_ in zip(PERK_LEVELS, perks)) +
                  " Lv 10 trait: %s." % PERKS[sig][0]})
        jobs[jid] = j
    for tid, (name, desc, opts) in PERKS.items():
        if opts is None:                                        # a template trait (J103): name only
            jobs[tid]["name"] = name
            jobs[tid]["jobslotbits"] = TRAIT_SLOT_BITS
            continue
        j = copy.deepcopy(template_trait)
        j.update({"name": name, "desc": "Trait. " + desc, "MAXLV": 1, "jobflag": -1, "jobslotbits": TRAIT_SLOT_BITS,
                  "lvoption": [], "option": [dict(o) for o in opts]})
        jobs[tid] = j
