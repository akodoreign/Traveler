"""Seated conversation, including the quiet listener at the centre."""
from valley_hands import (PROJECT,rig,motion_bytes,matrix,local_matrix,quaternion,orientation,
                         blend,hands,FINGERS,X,Y,Z,pi,sin,cos,np)

def conversation(parts,f,who):
    t=f*pi/36.
    listener=who==3
    nod=.05*cos(t*2.)+.035*sin(t)
    glance=(-.32,.31,-.16,.17)[who]+.136*sin(t)
    greet=.5-.5*cos(t)
    bind={p['name']:p for p in parts}
    out=[]
    world={}
    goals={}
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][162],b['keys'][162],0.)
        if n in ('spine','head'):
            head=n=='head'
            mat=(local_matrix(k)@parent)[:3,:3]@matrix(Z,(.397+nod if head else .399-.019*greet))@matrix(Y,glance*(1. if head else .114))
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if n.startswith('foot'):
            k['q']=quaternion(b['bind'][:3,:3]@matrix(Z,-1.932)@np.linalg.inv(parent[:3,:3]))
        if n.startswith('upper'):
            s=n[-1]
            sign=1. if s=='N' else -1.
            t0=greet if (not listener and (who==0)==(sign>0.)) else .0
            hand=np.array([25.+2.*t0,35.1+(4. if who==2 else 10.)*t0,sign*(10.1+7.*t0)])
            hands(b,bind,(local_matrix(k)@parent)[3,:3],hand,goals)
        if n in goals:k['q']=quaternion(goals[n][:3,:3]@np.linalg.inv(parent[:3,:3]))
        if n.startswith(('hand',)+FINGERS):
            s=n[-1]if n.startswith('hand')else n[-2]
            sign=1. if s=='N' else -1.
            a=np.diag([1.,1.,sign])
            rot=a@orientation([.91,-.28,-.22],[0.,-1.,.14])@a
            if n.startswith(FINGERS):rot=matrix(X,-sign*.079*int(n[-1]))@rot
            k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        out.append(k)
    return out

def build(root):
    parts=rig('native_chara/town')
    tracks=[[]for _ in parts]
    for who in range(4):
        for f in range(73):
            for a,k in zip(tracks,conversation(parts,f,who)):
                if a and a[-1]['q']@k['q']<0:k['q']=-k['q']
                a.append(k)
    (root/'inn_supper_company.mot').write_bytes(motion_bytes(parts,tracks))
if __name__=='__main__':build(PROJECT/'resource/native_environment')
