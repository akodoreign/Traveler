"""Road maps on cedar posts. The painting is EP360, the same map as Travel.
Run from this directory with python -B field_route_board.py.
"""
from field_furniture import BLACK, BRASS, BRONZE, LACQUER, Mesh, bar, box, ENV, pm, smdl

# One mesh shared by every road. The lacquer on the crossrails and corner
# mounts follows the color of the road. Leave the map itself untinted.
ROADS = {"crab":"224a74", "crane":"75bdef", "dragon":"16834a", "lion":"dda437",
         "phoenix":"e57726", "scorpion":"af1929", "unicorn":"75449f", "ronin":"377055"}


def board():
    m = Mesh()
    cedar = (208, 153, 100)
    # Dressed stone footing, socket, timber pillar and braced lower sill.
    box(m, 0, -.07, 0, .70, .175, .49, (170, 172, 168), "stone")
    box(m, 0, .094, 0, .59, .09, .405, (224, 218, 193), "stone")
    box(m, 0, .18, 0, .255, .161, .28, BLACK)
    box(m, 0, .31, 0, .269, .038, .296, BRONZE)
    box(m, 0, .34, 0, .174, .61, .188, cedar, "cedar")
    for sign in (-1, 1):
        bar(m, (.048*sign, .44, 0), (.415*sign, .861, 0), .057, LACQUER, 7)
        bar(m, (.285*sign, .73, -.065), (.285*sign, .73, .065), .024, BRASS)
    box(m, 0, .798, 0, 1.09, .105, .188, BLACK)
    box(m, 0, .895, 0, 1.21, .745, .128, cedar, "cedar")
    for y in (.845, 1.607):
        box(m, 0, y, 0, 1.34, .067, .204, (255, 255, 255), "clan")
        box(m, 0, y+.013, 0, 1.356, .018, .211, BRASS)
    for x in (-.582, .582):
        box(m, x, .786, 0, .076, .907, .182, LACQUER)
        for y in (.807, 1.593):
            box(m, x, y, 0, .096, .107, .223, BRONZE)
            bar(m, (x, y+.054, -.126), (x, y+.054, .126), .024)
    # Inset, glazed maps. The paint faces both approaches, including the
    # north-facing high street in Hoshi-no-Ichi.
    for s in (-1, 1):
        x, z = .543*s, .078*s
        m.quad("chart", [(x, .947, z), (x, 1.558, z), (-x, 1.558, z), (-x, .947, z)],
               [(0, 1), (0, 0), (1, 0), (1, 1)])
        for y in (.919, 1.555):
            box(m, 0, y, z, 1.1, .035, .028, BRASS)
        for a in (-.535, .535):
            box(m, a, .92, z, .018, .646, .027, BRONZE)
    # Slightly upturned eaves, tiled on both slopes. Use closed panels to
    # keep the lip, ends and underside solid in low, reverse and high views.
    dark = (49, 55, 65)
    for side in (-1, 1):
        for j in range(14):
            a, b = (j-7)*.1, (j-6)*.1
            def tile(x, eave):
                y = 1.845 - .139*eave + .059*(x/.7)**4
                return (x, y, side*eave*.331)
            hull = [tile(a,False),tile(a,True),tile(b,True),tile(b,False)]
            if side < 0:
                hull.reverse()
            lower = [(x,y-.046,z) for x,y,z in hull]
            m.quad("ink", hull, col=dark if j%3 else (61, 68, 80))
            m.quad("ink", lower[::-1], col=LACQUER)
            for k in range(4):
                if k == 1 or k == (2 if side > 0 else 0) and j==13 or k == (0 if side > 0 else 2) and j==0:
                    l = (k+1)%4
                    m.quad("ink", [hull[k],lower[k],lower[l],hull[l]], col=dark if k!=1 else BRONZE)
            if j==0:
                bar(m, tile(a,False),tile(a,True),.021,dark,7)
            bar(m, tile(b,False),tile(b,True),.021,dark,7)
    for k in range(14):
        a, b = (k-7)*.1, (k-6)*.1
        bar(m, (a, 1.855+.059*(a/.7)**4, 0), (b, 1.855+.059*(b/.7)**4, 0), .044,
            BRONZE if k in (0,13) else dark, 8)
    box(m, 0, 1.654, 0, 1.13, .125, .19, LACQUER)
    return m


def assets():
    m = board()
    keys = list(m.parts)
    blob, lo, hi = smdl(m, keys)
    tex = dict(ink="cm_white.png", clan="cm_white.png", stone="mini_stone.png",
               cedar="mini_m_tail_wood.png", chart="worldmap.png")
    # Reference EP360 in its original resource directory.
    data = pm("field_route_board", lo, hi, [(k, .73, tex[k]) for k in keys])
    data = data.replace("tex/worldmap.png", "../enemy_pic/worldmap.png")
    out = {"field_route_board.mdl":blob}
    for name, color in ROADS.items():
        # Material tint is RGBA. The map painting uses its own material.
        content = "".join(line.replace("basecol = 0xffffffff","basecol = 0x"+color+"ff")
                          if 'name = "clan"' in line else line for line in data.splitlines(True))
        out["field_route_"+name+".pm"] = content.encode("utf8")
    return out


if __name__ == "__main__":
    for name, data in assets().items():
        (ENV/name).write_bytes(data)
