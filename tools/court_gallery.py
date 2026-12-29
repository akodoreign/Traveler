"""Shiro Akodo S03. The gallery visit takes place between PAINT and BRACKET."""
from copy import deepcopy

from kudo_staging import choice, code, either, event, flag, go, msg, obj, page, setv, wait

TITLE = "Shiro Akodo - Central Garden gallery"
FLAGS = ("Invited into the garden", "Heard the theme", "Examined Yutaka's painting",
         "Examined the plum", "Examined the ferry", "Spoke to Yutaka", "Spoke to the poet",
         "Spoke to the envoy", "Answered the judge", "Talked to Mami", "Talked to the Soshi guest")
OBJECTIVES = (
    "Enter the Central Garden gallery northeast of the hostess.",
    "Paint the blank silk at the east end. You can explore the gallery in any order.",
    "Examine the other three paintings and speak to each artist beside their work.",
    "Talk to the artists beside their paintings.",
    "Speak to the judge by the centre of the terrace.",
    "Leave by the south steps. Speak to the hostess in the great hall for Grand Sumai.",
    "Take the east stairs. Cross to the Central Dojo in the west wing.",
)
WORKS = ("wall","plum","ferry","blade","lion","garden","stones","duty","honor")
OWN = WORKS[3:7]
TITLES = (
    "Below the Wall   /   Kaiu Yutaka",
    "First Plum   /   The Doji poet",
    "Last Crossing   /   The Mantis envoy",
    "One Snowflake   /   Akodo Shizue",
    "After the Hunt   /   Akodo Shizue",
    "The Central Garden   /   Akodo Shizue",
    "Three Stones   /   Akodo Shizue",
    "Duty   /   Central Dojo",
    "Honor   /   North Dojo",
)
# The same completion predicate drives the judge's page and the progress
# refresh after a conversation, including a visit to an artist first.
SEEN = [flag(f"G{i}") for i in range(1877,1880)]
MET = [flag(f"G{i}") for i in range(1880,1883)]
READY = [flag("G492",0,">"),*SEEN,*MET]
DURING = [flag("G491",False)]
UPDATE = code("::Rokugan.galleryProgress();")


def view(key):
    return [code(f'::Rokugan.galleryPrint("{key}");'),wait(460),
            msg(TITLES[WORKS.index(key)]),code("::Rokugan.closeGalleryPrint();"),wait(230)]


def seen(n):
    return [*view(WORKS[n]),setv(f"G{1877+n}"),UPDATE]


def exchange(who, question, a, reply, b, other, *, emotions=None):
    lines = [msg(text, who) for text in (question, reply, other)]
    if emotions:
        for line, emotion in zip(lines, emotions, strict=True):
            line["emo"] = emotion
    ask, first, second = lines
    return [ask, choice(a, [first], b, [second])]


def artist(n, body, original=()):
    read, talk = f"G{1877+n}",f"G{1880+n}"
    # Approaching the artist first also brings up a full inspection.
    return [either([flag(read,False)],seen(n)),*original,*body,setv(talk),UPDATE]


def make_room(base, painting):
    intro,theme,paint,*yutaka=painting
    props={}
    def point(n,x,z,pages,model="CE000",facing=2):
        e=event(n,[x,2,z,facing],pages,model)
        props[f"#{n}#"]=e
        return e
    leave=go("M511",35.,30.25)
    leave["dest"]["pos"][3]=3.141593
    point(1,32,11,[page([leave])])["mdl"]["r"]=[0,1.,0,1.65,1.,.66]
    point(2,32,14,[page([wait(450),code('::Rokugan.galleryWide();'),wait(750),
                          intro,theme,setv("G1876"),UPDATE],
                         [flag("G1876",False),*DURING],6)])
    for i in range(3):
        point(10+i,11+i*14,28,[page(seen(i))])["mdl"]["r"]=[0,1.,0,1.59,1.,.51]
    # Never re-issue the scroll. A pre-gallery save that already completed
    # the tournament can enjoy the exhibition without changing its entry.
    entries=[page([msg("The silk has been taken down. The other entries are still on display.")])]
    for i,key in enumerate(OWN):
        branch=paint["cmdblocks"][i]
        if branch[0]!=setv("G492",i+1):
            raise ValueError("Check Shizue's four painting answers")
        branch[:1]=[code("::Rokugan.galleryBrush();"),wait(2640),branch[0],wait(770),*view(key)]
        entries.append(page(view(key),[flag("G492",i+1)]))
    entries.append(page([msg("What will you paint?"),paint,UPDATE],[*DURING,flag("G492",0)]))
    point(13,53,28,entries)["mdl"]["r"]=[0,1.,0,1.6,1.,.51]
    wall=artist(0,exchange("Kaiu Yutaka","Where did you look first?",
        "At the fire on the battlements.","Good. I spent half the morning getting those flames to lean the right way.",
        "At the green caterpillar.","Mami spotted it too. She wanted to know which chick got it.",
        emotions=("neutral", "happy", "happy")),
        [either([flag("G1880",False)],yutaka)])
    plum=artist(1,exchange("Doji poet","The snow under my plum tree gave me trouble. Can you tell what passed there?",
        "A hare. Four marks at a time.","I followed it almost to the kitchen. The cook swears he never saw it.",
        "All I saw were two fallen petals.","I nearly brushed them off. They fell on the silk while I was working."))
    ferry=artist(2,exchange("Mantis envoy","If you wanted to board my ferry, which light would you follow?",
        "The lantern in the prow.","Then mind your step. I tied her up with a very long rope.",
        "The moon. The lantern on shore is out.","I ran out of oil. I kept enough to light the boat.",
        emotions=("neutral", "happy", "neutral")))
    for i,(model,body) in enumerate((("EP570",wall),("EP549",plum),("EP622",ferry))):
        point(20+i,16+i*14,26,[page(body)],model)
    nishi=[page([msg("You have a whole length of silk to yourself. What will you do with it?","Akodo Nishi")])]
    for i,comment in enumerate((
        "The snow will melt as soon as the blade warms. I hope nobody picks it up.",
        "A lion can sleep through anything if the right person keeps watch.",
        "Even the bend in the bridge. Did you count the posts?",
        "Those three stones on the left. I still wonder what would have happened if I'd left them alone.")):
        nishi.append(page([msg(comment,"Akodo Nishi")],[flag("G492",i+1)]))
    point(23,57,25,nishi,"EP566")
    mami=exchange("Kaiu Mami","Yutaka gave those little birds a better view of the battle than any of us had. What would you move?",
        "The nest. It's too close to the fire.","He'll say the branch is green. I'll tell him you agree with me.",
        "The battle. The birds were there first.","Ha! I'll have that entered in the siege manual.",
        emotions=("neutral", "happy", "surprised"))
    visitor=exchange("Soshi courtier","Which would you hang in your room?",
        "The plum. I like the tracks in the snow.","I'd be up all night waiting to see what followed them.",
        "The ferry. Nobody is asking the boatman to hurry.","You noticed the rope, then. He's tied up for the night.")
    point(24,13,19,[page([either([flag("G1877",False)],seen(0)),*mami,setv("G1884")])],"EP571")
    point(25,39,19,[page([*visitor,setv("G1885")])],"EP620")
    guide="The artists are standing beside their work. Your silk is at the east end."
    point(26,37,13,[page([msg(guide,"Hostess")]),
                       page([msg("I'll see you in the hall for the wrestling.","Hostess")],[flag("G1883")]),
                       page([msg("Take your time. We're keeping the paintings up.","Hostess")],[flag("G491")])],"EP572")
    judge="Court judge"
    questions=exchange(judge,"In the painting of the Wall, who is waiting to be fed?",
        "Three chicks beneath the fighting.","Three. I had to put my nose to the silk to see the smallest one.",
        "The soldiers on watch.","Quite likely. The sparrow had three smaller mouths to feed.")+exchange(
        judge,"One last question. Where did the envoy put the only flame in the harbour?",
        "On the boat. You can see its reflection.","Just so. Even tied up, that boat seems ready to leave.",
        "In the lantern on the quay.","The one on the quay is dark. Follow the gold in the water back to the boat.")
    point(30,32,19,[page([msg("I'd like to hear what you saw. Finish your entry and speak to all three painters first.",judge)]),
        page([*questions,msg("Thank you, Akodo-san. The wrestlers are ready in the great hall.",judge),
               setv("G1883"),UPDATE],[*DURING,flag("G1883",False),*READY]),
        page([msg("The hostess is waiting for you in the hall.",judge)],[flag("G1883")]),
        page([msg("I wonder who will notice the sparrow first next year.",judge)],[flag("G491")])],"EP583")
    # Preserve the player's paid escort. The engine updates the follower's
    # original condition and remaining hire count using these requirements.
    for k,e in base["event"].items():
        if e.get("moveaction")=="rt_follow":
            # Doji poet (hire 18) stands at her silk. The hall's follower
            # resumes on return without touching G293 or the charges in G294.
            if e.get("mdlid")=="EP549": continue
            n=100+int(k[1:-1])
            props[f"#{n}#"]=deepcopy(e)
    room={k:deepcopy(v) for k,v in base.items() if k!="event"}
    room.update(event=props,name=TITLE,size=[64,64,40])
    room["camwork"].update(viewport=10.65,hpb=[0,31,0],yoffs=.95)
    return room


def hall(maps):
    e=maps["M511"]["event"]
    action=e["#11#"]["page"][1]["cmdblock"]
    if "G1875" in str(action):
        if (TITLE!=maps.get("M499",{}).get("name") or "M499" not in str(e.get("#100#"))
                or "G1875" not in str(e.get("#101#"))):
            raise ValueError("Incomplete Winter Court gallery")
        return
    if "M499" in maps or "#100#" in e or "#101#" in e:
        raise ValueError("Occupied gallery or door slot")
    invited=action[1]["cmdblocks"][0]
    if (len(invited)<18 or "G492" not in str(invited[2]) or "Don't tell the judges." not in str(invited[6])
            or invited[7].get("text","").find("great hall")<0 or "W137" not in str(invited[7:])):
        raise ValueError("Check Winter Court PAINT and BRACKET split")
    maps["M499"]=make_room(maps["M511"],invited[:7])
    # Keep the exact bracket, win/loss awards, fallback, guests and save.
    # G491 plus the direction upstairs must precede the save command.
    bracket=invited[7:]
    done=bracket.index(setv("G491"))
    bracket.insert(done+1,obj(359))
    first,begin=action
    begin["cmdblocks"][0]=[
        code("::Rokugan.galleryAdmit();"),wait(950),setv("G1875"),obj(353),wait(1350),
        msg("The gallery is through the plum curtains on the north wall, east of the dais.")]
    action[:]=[either([flag("G1883")],
        [msg("The Grand Sumai is about to begin.","Hostess"),choice("Begin.",bracket)],
        [either([flag("G1875")],[msg("The plum curtains lead out to the garden.","Hostess"),UPDATE],
                [first,begin])])]
    # Normal invitation, or a prior completion of Beat 1 before this map existed.
    e["#100#"]=event(100,[70,10,65,2],
        [page([go("M499",16.,7.)],[flag(active)]) for active in ("G1875","G491")])
    # Closed sign sits in front of the collision cells. The transfer is behind them.
    e["#101#"]=event(101,[70,10,62,2],
        [page([msg("The gallery is roped off. Speak to the hostess in the great hall.")],
              [flag("G1875",False),flag("G491",False)])])
    e["#100#"]["mdl"]["r"]=[0,1.,0,1.35,1.,.88]


def upstairs(maps):
    e=maps["M512"]["event"]
    # A page with its own conditions ignores the event's default ones.
    # The witnesses have gone home by the end of the history dinner.
    if "galleryPrint" in str(e["#12#"]):
        for n in (100,101):
            actor=e[f"#{n}#"]
            reply=actor["page"][1]["reqs"]
            if reply==[flag("G493")]:
                reply.extend(deepcopy(actor["reqs0"]))
            if reply!=[flag("G493"), *actor["reqs0"]]:
                raise ValueError("Review Central Dojo witness replies")
        return
    if any(f"#{n}#" in e for n in (100,101)):
        raise ValueError("Occupied Central Dojo witness")
    duty=e["#12#"]["page"]
    honor=e["#14#"]["page"]
    after=e["#11#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
    if after[-1]!=setv("G493") or len(duty)!=2:
        raise ValueError("Review Duty theft handoff")
    after.append(obj(51))
    duty[0]["cmdblock"]+=view("duty")
    honor[0]["cmdblock"]+=view("honor")
    for pg in duty+honor: pg["trigger"]=2
    for n,x,z,mdl,text in [(100,32,23,"EP1120","There isn't so much as a splinter under that empty hook."),
                            (101,24,20,"EP621","Has anyone thought to count the others?")]:
        visible=[flag("G491"),flag("G495",False)]
        e[f"#{n}#"]=event(n,[x,10,z,2],[page([],None,0),page([msg(text)],[flag("G493"), *visible])],mdl)
        e[f"#{n}#"]["reqs0"]=visible


def retain(mid,fresh,previous):
    if not previous: return
    old=previous["event"]
    # The preceding generation passes own all other reception and dojo pages.
    for n in ((11,100,101) if mid=="M511" else (11,12,14,100,101)):
        k=f"#{n}#"
        if k not in old: continue
        if n>=100 and k in fresh: raise ValueError(f"{mid} {k} gallery collision")
        fresh[k]=deepcopy(old[k])


def apply(maps,gvars):
    for n,label in enumerate(FLAGS,1875):
        row=dict(type=1,defval=False,name="Winter Court: "+label)
        if gvars.setdefault(f"G{n}",row)!=row: raise ValueError(f"Gallery flag {n} occupied")
    hall(maps)
    upstairs(maps)
