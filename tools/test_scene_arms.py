"""Regression checks on the packed game, after both stages of the grip build."""
import json
import unittest
import numpy as np

import quest_grip as grip
import scene_arms as arms
from valley_hands import rig


class SceneHands(unittest.TestCase):
    def test_reviewed_clips(self):
        expected = json.loads(arms.CATALOG.read_text())
        seen = set()
        for name, motion, data in arms.scan():
            if name in expected:
                with self.subTest(name=name):
                    self.assertEqual(arms.digest(data), expected[name]['result'])
                    self.assertNotEqual(expected[name]['source'], expected[name]['result'])
                seen.add(name)
        self.assertEqual(seen, set(expected))

    def test_prop_paths(self):
        for name in grip.GUIDES:
            with self.subTest(name=name):
                parts = rig('native_environment/'+name)
                error, frame, side = grip.audit(name, parts)
                self.assertLess(error, .002, (name, frame, side))

    def test_grasp(self):
        import truce_sign as fan
        parts = rig('native_environment/truce_fan')
        w = arms.world(parts)
        for host, side in ((False,'N'), (True,'F')):
            scale = fan.CHIEF if host else fan.SCALE*[1.045,1.,1.045]
            for f in (range(0,87) if host else range(74,180)):
                i = f + (180 if host else 0)
                center = fan.contact(f,host)[0]
                for finger in ('thumb','index','middle','ring','little'):
                    joint = w[finger+side+'2'][i,3,:3]*scale
                    gap = np.linalg.norm((joint-center)[::2])-fan.RADIUS
                    self.assertLess(abs(gap-.005), .004, (finger,side,i,gap))

    def test_kettle_and_axe(self):
        import two_cups as tea
        parts = rig('native_environment/mountain_tea')
        w = arms.world(parts)
        for side in 'NF':
            sign = 1 if side=='F' else -1
            b = next(b for b in parts if b['name']=='hand'+side)
            for i, m in enumerate(w['hand'+side]):
                if 110 <= i < 180:
                    continue  # the paper is a separate gesture
                if i < 110:
                    center,angle=tea.cut(i)
                    target=center+tea.tilt(angle,0.)*(.034*sign-.068)
                else:
                    center,angle=tea.pour_at(i)
                    target=center+.132*tea.tilt(angle+np.pi*.5,0.)+.029*sign*tea.Z
                thickness=tea.wrist(i,side)[2]
                pin=np.array([0.,-4.86,-sign*(.53+thickness)])
                point=pin @ np.linalg.inv(b['bind'][:3,:3]) @ m[:3,:3]+m[3,:3]
                self.assertLess(np.linalg.norm(point*tea.SCALE-target),.002,(side,i))

    def test_go_stones(self):
        import lion_reach
        parts = rig('native_environment/lion_go_hand')
        w = arms.world(parts)
        hand = next(b for b in parts if b['name']=='handN')
        touch = arms.anchor('lion_go_hand','N') @ np.linalg.inv(hand['bind'][:3,:3])
        for i, m in enumerate(w['handN']):
            player, f = divmod(i,328)
            scale, width = lion_reach.DRESS[player]
            pin = (touch @ m[:3,:3]+m[3,:3])*scale*[width,1.,width]
            target = lion_reach.target(player,f)[[2,1,0]]*[1.,1.,-1.]+[0.,.005,0.]
            self.assertLess(np.linalg.norm(pin-target), .002, i)

    def test_folded_wrist_regressions(self):
        for name in ('lion_go_hand','court_jade_mountain','harbour_hand','ford_signal','mountain_tea'):
            parts = rig('native_environment/'+name)
            named = {b['name']:b for b in parts}
            w = arms.world(parts)
            for s in 'NF':
                self.assertLess(arms.angles(w,named,s).max(),65.,(name,s))
