"""Return the same book to Mieko. Check the reply, visitors and the M413 handoff."""
import json
from pathlib import Path
import re
import sys
import unittest

import playbot
from test_garden_night import PROJ,OUT
import phoenix_shade as scene

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS="G060=12,G1800,G1801,G1236,G1160=247,G444,G1187,G1190,G1191,G1192,G1193,G1194,G1195,G1196,G1197,G1198,G1199,G1200,G1227=179"
GATES=dict(truth=(1,0),unasked=(0,0),forgiven=(2,1),guest=(1,1),signed=(0,2),pause=(1,1),empty=(1,0),cover=(1,1),spoken=(1,1))
CASES=" ".join(GATES)
SHOTS="volume762 volume1361 volume2579 flowers1492 white791 write747 write1809 write2943 write4161 write5333 shade742".split()
LAST="quiet516 yet487 still562".split()

def engine(k):
    tag='shade_'+k
    value,guest=GATES[k]
    flags=[FLAGS,'G697='+str(value)]
    if guest==1:flags=[FLAGS.replace('G1160=247','G1160=239'),flags[1],'G603']
    if guest==2:flags+=['G1662=103','G1675']
    if k=='empty':flags+=['G1203']
    _,late=playbot._launch(tag,'M903',27,22,
        ['wait 7331',TRACE,'warp M242 56 16','until G1202 168000','until G1203 151000',
         'wait '+('30188'if k=='empty'else'13818'),'wait 810'],
        vars_=','.join(flags),party='',lead='P104'if guest==1 else'P103',lv='69',
        extra=[tag,'clock 9.2','encinc 0']+(['hear']if k=='spoken'else []),
        hidden=True,quiet=True,laptop=True,choice='0',fast=k!='spoken',secs=390)
    assert not late
    verify(k)

def verify(k):
    tag='shade_'+k
    text=(OUT/tag/'log.txt').read_text(encoding='utf8',errors='replace')
    assert '[RT] BOT finished'in text
    assert not re.search(r'AN ERROR|BOT evalf .* threw|EventRunner ERROR|BOT NOT reached|BOT .*NOT set|Forest .* unavailable|HEAR CUT',text)
    value,guest=GATES[k]
    found=re.findall(r'^\[GARDEN\] (\w+) (\w+) (\w+) B(\d+) G(\d+) Q(\d) A(\d+) C(\w+|-) V([01][01]) R(\d) U(\d) W(\d\d) F([-\d.]+) J([-\d.]+) O(\d+) K(\d\d) I(\d+) P(\d) E(\d)$',text,re.M)
    assert text.count('[GARDEN-ROAD] owner=104 B239>B247 M903')==int(guest==1)
    visits=re.findall(r'^\[GARDEN-GUEST\] (\w+) D(\d+) G(\d{4}) S(\d) A(\d) R(\d) V(\d) M(\d)$',text,re.M)
    assert visits and visits[0][0]=='garden' and visits[-1][0]=='road',visits
    for cue,who,bits,page,active,assigned,visible,match in visits:
        if guest:assert who==('104'if guest==1 else '103'),(cue,who)
        assert bits==('1100'if guest==1 else '0001'if guest==2 else '0000'),(cue,bits)
        assert {page,active,assigned,visible,match}=={str(int(bool(guest)))},(cue,visits)
    views={n:r for n,*r in found}
    assert len(views)==len(found)
    keys=['garden','volume','flowers','white','write','shade']
    if value==1:keys+=['quiet','yet','still']
    keys+=['end','road','riders']
    if k!='empty':keys+=['supper']
    assert [n for n in views if not n[-1].isdigit() and n not in ('withdrawn','returned','interrupted')]==keys,list(views)
    shots=[] if k=='empty'else SHOTS+(LAST if value==1 else [])
    if k=='pause':shots=[n for n in shots if n not in ('write4161','write5333')]
    if k=='cover':shots=SHOTS[:3]
    assert [n for n in views if n[-1].isdigit()]==shots,list(views)
    assert all((OUT/tag/(tag+'_'+n+'.png')).stat().st_size>2000 for n in shots+['end'])
    assert ('interrupted'in views)==(k=='pause') and ('withdrawn'in views)==(k=='cover')
    cleared=False
    for n,r in views.items():
        assert r[-1]=='0',r
        if n=='supper':
            assert r[:3]==['M413','P107','127'] and r[4:6]==['0','0'],r
            continue
        if n=='riders':
            assert r[:3]==['M413','P106','191'] and r[4:6]==['0','0'],r
            continue
        assert r[:4]==['M281','P106'if n=='road'else'P104','191'if n=='road'else'239',str(value)+'1'+str(int(k=='empty'))],r
        if n=='withdrawn':cleared=True
        assert r[7]==str(int(k!='empty'and n!='withdrawn'))+str(int(bool(guest))),(n,r)
        if n in ('end','road','interrupted') or cleared or k=='empty':
            assert r[4:7]==['0','0','-'] and r[8]=='0' and r[13:16]==['0','00','0'],(n,r)
            if n in ('end','interrupted','returned') and k!='empty':assert r[9]=='1',(n,r)
            if n in ('interrupted','withdrawn'):assert r[-2]=='1',(n,r)
            continue
        assert r[4:7]==['1','1','trav_haruki'] and r[8]=='1' and r[10]=='00' and r[-2]=='0',(n,r)
        assert abs(float(r[12])-float(r[11])-488.)<.05,(n,r)
        assert int(r[13])==5+int(r[15]) and r[14]=='11',(n,r)
        if n.startswith(('volume','flowers','white')):assert r[15]=='0',r
        if n.startswith(('shade','quiet','yet','still')):assert r[15]=='20',r
    if k not in ('empty','cover'):
        assert 0<int(views['write1809'][15])<int(views['write2943'][15])<20
    normal=scene.story(scene.original(json.loads((PROJ/'data/map.json').read_bytes())["M281"]))
    cues=normal[2:7]+(normal[7]['cmdblocks'][0]if value==1 else [])
    assert len(cues)==(8 if value==1 else 5)
    lines=[s for s in text.splitlines() if s.startswith('[RT] MSG ')]
    expected=[row['text']for row in cues]
    actual=[line for line in lines if any(line.endswith(x)for x in expected)]
    if k=='spoken':expected=[line for line in expected for _ in range(2)]
    assert len(actual)==len(expected) and all(a.endswith(b)for a,b in zip(actual,expected)),actual
    assert text.count("Mieko doesn't look up.")==(1 if value==1 else 0)*(3 if k=='spoken'else 1)

class PhoenixShade(unittest.TestCase):
    def test_garden(self):
        room=json.loads((PROJ/'data/map.json').read_bytes())['M281']
        prior=scene.original(room)
        self.assertEqual([k for k,v in room['event'].items()if v!=prior['event'][k]],['#6#'])
        path=scene.story(prior)
        self.assertEqual(path[0]['lvar'],'G1202')
        self.assertEqual(path[7]['reqs'],[dict(lvar='G697',op='==',rvar=1)])
        self.assertIn('P106',path[8]['code'])
        self.assertEqual(path[-1]['dest']['mapid'],'M413')
        self.assertEqual(room['event']['#5#']['mdlid'],'EP582')
        self.assertEqual(room['event']['#4#']['mdlid'],'EP318')
        for i in range(2):
            scene.stage({'M281':prior})
            self.assertEqual(prior,room)

    def test_pen(self):
        import phoenix_brush as p
        self.assertEqual((p.START,p.WROTE,p.N),(268,388,488))
        for i,(a,b,c,d) in enumerate(p.LINES):
            for t,u,v in ((p.START+6*i,a,b),(p.START+6*i+4,c,d)):
                self.assertLess(p.np.linalg.norm(p.point(u,v)-p.brush(t)),.00001)
        for f in p.np.arange(217.,439.,.125):
            x,y,z=p.brush(f)
            if p.np.hypot(x-p.REST[0],z-p.REST[2])<.044 and y<2.385:
                self.assertLess(p.np.hypot(x-p.REST[0],z-p.REST[2]),.007)
        self.assertEqual(len(p.LINES),20)

if __name__=='__main__':
    for case in sys.argv[2:]:(engine if sys.argv[1]=='--engine'else verify)(case)
