"""Shared upright kneel for desk work. Model X is forward, Y is up."""
import numpy as np

from drop_soup_motion import local_matrix, matrix, quaternion
from quarry_motion import blend


def desk_keys(parts, lift=15.):
    """Keep the shins grounded and leave the wrists to the scene's IK.

    Town frame 162 folds the actor over a wash basin. Keep its lower leg
    orientation but solve the thighs for the desk height, then start the
    reading motion from neutral spine rotations instead of the wash bow.
    Lift is measured in rig units, before the individual actor scale.
    """
    bind = {b['id']: b['bind'] for b in parts}
    lean = {'spine': -.083, 'chest': -.087, 'neck': -.114, 'head': -.043}
    base, bent = {}, {}
    z = np.array([0., 0., 1.])
    for bone in parts:
        name, parent = bone['name'], bone['parent']
        original = bone['keys'][162]
        k = blend(original, original, 0.)
        m = local_matrix(original) @ base.get(parent, np.eye(4))
        base[bone['id']] = m
        if name in ('pelvis', 'sheathed'):
            k['p'][1] += lift
        elif name.startswith('thigh'):
            knee = next(b for b in parts if b['parent'] == bone['id'] and b['name'].startswith('shin'))
            dx, dy, _ = np.array(knee['keys'][162]['p']) @ m[:3, :3]
            angle = np.arcsin((dy - lift) / np.hypot(dx, dy)) - np.arctan2(dy, dx)
            bent[bone['id']] = m[:3, :3] @ matrix(z, angle)
            k['q'] = quaternion(bent[bone['id']] @ np.linalg.inv(base[parent][:3, :3]))
        elif name.startswith('shin'):
            k['q'] = quaternion(m[:3, :3] @ np.linalg.inv(bent[parent]))
        elif name in lean:
            k['q'] = quaternion(bone['bind'][:3, :3] @ matrix(z, lean[name])
                                @ np.linalg.inv(bind[parent][:3, :3]))
        yield bone, k
