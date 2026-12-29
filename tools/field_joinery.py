"""Interior woodwork fitted to the old plaster and stair collision surfaces.

Run python -B tools/field_joinery.py to rebuild the native props.
Dimensions are metres. The wall face is at z=0, facing toward negative z.
"""
from field_surface import fine_furniture
from field_furniture import (ENV, TEXTURE, Mesh, bar, box, encode, BLACK, BRONZE,
                             BRASS, CHESTNUT, LACQUER)

BOARD = 'board'
TEXTURE[BOARD] = 'scorp2_v_storehouse_board.png'
OAK = (242, 216, 185)
PLUM = (78, 46, 84)


def stud():
    """The original round post touched the plaster in the same depth plane."""
    m = Mesh()
    box(m, 0, .001, -.012, .5, 2.495, .041, BLACK)
    box(m, 0, .017, -.031, .449, 2.467, .018, (194, 163, 138), BOARD)
    box(m, 0, .21, -.038, .354, 2.054, .013, OAK, BOARD)
    for sign in (-1, 1):
        x = .201 * sign
        box(m, x, .175, -.041, .021, 2.152, .024, LACQUER)
        box(m, x, .226, -.054, .007, 2.046, .004, BRONZE)
    for y in (.01, 2.273):
        box(m, 0, y, -.039, .50, .211, .026, BLACK)
        box(m, 0, y+.016, -.052, .467, .178, .018, LACQUER)
        for h in (.027, .171):
            box(m, 0, y+h, -.061, .463, .013, .005, BRASS)
        for sign in (-1, 1):
            x = .161*sign
            bar(m, (x, y+.105, -.059), (x, y+.105, -.069), .019, BRONZE)
    return m


def pillar(trim=PLUM):
    """Foot and capital of a free-standing post in the great stair room."""
    m = Mesh()
    for y in (.008, 2.021):
        for dz, height, w, tint in [
            (0., .048, .613, BLACK), (.047, .017, .59, BRASS),
            (.063, .059, .573, LACQUER), (.121, .244, .542, CHESTNUT),
            (.363, .044, .56, LACQUER), (.405, .021, .59, BRONZE),
            (.424, .038, .608, BLACK)
        ]:
            box(m, 0, y+dz, 0, w, height, w, tint)
        for side in (-1, 1):
            box(m, 0, y+.148, side*.272, .411, .184, .012, trim)
            box(m, side*.272, y+.148, 0, .012, .184, .411, trim)
            for s in (-1, 1):
                u = s*.131
                bar(m, (u,y+.241,side*.275), (u,y+.241,side*.29), .027, BRASS)
                bar(m, (side*.275,y+.241,u), (side*.29,y+.241,u), .027, BRASS)
    for s in (-1, 1):
        for t in (-1, 1):
            box(m, s*.209, .469, t*.249, .027, 1.558, .013, LACQUER)
            box(m, s*.249, .469, t*.209, .013, 1.558, .027, LACQUER)
    return m


def flight():
    """Six timber treads past the upper transfer trigger, two per riser."""
    m = Mesh()
    for i in range(6):
        y, z = (i+1)*.25, i*.25-.25
        box(m, 0, .002, z+.124, 1.511, y-.006, .254, (194, 163, 138), BOARD)
        box(m, 0, y-.246, z-.005, 1.515, .203, .022, BLACK)
        box(m, 0, y-.231, z-.017, 1.28, .173, .013, LACQUER)
        box(m, 0, y-.045, z+.117, 1.522, .057, .284, OAK, BOARD)
        box(m, 0, y-.045, z-.025, 1.523, .024, .005, BRONZE)
        for s in (-1, 1):
            x = s*.702
            if i in (0, 2, 5):
                box(m, x, y-.061, z+.064, .075, .755, .074, LACQUER)
                for h in (.061, .571):
                    box(m, x, y+h, z+.064, .09, .025, .092, BRASS)
            if i in (0, 5):
                box(m, x, y+.667, z+.064, .111, .036, .116, BLACK)
                box(m, x, y+.702, z+.064, .075, .036, .075, BRONZE)
    box(m, 0, .002, 1.374, 1.511, 1.493, .252, (194, 163, 138), BOARD)
    box(m, 0, 1.458, 1.374, 1.522, .054, .248, OAK, BOARD)
    for s in (-1, 1):
        x = s*.702
        for y, r, tint in ((.595,.023,BRONZE),(.903,.048,LACQUER)):
            bar(m, (x, y-.04, -.226), (x, y+1.28, 1.094), r, tint)
    # Upper floor opening. The narrow upper landing is deep in shadow,
    # with stair noses continuing behind the lintel.
    box(m, 0, 1.445, 1.391, 1.836, 1.46, .036, BLACK)
    box(m, 0, 1.501, 1.365, 1.457, 1.329, .029, (14, 12, 18))
    box(m, 0, 2.791, 1.267, 1.922, .131, .306, LACQUER)
    box(m, 0, 2.748, 1.246, 1.942, .054, .276, BRONZE)
    for sign in (-1,1):
        x = sign*.815
        box(m, x, 1.392, 1.339, .172, 1.393, .211, LACQUER)
        box(m, x, 1.511, 1.229, .022, 1.226, .018, BRONZE)
        for h in (1.521,2.654):
            box(m, x, h, 1.323, .201, .042, .237, BRASS)
    for i in range(3):
        w = 1.362-i*.134
        box(m, 0, 1.503+i*.129, 1.328+.006*i, w, .131, .02, (68-13*i,45-8*i,42-7*i))
        box(m, 0, 1.623+i*.129, 1.306+.006*i, w, .022, .034, (119-27*i,76-15*i,50-8*i))
    return m


def iuchi_wall():
    """Six bays of shoji and a recessed case for the existing hall miniature."""
    m = Mesh()
    panel = (225, 210, 171)
    for sign in (-1, 1):
        x = sign*4.15
        box(m, x, 0., .163, 6.70, 2.52, .272, (242, 211, 180))
    for y,h,w,tint in [(0., .225, .07, CHESTNUT), (.215, .027, .085, BRONZE),
                       (2.467, .09, .078, BLACK), (2.551, .389, .046, CHESTNUT),
                       (2.917, .082, .069, LACQUER)]:
        box(m, 0, y, .018, 15.04, h, w, tint)
    for sign in (-1, 1):
        for i in range(3):
            x = sign*(1.93+2.20*i)
            box(m, x, .344, .018, 2.065, 1.956, .047, LACQUER)
            box(m, x, .396, -.008, 1.977, 1.848, .015, panel, 'paper')
            for j in range(7):
                box(m, x+.246*(j-3), .386, -.018, .019, 1.874, .019, CHESTNUT)
                box(m, x, .625+.232*j, -.027, 1.996, .02, .013, CHESTNUT)
            box(m, x, .321, -.021, 2.138, .07, .09, BRONZE)
            box(m, x, 2.293, -.021, 2.153, .051, .096, CHESTNUT)
        for j in range(4):
            x = sign*(.83+2.2*j)
            box(m, x, .001, -.016, .108, 2.467, .075, LACQUER)
            for y in (.071, 2.323):
                box(m, x, y, -.023, .154, .104, .097, BRONZE)
    # The solid rear wall bounds the case. The front stays flush with the
    # last tread and the raised lectern carries the original miniature.
    box(m, 0, .008, .272, 1.62, 1.546, .532, LACQUER)
    box(m, 0, 1.505, .33, 1.64, .076, .774, BLACK)
    box(m, 0, 1.581, .33, 1.68, .028, .758, BRASS)
    box(m, 0, 1.597, .69, 1.62, 1.0, .064, PLUM)
    for side in (-1,1):
        box(m, side*.791, 1.591, .34, .054, 1., .651, CHESTNUT)
    box(m, 0, 2.475, .332, 1.68, .091, .784, BRONZE)
    return m


def assets():
    yield "field_iuchi_wall", iuchi_wall()
    yield "field_post_cover", stud()
    yield "field_song_pillar", pillar()
    yield "field_song_flight", flight()


if __name__ == "__main__":
    for name, mesh in assets():
        # The fine brass bands on the post are 4 to 5 mm thick. The
        # coarse grid used to round them into the neighbouring boards.
        writer = fine_furniture if name == "field_post_cover" else encode
        for path, data in writer(name, mesh).items():
            (ENV/path).write_bytes(data)
