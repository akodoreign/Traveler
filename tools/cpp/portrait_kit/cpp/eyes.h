// The eye itself: an iris of fine fibres round the pupil, and a white with small branching veins. Painted in the round, so it has no seam.
#pragma once
#include <random>
#include "skin.h"
namespace ring {
// Veins of one eye, walked from the two corners toward the iris in portrait units (22 across the iris). They thin out, branch, and stop before the iris.
struct Veins{
    static constexpr int W=800,H=360;static constexpr float cell=.25f;vector<float> m=vector<float>(W*H);
    explicit Veins(int seed){int k=seed*131;auto rnd=[&]{return noise(++k,seed);};
        auto dot=[&](float x,float y,float r,float s){float cx=x/cell+W*.5f,cy=y/cell+H*.5f,R=r/cell+.8f;for(int j=std::max(0,int(cy-R));j<=std::min(H-1,int(cy+R)+1);j++)for(int i=std::max(0,int(cx-R));i<=std::min(W-1,int(cx+R)+1);i++){float d=hypotf(i-cx,j-cy);float& q=m[size_t(j)*W+i];q=std::max(q,s*sat(1-d/R));}};
        std::function<void(float,float,float,float,float,int)> walk=[&](float x,float y,float turn,float thick,float strong,int steps){
            for(int i=0;i<steps;i++){float r=hypotf(x,y);if(r<27)return;dot(x,y,thick,strong*ease(27,52,r));turn+=(rnd()-.5f)*.50f;turn+=.05f*sinf(atan2f(-y,-x)-turn);x+=cosf(turn)*.5f;y+=sinf(turn)*.5f;thick*=.9955f;if(thick<.16f)return;
                if(i>14&&rnd()<.034f)walk(x,y,turn+(rnd()<.5f?.6f:-.6f),thick*.70f,strong*.75f,steps-i);}};
        for(int side:{-1,1})for(int n=0;n<8;n++){float y=(n+rnd()-4)*5.5f;walk(side*(84+10*rnd()),y,(side>0?3.14159f:0)+(rnd()-.5f)*.7f,.42f+.42f*rnd(),.55f+.45f*rnd(),130);}}
    float at(float x,float y)const{float i=x/cell+W*.5f,j=y/cell+H*.5f;if(i<1||j<1||i>=W-2||j>=H-2)return 0;int a=int(i),b=int(j);i-=a;j-=b;auto q=[&](int c,int d){return m[size_t(b+d)*W+a+c];};return mix(mix(q(0,0),q(1,0),i),mix(q(0,1),q(1,1),i),j);}
};
// x, y: from the middle of the iris, down is positive. R: its radius. edge: 0 in the middle of the opening, 1 at either corner.
inline V3 iris(float x,float y,float R,V3 I){
    const float r=hypotf(x,y)/R,pupil=.44f,q=(r-pupil)/(1-pupil),phi=atan2f(y,x);float t=phi+.20f*cloud({cosf(phi)*2,sinf(phi)*2,r*3}),c=cosf(t),s=sinf(t);
    auto strong=[](float v){return sat(v*1.9f+.5f);};float fibre=.60f*strong(cloud({c*26,s*26,r*2.2f}))+.40f*strong(cloud({c*11,s*11,r*3.1f+9}));
    float crypt=ease(.12f,.30f,cloud({c*4.2f,s*4.2f,r*5+3}))*bell(q-.52f,.26f);fibre*=1-.65f*crypt;float frill=bell(q-.30f-.12f*cloud({c*7,s*7,5}),.085f);
    V3 inner=mix(I*1.55f,V3{196,128,56},.20f),k=mix(inner,I*1.05f,sat(q*1.25f+(fibre-.5f)*.35f));k=k*(.48f+.92f*fibre+.30f*frill)*(1+.34f*ease(-.4f,.9f,y/R));
    k=mix(k,I*.20f,.88f*ease(.76f,1.f,r));k=mix(k,I*.30f,.7f*bell(r-.475f,.03f));return mix(k,V3{9,7,7},ease(.475f,.43f,r));}
inline V3 white(float x,float y,float R,float edge,float red,const Veins& veins){
    V3 k=mix(V3{209,196,185},V3{166,102,86},edge*edge*.80f)+V3{5,3,2}*(3*cloud({x*.06f,y*.09f,2}))+V3{2,-3,-6}*ease(.3f,1.f,edge);
    k=mix(k,V3{176,54,44},sat(.95f*red*veins.at(x,y)));k=mix(k,V3{190,128,112},.10f*red);float r=hypotf(x,y)/R;return k*(1-.24f*bell(r-1.05f,.11f));}
}
