// A modelled head for Daidoji Uji. Skin and hair use separate atlas bands.
// Build two hair arrangements from the same landmarks, with the topknot
// bound flat under the kabuto and the loose sidelocks worn at court.
#include "uji_surface.h"
#include "character.h"
#include <filesystem>
using character::Frame;
using Path=vector<V3>;
static float bell(float t){return expf(-t*t);}
struct HeadBuilder {
    Frame f;
    Craft c;
    float mood=0;
    bool helmet=false;
    V3 skin=hexColor("cc9573"),shade=hexColor("824937");
    V3 hair=hexColor("19151b"), ink=hexColor("21161b");
    struct Section { float y, front, wide, back; };
    // Cross sections run under the jaw, along the mandible and up the
    // temples. Behind the jaw the chin turns back toward the neck.
    Section profile(float y)const{
        constexpr Section q[]={
            {98.1f,2.8f,1.55f,-.64f},{98.65f,5.8f,1.91f,-1.33f},
            {99.19f,7.42f,2.15f,-1.84f},{99.85f,7.83f,2.76f,-2.6f},
            {100.97f,7.94f,3.81f,-3.9f},{102.36f,8.07f,4.82f,-4.92f},
            {103.46f,8.21f,5.26f,-5.66f},{105.35f,8.12f,5.99f,-6.39f},
            {107.24f,8.19f,6.17f,-6.82f},{108.8f,8.56f,6.15f,-6.97f},
            {110.65f,8.22f,6.35f,-6.81f},{112.95f,7.46f,6.11f,-6.41f},
            {114.92f,6.37f,5.07f,-5.35f},{116.67f,3.89f,3.07f,-3.12f},
            {117.42f,.54f,.04f,.46f}};
        for(int i=1;i<int(std::size(q));i++)if(y<=q[i].y){
            Section l=q[std::max(i-2,0)],a=q[i-1],b=q[i],r=q[std::min(i+1,int(std::size(q))-1)];
            float h=b.y-a.y,t=clampf((y-a.y)/h,0,1);
            auto interp=[&](float Section::*key){
                float du=h*(b.*key-l.*key)/(b.y-l.y),dv=h*(r.*key-a.*key)/(r.y-a.y);
                return mix(a.*key,b.*key,t*t*(3-2*t))+t*(1-t)*((1-t)*du-t*dv);
            };
            return {y,interp(&Section::front),interp(&Section::wide),interp(&Section::back)};
        }
        return q[std::size(q)-1];
    }
    float feature(float z,float y)const{
        float r=fabsf(z);
        auto bump=[&](float q,float h,float w,float a){return bell((r-q)/w)*bell((y-h)/a);};
        float ridge=1.44f*bump(0,106.12f,.63f,2.01f)+1.27f*bump(0,104.64f,.78f,.73f);
        float nostril=.61f*bump(.77f,104.38f,.37f,.41f)-.16f*bump(.62f,104.13f,.21f,.13f);
        float orbit=-.63f*bump(2.68f,107.35f,1.78f,.96f)+.54f*bump(2.41f,108.41f+.15f*r,2,.64f);
        float cheek=.49f*bump(3.62f,105.68f,1.36f,.91f)-.21f*bump(3.12f,103.4f,1.06f,1.26f);
        float lips=.23f*bump(.4f,102.78f,1.43f,.22f)+.23f*bump(0,102.22f,1.43f,.25f);
        return ridge+nostril+orbit+cheek+lips+.27f*bump(0,100.06f,1.71f,.65f)+.12f*bump(.4f,103.48f,.23f,.66f);
    }
    V3 surface(float z,float y,float lift=0)const{
        auto p=profile(y);
        float u=std::abs(z)/p.wide;
        float k=sqrtf(std::max(.0001f,1-powf(u,2.17f)));
        return {.5f+(p.front-.5f)*k+feature(z,y)+lift,y,z};
    }
    void path(const Path& a,V3 colour,float r,float end=.12f) {
        c.tint=colour;c.cord(a,[=](float u){return r*(end+(1-end)*powf(std::max(.0f,sinf(PI*u)),.6f));},7);
    }
    void skull(){
        c.tint={1,1,1};
        c.sheet(152,181,[&](int i,int j){
            float t=i/151.f,y=98.1f+19.32f*t,a=TAU*(j/180.f-.5f);
            Section p=profile(y);float x=cosf(a),z=p.wide*sinf(a);
            V3 v=x>=0?surface(z,y):V3{.5f+(.5f-p.back)*x,y,z};
            float r=fabsf(z),front=step3(0,.6f,x);
            float jaw=.74f*step3(101.36f,99.31f,y+.37f*x);
            float plane=bell((r-3.6f)/1.36f)*bell((y-103.7f-.42f*r)/.65f);
            float shadow=jaw+front*(.41f*bell((y-107.65f)/1.18f)*bell((r-2.48f)/2.1f)+.16f*plane);
            shadow+=front*.49f*bell((r-.76f)/.43f)*bell((y-105.76f)/1.48f);
            V3 tone=mix(skin,shade,clampf(shadow,0,1));
            return Corner3{v,j/180.f,t,tone};
        },78);
        c.strip=band(bandsOf(craneBands),"ink");
        for(float s:{-1.f,1.f}){
            c.tint=mix(skin,shade,.25f);c.ball({.15f,106.2f,6.24f*s},1.09f,1.54f,.66f);
            Path ear;for(int i=0;i<=14;i++){
                float a=PI*(i/9.f-.45f);ear.push_back({.2f+.76f*cosf(a),106.25f+1.13f*sinf(a),6.78f*s});
            }
            path(ear,shade,.14f);
        }
    }
    void eye(float s){
        Path top,below,brow,crease;
        auto point=[&](float u,float v){
            float z=s*(1.08f+u*3.58f), open=powf(std::max(0.f,sinf(u*PI)),.63f);
            float base=107.18f+.56f*u;
            // The straight upper lid cuts across the iris. Open from
            // the inner corner and leave a short upturned outer corner.
            float y=base+open*mix(-.57f-.06f*mood,.39f+.25f*mood,v);
            return surface(z,y,.083f+.25f*open*sinf(v*PI));
        };
        c.tint={1,1,1};
        c.sheet(33,88,[&](int i,int j){
            float u=.001f+.998f*j/87.f,v=i/32.f;
            auto p=point(u,v);
            float x=p.z-2.46f*s+.13f,y=p.y-107.58f;
            float r=hypotf(x,y),theta=atan2f(y,x);
            V3 col=mix(hexColor("f9e7d8"),hexColor("9a7976"),.67f*v*v+.22f*u);
            if(r<.71f)col=ink;
            if(r<.57f)col=mix(hexColor("927051"),hexColor("221a21"),v)*(.95f+.12f*sinf(29*theta));
            if(r<.32f)col=hexColor("110f15");
            if(hypotf(x+.225f,y-.078f)<.115f)col={1,1,1};
            return Corner3{p,u,v,col};
        },80);
        auto stroke=[&](auto fn,V3 tint,float w,float end=.08f){
            Path p;for(int j=0;j<=32;j++)p.push_back(fn(j/32.f));path(p,tint,w,end);
        };
        for(int j=0;j<=32;j++){
            float u=j/32.f;
            auto a=point(u,1),b=point(u,0);
            a.x+=.035f;b.x+=.015f;
            top.push_back(a);below.push_back(b);
            crease.push_back(surface(b.z,b.y-.24f-.14f*sinf(PI*u),.04f));
        }
        top.push_back(surface(4.98f*s,107.96f,.08f));
        path(top,ink,.155f,.21f);path(below,hexColor("572e26"),.074f,.22f);
        path(crease,hexColor("814535"),.048f);
        stroke([&](float u){return surface((1.24f+3.48f*u)*s,107.73f+.64f*u+.27f*sinf(PI*u)+.23f*mood,.061f);},shade,.052f);
        for(int k=0;k<7;k++){
            stroke([&](float t){
                float u=t*.96f+.052f*k/6;
                float z=s*(.72f+4.16f*u);
                float y=107.94f+.93f*u+.38f*sinf(u*PI)+(.10f*k-.21f)*(1-.68f*u)+.15f*sinf(7*u+.31f*k)
                        +.61f*mood*(1-.48f*u);
                return surface(z,y,.146f+.008f*k);
            },k%3?ink:hair,.105f,.15f);
        }
        stroke([&](float u){return surface(s*(.59f-.24f*sinf(PI*u)+.33f*u),108.12f+1.68f*u,.056f);},shade,.067f);
        stroke([&](float u){return surface(s*(.15f+.95f*u),103.99f+.22f*sinf(PI*u),.067f);},hexColor("492924"),.082f);
        stroke([&](float u){return surface(s*(1.03f+.53f*u),107.14f-.79f*u,.052f);},shade,.042f);
        stroke([&](float u){return surface(s*(.88f+.19f*u),104.22f+.57f*u,.043f);},shade,.047f);
    }
    void mouth(){
        Path lips,line,lower,light;
        for(int k=0;k<=44;k++){
            float u=k/22.f-1,z=1.85f*u;
            float y=102.55f+(.54f*mood-.19f)*u*u+.075f*u-.065f*bell(u/.18f);
            lips.push_back(surface(z,y+.045f,.051f));line.push_back(surface(z,y,.19f));
            lower.push_back(surface(.70f*z,y-.54f,.044f));
            light.push_back(surface(z*.48f,y-.25f,.098f));
        }
        path(lips,hexColor("984b3e"),.155f);
        path(line,hexColor("371b1a"),.093f,.29f);
        path(lower,hexColor("834230"),.089f);
        path(light,hexColor("dc977b"),.056f);
    }
    void locks(){
        auto line=[&](float a){
            float x=cosf(a);
            return 101.6f+10.56f*step3(-.69f,.80f,x)+.98f*bell((fabsf(a+.12f)-.53f)/.36f)
                   +.32f*sinf(5*a+.4f);
        };
        auto cap=[&](float a,float t,float off){
            float y=mix(line(a),117.41f,t),x=cosf(a);
            auto p=profile(y);
            float rise=helmet?.39f:.84f;
            return V3{.5f+x*((x>0?p.front-.5f:.5f-p.back)*1.06f+off)-.27f*t,
                    y+rise*(.25f+1.15f*t),sinf(a)*(p.wide*1.07f+off)};
        };
        c.tint=hair;
        c.sheet(35,144,[&](int i,int j){
            float u=j/143.f,t=i/34.f;
            return Corner3{cap((u-.5f)*TAU,t,.38f),u,t,V3{1,1,1}};
        },75);
        // Layered, swept locks. Strands change width and reflect light
        // along the sweep, then break up into fine loose ends.
        for(int k=-25;k<25;k++){
            float a=TAU*k/50, d=sinf(k*34.31f);
            Path main,edge;
            for(int j=0;j<=25;j++){
                float t=j/25.f;
                float q=a+.21f*sinf(a+.6f)*sinf(PI*t)+.24f*t+.028f*d;
                float r=.41f+(.22f+d*.12f)*sinf(PI*t);
                main.push_back(cap(q,t,r));
                if(j<21)edge.push_back(cap(q+.023f,t,r+.405f*sinf(PI*t)));
            }
            path(main,k%4?hexColor("201925"):hexColor("30242a"),.36f+.095f*d,.15f);
            path(edge,k%3?hexColor("3b3033"):hexColor("15121a"),.047f,.02f);
        }
        for(float s:{-1.f,1.f}){
            for(int j=0;j<8;j++){
                Path lock,gleam;
                for(int k=0;k<=28;k++){
                    float t=k/28.f;
                    float end=helmet?107.68f:.4f*s+96.4f+fmodf(j*3.7f,6.f);
                    float x=5.91f-j*.37f+.76f*sinf(t*4+j*.14f)+.98f*t;
                    float z=4.11f+.21f*j+1.55f*sinf(t*PI*.89f)+.39f*sinf(6*t+s+j*.5f);
                    lock.push_back({x,mix(113.7f,end,t),z*s});
                    gleam.push_back(lock.back()+V3{.26f*sinf(PI*t),0,.03f});
                }
                path(lock,j%2?hair:hexColor("2a1c1d"),j%3?.28f:.15f,.016f);
                if(j%3)path(gleam,hexColor("4a3330"),.034f,.03f);
            }
            for(int j=0;j<4;j++){
                Path fore;
                for(int k=0;k<=30;k++){
                    float t=k/30.f;
                    float z=mix(.48f+j*.72f,1.5f+j*1.04f,t)+sinf(5*t)*.35f;
                    float y=mix(113.94f,109.18f+.43f*j+.99f*s,t);
                    fore.push_back(surface(s*z,y,.19f+.53f*bell((t-.44f)/.35f)));
                }
                if((s<0&&j==0) || j==3)path(fore,ink,j==3?.083f:.046f,.012f);
            }
            if(!helmet)for(int j=0;j<11;j++){
                Path wisps;
                for(int k=0;k<=19;k++){
                    float t=k/19.f, a=1.8f+.51f*j;
                    wisps.push_back({-4.42f-2*sinf(3*t)-.22f*j,110.f-(9.32f+3.21f*sinf(a))*t,
                            s*(3.6f+1.7f*t+2.5f*t*t+.83f*sinf(7*t+a))});
                }
                path(wisps,j%3?hair:hexColor("452a22"),.28f,.03f);
            }
        }
        if(!helmet){
            c.tint=hexColor("2f2221");c.ball({-3.88f,118.34f,0},3.6f,2.26f,3.48f);
            for(int j=0;j<26;j++){
                Path tie;
                float phi=TAU*j/26;
                for(int k=0;k<=17;k++){
                    float a=(k/17.f)*PI;
                    tie.push_back({-.26f-3.58f*(1-cosf(a)),118.32f+2.26f*sinf(a)*cosf(phi),
                                   3.46f*sinf(a)*sinf(phi)});
                }
                path(tie,j%4?hair:hexColor("403132"),.45f,.35f);
            }
        }
    }
    void build(const std::filesystem::path& path){
        f.validate();
        auto atlas=bandsOf(craneBands);
        c.strip=band(atlas,"skin");skull();eye(-1);eye(1);mouth();locks();
        auto m=c.finish({"head"},1,2.4f,.54f);
        character::verify(m);auto tang=tangents(m);save(m,path.string(),&tang);
    }
};
int main(int argc,char** argv) try{
    if(argc!=4) return 1;
    HeadBuilder h;h.helmet=std::string(argv[2])=="field";h.mood=std::stof(argv[3]);
    h.build(argv[1]);return 0;
}catch(const std::exception& e){fprintf(stderr,"%s\n",e.what());return 1;}
