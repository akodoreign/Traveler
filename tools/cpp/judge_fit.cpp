// Bind-space fitting and facial poses for tools/judge_portraits.py.
// Work on temporary models only. Distances are in local rig units.
#include "craft.h"
#include <map>

namespace {
struct Fit {
    float eye, iris, lip, corner, scale, strength;
    float forward, height, centre;
};
const std::map<std::string,Fit> cast = {
    {"yakamo",   {107.3f,2.05f,103.34f,1.75f,1.f,.79f,  .33f,-2.08f, .05f}},
    {"takakana", {105.1f,1.90f,101.88f,1.61f,1.f,.9f,  .2f, .25f, .15f}},
    {"kurako",   {109.2f,2.50f,105.09f,1.02f,.78f,1.f,  .55f,-1.67f,-.28f}},
    {"sanae",    {106.1f,2.05f,102.75f,.88f,.97f,.31f, .4f, .15f,-.54f}},
    {"yasurugi", {106.0f,1.90f,102.32f,1.17f,.96f,.35f, .5f, .6f, .05f}}
};
float smooth(float t) {
    t=clampf(t,0,1);
    return t*t*(3-2*t);
}
float falloff(float x,float y) { return expf(-x*x-y*y); }

void pose(Mesh& mesh,const Fit& f,float emotion) {
    float k=emotion*f.strength, u=f.iris*.5f;
    float pitch=k*(emotion>0?.073f:.106f);
    float c=cosf(pitch),s=sinf(pitch);
    auto nod=[&](V3 p){return V3{c*p.x-s*p.y,s*p.x+c*p.y,p.z};};
    for(auto& v:mesh.v) {
        V3 p=v.p;
        float z=fabsf(p.z), mask=smooth((p.x-3)/3);
        float dy=(p.y-f.eye)/u;
        float brow=falloff((z-f.iris)/(1.35f*u),dy/1.9f);
        float lip=falloff((z-f.corner)/(.68f*f.corner),(p.y-f.lip)/u);
        p.y+=mask*u*k*(brow*(.45f+.29f*clampf(dy,-1,1))+.50f*lip);
        p.z+=mask*k*.26f*lip*(p.z<0?-1:1);
        p.x+=mask*k*.18f*lip;
        // Scale and nod around the neck socket, preserving insertion depth.
        float blend=smooth((p.y-97.5f)/(f.height<-2.f ? 5.1f:3.6f));
        v.p=mix(p,nod((p-V3{0,98,0})*f.scale)+V3{f.forward,98+f.height,f.centre},blend);
        v.n=nod(v.n);
    }
}
// Give the new bridge the same skin material and normals on both sides
// of the socket. Only the portrait copy gains a second surface.
void shade(Vert& v, bool broad) {
    float t=smooth((v.p.y-93.7f)/5.5f)*smooth((6.f-fabsf(v.p.z))/2.f);
    auto radial=unit(V3{v.p.x-.43f,0,v.p.z});
    v.n=unit(mix(v.n,radial,t));
    for(auto& c:v.c)c=mix(c,.44f,t);
    if(broad){
        float y=v.p.y,z=fabsf(v.p.z),side=v.p.z<0?-1.f:1.f;
        float q=(z-1.05f-.29f*(y-94.f))/.58f;
        float relief=falloff(q,(y-96.6f)/4.1f);
        float throat=falloff(z/.91f,(y-97.1f)/1.07f);
        v.n=unit(v.n+V3{0,.11f*throat,side*(.39f*q*relief+.17f*throat)});
        for(auto& c:v.c)c*=1+.09f*relief-.18f*falloff(q+1.16f,(y-96.6f)/3.6f)
                            -.19f*falloff(z/1.12f,(y-92.9f)/1.33f);
    }
}
void throat(Mesh& m,bool broad) {
    if(m.s.size()!=1||m.bones.size()<2||m.bones[1]!="neck")
        throw std::runtime_error("expected a rebuilt neck");
    auto old=std::move(m.s[0].idx);
    m.s.resize(2);
    vector<bool> join(m.v.size());
    for(size_t i=0;i<old.size();i+=3) {
        bool onNeck=false;
        for(int j=0;j<3;j++) for(auto [joint,w]:m.v[old[i+j]].w)
            if(joint==1 && w>0)onNeck=true;
        for(int j=0;j<3;j++){
            auto id=old[i+j];
            if(onNeck)join[id]=true;
            m.s[onNeck?1:0].idx.push_back(id);
        }
    }
    for(size_t i=0;i<join.size();i++)if(join[i]){
        auto& v=m.v[i];
        float y=v.p.y;
        auto n=v.n;
        shade(v,broad);
        float under=broad?smooth((y-98.4f)/2.5f):0;
        v.n=unit(mix(v.n,n,under*.48f));
        for(auto& c:v.c)c*=1-.51f*under;
    }
}
}
int main(int argc,char** argv) {
    if(argc!=6 || !cast.count(argv[1])) return 1;
    auto& f=cast.at(argv[1]);
    bool broad=std::string(argv[1])=="yakamo";
    Mesh m=load(argv[4]);
    std::string role=argv[2];
    if(role=="face") {pose(m,f,float(std::stoi(argv[3])));throat(m,broad);}
    else if(role=="body") for(auto& v:m.v)shade(v,broad);
    else return 1;
    save(m,argv[5],nullptr);
    auto check=load(argv[5]);
    return check.v.size()==m.v.size() && check.s.size()==m.s.size() ? 0 : 1;
}
