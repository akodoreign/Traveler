"""Compass conditions for the three routes of the helm on the Crane ship."""


def route(event, destination, conditions):
    # The generic path reader retains the first matching berth. Here the
    # original command tries 2, 3, 4, 5 and then <=1 within both chart states.
    chapter = {"lvar": "G392", "op": "==", "rvar": True}
    def berth(n):
        return {"lvar": "G1399", "op": "<=" if n == 1 else "==", "rvar": n}

    page, = event["page"]
    selection = page["cmdblock"][1]["cmdblocks"][0]
    chart, = [c for c in selection if c.get("reqs") == [chapter]]
    for route_id, branch in zip(("M491", "M490"), chart["cmdblocks"], strict=True):
        cases = [c for c in branch if any(r["lvar"] == "G1399" for r in c.get("reqs", []))]
        if [c["reqs"] for c in cases] != [[berth(n)] for n in (2, 3, 4, 5, 1)]:
            raise ValueError("Review all five berths on the Crane ship")
        for n, test in zip((2, 3, 4, 5, 1), cases):
            expected = "M494" if n == 5 else route_id
            taken, missed = test["cmdblocks"]
            if missed or len(taken) != 1 or taken[0].get("dest", {}).get("mapid") != expected:
                raise ValueError("Review the sailing route from this berth")
    # Keep any outer story conditions. Replace only the berth and chart
    # predicates read from the first matching branch.
    keep = [r for r in conditions if r["lvar"] not in ("G1399", "G392")]
    if destination == "M494":
        return [*keep, berth(5)]
    return [*keep, {**chapter, "rvar": destination == "M491"},
            {"lvar": "G1399", "op": "<=", "rvar": 4}]
