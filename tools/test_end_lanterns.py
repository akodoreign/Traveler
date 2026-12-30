"""Exercise one continuous meal, road, festival and handoff without altering progress."""
import json
from pathlib import Path
import re
import sys
import unittest
import playbot
import last_supper as dinner
import mitsue_return as road
import end_lanterns as scene
from test_garden_night import PROJ,OUT
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS="G060=12,G1800,G1801,G1236,G1160=127,G444,G1187,G1190,G1191,G1192,G1193,G1194,G1195,G1196,G1197,G1198,G1199,G1200,G1201,G1202,G1203,G1227=179"
GATES=dict(all=(1,1,1,1),letter=(0,1,1,0),snake=(1,0,0,1),none=(0,0,0,0),stop=(1,1,1,1))
CASES=' '.join(GATES)
def engine(k):
    tag='closing_'+k
    flags=FLAGS+''.join(','+g for x,g in zip(GATES[k],['G1142','G1114','G947','G859'])if x)
    _,late=playbot._launch(tag,'M903',27,22,
        ['wait 6792',TRACE,'warp M455 15 18','until G1207 204000','untilmap M445 57000','wait 3011'],
        vars_=flags,party='',lead='P107',lv='69',
        extra=[tag,'clock 9.4','encinc 0'],hidden=True,quiet=True,laptop=True,choice='0',fast=True,secs=323)
    assert not late
    verify(k)
def lines(ms,k):
    a,b,c,d=GATES[k]
    meal=dinner.story(dinner.original(ms['M455']))
    walk=road.story(road.original(ms['M382']))
    finale=scene.story(scene.original(ms['M456']))
    return [x['text']for x in meal[2:4]+(meal[4]['cmdblocks'][0]if a else [])+(meal[5]['cmdblocks'][0]if b else [])+
            walk[2:4]+(walk[4]['cmdblocks'][0]if c else [])+(walk[5]['cmdblocks'][0]if d else [])+walk[6:7]+finale[2:9]]
def verify(k):
    a,b,c,d=GATES[k]
    text=(OUT/('closing_'+k)/'log.txt').read_text(encoding='utf8',errors='replace')
    assert '[RT] BOT finished'in text
    rooms=json.loads((PROJ/'data/map.json').read_bytes())
    cues=lines(rooms,k)
    allcues=lines(rooms,'all')
    messages=[l for l in text.splitlines()if l.startswith('[RT] MSG ') and any(l.endswith(s)for s in allcues)]
    assert len(cues)==len(messages)and all(l.endswith(s)for l,s in zip(messages,cues)),messages
    hits=dict(re.findall(r'^\[CLOSE\] (\S+) (.*)$',text,re.M))
    stop=k=='stop'
    for n in ['voices1674','smile1083']+(['mistake813']if a else [])+(['note946']if b else []):
        assert hits[n].startswith('M455 P107 B127 Q1 A1 O%d H7 R0 P0'%(20 if n=='note946'else 19)),hits[n]
    for n in ['walk1530','favor1320']+([]if stop else (['hush1213','answer1462']if c else [])+(['charm1268']if d else [])+['east1125']):
        assert hits[n].startswith('M382 P105 B223 Q1 A1 O%d H0 R0 P0'%(1+d)),hits[n]
    for n in ['river1554','watcher1709']+([]if stop else ['beat1221','year970','rooster1856','title2245']):
        assert hits[n].startswith('M456 P105 B223 Q1 A0 O0 H0 R0 P0'),hits[n]
    assert ' F1 ' in hits['watcher1709'],hits['watcher1709']
    assert int(hits['river1554'].split(' L')[1].split()[0])>=1
    for i,n in enumerate(['interrupt_note','interrupt_favor','interrupt_watcher']if stop else ['meal_end','east_end','river_end']):
        assert (' Q0 A0 O0 H0 R%d P1 '%(7 if i==0 else 0))in hits[n],hits[n]
    h=hits['home']
    assert h.startswith('M445 P100P101P102P103P104P105P106P107 B0 Q0 A0 O0')and h.endswith('G1111'),h
    assert text.count('[RT] hour: the story says 19.0')==1
    assert '[CLOSE-EVENING] 19.00000' in text
    assert '[CLOSE-NIGHT] 23.00000' in text
class TestLanterns(unittest.TestCase):
    def test_closing(self):
        maps=json.loads((PROJ/'data/map.json').read_bytes())
        room=maps['M456']
        old=scene.original(room)
        self.assertEqual([old['event']['#%d#'%i]['mdlid']for i in range(1,28)],['EP358']*26+['EP676'])
        for key,(a,b,c,d)in GATES.items():
            self.assertEqual(len(lines(maps,key)),12+3*a+b+3*c+d)
        for i in range(2):
            scene.stage({'M456':old})
            self.assertEqual(old,room)
if __name__=='__main__':
    for c in sys.argv[2:]:(engine if sys.argv[1]=='--engine'else verify)(c)
