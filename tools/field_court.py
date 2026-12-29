"""Goroso's cells, audience floor and corridor screens. Dimensions are metres.

Recreate props with python -B tools/field_court.py. The room exporter calls
open_cells on the original room to remove the solid wall under the grille.
The level collision remains in the map so only the side aisles are open.
"""
import struct
import numpy as np

from field_furniture import (ENV, Mesh, bar, box, encode, BRASS, BRONZE, BLACK,
                             CHESTNUT, INDIGO, LACQUER, PALE)
from field_surface import fine_furniture
from field_joinery import BOARD, pillar
from field_reception import raised_mat
from field_chamber import screen

OAK = (199, 155, 119)
IRON = (47, 43, 42)
LION = (183, 98, 28)
SAFFRON = (244, 175, 52)
CRAB = (44, 69, 101)


def open_cells(raw):
    """Drop the original solid divider indices, preserving all material groups.

    Packed SMDL leaves its vertex buffers intact. Review the divider bounds
    again if the source floor changes. Intentionally idempotent.
    """
    if raw[:4] != b"SMDL" or raw[9] != 5:
        raise ValueError("Review M208 SMDL layout")
    pos = 14
    points = None
    for _ in range(raw[9]):
        role, kind, _, width, _, _, _, count = struct.unpack_from(">6BII", raw, pos)
        pos += 14
        if role == 0 and (kind, width) == (1, 3):
            points = np.frombuffer(raw, dtype=">f4", count=count*3, offset=pos).reshape(-1, 3)
        pos += count*width*{1: 4, 4: 2, 5: 1}[kind]
    if points is None or raw[pos+4] != 6:
        raise ValueError("Review M208 materials")
    pos += 5
    output = bytearray(raw[:pos])
    removed = []
    for _ in range(6):
        a,b,c,kind,n,count = struct.unpack_from(">4BII", raw, pos)
        pos += 12
        if kind != 3 or n != count*2:
            raise ValueError("Review M208 index type")
        indices = np.frombuffer(raw, dtype=">u2", count=count, offset=pos).reshape(-1, 3)
        pos += n
        x,y,z = points[indices].transpose(2, 0, 1)
        wall = ((x.min(1) >= 3.999) & (x.max(1) <= 15.001) &
                (z.min(1) >= 6.999) & (z.max(1) <= 7.501) & (y.max(1) > 1.05))
        visible = indices[~wall]
        removed.append(int(wall.sum()))
        output += struct.pack(">4BII", a,b,c,kind,visible.nbytes,visible.size)
        output += visible.tobytes() + raw[pos:pos+4]
        pos += 4
    if any(removed) and removed != [0, 0, 0, 604, 182, 0]:
        raise ValueError(f"Review M208 divider triangles {removed}")
    return bytes(output) + raw[pos:]


def grille():
    """A locked cell door faces the guard and the prisoner at x=9."""
    m = Mesh()
    for y,h,d,tint in [(0.,.196,.508,BLACK),(.191,.106,.489,OAK),
                       (.293,.032,.497,BRONZE)]:
        box(m,0,y,0,11.012,h,d,tint,BOARD if tint == OAK else 'ink')
    # Higher lintel over the central locked door keeps Morishu visible
    # through the bars from the normal room camera.
    for l,r,y in [(-5.506,-1.214,2.145),(.214,5.506,2.145),(-1.42,.42,2.818)]:
        box(m,(l+r)/2,y,0,r-l,.095,.391,OAK,BOARD)
        box(m,(l+r)/2,y+.091,0,r-l,.048,.437,BLACK)
    for x in (-1.221,.221):
        box(m,x,2.122,0,.171,.702,.442,OAK,BOARD)
        for y in (2.241,2.717):
            box(m,x,y,0,.202,.089,.467,IRON)
            bar(m,(x,y+.045,-.228),(x,y+.045,-.254),.026,BRASS)
    for x in (-5.385,-3.263,-1.221,.221,2.883,5.385):
        box(m,x,.114,0,.171,2.103,.442,OAK,BOARD)
        for y in (.234,.488,1.891,2.084):
            box(m,x,y,0,.19,.094,.465,IRON)
            bar(m,(x,y+.05,-.227),(x,y+.05,-.251),.023,BRONZE,8)
    # Rear short fence stubs from the collision grid behind the cell bars.
    for j in range(11):
        x=j-4.75
        box(m,x,.002,.483,.5,.497,.525,OAK,BOARD)
        box(m,x,.384,.478,.518,.053,.54,BRONZE)
        box(m,x,.494,.481,.528,.045,.543,IRON)
        box(m,x,.533,.481,.391,.018,.378,OAK,BOARD)
        for s in (-1,1):
            bar(m,(x+s*.151,.547,.496),(x+s*.151,.561,.496),.024,BRASS)
    for l,r,n in [(-5.385,-3.263,8),(-3.263,-1.221,8),(-1.221,.221,6),
                  (.221,2.883,11),(2.883,5.385,10)]:
        door = l == -1.221
        dz = -.083 if door else 0.
        rise = .673 if door else 0.
        for j in range(n):
            x = l+(r-l)*(j+1)/(n+1)
            bar(m,(x,.302,dz),(x,2.177+rise,dz),.027,IRON,8)
            for y in (.43,2.048+rise):
                bar(m,(x,y,dz),(x,y+.052,dz),.047,BRONZE,8)
        for y in (.392,2.093+rise):
            box(m,(l+r)/2,y,dz,r-l,.067,.111,IRON)
        if door:
            for x in (l+.133,r-.133):
                box(m,x,.302,dz,.09,1.87+rise,.125,BLACK)
            for y in (.52,1.781):
                box(m,l+.172,y,dz-.075,.477,.065,.046,IRON)
                for i in range(3):
                    x=l+.034+i*.14
                    bar(m,(x,y+.033,dz-.098),(x,y+.033,dz-.128),.022,BRASS)
            box(m,r-.114,.948,-.167,.422,.08,.06,BRONZE)
            box(m,r-.189,.81,-.211,.157,.189,.067,BRASS)
            bar(m,(r-.189,.919,-.235),(r-.189,.919,-.254),.022,BLACK)
            box(m,r-.189,.861,-.25,.025,.054,.009,BLACK)
    return m


def assets():
    yield "field_cell_grille", grille()
    yield "field_goroso_dais", raised_mat(4.5, 1.5, LION, 6)
    yield "field_yasuki_dais", raised_mat(4.5, 1.5, CRAB, 6)
    yield "field_yasuki_mat", raised_mat(1.5, 1., CRAB, 3)
    yield "field_lion_screen", screen(SAFFRON, LACQUER)
    yield "field_lion_pillar", pillar(LION)
    yield "field_crab_pillar", pillar(CRAB)


def fitted(name, mesh):
    write = encode if name in ('field_cell_grille', 'field_lion_pillar', 'field_crab_pillar') else fine_furniture
    return write(name, mesh)


if __name__ == "__main__":
    for name,mesh in assets():
        for path,b in fitted(name,mesh).items():
            (ENV/path).write_bytes(b)
