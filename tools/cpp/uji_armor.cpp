// Daidoji Uji. Build the helmet, face guard and neck
// from bind-space measurements, using the existing Traveler motion skeleton.
// +X faces the viewer. +Z is the F side. Lengths are local character units.
#include "uji_surface.h"
#include "character.h"
#include <filesystem>
namespace fs = std::filesystem;
using Path = vector<V3>;
using Profile = vector<std::array<float,5>>;
const char* ink="14233e";
const char* indigo="263e67";
const char* blue="355783";
const char* pale="87b6df";
const char* ice="d3e3ee";
const char* brass="e2ac61";

struct Smith {
    Craft c;
    vector<Band> atlas=bandsOf(craneBands);
    vector<std::string> bones;
    void joint(std::string b) {
        auto i=std::find(bones.begin(),bones.end(),b);
        if(i==bones.end()){c.bone=int(bones.size());bones.push_back(b);}
        else c.bone=int(i-bones.begin());
    }
    void surface(const char* hue,const char* kind="lacquer"){
        c.tint=hexColor(hue);c.strip=band(atlas,kind);c.wide=SHEET;c.density=72;
    }
    void line(Path p,float r,const char* tone,bool loop=false,const char* mat="lacquer"){
        surface(tone,mat);c.cord(p,r,6,loop);
    }
    void stud(V3 p,float r,const char* tone=brass){
        surface(tone);c.ball(p,r,r,r,8,4);
    }
    // A sequence of elliptical sections along a limb. Each row contains
    // height, forward offset, lateral offset, depth radius and width radius.
    void shell(const Profile& rows,const char* tone,int n=24,const char* mat="lacquer",float fold=0){
        vector<Ring> rings;
        for(auto s:rows) {
            Ring b;b.u=c.U(s[0]);
            for(int k=0;k<n;k++){
                float a=k*TAU/n;
                float ripple=1+fold*cosf(a*8+.09f*s[0]);
                b.p.push_back({s[1]+s[3]*cosf(a)*ripple,s[0],s[2]+s[4]*sinf(a)*ripple});
            }
            rings.push_back(b);
        }
        surface(tone,mat);c.loft(rings,true,true,0,51);
    }
    void hoop(float y,float x,float z,float rx,float rz,float r,const char* tone){
        Path p;for(int k=0;k<32;k++)p.push_back({x+rx*cosf(k*TAU/32),y,z+rz*sinf(k*TAU/32)});
        line(p,r,tone,true);
    }
    // A closed cross section swept along a curve. Seams are wrapped, with
    // the inside and outside returned to each other at the hem.
    void sweep(int n,const std::function<Path(float)>& section,const char* tone,bool loop=true){
        vector<Ring> rows;
        for(int i=0;i<=n;i++){
            Ring r;r.u=c.U(i*1.25f);r.p=section(float(i)/n);rows.push_back(r);
        }
        surface(tone);c.loft(rows,!loop,!loop,0,46);
    }
    void output(fs::path path){
        Mesh m=c.finish(bones);
        character::verify(m);auto tang=tangents(m);
        save(m,path.string(),&tang);
        printf("%s  %zu vertices  %zu faces\n",path.filename().string().c_str(),m.v.size(),m.s[0].idx.size()/3);
    }
};
// Kabuto and cheek guard, anchored on the same head joint as the face.
static void kabuto(Smith& h){
    h.joint("head");
    auto dome=[](float a,float t,float d){
        float r=powf(std::max(.0001f,1-t*t),.39f);
        return V3{.35f+cosf(a)*(9.42f+d)*r,111.30f+8.12f*t+.59f*cosf(a),sinf(a)*(9.06f+d)*r};
    };
    h.sweep(48,[&](float q){
        Path section;float a=q*TAU;
        section.push_back(dome(a,0,-.42f));
        for(int j=0;j<=16;j++)section.push_back(dome(a,j/16.f,.06f));
        section.push_back(dome(a,1,-.42f));
        return section;
    },indigo);
    for(int k=0;k<14;k++){
        float a=k*TAU/14;Path path;
        for(int j=0;j<14;j++)path.push_back(dome(a,.98f*j/13,.12f));
        h.line(path,.11f,k%2?pale:"6883a4");
        h.stud(dome(a,.12f,.13f),.18f);
    }
    h.stud({.35f,119.95f,0},.8f);
    for(int j=0;j<4;j++){
        auto p=[&](float t,float v,float r){
            float a=1.13f+(TAU-2.26f)*t;
            return V3{.35f+(9.14f+.43f*j+r)*cosf(a),111.8f-2.33f*(j+v)+.70f*cosf(a),
                (9.16f+.51f*j+r)*sinf(a)};
        };
        h.sweep(36,[&](float t){return Path{p(t,0,-.68f),p(t,0,.25f),p(t,1,.92f),p(t,1.13f,.58f),p(t,1.13f,-.35f)};},j%2?ink:indigo,false);
        Path edge;for(int k=0;k<=36;k++)edge.push_back(p(k/36.f,1,.9f));
        h.line(edge,.15f,j==3?ice:pale);
        for(int k=0;k<=12;k++)h.stud(p(k/12.f,.42f,.63f),.16f,pale);
    }
    auto peak=[](float u,float r,float y){
        float a=(u-.5f)*2.65f;
        return V3{.35f+(9.46f+r)*cosf(a),111.52f+y+.54f*cosf(a*3),sinf(a)*(9.28f+.48f*r)};
    };
    h.sweep(32,[&](float u){return Path{peak(u,-1,.53f),peak(u,.4f,.7f),peak(u,2.1f,-.48f),peak(u,2.1f,-.92f),peak(u,-1,-.48f)};},blue,false);
    Path rim;for(int k=0;k<=32;k++)rim.push_back(peak(k/32.f,2.1f,-.57f));h.line(rim,.18f,ice);
    // Swept feather crest and folded fukigaeshi on the brow.
    for(float f:{-1.f,1.f}){
        h.c.move=frame({10.05f,112,0},{-.32f,1,0},{0,0,f});
        h.surface(pale);
        h.c.plate({{0,0},{1.1f,2.9f},{3.35f,5.52f},{6.9f,8.7f},{5.78f,5.92f},{4,3.4f},{6.40f,4.85f},{5.55f,2.82f},{2.47f,.45f}},.51f,.08f);
        h.line({{.9f,1,.31f*f},{2.4f,3,.31f*f},{5.83f,7.25f,.31f*f}},.12f,ice);
        h.c.move=frame({4.33f,110.9f,9.03f*f},{.22f,1,.46f*f},{-.08f,0,f});
        h.surface(blue);h.c.plate({{-1,-2.6f},{2,-2.42f},{1.5f,1.21f},{-1,1.5f}},.48f);
        h.c.move=Move();h.stud({4.6f,110.54f,9.58f*f},.45f);
    }
    h.stud({10.58f,113.06f,0},1.15f,brass);
}
static void halfmask(Smith& h){
    h.joint("head");
    auto mask=[](float t,float l,float off){
        float a=(t-.5f)*2.7f, x=cosf(a),z=sinf(a),ridge=expf(-a*a*14);
        float y=106.08f+.65f*ridge-l*(3.25f+2.61f*x*x);
        float depth=8.88f-l*.24f+ridge*(1.4f-.68f*l)+off;
        return V3{.62f+x*depth,y,z*(7.64f+off-.54f*l)};
    };
    h.sweep(40,[&](float t){
        Path path;
        for(int j=0;j<=7;j++)path.push_back(mask(t,j/7.f,.28f));
        for(int j=7;j>=0;j--)path.push_back(mask(t,j/7.f,-.28f));
        return path;
    },indigo,false);
    for(float row:{0.f,.57f,1.f}){
        Path edge;for(int i=0;i<=36;i++)edge.push_back(mask(i/36.f,row,.29f));
        h.line(edge,row==0?.15f:.12f,row==.57f?ink:pale);
    }
    for(int s:{-1,1}){
        h.stud(mask(.5f+s*.39f,.32f,.32f),.39f);
        for(int i=1;i<5;i++) {
            float t=.5f+s*(.027f*i);
            h.line({mask(t,.46f,.32f),mask(t,.73f,.33f)},.13f,ink);
        }
        h.line({mask(.5f+s*.49f,.4f,0),{0,106,8.72f*s},{-4,109,8.6f*s}},.24f,ink);
    }
}
int main(int argc,char** argv) try{
    if(argc!=2)return 1;
    fs::path human=argv[1];
    paintSheets(craneBands,(human/"side_uji_iron").string(),paintUji);
    Mesh body=load((human/"shared_male.mdl").string());
    character::Frame fit;
    character::rebuildNeck(body,fit);character::verify(body);
    save(body,(human/"side_uji_guard_body.mdl").string(),nullptr);
    Smith helm,mask;
    kabuto(helm);helm.output(human/"side_uji_kabuto.mdl");
    halfmask(mask);mask.output(human/"side_uji_mempo.mdl");
    return 0;
}catch(const std::exception& e){fprintf(stderr,"%s\n",e.what());return 1;}
