// Hair is grown from the finished skull: strands follow great circles over it, then leave it along free curves.
#pragma once
#include "face.h"
namespace ring {
struct Skull{
    V3 c{-.2f,109.2f,0};Mesh shell;std::unique_ptr<Bvh> tree;
    explicit Skull(const Model& m,unsigned count){shell.v.assign(m.mesh.v.begin(),m.mesh.v.begin()+count);shell.s.resize(1);for(size_t i=0;i<m.mesh.s[0].idx.size();i+=3){auto* q=&m.mesh.s[0].idx[i];if(q[0]<count&&q[1]<count&&q[2]<count)for(int k=0;k<3;k++)shell.s[0].idx.push_back(q[k]);}tree=std::make_unique<Bvh>(shell);}
    float reach(V3 d)const{d=unit(d);float h=tree->hit(c+d*24.f,d*-1.f,24.f);return 24-h;}
    V3 on(V3 d,float lift=0)const{d=unit(d);return c+d*(reach(d)+lift);}
    V3 dir(V3 p)const{return unit(p-c);}
};
inline V3 slerp(V3 a,V3 b,float t){float d=clampf(dot(a,b),-1,1),w=acosf(d);if(w<1e-3f)return unit(mix(a,b,t));float s=sinf(w);return a*(sinf((1-t)*w)/s)+b*(sinf(t*w)/s);}
// Silk 1: hair is made of broad, smooth, pointed locks instead of many thin strands. Set for the leading cast.
inline float Silk=0;
// One sculpted lock: a rounded, tapering ribbon with a crown along its middle and shallow combed grooves; `half` is half its width.
template<class Path> void swath(Model& m,Path path,V3 face,float half,int seed,float shade,int steps=22,int sides=14){
    if(Detail<1){steps=10;sides=8;}
    unsigned first=m.count();float span=std::min(.30f,.115f*half+.05f),u0=.02f+(.94f-span)*noise(seed,31),p1=6.28f*noise(seed,34),p2=6.28f*noise(seed,35),lean=.35f*(noise(seed,36)-.5f);V3 side0{};
    for(int j=0;j<=steps;j++){float t=float(j)/steps;V3 p=path(t),T=unit(path(std::min(1.f,t+.02f))-path(std::max(0.f,t-.02f)));V3 N=unit(face-T*dot(face,T)),S=unit(cross(N,T));if(j&&dot(S,side0)<0){S=S*-1;N=N*-1;}side0=S;
        float W=half*curve(t,{{0,.02f},{.05f,.34f},{.16f,.78f},{.40f,1},{.62f,.90f},{.80f,.58f},{.93f,.22f},{1,.008f}}),H=std::min(.62f*W,.10f+.26f*W);
        for(int i=0;i<=sides;i++){float a=(float(i)/sides-.5f)*tau,x=sinf(a),z=cosf(a),front=std::max(0.f,z);
            float comb=.050f*sinf(7.f*x*2.1f+p1+.8f*t)+.034f*sinf(13.f*x*2.1f+p2-.6f*t),up=z>0?z*(1+comb*3)+.20f*lean*x*z:.45f*z;V3 q=p+S*(x*W*(1+.3f*comb))+N*(up*H-.10f*W*x*x);
            float c=shade*(.70f+.30f*sqrtf(front))*(1+1.1f*comb*front);m.vertex(q,{u0+span*(x*.5f+.5f)*(z>=0?1.f:.98f),mix(.02f,.98f,t)},{Hair},{},{c,c,c});}}
    m.grid(1,first,sides,steps,true);
}
// A tapering lock along any path, with its own grooves and a slice of the hair texture.
template<class Path,class Width> void lock(Model& m,Path path,Width width,V3 face,float flat,int seed,float shade,int steps=14,int sides=7,float v0=.02f,float v1=.98f){
    if(Detail<1){steps=std::max(5,int(steps*.50f+.5f));sides=std::max(3,sides-2);}const float low=mix(.72f,.86f,Silk);
    unsigned first=m.count();float u0=.03f+.86f*noise(seed,31),span=.02f+.045f*noise(seed,33);V3 side0{};
    for(int j=0;j<=steps;j++){float t=float(j)/steps;V3 p=path(t),T=unit(path(std::min(1.f,t+.02f))-path(std::max(0.f,t-.02f)));V3 N=unit(face-T*dot(face,T));V3 S=unit(cross(N,T));if(j&&dot(S,side0)<0){S=S*-1;N=N*-1;}side0=S;float w=width(t);
        for(int i=0;i<=sides;i++){float u=float(i)/sides,a=(u-.5f)*tau;float g=1+.10f*sinf(3*a+seed);V3 q=p+S*(sinf(a)*w*g)+N*(cosf(a)*w*flat*g);float c=shade*(low+(1-low)*std::max(0.f,cosf(a)));m.vertex(q,{u0+span*u,mix(v0,v1,t)},{Hair},{},{c,c,c});}}
    m.grid(1,first,sides,steps,true);   // wound so the outside of the lock is its front: the game draws only fronts
}
// A clump: strands that part at the root and close to a shared point.
template<class Path> void clump(Model& m,Path path,V3 face,float root,float w,int strands,int& seed,float shade,float close=.12f,int steps=12,float gather=0){
    if(Silk>0&&root>=.22f){       // one leading lock, two or three beside it that part from it towards the ends, and a few loose hairs
        const int id=seed;root*=.72f+.56f*noise(id,40);V3 T=unit(path(.55f)-path(.45f)),S=unit(cross(face,T)),N=cross(T,S);const float fan=(close>.2f?.9f:.6f)*root,s=noise(id,41)<.5f?-1.f:1.f;
        auto beside=[&](float off,float rise,float cut,float half,float tone){swath(m,[&,off,rise,cut](float t){float q=t*cut;return path(q)+S*(off*mix(1.f,fan/root,ease(.2f,1,q)))+N*(rise*ease(0,.25f,q));},face,half,seed++,shade*tone);};
        if(Detail<1){beside(-s*.12f*root,.03f,1,.72f*root,.90f);beside(s*.50f*root,-.05f,.88f-.10f*noise(id,42),.52f*root,.76f+.12f*noise(id,43));return;}      // townspeople: the same look from two locks
        beside(0,.03f,1,.62f*root,1.02f);beside(s*.52f*root,-.05f,.90f-.10f*noise(id,42),.46f*root,.88f+.10f*noise(id,43));beside(-s*.56f*root,-.07f,.80f-.12f*noise(id,44),.44f*root,.84f+.10f*noise(id,45));
        for(int n=0;n<3;n++){float o=(noise(id+n,46)*2-1)*.8f*root,cut=.94f+.10f*noise(id+n,47);lock(m,[&](float t){float q=std::min(1.f,t*cut);return path(q)+S*(o*mix(1.f,.9f,q)+.06f*sinf(q*5+n))+N*(.10f+.05f*sinf(q*4+n));},[&](float t){return .020f*curve(t,{{0,.4f},{.3f,1},{1,.05f}});},face,.8f,seed++,shade*.98f,18,4);}
        return;}
    if(Detail<1){w*=powf(Detail,-.62f);strands=std::max(3,int(strands*Detail+.5f));}
    for(int n=0;n<strands;n++){float r=sqrtf((n+.5f)/strands),b=n*2.399963f,late=.10f*noise(seed,5);V3 T=unit(path(.55f)-path(.45f)),S=unit(cross(face,T)),N=cross(T,S);V3 off=S*(cosf(b)*r*root)+N*(sinf(b)*r*root*.45f);float cut=1-.22f*noise(seed,6)*r;
        auto own=[&](float t){float q=t*cut;return path(q)+off*(mix(1.f,close,ease(gather,1,q))+late*sinf(q*6+n));};
        lock(m,own,[&](float t){return w*(.75f+.5f*noise(seed,7))*curve(t,{{0,.55f},{.25f,1},{.6f,.82f},{.88f,.32f},{1,.01f}});},face,.55f,seed,shade*(.72f+.42f*noise(seed,8)),steps,5);seed++;}
}
inline Ink strand(XY uv,V3 dark,V3 light){
    float u=uv.x,t=uv.y,path=u+.0012f*cosf(t*8+u*73)+.0014f*grain(u*23,t*4);Ink k;
    float a=grain(path*1900,5*t),b=grain(path*640+7,3*t),c=grain(path*150,2.6f*t);float s=sat(.42f+.62f*(a-.5f)+.5f*(b-.5f)+.4f*(c-.5f));
    k.color=mix(dark,light,s);k.height=.012f*a+.010f*b;k.rough=.40f+.16f*(1-s);return k;
}
}
