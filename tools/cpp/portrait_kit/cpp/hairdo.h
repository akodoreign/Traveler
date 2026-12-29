// Ways of wearing hair, shared by everyone: drawn back, bound in a tail or a bun, cut in a mop, or falling free. And moustaches, beards and age.
#pragma once
#include "person.h"
namespace ring {
// Everything combed from the hairline to one place on the head. part: how far the front opens at the parting; puff: fullness over the ears.
// A place low behind the head is reached over the crown, never the short way under the face.
inline V3 over(V3 a,V3 b,float q,float front){V3 M=unit(unit(a+b)*.55f+V3{-.18f,1.05f*front+.12f,0});return slerp(slerp(a,M,q),slerp(M,b,q),q);}
inline void capped(const Person& P,Model& m,const Skull& k,V3 to,float thick){P.cap(m,k,to.y>.35f?to:unit(V3{-.62f,.80f,to.z*.4f}),thick);}
inline void drawn(const Person& P,Model& m,const Skull& k,V3 to,float lift,int& seed,int count=360,float part=0,float puff=0,float ear=.24f,float w0=.10f){
    if(Detail<1){count=int(count*.70f);w0*=1.22f;}
    if(to.y<=.35f){count=count*8/5;w0*=.72f;}const float broad=1+.75f*Silk;if(Silk>0)count=int(count*.80f);
    for(int n=0;n<count;n++){int id=seed++;float a=(n+.8f*noise(n,2))/count*tau-3.14159f;V3 d0=P.rooted(k,a,3-6*noise(n,9)),d1=to;float lead=std::max(noise(n,3)<.7f?0.f:.32f*noise(n,4),ear*bell(fabsf(a)-1.68f,.16f)),w=w0+(to.y>.35f?.15f:.10f)*noise(n,5),h=.15f+.20f*noise(n,6),pt=ease(.9f,.05f,fabsf(a))*sign(a)*part;V3 side=unit(cross(d0,d1));if(to.y<=.35f)side=unit(cross(d0,V3{-.3f,1,0}));float front=ease(1.75f,.25f,fabsf(a)),full=puff*bell(fabsf(a)-1.25f,.75f);
        auto path=[&](float t){float q=mix(lead,.985f,t);V3 d=unit((to.y>.35f?slerp(d0,d1,q):over(d0,d1,q,front))+V3{0,0,1}*(pt*(to.y>.35f?sinf(q*3.14159f):bell(q-.12f,.13f)))+side*(.05f*(noise(n,7)-.5f)*sinf(q*3.14159f))+V3{0,-1,0}*(full*.16f*sinf(q*3.14159f)));V3 at0=k.on(d,0);const V3 ear0=P.seat({0,P.earAt.y,P.earAt.z});float by=1-.92f*bell(hypotf(at0.x-ear0.x,at0.y-ear0.y),1.5f);   // under the ear the hair lies flat, so none comes out through it
            return k.on(d,(.03f*by+(h*ease(0,.22f,t)+.09f*t+full*sinf(q*3.14159f))*by)*lift);};
        lock(m,path,[&](float t){return broad*w*curve(t,{{0,.10f},{.10f,.62f},{.35f,1},{.75f,.85f},{1,.50f}});},k.dir(path(.4f)),mix(.55f,.36f,Silk),id,.70f+.42f*noise(n,8),14,6);}
}
// Fine new hair along the front edge, so no forehead ends in a line.
inline void downy(const Person& P,Model& m,const Skull& k,V3 to,int& seed,int count=220,float span=2.6f){
    for(int n=0;n<count;n++){float a=(noise(n,21)-.5f)*span;V3 d0=P.rooted(k,a,3+20*sq(noise(n,22))),s=unit(cross(d0,to));auto path=[&](float t){V3 d=unit(slerp(d0,to,t*.45f)+s*(.09f*(noise(n,23)-.5f)*t));return k.on(d,.02f+.30f*sinf(t*2.4f)*noise(n,24)+.12f*t);};lock(m,path,[&](float t){return (.011f+.012f*noise(n,26))*(1.05f-t);},d0,1,seed++,1.f,8,3);}
}
// A bound tail that leaves the head along `up`, turns over and falls.
struct Tail{V3 to,up;float radius=.8f,bind=1.f,length=15,arch=3.4f,back=4.3f,spread=1;int count=96;};
inline void tail(const Person& P,Model& m,const Skull& k,const Tail& T,int& seed){
    V3 up=unit(T.up),K=k.on(T.to,.02f);P.cord(m,K+up*.12f,up,T.radius,T.bind,std::max(4,int(T.bind*5)));V3 ax{0,0,1},ay=unit(cross(up,ax));
    for(int n=0;n<T.count;n++){float r=sqrtf((n+.5f)/T.count),b=n*2.399963f;V3 rad=ax*cosf(b)+ay*sinf(b);float L=T.length*(1-.20f*r*noise(n,63)-.13f*noise(n,64));V3 p0=K+rad*(T.radius*.76f*r)-up*.2f,p1=K+up*T.arch+V3{0,.33f*T.arch*std::max(0.f,up.y),0}+rad*(T.radius*.95f*r),p2=K+V3{-T.back,-.33f*L,0}+rad*(2.4f*r*T.spread),p3=K+V3{-T.back*.65f-.8f*noise(n,65),-L,0}+ax*(rad.z*1.2f*r*T.spread+.5f*(noise(n,66)-.5f))+V3{rad.x*.8f*r,0,0};
        auto path=[&](float t){float c=1-t;return p0*(c*c*c)+p1*(3*c*c*t)+p2*(3*c*t*t)+p3*(t*t*t);};clump(m,path,unit(rad+V3{-.3f,0,0}),.26f,.125f,7,seed,.95f,.30f,18);}
}
// A coiled bun: a twisted rope of hair wound round itself, with a tie at its foot.
inline void bun(const Person& P,Model& m,const Skull& k,V3 to,float R,int& seed,float loose=0){
    V3 out=unit(to),K=k.on(out,.0f);V3 ref=fabsf(out.y)<.9f?V3{0,1,0}:V3{0,0,1},ax=unit(cross(ref,out)),ay=cross(out,ax);P.cord(m,K+out*.05f,out,R*.62f,.45f,3);V3 C=K+out*(R*.72f);
    unsigned first=m.count();for(int j=0;j<=16;j++)for(int i=0;i<=28;i++){float b=tau*i/28,q=3.14159f*j/16;m.vertex(C+ax*(R*.80f*sinf(q)*cosf(b))+ay*(R*.80f*sinf(q)*sinf(b))+out*(R*.66f*cosf(q)),{.05f+.9f*i/28,.05f+.9f*j/16},{Hair},{},{.42f,.42f,.42f});}m.grid(1,first,28,16,true);
    for(int turn=0;turn<3;turn++){float M=R*(.74f-.27f*turn),r0=R*(.36f-.035f*turn),z=R*(-.12f+.34f*turn);int N=30-6*turn;for(int n=0;n<N;n++){float f0=tau*n/N,far=.86f+.18f*noise(seed,5);auto path=[&](float t){float th=tau*(1.12f*t+.31f*turn),ph=f0+2.6f*th;float r=r0*far;return C+(ax*cosf(th)+ay*sinf(th))*(M+r*cosf(ph))+out*(z+r*sinf(ph));};
        lock(m,path,[&](float t){return R*(.075f+.035f*noise(seed,7))*curve(t,{{0,.2f},{.08f,1},{.92f,1},{1,.2f}});},out,.6f,seed,.70f+.40f*noise(seed,8),34,5);seed++;}}
    for(int n=0;n<int(26*loose);n++){float b=tau*noise(n,71),L=1.2f+2.2f*noise(n,72);V3 o=ax*cosf(b)+ay*sinf(b),p=C+o*(R*.95f);auto path=[&](float t){return p+o*(L*.5f*t)+V3{-.2f*t,-L*.7f*t*t,0}+out*(.6f*sinf(3*t+n));};lock(m,path,[&](float t){return .045f*(1.05f-t);},out,.8f,seed++,.95f,9,4);}
}
// Hair that lies on the head through the given directions and then hangs from the widest place it reaches, down to height y.
inline V3 around_(float az,float up=0){return unit(V3{cosf(az),up,sinf(az)});}
struct Fall{vector<V3> way;float y=98,flare=.3f,tuck=.6f,lift=.3f;float root=.5f,w=.10f;int strands=20;float shade=.95f,wave=0;};
inline void fall(Model& m,const Skull& k,const Fall& F,int& seed,float gather=.30f){
    vector<V3> q;int W=int(F.way.size())-1;for(int s=0;s<W;s++)for(int i=(s?1:0);i<=16;i++)q.push_back(k.on(slerp(F.way[s],F.way[s+1],i/16.f),.05f+F.lift*ease(0,.4f,(s+i/16.f)/W)));
    V3 e=q.back(),h=unit(V3{e.x-k.c.x,0,e.z-k.c.z});float drop=e.y-F.y;for(int i=1;i<=20;i++){float s=i/20.f;q.push_back(V3{e.x,e.y-drop*s,e.z}+h*(F.flare*s*s*s*2-F.tuck*sinf(s*2.6f)*.8f+F.wave*sinf(s*7+seed)*s));}
    for(int pass=0;pass<10;pass++){auto o=q;for(size_t i=1;i+1<q.size();i++)q[i]=(o[i-1]+o[i]*2+o[i+1])*.25f;}
    vector<float> d(q.size(),0);for(size_t i=1;i<q.size();i++)d[i]=d[i-1]+len(q[i]-q[i-1]);
    auto path=[&](float t){float x=clampf(t,0,1)*d.back();size_t i=1;while(i+1<d.size()&&d[i]<x)i++;return mix(q[i-1],q[i],(x-d[i-1])/std::max(1e-4f,d[i]-d[i-1]));};
    V3 mid=path(.6f);clump(m,path,unit(V3{mid.x-k.c.x,.15f,mid.z-k.c.z}),F.root,F.w,F.strands,seed,F.shade,.22f,24,gather);
}
// Locks in front of the ears that swing free, straight down past the jaw.
struct Side{float a,out,front,length,root,w;int strands;};
inline void sidelocks(const Person& P,Model& m,const Skull& k,std::initializer_list<Side> list,int& seed,float left=1,float right=.94f,float start=-210){
    for(float s:{-1.f,1.f})for(auto& t:list){float L=t.length*(s<0?left:right);if(L<=0)continue;V3 p0=k.on(P.rooted(k,s*t.a,start),.02f),b=k.on(P.rooted(k,s*t.a,-46),.5f),p1=b+(b-p0)*.45f+V3{0,0,s*.55f},p2{t.front,b.y-L*.55f,s*(t.out+.25f)},p3{t.front-.2f,b.y-L,s*(t.out-.55f)};
        auto path=[&](float q){float c=1-q;return p0*(c*c*c)+p1*(3*c*c*q)+p2*(3*c*q*q)+p3*(q*q*q);};clump(m,path,unit(V3{.35f,0,s}),t.root,t.w,t.strands,seed,.95f,.20f,20,.35f);}
}
// Cut hair thrown from the whorl: a close under layer, then heavy points. Each point names the place on the face or neck where it ends.
struct Point{float a,tip,root,drift,flick,q0;int strands;};
struct Mop{V3 crown{-.34f,1,.10f};vector<Point> points;float nape0=930,nape1=1010,kick=1,front=.185f,rise=.42f;int under=190;bool over=true;};
inline void mop(const Person& P,Model& m,const Skull& k,Mop M,int cut,int& seed){
    V3 crown=unit(M.crown);if(cut==2){for(int n=0;n<300;n++){float a=(n+.8f*noise(n,2))/300*tau-3.14159f;P.laid(m,k,crown,a,.25f*noise(n,4),1.02f,.20f+.10f*noise(n,5),.10f,.02f,.10f*(noise(n,7)-.5f),seed++,.75f+.4f*noise(n,8));}return;}
    float full=cut==1?.55f:1;
    for(int L=0;L<2;L++)for(int n=0;n<M.under;n++){float a=(n+.9f*noise(n,20+L))/M.under*tau-3.14159f,ear=bell(fabsf(a)-1.74f,.20f);P.laid(m,k,crown,a,std::max(0.f,.42f-.3f*L+.16f*(noise(n,40+L)-.5f)),1.02f-.10f*ear+.05f*noise(n,30+L),.22f+.17f*noise(n,60+L),(.16f+.14f*L)*full,.10f*full,.14f*(noise(n,70+L)-.5f),seed++,.62f+.40f*noise(n,80+L),12);}
    auto& c=M.points;size_t bangs=c.size();
    for(float s:{-1.f,1.f}){for(int n=0;n<11;n++){float q=(n+.5f)/11,a=s*mix(1.98f,3.05f,q);int S=int(s);
            c.push_back({a,mix(M.nape0,M.nape1,noise(n,130+S)),.56f,s*.10f*(noise(n,131)-.5f),(1.2f+1.1f*noise(n,132+S))*M.kick,.30f,14});c.push_back({a+s*.05f,mix(740.f,860.f,noise(n,134+S)),.56f,s*.12f*(noise(n,135)-.5f),(1.1f+.9f*noise(n,136+S))*M.kick,.16f,13});c.push_back({a,mix(560.f,690.f,noise(n,137+S)),.54f,s*.12f*(noise(n,138)-.5f),(.8f+.7f*noise(n,139+S))*M.kick,.05f,12});}
        if(M.over)for(int n=0;n<4;n++)c.push_back({s*(1.50f+.16f*n),mix(430.f,505.f,noise(n,141+int(s))),.52f,s*.05f,.55f*M.kick,.08f,12});}
    for(size_t n=0;n<c.size();n++){auto p=c[n];if(cut==1&&fabsf(p.a)<1.7f)p.tip=std::min(p.tip,P.hairline(p.a)+60);bool f=n<bangs&&fabsf(p.a)<1.0f;P.shock(m,k,crown,p.a,p.tip,p.root,f?M.front:.165f,p.strands,p.q0,(M.rise+.30f*noise(n,150))*full,p.flick*full,.16f*(noise(n,151)-.35f),seed,.86f+.22f*noise(n,152),p.drift,f?.50f:.42f);}
    for(int n=0;n<40;n++){float a=(noise(n,90)-.5f)*tau;P.laid(m,k,crown,a,.15f+.3f*noise(n,91),.92f+.10f*noise(n,92),.035f,.62f*full,.6f*noise(n,94)*full,.16f*(noise(n,95)-.5f),seed++,.9f);}
}
// What time does: bags under the eyes, crow's feet, a deeper fold beside the mouth, loose cheeks and a pleated upper lip.
    inline float years(const Person& P,float u,float v,float k){const float eyeX=P.eyeX,eyeHalf=P.eyeHalf,eyeY=P.eyeY,lidLow=P.lidLow,mouthHalf=P.mouthHalf,mouthY=P.mouthY;if(k<=0)return 0;float z=0,e=eyeY+lidLow;
        z+=k*(6*bell(v-e-30,13)-5*bell(v-e-52,7))*bell(u-eyeX,66);float x=u-eyeX-eyeHalf-26,y=v-eyeY;if(x>-30&&x<70)for(float g:{-.42f,-.08f,.28f,.62f})z-=k*2.6f*bell(y-6-g*(x+34),4.2f)*ease(-22,2,x)*ease(58,24,x);
        float fold=80+.62f*(v-790);z-=k*7*bell(u-fold,11)*ease(782,815,v)*ease(935,885,v);z+=k*8*bell(u-fold-34,28)*bell(v-862,52);z-=k*6*bell(u-mouthHalf-16,10)*bell(v-mouthY-42,34);z+=k*9*bell(u-190,46)*bell(v-972,36);
        z-=k*2*bell(u-250,58)*bell(v-790,46);z-=k*2.0f*fabsf(sinf(u*.115f))*bell(v-(mouthY-40),16)*ease(80,55,u);z-=k*3.4f*(bell(u-24,6)+.7f*bell(u-46,6))*bell(v-516,30);return z;}
inline V3 weathered(const Person& P,V3 c,float u,float v,float f,float old){return mix(c,product(c,V3{.80f,.62f,.56f}),old*f*(.42f*bell(v-P.eyeY-P.lidLow-50,9)*bell(u-P.eyeX,64)+.34f*bell(u-80-.62f*(v-790),8)*ease(785,815,v)*ease(935,890,v)));}
// A fringe combed forward from the crown in flat points.
inline void fringe(const Person& P,Model& m,const Skull& k,const vector<Point>& list,int cut,float lift,int& seed,V3 crown={.10f,1,0}){for(auto& c:list)P.shock(m,k,unit(crown),c.a,cut==1?std::min(c.tip,P.hairline(c.a)+80):c.tip,c.root,.15f,c.strands,c.q0+(cut==1?.45f:0),(.26f+.18f*noise(seed,150))*lift,(.20f+c.flick)*lift,.05f*(noise(seed,151)-.5f),seed,.84f+.24f*noise(seed,152),c.drift,.72f);}
// Hair thrown back from the forehead over the crown, falling behind the ears with its ends turned out.
struct Mane{float low=98,high=101.8f,flare=.9f,wild=1.1f,tuck=.65f,wave=.22f,rise=.45f;int sides=5;float sideTip0=700,sideTip1=860;int strands=22;float w=.115f;};
inline void mane(const Person& P,Model& m,const Skull& k,const Mane& M,float lift,int& seed){
    for(int L=0;L<2;L++)for(float s:{-1.f,1.f})for(int n=0;n<18;n++){float q=(n+.5f*L+.3f*noise(n,3+L))/18.5f,a=mix(1.20f,-.05f,powf(q,.85f)),az=mix(1.86f,3.26f,q);Fall F;F.way={k.dir(k.on(P.rooted(k,s*a,-3))),unit(V3{mix(-.05f,-.35f,q),1.f-.45f*ease(.5f,0,q),s*mix(.95f,.10f,q)}),around_(s*az,-.02f)};F.y=mix(M.high,M.low,noise(seed,1));F.flare=M.flare+M.wild*noise(seed,2);F.tuck=M.tuck;F.lift=(M.rise+.30f*L)*lift;F.root=.60f;F.w=M.w;F.strands=M.strands;F.shade=.80f+.28f*noise(seed,4);F.wave=M.wave;fall(m,k,F,seed);}
    // the middle of the crown, so the two halves never part there
    for(int n=0;n<6;n++){float z=.022f*(n-2.5f);Fall F;F.way={k.dir(k.on(P.rooted(k,z,-3))),unit(V3{-.35f,1,z*2.2f}),unit(V3{-1,.35f,z*1.6f}),around_(3.14159f-z*1.6f,-.02f)};F.y=mix(M.high,M.low,noise(seed,1));F.flare=M.flare+M.wild*noise(seed,2);F.tuck=M.tuck;F.lift=(M.rise+.34f)*lift;F.root=.55f;F.w=.115f;F.strands=20;F.shade=.84f+.24f*noise(seed,4);F.wave=M.wave;fall(m,k,F,seed);}
    for(float s:{-1.f,1.f})for(int n=0;n<M.sides;n++)P.shock(m,k,unit(V3{-.2f,1,s*.3f}),s*(1.30f+.12f*n),mix(M.sideTip0,M.sideTip1,noise(n,61+int(s))),.30f,.10f,11,.16f,.62f*lift,(.8f+.9f*noise(n,62))*lift,.1f,seed,.95f,s*.05f,.35f);
}
// ---- men of any build and age. jaw 0 narrow .. 1 like a gate; old 0 .. 1
struct Man:Person{
    float jaw=.4f,old=0;float tache=0,tacheOut=92,tacheDrop=.45f,tacheCurl=0,tacheThick=1;int tacheHairs=620;V3 tacheInk{40,30,26};
    // a grown beard: how thick, how far it hangs below the chin, how far round the jaw it reaches (1.45 = up to the ears)
    float grown=0,hang=60,reach=1.45f;int beardHairs=470;V3 beardInk{150,144,138};float pepper=0,wavy=1;      // share of dark hairs in a grey beard; how much each hair waves
    float beardTop(float a)const{if(measuredPortrait&&grown>0)return curve(fabsf(a),{{0,mouthY+36},{.16f,mouthY+35},{.30f,mouthY+20},{.46f,mouthY+8},{.70f,890},{.95f,830},{1.15f,755},{1.30f,680},{1.42f,610},{1.55f,575}});return curve(fabsf(a),{{0,mouthY+58},{.16f,mouthY+54},{.30f,mouthY+22},{.46f,mouthY+8},{.70f,890},{.95f,830},{1.15f,755},{1.30f,680},{1.42f,610},{1.55f,575}});}
    float beardMask(float a,float v)const{return grown*ease(reach,reach-.16f,fabsf(a))*ease(-10,14,v-beardTop(a))*ease(1175,1105,v);}
    using Person::Person;
    float radius(float v)const override{float a=curve(v,{{16,.01f},{17,22},{21,53},{33,97},{57,153},{90,208},{140,266},{210,320},{290,354},{369,370},{452,375},{515,373},{570,371},{630,370},{712,361},{793,342},{870,312},{940,286},{1000,266},{1050,253},{1100,244},{1140,240}}),b=curve(v,{{16,.01f},{17,22},{21,53},{33,97},{57,153},{90,208},{140,266},{210,322},{290,358},{369,376},{452,383},{515,384},{570,383},{630,381},{712,372},{793,358},{870,332},{940,308},{1000,288},{1050,274},{1100,264},{1140,260}});return mix(a,b,jaw);}
    float pivot(float v)const override{return curve(v,{{16,469},{192,462},{448,456},{643,462},{868,494},{977,524},{1062,542},{1140,536}});}
    float browThick(float t)const override{return curve(t,{{0,10},{.15f,16},{.5f,16},{.82f,12},{.95f,7},{1,3}});}
    float hairline(float a)const override{return curve(fabsf(a),{{0,262},{.3f,250},{.6f,262},{.86f,320},{1.05f,430},{1.22f,520},{1.38f,590},{1.5f,680},{1.62f,705},{1.70f,540},{1.80f,500},{1.90f,590},{2.0f,800},{2.35f,868},{2.75f,900},{tau/2,896}});}
    float relief(float u,float v,float a)const override{return Person::relief(u,v,a)+years(*this,u,v,old)+(tache>0?5*tache*bell(u-50,60)*bell(v-(mouthY-38),18):0);}
    Ink paint(const Spot& s,float a,float v)const override{Ink k=Person::paint(s,a,v);float u=fabsf(sinf(a))*378,f=ease(0,.35f,cosf(a));if(v<1100&&f>0){
            if(old>0)k.color=weathered(*this,k.color,u,v,f,old);
            if(grown>0){float edge=beardTop(a),ragged=16*turbulence(V3{a*9,v*.02f,3}),in=v-edge+ragged,w=grown*ease(reach+.03f,reach-.20f,fabsf(a))*ease(-34,62,in)*ease(1175,1095,v);V3 under=mix(product(k.color,V3{.66f,.68f,.72f}),beardInk*.62f,.55f);k.color=mix(k.color,under,.58f*w*w);ring::Stubble b;b.ink=beardInk;b.length=2.6f;b.cell=3.6f;b.cover=.88f;b.rough=.18f;b.pepper=pepper;ring::follicles(k,a*378,v,w,b);}
            if(tache>0)k.color=mix(k.color,tacheInk,.80f*tache*f*ease(tacheOut+4,tacheOut-26,u)*bell(v-(mouthY-38+.30f*tacheDrop*u),15*tacheThick)*(measuredPortrait?ease(.50f,5.f,u+1.5f*noise(int(v),3)):ease(2,9,u+4*noise(int(v),3))));}
        return k;}
    // Beard hairs root along the jaw and hang: past the chin they leave the face, gather to the middle and still ride with the jaw.
    // Each waves more the freer it hangs, thins to a point, is darkest at the root where the beard is deep; long hairs get more joints than short ones.
    void grownBeard(Model& m)const{for(int s:{-1,1})for(int k=0;k<beardHairs;k++){float t=noise(k,211+s),q=noise(k,523+s),r=noise(k,877+s),a0=reach*.97f*powf(t,1.25f),v0=mix(beardTop(a0)+6-26*noise(k,1301+s)*noise(k,1409+s),1088.f,powf(q,.85f)),chin=bell(a0,.52f),L=(44+34*r)*(1-.35f*ease(.9f,1.4f,a0))*mix(.42f,1.f,ease(0,70,v0-beardTop(a0)))+hang*chin*(.55f+.6f*r)*ease(930,1060,v0);
            const int n=L>100?6:L>62?4:2;const float phase=tau*noise(k,61+s),freq=2.2f+L*.045f+1.4f*noise(k,17),amp=wavy*(1.2f+.034f*L)*(.6f+.8f*noise(k,29)),tone=(.66f+.50f*noise(k,8))*(noise(k,141+s)<pepper?.45f:1.f)*mix(.80f,1.f,r);unsigned first=m.count();
            for(int j=0;j<=n;j++){float f=float(j)/n,v=v0+L*f,a=a0-.10f*f*ease(1.3f,.7f,a0),free=std::max(0.f,v-1072),wave=amp*powf(f,.85f)*sinf(freq*f+phase);auto p=at(s*a,std::min(v,1072.f));auto o=move(s*a,p,std::min(v,1072.f),true,true);p.y=measuredPortrait?p.y+free:v;p.x*=1-(measuredPortrait?.0016f:.0042f)*free*chin;
                float off=2+(15*sinf(f*2.2f)+3*wavy*sinf(freq*f*1.3f+phase*2)*f)*(.5f+.5f*r);p.z+=off*std::max(.25f,cosf(a))+.10f*free-s*wave*sinf(a);p.x+=s*off*sinf(a)+wave*cosf(a);float half=(2.7f+1.6f*r)*(std::min(1.f,.10f+3.f*f)*(1-powf(f,2.2f))+.04f);
                for(int e:{-1,1}){auto h=p;h.x+=s*half*e*std::max(.35f,cosf(a));h.z-=half*e*sinf(a);float c=tone*(.58f+.42f*powf(f,.7f));m.vertex(seat(h),{.03f+.9f*noise(k,3)+.0022f*e,.12f+.5f*f},{Hair},o,{c,c,c});}}
            outward(m,first,n);}}
    void whiskers(Model& m)const override{if(grown>0)grownBeard(m);if(tache>0)for(int s:{-1,1})for(int k=0;k<tacheHairs;k++){float t=noise(k,411+s),q=noise(k,733+s),r=noise(k,97+s);float u=mix(measuredPortrait?6.f:2.f,tacheOut*.80f,t),mid=mouthY-39+.30f*tacheDrop*u,v=mid+(2*q-1)*13*tacheThick*(1-.45f*t);
            if(measuredPortrait){
                const float septum=568.f+1.18f*(766.f+0.10f/sy-568.f);
                float upper=septum+.20f/sy+7*t,lower=mouthY-25.f+8*t;
                float inner=.08f/sx*378.f/radius(upper);
                u=mix(inner,tacheOut*.8f,t);
                if(k<30){
                    int group=k%3;
                    u=inner+group*4.f+1.5f*noise(k,7);
                    float row=mix(upper,lower-6.f,q);
                    bristle(m,s,u,row,-4.3f,19.f,2.7f,6.f,0,k,3);
                }
                v=mix(upper,lower,q);
            }float L=(26+26*r)*(1+.55f*ease(.6f,1,t)),g=mix(1.0f,.28f,ease(0,.55f,t))*(.6f+tacheDrop);
            bristle(m,s,u,v,L*cosf(g),L*sinf(g),3.3f,(7+9*noise(k,55))*tacheThick,tacheCurl*ease(.55f,1,t)*(.7f+.6f*r),k,3);}}
};
}
