"""Give the two optional Shutai conversations a moving cast and a place to happen."""
from copy import deepcopy

from kudo_staging import choice, code, either, event, flag, msg, page, setv, wait

FLAGS = {
    "G1953": "Shutai: spotted Noburo following",
    "G1954": "Shutai: listening by the lantern",
    "G1955": "Shutai: innkeeper appointment, minutes since first midnight",
}
MARKER = """    if( cur == "M349"){
        if( ::rpgvar["G1954"] && !::rpgvar["G844"]) return ["M349", 29.0, 12.0];
        if( ::rpgvar["G1953"] && !::rpgvar["G842"] && !::rpgvar["G845"]) return ["M349", 32.5, 12.5];
    }"""


def noburo(ev):
    man = ev["#6#"]
    if "G1953" in str(man):
        return
    if "#191#" in ev or "#192#" in ev or man["mdlid"] != "EP627":
        raise ValueError("Check Noburo's actor and doorway")
    opening, done = man["page"]
    body = opening["cmdblock"]
    if body[-1].get("lvar") != "G842":
        raise ValueError("Check Noburo's introduction")
    intro, catch = body[0]["text"].split(". ", 1)
    route = [flag("G840"), flag("G845", False), flag("G842", False)]
    waiting = [flag("G1953"), flag("G842", False)]
    spot = [msg(intro + "."), msg("That doorway with the red curtain. I'll stop there.", "Shosuro Mitsue"),
            setv("G1953")]
    # The same event follows the player and speaks after the collision.
    # Nobody else appears in his place. On a late optional visit he waits at
    # his old spot until spoken to, then trails Mitsue to the door.
    man.update(gap=2.1, lead=None, movespd=4)
    following = page(deepcopy(spot), route)
    following["moveaction"] = "rt_follow"
    tail = page([msg("Three steps. Every time. Let's try that red curtain.", "Shosuro Mitsue")], waiting)
    tail["moveaction"] = "rt_follow"
    man["page"] = [page(deepcopy(spot)), following, tail, done]
    ev["#192#"] = event(192, [62, 4, 20, 0], [
        page(spot, route + [flag("G1953", False)], trigger=5)])
    ev["#192#"]["mdl"]["r"] = [0, 1.0, 0, .8, 2.5, 2.3]
    # Aim at the player, not the centre of the trigger. The approach may
    # have come from either end of the street. Stop just short, then recoil.
    def approach(distance, seconds):
        return code('local p = ::rpgstage.player3d.pos, a = ::rpgstage.getEvent(6).rp3d.pos; '
                    'local x = a.x-p.x, z = a.z-p.z, d = Math.sqrt(x*x+z*z); '
                    'if(d < 0.01){ x = 0.; z = -1.; d = 1.; } '
                    f'::Rokugan.sceneWalk(6, p.x+x*{distance}/d, p.z+z*{distance}/d, {seconds});')
    contact = [wait(300), approach(.42, .63), wait(680), code('::Rokugan.sceneAction(0, "surprise");'),
               approach(.95, .38), wait(450),
               code('local a = ::rpgstage.getEvent(6).rp3d; '
                    'a.dir = ::aimdir(a.pos, ::rpgstage.player3d.pos); a.matdirty = true; '
                    '::Rokugan.sceneAction(6, "stand");'),
               msg(catch), *body[1:]]
    door = event(191, [65, 4, 25, 2], [page(contact, waiting, trigger=5)])
    door["mdl"]["r"] = [0, 1.0, 0, .80, 2.5, .70]
    ev["#191#"] = door


def innkeeper(ev):
    man = ev["#4#"]
    if "G1954" in str(man):
        return
    keeper = ev["#3#"]
    if "#193#" in ev or keeper["role"] != "hotel" or man["mdlid"] != "EP339":
        raise ValueError("Check the two inn staff")
    # His wife runs the front desk. Keep its original service and price.
    keeper["mdlid"] = "EP572"
    opening, done = man["page"]
    offer = next(c for c in opening["cmdblock"] if c["cmd"] == "cmd_choices")
    original = offer["cmdblocks"][0]
    if original[0].get("lvar") != "G844" or "roll" not in original[1].get("code", ""):
        raise ValueError("Check the one-attempt eavesdrop")
    hint = msg("He'll speak to his wife at dusk. I can listen from beyond the red lantern.", "Shosuro Mitsue")
    offer["cmdblocks"][0] = [setv("G1954"),
                              code('::rpgvar["G1955"] = int(::Rokugan.clock.total()*60.0)+15;'), hint]
    active = [flag("G1954"), flag("G844", False)]
    man["page"] = [opening, page([msg("I should wait beyond the lantern.", "Shosuro Mitsue")], active), done]

    # Spend the attempt on listening. The original roll and the loss of
    # Honor on failure are untouched. Neither a refusal nor a missed window
    # consumes it. Allow a short wait for "later" even if it is already dusk.
    check = code('local c = ::Rokugan.clock, h = c.hour(); '
                 'W = h >= 18.0 && h < 22.0 && c.total()*60.0 >= ::rpgvar["G1955"];')
    advance = code('local c = ::Rokugan.clock, h = c.hour(), earliest = ::rpgvar["G1955"]/60.0 - c.day()*24.0; '
                   'local t = h < 22.0 && earliest < 22.0 ? Math.max(18.0, earliest) : 18.0; '
                   '::Rokugan.waitForSceneHour(t);')
    action = [code('::Rokugan.sceneWalk(3, 25.4, 11.7, 0.50);'), wait(650),
              code('::Rokugan.sceneWalk(3, 26.43, 11.9, 0.56);'), wait(700),
              code('::Rokugan.sceneAction(4, "rei");'), wait(550), *original,
              code('::Rokugan.sceneAction(4, "stand");'),
              code('::Rokugan.sceneWalk(3, 25.4, 11.7, 0.56);'), wait(700),
              code('::Rokugan.sceneWalk(3, 25.0, 12.5, 0.50);'), wait(650),
              code('local a = ::rpgstage.getEvent(3).rp3d; a.dir = Math.PI; a.matdirty = true; '
                   '::Rokugan.sceneAction(3, "stand");')]
    ev["#193#"] = event(193, [58, 4, 24, 3], [
        page([check, either([flag("W")], action, [
            choice("Wait for the innkeeper's wife.", [advance] + deepcopy(action), "Come back later.")])],
             active)])
    ev["#193#"]["mdl"]["r"] = [0, 1.0, 0, .45, 1.0, .45]


def apply(maps, gvars):
    for key, name in FLAGS.items():
        entry = dict(defval=0, name=name, type=2) if key == "G1955" else dict(defval=False, name=name, type=1)
        if gvars.setdefault(key, entry) != entry:
            raise ValueError("Flag already assigned: " + key)
    ev = maps["M349"]["event"]
    noburo(ev)
    innkeeper(ev)
