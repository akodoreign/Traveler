"""E05 in the snow garden. Preserve the trial script and the voice data as supplied."""
from kudo_staging import code, flag, setv, wait

TAG = "frost_lantern"
OPEN = [flag("G1730"), flag("G1732", False)]
FIND = "G1715"
TIMING = {"bench":1410, "open":1510, "frost":1800, "wick":1450, "answer":1280, "shut":1390}


def beat(key):
    return [code('::Rokugan.frostBeat("'+key+'");'),wait(TIMING[key])]


def stage(point):
    pages = point.get("page") or []
    if (point.get("mdlid")!="CE000" or point.get("pos")!=[38,4,17,2] or
            len(pages)!=3 or pages[1].get("trigger")!=1 or
            pages[1].get("reqs")!=OPEN+[flag(FIND,False)] or
            pages[2].get("reqs")!=OPEN+[flag(FIND)]):
        raise ValueError("Review the paper sleeve and its gates")
    first=pages[1]
    base=first["cmdblock"]
    done=point.get("memo")==TAG
    if done:
        base=[c for c in base if c.get("cmd")!="cmd_wait" and not c.get("code","").startswith("::Rokugan.frostBeat(")]
    if (len(base)!=7 or [c.get("name") for c in base[:4]]!=["","Kitsuki Gendo","Isawa Haruki","Kitsuki Gendo"] or
            base[4]!=setv(FIND) or base[5].get("code")!='::Rokugan.trialFound( "E05");' or
            base[6].get("cmd")!="cmd_showmsg"):
        raise ValueError("Review the lantern's witnesses and court record")
    staged=[*beat("bench"),base[0],*beat("open"),*beat("frost"),base[1],
            *beat("wick"),base[2],*beat("answer"),base[3],*beat("shut"),*base[4:]]
    if done and first["cmdblock"]!=staged:
        raise ValueError("Review previous E05 timing")
    point["memo"]=TAG
    first.update(searchtext="Examine the stone lantern",cmdblock=staged)
    pages[2].update(searchtext="Stone lantern")


def apply(maps):
    rows=maps["M286"]["event"]
    if rows["#77#"].get("role")=="portal":
        # gen_trial on a fresh build inserts this clue before the hires.
        # Shipped saves instead remember all 72 followers at #4-75, the
        # west exit at #76 and this one clue at #77. Never shift a live set.
        lamp=rows["#4#"]
        exit_row=rows["#77#"]
        if (lamp.get("name")!="*custom-4" or exit_row.get("name")!="*portal-77" or
                exit_row.get("pos")!=[1,4,20,3] or
                exit_row.get("dest")!=dict(mapid="M285",pos=[42.,None,13.5,0.])):
            raise ValueError("Review the snow garden exit before moving E05")
        for i in range(5,77):
            follower=rows[f"#{i}#"]
            if (follower.get("name")!=f"*villager-{i}" or follower.get("moveaction")!="rt_follow"
                    or flag("G293",i-4) not in (follower.get("reqs0") or [])):
                raise ValueError("Review the snow garden followers")
        stage(lamp)
        for i in range(4,76):
            rows[f"#{i}#"]=dict(rows[f"#{i+1}#"],name=f"*villager-{i}")
        rows["#76#"]=dict(exit_row,name="*portal-76")
        rows["#77#"]=dict(lamp,name="*custom-77")
    else:
        stage(rows["#77#"])
