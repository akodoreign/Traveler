// Each wrestler's build is its own set of masses laid over the cleaned carrier.
#pragma once
#include "flesh.h"
namespace ring {
struct Clay {
    float f;V3 q;float hand=1;                              // q folds the far side over; hand is 1 on the +z side, -1 on the other
    void add(float d,float k){f=smin(f,d,k);}
    void groove(float d,float width,float depth){f+=depth*bell(d,width);}      // a rounded furrow; cut() leaves a harder edge
    void cut(float d,float k){f=smax(f,-d,k);}
    void mass(V3 c,V3 r,float k){V3 d=q-c;if(fabsf(d.x)>r.x+4||fabsf(d.y)>r.y+4||fabsf(d.z)>r.z+4)return;add(egg(q,c,r),k);}
    void bar(V3 a,V3 b,float r0,float r1,float k){add(limb(q,a,b,r0,r1),k);}
};
// The carrier wears modelled shorts. Hips and thighs beneath are rebuilt for every athlete.
inline float bare(float f,V3 p){if(fabsf(p.z)>10.75f)return f;float in=std::min(p.y-41.3f,67.8f-p.y);return in>0?f+in*.45f*ease(0,4,in):f;}
// Arms and trunk are separate volumes. They melt together over the shoulder and always keep daylight below the armpit.
// The neck is a plain column, much the same on everybody. Weight goes to the chin and jowls (Visage::heft), never to the throat.
inline void column(Clay& m,float r=4.15f,float top=-.75f){m.bar({-2.0f,91,0},{top,103.5f,0},r+.15f,r,1.5f);
    m.cut(limb(m.q,{5.1f,94.6f,0},{6.2f,102.5f,0},1.75f,2.4f),1.6f);}
// Full sides for a heavy build, from the armpit down and rounding out over the belt. size 0 lean .. 1 Gonta's weight.
inline void flanks(Clay& m,float size){if(size<=0)return;float s=.80f+.20f*size,z=mix(.72f,1.f,size);
    m.mass({-.6f,67.6f,6.4f*z},{7.6f*s,5.6f*s,5.1f*z},2.6f);
    m.mass({-1.0f,77.0f,5.4f*z},{6.6f*s,10.5f*s,5.5f*z},3.2f);
    m.mass({-2.2f,83.5f,5.6f*z},{5.2f*s,8.5f*s,5.0f*z},3.0f);}
template<class Fn> Grid sculpt(Carrier& c,Fn fn,int soft=1){
    Grid g;c.parting=std::make_shared<Grid>();c.torso=std::make_shared<Grid>();parallel(Grid::nz,[&](int k){for(int j=0;j<Grid::ny;j++)for(int i=0;i<Grid::nx;i++){
        V3 p=Grid::at(i,j,k),q{p.x,p.y,fabsf(p.z)};size_t a=Grid::id(i,j,k);
        float split=Carrier::armSplit(p.y),f=c.base.f[a];
        Clay trunk{std::max(bare(f,p),q.z-split),q,p.z<0?-1.f:1.f},arm{9.f,q};if(float w=Carrier::spread(p.y);p.y>=47){V3 o=p;o.z-=(p.z<0?-1:1)*std::min(w,q.z);arm.q.z=q.z-w;arm.f=arm.q.z<0?9.f:std::max(c.base(o),split-arm.q.z);}fn(trunk,arm);
        // Below the armpit the trunk keeps its full round form and the hidden inside of the arm yields to it.
        float t=trunk.f,u=arm.f;c.torso->f[a]=clampf(t,-9,9);float low=ease(88.5f,85,p.y);if(low>0)u=mix(u,smax(u,.95f-t,.6f),low);
        float v=smin(t,u,mix(.05f,2.2f,ease(86.f,91,p.y)));
        g.f[a]=clampf(v,-9,9);c.parting->f[a]=clampf(mix(t-u,t-.45f,low),-9,9);}},16);
    g.blur(soft);return g;
}
}
