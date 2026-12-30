"""A meal for eight, using only the seven map guests and the actual leader."""
import json
from pathlib import Path
import re
import sys
import unittest
import playbot
from test_garden_night import PROJ,OUT
import last_supper as scene
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS="G060=12,G1800,G1801,G1236,G1160=127,G444,G1187,G1190,G1191,G1192,G1193,G1194,G1195,G1196,G1197,G1198,G1199,G1200,G1201,G1202,G1203,G1227=179"
GATES=dict(all=(1,1),letter=(0,1),snake=(1,0),none=(0,0),stop=(1,1))
CASES=' '.join(GATES)
def engine(k):
    tag='inn_'+k
    a,b=GATES[k]
    flags=FLAGS+(',G1142'if a else '')+(',G1114'if b else '')
    _,late=playbot._launch(tag,'M903',27,22,
        ['wait 7141',TRACE,'warp M455 15 18','until G1205 133000','wait 1380'],
        vars_=flags,party='',lead='P107',lv='69',
        extra=[tag,'clock 18.3','encinc 0'],hidden=True,quiet=True,laptop=True,choice='0',fast=True,secs=310)
    assert not late
    verify(k)
def verify(k):
    a,b=GATES[k]
    text=(OUT/('inn_'+k)/'log.txt').read_text(encoding='utf8',errors='replace')
    assert '[RT] BOT finished'in text
    room=json.loads((PROJ/'data/map.json').read_bytes())['M455']
    path=scene.story(scene.original(room))
    lines=[c['text']for c in path[2:4]+(path[4]['cmdblocks'][0]if a else [])+(path[5]['cmdblocks'][0]if b else [])]
    msg=[l for l in text.splitlines()if l.startswith('[RT] MSG ') and any(l.endswith(s)for s in lines)]
    assert len(lines)==len(msg)and all(l.endswith(s)for l,s in zip(msg,lines)),msg
    hits=dict(re.findall(r'^\[INN\] (\S+) (.*)$',text,re.M))
    for n in ['inn','voices1664','smile1083']+([]if k=='stop'else (['mistake813']if a else [])+(['note946']if b else [])):
        assert hits[n].strip()=='M455 B127 Q1 A1 O%d H7 R0 P0'%(20 if n=='note946'else 19),hits
    assert hits['interrupt'if k=='stop'else'end'].startswith('M455 B127 Q0 A0 O0 H0 R7 P1'),hits
    assert hits['mitsue'].startswith('M455 B223 Q0 A0 O0 H0'),hits
    assert hits['road'].startswith('M382 B223'),hits
class TestSupper(unittest.TestCase):
    def test_arrival(self):
        m=json.loads((PROJ/'data/map.json').read_bytes())['M455']
        room=scene.original(m)
        self.assertEqual([room['event']['#%d#'%i]['mdlid']for i in range(2,9)],['EP%d'%j for j in range(200,207)])
        for i in range(2):
            scene.stage({'M455':room})
            self.assertEqual(room,m)
        self.assertIn('P105',scene.story(scene.original(room))[6]['code'])
if __name__=='__main__':
    for c in sys.argv[2:]:(engine if sys.argv[1]=='--engine'else verify)(c)
