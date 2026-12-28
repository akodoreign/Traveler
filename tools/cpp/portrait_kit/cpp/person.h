// A person between Gonta's extremes: every wrestler sets their own measures; the modelling and painting of features is shared.
#pragma once
#include "groom.h"
#include "skin.h"
#include "build.h"
namespace ring {
// An athletic body. b runs from lean (0) to massive (1). Muscle, not fat: weight is added with flanks() and a belly on top.
inline void athlete(Clay& m,Clay& r,float b){
    float y=m.q.y;
    m.f-=(.05f+.25f*b)*ease(45,40,y)*ease(8,15,y)+(.12f+.36f*b)*ease(66,72,y)*ease(95,91,y);r.f-=(.62f*b-.10f)*ease(61.5f,69,y);
    m.f+=1.3f*ease(92,97.5f,y)*ease(8.5f,3.2f,fabsf(m.q.z));                  // the carrier's own thick neck makes way for the new one
    // where the arms were taken off, the carrier has flat walls: round them before the new flesh goes on
    if(float w=ease(61,66,y)*ease(89,84,y);w>0)m.f=mix(m.f,smax(m.f,(hypotf((m.q.x+.4f)/7.4f,m.q.z/7.7f)-1)*7.4f,1.6f),w);
    m.mass({-.3f,60,0},{6.4f+.5f*b,8.6f,8.5f+.6f*b},2.f);m.mass({-3.3f,57.2f,4.3f},{4.7f+.5f*b,6.2f,4.5f+.4f*b},1.5f);
    m.bar({-.2f,57,4.8f},{.1f,33.5f,5.6f},4.5f+.7f*b,3.15f+.3f*b,1.6f);
    m.mass({1.1f,47.5f,6.0f},{3.3f+.5f*b,10.0f,3.1f+.4f*b},1.6f);m.mass({-1.6f,46,5.2f},{3.2f+.4f*b,9.8f,3.2f+.4f*b},1.6f);
    m.mass({1.6f,38.0f,4.5f},{2.1f,3.3f,1.9f},1.2f);m.mass({-1.6f,24.8f,5.55f},{2.7f+.4f*b,7.8f,2.8f+.4f*b},1.5f);
    // waist, broad back, upper back
    m.mass({.1f,70.5f,0},{6.7f+1.0f*b,12.5f,8.0f+1.3f*b},2.4f);
    m.mass({-1.9f,82.0f,4.6f+.5f*b},{4.5f+.5f*b,10.f,4.3f+.7f*b},3.f);m.mass({-3.0f,91.0f,3.2f},{3.7f+.5f*b,7.2f,5.3f+.3f*b},3.f);
    m.mass({.2f,65.4f,5.7f+1.1f*b},{4.6f,3.6f,2.15f},2.8f);                     // the side muscle rolls softly over the hip, just above the belt
    // chest
    m.mass({2.7f,87.2f,4.5f},{4.3f+.7f*b,5.6f+.7f*b,4.9f+.4f*b},1.7f);
    m.bar({-2.3f,97.6f-.4f*(1-b),2.0f},{-1.f,93.9f,8.9f},2.35f+.55f*b,2.5f+.3f*b,2.6f);
    column(m,3.10f+.50f*b,-1.05f);
    r.mass({-.1f,90.6f,11.7f},{3.65f+.55f*b,5.4f,3.45f+.35f*b},1.9f);r.bar({-.1f,90.2f,12.0f},{.05f,81.8f,13.45f},3.0f+.5f*b,1.3f+.3f*b,1.9f);    // the shoulder muscle is a drop that runs out into the middle of the arm
   
    r.mass({-1.2f,82.0f,12.7f},{2.2f+.45f*b,7.9f,2.4f+.35f*b},2.1f);r.mass({1.2f,81.6f,12.5f},{2.0f+.40f*b,6.9f,2.2f+.35f*b},1.9f);      // both run out past the elbow instead of ending above it
   
    r.mass({.2f,73.6f,12.9f},{2.45f+.45f*b,8.2f,2.25f+.35f*b},2.4f);
}
// Lines in the flesh: under the chest, breastbone, spine, and as much of the stomach's muscle as shows.
inline void definition(Clay& m,float abs,float navel=67.6f){
    float y=m.q.y,z=m.q.z,x=m.q.x;auto line=[&](float d,float width,float depth,float k){if(depth>.01f)m.cut(std::max(fabsf(d)-width,-(m.f+depth)),k);};
    m.groove(y-(81.6f+.055f*sq(z-4.0f)),.62f,.46f*ease(.7f,3.0f,z)*ease(8.8f,6.0f,z)*ease(1,4,x));
    if(abs>0){float front=ease(1.5f,4,x);line(z,.10f,.26f*abs*front*ease(62,65,y)*ease(82.5f,80.f,y),.7f);
        // Cross furrows: deepest by the middle, gone before the outer edge, the upper two arched like the ribs, left and right never quite level. A little fat hides them first.
        const float across=powf(abs,1.7f),level=.24f*m.hand*ease(.2f,1.3f,z);int row=0;
        for(float h:{78.0f,74.1f,70.2f}){float arch=row<2?.13f*z-.012f*z*z:-.03f*z;m.groove(y-h+arch-level*(row==1?-1.f:1.f),.62f,.30f*across*front*ease(.05f,.7f,z)*ease(3.7f,1.0f,z));row++;}
        m.groove(z-(3.95f+.05f*(y-72)),.85f,.20f*abs*front*ease(63,70,y)*ease(81,74,y));
        m.groove((z-6.2f)*.75f+(y-62.5f)*.55f,1.0f,.15f*sq(abs)*ease(1,3.5f,x)*ease(58,61,y)*ease(68,63,y));}
    V3 p=m.q;float s=x;(void)s;m.cut(egg(p,{7.35f+1.3f*0,navel,0},{1.0f,.34f,.42f}),.45f);
    m.cut(limb(p,{8.7f,91.5f,0},{9.0f,82.4f,0},1.4f,.9f),1.8f);m.cut(limb(p,{-8.7f,92,0},{-7.9f,69,0},1.4f,1.2f),2.2f);
}
struct Person:Visage{
    using Visage::Visage;
    Complexion tone;
    // measures of the face
    float wing=1,brow=14,noseLong=1,noseOut=.86f,noseWide=1,noseTip=1,cheek=1,hollow=.6f,lipFull=1,chinOut=1,frown=.5f,age=0,full=1;float plump()const override{return full;}
    float blush=.6f,beard=0,browInk=.8f;V3 lipDark{168,88,74},lipLight{190,108,92},scalp{46,34,31};
    virtual float hairline(float a)const=0;
    // The side view follows the user's reference drawing: brow and lips in front of the chin, and a jaw that drops from the earlobe,
    // turns its corner level with the lower lip, then runs forward and slightly down to the chin.
    float slope=94,chinSet=0;                              // height of the corner above the chin; chin forward (+) or back (-)
    float profile(float v)const override{return curve(v,{{16,469},{17,494},{21,534},{33,588},{56,640},{96,698},{139,752},{226,805},{312,838},{400,861},{470,874},{505,876},{545,852},{580,840},{640,848},{700,859},{770,866},{830,872},{880,873},{930,862},{975,856},{1020,860},{1060,849},{1085,828},{1100,804},{1140,770}})+chinSet*bell(v-1045,70);}
    float nape(float v)const override{return curve(v,{{16,469},{17,433},{21,388},{33,337},{56,284},{85,231},{160,136},{252,60},{356,14},{442,2},{541,10},{627,34},{750,72},{827,104},{908,130},{1040,138},{1140,138}});}
    float boxy(float v)const override{return curve(v,{{16,1},{250,.95f},{500,.84f},{700,.92f},{800,1.05f},{870,1.30f},{940,1.85f},{1000,2.4f},{1060,2.7f},{1140,2.7f}});}
    float jawRise(float ca)const override{return (slope-bones.drop)*sq(1-powf(sat(ca),2.7f))+26*ease(.14f,-.78f,ca);}
    float leave(float a)const override{return curve(fabsf(a),{{0,148},{1.1f,148},{1.40f,147},{1.57f,145},{1.68f,140},{1.77f,133},{1.85f,113},{1.93f,97},{2.2f,93},{2.6f,96},{tau/2,98}});}
    float relief(float u,float v,float a)const override{
        float z=0;(void)a;
        z+=brow*bell(u-150,120)*bell(v-512,34)+.45f*brow*bell(u,55)*bell(v-514,30);z-=frown*(7*bell(u-22,7)*bell(v-512,26)-4*bell(u-33,8)*bell(v-508,24));
        const float nv=v+nose.tilt*bell(v-785,52),at=(v-516)/264.f,mid=at>0&&at<1?sinf(at*3.14159f):0;
        {float t=u/(eyeX+eyeHalf*1.35f),arc=t<1?sinf(t*3.14159f):0,line=512-orbit.high-orbit.arch*(t-.35f);z+=orbit.ridge*(.45f+.55f*arc)*bell(v-line,33)*ease(1.35f,.95f,t);z+=orbit.glabella*bell(u,54)*bell(v-514,30);
            z-=orbit.depth*ease(1.15f,.15f,hypotf((u-eyeX)/(eyeHalf*1.30f),(v-eyeY)/(eyeHalf*.88f)));
            auto e=lids(u);z+=orbit.hood*bell(v-e.hi+15,9)*bell(u-eyeX-8,66)-.45f*orbit.hood*bell(v-e.hi+5,4)*bell(u-eyeX,62);}
        if(!measuredPortrait){
        float V=758-(758-nv)/noseLong;if(nv>758)V=nv;
        float bridge=curve(V,{{516,0},{552,13},{600,36},{646,62},{690,88},{728,107},{754,114},{774,106},{790,78},{804,38},{818,8},{830,0}})*noseOut+nose.height*mid+nose.bump*bell(at-nose.bumpAt,.19f),wide=noseWide*(1+(nose.width-1)*sat(mid*1.4f+ease(.6f,.9f,at)))*curve(V,{{516,25},{580,26},{640,30},{690,35},{735,42},{775,43},{832,35}});
        z+=bridge*expf(-powf(u/wide,2.6f));z+=noseTip*17*bell(u,33)*bell(nv-746,25);z+=nose.root*bell(u,46)*bell(v-528,38);
        z+=wing*(38*bell(u-52*noseWide,17)*bell(v-772,21)+18*bell(u,11)*bell(v-802,14));z-=wing*11*bell(u-77*noseWide,10)*bell(v-776,26);z-=wing*40*bell(u-29*noseWide,11)*bell(nv-800,9);
        }
        if(!measuredPortrait){
        z+=(cheek*17+bones.out)*bell(u-236,84)*bell(v-(668-bones.high),62)-hollow*3*bell(u-232,62)*bell(v-846,66)+full*(10*bell(u-236,78)*bell(v-806,74)+8*bell(u-208,66)*bell(v-908,66));   // the cheek pad, and the buccinator beside the mouth
        // the zygomaticus: a soft band on the slant from cheekbone to the corner of the mouth
        {float ax=276,ay=655,bx=mouthHalf+34,by=mouthY-34,dx=bx-ax,dy=by-ay,t=sat(((u-ax)*dx+(v-ay)*dy)/(dx*dx+dy*dy));z+=full*6*bell(hypotf(u-ax-dx*t,v-ay-dy*t),46)*ease(1.f,.72f,t);}
        }
        z+=4*bell(u-155,60)*bell(v-634,16);
        float fold=84+.55f*(v-790);z-=(2.2f+5*age)*bell(u-fold,12)*bell(v-846,50);
        for(int k=0;k<3;k++)z-=age*3*bell(v-(318+50*k+8*sinf(u*.02f+k*1.7f)),5.5f)*ease(240,120,u);
        float m=lips(u),w=sqrtf(std::max(0.f,1-powf(sat(u/(mouthHalf+2)),2.2f)));z+=(measuredPortrait?.72f:1.f)*lipFull*w*(17*(1+lipform.upper)*bell(v-m+13,11+3*lipform.upper)*(1-.22f*(1+lipform.bow)*bell(u,9)+.12f*lipform.bow*bell(u-.28f*mouthHalf,.16f*mouthHalf))+21*(1+lipform.lower)*bell(v-m-19,14+3*lipform.lower)*(1+.12f*lipform.lower*bell(u,.65f*mouthHalf)));{float r=hypotf(u/(mouthHalf*1.45f),(v-m)/108);z+=lipform.ring*(r<1?sinf(r*3.14159f):0);}z-=(6+7*w)*bell(v-m,4.2f)*ease(mouthHalf+18,mouthHalf-6,u);z-=9*bell(u-mouthHalf-7,17)*bell(v-m,17);
        float pw=measuredPortrait?14.f:7.f;
        z+=(measuredPortrait?.45f:1.f)*(1+.6f*lipform.bow)*(4*bell(u-15,pw)*bell(v-850,22)-5*bell(u,pw)*bell(v-850,22));z-=((measuredPortrait?5:11)+chinform.crease)*bell(u,88)*bell(v-968,16);z+=chinOut*(measuredPortrait?11:17)*bell(u,64*mix(1.f,chinform.width,.8f))*bell(v-1022,34);
        {float t=along(v);z+=chinform.out*bell(u,96)*bell(t-.78f,.34f)*ease(.12f,.37f,t);z-=chinform.cleft*bell(u,8.5f)*bell(t-.82f,.19f);}
        z-=2.8f*bell(v-lids(u).hi+17,5)*bell(u-eyeX,64);
        return z;
    }
    Ink paint(const Spot& s,float a,float v)const override{
        float u=fabsf(sinf(a))*378,f=ease(.0f,.35f,cosf(a));auto cut=v<1100?marks.scar(sinf(a)*378,v):Marks::Hit{};
        float zone=v>1100?.6f:.75f+f*(.75f*bell(u,62)*bell(v-742,74)+.40f*bell(u-120,86)*bell(v-742,80)+.25f*bell(u,170)*bell(v-410,90)+.38f*bell(u,74)*bell(v-1015,50)-.55f*bell(u-eyeX,82)*bell(v-eyeY,42));
        float M=lips(u),A=powf(std::max(0.f,1-powf(sat(u/(mouthHalf+1)),2.1f)),.8f),bow=1+lipform.bow,T=M-(20*lipFull*(1+.5f*lipform.upper)+2)*A-4*bow*bell(u-20,14)+5*bow*bell(u,9),B=M+30*lipFull*(1+.45f*lipform.lower)*A,red=v>1100?0:ease(T-5,T+5,v)*ease(B+6,B-6,v)*ease(mouthHalf+4,mouthHalf-8,u)*f;
        Ink k=ring::flesh(s,tone,zone,(1-red)*(1-.95f*cut.core));auto stain=[&](V3 to,float w){k.color=mix(k.color,to,sat(w));};
        if(v<=1100){auto e=lids(u);float m=lips(u);
            stain({206,98,74},f*blush*(.24f*bell(u,46)*bell(v-752,40)+.30f*bell(u-222,72)*bell(v-706,56)));stain({236,178,136},f*.28f*bell(u,170)*bell(v-390,90));
            stain({150,82,64},f*(.46f*bell(u-eyeX,74)*(bell(v-e.hi+3,9)+.55f*bell(v-e.lo-5,8))+.30f*bell(u-eyeX,58)*bell(v-e.hi+18,3.2f)));stain({176,108,88},f*(.16f+.3f*age)*bell(u-146,56)*bell(v-636,15));
            if(makeup>0){float t=(u-eyeX)/eyeHalf;stain(shadow,f*makeup*(.80f*bell(v-e.hi+9,13)*ease(-1.15f,-.4f,t)*ease(1.75f,1.0f,t)+.50f*bell(v-e.lo-4,6)*ease(-.2f,.7f,t)*ease(1.5f,.95f,t)));}
            stain({128,66,50},f*(.10f+.35f*age)*bell(u-(84+.55f*(v-790)),6)*bell(v-850,48)+f*frown*.24f*bell(u-22,6)*bell(v-512,24));
            stain({62,24,20},f*ease(1.15f,.55f,hypotf((u-29*noseWide)/(12.5f*wing),(v+nose.tilt*.95f-802)/(8*wing)))*(measuredPortrait?.55f:.92f));
            const float top=T,bot=B,lip=ease(top-4,top+4,v)*ease(bot+5,bot-5,v)*ease(mouthHalf+4,mouthHalf-8,u)*f;
            stain(mix(lipDark,lipLight,ease(m-2,m+20,v)),.74f*lip);lipskin(k,u*sign(a),v,m,red,v<m?ease(top,m,v):ease(bot,m,v),sat(dry-.12f*(lipform.upper+lipform.lower)));
            stain({96,46,38},f*.38f*bell(u-mouthHalf-4,9)*bell(v-m,10));                      // the corners tuck in
            {float t=along(v),pad=f*bell(u,78)*bell(t-.74f,.30f),tip=f*bell(u,52*noseWide)*bell(v-752,44),side=f*bell(u-58*noseWide,24)*bell(v-776,28);
                stain({206,86,62},nose.red*(1.5f*tip+1.2f*side));k.rough-=.07f*f*bell(u,24)*bell(v-690,110)+.05f*tip;k.thick=mix(k.thick,.79f,.8f*tip+.7f*side);
                if(!snug){k.color=mix(k.color,product(k.color,V3{.945f,.975f,1.f}),.8f*pad*(1-red));k.rough+=.03f*pad*(1-red);}
                float lid=f*bell(u-eyeX,70)*(bell(v-e.hi+9,11)+bell(v-e.lo-7,9));k.thick=mix(k.thick,.80f,.8f*sat(lid));                    // the thinnest skin there is
                stain({112,72,84},f*(.10f+.10f*age)*bell(u-(eyeX-14),54)*bell(v-e.lo-17,12));k.color=mix(k.color,product(k.color,V3{.80f,.68f,.66f}),f*(.16f+.03f*std::max(0.f,orbit.hood))*bell(v-e.hi+6,4.5f)*bell(u-eyeX,64));
                k.rough-=.05f*f*bell(u-238,58)*bell(v-(648-bones.high),36);                                                                // light catches the top of the cheekbone
                stain({120,64,50},f*(.10f+.012f*std::max(0.f,chinform.crease))*bell(u,80)*bell(v-968,13)+.030f*chinform.cleft*f*bell(u,6)*bell(t-.82f,.17f));}
            stain({78,30,26},f*.86f*bell(v-m,2.9f)*ease(mouthHalf+9,mouthHalf-6,u));
            float bt=remap(browIn-4,browOut,u),bd=fabsf(v-browAt(bt));stain({52,34,28},f*browInk*ease(browThick(bt)*1.02f,browThick(bt)*.45f,bd)*ease(browIn-10,browIn+10,u)*ease(browOut+3,browOut-14,u));
            k.rough-=.09f*f*bell(u,60)*bell(v-735,60)+.06f*f*bell(u,150)*bell(v-400,80);
        }
        if(v<=1100){marks.freckle(k,s.p,(1-red)*(.95f*f*bell(u,250)*bell(v-690,95)+.35f*f*bell(v-420,120)+.10f));Marks::heal(k,cut,tone);}
        float h=hairline(a);stain(scalp,measuredPortrait?.93f*(1-ease(-.002f,.002f,(v-h)*sy*.01f)):.93f*ease(h+9,h-26,v+7*(noise(int(a*900))-.5f)));
        if(beard>0)stubble(k,s,a,v);return k;
    }
    void stubble(Ink& k,const Spot& s,float a,float v)const{
        float u=fabsf(a)*378,w=beard*ease(1.46f,1.10f,fabsf(a))*ease(mix(806,690,ease(.55f,1.15f,fabsf(a))),mix(868,850,ease(.55f,1.15f,fabsf(a))),v)*ease(1215,1120,v);
        w*=1-.93f*bell(u-20,95)*ease(mouthY-27,mouthY-20,v)*ease(mouthY+38,mouthY+30,v)*ease(mouthHalf+2,mouthHalf-14,u);if(w<.01f)return;
        ring::follicles(k,a*378,v,w,ring::Stubble{});
    }
    Ink ear(const Spot& s)const{Ink k=ring::flesh(s,tone);float x=(s.uv.x-.125f)/.097f,y=(s.uv.y-.881f)/.091f;if(s.area==Ear){k.color=mix(k.color,V3{208,112,84},.24f+.18f*bell(y+.5f,.5f));k.color=mix(k.color,V3{120,54,40},.50f*bell(x-.16f,.26f)*bell(y-.06f,.27f)+.70f*bell(x-.33f,.13f)*bell(y-.08f,.13f));}return k;}
    // ---- hair shared by all: a close cap under everything, locks laid over the skull, a bound tail
    V3 rooted(const Skull& k,float a,float lift=0)const{return k.dir(seat(at(a,hairline(a)+lift)));}
    virtual float capEdge(float)const{return 0;}
    void cap(Model& m,const Skull& k,V3 top,float thick)const{unsigned first=m.count();const int C=180,R=26;
        for(int j=0;j<=R;j++)for(int i=0;i<=C;i++){float a=(float(i)/C-.5f)*tau,t=float(j)/R;V3 d=slerp(rooted(k,a,capEdge(a)),top,t*.985f);float w=(.045f+.20f*ease(0,.16f,t)+.10f*t+.030f*sinf(47*a+1.3f*sinf(9*a))*ease(0,.2f,t)+.022f*sinf(83*a+4))*thick;V3 p=k.on(d,w);float sh=.50f+.10f*sinf(31*a)+.10f*t;m.vertex(p,{.5f+.47f*a/3.1416f,.03f+.94f*t},{Hair},{},{sh,sh,sh});}
        m.grid(1,first,C,R,true);}
    // One lock lying on the head from q0 to q1 of the way crown to hairline (past 1 it runs on beyond), lifting off at its end.
    void laid(Model& m,const Skull& k,V3 crown,float a,float q0,float q1,float w,float h,float flick,float sway,int seed,float shade,int steps=13)const{
        V3 d1=rooted(k,a),side=unit(cross(crown,d1));auto path=[&](float t){float q=mix(q0,q1,t);V3 d=unit(slerp(crown,d1,q)+side*(sway*t*t));return k.on(d,.04f+h*ease(0,.25f,t)*(1-.35f*t)+flick*ease(.55f,1,t)*t);};
        lock(m,path,[&](float t){return (1+.6f*Silk)*w*curve(t,{{0,.25f},{.15f,.8f},{.45f,1},{.75f,.72f},{.93f,.28f},{1,.02f}});},k.dir(path(.45f)),mix(.42f,.32f,Silk),seed,shade,steps,6);}
    // A pointed lock of many strands from crown to a chosen spot on the face or neck. It rides over the head and hangs free at the end.
    void shock(Model& m,const Skull& k,V3 crown,float a,float tip,float root,float w,int strands,float q0,float h,float flick,float sway,int& seed,float shade,float drift=0,float gather=0)const{
        V3 d1=k.dir(seat(at(a+drift,tip))),side=unit(cross(crown,d1));const int N=40;vector<float> R(N+1),raw;for(int i=0;i<=N;i++)R[i]=std::min(k.reach(unit(slerp(crown,d1,mix(q0,1.f,float(i)/N)))),k.reach(rooted(k,a))+1.4f);raw=R;for(int p=0;p<700;p++)for(int i=1;i<N;i++)R[i]=std::max(raw[i],.5f*(R[i-1]+R[i+1]));
        auto path=[&](float t){float q=mix(q0,1.f,t);V3 d=unit(slerp(crown,d1,q)+side*(sway*sinf(3.14159f*q)));float x=clampf(t,0,1)*(N-.001f);int i=int(x);float r=mix(R[i],R[i+1],x-i);return k.c+d*(r+.05f+h*ease(0,.25f,t)+flick*sq(ease(.45f,1,t)));};
        clump(m,path,k.dir(path(.5f)),root,w,strands,seed,shade,.10f,16,gather);}
    void cord(Model& m,V3 K,V3 up,float radius,float height,int turns)const{V3 ref=fabsf(up.z)<.9f?V3{0,0,1}:V3{1,0,0},ax=unit(ref-up*dot(up,ref)),ay=cross(up,ax);unsigned first=m.count();const int N=40*turns,Q=10;
        for(int i=0;i<=N;i++){float t=float(i)/N,b=t*tau*(turns+.02f);V3 o=ax*cosf(b)+ay*sinf(b),c=K+up*(height*t)+o*radius;for(int j=0;j<=Q;j++){float g=tau*j/Q;m.vertex(c+o*(.135f*cosf(g))+up*(.125f*sinf(g)),{.30f+.44f*t,.958f+.034f*j/Q},area(Tie));}}m.grid(2,first,Q,N,true);}
    Ink fitting(const Spot& s)const{if(s.area==Tie){Ink k;float t=(s.uv.x-.30f)*300,r=(s.uv.y-.958f)/.034f,twist=.5f+.5f*sinf(tau*(t*1.4f+r*2));k.color=mix(tie0,tie1,twist*(.75f+.25f*noise(int(t*40),int(r*30))));k.height=.02f*twist;k.rough=.52f;return k;}return inner(s);}
    float makeup=0;V3 shadow{150,26,18};                    // colour on the lids, drawn out past the corner
    V3 tie0{118,12,16},tie1{204,30,30};
};
}
