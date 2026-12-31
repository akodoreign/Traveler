"""Verify EP198 as seen by the game, including the separately scheduled idle bank."""
import json
import unittest

import numpy as np

import human_fit
from orochi_heads import BOW, END, EYES, FINE, FOE, IDLE, bind_heads, generate


class Orochi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = human_fit.motion(FOE)
        cls.ready = human_fit.motion('native_foe/fidget/EP198')

    def test_packed_bind_rebuild(self):
        for ready, key in [(False, FOE), (True, 'native_foe/fidget/EP198')]:
            expected = human_fit.read('resource/' + key + '.mot')
            # Rebuilding from either bank must ignore previously posed vertices and keys.
            for parts in (self.parts, self.ready):
                self.assertEqual(generate(parts, ready), expected)
        self.assertEqual(json.loads(human_fit.read('resource/native_foe/index.json'))['EP198']['scale'], .045)

    def test_fixed_coils_independent_heads(self):
        for bank, start, end in ((self.parts, IDLE, BOW-1), (self.ready, 155, 251)):
            named = {p['name']: p['keys'] for p in bank}
            root = named.pop('root')
            self.assertTrue(all(k == root[0] for k in root))
            self.assertEqual(len(named), 8)
            tracks = set()
            for keys in named.values():
                self.assertTrue(all(k['p'] == keys[0]['p'] and k['s'] == keys[0]['s'] for k in keys))
                self.assertEqual(keys[start], keys[end])
                track = tuple(k['q'] for k in keys[start:end+1])
                self.assertGreater(len(set(track)), 50)
                tracks.add(track)
            self.assertEqual(len(tracks), 8)
        for p in self.parts:
            keys = p['keys']
            self.assertEqual(keys[BOW], keys[IDLE])
            for first, last in [(0, 8), (10, 11), (13, 21), (23, 29), (31, 36), (38, 41), (43, 45)]:
                self.assertEqual(keys[first*FINE], keys[last*FINE])

    def test_no_cross_pull_on_eyes_or_coils(self):
        data = human_fit.read('resource/native_foe/EP198.mdl')
        mesh = human_fit.Mesh(data)
        self.assertEqual(bind_heads(human_fit.Mesh(data)).data, data)
        weights = mesh.weights()
        np.testing.assert_array_equal(weights[mesh.points[:, 1] <= 16, mesh.bones.index('root')], 1.)
        for name, eye in EYES.items():
            region = np.linalg.norm(mesh.points - eye, axis=1) < 4
            self.assertGreater(region.sum(), 40)
            np.testing.assert_array_equal(weights[region, mesh.bones.index(name)], 1.)

    def test_bow_meets_rail(self):
        # Skin the vertices of the leading jaw using the final compressed motion.
        mesh, _ = human_fit.mesh(FOE)
        weights = mesh.weights()
        jaw = ((weights[:, mesh.bones.index('neck-1_0')] > .9)
               & (mesh.points[:, 1] > 68) & (mesh.points[:, 0] > 24))
        vertices = mesh.points[jaw]
        out = np.zeros_like(vertices)
        for p in self.parts:
            matrix = np.linalg.inv(p['bind']) @ human_fit.matrix(p['keys'][END])
            out += (vertices @ matrix[:3, :3] + matrix[3, :3]) * weights[jaw, mesh.bones.index(p['name']), None]
        x, y, z = out[out[:, 1].argmin()]
        contact = [32.902804 - .036*z, 1.023917 + .036*y, 4.09398 + .036*x]
        np.testing.assert_allclose(contact, [32.5, 2.74058, 6.], atol=.005)


if __name__ == '__main__':
    unittest.main()
