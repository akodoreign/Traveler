"""Observe the welcome, first meal and map handoff without recruiting on a test hook."""
import json
from pathlib import Path
import re
import sys
import unittest
import playbot
from test_garden_night import PROJ,OUT
import caravan_feast as scene

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS="G060=12,G1800,G1801,G1236,G1160=239,G444,G1187,G1190,G1191,G1192,G1193,G1194,G1195,G1196,G1197,G1198,G1199,G1200,G1201,G1227=179"
CASES="heir walking both follower absent plain stop spill spoken"
GATES={k:(k in 'heir both absent spill spoken'.split(),k in 'both follower absent plain'.split(),k in ('absent','plain'))for k in CASES.split()}
RIDE="valleys808 valleys2058 sleeve482 sleeve1556 sleeve2143 sleeve3092 sleeve3512 sleeve4156 laugh874 laugh1678".split()
MEAL="first773 first2732 first4511 cake492 cake1518 cake2658".split()

def engine(k):
    tag='welcome_'+k
    heir,hired,absent=GATES[k]
    flags=[FLAGS]
    if heir:flags+=['G1030']
    if hired:flags+=['G879','G293=49','G294=3']
    if absent:flags+=['G1204']
    _,late=playbot._launch(tag,'M903',27,22,
        ['wait 7331',TRACE,'warp M281 43 14','until G1203 159000']+
        (['wait 32699']if absent else ['until G1204 135000'])+['wait 4730'],
        vars_=','.join(flags),party='',lead='P104',lv='69',
        extra=[tag,'clock 9.2','encinc 0']+(['hear']if k=='spoken'else []),
        hidden=True,quiet=True,laptop=True,choice='0',fast=k!='spoken',secs=435)
    assert not late
    verify(k)

def verify(k):
    tag='welcome_'+k
    text=(OUT/tag/'log.txt').read_text(encoding='utf8',errors='replace')
    assert '[RT] BOT finished'in text
    assert not re.search(r'AN ERROR|BOT evalf .* threw|EventRunner ERROR|BOT NOT reached|BOT .*NOT set|Forest .* unavailable|HEAR CUT',text)
    heir,hired,absent=GATES[k]
    rows=re.findall(r'^\[WELCOME\] (\w+) (\w+) (\w+) B(\d+) G(\d{3}) F(\d+/\d+) Q(\d) A(\d+) O(\d+) C(\d+) H(\w+) V(\d+) S([-01X]+) R([-01X]+) P(\d) E(\d)$',text,re.M)
    views={n:r for n,*r in rows}
    assert len(views)==len(rows)
    order=['crest','valleys','sleeve','laugh']+(['first','cake']if heir else [])+['end','sayo','inn']
    assert [n for n in views if not n[-1].isdigit()and n!='interrupted']==order,list(views)
    shots=[]if absent else RIDE[:7]if k=='stop'else RIDE[:]
    if heir:shots+=MEAL[:5]if k=='spill'else MEAL
    assert [n for n in views if n[-1].isdigit()]==shots,list(views)
    for shot in shots:
        f=OUT/tag/(tag+'_'+shot+'.png')
        assert f.stat().st_size>24000,f
    assert ('interrupted'in views)==(k in ('stop','spill'))
    for n,r in views.items():
        if n=='inn':
            assert r[:3]==['M455','P107','127'],r
            continue
        assert r[:3]==['M413','P107'if n=='sayo'else'P106','127'if n=='sayo'else'191'],(n,r)
        assert r[3:5]==[str(int(heir))+'1'+str(int(absent)),'49/3'if hired else'0/0'],(n,r)
        active,actors,props,live,held,visible,same,restored,player,error=r[5:]
        assert error=='0' and held[-1]=='0' and 'X'not in held,(n,r)
        if absent:assert live[0]==held[0]=='0',(n,r)
        if n in ('end','sayo','interrupted') or (absent and n.startswith(('crest','valleys','sleeve','laugh'))) or k=='stop' and n=='laugh':
            assert active+actors+props=='000' and held=='0000',(n,r)
            if n=='interrupted':assert player=='1',(n,r)
            if n=='interrupted' or (n=='end' and k not in ('stop','spill')):
                if heir:assert restored[2]=='1',(n,r)
                elif not absent:assert restored[:2]=='11',(n,r)
            continue
        assert active=='1'and player=='0',(n,r)
        if n.startswith(('first','cake')):
            assert held=='0010' and visible[2]=='1'and actors=='1'and props=='4',(n,r)
        else:
            assert held=='1100' and visible[:2]=='11' and props=='0',(n,r)
            assert actors==('2'if n.startswith(('sleeve','laugh'))else'1'),(n,r)
        if hired:assert visible[-1]=='0',(n,r)
    normal=scene.story(scene.original(json.loads((PROJ/'data/map.json').read_bytes())['M413']))
    expected=[x['text']for x in normal[2:5]+(normal[5]['cmdblocks'][0]if heir else [])]
    lines=[s for s in text.splitlines() if s.startswith('[RT] MSG ') and any(s.endswith(a)for a in expected)]
    if k=='spoken':expected=[x for x in expected for _ in range(2)]
    assert len(lines)==len(expected) and all(s.endswith(x)for s,x in zip(lines,expected)),lines
    assert ('Tamotsu passes him a rice cake under the table.'in text)==heir

class CaravanFeast(unittest.TestCase):
    def test_welcome(self):
        room=json.loads((PROJ/'data/map.json').read_bytes())['M413']
        prior=scene.original(room)
        self.assertEqual([k for k,v in room['event'].items()if v!=prior['event'][k]],['#10#'])
        path=scene.story(prior)
        self.assertEqual(path[0]['lvar'],'G1203')
        self.assertEqual(path[5]['reqs'],[dict(lvar='G1030',op='==',rvar=True)])
        self.assertIn('P107',path[6]['code'])
        self.assertEqual(path[-1]['dest']['mapid'],'M455')
        for i,m in ((3,'EP172'),(7,'EP1101'),(9,'EP661'),(59,'EP661')):
            self.assertEqual(room['event']['#%d#'%i]['mdlid'],m)
        for i in range(2):
            scene.stage({'M413':prior})
            self.assertEqual(prior,room)
    def test_meal(self):
        import valley_hands as h
        self.assertLess(h.cake(146)[0],-.16)
        self.assertGreater(h.cake(219)[0],.16)
        self.assertEqual(h.PORTIONS,224)
        for f in range(224):
            x,y,z=h.cake(f)
            self.assertGreater(y,.25)
            self.assertLess(y+.022,.324)
            self.assertLess(z+.046,-.18)
        self.assertAlmostEqual(h.bowl(0)[1],.35)
        self.assertAlmostEqual(h.bowl(223)[1],.35)

if __name__=='__main__':
    for case in sys.argv[2:]:(engine if sys.argv[1]=='--engine'else verify)(case)
