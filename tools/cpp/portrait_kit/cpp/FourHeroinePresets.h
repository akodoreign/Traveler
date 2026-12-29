#pragma once

#include <string>
#include <cmath>
#include <algorithm>
#include <cstdint>

namespace RokuganKit {

struct Vec3 {
    float x, y, z;
};

struct Color3 {
    float r, g, b;
};

// -----------------------------------------------------------------------------
// 1. GEOMETRY & SKIN PARAMETER STRUCTS
// -----------------------------------------------------------------------------
struct NoseBridgeParams {
    float bridgeHeight;     // Overall forward Z projection
    float bridgeWidth;      // Lateral X width multiplier
    float dorsalBump;       // Mid-upper dorsal hump
    float bumpPosition;     // Normalized Y position of bump along bridge
    float radixDepth;       // Depth between eyebrows
    float tipTilt;          // Upward/downward nasal tip rotation
    float alarWidthScale;   // Nostril wing flare multiplier (prevents pinched nasal base)
};

struct SmoothCheekAndJawParams {
    float cheekWidth;         // Lateral zygomatic fullness
    float cheekProjection;    // Forward Z malar apple lift
    float cheekFullness;      // High-mid cheek fullness (keeps cheekbones broad, no lower jowl bulge)
    float jawWidth;           // Smooth lower jaw taper (-0.008f -> +0.004f)
    float jawUndersideLevel;  // Levelness from earlobe to chin
    float chinHeight;         // Vertical chin drop (compact for oval proportions)
    float chinWidth;          // Rounded tip breadth (prevents sharp V-point)
    float mouthWidthScale;    // Aligns mouth corners beneath inner irises
};

struct PhotorealSkinStyle {
    Color3 baseSkinLinear;
    Color3 cheekBlushTint;
    Color3 lipVascularTint;
    Color3 melaninFreckle;
    Color3 hairColorLinear;
    Color3 irisColorLinear;

    float  cheekBlushAmount;
    float  freckleIntensity;
    float  poreDepthScale;
    float  tZoneOiliness;
    float  nostrilShadowAtten; // 0.55f softens dark nostril wing creases

    // Transverse Nose-Bridge Scar (Portrait 1)
    bool   hasNoseBridgeScar = false;
    float  scarCenterYOffset = 0.008f;
    float  scarHalfSpanX     = 0.056f;
    float  scarAge           = 0.72f;

    // Beauty Mark / Mole & Outer-Eye Eyeliner Wing (Portrait 4)
    bool   hasBeautyMark     = false;
    Vec3   beautyMarkOffset  = { 0.036f, -0.014f, 0.0f }; // Relative to left eye center (X > 0)
    float  beautyMarkRadius  = 0.0011f;                   // 1.1 mm diameter mole
    float  redEyelinerWing   = 0.0f;                      // 0.0 -> 1.0 outer canthus red-umber wing
};

struct HeroineHairBlueprint {
    bool  hasFrontBangs;       // false = pulled/swept cleanly off forehead (Portraits 3 & 4)
    float partingX;            // 0.0f = center part, -0.036f = side part
    float partStrength;
    float partVolumeLift;      // Capped at <= 0.006f to prevent wire-like crown loops
    float bangLength;
    float sideLength;
    float backLength;
    float eyeCoverSide;        // +1.0f sweeps bangs across viewer's right / character's left eye
    float eyeCoverLength;
    float waveAmp;
    float tipConvergence;
    bool  gatherToPonytail;
    Vec3  ponytailTiePos;
    bool  hasRedHeadband;      // Portrait 1 woven red hachimaki
    float hatCompression;
};

struct HeroineCharacterPreset {
    std::string             id;
    NoseBridgeParams        nose;
    SmoothCheekAndJawParams cheekAndJaw;
    PhotorealSkinStyle      skin;
    HeroineHairBlueprint    hair;
};

// -----------------------------------------------------------------------------
// 2. PORTRAIT 4 SIGNATURE DETAIL EVALUATOR (Beauty Mark & Red Eyeliner Wing)
// -----------------------------------------------------------------------------
// Call inside `evaluatePhotorealSkinAt3D` when `style.hasBeautyMark` or `style.redEyelinerWing > 0`
inline void applyPortrait4MakeupAndBeautyMark(Vec3 p,
                                              Vec3 headCenter,
                                              Vec3 eyeCenterLeft, // Left eyeball center (X > 0)
                                              float palpebralHalfW,
                                              float canthalTiltRad,
                                              const PhotorealSkinStyle& style,
                                              Color3& ioAlbedoLinear,
                                              float& ioRoughness) {
    auto lerpCol = [](Color3 a, Color3 b, float t) -> Color3 {
        t = std::clamp(t, 0.0f, 1.0f);
        return { a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t };
    };
    auto smooth = [](float e0, float e1, float x) -> float {
        float t = std::clamp((x - e0) / (e1 - e0), 0.0f, 1.0f);
        return t * t * (3.0f - 2.0f * t);
    };

    // 1. Single Dark Melanin Beauty Mark (Below outer corner of character's left eye, X > 0)
    if (style.hasBeautyMark && p.z > headCenter.z + 0.03f) {
        float targetX = headCenter.x + style.beautyMarkOffset.x; // distance from midline
        float targetY = eyeCenterLeft.y + style.beautyMarkOffset.y;
        float dist = std::hypot(p.x - targetX, p.y - targetY);

        if (dist < style.beautyMarkRadius * 1.8f) {
            float moleMask = 1.0f - smooth(style.beautyMarkRadius * 0.45f, style.beautyMarkRadius * 1.15f, dist);
            Color3 darkMelanin = { 0.045f, 0.025f, 0.018f };
            ioAlbedoLinear = lerpCol(ioAlbedoLinear, darkMelanin, moleMask * 0.88f);
            ioRoughness = ioRoughness * (1.0f - moleMask * 0.25f) + 0.36f * (moleMask * 0.25f);
        }
    }

    // 2. Subtle Red-Umber Outer Eyeliner Wing (Symmetric on both eyes, Portrait 4)
    if (style.redEyelinerWing > 0.01f && p.z > headCenter.z + 0.03f) {
        float absX = std::abs(p.x - headCenter.x);
        float dx = absX - std::abs(eyeCenterLeft.x);
        float dy = p.y  - eyeCenterLeft.y;

        float cosT = std::cos(-canthalTiltRad);
        float sinT = std::sin(-canthalTiltRad);
        float rx = dx * cosT - dy * sinT;
        float ry = dx * sinT + dy * cosT;

        // Extends outward past lateral canthus (`rx` from `0.65 * halfW` to `1.38 * halfW`)
        float wingProgress = smooth(palpebralHalfW * 0.55f, palpebralHalfW * 1.05f, rx) *
                             (1.0f - smooth(palpebralHalfW * 1.15f, palpebralHalfW * 1.42f, rx));

        if (wingProgress > 0.001f) {
            // Sweeps slightly upward along the outer canthal wing line
            float wingCenterY = 0.0008f + std::max(0.0f, rx - palpebralHalfW) * 0.28f;
            float wingThickness = 0.0014f * (1.0f - smooth(palpebralHalfW, palpebralHalfW * 1.40f, rx) * 0.65f);
            float distY = std::abs(ry - wingCenterY);

            float wingMask = std::exp(-std::pow(distY / std::max(0.0003f, wingThickness), 2.0f)) * wingProgress;
            Color3 crimsonUmber = { 0.38f, 0.08f, 0.07f };
            ioAlbedoLinear = lerpCol(ioAlbedoLinear, crimsonUmber, wingMask * style.redEyelinerWing * 0.72f);
            ioRoughness = ioRoughness * (1.0f - wingMask * 0.30f) + 0.34f * (wingMask * 0.30f);
        }
    }
}

// -----------------------------------------------------------------------------
// 3. THE FOUR HEROINE PRESETS
// -----------------------------------------------------------------------------

// PORTRAIT 1 (`image_Dl-XSO.png`): Red Headband, Eye-Cover Bangs, Nose Scar, Freckles
inline HeroineCharacterPreset getHeroine1_ScarredWarrior() {
    HeroineCharacterPreset p{};
    p.id = "Heroine_01_ScarredWarrior";

    p.nose = {
        /* bridgeHeight */ .0020f,
        /* bridgeWidth */ 1.02f,
        /* dorsalBump */ 0.f,
        /* bumpPosition */ 0.4200f,
        /* radixDepth */ -0.0015f,
        /* tipTilt */ .0015f,
        /* alarWidthScale */ 1.0500f
    };

    p.cheekAndJaw = {
        /* cheekWidth */ +0.007f,
        /* cheekProjection */ +0.009f,
        /* cheekFullness */ .004f,
        /* jawWidth */ 0.f,
        /* jawUndersideLevel */ 0.70f,
        /* chinHeight */ -0.002f,
        /* chinWidth */ 1.10f,
        /* mouthWidthScale */ 1.16f
    };

    p.skin.baseSkinLinear     = { 0.54f, 0.35f, 0.25f }; // Warm sun-kissed olive
    p.skin.cheekBlushTint     = { 0.84f, 0.50f, 0.44f };
    p.skin.lipVascularTint    = { 0.66f, 0.29f, 0.27f };
    p.skin.melaninFreckle     = { 0.34f, 0.17f, 0.09f };
    p.skin.hairColorLinear    = { 0.055f, 0.038f, 0.028f }; // Rich dark espresso brown
    p.skin.irisColorLinear    = { 0.16f, 0.09f, 0.03f };   // Deep warm brown
    p.skin.cheekBlushAmount   = 0.16f;
    p.skin.freckleIntensity   = 0.68f;
    p.skin.poreDepthScale     = 1.05f;
    p.skin.tZoneOiliness      = 0.85f;
    p.skin.nostrilShadowAtten = 0.58f;
    p.skin.hasNoseBridgeScar  = true;
    p.skin.scarCenterYOffset  = 0.0085f;
    p.skin.scarHalfSpanX      = 0.058f;
    p.skin.scarAge            = 0.74f;

    p.hair = {
        /* hasFrontBangs */ true,
        /* partingX */ -0.034f,
        /* partStrength */ 0.65f,
        /* partVolumeLift */ 0.005f,
        /* bangLength */ 0.082f,
        /* sideLength */ 0.220f,
        /* backLength */ 0.320f,
        /* eyeCoverSide */ +1.0f,   // Sweeps diagonal bangs across viewer's right / character's left eye
        /* eyeCoverLength */ 0.115f,
        /* waveAmp */ 0.0026f,
        /* tipConvergence */ 0.80f,
        /* gatherToPonytail */ true,
        /* ponytailTiePos */ { 0.0f, 0.075f, -0.090f },
        /* hasRedHeadband */ true,
        /* hatCompression */ 0.25f
    };

    return p;
}

// PORTRAIT 2 (`image_bTscMw.png`): Center-Parted Bob, Amber Eyes, Rosy Cheeks, Smooth Skin
inline HeroineCharacterPreset getHeroine2_AmberBob() {
    HeroineCharacterPreset p{};
    p.id = "Heroine_02_AmberBob";

    p.nose = {
        /* bridgeHeight */ .0012f,
        /* bridgeWidth */ .94f,
        /* dorsalBump */ 0.f,
        /* bumpPosition */ 0.4500f,
        /* radixDepth */ -0.0025f,
/* tipTilt */ .0020f,
/* alarWidthScale */ 1.0000f
};
p.cheekAndJaw = {
/* cheekWidth */ +0.008f,
/* cheekProjection */ +0.010f,
/* cheekFullness */ .004f,
/* jawWidth */ 0.f,
/* jawUndersideLevel */ 0.65f,
/* chinHeight */ -0.003f, // Compact lower face
/* chinWidth */ 1.12f,  // Soft rounded oval chin
/* mouthWidthScale */ 1.15f
};
p.skin.baseSkinLinear     = { 0.64f, 0.44f, 0.34f }; // Warm luminous ivory-peach
p.skin.cheekBlushTint     = { 0.92f, 0.50f, 0.48f }; // Soft malar rose blush
p.skin.lipVascularTint    = { 0.72f, 0.28f, 0.27f };
p.skin.melaninFreckle     = { 0.38f, 0.20f, 0.12f };
p.skin.hairColorLinear    = { 0.085f, 0.055f, 0.036f }; // Warm chestnut-brown
p.skin.irisColorLinear    = { 0.56f, 0.28f, 0.03f };   // Luminous amber-gold iris
p.skin.cheekBlushAmount   = 0.28f;
p.skin.freckleIntensity   = 0.00f;
p.skin.poreDepthScale     = 0.80f;
p.skin.tZoneOiliness      = 0.78f;
p.skin.nostrilShadowAtten = 0.55f;
p.hair = {
/* hasFrontBangs */ false,   // Center-parted face-framing bob (no forehead fringe)
/* partingX */ 0.000f,
/* partStrength */ 0.78f,
/* partVolumeLift */ 0.0055f, // Gentle root volume without stray crown loops
/* bangLength */ 0.165f,  // Front locks tuck smoothly past cheekbones
/* sideLength */ 0.185f,  // Chin-length bob contour
/* backLength */ 0.195f,
/* eyeCoverSide */ 0.0f,
/* eyeCoverLength */ 0.0f,
/* waveAmp */ 0.0014f, // Sleek, smooth bob silhouette
/* tipConvergence */ 0.72f,
/* gatherToPonytail */ false,
/* ponytailTiePos */ { 0.0f, 0.0f, 0.0f },
/* hasRedHeadband */ false,
/* hatCompression */ 0.0f
};
return p;
}
// PORTRAIT 3 (image_-_98Tp.png): Half-Up Long Brown Hair, Nose & Cheek Freckles
inline HeroineCharacterPreset getHeroine3_FreckledHalfUp() {
HeroineCharacterPreset p{};
p.id = "Heroine_03_FreckledHalfUp";
p.nose = {
/* bridgeHeight */ .0015f,
/* bridgeWidth */ .92f,
/* dorsalBump */ 0.f,
/* bumpPosition */ 0.4500f,
/* radixDepth */ -0.0020f,
/* tipTilt */ .0018f,
/* alarWidthScale */ 0.9800f
};
p.cheekAndJaw = {
/* cheekWidth */ +0.006f,
/* cheekProjection */ +0.009f,
/* cheekFullness */ .004f,
/* jawWidth */ 0.f,
/* jawUndersideLevel */ 0.65f,
/* chinHeight */ -0.003f,
/* chinWidth */ 1.08f,
/* mouthWidthScale */ 1.15f
};
p.skin.baseSkinLinear     = { 0.61f, 0.41f, 0.31f };
p.skin.cheekBlushTint     = { 0.88f, 0.52f, 0.46f };
p.skin.lipVascularTint    = { 0.70f, 0.30f, 0.28f };
p.skin.melaninFreckle     = { 0.35f, 0.16f, 0.08f };
p.skin.hairColorLinear    = { 0.075f, 0.045f, 0.030f }; // Rich medium-dark chestnut brown
p.skin.irisColorLinear    = { 0.22f, 0.12f, 0.04f };   // Warm hazel-brown
p.skin.cheekBlushAmount   = 0.20f;
p.skin.freckleIntensity   = 0.78f; // Prominent bridge & malar freckles
p.skin.poreDepthScale     = 0.85f;
p.skin.tZoneOiliness      = 0.82f;
p.skin.nostrilShadowAtten = 0.55f;
p.hair = {
/* hasFrontBangs */ false,   // Front temple hair swept cleanly back into half-up crown tie
/* partingX */ 0.000f,
/* partStrength */ 0.45f,
/* partVolumeLift */ 0.005f,
/* bangLength */ 0.220f,
/* sideLength */ 0.340f,
/* backLength */ 0.380f,
/* eyeCoverSide */ 0.0f,
/* eyeCoverLength */ 0.0f,
/* waveAmp */ 0.0018f,
/* tipConvergence */ 0.75f,
/* gatherToPonytail */ true,    // Upper canopy gathers to half-up crown tie; lower ring hangs straight
/* ponytailTiePos */ { 0.0f, 0.080f, -0.088f },
/* hasRedHeadband */ false,
/* hatCompression */ 0.0f
};
return p;
}
// PORTRAIT 4 (image_4LYL78.png): Sleek Black Pulled-Back Hair, Crimson Eyes, Beauty Mark
inline HeroineCharacterPreset getHeroine4_CrimsonSlickHair() {
HeroineCharacterPreset p{};
p.id = "Heroine_04_CrimsonSlickHair";
p.nose = {
/* bridgeHeight */ .0028f,
/* bridgeWidth */ .88f,
/* dorsalBump */ 0.f,
/* bumpPosition */ 0.3800f,
/* radixDepth */ -0.0010f,
/* tipTilt */ .0012f,
/* alarWidthScale */ 0.9400f
};
p.cheekAndJaw = {
/* cheekWidth */ +0.007f,
/* cheekProjection */ +0.011f, // Defined high cheekbones
/* cheekFullness */ .004f,
/* jawWidth */ 0.f,
/* jawUndersideLevel */ 0.60f,
/* chinHeight */ -0.002f,
/* chinWidth */ 1.04f,
/* mouthWidthScale */ 1.16f
};
p.skin.baseSkinLinear     = { 0.72f, 0.56f, 0.48f }; // Cool porcelain ivory
p.skin.cheekBlushTint     = { 0.86f, 0.62f, 0.60f }; // Very subtle cool rose
p.skin.lipVascularTint    = { 0.64f, 0.24f, 0.24f };
p.skin.melaninFreckle     = { 0.40f, 0.25f, 0.18f };
p.skin.hairColorLinear    = { 0.018f, 0.018f, 0.020f }; // Jet black
p.skin.irisColorLinear    = { 0.46f, 0.05f, 0.04f };   // Deep crimson-red iris
p.skin.cheekBlushAmount   = 0.09f;
p.skin.freckleIntensity   = 0.05f; // Nearly porcelain clear with tiny faint micro-specks
p.skin.poreDepthScale     = 0.72f;
p.skin.tZoneOiliness      = 0.76f;
p.skin.nostrilShadowAtten = 0.55f;
p.skin.hasBeautyMark      = true;
p.skin.beautyMarkOffset   = { 0.032f, -0.014f, 0.0f };
p.skin.beautyMarkRadius   = 0.0011f;
p.skin.redEyelinerWing    = 0.85f; // Signature outer-eye crimson-umber wing
p.hair = {
/* hasFrontBangs */ false,   // Sleek pulled-back hairline (no fringe)
/* partingX */ 0.000f,
/* partStrength */ 0.30f,
/* partVolumeLift */ 0.002f,  // Flat, sleek combed-back root tension
/* bangLength */ 0.240f,
/* sideLength */ 0.340f,
/* backLength */ 0.380f,
/* eyeCoverSide */ 0.0f,
/* eyeCoverLength */ 0.0f,
/* waveAmp */ 0.0005f, // Ultra-sleek straight strands
/* tipConvergence */ 0.85f,
/* gatherToPonytail */ true,
/* ponytailTiePos */ { 0.0f, 0.045f, -0.095f }, // Low-mid sleek back ponytail
/* hasRedHeadband */ false,
/* hatCompression */ 0.15f
};
return p;
}
} // namespace RokuganKit