#pragma once
// A single 4K set shared by the dressed body, helmet, mask and portrait.
// Keep a small unpainted band for the hand-coloured eyes and hair strands.
#define TRAVELER_SHEET_SIZE 4096
#include "craft_paint.h"
static const char* craneBands =
    "skin 2304 ink 64 clothweave 384 brocade 512 linen 256 lacquer 384 cord 192";
static void paintUji(const Band& b, vector<Px>& px, int seed) {
    if(b.name=="ink") {
        for(auto& p:px){p.c={1,1,1};p.rough=.69f;}
        return;
    }
    if(b.name!="skin") {paintBand(b,px,seed);return;}
    for(int y=0;y<b.h;y++)for(int x=0;x<SHEET;x++){
        float u=(x+.5f)/SHEET,v=(y+.5f-PAD)/(b.h-2*PAD);
        float a=TAU*(u-.5f),z=6.3f*sinf(a),h=98.65f+18.65f*v;
        float face=step3(0,.52f,cosf(a)),r=fabsf(z);
        auto soft=[](float t){return expf(-t*t);};
        float warmth=face*soft((r-3.6f)/1.5f)*soft((h-105.7f)/1.1f);
        float stubble=step3(104,101,h+.19f*r)*step3(98.9f,100.6f,h)*face;
        float fold=soft((h-106.6f-.19f*(r-2.7f))/.093f)*soft((r-3)/1.45f)*face;
        float pores=noise(u*1152,v*612,1152,612,27);
        float spots=fbm(u,v,81,42,4,114)-.5f;
        float beard=stubble*(.36f+.64f*step3(.50f,.80f,pores));
        float k=1+.066f*spots-.039f*pores-.13f*fold-.23f*beard;
        Px& p=px[(size_t)y*SHEET+x];
        p.c={k-.06f*beard,k-.135f*warmth,k-.11f*warmth};
        p.h=.14f*pores-.27f*fold+.08f*spots;
        p.rough=.73f+.09f*spots-.10f*face*soft(z/.78f)*soft((h-106.6f)/1.8f);
    }
}
