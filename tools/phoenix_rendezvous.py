"""Split Howl's dawn ending from the White Gravel investigation, including old saves.

Final map pass. apply() accepts the in-memory installed databases and can repair
either rebuilt map independently. M297 and M940 use built (double) coordinates.
"""
from copy import deepcopy
import untouched_tea

OBJECTIVES = (
    "Follow Mieko east along the shore. Speak to her on the jetty in the coast temple town.",
    "Meet the Council rider at noon, outside the sea shrine in the coast temple town.",
    "Meet the Dragon investigator at the west table inside the coast temple town inn this evening.",
)
MARKER = """
::Rokugan.councilEvidence <- [
    ["G1712","M628",11.,8.5], ["G1713","M628",6.,12.], ["G1714","M628",7.,6.],
    ["G1725","M628",17.,6.], ["G1716","M285",13.5,22.], ["G1717","M935",7.25,7.75],
    ["G1718","M285",49.,14.], ["G1719","M285",56.,10.5], ["G1720","M285",19.,14.5],
    ["G1715","M286",19.,8.5], ["G1721","M288",53.,10.5], ["G1722","M573",25.,22.],
    ["G1723","M294",28.,10.5]
];
::Rokugan.phoenixGoal <- function( pid, cur, road){
    if( pid != "P104" || !::rpgvar["G701"]) return null;
    local v=::rpgvar;
    if(v["G1709"]){
        if(v["G698"] && !v["G1238"] && !v["G1363"] && "M297" in road.dist)
            return ["M297",42.,8.5];
        return null;
    }
    if(v["G1731"]){
        // Evidence is optional. Keep the courtroom available in the west ward,
        // favour clues on the current map and let a tracked side job lead.
        if(!v["G1730"] || v["G1363"] || v["G1238"]) return null;
        if(cur=="M653") return v["G1733"] && !v["G1732"] ? [cur,29.5,3.5] : [cur,28.,4.5];
        if(cur=="M574") return [cur,20.,25.];
        if(!v["G1732"]){
            local first=null;
            if((cur=="M628" || cur=="M935" || cur=="M285") && "M628" in road.dist
                && v["G1757"] && !v["G1713"])
                return ["M628",v["G1757"]==1 ? 16. : 6.,12.];
            if(cur=="M935" && v["G1758"] && !v["G1717"])
                return [cur,5.,9.];
            if(cur=="M285" && v["G1759"] && !v["G1718"])
                return [cur,45.4,7.25];
            if(cur=="M285" && v["G1758"] && !v["G1717"] && "M935" in road.dist)
                return ["M935",5.,9.];
            foreach(clue in ::Rokugan.councilEvidence){
                if(v[clue[0]] || !(clue[1] in road.dist)) continue;
                local place=[clue[1],clue[2],clue[3]];
                if(cur==clue[1] || ((cur=="M285" || cur=="M935") && clue[1]=="M628")) return place;
                if(!first) first=place;
            }
            if(first) return first;
        }
        return "M574" in road.dist ? ["M574",20.,25.] : null;
    }
    local goal = !::rpgvar["G1920"] ? ["M297", 53.0, 4.0] :
                 !::rpgvar["G1925"] ? ["M297", 47.0, 11.0] :
                 !::rpgvar["G1921"] ? ["M297", 45.0, 10.5] :
                 ::rpgvar["G1755"] == 1 ? ["M940", 9.5, 7.5] : ["M940", 6.0, 5.5];
    return (goal[0] in road.dist) ? goal : null;
};
"""

TAG = "phoenix_rendezvous"
ESCORT = "Walk Mieko to the sea shrine in the coast temple town. Wait at the door."
VARIABLES = {
    "G1920": "White Gravel: Mieko confessed on the jetty",
    "G1921": "White Gravel: Council rider delivered the summons",
    "G1922": "White Gravel: rider present at the sea shrine",
    "G1923": "White Gravel: investigator present in the inn",
    "G1924": "White Gravel: followed Mieko from the dawn meeting",
    "G1925": "White Gravel: saw Mieko inside the sea shrine",
    "G1926": "White Gravel: the investigator's untouched tea",
}


def req(flag, value=True):
    return dict(lvar=flag, op="==", rvar=value)


def set_flag(flag, value=True):
    row = dict(cmd="cmd_compute", lvar=flag, op="=", rvar=value)
    if flag == "G1227":
        row["desc"] = "RT objective"
    return row


def msg(text):
    return dict(cmd="cmd_showmsg", key="message_talk", text=text, name="", uiclose=2)


def script(code):
    return dict(cmd="cmd_script", code=code, desc="SCRIPT")


def objective(number):
    text = ESCORT if number == 259 else OBJECTIVES[number - 255]
    return [msg("Objective: " + text), set_flag("G1227", number)]


def walk(actor, x, z, seconds):
    # The engine needs a frame to spawn a just-enabled actor before the walk.
    return [dict(cmd="cmd_wait", time=350),
            script("::Rokugan.sceneWalk( %d, %.1f, %.1f, %.1f);" % (actor, x / 2, z / 2, seconds)),
            dict(cmd="cmd_wait", time=round(seconds * 1000) + 150),
            script('::Rokugan.sceneAction(%d, "stand");' % actor)]


def appointment(flag, start, end, label, body):
    # No time jump inside the appointment. Declining leaves both progress and
    # clock alone. After missing it, the same spot offers the next occurrence.
    here = script('local h = ::Rokugan.clock.hour(); ::rpgvar["%s"] = h >= %.1f && h < %.1f;' %
                  (flag, start, end))
    wait = [script("::Rokugan.waitForSceneHour(%.1f);" % start), set_flag(flag)]
    ask = dict(cmd="cmd_choices", backenable=False, pos=dict(left=360, right=360, y=380),
               text0=label, text1="Come back later.", cmdblocks=[wait, []])
    return [here, dict(cmd="cmd_if", reqs=[req(flag, False)], cmdblocks=[[ask]]),
            dict(cmd="cmd_if", reqs=[req(flag)], cmdblocks=[body])]


def event(events, eid, model, pos, gates, steps=None):
    k = "#%d#" % eid
    if k in events and events[k].get("memo") != TAG:
        raise ValueError("Occupied Phoenix event slot %s at %s" % (k, pos))
    trigger = (1 if model == "CE000" else 2) if steps else 0
    page = dict(ani=dict(id="stand"), trigger=trigger, memo=TAG, moveaction="stop", movespd=4,
                pararun=False, reqs=gates, standani=None, cmdblock=steps or [])
    e = dict(col=0, flags=1, mdlid=model, name="*custom-%d" % eid, memo=TAG, page=[page],
             pos=pos, role="custom", spawndist=5, reqs0=gates)
    if model == "CE000":
        e.update(mdl=dict(r=[0, 1.0, 0, 1.0, 1.0, 1.0]), rt_glint=True)
    events[k] = e


def inn_dialogue(source):
    # gen_maps still writes the old crossJoin call. Use the same guest ownership
    # and three possible outcomes as installed v191 and the matching court exit.
    arrival = next(i for i, c in enumerate(source) if c.get("text", "").startswith("That evening a thin man"))
    join = next(i for i, c in enumerate(source) if "Join(" in c.get("code", ""))
    speech = deepcopy(source[arrival + 1:join])
    if not any("yoriki, a magistrate" in c.get("text", "") for c in speech):
        speech.insert(0, msg("He is a yoriki, a magistrate's assistant, of the Dragon clan."))
    note = next(c for c in source if c.get("text", "").startswith("Objective: gather evidence"))
    joined = msg("Kitsuki Gendo joins your party as a guest until the verdict.")
    present = msg("Kitsuki Gendo is already in your party.")
    absent = msg("Kitsuki Gendo could not join your party. He will investigate separately.")
    other = dict(cmd="cmd_if", reqs=[req("G1734", 1)], cmdblocks=[[present], [absent]])
    return speech + [
        script('::rpgvar["G1734"] = ::Rokugan.trialGuestJoin();'),
        dict(cmd="cmd_if", reqs=[req("G1734", 2)], cmdblocks=[[joined], [other]]),
        set_flag("G1731"), set_flag("G1730"), deepcopy(note), set_flag("G1227", 246),
        set_flag("G1230"), set_flag("G1923", False),
    ]


def apply(maps, gvars):
    town = maps["M297"]["event"]
    untouched_tea.defer_notice(town)
    inn = maps["M940"]["event"]
    if not any(e.get("dest", {}).get("mapid") == "M940" for e in town.values()):
        raise ValueError("The coast town is missing its physical inn entrance")
    for key, title in VARIABLES.items():
        row = dict(name=title, type=1, defval=False)
        if gvars.setdefault(key, row) != row:
            raise ValueError("Phoenix story flag collision: " + key)
    gvars.setdefault("G1734", dict(name="trial: guest party status (0 unavailable, 1 present, 2 joined or left)",
                                   type=2, defval=0))

    pages = town["#17#"]["page"]
    first = pages[1]["cmdblock"][0]["cmdblocks"][0]
    intro = next((i for i, c in enumerate(first) if c.get("text", "").startswith("Later. The harbour wall")), None)
    if intro is not None and town.get("#136#", {}).get("memo") != TAG:
        source = first[intro:]
        noon = next(i for i, c in enumerate(source) if c.get("text", "").startswith("By noon the Council"))
        # The old installed map announces the end of the road twice, once before
        # the trial and once after. Keep M653's verdict as the actual completion.
        dawn = [c for c in first[:intro] if c.get("lvar") not in ("G698", "G701", "G1227", "G1230")
                and not c.get("text", "").startswith(("Objective: the road-marker", "The Phoenix path is complete.",
                                                     "Word on the road: new creatures have moved into the cliff path"))]
        for c in dawn:
            if c.get("text", "").startswith("My other half was investigating"):
                c.update(act="rei", zoom=True)
        # Fast dialogue can skip the caption hook. turnTo ignores a second
        # request just after 6, so ordinary dialogue keeps the same dawn.
        first[:] = ([script("::Rokugan.clock.turnTo(6.0, true);")] + dawn + [source[0]]
                    + walk(136, 106, 14, 4.3) + walk(136, 106, 8, 1.4)
                    + [set_flag("G701"), set_flag("G1924")] + objective(255))
        # v170 saves can have G701 and even G698 without ever seeing the trial.
        # Replace just the catch-up page. Never take back a completed save's flag.
        legacy = deepcopy(pages[1])
        legacy.update(memo=TAG, reqs=[req("G701"), req("G1731", False), req("G1924", False)],
                      cmdblock=[set_flag("G1924")] + objective(255))
        if len(pages) == 2:
            pages.append(legacy)
        elif len(pages) == 3 and req("G1731", False) in pages[2]["reqs"]:
            pages[2] = legacy
        else:
            raise ValueError("Unexpected Phoenix catch-up page")
        # Place Mieko on the west side of the jetty, clear of the drowned
        # sailor, his separate blessing interaction and the ward portal.
        event(town, 136, "EP582", [82, 4, 14, 3], [req("G696"), req("G701", False)])
        pending = [req("G701"), req("G1731", False)]
        # The last words of the exchange belong at the door, where Haruki
        # stops. The rider only becomes available once Mieko has gone in.
        event(town, 137, "EP582", [106, 4, 8, 2], pending + [req("G1920", False)],
              source[1:noon-1] + [set_flag("G1920")] + objective(259))
        event(town, 140, "EP582", [94, 4, 22, 2], pending + [req("G1920"), req("G1925", False)],
              [source[noon-1]] + walk(140, 93, 24, 0.8) + [set_flag("G1925")] + objective(256))
        # The original 'By noon' and 'That evening' captions have automatic
        # clock hooks. A late arrival must not jump to tomorrow during dialogue.
        summon = msg("The rider holds out a sealed summons. A trial at Kyuden Isawa, in seven days. "
                     "The charges are maho and conspiracy with the Bloodspeakers. The sentence for either is death.")
        delivery = (walk(139, 88, 19, 1.3) + [dict(cmd="cmd_anime", who=1, ani=dict(id="rei")), summon,
                    dict(cmd="cmd_anime", who=1, ani=dict(id="stand")), set_flag("G1921"),
                    set_flag("G1922", False)] + objective(257))
        shrine = pending + [req("G1920"), req("G1925"), req("G1921", False)]
        event(town, 138, "CE000", [90, 4, 21, 2], shrine,
              appointment("G1922", 12, 17, "Wait for the Council rider until noon.", delivery))
        event(town, 139, "EP504", [84, 4, 19, 1], shrine + [req("G1922")])
    else:
        if not all(town.get("#%d#" % n, {}).get("memo") == TAG for n in (136, 137, 138, 139, 140)):
            raise ValueError("Neither original nor staged Howl scene found")
        if all(inn.get("#%d#" % n, {}).get("memo") == TAG for n in (4, 5)):
            untouched_tea.apply(inn, gvars)
            return
        # An inn-only rebuild has no old M297 dialogue left to split.
        from gen_maps import TRIAL_OPEN
        source = TRIAL_OPEN

    if untouched_tea.installed(inn):
        untouched_tea.apply(inn, gvars)
        return
    pending = [req("G701"), req("G1920"), req("G1921"), req("G1731", False)]
    event(inn, 4, "EP202", [17, 2, 10, 3], pending + [req("G1923")])
    meeting = (walk(4, 13, 10, 1.2) + [msg("A thin man in gaijin spectacles orders tea."),
               script('::Rokugan.sceneAction(2, "rei");'), dict(cmd="cmd_wait", time=650),
               set_flag("G1926"), script('::Rokugan.sceneAction(2, "stand");'),
               msg("He leaves the tea untouched.")]
               + inn_dialogue(source))
    event(inn, 5, "CE000", [12, 2, 11, 2], pending,
          appointment("G1923", 19, 24, "Wait at the table until evening.", meeting))
    untouched_tea.apply(inn, gvars)
