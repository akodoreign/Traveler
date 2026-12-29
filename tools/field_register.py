"""Small open register for the alcove at the sealed archive."""
from field_furniture import Mesh, ENV, encode, box, bar, BLACK, INDIGO, BRASS, BRONZE, PALE, LACQUER, RED


def bookrest():
    m = Mesh()
    for side in (-1,1):
        x = side*.372
        box(m, x, .0, 0, .092, .08, .444, BLACK)
        for z in (-.161,.161):
            box(m, x, .074, z, .06, .551, .075, LACQUER)
            box(m, x, .108, z, .077, .025, .086, BRONZE)
            box(m, x, .502, z, .077, .025, .086, BRASS)
    box(m, 0, .198, .0, .823, .056, .393, (96, 55, 36))
    box(m, 0, .587, .0, .917, .073, .497, LACQUER)
    box(m, 0, .659, .0, .911, .012, .49, BRONZE)
    box(m, 0, .668, .0, .891, .022, .47, BLACK)
    for j in range(3):
        x = .037*j-.072
        y = .254 + j*.075
        box(m, x, y, 0, .426, .074, .278, (LACQUER, INDIGO, BLACK)[j])
        box(m, x, y+.013, -.14, .404, .044, .018, PALE)
        for side in (-1,1):
            box(m, x+side*.131, y, -.008, .019, .076, .311, RED)
    # Cloth binding, gilded page edges and a marker over the front lip.
    box(m, 0, .687, .0, .763, .031, .407, INDIGO)
    for side in (-1,1):
        box(m, side*.18, .716, 0, .35, .044, .37, (214, 187, 126))
        box(m, side*.18, .757, 0, .346, .012, .365, PALE)
        for i in range(5):
            x = side*(.049+.059*i)
            for j in range(3+(i+2*side)%4):
                box(m, x, .769, .124-.043*j, .013 if j%2 else .022, .008, .026, BLACK)
    bar(m, (0, .739, -.189), (0, .739, .189), .016, LACQUER)
    box(m, .188, .776, -.181, .024, .011, .145, RED)
    box(m, .188, .536, -.245, .024, .249, .012, RED)
    return m


if __name__ == "__main__":
    for name, data in encode("archive_register", bookrest()).items():
        (ENV/name).write_bytes(data)
