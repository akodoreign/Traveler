"""History and exact cue checks for the final walk, also used by the M456 integration."""
import json
import sys
import unittest
from test_garden_night import PROJ
import mitsue_return as scene

def original(m):
    s=scene.story(m)
    return scene.original(m) if s[1]==scene.cue('evening') else m

def lines(m,spoken,fox):
    s=scene.story(original(m))
    return [v['text']for v in s[2:4]+(s[4]['cmdblocks'][0]if spoken else [])+
            (s[5]['cmdblocks'][0]if fox else [])+[s[6]]]
class TestReturn(unittest.TestCase):
    def test_road(self):
        room=json.loads((PROJ/'data/map.json').read_bytes())['M382']
        prior=scene.original(room)
        for j in range(4):
            actual=lines(room,j&1,j&2)
            self.assertEqual(len(actual),3+3*bool(j&1)+bool(j&2))
            self.assertEqual(any('Fox charm' in l for l in actual),bool(j&2))
            self.assertEqual(any('Not all of it' in l for l in actual),bool(j&1))
        for i in range(2):
            scene.stage({'M382':prior})
            self.assertEqual(prior,room)
        self.assertEqual(scene.story(room)[0]['lvar'],'G1205')
if __name__=='__main__':unittest.main()
