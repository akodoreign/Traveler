"""Keep the Hoshi cart hitched to its driver across event renumbering."""
from copy import deepcopy

from kudo_staging import actor, code, flag, setv, wait
from kanemori_proposal import pose


def hitch(events):
    # M101 loses an earlier event during fitting. Resolve both ids by
    # identity after fitting. Its parked cart and spare driver stay put.
    def follower(model):
        return [(int(k[1:-1]), e) for k, e in events.items()
                if e.get("mdlid") == model and e.get("moveaction") == "rt_follow"]

    (driver_id, driver), = follower("EP341")
    (cart_id, cart), = follower("EP350")
    if cart.get("lead") not in (driver_id, cart_id) or cart.get("reqs0") != driver.get("reqs0"):
        raise ValueError("Review the Hoshi cart and driver")
    cart["lead"] = driver_id


def market(maps):
    events = maps["M103"]["event"]
    road = maps["M102"]["event"]
    arrival = events["#14#"]
    main = arrival["page"][1]
    if main.get("trigger") == 5 and events.get("#186#", {}).get("lead") == 185:
        return
    original = main["cmdblock"][0]["cmdblocks"][0]
    if (len(original) != 10 or original[0] != setv("G012") or
            [c["name"] for c in original[3:7]] != ["Cart Driver", "Merchant"] * 2):
        raise ValueError("Review the cart arrival at Hoshi-no-Ichi")
    if any(f"#{n}#" in events for n in range(185, 189)):
        raise ValueError("Review the Hoshi market actor slots")
    # The player escorts the existing wagon up to the two stalls. Stopping
    # to use the road or leaving town beforehand never completes the job.
    for n, model in ((185, "EP341"), (186, "EP350")):
        follower, = [deepcopy(e) for e in road.values()
                     if e.get("mdlid") == model and e.get("moveaction") == "rt_follow"]
        follower.update(name=f"*villager-{n}", pos=[7, 4, 30, 1], msg="")
        if n == 186:
            follower["lead"] = 185
        events[f"#{n}#"] = follower
    active = [flag("G011"), flag("G012", False)]
    events["#187#"] = actor(187, [30, 4, 31, 3], "EP340", active)
    events["#188#"] = actor(188, [18, 4, 33, 1], "EP338", active)
    arrival["pos"] = [23, 4, 29, 2]
    arrival["mdl"]["r"] = [0, 1., 0, 1.1, 1.5, 1.12]
    main["trigger"] = 5
    events["#21#"]["pos"] = [23, 4, 26, 1]
    events["#22#"]["pos"] = [25, 4, 26, 2]
    # Preserve all four voices on the same page and in the same order.
    main["cmdblock"][0]["cmdblocks"][0] = [
        original[1], code("::Rokugan.sceneWalk(185,9.94,16.,.76);"), wait(830),
        code("::Rokugan.sceneWalk(185,12.53,16.,1.3);"), wait(1430),
        code("::Rokugan.sceneWalk(187,13.23,15.77,.88); ::Rokugan.sceneWalk(188,10.36,15.96,.83);"),
        wait(1060), pose(187, "t_call"), original[2], original[3], original[4],
        original[5], pose(187, "t_greet"), original[6], original[7],
        code("::Rokugan.sceneWalk(187,14.98,15.52,.83); ::Rokugan.sceneWalk(188,9.1,16.39,.78);"),
        # Cross to the open verge before switching to the parked cart.
        wait(900), code("::Rokugan.sceneWalk(185,12.5,13.,1.38);"), wait(1460),
        original[0], *original[8:]]
