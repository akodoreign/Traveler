"""Repair sleeves that are fused to the waist, and torso cloth that sticks out as spikes, in the tailored outfits.

The generator (tools/blender/generated_human_body.py fit_to_bind) weighted sleeve cloth below the wrist to the legs and
skirt cloth beside the hands to the arms, and the source surfaces have the sleeve webbed to the torso. This works on the
finished meshes: it finds the thinnest line between "surely sleeve" and "surely body" cloth over the surface, gives each
side to its own bones, drops the web triangles, and closes the opening behind them with a plain lining over the ribs.

    python tools/human_fit_repair.py A101 [A135 ...]      # writes <mesh>_fit.pm/.mdl and lists them in index.json
    python tools/human_fit_repair.py --all

The old mesh stays as it is. "repaired" in native_tailoring/index.json maps old to new geometry (RokuganNativeChara.sk
addTailoredPart); dyes, crests and rules keep using the old name.
"""
import json
import struct
import sys

import numpy as np

import human_fit as h

FOLDER = h.PROJECT / "resource/native_tailoring"
MESHES = """A101 A108 A109 A109_crane_daidoji_general A111 A112 A116 A120 A120_scorpion_soshi_officer A124 A124_miyoshi
A124_sono_kagemaro A127 A128 A135 A135_lion_goroso A135_lion_takeo A140 A141 A153 A155 A159 A166 A167 A167_kusada
A167_yachiko A168 A168_mantis_ferryarcher A168_mantis_tadayasu A173 mitsue_clerk mitsue_clerk_r mitsue_shinobi
mitsue_shinobi_r mitsue_soldier mitsue_soldier_r shared_A101_4k_male trav_haruki_signature trav_rensei_A101_4k_hiplame
trav_sayo_signature trav_tamotsu_signature""".split()
SPIKED = {"A101": .5}      # torso cloth standing further than this outside its surroundings is laid flat


def ease(v):
    v = np.clip(v, 0, 1)
    return v * v * (3 - 2 * v)


def weld(points):
    _, first, inverse = np.unique(np.round(points, 3), axis=0, return_index=True, return_inverse=True)
    return first, inverse.ravel()


def edges(faces):
    return np.vstack((faces[:, :2], faces[:, 1:], faces[:, ::2]))


def is_arm(bones):
    return np.array([b.startswith(h.ARM) or b.startswith("collar") for b in bones])


def harmonic(count, edge, weight, fixed, value, limit=4000):
    """The smooth field over the surface that keeps the given values at the fixed points (conjugate gradients)."""
    x, free = value.copy(), ~fixed
    degree = np.maximum(np.bincount(edge[:, 0], weight, count) + np.bincount(edge[:, 1], weight, count), 1e-9)

    def laplace(v):
        return degree * v - np.bincount(edge[:, 0], weight * v[edge[:, 1]], count) - \
            np.bincount(edge[:, 1], weight * v[edge[:, 0]], count)
    r = np.where(free, -laplace(x), 0)
    z = r / degree
    p, rz = z.copy(), r @ z
    for _ in range(limit):
        if rz < 1e-12:
            break
        a = np.where(free, laplace(p), 0)
        step = rz / (p @ a)
        x += step * p
        r -= step * a
        z = r / degree
        rz, old = r @ z, rz
        p = z + rz / old * p
    return x


def segment(model):
    """How much each vertex belongs to a sleeve (1) or to the body (0), by its place on the surface."""
    points, weights = model.points, model.weights()
    share = weights[:, is_arm(model.bones)].sum(1)
    first, inverse = weld(points)
    welded = points[first]
    edge = edges(inverse[np.vstack(model.faces).astype(int)])
    edge = np.unique(np.sort(edge[edge[:, 0] != edge[:, 1]], 1), axis=0)
    arm = np.zeros(len(welded))
    np.maximum.at(arm, inverse, share)
    y, z = welded[:, 1], abs(welded[:, 2])
    sleeve = (arm > .95) & (y > 66) & (y < 86) & (z > 12.2)
    body = (z < 6.5) | ((arm < .05) & (y > 66) & (y < 92) & (z < 9)) | (y < 38)
    length = np.linalg.norm(welded[edge[:, 0]] - welded[edge[:, 1]], axis=1)
    field = harmonic(len(welded), edge, 1 / np.maximum(length, .05), sleeve | body, sleeve.astype(float))
    return field[inverse], share


def refit(model, field, share):
    """New weights, the sleeve share of every vertex, and the triangles that webbed sleeve and body together."""
    points, weights, names = model.points, model.weights(), list(model.bones)
    y, z = points[:, 1], points[:, 2]
    faces = np.vstack(model.faces).astype(int)
    first, inverse = weld(points)
    edge = edges(faces)
    length = np.linalg.norm(points[edge[:, 0]] - points[edge[:, 1]], axis=1)
    low = y[edge].max(1) < 78
    level = min(np.arange(.12, .62, .02), key=lambda t: (
        length[low & ((field[edge[:, 0]] > t) != (field[edge[:, 1]] > t))].sum() + .5) * (1 + abs(t - .35)))
    side = (field > level).astype(float)
    upper = ease((y - 79) / 9)
    share = side * (1 - upper) + share * upper
    count, link = len(first), inverse[edge]
    smooth, height = np.zeros(count), y[first]
    smooth[inverse] = share
    soft = ease((height - 77) / 4) * ease((96 - height) / 3) * .8       # the armpit only
    near = np.maximum(np.bincount(link.ravel(), minlength=count), 1)
    for _ in range(6):
        total = np.bincount(link[:, 0], smooth[link[:, 1]], count) + np.bincount(link[:, 1], smooth[link[:, 0]], count)
        smooth += (total / near - smooth) * soft
    share = smooth[inverse]
    arm = is_arm(names)
    old = weights * ~arm
    total = old.sum(1)
    body, good = np.zeros_like(weights), total > .5
    body[good] = old[good] / total[good, None]
    need, source = np.flatnonzero(~good & (share < .999)), np.flatnonzero(good)
    for at in range(0, len(need), 400):
        k = need[at:at + 400]
        far = ((points[k, None] - points[source][None]) ** 2 * np.array([1, 3, 1])).sum(2)
        far[z[k][:, None] * z[source][None] < 0] += 1e4
        j = np.argsort(far, 1)[:, :4]
        w = 1 / (1e-3 + np.take_along_axis(far, j, 1))
        body[k] = (body[source][j] * (w / w.sum(1, keepdims=True))[..., None]).sum(1)
    sleeve = np.zeros_like(weights)
    old = weights * arm
    total = old.sum(1)
    good = (total > .5) & (y > 64)
    sleeve[good] = old[good] / total[good, None]
    lag = .45 * ease((61 - y) / 12)     # cloth past the wrist lags behind a bent elbow, so it droops
    for end, half in (("N", z < 0), ("F", z >= 0)):
        k, up, fore = ~good & half, names.index("upper" + end), names.index("fore" + end)
        f = np.clip((np.maximum(y[k], 65) - 74) / 5, 0, 1)
        sleeve[k, up], sleeve[k, fore] = f, 1 - f
        k = (lag > 0) & half
        sleeve[k] *= 1 - lag[k, None]
        sleeve[k, up] += lag[k]
    web = (np.ptp(side[faces], axis=1) > 0) & (points[faces][:, :, 1].min(1) < 79) & (np.ptp(share[faces], axis=1) > .35)
    return sleeve * share[:, None] + body * (1 - share[:, None]), share, web


def smooth_normals(points, faces):
    cross = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    first, inverse = weld(points)
    total = np.zeros((len(first), 3))
    for i in range(3):
        np.add.at(total, inverse[faces[:, i]], cross)
    total = total[inverse]
    return total / np.maximum(np.linalg.norm(total, axis=1, keepdims=True), 1e-9)


SECTORS, LOW, HIGH = 36, 60, 99


def sector(points):
    return ((np.arctan2(points[:, 2], points[:, 0]) / (2 * np.pi) * SECTORS) + .5).astype(int) % SECTORS


def torso_radius(points, share):
    """The usual distance of the torso cloth from the spine, per height and direction."""
    k = (share < .5) & (points[:, 1] > LOW) & (points[:, 1] < HIGH)
    radius = np.full((HIGH - LOW, SECTORS), np.nan)
    for y, s, r in zip((points[k, 1] - LOW).astype(int), sector(points[k]), np.hypot(points[k, 0], points[k, 2])):
        radius[y, s] = np.fmax(radius[y, s], r)
    return np.array([[np.nanmedian(radius[max(0, i - 10):i + 11, [(j - 1) % SECTORS, j, (j + 1) % SECTORS]])
                      for j in range(SECTORS)] for i in range(HIGH - LOW)])


def flatten(points, usual, room, use):
    """Lay cloth that stands further than room outside its surroundings back onto the torso."""
    k = np.flatnonzero(use & (points[:, 1] > LOW) & (points[:, 1] < HIGH))
    radius = np.hypot(points[k, 0], points[k, 2])
    limit = usual[(points[k, 1] - LOW).astype(int), sector(points[k])] + room
    over = radius > limit
    k, scale = k[over], (limit / radius)[over]
    points[k, 0] *= scale
    points[k, 2] *= scale
    return k


def write(model, streams, faces):
    """The file again with changed streams and faces (any number of vertices)."""
    data, o = model.data, 14
    count = len(streams[h.POSITION])
    out = bytearray(data[:14])
    stride = data[18]
    struct.pack_into(">i", out, 10, count * stride)
    for _ in range(data[9]):
        head = bytearray(data[o:o + 14])
        old = struct.unpack_from(">i", head, 10)[0]
        attr, kind, elems = head[0], head[1], head[3]
        struct.pack_into(">i", head, 10, count)
        body = np.asarray(streams[attr]).astype(h.TYPES[kind]).tobytes()
        assert len(body) == count * elems * np.dtype(h.TYPES[kind]).itemsize
        out += head + body
        o += 14 + old * elems * np.dtype(h.TYPES[kind]).itemsize
    out += data[o:o + 5]
    o += 5
    for face in faces:
        head = bytearray(data[o:o + 12])
        size = struct.unpack_from(">i", head, 4)[0]
        kind = 7 if count > 65535 else head[3]
        body = face.astype(h.TYPES[kind]).tobytes()
        head[3] = kind
        struct.pack_into(">ii", head, 4, len(body), face.size)
        out += head + body + data[o + 12 + size:o + 16 + size]
        o += 16 + size
    return bytes(out + data[o:])


def lining(model, points, weights, share, web, faces):
    """Ribs-side cloth behind the web that was cut: the body's own surface, one plain tone of the outfit."""
    body, _ = h.mesh("native_human/side_takeo")
    core = body.faces[0].astype(int)
    skin = body.points
    arm = body.weights()[:, is_arm(body.bones)].sum(1)
    use = (skin[:, 1] > 58) & (skin[:, 1] < 94) & (arm < .5) & (abs(skin[:, 2]) > 2.5)
    core = core[use[core].all(1)]
    keep, index = np.unique(core, return_inverse=True)
    core = index.reshape(-1, 3)
    place = skin[keep] * (.97, 1, .97)
    cloth = np.flatnonzero((share < .1) & (points[:, 1] > 56) & (points[:, 1] < 96))
    row = np.empty(len(place), int)
    for at in range(0, len(place), 400):
        far = ((place[at:at + 400, None] - points[cloth][None]) ** 2).sum(2)
        row[at:at + 400] = cloth[far.argmin(1)]
    return place, core, row, body.stream[h.NORMAL][keep], cloth


def tone(model, name, cloth):
    """The vertex whose colour is the outfit's typical torso cloth, a little to the dark side."""
    _, materials = h.mesh(name)
    atlas = h.texture(materials[0]["texture"])
    first = np.zeros(len(model.points), bool)
    first[model.faces[0]] = True
    cloth = cloth[first[cloth]]
    uv = model.stream[h.UV][cloth].astype(float)[:, :2]
    if model.stream[h.UV].dtype.kind == "u":
        uv /= 65535
    uv %= 1
    rgb = atlas[(uv[:, 1] * (atlas.shape[0] - 1)).astype(int), (uv[:, 0] * (atlas.shape[1] - 1)).astype(int)]
    return cloth[np.abs(rgb - np.percentile(rgb, 40, axis=0)).sum(1).argmin()]


def repair(name):
    model, _ = h.mesh("native_tailoring/" + name)
    field, share = segment(model)
    weights, share, web = refit(model, field, share)
    points, faces = model.points, np.vstack(model.faces).astype(int)
    streams = {k: v.copy() for k, v in model.stream.items()}
    usual, laid = None, []
    if name in SPIKED:
        usual = torso_radius(points, share)
        laid = flatten(points, usual, SPIKED[name], share < .5)
        streams[h.POSITION] = points
        streams[h.NORMAL][laid] = np.round(smooth_normals(points, faces)[laid] * 32767)
    whole = h.Mesh(write(model, streams, model.faces))
    whole.set_weights(weights)
    streams = {k: v.copy() for k, v in whole.stream.items()}
    groups, at = [], 0
    for face in model.faces:
        groups.append(face[~web[at:at + len(face)]].astype(int))
        at += len(face)
    if web.any():
        place, core, row, normal, cloth = lining(model, points, weights, share, web, faces)
        spot = tone(model, "native_tailoring/" + name, cloth)
        extra = {k: v[row].copy() for k, v in streams.items()}
        extra[h.POSITION], extra[h.NORMAL] = place, normal
        extra[h.UV][:] = streams[h.UV][spot]
        groups[0] = np.vstack((groups[0], core + len(points)))
        streams = {k: np.vstack((v, extra[k])) for k, v in streams.items()}
    save(name, write(model, streams, groups))
    print(f"{name}: {web.sum()} web triangles cut, {len(laid)} vertices laid flat, "
          f"{int((abs(weights - model.weights()).sum(1) > .2).sum())} of {len(points)} reweighted")
    crest(name, points, share, usual)


def crest(name, cloth, share, usual):
    """The clan crest layer follows the cloth it is printed on."""
    path = f"native_tailoring/{name}_decal"
    if not h.exists(f"resource/{path}.pm"):
        return
    model, _ = h.mesh(path)
    points, weights = model.points, model.weights()
    arm = is_arm(model.bones)
    flank = np.flatnonzero(share < .5)          # a crest is printed on the torso, never across to the sleeve
    near = np.array([share[flank[((cloth[flank] - p) ** 2).sum(1).argmin()]] for p in points])
    old = weights[:, arm].sum(1)
    wrong = abs(near - old) > .1
    streams = {k: v.copy() for k, v in model.stream.items()}
    laid = flatten(points, usual, SPIKED[name] + .2, np.ones(len(points), bool)) if usual is not None else []
    if not wrong.any() and not len(laid):
        return
    if len(laid):       # the print lies on the cloth, not at the height the spike had
        torso = cloth[(share < .5) & (cloth[:, 0] < 0)]
        for k in laid:
            near3 = ((torso[:, 1:] - model.points[k, 1:]) ** 2).sum(1).argsort()[:4]
            points[k, 0] = torso[near3, 0].min() - .2
        points[:, 1:] = model.points[:, 1:]
    streams[h.POSITION] = points
    whole = h.Mesh(write(model, streams, model.faces))
    for k in np.flatnonzero(wrong):
        body, sleeve = weights[k] * ~arm, weights[k] * arm
        if not body.sum():
            body[model.bones.index("spine")] = 1
        if not sleeve.sum():
            continue
        weights[k] = body / body.sum() * (1 - near[k]) + sleeve / sleeve.sum() * near[k]
    whole.set_weights(weights)
    save(name + "_decal", bytes(whole.data))
    print(f"  crest: {int(wrong.sum())} reweighted, {len(laid)} laid flat")


def save(name, data):
    text = h.read(f"resource/native_tailoring/{name}.pm")
    head, tail = text.split(b'modeldata = "', 1)
    (FOLDER / f"{name}_fit.pm").write_bytes(head + f'modeldata = "{name}_fit.mdl"'.encode() + tail.split(b'"', 1)[1])
    (FOLDER / f"{name}_fit.mdl").write_bytes(data)
    done.append(name)


done = []


def main():
    names = MESHES if "--all" in sys.argv else sys.argv[1:]
    for name in names:
        repair(name)
    path = FOLDER / "index.json"
    text = path.read_bytes().decode()
    index = json.loads(text)
    before = index.get("repaired", {})
    after = dict(sorted((before | {n: n + "_fit" for n in done}).items()))
    pack = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))  # noqa: E731
    if "repaired" in index:
        assert pack(before) in text
        text = text.replace('"repaired":' + pack(before), '"repaired":' + pack(after), 1)
    else:
        end = text.rstrip()
        assert end.endswith("}")
        text = end[:-1] + ',"repaired":' + pack(after) + "}" + text[len(end):]
    assert json.loads(text)["repaired"] == after
    path.write_bytes(text.encode())


if __name__ == "__main__":
    main()
