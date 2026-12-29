"""Keep Kabuki grading and actual victory separate in the north garden."""
from copy import deepcopy
from crane_camp import access, RET
from kudo_staging import code, either, flag, setv, wait

CAST=("EP544","EP545","EP546","EP305","EP482","EP307")
FUTURE=[flag(key,False) for key in ("G1646","G428","G434","G1207")]
LIVE=[flag("G425"),flag("G426",False),*FUTURE]
FRONT="Bring Rensei to the garden stage to rehearse the play."


def beat(k, ms=0):
    return [code(f'::Rokugan.mirrorBeat("{k}");')] + ([wait(ms)] if ms else [])


def restore_lines(commands):
    # Preserve the installed readings on fresh gen_maps output too. The
    # clappers cue is shared by both difficulties.
    notes={
        "Oh, please let me direct.":"happy",
        "You're a Scorpion.":"neutral",
        "I'm an actress. The Scorpion part is a hobby.":"happy",
        "Yes. Mean it. She can tell flattery from worship.":"neutral",
        "How do you know?":"neutral",
        "Because I can.":"happy",
        "Exactly. She can only follow one.":"happy"}
    def visit(block):
        for cmd in block:
            phrase=cmd.get("text","")
            if phrase in notes:cmd.setdefault("emo",notes[phrase])
            if phrase.startswith("The ki close the last act."):
                cmd["text"]=phrase.replace("The ki close","The ki, the stage clappers, close",1)
            for sub in cmd.get("cmdblocks",[]):visit(sub)
    visit(commands)


def stage(maps):
    if "M555" not in maps:return
    events=maps["M555"]["event"]
    for i,model in enumerate(CAST,8):
        event=events[f"#{i}#"]
        pg,=event["page"]
        if event["mdlid"]!=model or pg["cmdblock"] or pg["memo"]!="prop":
            raise ValueError(f"Garden cast changed at #{i}")
        event["reqs0"]=deepcopy(LIVE)
        pg["reqs"]=deepcopy(LIVE)
        event["spawndist"]=5
    page,=events["#14#"]["page"]
    guard,=page["cmdblock"]
    c=guard["cmdblocks"][0]
    if beat("stage")[0] in c:
        if (page["reqs"]!=FUTURE or c.count(setv("G426"))!=1 or
                c.index(setv("G426")) < c.index(beat("oath")[0])):
            raise ValueError("Check the end of the north-garden rehearsal")
        return
    if (page["trigger"]!=5 or guard["reqs"]!=[flag("G426",False),flag("G425")]
            or len(c) not in (41,42) or c[0]!=setv("G426") or c[16]!=c[0]
            or c[13]["cmd"]!="cmd_choices" or c[30].get("gid")!=174
            or "kabukiStageEnd" not in c[39].get("code","")
            or c[15]["reqs"]!=[flag("G438",4,">=")]
            or c[15]["cmdblocks"][0][0]!=setv("G427")):
        raise ValueError("Check the garden choices, production and Nashiko fight")
    restore_lines(c)
    page["reqs"]=deepcopy(FUTURE)
    # The audience stays for the performance, the interruption and the oath.
    # Preserve both grade messages at the actual curtain. G427 is a later
    # exploit in the finale and is never used in this battle.
    quality=c[15]["cmdblocks"][0].pop(0)
    earn=either(deepcopy(c[15]["reqs"]),[quality])
    retry=either([flag("RESULT",1)],[],[
        code("::Rokugan.kabukiStageEnd( 37.00, 20.00, 3.14159);"),*beat("retry"),RET])
    c[:]=[*access(FRONT),*beat("stage",435),*c[1:9],*beat("margin",540),*c[9:11],
          *beat("audience",650),c[11],c[12],*beat("players"),c[13],
          either([flag("G1231",1)],beat("fold",915)),
          either([flag("G1231",2)],beat("reprise",1690)),c[14],c[15],
          *beat("clap",755),c[17],*beat("path",2960),c[18],
          *beat("woman",475),c[19],c[20],c[21],*beat("boards",2110),c[22],
          *beat("bride",520),*c[23:26],*beat("fan",590),c[26],
          *beat("wings",1135),*c[27:30],*beat("duel"),c[30],retry,
          *beat("cut",805),c[31],c[32],*beat("smoke",1640),c[33],
          *beat("blood",570),*c[34:37],*beat("exit",3220),c[37],
          *beat("oath",1990),c[38],c[39],*beat("clear"),earn,c[16],*c[40:]]
