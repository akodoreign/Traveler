"""Veranda for the White Gull shrine. The approach and offering box remain open."""
from field_furniture import ENV, Mesh, encode, bar, BRASS, LACQUER, BLACK


def veranda():
    m = Mesh()
    # Coordinates are local to the centre of the building, facing the square.
    # Foundation below the cutaway plinth, a painted edge and a timber floor.
    m.box("stone", -3.512, 3.512, -.48, .305, -2.197, 2.424, s=1.62, col=(216, 208, 183))
    m.box("ink", -3.545, 3.545, .287, .355, -2.232, 2.441, col=BLACK)
    m.box("ink", -3.562, 3.562, .349, .484, -2.258, 2.45, col=LACQUER)
    m.box("ink", -3.568, 3.568, .455, .478, -2.263, 2.454, col=BRASS)
    m.box("ink", -3.552, 3.552, .475, .559, -2.241, 2.442, col=BLACK)
    for i in range(16):
        z = -2.272+i*.295
        tint = (178+(7*i)%26, 126+(5*i)%19, 89+(3*i)%15)
        m.box("cedar", -3.586, 3.586, .538, .593, z, z+.283, col=tint, s=8.5)
        for x in (-3.382, -1.982, 1.982, 3.382):
            bar(m, (x,.591,z+.133), (x,.601,z+.133), .019, BLACK)
    for side in (-1, 1):
        for x in (1.433, 2.114, 2.783, 3.456):
            bar(m, (x*side, .405, -2.243), (x*side, .405, -2.282), .033, BRASS)
    # The checks are in the square south of the stair. Keep the approach
    # edge low and carry the exposed treads inside the existing blocked area.
    for i in range(4):
        z = -2.617+.166*i
        w = 1.393-.022*i
        height = .216+.116*i
        m.box("stone", -w, w, -.335, height-.044, z, -1.887, s=1.81, col=(181, 171, 149))
        m.box("stone", -w-.014, w+.014, height-.053, height, z-.021, -1.887, s=1.47, col=(235, 221, 199))
    return m


if __name__ == "__main__":
    for filename, data in encode("white_gull_veranda", veranda()).items():
        (ENV/filename).write_bytes(data)
