"""The two people at the first covered lantern on the Hida road."""
from copy import deepcopy
from kudo_staging import code

START='::Rokugan.hidaMarker("'
ORDER={1:'places',2:'walk',3:'marker',4:'thanks',5:'west',10:'answer',13:'wall',15:'still',20:'end'}
EGGS="Squeak and Stich'Kik trot behind her, arguing about eggs."

def rows(room):
    return room["event"]["#11#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]

def cue(label):
    return code(START+label+'");')

def stage(maps):
    room=maps.get('M140')
    if not room:return
    active=rows(room)
    if active[1]==cue('places'):return
    assert len(active)==21 and active[0]["lvar"]=="G1198"
    assert active[2]["text"].startswith('The Hida road, the morning after.')
    assert active[3]["text"]=="At the first marker, she stops."
    assert [active[i]["time"] for i in (6,8,11)]==[320,460,760]
    assert all('EP301' in active[i]["code"] for i in (5,7,10))
    assert active[13]["text"]=="She turns back toward the Wall."
    assert "P101" in active[15]["code"] and active[20]["dest"]["mapid"]=="M200"
    trail=active[14]['cmdblocks'][0]
    assert len(trail)==1 and trail[0]["text"]==EGGS
    trail.insert(0,cue('eggs'))
    for i,label in reversed(tuple(ORDER.items())):
        active.insert(i,cue(label))

def original(room):
    out=deepcopy(room)
    active=rows(out)
    for i,label in ORDER.items():
        assert active.pop(i)==cue(label)
    trail=active[14]['cmdblocks'][0]
    assert trail.pop(0)==cue('eggs') and trail[0]['text']==EGGS
    return out
