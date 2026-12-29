"""Reproject compressed route atlases onto their original world footprints.

Update path UVs and tangents. M343 rebuilds the granite terrace. M472 follows the mineral beds. The packed, unedited
source remains the build input. Run python -B tools/field_route_uv.py
to compare against the shipped output, or add --apply to regenerate it.
"""
import hashlib
import re
import struct
import numpy as np
from borders.world import KIT, PRJ, read, smdl, blocks


def project(data, group, atlas):
    ch, groups = smdl(data)
    # Some maps reuse the road material on the retaining wall. Keep
    # its upright UVs and tangents intact, including at shared edges.
    tri = groups[group]
    # A few snow caps have sloping normals whose Y quantizes to 1.
    # Keep their authored UVs. Only truly horizontal floors use this projection.
    level = (ch[1][tri] == [0.,1.,0.]).all(axis=(1,2))
    ids = np.unique(tri[level])
    other = np.concatenate([g for i,g in enumerate(groups) if i != group] + [tri[~level]])
    if len(np.intersect1d(ids, other)):
        raise ValueError("Atlas vertices shared with another material")
    coords = ch[0][ids][:,[0,2]]
    if atlas is None:
        # Repeating floor materials use 2.6 m periods, V decreasing to the north.
        expected = coords / [2.6,-2.6] + [0.,1.]
    else:
        expected = coords / np.array(atlas)
    # Do not assume another material also uses world-planar coordinates.
    if np.max(np.median(np.abs(ch[4][ids]-expected),axis=0)) > (.006 if atlas is None else .002):
        raise ValueError("Unexpected atlas scale")
    if not np.all(ch[1][ids] == [0,1,0]):
        raise ValueError("Review the changed normals before fitting the atlas")
    target = bytearray(data)
    changed = set()
    pos = 14
    for _ in range(data[9]):
        role, kind, norm, width, _, _, _, count = struct.unpack_from(">6BII", data, pos)
        pos += 14
        if role == 4:
            if (kind,norm,width,count) != (1,0,2,len(ch[0])):
                raise ValueError("Unexpected UV channel")
            uv = np.frombuffer(target, '>f4', 2*count, pos).reshape(-1,2)
            uv[ids] = expected
            changed.add(role)
        elif role == 8:
            # U follows world X. Atlas V follows Z, tiled V follows -Z,
            # so the two material families have opposite handedness.
            if (kind,norm,width,count) != (4,1,4,len(ch[0])):
                raise ValueError("Unexpected tangent channel")
            tangents = np.frombuffer(target, '>i2', 4*count, pos).reshape(-1,4)
            tangents[ids] = [32767,0,0,32767 if atlas is None else -32767]
            changed.add(role)
        pos += count*width*{1:4,4:2,5:1}[kind]
    if changed != ({4,8} if 8 in ch else {4}):
        raise ValueError("Missing UV or tangent channel")
    return bytes(target)


def files(mid, terrain, material, digest, tile_source=None):
    tile = tile_source is not None or terrain.endswith('_cakon_paddy_hut_lit')
    source = tile_source or (terrain.removesuffix('_lit') if tile else terrain)+'.mdl'
    key = terrain+'.pm'
    pm = (PRJ / KIT / key).read_bytes()
    raw = read(KIT+source)
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Review the original terrain of "+mid)
    destination = mid.lower()+'_path_atlas.mdl'
    pm = pm.replace(source.encode(), destination.encode())
    assert pm.count(destination.encode()) == 1
    slots = re.findall(r'name = "([^"]+)"', pm.decode('utf8'))
    atlas = None
    if not tile:
        stage = blocks(mid)
        atlas = [stage['W'] / 2., stage['D'] / 2.]
    model = raw
    for name in (material,) if isinstance(material,str) else material:
        model = project(model, slots.index(name), atlas)
    if mid == 'M343':
        from field_terrace import masonry
        model = masonry(model)
    if mid == 'M472':
        from field_mineral_lines import strata, border
        return {key: pm, destination: strata(model), **border()}
    return {key: pm, destination: model}


ROUTES = {
    "M472": ("m472_cm_ground", ('branch_lion_dry_grass', 'branch_copper_path'),
             "fe34f1482b8aaf17ff0e22fd0db96a49e5ce26afd3604396bcd41f0e3aa053e0", "m472_branch_landscape.mdl"),
    "M473": ("m473_cm_ground", ('zumiki_blue_white_snow', 'zumiki_pressed_snow_track'),
             "6e4ab75029ba08a89dd5fe1b09ca8e2a9b832d1b8b2ca77e0fa15b4ee5f211b3", "m473_zumiki_ice.mdl"),
    "M420": ("m420_cakon_paddy_hut_lit", "cakon_paddy_moss",
             "916557d6380c06e7fb23cdcfd05968b8d444697826a58cf89e1a9b26bd48655c"),
    "M421": ("m421_cakon_paddy_hut_lit", "cakon_tomie_ash",
             "a8afd7710e216773173fad8d7627979d092d053e2c1fb25d9025c1087d734db8"),
    "M887": ("m887_cakon_paddy_hut_lit", "cakon_tomie_ash",
             "2154d6d2f346d53f245c86b675356d048dfd29908016b4a10d34f9eea321fa68"),
    "M101": ("m101_garrison_cut_terrain", "m101_ground",
             "a4340d0d7d89269575ea53858ccfed5b1883b695c0a3a82122a79703f610700c"),
    "M343": ("m343_shiro_kitsuki_exterior", "m343_shiro_kitsuki_ground",
             "c749a42caf8a5ee5e3502fc1abbbd68fc0ea01554902955697a920b0f21fe770"),
    "M439": ("m439_oracle_shrine_exterior", "m439_oracle_ground",
             "cef103e7ff4bd8e22d781d31a5453a1b7c37c45219a4fc2095130054d91489e0"),
    "M440": ("m440_oracle_shrine_exterior", "m440_oracle_ground",
             "9f925b3266cc58af4d0d9f6871bde937534a8d4477b94a3006788f190e50bbfe"),
    "M441": ("m441_oracle_shrine_exterior", "m441_oracle_ground",
             "656e9ae646462bf813404e90af7d15bb302093a465c7e53d7ee8d72c10f18f7b"),
    "M283": ("m283_phoenix_overland", "m283_snow_track",
             "8df21c16e3bc9f4f2db9a1f572fdabfa1f87b5887142498b5fd3cc776cac9499"),
    "M284": ("m284_phoenix_overland", "m284_snow_track",
             "bd0e783b45462a410043c61dbad96adac465cd8986b7fa0fe5d8df5f798c4f06"),
    "M486": ("m486_cm_ground", "doji_tidal_footpath_atlas",
             "87f82e39376d256b454f4ed965f8a433ae9fd47d76d2ab3d9a508876d3434da0"),
}


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    for mid, terrain in ROUTES.items():
        for name, data in files(mid, *terrain).items():
            target = PRJ / KIT / name
            if args.apply:
                tmp = target.with_suffix(target.suffix+'.new')
                with tmp.open('xb') as out:
                    out.write(data)
                tmp.replace(target)
            if target.read_bytes() != data:
                raise ValueError("Rebuild "+name)
        print(mid,'verified')


if __name__ == '__main__':
    main()
