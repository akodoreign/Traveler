"""Four tenoned posts to carry the upper rails and transverse beams at the cove."""
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import box,precise


def frame():
    g=Mesh()
    for x in (-.642,.642):
        for sign in (-1.,1.):
            z=sign*.62
            # Mill a rebate around the existing rail, which stays intact.
            for low,high,centre,depth in ((-.002,.2896,z,.060),(.2896,.4074,z-.014*sign,.032),(.4074,.985,z,.060)):
                box(g,x,(low+high)*.5,centre,.14,high-low,depth,(255,255,255))
    return g


def files():return ["cove_uprights.mdl","cove_uprights.pm"]


def build(root):
    save(root,"cove_uprights",precise(frame()))
    p=root/"cove_uprights.pm"
    data=p.read_bytes()
    assert data.count(b"tex/cm_white.png")==1
    p.write_bytes(data.replace(b"tex/cm_white.png",b"tex/cvf_wood.png"))


if __name__=="__main__":build(PROJECT/"resource/native_environment")
