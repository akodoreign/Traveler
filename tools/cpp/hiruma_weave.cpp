// Field Sumai. Warp and weft for Hiruma's wraps, cut panels and bound seams.
// cl /std:c++20 /O2 /EHsc hiruma_weave.cpp. Input is the existing Crab seal.
#include "png.h"

namespace {
constexpr int N = 4096;
constexpr F3 navy{19,44,76}, blue{30,76,127}, slate{109,136,157};
constexpr F3 red{159,49,37}, brick{192,67,45}, ash{179,194,198}, dark{15,26,44};
float fract(float x) {return x-std::floor(x);}
float strand(float u) {return std::abs(fract(u)-.5f);}
F3 tint(F3 a, F3 b, float t) {
    for(int i=0;i<3;i++) a[i] += (b[i]-a[i])*t;
    return a;
}
F3 border(float s, float t, F3 base) {
    if (t<.011f) return dark;
    if (t<.024f) return slate;
    if (t<.061f) return red;
    if (t<.076f) return dark;
    if (t<.091f && fract(116*s)<.62f) return ash;
    return base;
}
F3 thread(int x, int y, Image &seal) {
    float u=(x+.5f)/2048, v=(y+.5f)/2048;
    if(u<1 && v<1) {
        // Shoulder panels above the waist. No painted skin anywhere on the atlas.
        if(v>.68f) return navy;
        float d=std::abs(u-.5f);
        F3 base=tint(blue,navy,std::clamp(1.8f*d,0.f,1.f));
        float fold=std::abs((.53f-v)-.52f*(u-.37f));
        if(fold<.020f) base=slate;
        if(fold<.013f) base=navy;
        return base;
    }
    if(u>=1 && v<.5f) {
        // The wrap has its own full-width UVs running from hem to neckline.
        u-=1; v*=2;
        float d=std::abs(u-.5f), rib=std::abs(v-.29f-(u-.5f)*1.54f);
        F3 base=tint(blue,navy,.38f+.23f*std::cos(12.56637f*u));
        // Sashiko on the bias, with thread breaks at each intersection.
        if (strand(32*u+9*v)<.042f || strand(32*u-9*v)<.042f)
            base=tint(base,slate,.28f);
        if(d<.236f && rib<.10f) base=navy;
        if(d<.236f && rib<.014f) base=slate;
        if(d<.236f && rib<.007f) base=ash;
        if (v<.093f || v>.907f) base=border(u,std::min(v,1-v),base);
        int sx=x-3072+seal.w/2, sy=1023-y-542+seal.h/2;
        if(sx>=0 && sx<seal.w && sy>=0 && sy<seal.h){
            auto s=seal.at(sx,sy);
            base=tint(base,{float(s[0]),float(s[1]),float(s[2])},s[3]/255.f);
        }
        return base;
    }
    if(u>=1 && v<1.25f) {
        u-=1; v=(v-.5f)/.75f;
        if(v>.57f) {
            float t=fract((v-.713f)*20.f+strand(u)*.86f);
            return v<.74f ? red : tint(slate,ash,.35f+.55f*t);
        }
        float d=std::abs(u-.73f);
        F3 c=d<.068f ? blue : navy;
        if(d<.054f && strand(74*d+15*v)<.16f) c=slate;
        if(d<.012f) c=red;
        return border(u, (.318f-v)*3.2f,c);
    }
    if(u<1 && v<1.25f){
        v=(v-1)*4;
        F3 c=tint(red,brick,.52f+.29f*std::cos(6.283f*(3*v+u)));
        float edge=std::min(v,1-v);
        if(edge<.075f) c=navy;
        if(edge<.035f) c=ash;
        if(edge>.08f && edge<.093f && fract(133*u)<.65f) c=slate;
        if(strand(3*v+.5f)<.042f) c=tint(c,dark,.5f);
        return c;
    }
    if(v<1.5f && u<.5f) return tint(red,brick,.35f+.48f*strand(6*u));
    if(v<1.5f && u<1) return slate;
    if(v<1.5f && u<1.5f) return v>1.444f ? dark : slate;
    return navy;
}
}
int main(int argc, char **argv) {
    if(argc!=3) return 2;
    CoInitializeEx(nullptr,COINIT_MULTITHREADED);
    try {
        Com<IWICImagingFactory> f;
        ok(CoCreateInstance(CLSID_WICImagingFactory,nullptr,CLSCTX_INPROC_SERVER,IID_PPV_ARGS(&f)),"WIC");
        Image seal=read(f.p,argv[1]), out{N,N,vector<uint8_t>(N*N*4,255)};
        for(int y=0;y<N;y++) for(int x=0;x<N;x++){
            if(y>=3072 || (x>=3072 && y>=2560)) continue;
            auto c=thread(x,y,seal);
            const int offset=((x/3+y/3)&1) ? x : y;
            float light=1.f+.042f*(float(offset%3)-1)+.023f*std::sin((x+2*y)*.077f);
            for(int k=0;k<3;k++) out.at(x,y)[k]=uint8_t(std::clamp(c[k]*light+.5f,0.f,255.f));
        }
        write(f.p,argv[2],out);
    } catch(const std::exception &e){std::fprintf(stderr,"%s\n",e.what()); return 1;}
    CoUninitialize();
}
