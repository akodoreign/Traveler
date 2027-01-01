"""A continuous sand decal on the baked eastern lip of the Cove Fort quay."""
import io
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from borders.mesh import Mesh,pm,smdl
from human_fit import mesh
from payroll_props import precise

GRADE="native_environment/m222_cove_fort_town"
CENTER=np.array((21.875,2.,7.375))
SPAN=(3.25,1.25)
SIZE=(1664,640)
# Heel-to-toe direction in degrees from +X, with alternating toes turned
# away from the centerline. The last step is fainter on the dry sand.
STEPS=((21.617,6.979,52,1,.74),(21.858,7.367,18,-1,1.),
       (22.245,7.349,22,1,.96),(22.532,7.623,17,-1,1.),
       (22.947,7.543,15,1,.89),(23.252,7.764,23,-1,.54))


def grade():
    # Reuse the native triangles including both changes of slope. A plane
    # at the same height as the quay would hover up to 79 mm above the sand.
    terrain=mesh(GRADE)[0]
    tris=terrain.points[terrain.faces[0]]
    local=tris-CENTER
    keep=(np.abs(local[:,:,(0,2)])<=np.array(SPAN)*.5).all(axis=(1,2))
    return local[keep]


def ground():
    g=Mesh()
    for face in grade():
        uv=face[:,(0,2)]/SPAN+.5
        g.tris("tracks",face.copy(),[(0,1,2)],uv)
    return g


def grain(rng,n):
    w,h=SIZE
    gray=rng.integers(0,256,(h//n,w//n),dtype=np.uint8)
    return np.asarray(Image.fromarray(gray).resize(SIZE,Image.Resampling.BICUBIC),np.float32)/127.5-1.


def smooth(v):
    v=np.clip(v,0.,1.)
    return v*v*(3.-2.*v)


def tread(u,v,side,rough):
    # A leather sole with a rounded toe, narrower arch, and separate heel.
    # A chipped edge and a shallow stitch line interrupt the packed sand.
    toe=((u-.055)/.082)**2+((v+.006*side)/.057)**2
    arch=((u+.019)/.067)**2+((v+.009*side)/.037)**2
    heel=((u+.087)/.046)**4+((v-.004*side)/.044)**4
    sole=np.minimum(np.sqrt(toe),np.sqrt(arch))+.035*rough
    ip=np.maximum(smooth((1.-sole)/.087),smooth((1.-heel-.18*rough)/.29))
    rim=np.exp(-((sole-1.065)/.095)**2)
    rim=np.maximum(rim,np.exp(-((heel-1.44+.17*rough)/.47)**2))
    seam=np.exp(-((sole-.847)/.042)**2)*(.6+.4*np.cos(37.*np.arctan2(v,u-.026)))
    creases=np.maximum(0.,np.cos(169.*(u-.018*np.cos(23.*v+.2*side))))**5
    return rim*.0044-ip*(.0158+.0029*rough-.004*seam-.0037*creases)


def paint():
    rng=np.random.default_rng(22106)
    w,h=SIZE
    x,z=np.meshgrid(np.linspace(-SPAN[0]/2,SPAN[0]/2,w,dtype=np.float32),
                    np.linspace(-SPAN[1]/2,SPAN[1]/2,h,dtype=np.float32))
    fine=grain(rng,1)
    grit=grain(rng,4)
    lumps=grain(rng,17)
    rough=.61*grit+.39*fine+.87*lumps
    # Compressed groove, parallel scratches and a pair of low lips of
    # pushed sand. Break up the impact scar at its landward end.
    u=(x+1.69)*.889+(z+.691)*.458
    v=(z+.691)*.889-(x+1.69)*.458
    width=.093+.044*np.sin(1.58*u)
    line=v+.007*np.sin(4.*u)+.012*lumps
    cross=line/width
    taper=smooth((1.883-u-.067*rough)/.214)
    # Thin runnels remain under the keel where wood tore through wet sand.
    flute=.5+.5*np.sin(149.*v+7.*v*np.sin(13.*v)+.28*np.cos(9.*u)+.29*grit)
    depth=-(.008+.006*flute+.004*np.cos(3.*cross))*np.exp(-cross**2)
    depth+=.007*np.exp(-((np.abs(cross)-1.21)/.26)**2)
    for pos,size in ((-.301,.012),(-.258,.005),(.092,.004),(.233,.009),(.244,.003)):
        stripe=np.exp(-((line-pos+.011*np.sin(u*7.+pos*30.))/(.011+size))**2)
        depth-=size*stripe*smooth((1.81-u-.2*rough)/.24)
    depth+=np.exp(-((u-1.81+.023*lumps)/.048)**2-(cross*.77)**2)*.032
    depth*=taper*(1.+.19*rough)
    # The walkers left tracks beside the gouge, rather than across the water.
    for px,pz,hue,side,weight in STEPS:
        ca,sa=np.cos(np.deg2rad(hue)),np.sin(np.deg2rad(hue))
        dx=x-(px-CENTER[0])
        dz=z-(pz-CENTER[2])
        area=(abs(dx)<.178)&(abs(dz)<.178)
        depth[area]+=weight*tread((dx[area]*ca+dz[area]*sa).astype(np.float32),
                                  (dz[area]*ca-dx[area]*sa).astype(np.float32),side,rough[area])
    soft=np.exp(-((cross/2.43)**4))*taper
    dust=grain(rng,9)
    for _ in range(223):
        a,b=rng.uniform(-1.56,.91),rng.uniform(-.54,.53)
        j,i=int((b/SPAN[1]+.5)*h),int((a/SPAN[0]+.5)*w)
        if abs(depth[j,i])<.001 and abs(dust[j,i])<.70:continue
        win=(slice(j-7,j+7),slice(i-7,i+7))
        depth[win]+=rng.uniform(.001,.006)*np.exp(-((x[win]-a)**2+(z[win]-b)**2)*rng.uniform(35000,320000))
    dy,dx=np.gradient(depth,SPAN[1]/h,SPAN[0]/w)
    shadow=np.clip((-depth*29.+.16*dy-.13*dx)+.064*soft,-.61,.67)
    body=np.clip(.16*soft+np.abs(depth)*52.+np.minimum(.35,np.sqrt(dx*dx+dy*dy)*.24),0.,.97)
    chroma=np.clip(.58-.67*shadow+.083*rough+.076*fine,0.,1.)
    color=np.array([72,46,24],np.float32)+chroma[:,:,None]*np.array([181,161,119],np.float32)
    # Old white hull paint scuffed into the groove. Tapered and irregular,
    # with a narrow shadow and partial sand cover, never separate debris.
    for _ in range(39):
        a,b=rng.uniform(.13,1.70),rng.choice([-.094,.069,.114])+rng.uniform(-.026,.026)
        i=int(((-1.69+.889*a-.458*b)/SPAN[0]+.5)*w)
        j=int(((-.691+.458*a+.889*b)/SPAN[1]+.5)*h)
        if i<16 or j<16:continue
        win=(slice(j-16,j+16),slice(i-16,i+16))
        du=(u[win]-a)
        chip=(du/rng.uniform(.006,.027))**2+((v[win]-b+du*rng.uniform(-.4,.4))/rng.uniform(.002,.005))**2
        flake=np.clip(1.5-chip-.39*dust[win]+.28*fine[win],0.,1.)
        color[win]+=flake[:,:,None]*(np.array([247,241,220])-color[win])
        body[win]=np.maximum(body[win],flake*.96)
    body*=smooth((1.625-np.abs(x))/.097)*smooth((.625-np.abs(z))/.099)
    pixels=np.dstack((color,body*255.))
    pixels[body<.004]=(173,130,79,0)
    buf=io.BytesIO()
    Image.fromarray(np.rint(np.clip(pixels,0.,255.)).astype(np.uint8)).save(buf,format="PNG",compress_level=8)
    return buf.getvalue()


def assets():
    data,lo,hi=smdl(precise(ground()),["tracks"])
    yield "cove_tracks.mdl",data
    yield "cove_tracks.pm",pm("cove_tracks",lo,hi,[("tracks",.8,"cove_tracks.png")]).encode()
    yield "tex/cove_tracks.png",paint()


def build(dst):
    for name,blob in assets():
        path=dst/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(blob)


if __name__=="__main__":
    build(Path(sys.argv[1]))
