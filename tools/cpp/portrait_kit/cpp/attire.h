// Ring wear painted per wrestler: the same trunks, seven-turn belt, cords and wraps in each clan's own colours and crest.
#pragma once
#include "ringwear.h"
#include "body.h"
namespace ring {
enum Crest{Crab,Lion,Paw};
struct Dye{V3 trunk{30,40,78},belt{26,70,158},band{20,50,122},line{236,228,206},hem{176,34,30},strip0{24,60,142},strip1{44,98,196},knot{30,78,170},fold{18,42,104},cord0{112,14,16},cord1{206,44,36};Crest crest=Crab,back=Paw;V3 vest{214,86,22},vestTrim{128,24,20},vestInner{232,222,198},vestMark{128,24,20},vestSide{232,224,204};float hair=1,navel=67.6f,muscle=.6f,fat=.2f,age=0;V3 hairInk{58,38,32};};
inline Dye built(Dye d,float muscle,float fat,float age=0,V3 hairInk={58,38,32}){d.muscle=muscle;d.fat=fat;d.age=age;d.hairInk=hairInk;return d;}
struct Attire{
    const Complexion& tone;const Kit& kit;Dye dye;
    static float seg(float x,float y,float ax,float ay,float bx,float by){float dx=bx-ax,dy=by-ay,t=sat(((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy));return hypotf(x-ax-dx*t,y-ay-dy*t);}
    // a crab, one unit wide either side of the middle, y up
    static float crab(float x,float y){float u=fabsf(x);float d=(hypotf(u/.56f,(y+.10f)/.37f)-1)*.38f;d=std::min(d,seg(u,y,.36f,.12f,.60f,.36f)-.055f);
        float claw=std::max(hypotf((u-.58f)/.20f,(y-.52f)/.27f)-1,-(hypotf(u-.50f,y-.70f)-.17f)/.2f)*.2f;d=std::min(d,claw);d=std::min(d,hypotf(u-.14f,y-.36f)-.05f);d=std::min(d,seg(u,y,.14f,.18f,.14f,.34f)-.022f);
        for(int k=0;k<3;k++){float h=.03f-.16f*k,e=-.02f-.24f*k;d=std::min(d,std::min(seg(u,y,.42f,h-.05f,.70f,h+.05f)-.035f,seg(u,y,.70f,h+.05f,.80f-.06f*k,e-.13f)-.028f));}return d;}
    // a lion's face in its mane of rays, one unit wide either side
    static float lion(float x,float y){float r=hypotf(x,y),b=atan2f(x,y),ray=.70f+.25f*powf(fabsf(cosf(b*8)),1.6f);float d=(r-ray)*.55f;
        float u=fabsf(x);float eye=hypotf((u-.21f)/1.5f,y-.10f-.25f*(u-.21f))-.055f,nose=std::max(fabsf(y+.13f)-.07f,u-.12f+.9f*(-.06f-y)*.5f),mouth=std::min(seg(u,y,0,-.20f,0,-.30f),seg(u,y,0,-.30f,.20f,-.37f))-.028f,brow=seg(u,y,.09f,.23f,.34f,.31f)-.03f,face=fabsf(r-.52f)-.022f;
        return std::max(d,-std::min({eye,nose,mouth,brow,face}));}
    // a cat's paw print, one unit wide either side, y up
    static float paw(float x,float y){float u=fabsf(x);float pad=std::min((hypotf(u/.44f,(y+.34f)/.34f)-1)*.34f,(hypotf((u-.26f)/.24f,(y+.50f)/.22f)-1)*.22f);float toe=std::min((hypotf((u-.24f)/.17f,(y-.52f)/.27f)-1)*.17f,(hypotf((u-.66f)/.155f,(y-.16f)/.24f)-1)*.155f);return std::min(pad,toe);}
    static float weave(V3 p,float f){return .5f*(sinf(p.x*f)*sinf(p.y*f+.6f*p.z)+sinf(p.z*f)*cosf(p.y*f));}
    Physique made()const{return {dye.muscle,dye.fat,dye.hair,dye.age};}
    Ink skin(const Spot& s)const{
        Ink k=ring::flesh(s,tone);V3 p=s.p;float z=fabsf(p.z);auto stain=[&](V3 c,float w){k.color=mix(k.color,c,sat(w));};
        if(s.area==HandSkin||p.y<66&&kit.rig.isArm(p)){{float low=ease(66.f,62.f,p.y);stain(tone.blood,.24f*ease(60,56,p.y)+.10f*low);k.height+=.010f*low*turbulence(V3{p.x*7,p.y*3,p.z*7});}bodyskin(k,s,tone,made(),true,s.area==HandSkin,kit.vested,dye.hairInk);return k;}
        if(!kit.vested&&z<9.6f&&p.x>3&&p.y>78&&p.y<90){V3 o{p.x*.0f,p.y-83.5f+1.4f*ease(.42f,.95f,dye.fat),z-5.6f-.4f*ease(.42f,.95f,dye.fat)};   /* a heavy chest carries it lower and further out */ float r=hypotf(o.y,o.z);float ar=ease(.86f,.66f,r+.10f*turbulence(p*3.f)),n=ease(.27f,.16f,r);stain({150,84,64},.74f*ar);stain({136,70,56},.5f*n);k.height+=.055f*n+.012f*ar*ease(.30f,.12f,cells(p*7.f));}
        stain({150,80,58},.75f*bell(p.y-dye.navel,.55f)*bell(p.z,.7f)*ease(5,8,p.x));                                   // navel
        stain(tone.blood,.20f*bell(p.y-33.5f,3.f)*ease(1,3,p.x)+.22f*bell(p.y-77,2.4f)*ease(-1,-2.6f,p.x)*float(kit.rig.isArm(p))+.12f*ease(95,91,p.y)*bell(p.y-91,3)*ease(9,11,z));
        k.height+=.020f*bell(p.y-77,1.8f)*ease(-1,-2.4f,p.x)*float(kit.rig.isArm(p))*sinf(p.y*7+turbulence(p*2.f)*5);
        bodyskin(k,s,tone,made(),kit.rig.isArm(p),false,kit.vested,dye.hairInk);return k;
    }
    Ink cloth(const Spot& s)const{
        V3 p=s.p;Ink k;float thread=weave(p,58),slub=turbulence(p*3.f),wear=turbulence(p*.8f);k.rough=.80f;k.height=.0045f*thread+.004f*turbulence(p*24.f);
        V3 navy=dye.trunk,royal=dye.belt,cream{232,224,202},red=dye.hem;float shade=1+.10f*thread+.16f*slub+.10f*wear;
        auto dirt=[&](float w){k.color=mix(k.color,{126,104,78},sat(w));};float ao=.45f+.55f*ease(0,.9f,s.ao);
        if(s.area==Trunks){k.color=navy*shade;float e=p.y-42.6f;float hem=ease(1.30f,1.24f,e);k.color=mix(k.color,red*shade,hem);k.height+=.020f*bell(e-1.42f,.05f)-.022f*bell(e-1.27f,.03f);float st=fabsf(remainderf(atan2f(fabsf(p.z)-5.2f,p.x)*22,1.f));k.color=mix(k.color,cream*.8f,bell(e-1.52f,.035f)*ease(.36f,.30f,st)*.8f);float side=ease(.10f,.05f,fabsf(p.x+.4f))*ease(7,8,fabsf(p.z));k.height-=.02f*side;dirt(.10f*ease(47,43,p.y)*(.5f+slub));}
        else if(s.area==Vest){float e=kit.edge(p),l=kit.lapel(p);bool in=kit.open(p)&&l>.86f;k.color=(in?dye.vestInner:dye.vest)*shade;float z=fabsf(p.z),flank=z<4?9.f:fabsf(p.x+.2f)-1.0f-.075f*(88-p.y)+9*ease(85.5f,87,p.y);if(!in&&flank<.2f)k.color=mix(k.color,dye.vestSide*shade,ease(.02f,-.02f,flank));float trim=std::max({in&&e>-.72f&&p.y>88?0.f:ease(-.78f,-.72f,e),in?0.f:ease(.90f,.84f,l),ease(.22f,.18f,fabsf(flank-.1f))});k.color=mix(k.color,dye.vestTrim*shade,trim);
            float seam=in?0.f:std::max(bell(e+.92f,.035f),bell(l-1.05f,.035f)),stitch=ease(.34f,.28f,fabsf(remainderf((p.y+p.z*.7f+p.x*.4f)*2.6f,1.f)));k.color=mix(k.color,V3{236,206,140},.75f*seam*stitch);k.height+=.014f*seam*stitch-.018f*std::max(bell(e+.75f,.03f),bell(l-.87f,.03f));
            if(in){float r=p.y+.35f*fabsf(p.z);k.height+=.012f*sinf(r*9);k.color=k.color*(1-.05f*(.5f+.5f*sinf(r*9)));}
            if(p.x<-1){float w=ease(.035f,-.02f,dye.back==Paw?paw(p.z/2.9f,(p.y-85.4f)/2.9f):crab(p.z/3.3f,(p.y-84.8f)/3.3f)),st=.5f+.5f*sinf((p.z+p.y)*34);k.color=mix(k.color,dye.vestMark*(.88f+.16f*st),w);k.height+=.022f*w*(.7f+.3f*st);}
            k.height-=.03f*bell(fabsf(flank-.1f)-.24f,.03f);k.rough=.76f;}
        else if(s.area==Belt){float a=tau*s.s-3.14159f,v=s.w;float girthLen=62,n=20,cell=girthLen/n,x=(s.s*n-floorf(s.s*n)-.5f)*cell,h=(.51f-v)*16;                   // units along and up the belt
            bool face=v>.17f&&v<.86f;k.color=royal*shade;k.rough=.62f;float band=ease(2.50f,2.44f,fabsf(h));k.color=mix(k.color,dye.band*shade,band*face);
            float pipe=std::max(bell(fabsf(h)-2.62f,.07f),0.f);float white=0;if(face){float dx=x/1.42f,dy=h/1.42f;white=std::max(white,ease(.02f,-.02f,dye.crest==Lion?lion(dx,dy):crab(dx*1.12f,dy*1.12f+.02f)));for(int o:{-1,0,1}){float rx=x-o*cell,r=hypotf(rx,h);white=std::max(white,ease(.075f,.045f,fabsf(r-1.95f)));}white=std::max(white,ease(.10f,.06f,fabsf(fabsf(h)-2.62f)));}
            float stitch=.5f+.5f*sinf((x+h)*46);k.color=mix(k.color,dye.line*(.90f+.10f*stitch),white);k.height+=.030f*white*(.75f+.25f*stitch);k.rough=mix(k.rough,.48f,white);(void)a;(void)pipe;dirt(.10f*sat(wear+.1f));}
        else if(s.area==Strip){float x=(2*s.s-1);k.color=mix(dye.strip0,dye.strip1,.5f+.5f*sinf(x*16))*shade;k.rough=.66f;k.height+=.012f*sinf(s.w*300)*.3f;k.color=mix(k.color,cream*.92f,ease(.93f,.95f,fabsf(x))*.0f);}
        else if(s.area==Knot){k.color=dye.knot*shade;float t=s.w;float bar=std::max(bell(t-.30f,.02f),bell(t-.88f,.02f));k.color=mix(k.color,dye.fold*shade,.8f*bar);k.rough=.64f;k.height+=.02f*sinf(s.s*tau*9);}
        else if(s.area==Cord){float tw=.5f+.5f*sinf(tau*(s.w*26+s.s*2));k.color=mix(dye.cord0,dye.cord1,.25f+.75f*tw)*(1+.12f*thread);k.height+=.030f*tw;k.rough=.56f;}
        else if(s.area==Bead){k.color=V3{214,160,58}*(1+.1f*slub);k.rough=.30f;k.metal=.85f;}
        else if(s.area==Wrap){float z=fabsf(p.z)-5.6f,a=atan2f(z,p.x+1),y=p.y/1.55f+.16f*sinf(a)+.10f*a,f=y-floorf(y);k.color=cream*(1+.6f*(shade-1));float leg=ease(6,8,p.y);k.height+=leg*(.05f*f);k.color=mix(k.color,V3{170,150,118},leg*.55f*ease(.10f,.01f,std::min(f,1-f)));
            k.color=mix(k.color,red*shade,ease(18.7f,18.8f,p.y));float sole=ease(.95f,.85f,p.y+.05f*slub);k.color=mix(k.color,V3{140,106,66}*shade,sole);k.height+=.03f*bell(p.y-.95f,.09f);float split=bell(z+1.0f,.055f)*ease(3.0f,3.8f,p.x);k.color=mix(k.color,V3{120,104,80},.8f*split);k.height-=.06f*split;dirt(.30f*ease(5,1,p.y)*(.55f+1.2f*slub));}
        k.color=k.color*ao;return k;
    }
};
}
