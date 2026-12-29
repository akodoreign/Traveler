"""Fit raised tatami seats in the service rooms, archives and audience halls.

Run python -B tools/field_tatami.py --apply after field_guest_floor.py.
Keep the original rugs and dais. M528 also replaces the archive furniture
and the old candle, its only freeblock. All collision remains in the map.
"""
import argparse
import hashlib
import json

import numpy as np

from field_furniture import ENV
from field_guest_floor import MATS, SUITES
from field_surface import basic_mesh


def shell(attrs, groups):
    groups = list(groups)
    pos = attrs[0][groups[3]]
    remove = np.zeros(len(pos), dtype=bool)
    for x,z in MATS:
        hit = ((abs(pos[:,:,0]-x)<=.771) & (abs(pos[:,:,2]-z)<=.521) &
               (pos[:,:,1]>=4.999) & (pos[:,:,1]<=5.520)).all(1)
        if hit.sum()!=10 or (remove & hit).any():
            raise ValueError(f'Review raised platform at {x},{z}')
        remove |= hit
    groups[3] = groups[3][~remove]
    used = np.unique(np.concatenate(groups))
    return basic_mesh({chan:a[used] for chan,a in attrs.items()},
                      [np.searchsorted(used,t) for t in groups])


def files(index, pmread, modelread):
    from borders.world import smdl
    db = json.loads(index)
    changes = {}
    for second, (stem,clan) in SUITES.items():
        room_key = 'field_guest_mat_'+clan
        for offset in (-1,1,2):
            mid = 'M'+str(int(second[1:])+offset)
            base = mid.lower()+stem[4:]
            if db[mid]['terrain'] != base:
                raise ValueError(f'Review terrain binding for {mid}')
            row = db[mid]['placements']
            want = [[room_key,x,5.,z,1.,0.] for x,z in MATS]
            present = [p for p in row if p[0]==room_key]
            if present and present!=want:
                raise ValueError(f'Review existing seats on {mid}')
            if not present:
                row.extend(want)
            old = base+'.mdl'
            raw = modelread(old)
            # Keep the distinct stair and door layouts, reusing identical floors.
            new = 'field_tatami_'+hashlib.sha256(raw).hexdigest()[:16]+'.mdl'
            if new not in changes:
                changes[new] = shell(*smdl(raw))
            if mid=='M528':
                from field_office import clear_room, furniture
                if new!='field_tatami_72b413f40e9cfd7a.mdl':
                    raise ValueError('Check M528 source before removing old furniture')
                changes[new] = clear_room(*smdl(changes[new]))
                furniture(db, changes)
            pm = base+'.pm'
            data = pmread(pm).replace(old.encode(),new.encode())
            if data.count(new.encode())!=1 or data.count(b'name = "tea_tatami"')!=1:
                raise ValueError(f'Review material groups on {mid}')
            changes[pm] = data
    changes['index.json'] = json.dumps(db, ensure_ascii=False, indent=2).encode()
    return changes


if __name__ == '__main__':
    from borders.world import read, KIT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    for _, clan in SUITES.values():
        if not (ENV/('field_guest_mat_'+clan+'.pm')).is_file():
            raise SystemExit('Build the guest room assets first')
    patch = files((ENV/'index.json').read_bytes(), lambda k:(ENV/k).read_bytes(), lambda k:read(KIT+k))
    for name, data in patch.items():
        path = ENV/name
        if not path.exists() or path.read_bytes()!=data:
            if not args.apply:
                raise SystemExit(f'Unfitted floor {name}')
            tmp = path.with_suffix('.tatami.tmp')
            with tmp.open('xb') as f:
                f.write(data)
            tmp.replace(path)
