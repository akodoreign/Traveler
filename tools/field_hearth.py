"""Build the shared field campfire in metres. Run python -B tools/field_hearth.py."""
from math import cos, sin, pi
from random import Random

from field_furniture import ENV, Mesh, encode


def profile(m, mat, x, z, rings, n=10):
    """A tilted, tapered stack of cross sections with a per-ring colour."""
    points, tri, colors = [], [], []
    for j, (y, dx, dz, w, d, shade) in enumerate(rings):
        for i in range(n):
            t = i * 2*pi / n
            points.append((x + dx + w*cos(t), y, z + dz + d*sin(t)))
            colors.append(shade)
            if j:
                a = (j-1)*n + i
                b = (j-1)*n + (i+1) % n
                tri += [(a, a+n, b), (b, a+n, b+n)]
    t = (len(rings)-1) * n
    for i in range(1, n-1):
        tri += [(0, i, i+1), (t, t+i+1, t+i)]
    if mat == "stone":
        # Break the ring symmetry. Faceted cuts and world-scale UVs rather
        # than the smoothed silhouette used for the fire itself.
        for i, (a, b, c) in enumerate(points):
            points[i] = (a + .017*sin(56*x + i), b + .011*sin(z*63 + i), c + .019*cos(48*z + i))
        ids = [k for face in tri for k in face]
        faceted = [points[k] for k in ids]
        uvs = [(a*.95, (c-b)*1.35) for a,b,c in faceted]
        m.tris(mat, faceted, range(len(ids)), uvs, [colors[k] for k in ids])
    else:
        m.tris(mat, points, tri, [(.5, .5)]*len(points), colors)


def ring():
    m = Mesh()
    rng = Random(624)
    m.tube("ink", (0, .0, 0), (0, .037, 0), .391, k=21, col=(45, 39, 34))
    for j in range(11):
        t = 2*pi*j/11
        x, z = .4*cos(t), .4*sin(t)
        r = rng.uniform(.108, .129)
        h = rng.uniform(.125, .202)
        g = rng.randint(74, 132)
        profile(m, "stone", x, z, [
            (-.01, 0, 0, r*.86, r*.82, (45, 35, 26)),
            (h*.39, 0, 0, r, r, (g-24, g-38, g-45)),
            (h*.81, -.01, .007, r*.85, r*.79, (g, g-11, g-17)),
            (h, -.012, .019, r*.54, r*.49, (g+32, g+24, g+16))], 7)
    return m


def kindling():
    m = Mesh()
    rng = Random(192)
    for j in range(18):
        x, z = rng.uniform(-.19, .19), rng.uniform(-.19, .19)
        m.tube("fire", (x, .04, z), (x+.009, rng.uniform(.064, .125), z), rng.uniform(.021, .056),
               k=6, col=rng.choice([(226, 57, 15), (255, 143, 24), (158, 29, 7)]))
    for j in range(7):
        t = 2*pi*j/7
        def at(r, y):
            return (r*cos(t), y, r*sin(t))
        top = rng.uniform(.207, .275)
        m.tube("ink", at(.316, .097), at(-.035, top), .067, k=9, col=(78, 42, 28))
        m.tube("ink", at(.327, .092), at(.305, .102), .054, k=9, col=(187, 107, 57))
        m.tube("ink", at(.334, .089), at(.318, .096), .035, k=9, col=(129, 74, 42))
        m.tube("ink", at(.166, .097 + .43*(top-.097)), at(-.048, top+.005), .07, k=8, col=(44, 29, 28))
        m.tube("fire", at(.146, .168 + .48*(top-.097)), at(.037, top+.038), .012, k=5, col=(248, 71, 9))
    return m


def flame():
    m = Mesh()
    # Ochre in the base, pale core, two curled tips. Offset guide centres
    # make the fire read in profile as well as from the normal high camera.
    for x, z, h, w, b in [(0, 0, .601, .116, .089), (-.061, .038, .349, .088, -.072)]:
        profile(m, "fire", x, z, [
            (.0, .0, .0, w*.61, w*.81, (237, 58, 9)),
            (.19*h, -.2*b, .0, w, w, (255, 169, 26)),
            (.38*h, -.48*b, .008, w*.89, w*.77, (255, 237, 136)),
            (.57*h, .12*b, -.018, w*.64, w*.55, (255, 113, 21)),
            (.73*h, .69*b, -.02, w*.39, w*.31, (241, 51, 9)),
            (.92*h, .91*b, .001, w*.152, w*.16, (235, 53, 7)),
            (h, .72*b, .008, .007, .007, (146, 14, 4))], 9)
    return m


def spark():
    m = Mesh()
    for x, z, y, r in [(.0, .018, .0, .013), (.098, -.039, .132, .011), (-.084, .063, .079, .008)]:
        m.tube("fire", (x, y, z), (x-.009, y+.035, z+.003), r, k=4, col=(255, 154, 21))
    return m


def files():
    for name, mesh in (("field_fire_ring", ring()), ("field_kindling", kindling()),
                       ("field_flame", flame()), ("field_embers", spark())):
        for filename, content in encode(name, mesh).items():
            if filename.endswith(".pm") and b'name = "fire"' in content:
                lines = content.splitlines(keepends=True)
                content = b"".join(line.replace(b"0xff000000", b"0xff560000") if b'name = "fire"' in line else line
                                   for line in lines)
            yield filename, content


if __name__ == "__main__":
    for name, data in files():
        (ENV/name).write_bytes(data)
