"""A private, cutaway stretch of Hoshi-no-Ichi for the interrupted inn rest."""
from pathlib import Path
import json
import sys
import uuid

from borders.mesh import Mesh, smdl, pm

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"


def write(path, data):
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)


def floor():
    """Only needed when authoring a new collision layout, just as with other .bw files."""
    import playbot
    target = Path("tmp") / ("rooftops_" + uuid.uuid4().hex + ".bw")
    call = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    _, late = playbot._launch("window_floor", "M120", 20, 11,
                              ["wait 1250", call, "wait 700"], vars_="G101", lead="P100",
                              hidden=True, quiet=True, extra=["windowfloor " + target.as_posix()], secs=80)
    log = (ROOT/"_art/preview/bot/window_floor/log.txt").read_text(errors="replace")
    if late or "[WINDOW] built 120x40" not in log:
        raise RuntimeError("Review the rooftop collision build")
    temp = Path(playbot.TOOL) / target
    write(PROJECT/"data/mapdata/M106.bw", temp.read_bytes())
    temp.unlink()


TEXTURES = {
    "wood": "mini_m_tail_wood.png", "tiles": "bdr_roof_crab.png",
    "tatami": "hiruma2_tatami.png", "wall": "mini_paper.png",
    "stone": "mini_stone.png", "quilt": "mini_cloth_crab.png",
    "white": "mini_cloth_white.png", "red": "mini_cloth_red.png",
    "lamp": "andon_paper.png",
}
CEDAR, INK, GREY = (154,104,75), (62,55,59), (174,188,199)


def save(root, name, mesh):
    materials = list(mesh.parts)
    mdl, lo, hi = smdl(mesh, materials)
    rows = [(m, .85, TEXTURES[m]) for m in materials]
    for _, _, file in rows:
        if not (root/"tex"/file).exists():
            raise FileNotFoundError(file)
    write(root/(name+".mdl"), mdl)
    write(root/(name+".pm"), pm(name, lo, hi, rows).encode())


def shop(g, x, end, z, y, roof=True, ridge=False):
    """Timber frame and plaster. The eaves fall away from the playable ridge."""
    high=y
    y-=.75 if ridge else (1.30 if roof else 0.)
    g.box("wall", x, end, .91, y-.12, z-3, z+3, col=(132,125,128))
    g.box("stone", x-.11, end+.11, .84, 1.37, z-3.11, z+3.11, col=GREY)
    n = round((end-x)/1.68)
    for i in range(n+1):
        p=x+i*(end-x)/n
        g.box("wood", p-.074, p+.074, 1.29, y, z-3.12, z-2.96, col=CEDAR)
        if i==n:
            break
        if i%2:
            g.box("wood", p+.09,p+1.39,1.06,y-.41,z-3.10,z-3.07,col=INK)
        else:
            g.box("lamp", p+.14,p+1.38,1.91,y-.44,z-3.08,z-3.06,col=(255,187,99))
            for j in range(6):
                c=p+.14+j*.248
                g.box("wood", c-.022,c+.022,1.88,y-.42,z-3.10,z-3.07,col=CEDAR)
            g.box("wood",p+.1,p+1.42,2.47,2.52,z-3.10,z-3.08,col=CEDAR)
    for h in [1.34,y-.22]:
        g.box("wood",x-.2,end+.2,h-.075,h+.075,z-3.16,z-2.94,col=CEDAR)
    if not roof:
        return
    y=high
    flat=1.04 if ridge else .07
    g.box("tiles",x-.12,end+.12,y-.19,y+.03,z-flat,z+flat,col=(182,192,209))
    for side in (1,-1):
        e=z+side*3.50
        peak=z+side*flat
        low=y-(.75 if ridge else 1.3)
        g.box("wood",x-.24,end+.24,low-.16,low,e-.07,e+.07,col=INK)
        for p in (x,end):
            face=[(p,low,e),(p,y,peak),(p,low,peak)]
            for tri in ((0,1,2),(0,2,1)):
                g.tris("wall",face,[tri],[(0.,0.),(1.,1.),(1.,0.)],(113,123,130))
            if side==1: g.box("wood",p-.015,p+.015,low-.06,y-.025,z-flat,z+flat,col=INK)

        pts=[(x-.24,y+.03,peak),(end+.24,y+.03,peak),(end+.24,low,e),(x-.24,low,e)]
        uv=[(0.,0.),((end-x)/2,0.),((end-x)/2,1.65),(0.,1.65)]
        g.quad("tiles",pts[::-side],uv[::-side],col=(156,167,191))
        count=round((end-x)*3.1)
        for j in range(count+1):
            q=x+j*(end-x)/count
            g.tube("tiles",(q,y+.052,peak),(q,low+.022,e),.055,6,col=GREY)


def room(g):
    shop(g,45.62,55.,8.,4.,False)
    g.box("wood",45.47,55.18,3.80,4.,5.02,10.63,col=CEDAR)
    for i in range(5):
        for j in range(4):
            x,z=45.78+i*1.815,5.49+j*1.215
            g.box("tatami",x+.017,x+1.802,4.,4.025,z,z+1.197,1.7,col=(151,142,116))
            g.box("quilt",x,x+.034,4.,4.031,z,z+1.197)
    # Sliding paper screen with transom and a gap in the west wall.
    g.box("wall",45.62,55.02,4.02,6.63,10.12,10.33,col=(155,132,106))
    for i in range(31):
        x=45.75+.304*i
        w=.06 if not i%5 else .015
        g.box("wood",x-w,x+w,4.,6.62,10.-w,10.13,col=CEDAR)
    for i in range(9):
        y=4.07+.31*i
        g.box("wood",45.63,55.,y,y+.034,10.01,10.12,col=CEDAR)
    for x in (45.64,54.77):
        for lo,hi in ((5.65,7.09),(8.91,10.34)):
            g.box("wall",x-.09,x+.09,4.,6.12,lo,hi,col=(231,200,147))
            for z in (lo,hi):
                g.box("wood",x-.14,x+.14,4.,6.15,z-.07,z+.07,col=CEDAR)
        g.box("wood",x-.16,x+.16,4.,4.66,7.,9.,col=INK)
        g.box("wood",x-.19,x+.19,4.62,4.74,6.91,9.09,col=CEDAR)
    # A futon, folded quilt and bolster by an unlatched travel pack.
    g.box("white",51.02,53.67,4.024,4.15,7.23,8.69)
    g.box("quilt",51.98,53.69,4.14,4.23,7.21,8.71)
    g.box("white",51.98,52.18,4.23,4.26,7.21,8.71)
    g.tube("white",(51.34,4.24,7.47),(51.34,4.24,8.39),.146)
    for lo,hi in ((47.52,47.59),(48.30,48.37)):
        g.box("wood",lo,hi,4.,4.44,8.67,9.12,col=INK)
    g.box("quilt",47.54,48.35,4.05,4.42,8.7,9.09)
    g.box("wood",47.5,48.4,4.09,4.18,8.68,9.12,col=CEDAR)
    for x in (47.69,48.18):
        g.box("wood",x,x+.055,4.05,4.37,8.66,8.69,col=CEDAR)


def laundry(root):
    for letter, fabric in enumerate(["white","quilt","red"]):
        g=Mesh()
        g.box(fabric,-.037,.037,-.88,0.,-.389,.389,.78)
        for z in (-.394,.367):
            g.box("white",-.04,.04,-.91,0.,z,z+.028)
        save(root, "window_cloth_"+str(letter),g)


def town():
    g=Mesh()
    g.box("stone",0.,60.,.02,1.,0.,20.,3.8,col=GREY)
    for i in range(6):
        shop(g,i*10+.6,i*10+9.7,15.6,5.17+(i%3)*.61)
    room(g)
    for x,end in ((33.42,44.82),(21.62,32.35)):
        shop(g,x,end,8.,4.,ridge=True)
    # Bamboo and copper straps down to the wash yard.
    g.tube("wood",(21.28,1.,7.96),(21.28,4.21,7.96),.114,10,col=(129,148,94))
    g.tube("wood",(21.28,4.2,7.96),(21.95,4.2,7.96),.114,10,col=(129,148,94))
    for y in (1.31,2.48,3.73):
        g.tube("wood",(21.28,y,7.96),(21.28,y+.073,7.96),.137,col=CEDAR)
    for z in (6.04,10.01):
        g.tube("wood",(15.5,1.,z),(15.5,2.98,z),.069,col=CEDAR)
    g.tube("wood",(15.5,2.60,6.04),(15.5,2.60,10.01),.018,col=INK)
    return g


def write_props(project):
    root = project / "resource/native_environment"
    save(root,"hoshi_window",town())
    laundry(root)
    row=dict(terrain="hoshi_window",hideStockScenery=True,placements=[
        ["hoshi_andon",53.91,4.03,9.52,.84,0.],["hoshi_andon",46.43,4.03,9.51,.65,0.],
        ["coast_pine",7.64,1.,11.14,1.,.61],["coast_pine",12.06,1.,4.64,.84,1.],
        ["cakon_staved_barrel",17.95,1.,9.98,.88,.55],["cakon_staved_barrel",18.84,1.,10.61,.92,.02],
        ["hoshi_andon",12.47,1.,10.09,.92,.12],["hoshi_andon",6.24,1.,9.82,.92,.12]],
        poolLights=[[53.91,4.71,9.52,4.,70.,0xffb087ff],[46.43,4.65,9.51,3.6,60.,0xffb087ff],
                    [12.47,1.63,10.09,3.,57.,0xffbb81ff],[6.24,1.63,9.82,3.,57.,0xffbb81ff]])
    write(root/"rows/M106.json",(json.dumps(row, indent=2)+"\n").encode())


if __name__ == "__main__":
    if sys.argv[1:] == ["--floor"]:
        floor()
    else:
        write_props(PROJECT)
