// Facial hair at skin level: what is seen of a beard before a single hair stands off the face.
// Roots under the skin cool and darken it, each short hair is a tapered stroke lying the way hair grows there, stands a little proud and breaks the skin's shine.
// Used alone it is stubble; under a grown beard or moustache it is the ground the hairs stand on, so they never look stuck to a bare cheek.
#pragma once
namespace ring {
struct Stubble{V3 ink{52,34,28};float length=1,cell=4.7f,shade=.45f,cover=.64f,rough=.13f,pepper=0;};     // hair colour, length, spacing (portrait units), cool cast, how dark single hairs are, dulled shine, share of dark hairs in a grey beard
template<class I> void follicles(I& k,float x0,float y0,float w,const Stubble& b){
    if(w<.01f)return;w=std::min(w,1.f);
    V3 cool{k.color.x*.78f,k.color.y*.82f,k.color.z*.86f};k.color=mix(k.color,cool,b.shade*w*(.82f+.36f*noise(int(floorf(x0/19)),int(floorf(y0/17)))));
    const float c=b.cell;const int i0=int(floorf(x0/c)),j0=int(floorf(y0/c)),up=int(ceilf(6.f*b.length/c));float best=0,tint=1;
    for(int j=j0-up;j<=j0+1;j++)for(int i=i0-2;i<=i0+2;i++){
        if(noise(i*3+1,j*5+2)>.35f+.65f*w)continue;
        float x=(i+noise(i,j))*c,y=(j+noise(i+77,j))*c,g=1.57f+sign(x0)*.5f*sat(fabsf(x0)/300)+.9f*(noise(i,j+33)-.5f),L=(1.8f+3.6f*noise(i+5,j+9))*b.length,dx=x0-x,dy=y0-y;
        float q=clampf(dx*cosf(g)+dy*sinf(g),0,L),f=q/L,d=hypotf(dx-q*cosf(g),dy-q*sinf(g)),r=(.22f+.28f*noise(i+3,j+4))*(1-.75f*f*f);
        float h=ease(r+.5f,r-.22f,d)*(.65f+.35f*noise(i+9,j))*(1-.25f*f);if(h>best){best=h;tint=(.80f+.40f*noise(i+21,j+5))*(noise(i+13,j+61)<b.pepper?.42f:1.f);}}
    k.color=mix(k.color,b.ink*tint,best*b.cover*sat(w*1.8f));k.height+=.006f*best*w;k.rough=std::min(.92f,k.rough+b.rough*w);k.thick=mix(k.thick,.90f,.6f*w);
}}
