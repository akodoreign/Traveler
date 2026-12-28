// Woven, lacquered and hammered surfaces. Atlas cells hold locally authored
// 4K material detail with independent direction and measured colour from
// photographic samples. Each component receives its own trim and fold UVs.
#pragma once
#include "studio.h"
namespace studio {
enum Finish { Indigo,Navy,Crimson,Silk,Iron,Gold,Strap,Hide,Sole,Edge,Lining,Skin,CountF };
constexpr V3 diffuse[CountF]={{44,52,73},{36,38,54},{171,34,32},{232,216,191},
        {48,54,67},{188,145,89},{143,27,25},{71,51,39},{50,40,35},
        {114,89,66},{27,27,34},{208,147,112}};
inline XY clothUV(Finish type,float u,float v){
    return {(.019f+type%4+.962f*sat(u))*.25f,(.019f+type/4+.962f*sat(v))/3.f};
}
struct Textiles {
    static void texture(Maps& atlas) {
        int n=atlas.color.w;
        parallel(n,[&](int y){
            float v=(y+.5f)/n*3;
            for(int x=0;x<n;x++){
                float u=(x+.5f)/n*4;
                Finish kind=Finish(int(v)*4+int(u));
                V3 base=diffuse[kind];
                float a=noise(x,y)-.5f,b=grain(x*.23f,y*.19f)-.5f;
                float dx=0,dy=0,metal=0,rough=.73f;
                float patch=grain(x*.016f,y*.022f)-.5f;
                if(kind==Iron||kind==Gold||kind==Edge) {
                    float ox=grain(.22f*x,.24f*y),oy=grain(.42f*x+35,.41f*y+17);
                    float pits=ease(.698f,.831f,.54f*ox+.29f*oy+.17f*(patch+.5f))*
                               (.53f+.47f*ease(-.41f,.14f,a));
                    float scratch=bell(remainderf((x*.42f+y*.18f+ox*3+7*patch),26.f),.62f)
                                  *ease(.24f,.47f,b);
                    float surface=b*.24f+a*.28f+patch*.19f+.047f*sinf(x*.63f);
                    base=base*(1+surface);
                    base=mix(base,kind==Iron?V3{154,98,59}:V3{80,58,40},pits);
                    base=mix(base,{198,157,108},scratch*.77f);
                    rough=.31f+.17f*ox+.15f*pits;
                    metal=(kind==Iron?.44f:.68f)-.27f*pits;
                    dx=.12f*a+.14f*pits;dy=.12f*b-.17f*pits;
                }else if(kind==Hide||kind==Sole||kind==Skin) {
                    float pores=grain(x*.49f+5,y*.39f)-.5f;
                    float texture=.09f*a+.23f*b+.16f*patch+.15f*pores;
                    if(kind==Skin) texture*=.12f;
                    base=base*(1+texture);
                    dx=texture*.49f;dy=pores*(kind==Skin?.024f:.23f);
                    rough=kind==Hide?.48f:.63f;
                }else {
                    float warp=tau*(x/4.39f+.1f*b+.19f*sinf(y*.45f));
                    float weft=tau*(y/4.72f+.12f*b+.17f*sinf(x*.31f));
                    float weave=sinf(warp)*sinf(weft);
                    float chevron=sinf(x*.168f+fabsf(remainderf(y*.147f,tau)));
                    float l=.12f*weave+.116f*a+.19f*b+.15f*patch+.042f*chevron;
                    if(kind==Silk)l*=.33f;
                    if(kind==Strap) l+=.109f*sinf(.59f*x+.36f*y);
                    base=base*(1+l);
                    dx=.12f*cosf(warp)*sinf(weft)+.067f*a;
                    dy=.12f*cosf(weft)*sinf(warp)+.071f*b;
                    rough=.69f+.13f*b;
                }
                // Measured source colours are lit. Compensate for the
                // loss under the game's linear diffuse and metal response.
                constexpr float reflectance[CountF]={1.32f,1.56f,1.09f,1.00f,1.29f,
                    1.11f,1.24f,1.19f,1.13f,1.15f,1.15f,1.00f};
                atlas.pixel(x,y,base*reflectance[kind],rough,dx,dy,metal);
            }
        });
    }
};

struct Tailor {
    Model& m;
    const Hull& shape;
    const vector<Source>& cameras;
    // Geometry follows the measured volume, and per-vertex dye modulation
    // samples registered source views only when the material agrees. An
    // exposed strap or a glove never becomes a painted patch on a skirt.
    V3 dye(V3 p,Finish type,float angle)const{
        V3 mean=diffuse[type],acc{};
        float mass=0;
        if(type==Gold||type==Edge||type==Skin||type==Silk)return {1,1,1};
        V3 normal{sinf(angle),0,cosf(angle)};
        for(auto& src:cameras){
            float slope=dot(normal,src.eye);
            if(slope<.65f)continue;
            auto st=src.shoot(p);
            if(st.x<1||st.y<1||st.x>=src.w-2||st.y>=src.h-2)continue;
            int idx=int(st.y+.5f)*src.w+int(st.x+.5f);
            if(src.sdf[idx]<3)continue;
            if(!src.depth.empty()&&src.depth[idx]-st.z>14)continue;
            auto c=sample(src.pixels,st.x,st.y);
            if((type==Crimson||type==Strap)&&(c.x<2*c.y||c.x<70))continue;
            if((type==Navy||type==Indigo||type==Iron||type==Lining)&&(c.z<c.x*1.07f||c.x>120))continue;
            if((type==Hide||type==Sole)&&(c.x<c.z||c.x>135||c.x>2.18f*c.y))continue;
            float w=powf(slope,14)*src.confidence(p);
            if(src.name=="h000"||src.name=="h180")w*=8;
            acc=acc+c*w;mass+=w;
        }
        if(mass<.02f)return {1,1,1};
        V3 relative{acc.x/mean.x,acc.y/mean.y,acc.z/mean.z};
        relative=relative*(1/mass);
        return {clampf(.42f+.58f*relative.x,.62f,1.52f),
                clampf(.42f+.58f*relative.y,.62f,1.52f),
                clampf(.42f+.58f*relative.z,.62f,1.52f)};
    }
    static V3 p(float x,float v,float z){return {x,750-v,z};}
    static float row(V3 point){return 750-point.y;}
    static int slot(Finish type){return type==Iron||type==Edge||type==Gold?1:0;}
    template<class Fn>
    void sheet(Link bind,Finish type,int cols,int rows,Fn geometry,bool invert=false,
               float lo=-3.14159265f,float hi=3.14159265f,float tint=1) {
        int start=m.count();
        float width=0,height=0;
        for(int k=0;k<16;k++){
            float t=k/16.f;
            width+=len(geometry(mix(lo,hi,t),.5f)-geometry(mix(lo,hi,t+.0625f),.5f));
            height+=len(geometry(mix(lo,hi,.5f),t)-geometry(mix(lo,hi,.5f),t+.0625f));
        }
        float du=clampf(width*1.33f/std::max(height,1.f),.048f,1);
        float dv=clampf(height*.75f/std::max(width,1.f),.038f,1);
        float au=noise(start,127)*(1-du),av=noise(start,8)*(1-dv);
        for(int j=0;j<=rows;++j)for(int i=0;i<=cols;i++){
            float u=float(i)/cols,v=float(j)/rows,a=mix(lo,hi,u);
            auto q=geometry(a,v);
            auto color=dye(q,type,a)*tint;
            m.vertex(q,clothUV(type,au+du*u,av+dv*v),bind,{},color);
        }
        m.grid(slot(type),start,cols,rows,invert);
    }
    template<class Fn> void trim(Link bind,Finish type,Fn path,float radius,int steps=36,
                                  int facets=6,float bright=1) {
        int start=m.count();
        V3 last{};
        for(int i=0;i<=steps;i++) {
            float u=float(i)/steps;
            V3 center=path(u),axis=unit(path(sat(u+.001f))-path(sat(u-.001f)));
            V3 x=i?unit(last-axis*dot(last,axis)):unit(cross(axis,fabsf(axis.y)>.91f?V3{1,0,0}:V3{0,1,0}));
            V3 y=cross(x,axis);last=x;
            for(int j=0;j<=facets;j++){
                float t=float(j)/facets,a=t*tau;
                float relief=type==Strap?1+.084f*sinf(3*a+u*steps*1.37f):1;
                float tone=bright*(type==Strap?.92f+.12f*relief:1);
                m.vertex(center+(x*sinf(a)+y*cosf(a))*(radius*relief),clothUV(type,u,.43f+.083f*t),
                         bind,{},{tone,tone,tone});
            }
        }
        m.grid(slot(type),start,facets,steps,true);
    }
    void rivet(Link bind,V3 at,V3 scale,Finish type,int n=9,float yaw=0,float tilt=0) {
        int first=m.count();
        for(int j=0;j<=6;++j)for(int i=0;i<=n;++i){
            float u=float(i)/n,t=float(j)/6.f;
            float a=u*tau,b=(t-.5f)*tau*.499f;
            float x=sinf(a)*cosf(b)*scale.x,y=-sinf(b)*scale.y,z=cosf(a)*cosf(b)*scale.z;
            float dx=x*cosf(tilt)-y*sinf(tilt),dy=y*cosf(tilt)+x*sinf(tilt);
            m.vertex(at+V3{dx*cosf(yaw)+z*sinf(yaw),dy,z*cosf(yaw)-dx*sinf(yaw)},
                     clothUV(type,u,t),bind);
        }
        m.grid(slot(type),first,n,6);
    }
    template<class Fn>
    void bound(Link bind,Finish type,Fn fn,float halfWidth,bool both=true,int rows=22){
        for(int s:{-1,1})trim(bind,type,[&](float t){return fn(float(s),t);},halfWidth,rows);
        if(both)for(float t:{0.f,1.f})trim(bind,type,[&](float u){return fn(2*u-1,t);},halfWidth,32);
    }
};
} // namespace studio
