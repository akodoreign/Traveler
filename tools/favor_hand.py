"""Raise two fingers to the small jasper Favor, then let the hand fall."""
from valley_hands import (PROJECT,rig,motion_bytes,matrix,local_matrix,quaternion,orientation,
                         blend,hands,FINGERS,X,Y,Z,np,smooth,turn)
RIG=.01125*np.array([.965*1.045,.968,.965*1.045])
def touch(parts,f):
    amount=smooth(f,1.,40.)*(1.-smooth(f,102.,141.))
    tilt=smooth(f,7.,45.)*(1.-smooth(f,64.,96.))
    a=orientation([.16,-.95,.09],[-.09,-.08,.91])
    b=orientation([-.33,.52,.844],[-.81,-.35,-.37])
    rot=turn(a,b,amount)
    point=np.array([.182,.891,-.035])
    grip=point-np.array([.81,-7.20,-.149])@b*RIG
    dst=np.array([.109,.706,-.185])
    wrist=(dst+(grip-dst)*amount+np.array([.068,.0,-.035])*4.*amount*(1.-amount))/RIG
    bank={p['name']:p for p in parts}
    out=[]
    world={}
    goals={}
    for p in parts:
        n=p['name']
        parent=world.get(p['parent'],np.eye(4))
        k=blend(p['keys'][0],p['keys'][0],0.)
        if n=='spine':
            mat=(local_matrix(k)@parent)[:3,:3]@matrix(Z,.217)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if n=='head':
            mat=(local_matrix(k)@parent)[:3,:3]@matrix(Z,.433-.255*tilt)@matrix(Y,-.214*tilt+.174*smooth(f,72.,100.))
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if n=='upperN':
            hands(p,bank,(local_matrix(k)@parent)[3,:3],wrist,goals)
            fore=goals['foreN']
            fore[:3,:3]=fore[:3,:3]@matrix(wrist-fore[3,:3],-.672)
        if n in goals:k['q']=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if n=='handN' or n.startswith(FINGERS)and n[-2]=='N':
            palm=rot if n=='handN'else matrix(X,-(.04 if n.startswith(('index','middle'))else .141)*int(n[-1]))@rot
            k['q']=quaternion(p['bind'][:3,:3]@palm@np.linalg.inv(parent[:3,:3]))
        world[p['id']]=local_matrix(k)@parent
        out.append(k)
    return out
def build(root):
    parts=rig('native_chara/town')
    tracks=[[]for _ in parts]
    for f in range(142):
        for a,k in zip(tracks,touch(parts,f)):
            if a and a[-1]['q']@k['q']<0:k['q']=-k['q']
            a.append(k)
    (root/'mitsue_road_touch.mot').write_bytes(motion_bytes(parts,tracks))
if __name__=='__main__':build(PROJECT/'resource/native_environment')
