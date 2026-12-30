"""Rensei reports the two cases and assigns the camps at Garden Under Shadow."""
from copy import deepcopy
from kudo_staging import code, flag, setv, wait

OPEN = [flag("G379",False), flag("G351"), flag("G352",False), flag("G1321")] + [
    flag(v,False) for v in ("G358","G361","G362","G385","G434","G1207")]
CUE = "::Rokugan.reportBeat("


def cue(key, pause=0):
    first = code(f'{CUE}"{key}");')
    return [first, wait(pause)] if pause else [first]


def scene(events):
    return events["#4#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def original(events):
    prior=deepcopy(events)
    story=scene(prior)
    if story[1]!=cue("room")[0]:
        return prior
    def strip(rows):
        copy=[]
        i=0
        while i<len(rows):
            row=rows[i]
            if row.get("code","").startswith(CUE):
                i+=1
                if i<len(rows) and rows[i]["cmd"]=="cmd_wait":
                    i+=1
                continue
            if row["cmd"]=="cmd_choices":
                for child in row["cmdblocks"]:
                    strip(child)
            copy.append(row)
            i+=1
        rows[:]=copy
    strip(story)
    return prior


def stage(maps):
    if "M217" not in maps:
        return
    events=maps["M217"]["event"]
    door=events["#4#"]["page"][1]
    assert door["trigger"]==6 and door["reqs"]==door["cmdblock"][0]["reqs"]==OPEN
    assert "#3#" not in events and events["#6#"]["mdlid"]=="EP305"
    story=scene(events)
    if story[1]==cue("room")[0]:
        if cue("end")[0] not in story:
            raise ValueError("Partial Garden report")
        return
    assert story[0]==setv("G379")
    decision,=(n for n,c in enumerate(story) if c["cmd"]=="cmd_choices")
    assert decision in (10,13)
    assert story[decision-7]["text"].startswith("The Crane generals")
    assert story[decision-3]["name"]=="Doji Sanae"
    assert story[decision-1]["text"].startswith("The border conference:")
    assert story[decision+1]==setv("G352")
    assert story[decision+2]["text"].startswith("Objective:")
    assert story[-1]["dest"]["mapid"]=="M214"
    split,together=story[decision]["cmdblocks"]
    assert split[0]==setv("G353",1) and together==[setv("G353",2)]
    split[1:1]=cue("part",1440)
    together.extend(cue("pair",1315))
    # The pre-edit source has no conditional greeting. Its later dialogue pass
    # inserts the whole G1649 exchange just before the first general is named.
    story[:]=[story[0], *cue("room",835), *story[1:3],
              *cue("listen",933), *story[3:decision-6],
              *cue("cup",988), story[decision-6],
              *cue("witness",658), *story[decision-5:decision-3],
              *cue("parallel",1065), story[decision-3],
              *cue("recognize",825), story[decision-2],
              *cue("camps",1274), *story[decision-1:decision+1],
              *cue("end"), *story[decision+1:]]
