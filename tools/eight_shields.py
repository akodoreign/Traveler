"""The Empress's audience. Follow the eight existing branching arguments."""
from pearl_road import beat,original

def fracture(rows):
    """Each successful history already increments G1189 once."""
    edits=[]
    total=0
    for row in rows:
        for arm in row.get("cmdblocks",()):
            total+=fracture(arm)
        edits.append(row)
        if row.get("lvar")=="G1189" and row.get("op")=="+=":
            assert row["rvar"]==1
            edits.extend(beat("glaze",1612))
            total+=1
    rows[:]=edits
    return total

def stage(maps):
    hall=maps.get("M453")
    if not hall:return
    prior=original(hall)
    if prior!=hall:return
    block=hall["event"]["#2#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
    origin=next(i for i,c in enumerate(block) if c.get("lvar")=="G1191" and c.get("rvar") is True)
    rows=block[origin:]
    assert len(rows)==64 and rows[-1]["text0"]=="Save."
    assert rows[1]["lvar"]=="G1189" and rows[1]["rvar"]==0
    assert rows[60]["lvar"]=="G1190" and rows[60]["rvar"] is True
    evidence=(3,3,3,3,2,3,3,2)
    sites=(16,22,27,32,37,44,49,53)
    before={2:beat("court",1617),5:beat("welcome",1344),9:beat("seats",2102),
            54:beat("last",830),57:beat("dream",810),61:beat("unveiled",832),63:beat("end")}
    for ordinal,(site,count) in enumerate(zip(sites,evidence)):
        cmd=rows[site]
        assert cmd["cmd"]=="cmd_choices" and len(cmd["cmdblocks"])==2
        assert fracture([cmd])==count
        before[(12,17,23,28,33,38,45,50)[ordinal]]=beat(f"virtue{ordinal}",924)
        before[site]=beat(f"answer{ordinal}",731)
    cheek=rows[20]["cmdblocks"][0]
    assert "thin white line" in cheek[0]["text"]
    cheek[:0]=beat("scar",1651)
    duty=rows[32]["cmdblocks"][0]
    assert "plaque on the mat" in duty[0]["text"]
    duty[:0]=beat("plaque",2486)
    for branch in rows[59]["cmdblocks"]:
        i,= [j for j,c in enumerate(branch) if c.get("text","").startswith("She rises.")]
        branch[i:i]=beat("stand",1893)
    block[origin:]=[]
    for i,row in enumerate(rows):
        block.extend(before.get(i,()))
        block.append(row)
    assert original(hall)==prior
