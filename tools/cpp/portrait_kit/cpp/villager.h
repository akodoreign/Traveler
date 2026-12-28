// Everybody else in Rokugan: one builder, one row of settings per person (villagers.h), read by eye from their portrait. Colours come from the portrait itself (villager_colors.h, made by palette.cpp).
#pragma once
#include "wrestler.h"
#include "woman.h"
#include "hairdo.h"
#include "thin.h"
#include "headwear.h"
#include "bake_4k_head_maps.h"
namespace ring {
enum Style{Bald,Shaved,Pate,Mop_,Mane_,Long,Bob,Bun_,Topknot,Pony,Low};        // wreath round a bare crown; stubble; shaved crown with a topknot; short cut; wild and backswept; hanging past the jaw; cut at the jaw; coil at the nape; small knot on top; high tail; tail at the nape
enum Front{Back,Full,Middle,Side_,Sweep,Loose,Drape};                       // what falls over the forehead: nothing, straight fringe, parted in the middle, parted at the side, combed over, a few stray locks, parted in the middle and drawn off the forehead to both sides
struct Folk{
    const char* key;char sex='m';Style style=Mop_;Front front=Sweep;
    float age=0,heft=0,jaw=.4f,brow=1,stern=.3f,eye=1,slant=0,nose=0,mouth=0,curve=-.4f,chin=0,cheek=0,lip=0;   // nose: small -1 .. big 1; mouth: narrow..wide; curve: corners down..up; chin: short and soft..long and strong
    float stubble=0,beard=0,hang=60,reach=1.45f,crop=0,tache=0,tacheDrop=.45f,makeup=0,freckles=0;
    float ink=-1;                                                                   // brows, moustache, beard: 0 as light as the hair .. 1 black; below 0 grey heads keep dark brows
    float len=98,wave=.12f,full=1,locks=0,tufts=0,buns=0;V3 iris{54,36,27},hair{},skin{},tie{120,24,22};float grey=0;Headwear wear{};int hat=0;float dead=0;int fine=0;float neck=0;   // hat 1: also make <name>_hat, the same head with its hair lying flat for the shared hats (2 marks that version while it is made); dead 0..1: the skin colour is taken as given and the blood is gone from it                 // len: height the hair hangs to; locks: long strands before the ears; tufts: how much stands off the head; buns: size of a coil over each ear (above 1.1 only those two, else a small one on the crown too), below 0 one coil on the crown instead; hair and skin: only where the portrait cannot tell
};
struct Tint{V3 skin,dark,light;};
struct Lot{unsigned h;explicit Lot(const char* s){h=2166136261u;for(;*s;s++)h=(h^uint8_t(*s))*16777619u;}float operator()(int k)const{return noise(int(h%9973),k)*2-1;}};   // small differences nobody drew, always the same for the same person
inline Complexion complexion(V3 s,const Lot& q){float l=.3f*s.x+.59f*s.y+.11f*s.z;if(float r=s.x/std::max(1.f,s.z);r<1.62f&&l<176)s=s*(mix(l,176,ease(1.62f,1.48f,r))/l);l=.3f*s.x+.59f*s.y+.11f*s.z;V3 usual{222,162,118};s=mix(s,usual*(clampf(l,120,196)/172.f),.38f);l=.3f*s.x+.59f*s.y+.11f*s.z;s=s*(clampf(l,112,186)/l);
    return {s,{s.x*.90f,s.y*.63f,s.z*.62f},{s.x*.69f,s.y*.58f,s.z*.54f},.5f,.8f,{float(int(1+4*fabsf(q(1)))),float(int(4+7*fabsf(q(2)))),float(int(3+8*fabsf(q(3))))}};}
// ---- the head of hair
inline void wreathed(const Person& P,Model& m,const Skull& k,int& seed,const Lot& q,float wild){
    auto top=[](float a){return curve(fabsf(a),{{1.12f,520},{1.24f,425},{1.40f,372},{1.7f,352},{2.1f,372},{2.6f,430},{tau/2,476}});};auto foot=[](float a){return curve(fabsf(a),{{1.12f,540},{1.24f,600},{1.38f,672},{1.52f,720},{1.64f,560},{1.80f,500},{1.92f,600},{2.02f,790},{2.35f,860},{2.75f,892},{tau/2,892}});};
    for(int n=0;n<1100;n++){float a=(noise(n,1)<.5f?-1.f:1.f)*mix(1.15f,3.14f,noise(n,2)),t=noise(n,3),v=mix(top(a),foot(a)-26,t),w=ease(1.12f,1.30f,fabsf(a))*ease(top(a)-24,top(a)+40,v)*ease(foot(a)+10,foot(a)-22,v);if(w<.25f+.5f*noise(n,4))continue;
        float L=std::min(foot(a)+34-v,mix(70.f,140.f,noise(n,5))),puff=mix(.12f,.26f+.20f*wild,noise(n,7))*(1-.3f*t),back=.05f+.16f*noise(n,9)+.10f*bell(fabsf(a)-1.72f,.16f)-.30f*ease(2.7f,3.1f,fabsf(a))*noise(n,10),s=sign(a);
        auto path=[&](float f){V3 d=k.dir(P.seat(P.at(s*(fabsf(a)+back*f),v+L*f)));return k.on(d,.03f+puff*sinf(f*2.2f)+.05f*f);};lock(m,path,[&](float f){return mix(.075f,.14f,noise(n,6))*curve(f,{{0,.35f},{.25f,1},{.65f,.85f},{.92f,.35f},{1,.03f}});},k.dir(path(.4f)),.5f,seed,.72f+.42f*noise(seed,8),9,6);seed++;}
    (void)q;
}
inline void forehead(const Person& P,Model& m,const Skull& k,const Folk& F,const Lot& q,int& seed,std::pair<unsigned,unsigned>& loose){
    vector<Point> f;float tip=14*q(20);
    if(F.front==Full){for(int n=0;n<13;n++){float x=(n+.5f)/13*2-1,mid=bell(x-.1f*q(21),.16f);f.push_back({.90f*x,538+tip+30*(noise(seed+n,11)-.5f)+30*mid+30*sq(x),.66f,0,.0f,.05f,20});}
        for(int n=0;n<14;n++){float x=(n+noise(seed+n,12))/14*2-1;f.push_back({.96f*x,492+tip+46*noise(seed+n,13)+26*sq(x),.48f,0,.0f,.04f+.10f*noise(n,14),12});}
        for(float s:{-1.f,1.f})for(auto p:{V3{1.00f,620,.54f},V3{1.07f,700,.52f},V3{1.15f,760,.46f}})f.push_back({s*p.x,p.y,p.z,0,.05f,.15f,18});}
    if(F.front==Middle||F.front==Side_){float at=F.front==Side_?(q(22)<0?-.34f:.34f):0;for(float s:{-1.f,1.f})for(auto p:{V3{.07f,560,.90f},V3{.17f,630,1.0f},V3{.30f,680,1.05f},V3{.46f,650,1.0f},V3{.62f,700,1.0f},V3{.80f,680,.95f},V3{.95f,730,.85f}}){float a=clampf(at+s*p.x*(1-s*at*.6f),-1.05f,1.05f);f.push_back({a,p.y+tip+20*(noise(seed+int(p.y),s>0?5:6)-.5f),p.z,s*curve(p.x,{{0,.20f},{.3f,.26f},{.6f,.15f},{1,.03f}}),.26f,.05f+.10f*p.x,26});}}
    if(F.front==Drape)for(int n=0;n<240;n++){float h=n%2?1.f:-1.f,b=powf(noise(n,171),1.5f);V3 d0=unit(slerp(P.rooted(k,h*.012f,-4),unit(V3{-.30f,1,h*.012f}),b)),e=around_(h*mix(1.12f,1.95f,clampf(b+.25f*(noise(n,173)-.5f),0,1)),mix(.02f,.22f,noise(n,172)));V3 side=unit(cross(d0,e));float hgt=.18f+.24f*noise(n,175)+.42f*ease(.35f,0,b);
        auto path=[&](float t){V3 d=unit(slerp(d0,e,t)+side*(.03f*(noise(n,176)-.5f)*sinf(t*3.14159f))+V3{0,.10f*sinf(t*3.14159f),0});return k.on(d,.02f+hgt*sinf(std::min(1.f,t*3.2f)*1.5708f)+.10f*t);};lock(m,path,[&](float t){return .15f*curve(t,{{0,.25f},{.12f,.8f},{.4f,1},{.85f,.8f},{1,.35f}});},k.dir(path(.4f)),.5f,seed++,.72f+.40f*noise(n,174),14,6);}
    if(F.front==Drape)for(float s:{-1.f,1.f})for(auto p:{V3{.04f,610,.95f},V3{.10f,660,1.0f},V3{.20f,700,1.0f},V3{.34f,730,1.0f},V3{.50f,740,1.0f},V3{.70f,760,.95f},V3{.90f,780,.90f}})f.push_back({s*p.x,p.y+tip,p.z,s*(1.16f-p.x),.10f,.02f+.08f*p.x,24});
    if(F.front==Sweep){float s=q(22)<0?-1.f:1.f;for(auto p:{Point{-.92f,640,1.0f,.03f,.12f,.14f,26},Point{-.72f,575,1.1f,.06f,.16f,.10f,28},Point{-.50f,600,1.1f,.09f,.20f,.08f,28},Point{-.30f,535,1.1f,.10f,.22f,.06f,28},Point{-.12f,585,1.1f,.07f,.24f,.05f,28},Point{.05f,540,1.1f,.0f,.24f,.05f,28},Point{.24f,575,1.0f,.02f,.22f,.07f,26},Point{.44f,515,1.0f,.06f,.20f,.09f,26},Point{.64f,555,1.0f,.06f,.18f,.11f,26},Point{.84f,630,1.0f,.03f,.16f,.14f,26}})
            f.push_back({s*p.a+.04f*q(int(p.tip)),p.tip+tip+44*(noise(seed+int(p.a*100),7)-.5f),p.root,s*p.drift,p.flick,p.q0,p.strands});
        for(int n=0;n<14;n++){float a=mix(-.95f,.95f,(n+noise(n,160))/14);f.push_back({a,mix(440.f,510.f,noise(seed+n,161)),.62f,.05f*(noise(n,162)-.3f),.14f,.10f+.2f*noise(n,163),14});}}
    for(auto& p:f){float e=fabsf(p.a+p.drift),lid=curve(e,{{0,600},{.12f,560},{.22f,505},{.55f,500},{.72f,580},{.90f,760},{1.1f,900}});p.tip=std::min(p.tip,lid+18*(noise(seed+int(p.a*321),9)-.5f));}   // hair stops above the eyes
    if(!f.empty())fringe(P,m,k,f,0,F.full,seed);
    if(F.front==Loose){loose.first=m.count();int n=3+int(2.9f*fabsf(q(23)));for(int i=0;i<n;i++){float a=.13f*(i-.5f*(n-1))+.05f*q(30+i);if(fabsf(a)<.04f)a=.07f;P.shock(m,k,unit(V3{.35f,1,0}),a,std::min(mix(470.f,680.f,.5f+.5f*q(40+i)),fabsf(a*1.6f)<.62f?545.f:680.f),.24f,.10f,10,.10f,.80f,.50f,.12f,seed,1.f,a*1.3f,.3f);}loose.second=m.count();}
}
inline void hanging(const Person& P,Model& m,const Skull& k,const Folk& F,int& seed,float from){
    for(int L=0;L<2;L++)for(float s:{-1.f,1.f})for(int n=0;n<15;n++){float q=(n+.5f*L+.3f*noise(n,3+L))/15.5f,az=mix(from,3.26f,q);V3 a=unit(V3{mix(.62f,-.62f,powf(q,.8f)),1,s*(.05f+.10f*L)});Fall H;H.way={a,unit(V3{a.x*.6f+.45f*cosf(az),.75f,s*(.35f+.45f*sinf(az))}),around_(s*az,-.02f)};
        H.y=F.len+mix(1.1f,-1.1f,noise(seed,1))*(F.style==Bob?.35f:1)+(az<1.3f?.8f:0);H.flare=(F.style==Bob?.10f:.30f)+.5f*F.wave*4*noise(seed,2);H.tuck=.5f;H.lift=(.30f+.26f*L)*F.full;H.root=.66f;H.w=.125f;H.strands=20;H.shade=.80f+.25f*noise(seed,4);H.wave=F.wave;fall(m,k,H,seed);}
}
// Tufts that stand off the head, for hair nobody combed; at 1 it stands up in spikes.
inline void ruffled(const Person& P,Model& m,const Skull& k,const Folk& F,const Lot& q,int& seed){
    if(F.tufts>=.8f){for(int i=0;i<64;i++){float t=(i+.5f)/64,az=i*2.399963f,up=1-.95f*t;V3 d=unit(V3{cosf(az)*sqrtf(std::max(0.f,1-up*up))-.12f,up,sinf(az)*sqrtf(std::max(0.f,1-up*up))});if(d.x>.80f&&d.y<.62f)continue;V3 b=k.on(d,-.05f),g=unit(d+V3{d.x>.45f?.30f:-.22f,.55f,0}+V3{.2f*(noise(seed,1)-.5f),.15f*noise(seed,2),.2f*(noise(seed,3)-.5f)});float L=(2.6f+2.6f*noise(seed,4))*F.tufts*mix(.65f,1.f,ease(.1f,.7f,up));V3 e=b+g*L,c=mix(b,e,.5f)+d*(.12f*L);
            auto path=[&](float f){float o=1-f;return b*(o*o)+c*(2*o*f)+e*(f*f);};clump(m,path,d,.95f,.21f,17,seed,.86f+.22f*noise(i,35),.10f,9);}return;}
    int n=int(10+22*F.tufts);for(int i=0;i<n;i++){float a=mix(-2.6f,2.6f,(i+noise(seed+i,31))/n),t=noise(seed+i,32);P.shock(m,k,unit(V3{-.35f,1,.1f*q(25)}),a,mix(330.f,600.f,t)-90*F.tufts*bell(a,1.2f),.42f+.16f*F.tufts,.12f,12,.12f,.75f+.5f*F.tufts,(.9f+1.3f*noise(i,33))*(.5f+1.6f*F.tufts),.22f*(noise(i,34)-.5f),seed,.90f+.22f*noise(i,35),0,.3f);}}
// The cut ends of a bound bundle, standing like a brush and leaning back a little.
inline void brush(const Person& P,Model& m,const Skull& k,V3 to,V3 up,float L,float spread,float lean,int& seed){up=unit(up);V3 K=k.on(to,.05f);P.cord(m,K+up*.05f,up,.62f,.9f,5);V3 ax{0,0,1},ay=unit(cross(up,ax));
    for(int n=0;n<46;n++){float r=sqrtf((n+.5f)/46),b=n*2.399963f;V3 o=ax*cosf(b)+ay*sinf(b);float l=L*(1-.25f*noise(n,63)-.12f*r);V3 p0=K+o*(.42f*r),p1=K+up*(1.1f+.35f*l)+o*(.50f*r),p2=K+up*(1.0f+l*(1-.25f*lean))+o*(spread*r)+V3{-lean*l*.8f,0,0};auto path=[&](float t){float c=1-t;return p0*(c*c)+p1*(2*c*t)+p2*(t*t);};clump(m,path,unit(o+V3{-.2f,.2f,0}),.20f,.13f,8,seed,.95f,.55f,10);}}
// The samurai's cut: front and crown shaved, sides and back combed up flat into a tie, the bound tail folded forward over the bare crown (or left standing).
inline void topknot(const Person& P,Model& m,const Skull& k,const Folk& F,int& seed){V3 to=k.dir({-4.6f,116.8f,0}),K=k.on(to,.1f);auto foot=[](float a){return curve(fabsf(a),{{1.12f,560},{1.24f,610},{1.38f,672},{1.52f,720},{1.64f,560},{1.80f,500},{1.92f,600},{2.02f,790},{2.35f,860},{2.75f,892},{tau/2,892}});};
    for(int n=0;n<430;n++){float s=n%2?1.f:-1.f,a=s*mix(1.14f,3.14f,(n+.9f*noise(n,1))/430),v=mix(curve(fabsf(a),{{1.14f,430},{1.5f,420},{3.14f,470}}),foot(a),1-sq(noise(n,2))*.9f);V3 d0=k.dir(P.seat(P.at(a,v))),side=unit(cross(d0,to));float h=.12f+.16f*noise(n,6),w=.10f+.07f*noise(n,5);
        auto path=[&](float t){float q=mix(0.f,.985f,t);V3 d=unit(slerp(d0,to,q)+side*(.05f*(noise(n,7)-.5f)*sinf(q*3.14159f)));return k.on(d,.03f+h*ease(0,.22f,t)+.08f*t);};lock(m,path,[&](float t){return w*curve(t,{{0,.12f},{.10f,.65f},{.35f,1},{.75f,.85f},{1,.5f}});},k.dir(path(.4f)),.5f,seed,.72f+.40f*noise(seed,8),14,6);seed++;}
    if(F.len<103)for(float s:{-1.f,1.f})for(int n=0;n<11;n++){float az=mix(1.62f,3.2f,(n+.5f)/11);Fall H;H.way={unit(V3{.25f*cosf(az)-.1f,.62f,s*sinf(az)*.9f}),around_(s*az,.10f),around_(s*az,-.12f)};H.y=F.len+mix(1.f,-1.f,noise(seed,1));H.flare=.3f+F.wave;H.tuck=.4f;H.lift=.30f;H.root=.60f;H.w=.13f;H.strands=18;H.shade=.82f+.25f*noise(seed,4);H.wave=F.wave;fall(m,k,H,seed);}
    if(F.hat==2)return;if(F.tufts>0){brush(P,m,k,to,{-.1f,1,0},2.8f,1.0f,.15f,seed);return;}
    V3 up=unit(V3{-.25f,1,0});P.cord(m,K+up*.05f,up,.50f,.8f,4);V3 e=k.on(unit(V3{.30f,1,0}),.55f);for(int n=0;n<34;n++){float r=sqrtf((n+.5f)/34),b=n*2.399963f;V3 o{0,.42f*r*sinf(b),.62f*r*cosf(b)};V3 p0=K+o*.7f,p1=K+up*2.7f+V3{-1.1f,0,0}+o,p2=K+up*2.5f+V3{1.9f,0,0}+o,p3=e+o*1.15f+V3{.5f*(noise(n,65)-.5f),0,0};auto path=[&](float t){float c=1-t;return p0*(c*c*c)+p1*(3*c*c*t)+p2*(3*c*t*t)+p3*(t*t*t);};clump(m,path,unit(V3{0,1,o.z}),.14f,.11f,7,seed,.95f,.6f,14);}}
inline void coiffure(const Person& P,Model& m,const Skull& k,const Folk& F,const Lot& q,int& seed,std::pair<unsigned,unsigned>& loose){
    V3 crown=unit(V3{-.30f,1,.05f*q(24)});if(F.style==Shaved)return;if(F.style==Bald){wreathed(P,m,k,seed,q,F.full);return;}
    if(F.style==Pate){topknot(P,m,k,F,seed);return;}
    if(F.style==Mop_){P.cap(m,k,crown,1);Mop M;M.crown={-.30f,1,.05f*q(24)};M.nape0=880+10*(100-F.len);M.nape1=M.nape0+80;M.kick=.55f+3.0f*F.wave;M.rise=.36f*F.full;M.under=120;
        for(float s:{-1.f,1.f})for(auto p:{Point{1.06f,690,.62f,0,.12f,.20f,16},Point{1.22f,750,.60f,0,.14f,.22f,16},Point{1.40f,730,.55f,.02f,.20f,.26f,14},Point{1.55f,690,.45f,.03f,.26f,.32f,11}}){p.a*=s;p.drift*=s;p.tip+=20*q(int(p.tip)+int(s));M.points.push_back(p);}mop(P,m,k,M,0,seed);forehead(P,m,k,F,q,seed,loose);if(F.tufts>0)ruffled(P,m,k,F,q,seed);return;}
    if(F.style==Mane_){crown=unit(V3{-.55f,1,0});P.cap(m,k,crown,1);Mane M;M.low=F.len;M.high=F.len+2.4f;M.flare=.6f+.8f*F.wave;M.wild=.5f+2.2f*F.wave;M.strands=16;M.w=.135f;M.tuck=.5f;M.wave=F.wave;M.rise=.58f*F.full;mane(P,m,k,M,1,seed);forehead(P,m,k,F,q,seed,loose);if(F.tufts>0)ruffled(P,m,k,F,q,seed);downy(P,m,k,crown,seed,140,2.2f);return;}
    if(F.style==Long||F.style==Bob){crown=unit(V3{-.25f,1,0});P.cap(m,k,crown,1);hanging(P,m,k,F,seed,F.front==Full?1.18f:F.front==Back?1.25f:.98f);forehead(P,m,k,F,q,seed,loose);if(F.tufts>0)ruffled(P,m,k,F,q,seed);if(F.front!=Full)downy(P,m,k,crown,seed,140,1.9f);return;}
    float side=q(24)<0?-1.f:1.f;V3 to=F.style==Bun_&&F.buns<0?k.dir({-2.4f,118.f,0}):F.style==Bun_?k.dir({-5.4f,104.8f,3.2f*side*(F.front==Back?0.f:1.f)}):F.style==Low?k.dir({-6.9f,106.2f,0}):F.style==Topknot?k.dir({-3.0f,118.f,0}):k.dir({-4.6f,116.9f,0});
    capped(P,m,k,to,F.style==Bun_?1.05f:.8f);drawn(P,m,k,to,1,seed,F.front==Full?300:350,F.front==Middle?.12f:F.front==Back?0:.06f,.10f*F.full,.3f,.12f);forehead(P,m,k,F,q,seed,loose);if(F.tufts>0)ruffled(P,m,k,F,q,seed);
    if(F.locks>0){unsigned a=m.count();sidelocks(P,m,k,{{1.20f,5.10f,3.9f,12.6f*F.locks,.46f,.090f,20},{1.32f,5.35f,2.9f,9.0f*F.locks,.32f,.085f,12}},seed,1,.94f);if(loose.first==loose.second)loose.first=a;loose.second=m.count();}
    if(F.style==Bun_&&F.buns<=1.1f)bun(P,m,k,F.buns?k.dir({-2.4f,118.f,0}):to,(F.buns>0?1.9f:F.buns<0?-3.0f*F.buns:2.6f)*mix(.85f,1.1f,F.full*.5f),seed,.9f);
    if(F.buns>0)for(float s:{-1.f,1.f})bun(P,m,k,k.dir({-1.6f,113.0f,6.4f*s}),1.9f*F.buns,seed,.5f);
    if(F.style==Topknot&&F.full>1.15f)for(int L=0;L<2;L++)for(float s:{-1.f,1.f})for(int n=0;n<13;n++){float az=mix(1.66f,3.2f,(n+.5f*L+.3f*noise(n,3+L))/13.5f);Fall H;H.way={unit(V3{.25f*cosf(az)-.1f,.55f,s*sinf(az)*.9f}),around_(s*az,.12f),around_(s*az,-.10f)};H.y=mix(104.f,100.5f,noise(seed,1));H.flare=.5f+2.2f*F.wave*noise(seed,2);H.tuck=.4f;H.lift=(.30f+.25f*L)*F.full;H.root=.60f;H.w=.13f;H.strands=16;H.shade=.80f+.28f*noise(seed,4);H.wave=F.wave;fall(m,k,H,seed);}
    if(F.style==Topknot)brush(P,m,k,to,{-.25f,1,0},3.6f,F.wave>.25f?2.0f:1.3f,.45f,seed);
    if(F.style==Pony)tail(P,m,k,{to,{-.34f,1,0},1.0f,1.1f,std::max(5.f,116.9f-F.len),6.4f,6.2f,F.wave>.25f?1.7f:1.1f,112},seed);
    if(F.style==Low)tail(P,m,k,{to,{-1,.15f,0},.65f,.8f,std::max(4.f,106.2f-F.len),1.3f,2.3f,F.wave>.25f?1.5f:1.f,60},seed);
    downy(P,m,k,unit(V3{-.5f,1,0}),seed,140);
}
inline float shorn(const Folk& F,float a,float v,const Person& P){return F.style==Shaved?ease(P.hairline(a)+16,P.hairline(a)-14,v+9*(noise(int(a*900),int(v))-.5f)):0;}
inline V3 greyed(V3 c,float g){float l=.3f*c.x+.59f*c.y+.11f*c.z;return mix(c,V3{150,146,140}+V3{1,1,1}*(.25f*(l-60)),g);}
// ---- what men and women share
template<class Base> struct Villager:Base{
    static inline const Folk* who=nullptr;static inline Tint tint;Folk F=*who;Lot q{F.key};
    Villager(const Carrier& c,const Grid& g):Base(c,g){const bool w=F.sex=='f';auto& P=*this;
        if(F.wear.kind==Headwear::Cloth){F.tufts=0;F.full=std::min(F.full,.45f);if(F.style==Topknot||F.style==Pony)F.style=Low;}   // hair lies flat under a headcloth and is tied low
        P.tone=complexion(F.skin.x?F.skin:tint.skin,q);if(F.dead>0){V3 s=F.skin;P.tone={s,{s.x*.74f,s.y*.68f,s.z*.70f},{s.x*.46f,s.y*.44f,s.z*.48f},.35f,.9f,{7,9,5}};}P.age=.6f*F.age;P.heft=F.heft;P.earAt={0,684,292};P.eyeball=w?808:806;P.frown=(w?.05f:.15f)+.7f*F.stern;P.blush=F.dead>0?0:w?.55f:.35f;P.tie0=F.tie*.72f;P.tie1=F.tie;
        P.orbit={(w?0:3.f)+(w?1.f:7.f)*F.stern,0,0,(w?0:8.f)*F.stern,(w?-1.5f:4.f)+3*F.age,2.2f*F.slant,7*ease(.35f,1,F.age)};
        P.bones={(w?3.f:4.5f)+3.5f*F.cheek+2*F.heft,(w?3.5f:5.f)+4*F.cheek,4.5f+2*q(4),(w?1.f:0.f)+3*F.heft-2*std::max(0.f,F.age-.5f),w?0.f:.08f*(F.jaw-.4f),w?0.f:3*F.jaw};
        P.nose={(w?-1.f:6)+5*F.nose+1.5f*q(5),(w?.92f:1.0f)+.10f*F.nose+.03f*q(6),(w?0.f:2)+4*std::max(0.f,F.nose)*(w?.4f:1.f),.37f,(w?-1.f:1)+q(7),(w?4.f:-1)-3*F.nose-2*F.age,.08f};
        P.chinform={(w?-4.f:6)+6*F.chin,(w?-1.f:4)+4*F.chin,(w?.84f:1.02f)+.16f*(F.jaw-.4f)+.04f*q(8),w?0.f:2.2f,0};P.lipform={F.lip+(w?.08f:-.08f),F.lip+(w?.15f:0.f),w?.18f:0,2.5f*F.curve,w?1.f:2.f};
        P.eyeX=(w?156:151)+1.5f*q(9);P.eyeHalf=(w?91:79)+2*q(10);P.irisSize=w?1.70f:1.34f;P.eyeY=w?593:590;P.lidUp=(w?37:21)*F.eye;P.lidLow=(w?22.f:14.f)*mix(1.f,F.eye,.6f);P.tilt=(w?-4.f:-3.f)-3*F.slant+3*F.age;
        P.mouthHalf=(w?94:105)+12*F.mouth+2*q(11);P.mouthY=901+2*q(12);P.mouthDrop=9*F.curve;P.noseLong=(w?.97f:1.02f)+.05f*F.nose+.04f*F.age;P.noseWide=(w?.85f:1.06f)+.12f*F.nose+.03f*q(13);P.noseOut=(w?.73f:.99f)+.12f*F.nose;P.chinOut=(w?.72f:1.f)+.14f*F.chin;P.cheek=(w?.45f:1.1f)+.4f*F.cheek;P.hollow=(w?.04f:.55f)+1.1f*F.age*(1-F.heft)+.6f*F.dead;P.lipFull=(w?1.f:.85f)+.2f*F.lip-.15f*F.age;
        if(!w){P.browIn=38;P.browOut=256;P.brow=15+6*F.stern;}P.browHairs=w?300:380;P.browInk=mix(w?.72f:.85f,.35f,F.grey);P.beard=F.stubble;P.lashes=w?90:48;
        if constexpr(std::is_same_v<Base,Man>){P.jaw=clampf(1.05f*F.jaw-.32f,-.35f,.9f);P.old=F.age;P.grown=F.beard;P.hang=F.hang;P.reach=F.reach;if(F.reach<1.4f)P.wavy=.5f;P.tache=std::min(1.f,F.tache);P.tacheDrop=F.tacheDrop;P.tacheOut=96+120*std::max(0.f,F.tache-.8f);P.tacheThick=1.05f+1.5f*std::max(0.f,F.tache-.8f);P.tacheCurl=F.tacheDrop<.45f?26.f:0.f;V3 h=greyed(F.hair.x?F.hair:tint.dark,F.grey);P.beardInk=mix(h,V3{150,144,138},.8f*F.grey);{float l=.3f*h.x+.59f*h.y+.11f*h.z,ink=F.ink<0?ease(46,90,l):F.ink;V3 d=h*mix(1.f,std::min(1.f,34.f/std::max(34.f,l)),ink);P.tacheInk=d;if(F.ink>.5f)P.beardInk=d;}P.beardHairs=300;P.tacheHairs=380;P.pepper=.2f*(1-F.grey);}
        V3 lip=mix(P.tone.blood,V3{208,96,86},w?.60f:.25f);P.lipDark=lip*.86f;P.lipLight=lip*1.10f;V3 h=F.hair.x?F.hair:tint.dark;P.scalp=F.style==Shaved?mix(P.tone.base,greyed(h,F.grey),.50f):F.style==Bald||F.style==Pate?P.tone.base*.9f:mix(h,P.tone.deep,.25f);
        P.makeup=F.makeup;P.shadow={186,62,52};if(F.dead>0){P.lipDark=P.tone.blood*.80f;P.lipLight=P.tone.blood;P.makeup=.9f*F.dead;P.shadow=P.tone.deep*.8f;}}
    // Lean faces taper from the cheekbone to the chin; a strong jaw keeps its width.
    float radius(float v)const override{return Base::radius(v)*(1-(F.sex=='f'?.03f:.16f)*std::max(0.f,.62f-F.jaw)*(1-.8f*F.heft)*ease(690,1000,v));}
    // Lines of age and temper, cut into the painted relief in centimetres, so they stay on a light model: forehead, frown, crow's feet, under the eyes, beside nose and mouth.
    float lined(float u,float v)const{const float A=F.age,S=ease(.45f,1.f,F.stern)*(F.sex=='f'?.25f:.8f);float z=0;auto line=[](float d,float w){return expf(-sq(d/w));};
        if(A>.2f)for(int i=0;i<4;i++)z+=.75f*ease(.2f,.9f,A)*line(v-(312+44*i+9*sinf(u*.021f+i*1.9f+q(50))-7*sinf(u*.05f+i)),4.2f)*ease(245,120,u+34*q(51+i));
        z+=std::max(S,.8f*A)*(line(u-21-.05f*(v-512),4.5f)*bell(v-508,30)+.5f*line(u-40-.10f*(v-505),4)*bell(v-498,22));
        float x=u-this->eyeX-this->eyeHalf-10,y=v-this->eyeY;if(A>.3f&&x>-6&&x<70)for(float g:{-.42f,-.06f,.30f,.62f})z+=.55f*A*line(y-4-g*(x+30),3.6f)*ease(-4,14,x)*ease(62,30,x);
        float bag=this->eyeY+this->lidLow+27-.0030f*sq(u-this->eyeX+8);z+=.62f*ease(.15f,.9f,A)*line(v-bag,4.4f)*ease(78,48,fabsf(u-this->eyeX+4));
        z+=1.05f*ease(.12f,.9f,A)*line(u-(82+.60f*(v-790)+.0012f*sq(v-790)),6.0f)*ease(764,800,v)*ease(948,888,v);z+=.8f*ease(.4f,1.f,A)*line(u-(this->mouthHalf+15+.16f*(v-this->mouthY)),5.2f)*ease(this->mouthY+4,this->mouthY+26,v)*ease(this->mouthY+98,this->mouthY+54,v);
        return z;}
    V3 iris()const override{return F.iris;}
    float browLine(float t)const override{float s=F.stern-.3f;return (F.sex=='f'?curve(t,{{0,520},{.25f,508},{.55f,498},{.8f,500},{1,516}}):curve(t,{{0,546},{.2f,528},{.5f,506},{.78f,498},{1,514}}))+s*(F.sex=='f'?16:15)*(1-1.9f*t)+3*q(14);}
    float browThick(float t)const override{return Base::browThick(t)*F.brow;}
    float hairline(float a)const override{if(F.style==Bald||F.style==Pate)return -400;float b=fabsf(a),v=F.sex=='f'?curve(b,{{0,250},{.3f,244},{.6f,254},{.86f,300},{1.05f,400},{1.22f,500},{1.38f,590},{1.5f,680},{1.62f,700},{1.70f,540},{1.80f,500},{1.90f,590},{2.0f,800},{2.35f,880},{2.75f,916},{tau/2,918}}):curve(b,{{0,262},{.3f,250},{.6f,262},{.86f,320},{1.05f,430},{1.22f,520},{1.38f,590},{1.5f,680},{1.62f,705},{1.70f,540},{1.80f,500},{1.90f,590},{2.0f,800},{2.35f,868},{2.75f,900},{tau/2,896}});return v+(8*q(15)-26*F.age*ease(.2f,.7f,b))*ease(1.1f,.6f,b);}
    float relief(float u,float v,float a)const override{return Base::relief(u,v,a)+(F.sex=='f'&&F.age>0?years(*this,u,v,F.age):0);}
    Ink paint(const Spot& s,float a,float v)const override{Ink k=Base::paint(s,a,v);float u=fabsf(sinf(a))*378,f=ease(0,.35f,cosf(a));if(v<1100){if(f>0){float c=lined(u+3*(noise(int(v*.15f),sinf(a)>0?3:4)-.5f),v)*f;k.height-=.060f*c;k.color=mix(k.color,product(k.color,V3{.60f,.45f,.40f}),sat(.72f*c));}
            if(F.style==Pate){float top=fabsf(s.p.z)<4.4f&&s.p.x>-4.6f?1.f:0.f,h=ease(4.7f,4.1f,fabsf(s.p.z))*ease(-5.2f,-4.2f,s.p.x);(void)top;float line=curve(fabsf(a),{{0,262},{.6f,262},{.86f,320},{1.05f,430},{1.2f,560},{1.4f,690},{1.62f,705},{1.70f,540},{1.80f,500},{1.90f,590},{2.0f,800},{2.75f,890},{tau/2,890}}),in=ease(line+14,line-12,v);V3 cool=product(k.color,V3{.80f,.83f,.87f}),dark=this->tone.deep*.45f;k.color=mix(k.color,mix(dark,cool,h),in*mix(.85f,.50f,h));k.rough-=.05f*in*h;}if(F.sex=='f'&&F.age>0)k.color=weathered(*this,k.color,u,v,f,F.age);
            if(F.dead>0){V3 rot=this->tone.deep;k.color=mix(k.color,rot,F.dead*.62f*f*expf(-sq((u-this->eyeX)/100)-sq((v-this->eyeY-8)/58)));k.color=mix(k.color,rot,F.dead*.42f*ease(.52f,.68f,turbulence(s.p*.55f))+F.dead*.30f*f*bell(v-790,70)*bell(u-215,60));}   // dark sockets, blotches, a shadow in the cheek
            if(float w=shorn(F,a,v,*this);w>0){k.color=mix(k.color,this->scalp,w*(.55f+.35f*noise(int(a*2600),int(v*1.7f))));k.rough+=.05f*w;if(F.crop>0){V3 h=greyed(F.hair.x?F.hair:tint.dark,F.grey);k.color=mix(k.color,mix(this->tone.deep,h,.75f),.72f*F.crop*w);ring::Stubble b;b.ink=h;b.length=3.f;b.cell=3.f;b.cover=.95f*F.crop;b.rough=.2f;ring::follicles(k,a*378,v,w*F.crop,b);}}   // crop: hair a few millimetres long, drawn hair by hair
            if(F.freckles>0&&f>0)k.color=mix(k.color,product(k.color,V3{.70f,.50f,.40f}),f*spotted(a*378,v));}return k;}
    // Freckles, one by one: big and small, dark and faint, thick over the nose and the tops of the cheeks, strays up to the temples and down to the jaw.
    float spotted(float u,float v)const{float dark=0,w=fabsf(u);for(int L=0;L<3;L++){const float cell=L==0?17.f:L==1?11.f:7.5f;int cx=int(floorf(u/cell)),cy=int(floorf(v/cell));for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){int id=int(q.h%911)+(cx+i)*131+(cy+j)*7919+L*50021;
        float x=(cx+i+.12f+.76f*noise(id,201))*cell,y=(cy+j+.12f+.76f*noise(id,202))*cell,X=fabsf(x),band=expf(-sq((y-(702+.10f*X))/50))*ease(292,205,X)*(.62f+.38f*bell(X-150,88)),strays=.10f*ease(330,230,X)*ease(470,560,y)*ease(930,850,y);
        if(noise(id,203)>F.freckles*(.80f*band+strays))continue;float r=(L==0?3.1f:L==1?2.2f:1.45f)*(.70f+.60f*noise(id,204)),d=hypotf((u-x)*(1+.25f*(noise(id,205)-.5f)),(v-y)*(1+.25f*(noise(id,206)-.5f)));dark=std::max(dark,(.42f+.55f*noise(id,207))*ease(r*1.25f,r*.55f,d));}}
        return dark*ease(6,16,hypotf((w-this->eyeX)/7.f,(v-this->eyeY)/4.f));}      // none on the eyelids
    // Ears flush in this person's own colour, not in one fixed pink.
    Ink ear(const Spot& s)const{Ink k=ring::flesh(s,this->tone);V3 b=this->tone.base;float x=(s.uv.x-.125f)/.097f,y=(s.uv.y-.881f)/.091f;if(s.area==Ear){V3 red=F.dead>0?this->tone.blood:V3{b.x*.94f,b.y*.70f,b.z*.71f},deep=F.dead>0?this->tone.deep:V3{b.x*.54f,b.y*.33f,b.z*.34f};k.color=mix(k.color,red,.24f+.18f*bell(y+.5f,.5f));k.color=mix(k.color,deep,.50f*bell(x-.16f,.26f)*bell(y-.06f,.27f)+.70f*bell(x-.33f,.13f)*bell(y-.08f,.13f));}return k;}
    void hair(Model& m,const Skull& k,int cut)const{int seed=1000+int(q.h%50000);Folk f=F;if(cut){f.hat=2;f.tufts=0;f.buns=0;f.full=std::min(f.full,.35f);if(f.style==Topknot||f.style==Pony)f.style=Low;}coiffure(*this,m,k,f,q,seed,this->loose);}
};
template<class Head,class Build> int villager(const Folk& F,const Tint& t,char** argv,Build build)try{
    Detail=F.fine?1.f:.42f;Silk=1.f;Head::who=&F;                                                  // fine: the leading cast, every row and hair kept
    Head::who=&F;Head::tint=t;fs::path out=argv[2],human=out/"resource/native_human",shapes=out/"shapes";fs::create_directories(human/"tex");fs::create_directories(shapes);int size=std::stoi(argv[3]);
    Carrier rig(argv[1]);Grid flesh=sculpt(rig,build);tick("body");Head head(rig,flesh);const string stem=string(F.key)+"_modelled_portrait_face";
    for(int cut=0;cut<(F.hat?2:1);cut++){Model m;head.loose={0,0};head.sheets.clear();head.skin(m);unsigned skin=m.count();Skull skull(m,skin);head.features(m);unsigned whisk=m.count();head.hairs(m);{V3 h=greyed(F.hair.x?F.hair:t.dark,F.grey);float l=.3f*h.x+.59f*h.y+.11f*h.z,ink=F.ink<0?ease(46,90,l):F.ink;for(unsigned i=whisk;i<m.count();i++)for(int e=0;e<3;e++)m.mesh.v[i].c[e]*=mix(1.f,std::min(1.f,34.f/std::max(34.f,l)),ink);}head.ears(m);const unsigned mane=m.count();head.hair(m,skull,cut);const unsigned bald=m.count();studio::Bind::handedness(m.mesh);
    // the head sits half a centimetre lower than it was sculpted, or the neck shows too long above a collar; `neck` lowers it further. Shoulders and the ends of long hair stay.
    for(auto& v:m.mesh.v)v.p.y-=(.5f+F.neck)*ease(96.6f,101.0f,v.p.y);
    head.bind(m);tick("shape and hair");
    if(!cut&&F.wear.kind!=Headwear::None){auto body=m.pose({});Mesh hair=settled(body,head.loose),bare=body;bare.s.resize(1);Tied(hair,bare,F.wear).write(rig,human,string(F.key)+"_modelled"+(F.wear.kind==Headwear::Band?"_hachimaki":"_headcloth"),std::min(size,512));tick("headwear");}
    if(size&&!cut){auto maps=skinMaps(size);auto posed=m.pose({});Bvh solid(settled(posed,head.loose));auto ao=skylight(posed,solid,4.f);Wic io;
        if(head.measuredPortrait && size==4096){
            bakePhotoreal4KHeadMaps(maps,posed,m.links,ao,head);
        }else{ bake(maps,posed,0,m.links,ao,[&](const Spot& s){return s.area==Ear||s.area==EarBack?head.ear(s):head.paint(s,(s.uv.x-.5f)/.153f,s.uv.y*2048);});bake(maps,posed,2,m.links,{},[&](const Spot& s){return head.fitting(s);});}writeSkin(io,maps,(human/"tex"/(stem+"_skin")).string());
        V3 h0=greyed(F.hair.x?F.hair:t.dark,F.grey),h1=greyed(F.hair.x?F.hair*1.5f+V3{26,22,20}:t.light,F.grey);h0=h0*.85f+V3{8,7,7};Maps h(size);parallel(size,[&](int y){for(int x=0;x<size;x++){XY uv{(x+.5f)/size,(y+.5f)/size};auto k=strand(uv,h0,h1),q=strand({uv.x+1.f/size,uv.y},h0,h1);h.pixel(x,y,k.color,k.rough,(k.height-q.height)*15*(size/1024.f));}},12);h.writeSet(io,(human/"tex"/(stem+"_hair")).string());}
    tick("maps");joints(m.mesh);light(m,.8f,.78f,head.loose);
    {V3 h=greyed(F.hair.x?F.hair:t.dark,F.grey);float pale=ease(70,185,.3f*h.x+.59f*h.y+.11f*h.z);if(pale>0)for(unsigned i=mane;i<bald;i++)for(float& c:m.mesh.v[i].c)c=powf(std::max(c,.001f),1-.58f*pale);}   // light passes through pale hair: its shadows are shallow
    auto facing=[&](const char* w){if(!getenv("WINDLOG"))return;for(int g:{0,2}){int out=0,all=0;auto& x=m.mesh.s[g].idx;for(size_t t=0;t<x.size();t+=3){V3 a=m.mesh.v[x[t]].p,b=m.mesh.v[x[t+1]].p,c=m.mesh.v[x[t+2]].p,k=(a+b+c)*(1/3.f);if(k.x<3.2f||k.y<101||k.y>113||std::fabs(k.z)>4)continue;all++;out+=cross(b-a,c-a).x>0;}printf("%s part %d: %d of %d in front face out\n",w,g,out,all);}};
    if constexpr(requires{head.dye(m,mane,bald);})head.dye(m,mane,bald);facing("before thin");if(!F.fine)thin(m,head);facing("after thin");const string name=stem+(cut?"_hat":"");traveler::model(m,human,name);tick("light");traveler::shapes(m,shapes/name);if constexpr(requires{head.marks(shapes,1.f);})if(!cut)head.marks(shapes/(stem+"_tie.txt"),.5f+F.neck);tick("save");size_t n[3];for(int i=0;i<3;i++)n[i]=m.mesh.s[i].idx.size()/3;printf("%s points %u triangles %zu+%zu+%zu\n",F.key,m.count(),n[0],n[1],n[2]);}return 0;
}catch(const std::exception& e){fprintf(stderr,"%s %s\n",F.key,e.what());return 2;}
}
