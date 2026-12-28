#pragma once
#include "RokuganCharacterKit.h"
namespace ring {
struct DirectTarget{
    float bridgeProjection, tipProjection, bridgeWidth, alarWidth, bump;
    float cheekHalfWidth, jawTaper, chinHalfWidth, midFill, neckScale;
};
inline RokuganKit::Unified::CharacterPreset characterPreset(const string& key){
    namespace k=RokuganKit::Unified;
    if(key=="trav_natsuko")return k::getHeroine01_ScarredWarrior();
    if(key=="trav_shizue")return k::getHeroine02_AmberBob();
    if(key=="trav_sayo")return k::getHeroine03_FreckledHalfUp();
    if(key=="trav_mitsue")return k::getHeroine04_CrimsonSlickHair();
    if(key=="trav_rensei")return k::getHero01_Rensei();
    if(key=="trav_gendo")return k::getHero02_Gendo();
    if(key=="trav_haruki")return k::getHero03_Haruki();
    if(key=="trav_tamotsu"){
        auto p=k::getHero04_Tamotsu();
        // Approved veteran profile predates the generic kit's lower hump.
        p.nose.bridgeWidth=1.24f;p.nose.dorsalBump=.0065f;p.neckScaleXZ=1.15f;
        return p;
    }
    if(key=="side_yosai")return k::getHero05_TattooedMonk();
    throw std::runtime_error("Missing direct face targets for "+key);
}
inline DirectTarget directTarget(const string& key){
    auto p=characterPreset(key);
    auto& n=p.nose;
    auto make=[&](float cheek,float jaw,float chin,float fill){
        return DirectTarget{n.bridgeProjection,n.tipProjection,n.bridgeWidth,n.alarWidth,
                            n.dorsalBump,cheek,jaw,chin,fill,p.neckScaleXZ};
    };
    if(key=="trav_natsuko")return make(.066f,.80f,.024f,.85f);
    if(key=="trav_shizue")return make(.067f,.77f,.025f,.90f);
    if(key=="trav_sayo")return make(.066f,.77f,.024f,.88f);
    if(key=="trav_mitsue")return make(.066f,.76f,.023f,.82f);
    if(key=="trav_rensei")return make(.067f,.79f,.024f,.82f);
    if(key=="trav_gendo")return make(.069f,.84f,.026f,.80f);
    if(key=="trav_haruki")return make(.068f,.81f,.025f,.90f);
    if(key=="trav_tamotsu")return make(.075f,.92f,.031f,1);
    return make(.072f,.88f,.029f,.82f);
}
struct CleanFaceProportions {
    float cheekScaleX, lowerCheekScaleX, jawScaleX, chinScaleX, chinDropY, foreheadLiftY;
};
inline CleanFaceProportions cleanProportions(const string& key){
    auto p=characterPreset(key);
    const auto& c=p.contour;
    if(key=="trav_shizue")return {1.01f,.94f,.96f,1.06f,.0015f,.012f};
    if(key=="trav_mitsue")return {1.03f,c.lowerCheekScaleX,.885f,c.chinScaleX,c.chinDropY,c.foreheadLiftY};
    if(p.sexMorph>0 || key=="trav_sayo" || key=="trav_natsuko")return {1,1,1,1,0,0};
    return {c.cheekScaleX,c.lowerCheekScaleX,c.jawScaleX,c.chinScaleX,c.chinDropY,c.foreheadLiftY};
}
}
