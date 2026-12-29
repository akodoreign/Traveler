// Adapted from the supplied portrait_skin_extractor.cpp. WIC delivers RGBA8.
// Registered detail cameras anchor the probes, avoiding hair ribbons and clothing.
#pragma once
namespace ring {
struct Color3 {
    float r, g, b;
};

struct PhotorealSkinStyle {
    Color3 baseSkinLinear    = { 0.56f, 0.36f, 0.26f };
    Color3 cheekBlushTint    = { 0.88f, 0.52f, 0.48f };
    Color3 lipVascularTint   = { 0.68f, 0.28f, 0.27f };
    Color3 melaninFreckle    = { 0.34f, 0.17f, 0.09f };
    Color3 hairColorLinear   = { 0.04f, 0.03f, 0.025f };
    Color3 irisColorLinear   = { 0.28f, 0.14f, 0.04f };

    float  cheekBlushAmount  = 0.20f;
    float  freckleIntensity  = 0.00f;
    float  poreDepthScale    = 1.00f;
    float  tZoneOiliness     = 0.80f;

    bool   hasNoseBridgeScar = false;
    float  scarCenterYOffset = 0.008f;
    float  scarHalfSpanX     = 0.056f;
    float  scarAge           = 0.72f;
};

inline float srgbToLinear(uint8_t c) {
    float s = static_cast<float>(c) / 255.0f;
    return (s <= 0.04045f) ? (s / 12.92f) : std::pow((s + 0.055f) / 1.055f, 2.4f);
}

inline bool isSkinPixel(uint8_t r, uint8_t g, uint8_t b, uint8_t a) {
    if (a < 128) return false;
    bool rgbRule = (r > 65 && g > 35 && b > 20) && (r > g) && (r > b) && (std::abs(int(r) - int(g)) > 8);
    float cb = 128.0f - 0.168736f * r - 0.331264f * g + 0.5f * b;
    float cr = 128.0f + 0.5f * r - 0.418688f * g - 0.081312f * b;
    return rgbRule && (cb >= 76.0f && cb <= 128.0f) && (cr >= 132.0f && cr <= 178.0f);
}

// Samples median linear RGB inside a rectangular pixel region (robust against specular highlights & hair)
Color3 sampleRegionMedianRGB(const uint8_t* pixels, int imgW, int imgH,
                             int x0, int y0, int x1, int y1, bool skinOnly) {
    x0 = std::clamp(x0, 0, imgW - 1); x1 = std::clamp(x1, 0, imgW - 1);
    y0 = std::clamp(y0, 0, imgH - 1); y1 = std::clamp(y1, 0, imgH - 1);

    std::vector<float> rs, gs, bs;
    for (int y = y0; y <= y1; ++y) {
        for (int x = x0; x <= x1; ++x) {
            size_t idx = (static_cast<size_t>(y) * imgW + x) * 4;
            if (pixels[idx+3]<128) continue;
            if (skinOnly && !isSkinPixel(pixels[idx], pixels[idx + 1], pixels[idx + 2], pixels[idx + 3])) {
                continue;
            }
            rs.push_back(srgbToLinear(pixels[idx + 0]));
            gs.push_back(srgbToLinear(pixels[idx + 1]));
            bs.push_back(srgbToLinear(pixels[idx + 2]));
        }
    }

    if (rs.empty()) throw std::runtime_error("empty calibrated portrait region");

    auto med = [](std::vector<float>& v) {
        std::nth_element(v.begin(), v.begin() + v.size() / 2, v.end());
        return v[v.size() / 2];
    };
    return { med(rs), med(gs), med(bs) };
}

// Measures high-frequency luminance standard deviation in a cheek patch to quantify freckles/pores
float measureCheekTextureVariance(const uint8_t* pixels, int imgW, int imgH,
                                  int x0, int y0, int x1, int y1) {
    x0 = std::clamp(x0, 1, imgW - 2); x1 = std::clamp(x1, 1, imgW - 2);
    y0 = std::clamp(y0, 1, imgH - 2); y1 = std::clamp(y1, 1, imgH - 2);

    double sumSq = 0.0;
    int count = 0;
    for (int y = y0; y <= y1; ++y) {
        for (int x = x0; x <= x1; ++x) {
            size_t idx = (static_cast<size_t>(y) * imgW + x) * 4;
            if (!isSkinPixel(pixels[idx], pixels[idx + 1], pixels[idx + 2], pixels[idx + 3])) continue;

            // Local high-pass Laplacian filter (isolates freckles & pores from smooth lighting gradients)
            auto lum = [&](int px, int py) {
                size_t i = (static_cast<size_t>(py) * imgW + px) * 4;
                return 0.299f * srgbToLinear(pixels[i]) + 0.587f * srgbToLinear(pixels[i + 1]) + 0.114f * srgbToLinear(pixels[i + 2]);
            };

            float center = lum(x, y);
            float avgNeighbors = 0.25f * (lum(x - 1, y) + lum(x + 1, y) + lum(x, y - 1) + lum(x, y + 1));
            float highPass = center - avgNeighbors;
            sumSq += static_cast<double>(highPass * highPass);
            count++;
        }
    }
    return (count > 0) ? static_cast<float>(std::sqrt(sumSq / count)) : 0.0f;
}

// Translates a high-detail portrait PNG into `PhotorealSkinStyle` parameters

inline V3 displayColor(Color3 c){
    auto encode=[](float l){return 255.f*(l<=.0031308f?12.92f*l:1.055f*powf(l,1/2.4f)-.055f);};
    return {encode(c.r),encode(c.g),encode(c.b)};
}
template<class Camera>
PhotorealSkinStyle extractPhotorealSkinFromPortrait(const Image& im, const Camera& c,bool scar){
    const int w=im.w,h=im.h;
    if(w!=1024||h!=1536||im.d.size()!=size_t(w)*h*4)throw std::runtime_error("invalid portrait camera");
    const auto pixels=im.d.data();
    PhotorealSkinStyle o;
    int cx=int(c.mid),eye=int(c.irisY),side=int(c.irisX),lip=int(c.lipsY);
    auto sample=[&](int x,int y,int dx,int dy,bool skin=true){
        return sampleRegionMedianRGB(pixels,w,h,x-dx,y-dy,x+dx,y+dy,skin);
    };
    o.baseSkinLinear=sample(cx-44,eye-176,52,35);
    auto cheek=sample(cx-192,eye+106,48,29);
    auto base=o.baseSkinLinear;
    float rg=cheek.r/std::max(.01f,cheek.g)-base.r/std::max(.01f,base.g);
    o.cheekBlushAmount=clampf(1.45f*rg,.08f,.45f);
    o.cheekBlushTint={clampf(cheek.r/base.r,.75f,1.25f),clampf(cheek.g/base.g,.65f,1.05f),clampf(cheek.b/base.b,.65f,1.05f)};
    float detail=0;
    for(int s:{-1,1})detail+=.5f*measureCheekTextureVariance(pixels,w,h,cx+s*177-74,eye+62,cx+s*177+74,eye+148);
    o.freckleIntensity=clampf((detail-.008f)/.018f,0,.90f);
    o.poreDepthScale=clampf(.75f+detail*22,.70f,1.35f);
    float edge=0;
    for(int y=eye+72;y<eye+162;y++){
        float delta=0;
        for(int x=cx-82;x<=cx+82;x++){
            auto i=4*(y*w+x);
            delta+=fabsf(srgbToLinear(pixels[i-4*w])-srgbToLinear(pixels[i+4*w]));
        }
        edge=std::max(edge,delta/165);
    }
    // A crest or lifted eyebrow must never give somebody a scar.
    o.hasNoseBridgeScar=scar;
    auto l=sample(cx,lip+19,48,6,false);
    o.lipVascularTint={clampf(l.r/base.r,.70f,1.35f),clampf(l.g/base.g,.45f,.95f),clampf(l.b/base.b,.45f,.95f)};
    o.hairColorLinear=sample(cx-95,87,48,16,false);
    o.irisColorLinear=sample(cx-side,eye+int(.58f*c.radius),8,3,false);
    auto a=displayColor(base),i=displayColor(o.irisColorLinear);
    printf("PROFILE forehead %.1f %.1f %.1f iris %.1f %.1f %.1f cheek %.4f detail %.5f pores %.4f freckles %.3f bridge %.4f scar %d\n",
        a.x,a.y,a.z,i.x,i.y,i.z,o.cheekBlushAmount,detail,o.poreDepthScale,o.freckleIntensity,edge,int(o.hasNoseBridgeScar));
    return o;
}
}
