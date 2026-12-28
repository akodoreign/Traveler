#pragma once
// Adapted portrait translator. Shared WIC RGBA buffer, registered frontal
// landmarks instead of a bounding box which includes the shoulders.
namespace ring {
struct NoseBridgeParams {
    float bridgeHeight;     // Overall forward Z projection (-0.015f to +0.025f)
    float bridgeWidth;      // Lateral X width multiplier (0.75f to 1.35f)
    float dorsalBump;       // Aquiline/Roman hump at mid-upper bone (-0.01f to +0.015f)
    float bumpPosition;     // Normalized Y position of bump along bridge (0.25f = upper, 0.65f = lower)
    float radixDepth;       // Depth between eyebrows (-0.01f to +0.01f)
    float tipTilt;          // Upward/downward tip rotation (-0.015f to +0.015f)
};

inline float smoothFalloff(float dist, float radius) {
    if (dist >= radius) return 0.0f;
    float t = 1.0f - (dist / radius);
    return t * t * (3.0f - 2.0f * t);
}


template<class Camera>
bool extractNoseBridgeFromPortrait(const Image& im,const Camera& c,NoseBridgeParams& outParams) {
    const int w=im.w,h=im.h;
    if(w<64||h<64||im.d.size()!=size_t(w)*h*4)return false;
    const uint8_t* pixels=im.d.data();
    int cx=int(c.mid),faceW=int(4.6f*c.irisX);
    auto rawLum = [&](int x, int y) {
        x = std::clamp(x, 0, w - 1);
        y = std::clamp(y, 0, h - 1);
        size_t i = (static_cast<size_t>(y) * w + x) * 4;
        return 0.299f * srgbToLinear(pixels[i]) + 0.587f * srgbToLinear(pixels[i + 1]) + 0.114f * srgbToLinear(pixels[i + 2]);
    };


    auto getLum=[&](int x,int y){
        float L=0;for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++)L+=rawLum(x+i,y+j);
        return L/25.f;
    };
    int nasionY=int(c.irisY),tipY=int(c.noseY-.15f*(c.noseY-c.irisY));
    int spanY   = std::max(4, tipY - nasionY);
    int halfProbeW = std::max(4, faceW / 8);

    // Measure dorsal ridge highlight prominence and width along the nasal bridge
    float sumRidgeContrast = 0.0f;
    float sumHighlightHalfW = 0.0f;
    float maxBumpContrast = 0.0f;
    float maxBumpTY = 0.45f;

    for (int step = 0; step <= 10; ++step) {
        float tY = static_cast<float>(step) / 10.0f;
        int y = nasionY + static_cast<int>(tY * spanY);

        // Peak brightness near nasal centerline vs lateral nasal wall brightness
        float centerLum = 0.0f;
        int peakX = cx;
        for (int dx = -halfProbeW / 2; dx <= halfProbeW / 2; ++dx) {
            float l = getLum(cx + dx, y);
            if (l > centerLum) { centerLum = l; peakX = cx + dx; }
        }

        float sideLum = 0.5f * (getLum(peakX - halfProbeW, y) + getLum(peakX + halfProbeW, y));
        float contrast = std::max(0.0f, centerLum - sideLum);
        sumRidgeContrast += contrast;

        // Track mid-upper bone bump (tY between 0.20 and 0.65)
        if (tY >= 0.20f && tY <= 0.65f && contrast > maxBumpContrast) {
            maxBumpContrast = contrast;
            maxBumpTY = tY;
        }

        // Measure half-width where luminance drops halfway from center ridge to side wall
        float halfThresh = sideLum + contrast * 0.5f;
        int spreadPx = 1;
        while (spreadPx < halfProbeW && getLum(peakX + spreadPx, y) > halfThresh) {
            spreadPx++;
        }
        int left=1;
        while(left<halfProbeW && getLum(peakX-left,y)>halfThresh)++left;
        sumHighlightHalfW += .5f*(left+spreadPx)/std::max(1,faceW);
    }

    float avgContrast = sumRidgeContrast / 11.0f;
    float avgNormWidth = sumHighlightHalfW / 11.0f;

    // Radix depth from shadow contrast right between the eyes (nasionY)
    float nasionCenter = getLum(cx, nasionY);
    float browSide = 0.5f * (getLum(cx - halfProbeW, nasionY) + getLum(cx + halfProbeW, nasionY));
    float radixDelta = nasionCenter - browSide;

    // Subnasale shadow under tip estimates upward vs downward tip tilt
    float underTipLum = getLum(cx, tipY + std::max(2, spanY / 6));
    float tipLum      = getLum(cx, tipY);
    float underShadow = tipLum - underTipLum;

    outParams.bridgeHeight = std::clamp((avgContrast - 0.04f) * 0.16f, -0.012f, 0.022f);
    outParams.bridgeWidth  = std::clamp(0.78f + avgNormWidth * 4.5f, 0.75f, 1.32f);
    outParams.dorsalBump   = std::clamp((maxBumpContrast - avgContrast) * 0.12f, -0.006f, 0.012f);
    outParams.bumpPosition = maxBumpTY;
    outParams.radixDepth   = std::clamp(radixDelta * 0.06f, -0.008f, 0.008f);
    outParams.tipTilt      = std::clamp((0.05f - underShadow) * 0.12f, -0.012f, 0.012f);


    return true;
}
// Map metres to offsets on the existing nose, not an unsculpted plane.
// Bound light-dependent estimates, particularly on the scar and under the tip.
inline NoseBridgeParams registerBridge(NoseBridgeParams raw) {
    NoseBridgeParams p=raw;
    p.bridgeHeight=.0021f+.055f*raw.bridgeHeight;
    p.bridgeWidth=1.14f+.27f*(raw.bridgeWidth-1.f);
    p.dorsalBump=.035f*raw.dorsalBump;
    p.radixDepth=.0009f+.06f*raw.radixDepth;
    p.tipTilt=.044f*raw.tipTilt;
    printf("NOSE height %.3f mm width %.4f bump %.3f mm at %.2f radix %.3f mm tilt %.3f mm\n",
        1000*p.bridgeHeight,p.bridgeWidth,1000*p.dorsalBump,p.bumpPosition,1000*p.radixDepth,1000*p.tipTilt);
    return p;
}
// Work in the native portrait axes. The supplied dimensions describe the
// target profile. The neutral field contains no legacy bridge, wing or tip.
inline float deformNoseBridge(float neutral,float u,float v,float sz,
    const NoseBridgeParams& n,float flare,float scale,float projection,bool rounded=false){
    if(u>=120||v<=496||v>=839)return neutral;
    float tip=766.f-100*n.tipTilt/.01338f;
    float t=(v-568.f)/(tip-568.f),lower=ease(.74f,1.f,t);
    float root=860.f+100*n.radixDepth/sz*.27f;
    float apex=871.f+80*projection/sz;
    float radius=mix(39.f*n.bridgeWidth,49.f*flare,lower);
    float target;
    if(t<0)target=mix(875.f,root,ease(508.f,568.f,v));
    else if(t<.76f)target=mix(root,apex,t);
    else{
        // Tangent to the straight bridge at .76, level at the tip.
        float r=sat((t-.76f)/.24f);
        target=mix(root,apex,.76f+.24f*r*(1+r-r*r));
    }
    // Broad bony rise with a smooth fall to the tip. The narrow Gaussian
    // formerly made the tall male profile turn backwards halfway down.
    float crest=std::clamp(n.bumpPosition,.32f,.58f);
    float bump=80*n.dorsalBump/sz*ease(-.08f,crest,t)*ease(1.f,crest,t);
    float bridge=80*n.bridgeHeight/sz*sq(sinf(sat(t)*3.14159265f))*ease(.008f,0.f,n.dorsalBump);
    float center=mix(target+bridge+bump,875.f,ease(tip-9,826.f,v));
    if(rounded){
        // Tangent join from the straight dorsum to a rounded tip and septum.
        // Match the underside and nostril centres to the portrait albedo.
        float roll=sat((v-tip+34.f)/34.f);
        if(v>tip-34.f && v<tip){
            float slope=(apex-root)*34.f/(tip-568.f);
            center=apex-slope*sq(1-roll)*(1+roll)+bridge;
        }
        if(v>=tip){
            float s=sat((v-tip)/(820.f-tip));
            center=mix(apex,neutral,s*s*(3-2*s));
        }
        radius=mix(radius,62.f,ease(.60f,.96f,t));
        float radial=expf(-sq(u/radius));
        float envelope=ease(496,534,v)*ease(836,812,v)*ease(120,96,u);
        float ala=bell(u-62*flare,22)*bell(v-780,28);
        float naris=bell(u-36,14)*bell(v-801,10);
        return mix(neutral,center,radial*envelope)+envelope*scale*(35*ala-19*naris);
    }
    if(n.dorsalBump>.005f){
        // Round the veteran's tip through the columella with a C1
        // transition into the subnasale. This replaces the lower profile.
        const float start=.95f;
        if(t>start){
            float q=sat((t-start)/(1.18f-start));
            float join=888.f;
            float cap=apex-2.2f;
            float underside=mix(cap,join,q*q*(3-2*q))+7*q*(1-q)*(1-q);
            float septum=mix(join,neutral,ease(1.18f,1.29f,t));
            center=mix(center,t>1.18f?septum:underside,ease(start,1.01f,t));
            radius=mix(radius,29.f,ease(.97f,1.18f,t));
        }
    }
    float radial=expf(-sq(u/radius));
    float dorsum=mix(neutral,center,radial*ease(496,534,v)*ease(836,812,v));
    float wing=bell(u-50*flare,23)*bell(v-780,24);
    float opening=bell(u-31*flare,12)*bell(v-798,10);
    return dorsum+scale*(26*wing-14*opening);
}
}
