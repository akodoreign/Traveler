// The gates of the market roads. Profiles follow the original post centres
// and the existing wooden tie beams. No terrain or gameplay data is touched.
#include "nature_paint.h"
#include <filesystem>

struct Carpenter {
    Mesh m;
    Rng rand{314};
    V3 wood{.62f,.52f,.44f}, gold{.91f,.49f,.096f}, iron{.044f,.051f,.060f};
    V3 light{1,1,1}, rope{.61f,.37f,.14f}, stone{.53f,.51f,.50f};
    Carpenter(){ m.s.resize(4);m.uvdim=2; }
    uint32_t point(V3 p,V3 n,V3 c,float u,float v){
        Vert x{};x.p=p;x.n=n;x.uv[0]=u;x.uv[1]=v;
        x.c[0]=c.x;x.c[1]=c.y;x.c[2]=c.z;
        m.v.push_back(x);return (uint32_t)m.v.size()-1;
    }
    void tri(int slot,uint32_t a,uint32_t b,uint32_t c){
        auto& u=m.v[a];auto& v=m.v[b];auto& w=m.v[c];
        if(dot(cross(v.p-u.p,w.p-u.p),u.n+v.n+w.n)<0)std::swap(b,c);
        m.s[slot].idx.insert(m.s[slot].idx.end(),{a,b,c});
    }
    void rod(int slot,V3 a,V3 b,float r0,float r1,V3 tint,int sides=18){
        V3 axis=unit(b-a);
        V3 u=unit(cross(axis,std::abs(axis.y)>.9f?V3{0,0,1}:V3{0,1,0}));
        V3 v=cross(axis,u);
        uint32_t first=(uint32_t)m.v.size();
        for(int i=0;i<=sides;i++){
            float t=i*6.283185f/sides;
            V3 n=u*std::cos(t)+v*std::sin(t);
            V3 c=tint*(.92f+.08f*std::cos(7*t));
            point(a+n*r0,n,c*.85f,0,(float)i/sides);
            point(b+n*r1,n,c,len(b-a)/1.9f,(float)i/sides);
            if(i){uint32_t k=first+2*i;tri(slot,k-2,k-1,k);tri(slot,k-1,k+1,k);}
        }
        for(int sign:{-1,1}){
            V3 ctr=sign==1?b:a;
            float rad=sign==1?r1:r0;
            uint32_t o=point(ctr,axis*float(sign),tint,.5f,.5f);
            for(int i=0;i<=sides;i++){
                float t=i*6.283185f/sides;
                uint32_t k=point(ctr+(u*std::cos(t)+v*std::sin(t))*rad,axis*float(sign),tint,.5f+.37f*std::cos(t),.5f+.37f*std::sin(t));
                if(i)tri(slot,o,k-1,k);
            }
        }
    }
    void beam(int slot,V3 a,V3 b,float w,float h,V3 tint){
        V3 d=unit(b-a),u=unit(cross(d,{0,1,0})),v=unit(cross(u,d));
        float e=std::min({w*.22f,h*.22f,.025f});
        w*=.5f;h*=.5f;
        float x[]={-w+e,w-e,w,w,w-e,-w+e,-w,-w},y[]={-h,-h,-h+e,h-e,h,h,h-e,-h+e};
        auto pt=[&](int i){return u*x[i]+v*y[i];};
        for(int i=0;i<8;i++){
            V3 p=pt(i),q=pt((i+1)%8),n=unit(cross(q-p,d));
            if(dot(p,n)<0)n=n*(-1);
            auto c=tint*(i==0?.58f:i%2?1.12f:.97f);
            auto k=point(a+p,n,c,a.x*.53f,0);
            point(a+q,n,c,a.x*.53f,len(p-q)*.8f);
            point(b+q,n,c,b.x*.53f,len(p-q)*.8f);
            point(b+p,n,c,b.x*.53f,0);
            tri(slot,k,k+1,k+2);tri(slot,k,k+2,k+3);
        }
        for(int s:{-1,1}){
            V3 centre=s<0?a:b;
            uint32_t k=point(centre,d*float(s),tint*.64f,.5f,.5f);
            for(int i=0;i<=8;i++){
                auto p=point(centre+pt(i%8),d*float(s),tint*.78f,.5f+x[i%8],.5f+y[i%8]);
                if(i)tri(slot,k,p-1,p);
            }
        }
    }
    void gate(float x,float z,float span,float top){
        V3 lacquer{.78f,.60f,.46f};
        for(int side:{-1,1}){
            float centre=x+side*span;
            auto at=[&](float y){return V3{centre-side*(y-2)*.027f,y,z};};
            auto ring=[&](int s,float a,float b,float ra,float rb,V3 tint){rod(s,at(a),at(b),ra,rb,tint,24);};
            ring(2,1.99f,2.14f,.326f,.303f,stone);
            ring(2,2.14f,2.21f,.304f,.265f,stone*1.25f);
            ring(0,2.19f,top-.01f,.222f,.177f,lacquer);
            ring(3,2.20f,2.59f,.235f,.229f,iron);
            ring(3,2.52f,2.55f,.235f,.235f,gold);
            ring(3,2.58f,2.64f,.242f,.238f,iron);
            ring(1,top-.24f,top-.18f,.218f,.233f,wood);
            ring(3,top-.18f,top-.145f,.238f,.238f,gold);
            ring(1,top-.145f,top,.24f,.29f,wood);
            for(float s:{-.30f,.30f}){
                V3 p=at(top-.76f); p.z+=s*.68f;
                rod(3,p,p+V3{0,0,s*.09f},.064f,.054f,gold,12);
            }
        }
        // The existing horizontal beam remains inside the cap. Rolled copper
        // folds over the scrolled tips, with a gold bead under each end.
        float half=span+1.04f;
        for(int i=0;i<26;i++){
            auto tip=[&](int j,float h){
                float f=(j-13)/13.f;
                return V3{x+f*half,top+h+.255f*f*f*f*f,z};
            };
            beam(1,tip(i,.52f),tip(i+1,.52f),.636f,.215f,wood);
            beam(3,tip(i,.645f),tip(i+1,.645f),.769f,.104f,iron);
            beam(3,tip(i,.408f),tip(i+1,.408f),.648f,.038f,gold*.66f);
        }
        for(float side:{-1.f,1.f}) {
            float outer=x+half*side;
            rod(3,{outer,top+.64f,z-.34f},{outer,top+.64f,z+.34f},.085f,.085f,iron,14);
            for(float edge:{-.345f,.345f})
                rod(3,{outer,top+.64f,z+edge},{outer,top+.64f,z+edge*1.08f},.058f,.049f,gold,14);
        }
        beam(0,{x-span-.42f,top-.76f,z},{x+span+.42f,top-.76f,z},.27f,.232f,lacquer);
        for(float dir:{-1.f,1.f}) {
            float xx=x+dir*(span+.415f);
            beam(3,{xx-.036f,top-.76f,z},{xx+.036f,top-.76f,z},.294f,.247f,iron);
        }
        beam(1,{x-.24f,top-.36f,z},{x+.24f,top-.36f,z},.29f,.75f,wood);
        for(int side:{-1,1}){
            float f=z+.151f*side;
            beam(3,{x-.208f,top-.36f,f},{x+.208f,top-.36f,f},.038f,.61f,gold);
            beam(3,{x-.173f,top-.36f,f+side*.023f},{x+.173f,top-.36f,f+side*.023f},.033f,.54f,iron);
            V3 centre{x,top-.345f,f+side*.045f};
            for(int i=0;i<7;i++){
                float a=i*6.283185f/7;
                V3 d{.114f*std::cos(a),.145f*std::sin(a),0};
                rod(3,centre+d*.19f,centre+d,.013f,.032f,gold,8);
            }
        }
        auto twist=[&](float t){
            return V3{x+span*t,top-.98f-.215f*(1-t*t),z-.15f};
        };
        for(int i=0;i<40;i++){
            float t=i/20.f-1;
            rod(3,twist(t),twist(t+.05f),.027f,.027f,rope*(i%2?.75f:1.f),7);
        }
        for(int i=-2;i<=2;i++){
            V3 p=twist(i*.339f);
            rod(3,p,p-V3{0,.09f,0},.014f,.014f,rope,7);
            V3 a=p-V3{.025f,.078f,0};
            for(int k=0;k<3;k++) {
                V3 b=a+V3{.083f,-.094f,.016f};
                beam(3,a,b,.016f,.066f,{.88f,.84f,.71f});
                a=b-V3{.082f,-.013f,0};
            }
        }
    }
};
int main(int argc,char** argv){
    if(argc!=2)return 2;
    for(int i=0;i<2;i++){
        Carpenter c;
        if(i)c.gate(32.5f,13.75f,1.25f,5.5f);
        else c.gate(37.25f,10.75f,2,5.5f);
        c.gate(42.25f,21.25f,1.5f,5.f);
        auto path=std::filesystem::path(argv[1])/(i?"torii_island.mdl":"torii_market.mdl");
        save(c.m,path.string(),nullptr);
    }
}
