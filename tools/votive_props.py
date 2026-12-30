"""Shogen's temporary barefoot outfit and the Phoenix temple's bronze bells."""
import hashlib
import struct
from math import pi,sin,cos
import numpy as np
import human_fit as h
from borders.mesh import Mesh
from court_frames import PROJECT,save
from fallen_maps_props import line
from payroll_props import precise,plane
from ram_art import ring

SEWN={
    "L_shugenja":("e34f60f21f298e1676b509958e6bf8254932539b464edfc95ec2f59bd4533927","16b66dffc59130e398649657ca4754ca275c150aae0e671c05fdf48b2ce78502"),
    "L_ward":("60246038fc037f9cce403c961665a8cf2a601a294747f458c7158ad46d11f9fb","dce5f2833a98e4a0dea40a336f605ae965265caac6a540b0dffa87588e58e8c2")
}
BODY="3e0eede1c4d0dd8a63b05aa43dc190107cd5c9f5fd4c2508ccc597146dc82bd5"

def components(total,faces):
    # The sandals are separate UV islands. Welding would merge them into
    # the hem at its lower seam.
    parent=list(range(total))
    def root(v):
        while parent[v]!=v:
            parent[v]=parent[parent[v]]
            v=parent[v]
        return v
    for a,b in zip(faces.ravel(),faces[:,[1,2,0]].ravel()):
        parent[root(a)]=root(b)
    return np.array([root(i)for i in range(total)])

def face(mesh,tri,j):
    assert tri.shape[1]==3 and 0<=tri.min()<=tri.max()<len(mesh.points)<65536
    raw=tri.astype(">u2").tobytes()
    # PolygonMesh.sk loadPolygonFace consumes a reserved integer after
    # idx.loadData even for a single face outside the wardrobe container.
    block=struct.pack(">4BII",4,0,0,3,len(raw),tri.size)+raw+struct.pack(">I",0)
    proof=bytes((len(mesh.faces),))+bytes((2,))*j+bytes((1,))+block+bytes((2,))*(len(mesh.faces)-1-j)
    check=mesh.under(proof)
    assert np.array_equal(check.faces[j],tri)
    assert all(np.array_equal(check.faces[i],mesh.faces[i])for i in range(len(mesh.faces))if i!=j)
    return block

def bare(name,read=h.read):
    def get(name,digest):
        data=read("resource/"+name)
        assert hashlib.sha256(data).hexdigest()==digest,name
        return data
    # A140 uses a sewn Lion garment in the current wardrobe. Its first
    # two materials carry the cloth. Shoes live on the third surface.
    digest,lower=SEWN[name]
    outfit=h.Mesh(get("native_tailoring/"+name+".mdl",digest))
    core=h.Mesh(get("native_human/shared_male.mdl",BODY))
    under=core.under(get("native_human/under/"+name+"~shared_male.tri",lower))
    parts=components(len(outfit.points),outfit.faces[2])
    islands=parts[outfit.faces[2][:,0]]
    roof=np.full(len(outfit.points),-np.inf)
    np.maximum.at(roof,parts,outfit.points[:,1])
    cut=roof[islands]<9.75
    keep=outfit.faces[2][~cut]
    assert outfit.points[keep][:,:,1].min()>8.4
    assert cut.sum()==9560
    live={tuple(t)for t in under.faces[0]}
    complete=np.array([f for f in core.faces[0] if tuple(f)in live or core.points[f,1].min()<14.75])
    assert {tuple(t)for t in complete}.issuperset(live)
    return face(outfit,keep,2),face(core,complete,0)

def bell():
    g=Mesh()
    bronze=(143,106,53)
    umber=(75,53,39)
    verdigris=(66,121,105)
    rows=[(-.254,.119),(-.248,.119),(-.235,.115),(-.192,.099),(-.113,.086),(-.092,.076),(-.081,.057),(-.073,.025)]
    for j,((a,ra),(b,rb))in enumerate(zip(rows,rows[1:])):
        for i in range(24):
            def point(k,y,r):
                v=pi*k/12
                return (r*cos(v),y,r*sin(v))
            tone=(verdigris if j==1 else umber if i%6==0 else bronze)
            plane(g,[point(i,a,ra),point(i,b,rb),point(i+1,b,rb),point(i+1,a,ra)],tone)
    for y,r in ((-.244,.118),(-.21,.108),(-.121,.09),(-.103,.082)):
        ring(g,(0.,y,0.),1,r,.004,(201,145,68),24)
    ring(g,(.0,-.053,.0),2,.032,.008,(178,110,34),14)
    line(g,(.0,-.056,.0),(.0,.066,.0),.012,(137,31,34))
    line(g,(.0,-.091,.0),(.0,-.271,.0),.009,umber)
    line(g,(.0,-.256,.0),(.0,-.28,.0),.021,bronze)
    return g

def build(root,read=h.read):
    for name in SEWN:
        for item,raw in zip(("hem","soles"),bare(name,read)):
            (root/("court_jade_"+name+"_"+item+".tri")).write_bytes(raw)
    save(root,"court_jade_bell",precise(bell()))

if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
