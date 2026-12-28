// A sportswoman's body: strong legs, back and shoulders on a lighter frame. b runs from lean (0) to massive (1).
#pragma once
#include "person.h"
namespace ring {
inline void sportswoman(Clay& m,Clay& r,float b){
    float y=m.q.y;const V3 q=m.q;
    m.f-=(.02f+.22f*b)*ease(45,40,y)*ease(8,15,y);r.f+=(1.05f-1.0f*b)*ease(58,82,y)*ease(94,88,y);
    m.f+=1.5f*ease(92,97.5f,y)*ease(8.5f,3.2f,fabsf(q.z));                    // room for the new neck
    // the carrier's top and the walls left where its arms came off go; the trunk is rounded from armpit to hip
    if(float w=ease(63,69,y)*ease(91,87,y);w>0){float rx=curve(y,{{62,6.6f},{71,5.4f},{78,6.2f},{85,6.9f},{91,6.6f}})+.9f*b,rz=curve(y,{{60,8.6f},{66,7.55f},{72,6.35f},{78,6.7f},{84,7.75f},{91,8.4f}})+1.0f*b;m.f=mix(m.f,smax(m.f,(hypotf((q.x+.2f)/rx,q.z/rz)-1)*rx,1.4f),w);}
    // hips, seat and thighs
    m.mass({-.3f,57.6f,0},{6.1f+.5f*b,11.6f,8.9f+.7f*b},3.8f);m.mass({-3.1f,56.9f,4.25f},{4.75f+.5f*b,6.1f,4.45f+.4f*b},1.5f);
    m.bar({-.2f,55.5f,4.95f},{.1f,33.5f,5.6f},4.75f+.7f*b,2.9f+.3f*b,1.6f);
    m.mass({1.0f,47.5f,5.9f},{3.2f+.5f*b,10.0f,3.1f+.4f*b},1.6f);m.mass({-1.6f,46,5.2f},{3.1f+.4f*b,9.8f,3.2f+.4f*b},1.6f);
    m.mass({1.5f,38.0f,4.6f},{1.9f,3.2f,1.8f},1.2f);m.mass({-1.55f,24.8f,5.55f},{2.55f+.4f*b,7.8f,2.65f+.4f*b},1.5f);
    // waist, back, ribs
    m.mass({.1f,71.0f,0},{5.2f+1.0f*b,12.0f,5.85f+1.3f*b},2.4f);
    m.mass({-1.8f,82.5f,4.0f+.5f*b},{4.1f+.5f*b,9.2f,3.75f+.7f*b},3.f);m.mass({-2.7f,90.6f,3.0f},{3.5f+.5f*b,6.8f,4.7f+.3f*b},3.f);
    m.mass({.5f,84.0f,0},{6.1f+.7f*b,9.0f,7.2f+.6f*b},2.6f);
    m.mass({3.75f,84.4f,3.55f},{3.55f+.6f*b,4.6f+.5f*b,3.85f+.5f*b},2.6f);     // chest, held flat and close by the vest
    m.bar({-2.1f,97.0f,1.9f},{-1.f,93.7f,8.5f},2.0f+.5f*b,2.25f+.3f*b,2.6f);
    column(m,2.55f+.55f*b,-1.05f);
    r.mass({-.1f,90.2f,11.3f},{2.95f+.8f*b,5.3f,2.75f+.6f*b},1.8f);
    r.mass({-1.15f,82.2f,12.5f},{1.7f+.6f*b,7.4f,1.8f+.55f*b},1.8f);r.mass({1.15f,81.8f,12.4f},{1.55f+.55f*b,6.4f,1.7f+.5f*b},1.7f);
    r.mass({.15f,73.4f,12.85f},{1.85f+.65f*b,8.0f,1.7f+.55f*b},2.4f);r.bar({.25f,71,13.0f},{.45f,67.2f,13.15f},1.35f+.3f*b,.95f+.2f*b,1.0f);
}
// Lines that show between vest and belt and down the back.
inline void toned(Clay& m,float abs,float navel=67.6f){
    float y=m.q.y,z=m.q.z,x=m.q.x;auto line=[&](float d,float width,float depth,float k){if(depth>.01f)m.cut(std::max(fabsf(d)-width,-(m.f+depth)),k);};
    if(abs>0){float front=ease(1.5f,4,x);m.mass({1.9f,65.6f,0},{4.15f,8.2f,5.2f},3.6f);      // the lower belly keeps a soft, full curve into the belt
        m.groove(z,.60f,.12f*abs*front*ease(64,68,y)*ease(80.f,77.f,y));
        for(float h:{74.1f,70.2f})m.groove(y-h+.08f*z,.60f,.035f*abs*front*ease(.1f,1.2f,z)*ease(3.4f,1.2f,z));m.groove(z-(3.6f+.05f*(y-72)),.90f,.06f*abs*front*ease(65,71,y)*ease(80,75,y));}
    V3 p=m.q;m.cut(egg(p,{6.35f,navel,0},{1.0f,.36f,.36f}),.4f);m.cut(limb(p,{-8.1f,92,0},{-7.0f,69,0},1.4f,1.2f),2.2f);
}
// A woman's face on the same engine: a lower brow ridge, finer nose, fuller lips, softer jaw and a slimmer neck.
struct Woman:Person{
    Woman(const Carrier& c,const Grid& g):Person(c,g){snug=true;brow=2.5f;frown=.1f;wing=.62f;noseOut=.68f;noseWide=.72f;noseTip=.55f;noseLong=.97f;cheek=.5f;hollow=.04f;lipFull=.95f;chinOut=.75f;blush=.45f;slope=76;
        eyeX=156;eyeHalf=88;eyeY=594;lidUp=37;lidLow=21;tilt=-7;eyeball=808;mouthHalf=78;mouthY=900;mouthDrop=-3;lashes=120;lash=1.7f;liner=1.7f;irisSize=1.36f;browIn=48;browOut=246;browHairs=360;browInk=.70f;earAt={0,684,292};earSize={.74f,.80f,.80f};
        lipDark={164,78,70};lipLight={198,110,98};beard=0;}
    float radius(float v)const override{return curve(v,{{16,.01f},{17,22},{21,53},{33,97},{57,153},{90,208},{140,266},{210,320},{290,354},{369,369},{452,372},{515,369},{570,365},{630,361},{712,346},{793,320},{870,293},{940,262},{1000,230},{1050,204},{1100,186},{1140,178}});}
    float pivot(float v)const override{return curve(v,{{16,469},{192,462},{448,456},{643,462},{868,490},{977,516},{1062,528},{1140,520}});}
    float profile(float v)const override{return Person::profile(v)-9*bell(v-505,60)+5*bell(v-330,90)-7*bell(v-1050,60)*(1-chinOut);}
    float nape(float v)const override{return Person::nape(v)+34*ease(780,1010,v);}
    float browThick(float t)const override{return curve(t,{{0,4},{.15f,7.5f},{.5f,8},{.82f,5.5f},{.95f,3},{1,1.5f}});}
};
}
