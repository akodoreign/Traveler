"""Bring Under the Skin's closing conversation back to the Isle of Silk pier."""
from copy import deepcopy

from kudo_staging import actor, choice, code, either, event, flag, obj, page, setv, wait
from kanemori_proposal import pose
from poisoned_tea import add

OBJECTIVES = (
    "Report to Oharu at her bedside in the guest house.",
    "Meet the ferryman at the pier west of the guest house the next morning.",
    "Step aboard the skiff on the west side of the pier.",
)
FLAGS = {
    "G1919": "Silk: back at the guest house with the ferry token",
    "G1933": "Silk: Oharu entrusted the case to Gendo",
    "G1934": "Silk: first morning at the pier",
    "G1935": "Silk: paid the fisherman",
    "G1936": "Silk: Tadayasu is watching from the pier",
}
OPEN = [flag("G726"), flag("G727", False)]
REPORT = OPEN + [flag("G1919"), flag("G1933", False)]
FARE = OPEN + [flag("G1933"), flag("G1935", False)]
BOARD = OPEN + [flag("G1935")]


def retain(fresh, prior):
    # A single-map regeneration no longer has the guest house source for
    # the moved chapter card. Retain only our two new pages and actors.
    if not prior or "G1935" not in str(prior.get("#184#")):
        return
    for n in ("#183#", "#184#"):
        add(fresh, deepcopy(prior[n]))
    pages = fresh["#17#"]["page"]
    extras = [p for p in prior["#17#"]["page"] if p.get("reqs") in (FARE, BOARD)]
    if len(extras) != 2 or fresh["#17#"]["mdlid"] != "EP335":
        raise ValueError("Review the Isle of Silk ferryman and the morning fare")
    pages.extend(deepcopy(extras))


def report(guest, src):
    # Keep the regular bedside line after the poisoning. Once G726 is
    # set the report becomes available at the same side of the futon.
    guest["#6#"]["reqs0"] = [flag("G711"), flag("G726", False)]
    arrival = guest["#5#"]["page"][1]
    arrival["reqs"] = OPEN + [flag("G1919", False)]
    arrival["cmdblock"] = [setv("G1919"), obj(304)]
    commands = [pose(0, "t_squat"), wait(650), *src[1:6], pose(3, "t_greet"),
                *src[6:9], pose(0, "stand"), src[9],
                code('::rpgvar["G1934"] = ::Rokugan.clock.day() + 1;'),
                setv("G1933"), obj(305),
                choice("Stay with Oharu until morning.", [
                    code("::Rokugan.silkMorning();")], "Leave now.")]
    add(guest, event(188, [19, 2, 16, 2], [page(commands, REPORT)]))


def pier(street, src):
    if src[15] != setv("G727") or src[-2].get("rvar") != 87:
        raise ValueError("Review the Under the Skin chapter card")
    ferryman = street["#17#"]
    if ferryman["mdlid"] != "EP335" or "I179" not in str(ferryman["page"]):
        raise ValueError("Review ferry token ownership")
    # The fisherman is paid from Gendo's private purse. Keep the party's
    # money and the ferry token, including on visits after the payment.
    fare = [
        code("W = ::Rokugan.silkReady();"),
        either([flag("W", False)], [
            choice("Wait at the pier until morning.", [
                code("::Rokugan.silkMorning(); W = true;")], "Come back later.")]),
        either([flag("W")], [
            setv("G1936"), code('::Rokugan.silkStep("fare");'), wait(750),
            pose(17, "t_lamp_stand"), pose(0, "t_lamp_stand"),
            code('::Rokugan.silkBeat("pay");'), wait(1170),
            pose(183, "laugh"), dict(src[10], rtKeepClock=True),
            code('::Rokugan.silkBeat("");'), pose(0, "stand"), pose(17, "stand"),
            setv("G1935"), obj(306)])]
    ferryman["page"].extend([page(fare, FARE),
                             page([pose(17, "t_call"), wait(640), obj(306)], BOARD)])
    add(street, actor(183, [49, 4, 11, 2], "EP591", OPEN + [flag("G1936")]))
    # Let the player leave for supplies or the ferryman's son after
    # boarding. The original optional ferry choice still runs at #17.
    crossing = [
        pose(183, "t_call"), src[11], code('::Rokugan.silkStep("edge");'), wait(750),
        code('::Rokugan.silkStep("board");'), wait(970), pose(0, "stand"), src[12],
        wait(830), code('::Rokugan.silkStep("return");'), wait(970), pose(0, "stand"),
        *src[13:]]
    add(street, event(184, [47, 4, 9, 2], [page(crossing, BOARD)]))


def apply(maps, gvars):
    for key, label in FLAGS.items():
        row = (dict(defval=0, name=label, type=2) if key == "G1934"
               else dict(defval=False, name=label, type=1))
        if gvars.setdefault(key, row) != row:
            raise ValueError("Review fare flag " + key)
    guest, street = (maps[m]["event"] for m in ("M306", "M304"))
    new_room = "G1919" in str(guest["#5#"])
    new_pier = "G1935" in str(street.get("#184#"))
    if not new_room:
        src = guest["#5#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        if src[0] != setv("G727") or src[11].get("name") != "Tadayasu":
            raise ValueError("Review Oharu's closing report")
        if not new_pier:
            pier(street, src)
        report(guest, src)
    elif not new_pier:
        raise ValueError("Retain the installed pier when rebuilding M304 on its own")
