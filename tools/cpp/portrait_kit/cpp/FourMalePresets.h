#pragma once
#include "FourHeroinePresets.h"
namespace RokuganKit {
struct MaleSkinAndBeardStyle {
    Color3 baseSkinLinear;
    Color3 cheekBlushTint;
    Color3 noseTipRedTint;      // Strong vascular rosacea/sun-reddened tip (Tamotsu)
    Color3 lipVascularTint;
    Color3 melaninFreckle;
    Color3 hairColorLinear;
    Color3 irisColorLinear;

    float  cheekBlushAmount;
    float  noseTipRedness;
    float  freckleIntensity;
    float  poreDepthScale;
    float  tZoneOiliness;
    float  nostrilShadowAtten;
    float  ageWrinkleIntensity; // 0.0 (youthful) -> 1.0 (deep forehead, glabella & crow's feet)

    // Facial Hair Controls
    bool   hasBeard;
    bool   hasHandlebarMustache;
    float  beardLength;         // Meters (e.g., 0.022f for Tamotsu's full trimmed beard)
    float  mustacheLength;      // Meters (e.g., 0.032f for sweeping tips)
    float  grayHairRatio;       // 0.0 -> 1.0 salt-and-pepper silver streaking

    // Signature Marks
    bool   hasBeautyMark;
    Vec3   beautyMarkOffset;
    float  beautyMarkRadius;
};

enum class TopknotStyle {
    None,
    HighRedCordPlume,   // Rensei: 4-turn crimson cord + flaring silver brush plume
    GoldCuffFoldedLoop  // Tamotsu: wide gold metal band + thick rounded hair loop
};

struct MaleHairBlueprint {
    bool         hasFrontBangs;
    float        partingX;
    float        partStrength;
    float        partVolumeLift;
    float        bangLength;
    float        sideLength;
    float        backLength;
    float        waveAmp;
    float        tipConvergence;
    bool         gatherToPonytail;
    bool         keepLowerNapeLoose; // Keeps lower occipital strands hanging down (Rensei)
    Vec3         ponytailTiePos;
    TopknotStyle topknot;
    bool         hasSingleStrayLock; // Tamotsu's single curved forehead lock over left brow
};

struct MaleCharacterPreset {
    std::string             id;
    float                   neckScaleXZ;
    NoseBridgeParams        nose;
    SmoothCheekAndJawParams cheekAndJaw;
    MaleSkinAndBeardStyle   skinAndBeard;
    MaleHairBlueprint       hair;
};

// -----------------------------------------------------------------------------
// 01-RENSEI (`image_5eklSt.png`, `image_tY5X7L.png`, `image_-Wb2Cm.png`)
// -----------------------------------------------------------------------------
inline MaleCharacterPreset getHero01_Rensei() {
    MaleCharacterPreset p{};
    p.id          = "Hero_01_Rensei";
    p.neckScaleXZ = 1.00f;

    p.nose = {
        /* bridgeHeight */ +0.0085f,
        /* bridgeWidth */ 0.8800f,
        /* dorsalBump */ +0.0008f,
        /* bumpPosition */ 0.4000f,
        /* radixDepth */ -0.0015f,
        /* tipTilt */ +0.0018f,
        /* alarWidthScale */ 0.9600f
    };

    p.cheekAndJaw = {
        /* cheekWidth */ +0.005f,
        /* cheekProjection */ +0.008f,
        /* cheekFullness */ +0.001f,
        /* jawWidth */ -0.006f,
        /* jawUndersideLevel */ 0.82f,
        /* chinHeight */ 0.000f,
        /* chinWidth */ 1.02f,
        /* mouthWidthScale */ 1.10f
    };

    p.skinAndBeard.baseSkinLinear      = { 0.66f, 0.49f, 0.39f };
    p.skinAndBeard.cheekBlushTint      = { 0.86f, 0.56f, 0.52f };
    p.skinAndBeard.noseTipRedTint      = { 0.85f, 0.55f, 0.50f };
    p.skinAndBeard.lipVascularTint     = { 0.68f, 0.32f, 0.30f };
    p.skinAndBeard.melaninFreckle      = { 0.42f, 0.25f, 0.16f };
    p.skinAndBeard.hairColorLinear     = { 0.68f, 0.69f, 0.72f }; // Silver-white
    p.skinAndBeard.irisColorLinear     = { 0.16f, 0.28f, 0.46f }; // Cool slate-blue
    p.skinAndBeard.cheekBlushAmount    = 0.11f;
    p.skinAndBeard.noseTipRedness      = 0.08f;
    p.skinAndBeard.freckleIntensity    = 0.18f;
    p.skinAndBeard.poreDepthScale      = 0.78f;
    p.skinAndBeard.tZoneOiliness       = 0.76f;
    p.skinAndBeard.nostrilShadowAtten  = 0.55f;
    p.skinAndBeard.ageWrinkleIntensity = 0.05f;
    p.skinAndBeard.hasBeard            = false;
    p.skinAndBeard.grayHairRatio       = 1.00f;
    p.skinAndBeard.hasBeautyMark       = true;
    p.skinAndBeard.beautyMarkOffset    = { 0.032f, -0.015f, 0.0f };
    p.skinAndBeard.beautyMarkRadius    = 0.0011f;

    p.hair = {
        /* hasFrontBangs */ false,
        /* partingX */ 0.000f,
        /* partStrength */ 0.12f,
        /* partVolumeLift */ 0.0055f,
        /* bangLength */ 0.175f,
        /* sideLength */ 0.155f,
        /* backLength */ 0.145f,
        /* waveAmp */ 0.0012f,
        /* tipConvergence */ 0.76f,
        /* gatherToPonytail */ true,
        /* keepLowerNapeLoose */ true,
        /* ponytailTiePos */ { 0.0f, 0.115f, -0.015f },
        /* topknot */ TopknotStyle::HighRedCordPlume,
        /* hasSingleStrayLock */ false
    };

    return p;
}

// -----------------------------------------------------------------------------
// 02-GENDO (`image_4KRNz7.png`, `image_IPX-bC.png`, `image_qWNJlU.png`)
// -----------------------------------------------------------------------------
inline MaleCharacterPreset getHero02_Gendo() {
    MaleCharacterPreset p{};
    p.id          = "Hero_02_Gendo";
    p.neckScaleXZ = 1.02f;

    p.nose = {
        /* bridgeHeight */ +0.0090f,
        /* bridgeWidth */ 0.9400f,
        /* dorsalBump */ +0.0005f,
        /* bumpPosition */ 0.4200f,
        /* radixDepth */ -0.0035f,
        /* tipTilt */ +0.0005f,
        /* alarWidthScale */ 1.0000f
    };

    p.cheekAndJaw = {
        /* cheekWidth */ +0.006f,
        /* cheekProjection */ +0.008f,
        /* cheekFullness */ +0.001f,
        /* jawWidth */ +0.002f,
        /* jawUndersideLevel */ 0.84f,
        /* chinHeight */ +0.001f,
        /* chinWidth */ 1.06f,
        /* mouthWidthScale */ 1.10f
    };

    p.skinAndBeard.baseSkinLinear      = { 0.58f, 0.42f, 0.30f };
    p.skinAndBeard.cheekBlushTint      = { 0.84f, 0.54f, 0.46f };
    p.skinAndBeard.noseTipRedTint      = { 0.84f, 0.52f, 0.45f };
    p.skinAndBeard.lipVascularTint     = { 0.64f, 0.32f, 0.30f };
    p.skinAndBeard.melaninFreckle      = { 0.38f, 0.22f, 0.13f };
    p.skinAndBeard.hairColorLinear     = { 0.022f, 0.022f, 0.024f }; // Jet black
    p.skinAndBeard.irisColorLinear     = { 0.24f, 0.28f, 0.11f };    // Olive-hazel
    p.skinAndBeard.cheekBlushAmount    = 0.10f;
    p.skinAndBeard.noseTipRedness      = 0.08f;
    p.skinAndBeard.freckleIntensity    = 0.14f;
    p.skinAndBeard.poreDepthScale      = 0.88f;
    p.skinAndBeard.tZoneOiliness       = 0.80f;
    p.skinAndBeard.nostrilShadowAtten  = 0.58f;
    p.skinAndBeard.ageWrinkleIntensity = 0.14f; // Subtle glabella brow furrow
    p.skinAndBeard.hasBeard            = false;
    p.skinAndBeard.grayHairRatio       = 0.00f;

    p.hair = {
        /* hasFrontBangs */ false,
        /* partingX */ -0.012f,
        /* partStrength */ 0.24f,
        /* partVolumeLift */ 0.0120f,
        /* bangLength */ 0.145f,
        /* sideLength */ 0.145f,
        /* backLength */ 0.155f,
        /* waveAmp */ 0.0026f,
        /* tipConvergence */ 0.74f,
        /* gatherToPonytail */ false,
        /* keepLowerNapeLoose */ true,
        /* ponytailTiePos */ { 0.0f, 0.0f, 0.0f },
        /* topknot */ TopknotStyle::None,
        /* hasSingleStrayLock */ false
    };

    return p;
}

// -----------------------------------------------------------------------------
// 03-HARUKI (`image_iJRjWO.png`, `image_zYncii.png`, `image_zH6PP3.png`)
// -----------------------------------------------------------------------------
inline MaleCharacterPreset getHero03_Haruki() {
    MaleCharacterPreset p{};
    p.id          = "Hero_03_Haruki";
    p.neckScaleXZ = 0.98f;

    p.nose = {
        /* bridgeHeight */ +0.0055f,
        /* bridgeWidth */ 0.9600f,
        /* dorsalBump */ 0.0000f,
        /* bumpPosition */ 0.4500f,
        /* radixDepth */ -0.0020f,
        /* tipTilt */ +0.0022f,
        /* alarWidthScale */ 1.0200f
    };

    p.cheekAndJaw = {
        /* cheekWidth */ +0.006f,
        /* cheekProjection */ +0.008f,
        /* cheekFullness */ +0.0025f,
        /* jawWidth */ -0.004f,
        /* jawUndersideLevel */ 0.76f,
        /* chinHeight */ -0.002f,
        /* chinWidth */ 1.04f,
        /* mouthWidthScale */ 1.12f
    };

    p.skinAndBeard.baseSkinLinear      = { 0.62f, 0.45f, 0.33f };
    p.skinAndBeard.cheekBlushTint      = { 0.86f, 0.56f, 0.48f };
    p.skinAndBeard.noseTipRedTint      = { 0.86f, 0.56f, 0.48f };
    p.skinAndBeard.lipVascularTint     = { 0.70f, 0.33f, 0.31f };
    p.skinAndBeard.melaninFreckle      = { 0.38f, 0.21f, 0.12f };
    p.skinAndBeard.hairColorLinear     = { 0.110f, 0.065f, 0.038f }; // Warm chestnut brown
    p.skinAndBeard.irisColorLinear     = { 0.24f, 0.12f, 0.04f };    // Warm brown
    p.skinAndBeard.cheekBlushAmount    = 0.14f;
    p.skinAndBeard.noseTipRedness      = 0.10f;
    p.skinAndBeard.freckleIntensity    = 0.22f;
    p.skinAndBeard.poreDepthScale      = 0.80f;
    p.skinAndBeard.tZoneOiliness       = 0.78f;
    p.skinAndBeard.nostrilShadowAtten  = 0.55f;
    p.skinAndBeard.ageWrinkleIntensity = 0.04f;
    p.skinAndBeard.hasBeard            = false;

p.skinAndBeard.grayHairRatio       = 0.00f;
p.hair = {
/* hasFrontBangs */ false,
/* partingX */ +0.018f,
/* partStrength */ 0.48f,
/* partVolumeLift */ 0.0135f,
/* bangLength */ 0.125f,
/* sideLength */ 0.125f,
/* backLength */ 0.115f,
/* waveAmp */ 0.0034f,
/* tipConvergence */ 0.82f,
/* gatherToPonytail */ false,
/* keepLowerNapeLoose */ true,
/* ponytailTiePos */ { 0.0f, 0.0f, 0.0f },
/* topknot */ TopknotStyle::None,
/* hasSingleStrayLock */ false
};
return p;
}
// -----------------------------------------------------------------------------
// 04-TAMOTSU (image_nHegTI.png, image_n8nWsU.png, image_uTIkIK.png)
// -----------------------------------------------------------------------------
inline MaleCharacterPreset getHero04_Tamotsu() {
MaleCharacterPreset p{};
p.id          = "Hero_04_Tamotsu";
p.neckScaleXZ = 1.15f; // Thick, sturdy veteran neck
// Broad, prominent nose with upper-mid dorsal hump & rounded bulbous tip
p.nose = {
/* bridgeHeight */ +0.0115f,
/* bridgeWidth */ 1.2400f, // Broad nasal bone & tip
/* dorsalBump */ +0.0065f, // Distinct dorsal hump (verified in 090/270 profiles)
/* bumpPosition */ 0.3500f,
/* radixDepth */ -0.0065f, // Deep radix notch under heavy brow ridge
/* tipTilt */ -0.0010f, // Full, rounded downward-curving nasal tip
/* alarWidthScale */ 1.2800f  // Broad nostril wings
};
// Broad masculine cheekbones, strong jaw, full lower face
p.cheekAndJaw = {
/* cheekWidth */ +0.015f,
/* cheekProjection */ +0.012f,
/* cheekFullness */ +0.002f,
/* jawWidth */ +0.014f,
/* jawUndersideLevel */ 0.78f,
/* chinHeight */ +0.002f,
/* chinWidth */ 1.24f,
/* mouthWidthScale */ 1.18f
};
p.skinAndBeard.baseSkinLinear       = { 0.56f, 0.37f, 0.25f }; // Sun-weathered warm tan
p.skinAndBeard.cheekBlushTint       = { 0.85f, 0.48f, 0.40f };
p.skinAndBeard.noseTipRedTint       = { 0.88f, 0.34f, 0.28f }; // Distinct rosy-red nasal tip blush
p.skinAndBeard.lipVascularTint      = { 0.65f, 0.31f, 0.29f };
p.skinAndBeard.melaninFreckle       = { 0.32f, 0.16f, 0.08f };
p.skinAndBeard.hairColorLinear      = { 0.065f, 0.042f, 0.028f }; // Dark espresso with silver streaks
p.skinAndBeard.irisColorLinear      = { 0.18f, 0.10f, 0.04f };    // Warm dark brown
p.skinAndBeard.cheekBlushAmount     = 0.22f;
p.skinAndBeard.noseTipRedness       = 0.58f; // Prominent red vascular nose tip & cheeks
p.skinAndBeard.freckleIntensity     = 0.42f; // Weathered sun spots & freckles
p.skinAndBeard.poreDepthScale       = 1.25f; // Coarse, textured mature skin pores
p.skinAndBeard.tZoneOiliness        = 0.85f;
p.skinAndBeard.nostrilShadowAtten   = 0.65f;
p.skinAndBeard.ageWrinkleIntensity  = 0.88f; // Deep forehead lines, glabella crease, crow's feet & nasolabial folds
// Full salt-and-pepper trimmed beard + sweeping handlebar mustache
p.skinAndBeard.hasBeard             = true;
p.skinAndBeard.hasHandlebarMustache = true;
p.skinAndBeard.beardLength          = 0.022f; // Full 2.2 cm jaw & chin beard
p.skinAndBeard.mustacheLength       = 0.032f; // Sweeps past mouth corners into upturned tips
p.skinAndBeard.grayHairRatio        = 0.30f;  // Salt-and-pepper silver streaks in beard & temples
// Swept-back hair + wide gold-banded folded topknot loop + single stray forehead lock
p.hair = {
/* hasFrontBangs */ false,
/* partingX */ +0.016f,  // Stray lock originates at right-center hairline
/* partStrength */ 0.15f,
/* partVolumeLift */ 0.0085f,
/* bangLength */ 0.180f,
/* sideLength */ 0.165f,
/* backLength */ 0.160f,
/* waveAmp */ 0.0022f,
/* tipConvergence */ 0.75f,
/* gatherToPonytail */ true,
/* keepLowerNapeLoose */ false,    // All lower nape hair sweeps upward into the topknot
/* ponytailTiePos */ { 0.0f, 0.112f, -0.025f },
/* topknot */ TopknotStyle::GoldCuffFoldedLoop,
/* hasSingleStrayLock */ true      // Single curved lock draping across left brow & upper cheek
};
return p;
}
// 05-TATTOOED MONK (`image_G9hOOR.png`, `image_m8P0sV.png`, `image_rlSWSo.png`)
// Clean-shaven scalp, cobalt-indigo facial/cranial/neck tattoos, light jaw stubble, athletic build
inline MaleCharacterPreset getHero05_TattooedMonk() {
    MaleCharacterPreset p{};
    p.id          = "Hero_05_TattooedMonk";
    p.neckScaleXZ = 1.10f; // Strong, athletic neck cylinder

    // 1. Nose Bridge (Verified from 090 & 270 profiles)
    p.nose = {
        /* bridgeHeight */ +0.0095f, // High, straight sculptural bridge
        /* bridgeWidth */ 1.0400f, // Balanced-strong masculine nasal bone
        /* dorsalBump */ +0.0010f, // Clean straight dorsum
        /* bumpPosition */ 0.4000f,
        /* radixDepth */ -0.0035f, // Crisp notch beneath low, thick brow ridge
        /* tipTilt */ +0.0005f, // Firm, level nasal tip
        /* alarWidthScale */ 1.0600f
    };

    // 2. Cheek, Jaw & Chin (High cheekbones, strong angular jaw, broad squared chin)
    p.cheekAndJaw = {
        /* cheekWidth */ +0.011f,
        /* cheekProjection */ +0.010f,
        /* cheekFullness */ +0.003f, // Lean, muscular cheek contour
        /* jawWidth */ +0.008f, // Strong mandibular corner
        /* jawUndersideLevel */ 0.82f,  // Almost level underside from earlobe to chin
        /* chinHeight */ +0.001f,
        /* chinWidth */ 1.18f,  // Broad, squared chin pad
        /* mouthWidthScale */ 1.14f
    };

    // 3. Skin, Stubble & Dark Eyes
    p.skinAndBeard.baseSkinLinear       = { 0.57f, 0.39f, 0.27f }; // Warm sun-kissed golden-tan
    p.skinAndBeard.cheekBlushTint       = { 0.85f, 0.54f, 0.45f };
    p.skinAndBeard.noseTipRedTint       = { 0.86f, 0.50f, 0.42f };
    p.skinAndBeard.lipVascularTint      = { 0.66f, 0.33f, 0.31f };
    p.skinAndBeard.melaninFreckle       = { 0.34f, 0.18f, 0.10f };
    p.skinAndBeard.hairColorLinear      = { 0.025f, 0.022f, 0.020f }; // Dark espresso brows & stubble
    p.skinAndBeard.irisColorLinear      = { 0.14f, 0.08f, 0.03f };    // Deep dark brown iris
    p.skinAndBeard.cheekBlushAmount     = 0.14f;
    p.skinAndBeard.noseTipRedness       = 0.16f;
    p.skinAndBeard.freckleIntensity     = 0.24f; // Subtle natural pores & tiny moles
    p.skinAndBeard.poreDepthScale       = 1.05f;
    p.skinAndBeard.tZoneOiliness        = 0.82f;
    p.skinAndBeard.nostrilShadowAtten   = 0.58f;
    p.skinAndBeard.ageWrinkleIntensity  = 0.28f; // Subtle smile/nasolabial & crow's feet lines

    // Clean-shaven with light 5-o'clock jaw/chin stubble (zero 3D beard strands)
    p.skinAndBeard.hasBeard             = false;
    p.skinAndBeard.hasHandlebarMustache = false;
    p.skinAndBeard.beardLength          = 0.0f;
    p.skinAndBeard.mustacheLength       = 0.0f;
    p.skinAndBeard.grayHairRatio        = 0.0f;

    // 4. Hairstyle: Clean-Shaven Scalp (Zero 3D Hair Strands; Thick Brows Only)
    p.hair = {
        /* hasFrontBangs */ false,
        /* partingX */ 0.0f,
        /* partStrength */ 0.0f,
        /* partVolumeLift */ 0.0f,
        /* bangLength */ 0.0f,
        /* sideLength */ 0.0f,
        /* backLength */ 0.0f,
        /* waveAmp */ 0.0f,
        /* tipConvergence */ 0.0f,
        /* gatherToPonytail */ false,
        /* keepLowerNapeLoose */ false,
        /* ponytailTiePos */ { 0.0f, 0.0f, 0.0f },
        /* topknot */ TopknotStyle::None,
        /* hasSingleStrayLock */ false
    };

    return p;
}

// -----------------------------------------------------------------------------
// SUB-EPIDERMAL TATTOO INK BLENDER (Call inside `evaluatePhotorealSkinAt3D`)
// -----------------------------------------------------------------------------
// Blends cobalt-indigo tattoo ink (`tattooMask` in) underneath the epidermis:
// - Preserves 100% of skin pores, micro-relief height, and specular roughness
// - Adds slight organic ink-edge feathering & epidermis scattering tint
inline void applySubEpidermalTattoo(float tattooMask,
                                    Color3 inkColorLinear, // e.g., {0.03f, 0.14f, 0.42f} cobalt-indigo
                                    Color3& ioSkinAlbedo,
                                    float& ioThickness) {
    if (tattooMask <= 0.001f) return;

    float mask = std::clamp(tattooMask, 0.0f, 1.0f);
    // Multiply-weighted blend keeps underlying skin warmth and pore micro-shading visible
    Color3 tintedSkin = {
        ioSkinAlbedo.r * (0.18f + inkColorLinear.r * 1.45f),
        ioSkinAlbedo.g * (0.28f + inkColorLinear.g * 1.55f),
        ioSkinAlbedo.b * (0.42f + inkColorLinear.b * 1.65f)
    };

    ioSkinAlbedo.r = ioSkinAlbedo.r + (tintedSkin.r - ioSkinAlbedo.r) * (mask * 0.88f);
    ioSkinAlbedo.g = ioSkinAlbedo.g + (tintedSkin.g - ioSkinAlbedo.g) * (mask * 0.88f);
    ioSkinAlbedo.b = ioSkinAlbedo.b + (tintedSkin.b - ioSkinAlbedo.b) * (mask * 0.88f);

    // Sub-dermal pigment slightly absorbs deep red subsurface scattering
    ioThickness *= (1.0f - mask * 0.25f);
}

inline HeroineCharacterPreset sharedFeatures(const MaleCharacterPreset& m){
    HeroineCharacterPreset out{};
    out.id=m.id;out.nose=m.nose;out.cheekAndJaw=m.cheekAndJaw;
    const auto& s=m.skinAndBeard;
    out.skin={s.baseSkinLinear,s.cheekBlushTint,s.lipVascularTint,s.melaninFreckle,s.hairColorLinear,
        s.irisColorLinear,s.cheekBlushAmount,s.freckleIntensity,s.poreDepthScale,s.tZoneOiliness,s.nostrilShadowAtten};
    out.skin.hasBeautyMark=s.hasBeautyMark;
    out.skin.beautyMarkOffset=s.beautyMarkOffset;
    out.skin.beautyMarkRadius=s.beautyMarkRadius;
    const auto& h=m.hair;
    out.hair={h.hasFrontBangs,h.partingX,h.partStrength,h.partVolumeLift,h.bangLength,h.sideLength,
              h.backLength,0,0,h.waveAmp,h.tipConvergence,h.gatherToPonytail,h.ponytailTiePos,false,0};
    return out;
}
} // namespace RokuganKit
