"""Keep the Hoshi cart hitched to its driver across event renumbering."""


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
