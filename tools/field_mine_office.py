"""Dress the closed jade mine after field_mine_lights.py.

Keep the six tool markers and every Check position. Hide only the foreman's
book (on the existing G1013 flag). The three imported chest proxies were the
original box markers for the carts and have no corresponding loot events.
"""
import argparse
import json

from field_furniture import ENV, BLACK, BRONZE, BRASS, Mesh, PALE, RED, bar, box
from field_surface import fine_furniture

WOOD = (113, 66, 38)
SOOT = (43, 31, 31)
JADE = (35, 86, 68)
LABEL = (234, 209, 160)
IRON = (86, 93, 93)
DESK = "field_iuchi_writing_table"
LEDGER = "field_iuchi_ledger"
CART = "scorp2_m_iuchi_mine_cart"
LAMP = "scorp2_v_iuchi_diorama_andon"


def office():
    m = Mesh()
    # Deep cross-feet, upright joinery, small drawers and worn metal stops.
    for side in (-1, 1):
        x = side*.527
        box(m,x,0,0,.117,.051,.527,SOOT)
        for z in (-.189,.189):
            box(m,x,.05,z,.079,.402,.083,WOOD)
            box(m,x,.059,z,.085,.054,.091,IRON)
            box(m,x,.371,z,.093,.047,.089,BRONZE)
        bar(m,(x,.124,-.19),(x,.124,.19),.021,SOOT)
        box(m,side*.296,.276,0,.48,.158,.432,SOOT)
        box(m,side*.296,.294,-.224,.449,.112,.017,WOOD)
        box(m,side*.296,.323,-.236,.103,.055,.015,BRONZE)
        bar(m,(side*.296,.35,-.241),(side*.296,.35,-.269),.017,BRASS)
        for dx in (-.195,.195):
            bar(m,(side*.296+dx,.351,-.228),(side*.296+dx,.351,-.238),.009,BLACK)
    box(m,0,.414,0,1.216,.04,.522,SOOT)
    box(m,0,.453,0,1.303,.058,.591,(216,154,97),"cedar")
    box(m,0,.51,0,1.325,.018,.596,BRONZE)
    box(m,0,.527,0,1.30,.018,.573,WOOD)
    for x in (-.611,.611):
        box(m,x,.464,-.304,.059,.062,.023,IRON)
        bar(m,(x,.491,-.308),(x,.491,-.326),.011,BRASS)
    # Brush cradle, ink slab and ceramic water dropper at the far end.
    box(m,.435,.545,.127,.293,.031,.203,SOOT)
    bar(m,(.378,.576,.127),(.378,.591,.127),.075,IRON,12)
    bar(m,(.378,.591,.127),(.378,.597,.127),.058,BLACK,12)
    bar(m,(.511,.576,.127),(.511,.641,.127),.039,JADE,10)
    bar(m,(.511,.64,.127),(.511,.679,.127),.019,PALE,10)
    for x in (.318,.529):
        box(m,x,.545,-.107,.029,.031,.089,SOOT)
    bar(m,(.251,.586,-.107),(.591,.586,-.107),.012,BRASS)
    bar(m,(.216,.586,-.107),(.266,.586,-.107),.013,BLACK)
    bar(m,(.182,.586,-.107),(.231,.586,-.107),.007,SOOT)
    return m


def book():
    m = Mesh()
    # Jade cloth covers and a vermilion closure order visible on the final leaf.
    box(m,0,0,0,.582,.026,.409,JADE)
    for side in (-1,1):
        x = side*.138
        box(m,x,.026,0,.262,.032,.371,LABEL)
        box(m,x,.057,0,.268,.008,.379,PALE)
        for i in range(6):
            ink = BLACK if side==-1 or i!=5 else RED
            u = x+.103-.04*i
            for j in range(7-(2*i+side)%4):
                if side==1 and i<=1 and j>=5:
                    break
                v = .146-.043*j
                box(m,u,.065,v,.009,.003,.028,ink)
                if (i+j)%3:
                    box(m,u,.066,v+.005,.023,.003,.007,ink)
    box(m,.228,.065,-.136,.061,.004,.062,RED)
    for k in (-.012,.012):
        box(m,.228+k,.069,-.139,.008,.003,.031,PALE)
    for z in (-.148,-.088,.088,.148):
        bar(m,(-.025,.068,z),(.024,.068,z),.004,BRONZE)
    return m


def files(raw):
    db = json.loads(raw)
    room = db["M406"]
    poses = room["placements"]
    table = [DESK,19.25,1.5,18.75,1.,0.]
    paper = dict(pose=[LEDGER,19.134,2.045,18.739,1.,-.032],
                 reqs=[dict(lvar="G1013",op="==",rvar=False)])
    old = ["scorp2_v_iuchi_notes_table_story_palette",19.25,1.524,18.75,.92,.09]
    boxes = [p for p in poses if p[0]=="scorp2_f_box_50x50x50"]
    lamps = [q for q in poses if q[0]==LAMP and (q[1],q[3]) in ((19.25,17.25),(18.25,18.25))]
    carts = [p for p in poses if p[0]==CART]
    expected = [(27.25,10.75) if old in poses else (27.75,11.), (34.75,10.25), (32.75,13.25)]
    if len(lamps)!=1 or [(p[1],p[3]) for p in carts]!=expected:
        raise ValueError("Check the M406 cart and lamp positions")
    if old in poses:
        if table in poses or [(q[1],q[3]) for q in boxes]!=[(27.25,11.25),(35.25,11.25),(29.25,14.25)]:
            raise ValueError("Check the original mine proxies")
        # Keep both the first cart handle and the nearest wheel off the bend in the wall.
        carts[0][1], carts[0][3] = 27.75, 11.
        poses[poses.index(old)] = table
        room["placements"] = [p for p in poses if p not in boxes]
        room.setdefault("storyPlacements",[]).append(paper)
    if any(q[2] not in (1.524,1.5) for q in carts):
        raise ValueError("Check the M406 floor height")
    for cart in carts:
        cart[2] = 1.5
    # Give Check #9 a clear line to the book. Keep this paired with its warm point light.
    lamp, = lamps
    light, = (q for q in room["poolLights"] if (q[0],q[2])==(lamp[1],lamp[3]))
    lamp[1] = light[0] = 18.25
    lamp[3] = light[2] = 18.25
    if (room["placements"].count(table)!=1 or
        any(p in room["placements"] for p in boxes) or
        [q for q in room["storyPlacements"] if q["pose"][0]==LEDGER]!=[paper]):
        raise ValueError("Check the foreman's desk and G1013 ledger")
    return {"index.json":json.dumps(db,ensure_ascii=False,indent=2).encode(),
            **fine_furniture(DESK,office()), **fine_furniture(LEDGER,book())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply",action="store_true")
    args = parser.parse_args()
    for name,data in files((ENV/"index.json").read_bytes()).items():
        path = ENV/name
        if path.exists() and path.read_bytes()==data:
            continue
        if not args.apply:
            raise SystemExit("Rebuild "+name)
        tmp = path.with_suffix(".office.tmp")
        with tmp.open("xb") as out:
            out.write(data)
        tmp.replace(path)
