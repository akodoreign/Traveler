"""Keep the number of fights accurate and enforce the cliff's last switchback."""
from copy import deepcopy

from kudo_staging import flag

BASE=("The pilgrim road: crowded; fewer fights.","The cliff path: faster; two more fights.")
ROUTE=[flag("G1144",2),flag("G1150",False)]


def counts(pilgrim,cliff):
    return (f"Pilgrim road ({pilgrim} fights before the lantern)",
            f"Cliff path ({cliff} fights before the lantern)")


def menus(original):
    def relabel(pilgrim,cliff):
        choice=deepcopy(original)
        choice["text0"],choice["text1"]=counts(pilgrim,cliff)
        return choice

    # Two rooftop fights on either route. The priest's key spares the last
    # cliff fight. On the pilgrim road either the five allies or the key
    # spares the one switchback fight. G1136 offers healing alone.
    allies=dict(cmd="cmd_if",reqs=[flag("G1112")],
                cmdblocks=[[relabel(2,5)],[relabel(3,5)]])
    return dict(cmd="cmd_if",reqs=[flag("G1137")],cmdblocks=[[relabel(2,4)],[allies]])


def road(room,undo):
    event=room["event"]["#5#"]["page"][1]
    rows=event["cmdblock"]
    i=next(j for j,c in enumerate(rows) if c.get("lvar")=="G1145")-1
    assert "Get Akari to the crater shrine" in rows[i-1]["text"]
    choice=rows[i]
    if choice["cmd"]=="cmd_if":
        raw=deepcopy(choice["cmdblocks"][0][0])
        raw["text0"],raw["text1"]=BASE
        if choice!=menus(raw):
            raise ValueError("M439 #5: route options changed")
        choice=raw
    assert choice["cmd"]=="cmd_choices" and (choice["text0"],choice["text1"])==BASE
    assert [[(c["lvar"],c["rvar"]) for c in arm] for arm in choice["cmdblocks"]]==[
        [("G1144",1)],[("G1144",2)]]
    rows[i]=choice if undo else menus(choice)


def lantern(room,undo):
    # The open slope skirts #8. Recheck the same obligation at the lantern,
    # inside the existing !G1151 and G1148 guard, before setting any flags.
    events=room["event"]
    pages=events["#9#"]["page"]
    scene,=pages[0]["cmdblock"]
    assert scene["reqs"]==[flag("G1151",False),flag("G1148")]
    assert scene["cmdblocks"][0][0]["lvar"]=="G1151"
    back=events["#8#"]["page"][0]["cmdblock"]
    assert back[0]["text"].startswith("The path on is narrow.") and back[1]["cmd"]=="cmd_move"
    # Later pages win before any event command runs. Preserve the story
    # page itself so the HUD, save recovery, and lantern marker stay intact.
    stop=dict(deepcopy(pages[0]),reqs=deepcopy(scene["reqs"]+ROUTE),cmdblock=deepcopy(back))
    if pages[1:] not in ([],[stop]):
        raise ValueError("M442 #9: unexpected lantern page")
    pages[1:]=[] if undo else [stop]


def original(room,mid):
    result=deepcopy(room)
    if mid=="M439":road(result,True)
    if mid=="M442":lantern(result,True)
    return result


def stage(maps):
    if "M439" in maps:road(maps["M439"],False)
    if "M442" in maps:lantern(maps["M442"],False)
