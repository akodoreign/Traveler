"""The Lion endgame, including the counterfactual move and both report paths."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import playbot
from test_garden_night import OUT, PROJ
import lion_board as board

CASES="report castle unearned prior hidden stop voiced"
GATES=dict(report=(1,1),castle=(1,0),unearned=(0,0),prior=(0,1),hidden=(1,1),stop=(0,1),voiced=(1,1))
FLAGS="G060=12,G1160=251,G1187,G1190,G1191,G1192,G1193,G1194,G1195,G1196,G1197,G1198,G1199,G1227=179"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
SHOTS="first543 first963 first2340 answer777 answer1234 answer1745 answer3027 answer3655 answer4997 answer6030 noticed588 playful696".split()

def engine(k):
    tag='lion_'+k
    flags=[FLAGS]
    if k!='prior':flags.extend(('G1800','G1801','G1236'))
    for n,yes in zip(('G444','G569'),GATES[k]):
        if yes:flags.append(n)
    _,late=playbot._launch(tag,'M903',27,22,
        ['wait 7331',TRACE,'warp M528 24 24','until G1202 187000','until G1203 151000','wait 13818','shot '+tag+'_end','wait 743'],
        vars_=','.join(flags),party='',lead='P102',lv='69',
        extra=[tag,'clock 9.2','encinc 0']+(['hear']if k=='voiced'else []),
        hidden=True,laptop=True,quiet=True,choice='0',fast=k!='voiced',secs=455)
    assert not late
    verify(k)

def verify(k):
    tag='lion_'+k
    text=(OUT/tag/'log.txt').read_text(encoding='utf8',errors='replace')
    assert '[RT] BOT finished'in text
    assert not re.search(r'AN ERROR|BOT evalf .* threw|EventRunner ERROR|BOT NOT reached|Forest .* unavailable|HEAR CUT',text)
    assert re.findall(r'^\[RESULT\] (.+)$',text,re.M)==['40x3 45 42.5','40x3 39 48.5']
    records=re.findall(r'^\[LION\] (\w+) (\w+) (\w+) B(\d+) G([01]+) Q(\d) A(\d+) W(\d+) P(\d+) V([01]+) H([01]+) T([\d.]+) C(\w+|-) F(\w+|-) K([01]+) I(\d+) D(\d+) X(\d+) L(\d+) R(\d) E(\d)$',text,re.M)
    visits={tag:r for tag,*r in records}
    assert len(records)==len(visits)
    early,report=GATES[k]
    labels=list(board.SCENE.values())[:-1]+(list(board.REPORT)if report else [])+['end','handoff','temple']
    assert [n for n in visits if n!='interrupted' and not n[-1].isdigit()]==labels,list(visits)
    assert ('interrupted'in visits)==(k=='stop')
    shots=[n for n in SHOTS if k!='stop' or n not in ('answer3027','answer3655','answer4997','answer6030')]
    for n in shots:
        assert n in visits and '_'+n+'.raw'in text,n
    history=f'{early}{report}0110'
    cover=str(1-early)+str(int(k!='hidden'))
    for n,r in visits.items():
        assert r[-1]=='0' and r[6]=='0',(n,r)
        if n=='temple':
            assert r[:8]==['M281','P104','239',history[:-1]+'1','0','0','0','0'],r
            continue
        assert r[:4]==['M242','P104'if n=='handoff'else'P103','239'if n=='handoff'else'247',history],(n,r)
        if n in ('end','handoff','interrupted'):
            assert r[4:10]==['0','0','0','0',cover,'00'],(n,r)
            if n!='handoff':assert r[-2]=='1',(n,r)
            continue
        assert r[4:10]==['1','2','0','58','00',cover],(n,r)
        assert r[11]=='nieceuncle' and r[-2]=='0',(n,r)
        if n in ('board','first'):
            assert r[13:15]==['0000','51'],(n,r)
        if n in ('answer','answer777'):
            assert r[13:15]==['1100','53'],(n,r)
        if n=='answer1745':
            assert r[13:15]==['1110','54'],r
        if n=='answer3027':
            assert r[13:15]==['1111','55'] and r[17]=='3',r
        if n in ('answer6030','noticed','playful','everything','thanks','report','proud'):
            expected='1110' if k=='stop' else '1111'
            assert r[13:18]==[expected,'52','3','0','0'],(n,r)
    assert visits['playful696'][12]=='laugh'
    for s,count in (('The stones click for a long time.',1),('A pause.',1+report),
                    ('The whole court knows the Lion charged first.',report)):
        matches=[line for line in text.splitlines()if line.startswith('[RT] MSG ') and s in line]
        assert len(matches)==count*(2 if k=='voiced'else 1),(s,len(matches))

class ASharedLiberty(unittest.TestCase):
    def test_stones(self):
        seq=board.sequence()
        self.assertEqual(len(seq),51)
        opening,_=board.play([0]*81,seq)
        played,lost=board.play(opening,board.MOVES,2)
        self.assertEqual(lost,[[],[],[],[37,38,39]])
        self.assertEqual(board.score(played),(45,42.5))
        defended,wins=board.play(opening,(33,47,40,26),2)
        self.assertEqual(wins,[[],[],[41,42,43],[]])
        self.assertEqual(board.score(defended),(39,48.5))
    def test_staging(self):
        room=json.loads((PROJ/'data/map.json').read_bytes())['M242']
        prior=board.original(room)
        cmds=board.story(prior)
        self.assertEqual([cmds[7]['text'],cmds[9]['cmdblocks'][0][1]['text']],['A pause.']*2)
        self.assertEqual(cmds[5]['emo'],'happy')
        self.assertEqual(cmds[9]['reqs'],[dict(lvar='G569',op='==',rvar=True)])
        self.assertIn('P104',cmds[10]['code'])
        self.assertEqual(cmds[-1]['dest']['mapid'],'M281')
        for a,b in GATES.values():
            work=deepcopy(prior)
            for _ in range(2):board.stage({'M242':work})
            self.assertEqual(work,room)
            def lines(cs):
                for c in cs:
                    if c['cmd']=='cmd_showmsg':yield c
                    if c['cmd']=='cmd_if' and b:yield from lines(c['cmdblocks'][0])
            self.assertEqual(list(lines(cmds)),list(lines(board.story(work))))
            self.assertEqual(len(list(lines(cmds))),7+3*b)
            self.assertEqual(work['event']['#6#'],prior['event']['#6#'])
            self.assertEqual(work['event']['#24#'],prior['event']['#24#'])

if __name__=='__main__':
    if '--engine'in sys.argv:
        for k in sys.argv[2:]:engine(k)
    else:unittest.main()
