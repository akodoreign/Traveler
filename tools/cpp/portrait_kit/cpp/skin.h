// Living skin in the round: used by faces, throats, bodies and hands alike. Pores, fine lines, freckles, scars and lips.
// The game's skin shader reads roughness, a normal map and how thick the flesh is (light shows through where it is thin), so everything here ends in those.
#pragma once
#include "bake.h"
namespace ring {
struct Complexion{V3 base{214,148,104},blood{196,98,74},deep{150,86,56};float oil=.5f,mottle=1;V3 moles{2,5,8};};
// zone: how open the pores are (nose 1.5, cheeks 1.1, body .6). bare: 1 for ordinary skin, 0 where there are no pores at all (lips, scars).
inline Ink flesh(const Spot& s,const Complexion& c,float zone=.6f,float bare=1){
    V3 p=s.p;Ink k;float broad=turbulence(p*.55f),mid=turbulence(p*2.3f+V3{9,2,4}),fine=turbulence(p*11.f+V3{3,8,1});
    k.color=c.base+V3{15,14,12}*(2*broad*c.mottle)+V3{12,3,1}*(2.6f*mid*c.mottle)+V3{12,11,10}*(1.9f*fine);
    k.color=mix(k.color,c.blood,.10f*sat(.5f+2.2f*turbulence(p*1.1f+V3{4,4,9}))*c.mottle);
    // Pores: small sharp pits of many sizes, wider and deeper where the skin is oily, never two alike.
    int id=0;float d=cells(p*15.f,&id),wide=(.17f+.27f*noise(id,41))*mix(.80f,1.18f,sat(zone/1.5f)),pit=bare*powf(ease(wide,wide*.12f,d),1.5f)*(.45f+.55f*noise(id,43));
    // Fine lines: the net of tiny furrows that joins the pores.
    Pair w=nearest(p*23.f+V3{5,1,7});float net=ease(.16f,.02f,w.second-w.first)*bare,line=turbulence(V3{p.x*20,p.y*9,p.z*20});
    k.height=-(.0050f+.0045f*zone)*pit-.0016f*net+.0075f*line*mix(.35f,1.f,bare)+.0045f*turbulence(p*34.f)*bare;
    k.color=k.color-V3{10,12,11}*((.35f+.40f*zone)*pit)-V3{3,4,4}*net;
    int mole=0;float m=cells(p*.36f+c.moles,&mole);if(noise(mole,5)>.72f){float r=.012f+.014f*noise(mole,6),q=ease(r,r*.55f,m);k.color=mix(k.color,V3{98,56,40},.8f*q);k.height+=.012f*q;}
    // Oil lies on the ridges and shines, the pits stay dull.
    k.rough=clampf(mix(.60f,.44f,c.oil)-.03f*(zone-.6f)+.05f*fine+.11f*pit+.03f*net-.012f,.33f,.68f);
    k.color=mix(k.color,product(k.color,V3{.80f,.66f,.60f}),.62f*(1-ease(.05f,.85f,s.ao)));
    return k;
}
// A scar follows a line on the face, given in portrait units (side, down). Age 0 is fresh and red, 1 is healed and pale. Depth below 0 is sunken, above 0 raised.
struct Scar{vector<XY> path;float width=4,depth=-.030f,age=.9f;};
struct Marks{
    float freckles=0;V3 melanin{.70f,.53f,.42f};vector<Scar> scars;          // freckles: 0 none, .4 light, 1 many
    struct Hit{float core=0,rim=0,age=1,depth=0;};
    Hit scar(float x,float v)const{Hit h;for(auto& c:scars){float total=0,best=1e9f,where=0;for(size_t i=1;i<c.path.size();i++)total+=hypotf(c.path[i].x-c.path[i-1].x,c.path[i].y-c.path[i-1].y);
            float X=x+2.6f*cloud({x*.09f,v*.09f,3}),Y=v+2.6f*cloud({x*.09f,v*.09f,8}),run=0;
            for(size_t i=1;i<c.path.size();i++){XY a=c.path[i-1],b=c.path[i];float dx=b.x-a.x,dy=b.y-a.y,L=std::max(1e-3f,hypotf(dx,dy)),t=sat(((X-a.x)*dx+(Y-a.y)*dy)/(L*L)),q=hypotf(X-a.x-dx*t,Y-a.y-dy*t);if(q<best){best=q;where=(run+t*L)/total;}run+=L;}
            float half=c.width*.5f*(.28f+.72f*sqrtf(sat(sinf(where*3.14159f))))*(.85f+.6f*cloud({x*.16f,v*.16f,1})),core=ease(half*1.25f,half*.45f,best);
            if(core>h.core||h.core==0){h.core=std::max(h.core,core);h.rim=std::max(h.rim,bell(best-half*1.55f,half*.55f+.4f));h.age=c.age;h.depth=c.depth;}}return h;}
    // Scar tissue: no pores, tight and shiny, dense, so less light comes through it.
    static void heal(Ink& k,const Hit& h,const Complexion& c){if(h.core+h.rim<=.001f)return;
        V3 fresh{186,78,66},old=mix(c.base*1.10f+V3{6,8,10},c.blood,.22f);k.color=mix(k.color,mix(fresh,old,h.age),h.core*mix(.85f,.62f,h.age));k.color=mix(k.color,product(k.color,V3{.80f,.62f,.56f}),h.rim*mix(.8f,.55f,h.age));
        k.height+=h.depth*h.core-h.depth*.30f*h.rim;k.rough=std::max(.27f,k.rough-.14f*h.core);k.thick=mix(k.thick,1.f,.6f*h.core);}
    // Freckles are colour inside the skin: no bump, the pores stay, and they stop a little of the light.
    void freckle(Ink& k,V3 p,float where)const{float much=freckles*where;if(much<=.004f)return;float all=0;int n=0;
        for(float scale:{2.7f,4.3f,6.6f}){int id=0;float d=cells(p*scale+V3{float(n)*7,2,5},&id)+.10f*cloud(p*scale*5.f);n++;if(noise(id,17)>much*1.15f)continue;float r=.13f+.17f*noise(id,19);all=1-(1-all)*(1-ease(r,r*.35f,d)*(.30f+.50f*noise(id,23)));}
        k.color=product(k.color,mix(V3{1,1,1},melanin,all));k.rough+=.03f*all;k.thick=mix(k.thick,1.f,.35f*all);}
};
// Lips: no pores but upright furrows between small pillows, crossed by faint lines. Dry at the border, wet toward the mouth, and thin enough for the blood to show.
// lip: soft mask 0..1. u, v: place in the portrait. in: 0 at the border, 1 where the lips meet. dry: 0 moist, 1 chapped.
inline void lipskin(Ink& k,float u,float v,float centre,float lip,float in,float dry){if(lip<=.001f)return;
    float fan=u*(1-.0040f*fabsf(v-centre)),warp=7.f*cloud({u*.05f,v*.05f,2})+2.4f*cloud({u*.16f,v*.13f,6}),a=(fan+warp)/6.1f,b=(fan-.7f*warp)/2.9f;
    float pillow=powf(fabsf(sinf(a*3.14159f)),.55f),minor=powf(fabsf(sinf(b*3.14159f)),.7f),across=cloud({(u+warp)*.10f,v*.34f,4})+.5f,h=.62f*pillow+.24f*minor+.14f*across;
    k.height+=lip*(.0085f+.006f*dry)*(h-.7f)*mix(1.f,.55f,in);k.color=mix(k.color,product(k.color,V3{.78f,.62f,.62f}),lip*.55f*sat(1-h)*(1+.4f*dry));
    float gloss=mix(mix(.34f,.16f,in),mix(.50f,.30f,in),dry)+.13f*sat(.85f-h);k.rough=mix(k.rough,gloss,ease(.15f,.85f,lip));k.thick=mix(k.thick,.80f,lip);}
}
#include "beard.h"
