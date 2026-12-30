"""From Rensei's last kata to the Lion board, across every Kitsuki branch."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import playbot
from test_garden_night import OUT,PROJ
import kitsuki_desk as desk

CASES="full bare cave leaves vellum temple silk furnace stop spoken old"
GROUP=dict(bare=0,cave=1,leaves=2,vellum=3,temple=4,silk=5,furnace=6,full=7,stop=7,spoken=7,old=7)
FLAGS="G060=12,G444,G1160=253,G1187,G1190,G1191,G1192,G1193,G1194,G1195,G1196,G1197,G1198,G1227=179"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
TIMES=('murmur571 saying554 count614 count1683 plus817 plus1436 frown528 frown1538 akuro711',
       'saviour998 burn736 burn1423 burn2061 turn792 turn1346 turn2022',
       'paper496 paper893 paper1658 capital1784','orchard978')

def engine(k):
    tag='desk_'+k
    n=GROUP[k]
    flags=[FLAGS]
    if k!='old':flags.extend(('G1800','G1801','G1236'))
    if n&4:flags.append('G819')
    if n&2:
        if k!='leaves':flags.extend(('G947','G948','G963'))
        flags.append('G949')
    if n&1:flags.append('G814')
    _,late=playbot._launch(tag,'M903',27,22,
        ['wait 7331',TRACE,'warp M200 57 20','until G1201 182000','wait 1331','shot '+tag+'_end','wait 604'],
        vars_=','.join(flags),party='',lead='P101',lv='69',
        extra=[tag,'encinc 0','clock 9.1']+(['hear']if k=='spoken' else []),
        hidden=True,laptop=True,quiet=True,choice='0',fast=k!='spoken',secs=298)
    assert not late
    verify(k)

def verify(k):
    n=GROUP[k]
    tag='desk_'+k
    s=(OUT/tag/'log.txt').read_text(encoding='utf8',errors='replace')
    assert '[RT] BOT finished'in s and not re.search(r'AN ERROR|BOT evalf .* threw|EventRunner ERROR|BOT NOT reached|Forest .* unavailable',s)
    records=re.findall(r'^\[DESK\] (\w+) (\w+) (\w+) B(\d+) G([01]+) V([01]+) Q(\d) A(\d+) L(\d+) F(\S+) T([\d.]+) M(\d) P(\d) E(\d+)$',s,re.M)
    obs={name:row for name,*row in records}
    assert len(records)==len(obs)
    assert obs['handoff'][:8]==['M528','P103','247',f'{n:03b}110','0000','0','0','0']
    assert obs['board'][:8]==['M242','P103','247',f'{n:03b}111','0000','0','0','0']
    assert obs['lion'][0]=='M242' and obs['lion'][1:3]in (['P103','247'],['P104','239'])
    assert obs['lion'][3:8]==[f'{n:03b}111','0000','0','0','0']
    allTimes=TIMES[0].split()
    if n&4:
        allTimes.extend(TIMES[1].split())
        if k=='stop':allTimes.remove('burn1423');allTimes.remove('burn2061')
    if n&2:allTimes.extend(TIMES[2].split())
    if n&1:allTimes.extend(TIMES[3].split())
    assert all(a in obs for a in allTimes),set(allTimes)-obs.keys()
    for key in allTimes:
        assert '_'+key+'.raw'in s,key
    prefix=[name for name in obs if not name[-1].isdigit() and name not in ('interrupted','lion','handoff','board')]
    wanted=list(desk.BASIC.values())[:-1]
    for bit,(_, *keys)in zip((4,2,1),desk.TOKENS.values()):
        if n&bit:wanted+=keys
    assert prefix==wanted+['end'],prefix
    for label,r in obs.items():
        assert r[-1]=='0'
        if label in ('lion','handoff','board'):continue
        assert r[:4]==['M528','P102','251',f'{n:03b}110'],(label,r)
        if label in ('end','interrupted'):
            assert r[4:8]==['0000','0','0','0'] and r[-2]=='1',(label,r)
            continue
        leaf=(n&2) and label.startswith(('paper','capital','orchard'))
        scene=f'{int(bool(n&4))}'*2+str(int(bool(leaf)))+str(n&1)
        assert r[4:8]==[scene,'1','1','8'if label=='burn736' else '0'],(label,r)
        assert r[-3:-1]==['1','0'],(label,r)
    if n&2:
        before,middle,after=[float(obs[k][9])for k in ('paper496','paper893','paper1658')]
        assert 333<before<343<middle<370<394<after,(before,middle,after)
    if n&4:
        assert 238<float(obs['turn792'][9])<251<float(obs['turn1346'][9])<275<float(obs['turn2022'][9])<305
    assert obs['frown528'][8]=='guard' and obs['frown1538'][8]==obs['akuro711'][8]=='laugh'
    assert 97<float(obs['plus817'][9])<114<float(obs['plus1436'][9])
    if k=='stop':assert 'interrupted'in obs
    if k=='spoken':assert '[RT] HEAR SAY'in s and '[RT] HEAR CUT'not in s

class Evidence(unittest.TestCase):
    def test_desk(self):
        room=json.loads((PROJ/'data/map.json').read_bytes())['M528']
        baseline=desk.original(room)
        a=desk.scene(baseline)
        self.assertEqual([c.get('emo')for c in a[3:8]],['worried',None,'surprised',None,'happy'])
        self.assertTrue(a[7]['zoom'])
        self.assertIn('P103',a[11]['code'])
        self.assertEqual(a[-1]['dest']['mapid'],'M242')
        for n in range(8):
            work=deepcopy(baseline)
            for _ in range(2):
                desk.stage({'M528':work})
                self.assertEqual(work,room)
            state={k:bool(n&v)for k,v in zip(('G819','G949','G814'),(4,2,1))}
            def lines(row):
                for c in row:
                    if c['cmd']=='cmd_if':
                        if state[c['reqs'][0]['lvar']]:yield from lines(c['cmdblocks'][0])
                    elif c['cmd']=='cmd_showmsg':yield c
            self.assertEqual(list(lines(a)),list(lines(desk.scene(work))))
            self.assertEqual(len(list(lines(a))),6+(3 if n&4 else 0)+(2 if n&2 else 0)+(n&1))

if __name__=='__main__':
    if '--engine'in sys.argv:
        for k in sys.argv[2:]:engine(k)
    else:unittest.main()
