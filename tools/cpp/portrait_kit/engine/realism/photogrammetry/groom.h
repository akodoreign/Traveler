// A groom following the measured cap, forehead parting, tie, nape and
// ponytail. Individual bundles have curved cross sections and tapered ends.
// The headband and coil are separate from the scalp and can be hidden under
// headwear without moving any controlled vertex.
#pragma once
#include "face.h"
namespace studio {
struct Groom {
    const Face& face;
    static V3 at(float x,float row,float z) {return {x,750-row,z};}
    struct Knot {float x,v,z,width,depth;};
    static Knot trace(const vector<Knot>& knots,float t){
        float a=sat(t)*(knots.size()-1);
        int i=std::min(int(knots.size())-2,int(a));
        auto& p=knots[std::max(0,i-1)];auto& q=knots[i];auto& r=knots[i+1];
        auto& s=knots[std::min(int(knots.size())-1,i+2)];
        a-=i;
        auto spline=[&](float l,float x,float y,float h) {
            return x+.5f*a*(y-l+a*(2*l-5*x+4*y-h+a*(3*(x-y)+h-l)));
        };
        return {spline(p.x,q.x,r.x,s.x),spline(p.v,q.v,r.v,s.v),spline(p.z,q.z,r.z,s.z),
                spline(p.width,q.width,r.width,s.width),spline(p.depth,q.depth,r.depth,s.depth)};
    }
    static void strand(Model& m,const vector<Knot>& path,int seed,int cols,int rows,
                       bool tail=false,float brightness=1.f,float twist=0) {
        unsigned start=m.count();
        V3 basis{1,0,0};
        float texBegin=.017f+.86f*noise(seed,87);
        float texWidth=std::min(.117f,.003f+.005f*path[path.size()/2].width);
        auto line=[&](float f){auto k=trace(path,f);return at(k.x,k.v,k.z);};
        for(int j=0;j<=rows;++j){
            float t=float(j)/rows;
            auto k=trace(path,t);
            V3 center=at(k.x,k.v,k.z);
            V3 along=unit(line(t+.002f)-line(t-.002f));
            if(!j)basis=unit(cross(along,V3{0,0,1}),{1,0,0});
            else basis=unit(basis-along*dot(basis,along),basis);
            V3 fore=unit(cross(basis,along));
            float angle=twist*sinf(t*4.4f+seed);
            V3 across=basis*cosf(angle)+fore*sinf(angle);
            V3 lift=fore*cosf(angle)-basis*sinf(angle);
            float amp=brightness*(.77f+.20f*sinf(3.14f*t)+.08f*t);
            for(int i=0;i<=cols;i++){
                float u=float(i)/cols,phi=tau*(u-.5f);
                float modulation=1+.031f*sinf(phi*6+seed+t*3)+.018f*sinf(phi*3-t*4);
                // A single-pixel taper is preferable to isolated fragments
                // along several centimetres of an otherwise solid ribbon.
                float edge=.39f*ease(1.f,.92f,t);
                float x=std::max({.025f,k.width,edge})*modulation*sinf(phi);
                float z=std::max({.024f,k.depth,edge*.89f})*modulation*cosf(phi);
                auto p=center+across*x+lift*z;
                float var=amp*(1+.09f*cosf(phi*5+seed));
                m.vertex(p,{texBegin+u*texWidth,.017f+t*.66f},
                         {tail?Hair:Cranium,0,tail?ease(.21f,1,t):0},{},{var,var,var});
            }
        }
        m.grid(1,start,cols,rows,true);
    }
    static V3 scalp(float a,float t,int cut){
        float c=cosf(a),s=sinf(a),rear=(1-c)*.5f;
        float end=111+105*rear-9*bell(c,.36f);
        end+=8*bell(fabsf(a)-1.07f,.15f)+1.3f*sinf(a*25);
        float v=mix(51.f,end,t);
        float r=curve(v,{{51,.3f},{53,18},{60,34},{76,51},{103,61.5f},{133,63},
                           {159,60},{183,55},{198,48},{216,32}});
        float d=curve(v,{{51,.8f},{53,22},{60,44},{76,63},{103,78},{130,82},{159,82},
                           {184,76},{204,61},{216,42}});
        float wave=(1.2f*sinf(a*24+t*2)+.47f*sinf(57*a-4*t)+.85f*sinf(8*a+4*t))*ease(0,.3f,t);
        float compress=cut?ease(190,105,v)*(cut==2?5.f:2.f):0;
        float pull=sin((1-t)*2.2f)*-.15f;
        float xa=sinf(a+pull),za=cosf(a+pull);
        return at(2+xa*(r+wave-compress),v+compress,-7+za*(d+wave-compress)+(c>0?7*c:0));
    }
    void cap(Model& m,int cut)const{
        int start=m.count();
        for(int j=0;j<=52;++j)for(int i=0;i<=172;i++) {
            float u=i/172.f,t=j/52.f,a=tau*(u-.5f);
            auto p=scalp(a,t,cut);
            // End the crown beneath a fitted layer instead of intersecting
            // the forehead with several independently ribbed surfaces.
            if(t>.74f && fabsf(a)<1.35f){
                float row=750-p.y;
                auto sk=Face::skin(a,Face::v0+(row-162.5f)*face.verticalScale);
                auto base=face.point(sk.x,sk.v,sk.d)-V3{sinf(a),0,cosf(a)}*.64f;
                p=mix(p,base,ease(.74f,.988f,t)*ease(1.35f,.91f,fabsf(a)));
            }
            float shade=.86f+.13f*sinf(t*3.14f)+.12f*sinf(a*13+t*3.5f);
            m.vertex(p,{.01f+.98f*u,.026f+t*.64f},{},{},{shade,shade,shade});
        }
        m.grid(1,start,172,52);
        // A close-to-skin hairline stays rooted under the compressed cap.
        // The lifted fringe is free to reveal this swept-back layer when
        // viewed from below, especially with the helmet brow exposed.
        start=m.count();
        for(int j=0;j<=17;++j)for(int i=0;i<=158;++i){
            float u=i/158.f,t=j/17.f,a=(u-.5f)*3.19f;
            float temple=ease(.44f,1.44f,fabsf(a));
            float end=117.6f+43*temple+3.4f*bell(a-.06f,.20f)+.39f*sinf(a*31);
            float row=mix(66,end,t);
            auto sk=Face::skin(a,Face::v0+(row-162.5f)*face.verticalScale);
            V3 p=face.point(sk.x,sk.v,sk.d);
            float lift=.24f+(2.14f+.27f*sinf(a*33))*ease(1,.73f,t);
            p=p+V3{sinf(a),0,cosf(a)}*lift;
            m.vertex(p,{.027f+u*.91f,.165f+.42f*t});
        }
        m.grid(1,start,158,17);
        // Sweep the crown backwards towards the measured tie, with the
        // strand roots sunk under the band. The lowest locks follow the nape.
        for(int k=0;k<(cut?38:84);++k){
            float a=tau*((k+.5f)/(cut?38:84)-.5f);
            vector<Knot> route;
            for(int i=0;i<=6;++i){
                float t=i/6.f;
                float ang=a-.1f*sinf(t*3.14f)*sinf(a);
                float inset=.15f*ease(1.43f,.71f,fabsf(a));
                V3 p=scalp(ang,mix(.99f-inset,.06f,t),cut);
                p=p+unit(V3{p.x, std::max(0.f,p.y-644),p.z})*(.5f+.6f*noise(k,i));
                float width=(.32f+noise(k,21)*1.58f)*(.12f+sinf(3.14f*t));
                route.push_back({p.x,750-p.y,p.z,width,.55f*width});
            }
            strand(m,route,k+200,4,12,false,.81f+.57f*noise(k,98));
        }
    }
    // A143 and A172 are additional woven strips. Follow the same pleats
    // and reference contour as the fitted hachimaki. Turn both long edges
    // into the red ribbon instead of leaving open gaps at oblique angles.
    void band(Model& m,int item=0)const{
        if(item!=0 && item!=143 && item!=172)throw std::runtime_error("unsupported brow wrap");
        int first=m.count();
        for(int j=0;j<=35;j++) for(int i=0;i<=192;i++) {
            float u=i/192.f,t=j/35.f,a=(u-.5f)*tau;
            const float v=t;
            if(item)t=item==143?mix(.207f,.777f,v):mix(.031f,.962f,v);
            float c=cosf(a),s=sinf(a),front=(1+c)*.5f;
            float y=mix(131,83,front)+4*(1-c*c)+t*(27+6*front)+1.3f*sinf(4*a+t);
            float rib=.91f*sinf(t*16.6f+a*3.7f)+.46f*sinf(t*29+a*2)+.49f*sinf(a*13+t*6);
            float roll=1.36f*bell(t-.05f,.067f)+1.22f*bell(t-.93f,.053f);
            float add=rib+roll+sin(3.14f*t)*1.67f-1.3f*ease(.052f,0,t)-1.4f*ease(.942f,1,t);
            float w=mix(67.f,69.f,t)+add-6*ease(.46f,1,c)*(1-t);
            float d=mix(93.4f,75.2f+10.07f*t,ease(.20f,1.f,c))+add;
            if(item){
                float edge=std::min(v,1-v);
                float depth=1.54f+.18f*sinf(6*a+19*v)+.36f*bell(edge-.065f,.045f)
                            -2.66f*ease(.063f,0,edge);
                w+=depth;d+=depth;
            }
            auto p=at(2+w*s,y,-5+d*c);
            float shade=.88f+.088f*rib+.12f*roll;
            if(item){
                float edge=std::min(v,1-v);
                shade=clampf((.82f+.081f*rib+.06f*cosf(29*v+a*6))*(.56f+.44f*ease(0,.07f,edge)),.28f,1.f);
                m.vertex(p,{u,.165f+.67f*v},{},{},{shade,shade*.97f,shade*.953f});
            } else m.vertex(p,{.009f+u*.981f,.745f+.226f*t},{},{},{shade,shade,shade});
        }
        m.grid(item?0:1,first,192,35);
    }
    void fringe(Model& m,int cut)const{
        vector<vector<Knot>> strokes{
            {{-6,109,72,6,2},{2,124,85,10,4},{19,141,87,12,5},{40,151,78,11,5},{60,154,62,6,3},{77,145,47,.04f,.04f}},
            {{5,109,71,9,2},{18,121,82,11,5},{33,135,82,12,6},{49,145,70,10,6},{65,149,57,5,4},{82,144,45,.04f,.04f}},
            {{19,108,68,9,3},{34,124,75,9,6},{46,132,72,11,5},{60,142,63,9,5},{70,145,52,5,3},{77,141,47,.04f,.04f}},
            {{35,111,60,8,2},{48,121,65,9,4},{58,131,59,7,4},{65,138,53,5,3},{72,139,47,.05f,.05f}},
            {{-9,109,74,4,3},{-3,126,85,4,2},{6,142,88,4,3},{19,151,85,2,1},{40,152,75,.04f,.04f}},
            {{-23,109,67,6,4},{-36,118,69,6,4},{-47,132,55,5,4},{-52,147,40,4,3},{-53,168,28,.04f,.04f}},
            {{-39,114,52,7,3},{-48,129,52,6,3},{-54,139,42,4,3},{-56,155,31,2,1},{-53,175,26,.04f,.04f}},
            {{-4,108,75,5,3},{1,124,83,5,3},{15,145,90,4,3},{32,154,80,3,2},{51,156,73,.04f,.04f}}};
        int seed=31;
        for(auto path:strokes){
            for(auto& k:path){
                k.z-=4.1f+6.f*ease(130,109,k.v)+10*ease(33,59,k.x)*ease(143,112,k.v);
                k.v-=2.3f*ease(118,147,k.v);
                k.width*=.84f;k.depth*=.73f;
                if(k.x< -32)k.z-=6;
            }
            if(cut)for(auto& k:path){
                k.depth*=.89f;k.width*=.96f;k.x*=.944f;
                k.z+=1.3f*ease(64,8,fabsf(k.x));k.v-=1.4f;
            }
            strand(m,path,seed,12,24,false,.98f+.22f*noise(seed),.19f);
            for(int k=0;k<4;k++){
                auto film=path;
                float t=2*noise(seed,k)-1;
                for(int j=0;j<int(film.size());j++){
                    auto& key=film[j];
                    key.v+=key.width*.95f*t+1.15f*sinf(j*1.3f+k);
                    key.z+=key.depth*.80f+.34f;
                    key.x+=1.35f*sinf(j*.8f+seed);
                    key.width=(.37f+.39f*noise(seed,k+32))*ease(1.02f,.78f,float(j)/(film.size()-1));
                    key.depth=key.width*.83f;
                }
                strand(m,film,seed+k+145,6,20,false,.77f+.75f*noise(seed,k),.14f);
            }
            seed+=13;
        }
        for(int s:{-1,1}){
            for(int j=0;j<10;++j){
                float dt=noise(29,j+s),w=j<4?1.58f+.58f*dt:.49f+.36f*dt;
                float x=52+dt*3.1f;
                float spread=noise(j,631+s)-.5f;
                float wave=spread*(j<4?4.f:7.f),drift=sin(2.2f*j+s);
                vector<Knot> curl{
                    {s*x+3,126,38+13*dt,w*.48f,w*.8f},
                    {s*(x+1)+3,144,37+12*dt,w,w*.88f},
                    {s*(x+dt+wave*.43f)+3,168,27+9*dt+wave,w,w*.91f},
                    {s*(x+1+wave*.7f)+3,187+3*drift,20+10*dt+wave,w*.85f,w*.82f},
                    {s*(x-3+3*dt+wave)+3,205-6*dt,16+7*dt+wave+drift,w*.71f,w*.69f},
                    {s*(x-5+4*dt+wave)+3,221-17*dt,16+9*dt+wave+2*drift,w*.41f,w*.45f},
                    {s*(x-8+7*dt+wave+drift)+3,238-21*dt+6*drift,20+9*dt+wave+drift*5,.06f,.06f}};
                strand(m,curl,441+s*j,8,25,false,.95f+.48f*dt,.21f);
            }
            for(int i=0;i<19;i++){
                float f=i/18.f,w=1.25f+3.6f*sinf(3.14f*f);
                vector<Knot> lock{
                    {s*(46+6*f)+3,127,38-39*f,w,2},
                    {s*(52+5*f)+3,139,41-42*f,w,3},
                    {s*55.f+3,149+10*f,33-34*f,w,2.1f},
                    {s*54.f+3,163+9*f,26-23*f,w*.73f,1.4f},
                    {s*51.f+3,186+9*f,18-14*f,.035f,.035f}};
                strand(m,lock,844+i*s,6,16,false,.88f+.37f*noise(i,s),.07f);
            }
        }
    }
    void ponytail(Model& m)const{
        // The profile drapes disagree by 26 pixels. Root and tie are fixed
        // to h000. Stagger the tips about the h180 shoulder drape.
        for(int i=0;i<99;++i){
            float r=noise(33,i),q=noise(53,i),a=tau*i*.618034f;
            bool core=i<23;
            float radius=core?.91f*sqrtf(i/23.f):.89f+.28f*r;
            float wx=radius*cosf(a),wz=radius*sinf(a);
            float w=core?12.7f+5.7f*r:.78f+1.30f*q;
            float end=282+95*q+32*r;
            float drift=core?1.f:1.48f;
            vector<Knot> hair{
                {-5+wx*12,75,-36+wz*10,w*.78f,w*.69f},
                {-10+wx*10,51,-55+wz*9,w*.56f,w*.56f},
                {-20+wx*17,32+wz*10,-83+wz*8,w*.86f,w*.81f},
                {-47+wx*29,49+wz*9,-111+wz*18,w,w*.81f},
                {-62+wx*36,96+6*r,-126+wz*27,w,w},
                {-66+wx*46+6*drift*sinf(a*2),150+13*q,-126+wz*34,w,w*.91f},
                {-67+wx*38+9*drift*sinf(a*3),214+14*r,-132+wz*34,w*.89f,w*.73f},
                {-70+wx*37+7*drift*sinf(4*a),261+21*q,-134+wz*27,w*.69f,w*.61f},
                {-67+wx*31+12*drift*sinf(3*a),mix(268,end,.48f),-134+wz*23,w*.44f,w*.43f},
                {-72+wx*28+10*drift*sinf(5*a),end,-129+wz*20,.04f,.04f}};
            strand(m,hair,i+601,core?12:7,core?46:36,true,.79f+.64f*noise(313,i),.46f);
        }
        for(int ring=0;ring<4;++ring) {
            int first=m.count();
            V3 center=at(-10,50,-56);
            V3 axis=unit(V3{-.32f,.66f,-.75f}),a=unit(cross(axis,V3{0,1,0})),b=cross(axis,a);
            for(int j=0;j<=9;j++) for(int i=0;i<=64;i++) {
                float f=i/64.f,q=j/9.f,u=tau*f,t=tau*q;
                V3 p=center+(a*cosf(u)+b*sinf(u))*(19+1.9f*cosf(t)+.5f*sinf(u*4+ring))
                         +axis*(-6+3.8f*ring+2.2f*sinf(t)+.51f*cosf(u*2+ring));
                m.vertex(p,{.033f+.65f*f,.80f+q*.14f});
            }
            m.grid(1,first,64,9,true);
        }
    }
    void geometry(Model& m,int cut=0)const{
        unsigned root=m.count();
        cap(m,cut);fringe(m,cut);
        if(!cut){
            // Compress hair beneath the wrap instead of increasing the
            // diameter of the wrap and leaving a ledge above the brows.
            for(unsigned i=root;i<m.count();++i){
                V3& p=m.mesh.v[i].p;
                float v=750-p.y,x=p.x-2,z=p.z+5;
                float a=atan2f(x/67.f,z/85.f),c=cosf(a);
                float top=131-24*(1+c)+4*(1-c*c);
                float t=remap(top,top+27+3*(1+c),v);
                float d=mix(93.4f,75.2f+10.07f*t,ease(.2f,1,c))-3;
                float w=mix(67.f,69.f,t)-6*ease(.46f,1,c)*(1-t)-3.25f;
                float distance=hypotf(x/w,z/d);
                float extent=ease(top-6,top-1,v)*ease(top+35+3*c,top+29+3*c,v);
                float scale=mix(1.f,1.f/std::max(1.f,distance),extent);
                p.x=2+x*scale;p.z=-5+z*scale;
            }
            band(m);ponytail(m);
        }
    }
    void texture(Maps& dst)const{
        int n=dst.color.w;
        parallel(n,[&](int y) {
            float v=(y+.5f)/n;
            for(int x=0;x<n;x++){
                float u=(x+.5f)/n;
                if(v<.712f){
                    float w=3.3f*sinf(v*13+u*24)+1.1f*sinf(v*37+u*72)+1.5f*grain(u*42,v*7);
                    float s=4096*u+w;
                    float a=grain(s*.52f,v*4),b=grain(s*.157f,v*5),c=grain(s*.038f,v*6);
                    float spec=.37f*bell(v-.32f-.1f*sinf(u*44),.059f);
                    float l=.13f+.97f*a+.64f*b+.49f*c+spec;
                    float stray=.42f*ease(.85f,.99f,grain(s*1.7f,v*38));
                    V3 color=V3{42,30,25}*(l+stray)+V3{4,4,6};
                    dst.pixel(x,y,color,.43f+.17f*c,.21f*(a-.5f)+.15f*(b-.5f),.033f*(c-.5f));
                }else{
                    float t=remap(.745f,.971f,v),s=4096*u;
                    auto source=sample(face.front,136+750*u,201+72*t+18*sq(2*u-1));
                    float warp=cosf(tau*(s/4.75f+.16f*sinf(t*143)));
                    float weft=cosf(tau*(y/3.65f+.22f*sinf(s*.2f)));
                    float fibre=grain(s*.33f,y*.61f)-.5f;
                    V3 color=mix({166,34,34},source,.6f);
                    color=color*(1+.051f*warp+.039f*weft+.23f*fibre+.052f*sinf(t*18+s*.003f));
                    dst.pixel(x,y,color,.73f,.15f*warp+.07f*fibre,.12f*weft+.07f*fibre);
                }
            }
        });
    }
};
} // namespace studio
