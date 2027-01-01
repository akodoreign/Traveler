"""A closer look at the evidence on the sand beside the Cove Fort quay."""
from copy import deepcopy
from kudo_staging import code

PREFIX="::Rokugan.coveTracks("
NARRATION="Bootprints in the sand, and drag marks: a white ship has beached here before. (Danger 30-33)"


def cue(k):
    return code(f'{PREFIX}"{k}");')


def body(room):
    event=room["event"]["#6#"]
    page,=event["page"]
    assert page["trigger"]==1 and not page.get("reqs") and not event.get("reqs0")
    return page["cmdblock"]


def original(room,mid):
    out=deepcopy(room)
    if mid=="M222":
        group=body(out)
        group[:]=[c for c in group if not c.get("code","").startswith(PREFIX)]
    return out


def stage(maps):
    if "M222" not in maps:return
    room=maps["M222"]
    before=body(original(room,"M222"))
    line,=before
    assert line["cmd"]=="cmd_showmsg" and line["text"]==NARRATION
    after=[cue("sand"),line,cue("end")]
    block=body(room)
    if block not in (before,after):
        raise ValueError("Partial Cove Fort tracks on M222 #6")
    block[:]=after
