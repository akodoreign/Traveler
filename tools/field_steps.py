"""The gatehouse flight on the three keeps with a 2.5 m approach and 50 cm sill."""
from field_furniture import ENV, Mesh, encode, bar, box, BRASS, BLACK, BRONZE


# All positions are relative to the foot of the original ramp at (37, 2, 16).
# The six-cell solid stair and portal remain the authority for navigation.
BASE = (131, 122, 112)
WALL = (193, 175, 155)
TOP = (255, 239, 203)


def level(h):
    """Original ramp has half grade at the foot and the landing."""
    if h < .25:
        return h*2
    if h > 2.25:
        return 2.5+(h-2.25)*2
    return h+.25


def course(m, x0, x1, lo, hi, z0, z1, tint):
    m.box("stone", x0, x1, lo, hi, z0, z1, s=1.012, col=tint)


def bevel(m, a, b):
    # Carved granite curbs follow the slope with no overhang into the route.
    contour = [(.128,.295), (.50,.567), (1.,1.119), (1.74,1.938),
               (2.,2.203), (2.52,2.601), (2.97,2.841)]
    for (z0, y0), (z1, y1) in zip(contour, contour[1:]):
        for off, spread, h, tint in ((-.090, 0, .42, WALL), (-.055, .008, .04, BASE),
                                     (0, .014, .058, TOP)):
            A, B = a-spread, b+spread
            Y, Z = y0+off, y1+off
            m.quad("stone", [(A,Y,z0), (A,Z,z1), (B,Z,z1), (B,Y,z0)], col=tint)
            m.quad("stone", [(A,Z-h,z1), (A,Z,z1), (A,Y,z0), (A,Y-h,z0)], col=tint)
            m.quad("stone", [(B,Y-h,z0), (B,Y,z0), (B,Z,z1), (B,Z-h,z1)], col=tint)
    for z, y in ((.211, .009), (2.94, 2.423)):
        x = (a+b)*.5
        for off, w, h, tint in ((0, .391, .143, BASE), (.13, .294, .36, WALL),
                                 (.454, .36, .074, TOP), (.522, .305, .055, WALL)):
            box(m, x, y+off, z, w, h, w, tint, "stone")
        for dy, r, length, c in ((.574, .114, .052, BLACK), (.626, .078, .082, BRONZE),
                                 (.702, .062, .044, BRASS)):
            bar(m, (x,y+dy,z), (x,y+dy+length,z), r, c, 12)


def flight():
    m = Mesh()
    # Jointed treads, lighter dressed nosings and darker risers. Close the
    # triangular voids under both sides of the first and last risers.
    for i in range(12):
        r = 2.5/12
        y = r*(i+1) + .023
        z = level(i*r)
        end = level((i+1)*r)
        course(m, -1.54, 1.54, -.026, y-.043, z, end+.004, WALL)
        course(m, -1.54, 1.54, y-.049, y-.013, z-.005, end+.002, BASE)
        joints = [-1.55, -.51, .51, 1.55] if i%2 else [-1.55, -1, 0, 1, 1.55]
        for j, (a,b) in enumerate(zip(joints, joints[1:])):
            tint = tuple(v-(i*7+j*11)%18 for v in TOP)
            course(m, a+.003, b-.003, y-.041, y, z-.016, end, tint)
    # The cut stone podium spans the exact ten-cell landing footprint. Seven
    # panelled courses on the face and a staggered flagstone paving pattern.
    course(m, -2.52, 2.52, -.03, 2.513, 2.966, 5.502, BASE)
    for i in range(7):
        y = i*.35
        joints = [-2.53]+[x+i%2*.422 for x in [-2.12, -1.26, -.42, .42, 1.26]]+[2.53]
        for a,b in zip(joints,joints[1:]):
            course(m, a+.009, b-.009, y+.004, y+.337, 2.934, 2.975, WALL)
    for i in range(4):
        z = 2.921+i*.647
        joints = [-2.553]+[x-i%2*.43 for x in [-1.78,-.8,.16,1.12,2.08]]+[2.553]
        for a,b in zip(joints,joints[1:]):
            shade = tuple(v-8*i for v in TOP)
            course(m, a+.005, b-.005, 2.417, 2.526, z, z+.641, shade)
    for s in (-1, 1):
        x = s*1.506
        bevel(m, x-.146, x+.146)
        # The old east edge of the garden bridge meets a hedge. It slopes
        # diagonally from the outer tread joint up to the retaining wall.
        # Cap that seam with a matching pair of sloping dressed stones.
        for z0,z1,h0,h1 in ((.7,1.6,.385,.385), (1.6,2.0,.385,.385),
                            (2.,2.5,.385,.139), (2.5,2.81,.139,0.)):
            verts = [(s*.991,z0-.231,z0), (s*.991,z1-.231,z1),
                     (s*1.391,z1-.231+h1*.8,z1), (s*1.391,z0-.231+h0*.8,z0)]
            m.quad("stone", verts[::s], col=WALL)
    for i in range(3):
        z = 4.564 + i*.261
        w = 2.526 - i*.197
        y = 2.526 + (i+1)*.151
        course(m, -w/2, w/2, 2.506, y-.029, z, 5.527, WALL)
        course(m, -w/2-.016, w/2+.016, y-.033, y, z-.019, 5.527, TOP)
    return m


if __name__ == "__main__":
    for filename, data in encode("keep_granite_flight", flight()).items():
        (ENV/filename).write_bytes(data)
