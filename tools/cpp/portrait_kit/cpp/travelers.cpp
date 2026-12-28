// The eight Travelers, made like everybody else, at full detail.   travelers <carrier folder/> <output> <map size or 0> <name>      travelers list
// Their accessories (headbands, ties, bow, glasses) are their own old ones: accessory.cpp lifts them out of the former heads and refits them.
#include "villager.h"
#include "portrait_skin_extractor.h"
#include "nose_bridge.h"
#include "FourMalePresets.h"
#include "direct_targets.h"
namespace ring {
inline const vector<Folk> travelers{
 {.key="trav_natsuko",.sex='f',.style=Pony,.front=Sweep,.jaw=.35f,.brow=1.45f,.stern=.62f,.eye=1.02f,.nose=.05f,.mouth=.15f,.curve=-.35f,.chin=.15f,.cheek=.25f,.freckles=.45f,.len=88,.wave=.3f,.full=1.05f,.locks=1.15f,.iris={150,62,30},.hair={50,37,29},.skin={194,136,104},.tie={196,28,24},.hat=1,.fine=1,.neck=1.20f},
 {.key="trav_rensei",.style=Topknot,.front=Middle,.jaw=.08f,.brow=.6f,.stern=.05f,.eye=1.24f,.slant=-.3f,.nose=-.6f,.mouth=-.5f,.curve=-.35f,.chin=-.4f,.lip=-.1f,.ink=0,.len=101.4f,.wave=.3f,.full=1.3f,.iris={64,134,196},.hair={206,210,222},.skin={224,190,172},.tie={150,46,40},.hat=1,.fine=1,.neck=0.40f},
 {.key="trav_gendo",.style=Mop_,.front=Sweep,.jaw=.2f,.brow=1.15f,.stern=.95f,.eye=1.0f,.slant=.3f,.nose=-.1f,.mouth=-.2f,.curve=-.8f,.len=104.9f,.wave=.34f,.full=1.45f,.tufts=.35f,.iris={66,146,76},.hair={34,44,40},.skin={214,178,152},.hat=1,.fine=1,.neck=0.45f},
 {.key="trav_shizue",.sex='f',.style=Bob,.front=Full,.jaw=.2f,.brow=.9f,.stern=.15f,.eye=1.08f,.nose=-.35f,.mouth=.25f,.curve=.6f,.chin=-.2f,.lip=.05f,.makeup=.12f,.len=100.6f,.wave=.07f,.locks=.5f,.iris={228,128,28},.hair={62,41,32},.skin={228,184,160},.hat=1,.fine=1},
 {.key="trav_haruki",.style=Mop_,.front=Sweep,.jaw=.12f,.brow=.8f,.stern=0,.eye=1.24f,.slant=-.45f,.nose=-.45f,.mouth=-.35f,.curve=-.45f,.chin=-.3f,.len=104.7f,.wave=.42f,.full=1.55f,.tufts=.5f,.iris={176,86,40},.hair={150,102,68},.skin={212,166,137},.hat=1,.fine=1,.neck=0.05f},
 {.key="trav_mitsue",.sex='f',.style=Long,.front=Side_,.jaw=.25f,.brow=1.05f,.stern=.85f,.eye=.98f,.slant=.5f,.nose=0,.mouth=.55f,.curve=.95f,.chin=.1f,.cheek=.3f,.makeup=1.0f,.len=88,.wave=.03f,.full=1.05f,.iris={206,26,22},.hair={24,33,37},.skin={226,192,174},.hat=1,.fine=1,.neck=0.15f},
 {.key="trav_tamotsu",.style=Topknot,.front=Loose,.age=.55f,.heft=.12f,.jaw=.75f,.brow=1.5f,.stern=.35f,.eye=.85f,.nose=1.15f,.mouth=.45f,.curve=.55f,.chin=.4f,.cheek=.5f,.beard=1.25f,.hang=48,.reach=1.4f,.tache=1,.tacheDrop=.35f,.len=99,.wave=.35f,.full=1.05f,.iris={92,58,36},.hair={66,43,28},.skin={208,140,104},.tie={196,146,60},.hat=1,.fine=1,.neck=.55f},
 {.key="trav_sayo",.sex='f',.style=Long,.front=Full,.jaw=.2f,.brow=.95f,.stern=.05f,.eye=1.05f,.slant=-.2f,.nose=-.3f,.mouth=.3f,.curve=.55f,.chin=-.15f,.freckles=1.0f,.len=84,.wave=.22f,.full=1.05f,.iris={150,96,50},.hair={62,41,26},.skin={202,152,120},.hat=1,.fine=1,.neck=0.10f},
};
template<class Base> struct Traveler:Villager<Base>{
    const string name=this->F.key;
    Traveler(const Carrier& c,const Grid& g):Villager<Base>(c,g){identify();if constexpr(std::is_same_v<Base,Man>)if(name=="trav_tamotsu"){this->tacheThick=2.3f;this->tacheHairs=290;this->tacheOut=141;this->tacheDrop=.30f;this->tacheCurl=17;this->beardHairs=360;this->pepper=.30f;}}
#include "identity.h"
    // ---- hair, each after their own portrait. With a hat on, everybody's lies flat in the common way.
    // Locks from the crown over the skull and down to height y; az 0 is the front, 3.14 the back. bulge: how far they stand out from the cheek; curl: ends out (+) or under (-).
    struct Hang{float from=1,to=3.26f,y=98;int count=11;float lift=.4f,bulge=.3f,curl=0,wave=0,root=.72f,vary=.5f,open=.62f;};
    void hang(Model& m,const Skull& k,const Hang& H,int& seed,float left=1,float right=1)const{
        for(int L=0;L<3;L++)for(float s:{-1.f,1.f}){if((s<0?left:right)<=0)continue;const int N=L==2?H.count*3/2:H.count;for(int n=0;n<N;n++){float q=clampf((n+.5f*(L%2)+.9f*(noise(seed,3)-.5f))/(N-.5f),0,1),az=mix(H.from,H.to,q);V3 a=unit(V3{mix(H.open,-.62f,powf(q,.8f)),1,s*(.03f+.05f*L)});Fall f;f.way={a,unit(V3{a.x*.6f+.45f*cosf(az),.75f,s*(.35f+.45f*sinf(az))}),around_(s*az,-.02f)};
            f.y=H.y+H.vary*(noise(seed,1)*2-1);f.flare=H.curl*(.7f+.6f*noise(seed,2));f.tuck=-H.bulge;f.lift=H.lift+.20f*L+.12f*noise(seed,5);f.root=H.root*(L==0?1.5f:L==1?1.05f:.42f);f.w=.12f;f.shade=(L==0?.84f:.90f)+.13f*noise(seed,4);if(L==2)f.y+=1.6f*H.vary*(noise(seed,6)-.35f);f.wave=H.wave;fall(m,k,f,seed);}}
        for(int n=0;n<5;n++){float z=.05f*(n-2);Fall f;f.way={unit(V3{.10f,1,z}),unit(V3{-.45f,1,z*1.6f}),unit(V3{-1,.35f,z*1.4f}),around_(3.14159f-z*1.5f,-.02f)};f.y=H.y+H.vary*(noise(seed,1)*2-1);f.flare=H.curl;f.tuck=-H.bulge;f.lift=H.lift+.30f;f.root=H.root*.9f;f.w=.12f;f.shade=.88f+.2f*noise(seed,4);f.wave=H.wave;fall(m,k,f,seed);}}
    void points(Model& m,const Skull& k,std::initializer_list<Point> list,int& seed,float h=.34f,V3 crown={.10f,1,0})const{for(auto& p:list)this->shock(m,k,unit(crown),p.a,p.tip,p.root,.12f,p.strands,p.q0,h+.12f*noise(seed,150),p.flick,.05f*(noise(seed,151)-.5f),seed,.88f+.18f*noise(seed,152),p.drift,.5f);}
    mutable V3 tieAt{},tieUp{};mutable float tieR=0;void tie(V3 at,V3 up,float r)const{tieAt=at;tieUp=unit(up);tieR=r;}
    void marks(const fs::path& f,float drop)const{if(tieR<=0)return;std::ofstream o(f);o<<tieAt.x<<' '<<tieAt.y-drop<<' '<<tieAt.z<<' '<<tieUp.x<<' '<<tieUp.y<<' '<<tieUp.z<<' '<<tieR<<'\n';}
    // Cross the part on the sculpted scalp, using the same ray surface as
    // the longer locks. The part in this groom runs along Z = 0.
    void buildPartedCrownRootFillGuides(Model& m,const Skull& k,int& seed)const{
        // Stay within the 4-7 mm depth of this groom, including at the whorl.
        float partVolumeLift=std::min(.60f,100*hero.hair.partVolumeLift);
        for(int i=0;i<4;++i){
            float t=.12f+.73f*i/3.f,side=i%2?-1.f:1.f;
            V3 front=this->seat(this->at(0,this->hairline(0)));
            V3 anchor=k.on(slerp(k.dir(front),unit(V3{.03f,1,0}),.038f+.95f*t*t));
            V3 root=k.dir(anchor+V3{0,0,-side*.35f});
            V3 toward=unit(V3{mix(1.02f,.15f,t),.78f,side*(.88f+.09f*noise(seed,3))});
            for(int j=0;j<7;++j){
                int id=seed++;
                float spread=(j-3)*.082f, length=.78f+.21f*noise(id,1);
                auto strand=[&](float u){
                    float q=u*length;
                    V3 d=slerp(root,toward,q)+V3{0,0,side*.058f*(noise(id,8)-.5f)*(1-u)};
                    d=unit(d+V3{1,-root.x/root.y,0}*(spread*(1-.78f*u)/7.f));
                    float arch=partVolumeLift*(.65f+.30f*noise(id,2))*sinf(3.14159f*powf(u,.67f));
                    return k.on(d,arch+mix(-.14f,.19f,u));
                };
                lock(m,strand,[](float u){return .067f*mix(.07f,1.f,ease(0,.23f,u))*mix(1.f,.035f,ease(.43f,1.f,u));},
                     unit(root+toward),.57f,id,.93f+.18f*noise(id,4),18,5);
            }
        }
    }
    // A single arching lock that stands off the crown
    void arch(Model& m,const Skull& k,V3 from,V3 way,float length,float rise,float half,int& seed)const{V3 b=k.on(unit(from),-.05f),u=unit(from),w=unit(way);swath(m,[&](float t){return b+u*(rise*sinf(2.35f*t))+w*(length*t*t*.75f+length*.25f*t);},unit(u+w*.4f),half,seed++,1.f);}
    // A bound tail that rises and falls in waves
    void plume(Model& m,const Skull& k,V3 to,V3 up,float radius,float rise,float back,float length,float spread,float wave,int count,float side,int& seed)const{V3 K=k.on(to,.02f);up=unit(up);tie(K+up*.55f,up,radius);V3 ax{0,0,1},ay=unit(cross(up,ax));
        for(int n=0;n<count;n++){float r=sqrtf((n+.5f)/count),b=n*2.399963f;V3 rad=ax*cosf(b)+ay*sinf(b);float L=length*(1-.22f*r*noise(n,63)-.10f*noise(n,64));V3 p0=K+rad*(radius*.60f*r)-up*.2f,p1=K+up*rise+rad*(radius*1.1f*r),p2=K+V3{-back,.10f*rise-.30f*L,side*.6f}+rad*(2.2f*r*spread),p3=K+V3{-back*.75f,-L,side}+ax*(rad.z*1.6f*r*spread)+V3{rad.x*1.2f*r,0,0};
            auto path=[&](float t){float c=1-t;V3 p=p0*(c*c*c)+p1*(3*c*c*t)+p2*(3*c*t*t)+p3*(t*t*t);return p+V3{sinf(t*9.f+.8f*noise(n,66)),0,cosf(t*8.f+1.2f*noise(n,67))}*(wave*t*t);};clump(m,path,unit(rad+V3{-.3f,.2f,0}),.46f,.12f,9,seed,.92f,.30f,18);}}
    void hair(Model& m,const Skull& k,int cut)const{if(cut){Villager<Base>::hair(m,k,cut);return;}int seed=1000+int(this->q.h%50000);const Folk& F=this->F;const Person& P=*this;auto& q=this->q;
        if(name=="trav_natsuko"){V3 to=k.dir({-3.4f,117.f,0});capped(P,m,k,to,.8f);drawn(P,m,k,to,1,seed,350,0,.05f,.3f,.12f);
            points(m,k,{{-.30f,452,.60f,.30f,.05f,.18f,16},{-.18f,470,.68f,.44f,.10f,.12f,16},{-.05f,505,.72f,.56f,.22f,.10f,18},{.08f,560,.92f,.70f,.40f,.08f,18},{.25f,670,.90f,.70f,.62f,.10f,18},{.38f,700,.80f,.62f,.85f,.14f,16}},seed,.42f,{.25f,1,-.05f});
            sidelocks(P,m,k,{{1.22f,4.9f,3.4f,12.f,.24f,.07f,10}},seed,1,.9f);plume(m,k,to,{-.50f,1,0},1.15f,5.8f,10.2f,27,1.30f,1.5f,64,-1.2f,seed);downy(P,m,k,to,seed,140);return;}
        if(characterPreset(name).topknot==RokuganKit::Unified::TopknotStyle::HighRedCordPlume){
            V3 to=unit(V3{-.15f,1.15f,0});
            capped(P,m,k,to,.95f);
            drawn(P,m,k,to,1.2f,seed,490,0,.05f,.18f,.11f);
            if(man.hair.keepLowerNapeLoose){
                for(float side:{-1.f,1.f})for(int j=0;j<22;j++){
                    float t=(j+.5f)/22,az=side*mix(1.6f,3.17f,t);
                    Fall f; f.way={around_(az,.10f),around_(az,-.14f),around_(az,-.35f)};
                    f.y=102.4f-1.55f*t+.85f*noise(seed,12);f.flare=-.42f;f.tuck=.11f;
                    f.lift=.24f;f.root=.35f;f.w=.09f;f.shade=.96f;fall(m,k,f,seed);
                }
            }
            tie(k.on(to,.95f),{-.05f,1,0},.62f);for(int n=0;n<30;n++){float r=sqrtf((n+.5f)/30),b=n*2.399963f;V3 K=k.on(to,1.3f),o{cosf(b),0,sinf(b)};float L=4.5f*(1-.2f*noise(n,63)),lean=1.3f+1.8f*r;V3 e=K+V3{o.x*lean*1.25f-1.15f,L*(1-.62f*r*(.6f+.4f*o.z)),o.z*lean*1.5f+1.1f};auto path=[&](float t){return mix(K+o*(.36f*r)-V3{0,.5f,0},e,t)+V3{0,1.25f*sinf(t*2.7f)*r,0};};clump(m,path,unit(o+V3{0,.5f,0}),.34f,.10f,8,seed,.98f,.25f,14);}downy(P,m,k,to,seed,120);return;}
        if(name=="trav_gendo"||name=="trav_haruki"){
            const bool loose=name=="trav_haruki";
            const auto& h=man.hair;
            V3 to=unit(V3{-.88f,.55f,0});
            capped(P,m,k,to,1);
            drawn(P,m,k,to,1.65f,seed,420,.10f,.24f,.04f,.135f);
            for(float side:{-1.f,1.f})for(int j=0;j<34;j++){
                float t=(j+.5f)/34.f;
                float az=side*mix(1.13f,3.24f,t);
                Fall f;f.way={unit(V3{.23f-.66f*t,1,side*.14f}),around_(az*.84f,.55f),around_(az,.0f)};
                f.y=106.7f-(loose?4.5f:5.45f)*ease(.05f,.76f,t)+1.46f*noise(seed,11);
                f.flare=.06f+.13f*noise(seed,6);f.tuck=.13f;f.lift=.50f+.23f*noise(seed,4);
                f.wave=h.waveAmp*100;f.root=.48f;f.w=.10f;f.shade=.87f+.24f*noise(seed,2);
                fall(m,k,f,seed);
            }
            for(float side:{-1.f,1.f})for(int j=0;j<32;j++){
                float t=(j+.2f)/32.f;
                float a=side*t*1.05f+h.partingX*9.f*(1-t);
                V3 d=P.rooted(k,a,4-10*noise(j,7)),end=unit(V3{-.67f,.4f,side*(.55f+.65f*t)});
                int id=seed; float lift=h.partVolumeLift*100*(.79f+.54f*noise(id,5));
                auto path=[&](float u){
                    V3 v=unit(slerp(d,end,u)+V3{0,.26f,side*(.28f+.07f*sinf(9*u+id))}*sinf(u*3.14159f));
                    return k.on(v,.04f+lift*sinf(3.14f*powf(u,.58f))+.30f*u);
                };
                clump(m,path,k.dir(path(.38f)),.42f,.10f,8,seed,.84f+.28f*noise(id,7),.21f,17);
            }
            downy(P,m,k,to,seed,135);
            return;
        }
        if(name=="trav_shizue"){
            this->cap(m,k,unit(V3{-.25f,1,0}),1);
            hang(m,k,{1.01f,3.26f,100.9f,14,.45f,.46f,-.64f,.09f,.72f,.4f,.56f},seed);
            for(float side:{-1.f,1.f})for(int i=0;i<11;++i){
                float t=(i+.4f)/11;
                Fall f;
                f.way={unit(V3{mix(1.16f,.07f,t),1,side*(.006f+.016f*noise(seed,6))}),
                       unit(V3{mix(1.06f,.52f,t),.80f,side*mix(.31f,.59f,t)}),
                       unit(V3{mix(.83f,.31f,t),.34f,side*mix(.70f,.92f,t)}),
                       around_(side*mix(.91f,1.49f,t),.02f)};
                f.y=101.2f+.40f*noise(seed,6); f.flare=-.46f; f.tuck=-.34f;
                f.lift=.49f+.08f*noise(seed,3);f.root=.28f;f.w=.085f;f.shade=.91f+.14f*noise(seed,4);
                fall(m,k,f,seed);
            }
            buildPartedCrownRootFillGuides(m,k,seed);return;
        }
        if(name=="trav_mitsue" || name=="trav_sayo"){
            const bool half=name=="trav_sayo";
            auto h=hero.hair;
            V3 to=unit(V3{h.ponytailTiePos.z,h.ponytailTiePos.y,0});
            capped(P,m,k,to,.85f);
            if(half)hang(m,k,{1.74f,3.26f,85.9f,14,.26f,.24f,.48f,.18f,.72f,1.2f,-.20f},seed);
            drawn(P,m,k,to,half?1.f:.85f,seed,460,0,half?.11f:.04f,.18f,.11f);
            downy(P,m,k,to,seed,192);
            if(!half){
                for(int j=0;j<196;j++){
                    int id=seed++;
                    float a=2.32f*((j+.35f)/196-.5f);
                    float hair=this->hairline(a)+7+19*noise(id,13);
                    float side=a>0?1.f:-1.f;
                    auto strand=[&](float u){
                        float az=a+side*.085f*u+.007f*sinf(5*u+id);
                        V3 root=k.dir(P.seat(P.at(az,hair-88*u)));
                        return k.on(root,mix(-.035f,.32f,u)+.026f*sinf(3.14f*u));
                    };
                    lock(m,strand,[](float t){return .016f*ease(0,.19f,t)*ease(1,.6f,t)+.001f;},
                        k.dir(strand(.32f)),.55f,id,1.05f+.35f*noise(id,2),9,4);
                }
            }
            plume(m,k,to,half?V3{-.82f,.58f,0}:V3{-.97f,.2f,0},half?.70f:1.04f,
                half?2.83f:1.96f,half?4.5f:4.15f,half?23.6f:26.6f,half?1.24f:1.02f,
                100*h.waveAmp,half?54:72,0,seed);return;
        }
        if(characterPreset(name).topknot!=RokuganKit::Unified::TopknotStyle::GoldCuffFoldedLoop) return;
        // Tamotsu: combed back into a high knot whose end falls over, a few locks that got away
        V3 to=k.dir({-3.0f,117.4f,0});capped(P,m,k,to,.8f);drawn(P,m,k,to,1.15f,seed,360,0,.05f,.3f,.13f);V3 K=k.on(to,1.1f),u=unit(V3{-.10f,1,0});tie(K-u*.15f,u,.60f);
        for(int n=0;n<48;n++){
            float r=sqrtf((n+.5f)/48),b=n*2.399963f;
            V3 o{cosf(b),0,sinf(b)};
            auto path=[&](float t){
                float a=t*3.14159f;
                // Forward is X. Use separate outgoing and returning arcs.
                // Both ends tuck into the cuff, with the folded end aft.
                float loop=sinf(a), bend=sinf(2*a);
                float radial=(.49f+.65f*loop)*r*(1-.25f*t);
                return K+o*radial+V3{-4.2f*loop+.76f*bend,
                    -.35f+3.4f*loop+.93f*bend+.36f*r*sinf(b)*loop,0};
            };
            clump(m,path,unit(o+V3{0,.45f,0}),.33f,.12f,9,seed,.92f,.30f,26);
        }
        points(m,k,{{.43f,704,.32f,.51f,.55f,.09f,4}},seed,.48f,{.62f,1,.22f});
        sidelocks(P,m,k,{{1.30f,4.6f,2.2f,7.f,.27f,.08f,9}},seed,1,.95f);
        downy(P,m,k,to,seed,102);
    }
    // Recess the opaque cap so its straight edge cannot hide the root fade.
    float capEdge(float a)const override{
        if(!camera.radius||hero.hair.hasFrontBangs)return 0;
        return -(31.f+5*sinf(28*a)+3*sinf(81*a))*ease(1.46f,1.02f,fabsf(a));
    }
    Ink paint(const Spot& s,float a,float v)const override{Spot skin=s;
        if(camera.radius && v>710 && v<846 && fabsf(a)<.42f){
            float wing=bell(fabsf(sinf(a)*378)-45,44)*bell(v-790,32);
            skin.ao=mix(s.ao,1.f,.40f*wing);
        }
        Ink k=Villager<Base>::paint(skin,a,v);const float f=ease(0,.35f,cosf(a)),u=sinf(a)*378;if(f<=0||v>1100)return k;portraitInk(k,u,v);surface(k,s,u,v);
        if(camera.radius && !hero.hair.hasFrontBangs && fabsf(a)<.88f){
            float gap=(v-this->hairline(a))*this->sy;
            float edge=ease(.88f,.38f,fabsf(a));
            float grain=.036f*sinf(113*a)+.032f*sinf(49*a)+.045f*(noise(int(4000*(a+1)))-.5f);
            k.color=mix(k.color,this->F.hair,.55f*edge*ease(.60f,-.60f,gap+grain));
        }
        if(name=="trav_tamotsu"){V3 red{214,92,72};k.color=mix(k.color,red,.50f*expf(-sq(u/58)-sq((v-735)/62))+.20f*expf(-sq((fabsf(u)-190)/80)-sq((v-760)/60)));}
        if(name=="trav_shizue"||name=="trav_sayo")k.color=mix(k.color,V3{230,128,112},.16f*expf(-sq((fabsf(u)-196)/70)-sq((v-745)/48)));
        return k;}
    // Haruki's hair is dark, with one light side on top
    void dye(Model& m,unsigned from,unsigned to)const{if(name!="trav_haruki")return;for(unsigned i=from;i<to;i++){V3 p=m.mesh.v[i].p;float lit=ease(-1.0f,2.6f,p.z+.9f*sinf(p.x*1.9f+p.y*.7f)+.35f*(p.y-112.5f))*ease(108.f,112.f,p.y+.6f*sinf(p.x*3.f));V3 dark{.36f,.29f,.33f};for(int e=0;e<3;e++)m.mesh.v[i].c[e]*=mix(e==0?dark.x:e==1?dark.y:dark.z,1.f,lit);}}
};
}
using namespace ring;
int main(int c,char** v){
    if(c==2){for(auto& f:travelers)printf("%s %s\n",f.key,f.sex=='f'?"shared_female.mdl":"shared_male.mdl");return 0;}if(c!=5)return 2;
    for(auto& f:travelers)if(string(v[4])==f.key){Tint t{f.skin,f.hair,f.hair*1.4f};
        auto man=[&](Clay& m,Clay& r){athlete(m,r,.55f+.5f*f.heft);};auto woman=[&](Clay& m,Clay& r){sportswoman(m,r,0);r.f+=.34f*ease(69,75,m.q.y)*ease(95,90,m.q.y);};
        return f.sex=='f'?villager<Traveler<Woman>>(f,t,v,woman):villager<Traveler<Man>>(f,t,v,man);}
    fprintf(stderr,"no such Traveler %s\n",v[4]);return 3;}

