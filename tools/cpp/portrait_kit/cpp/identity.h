// Inside Traveler<Base>. Registration of the four earlier portrait cameras.
// Coordinates are in the old face000 photographs. Moving surfaces sample
// their own materials, never an eyelid or a pupil painted on the face.
struct Camera {float mid, irisX, irisY, radius, noseY, lipsY, mouth;};
Camera camera{};
PhotorealSkinStyle style{};
Image reference;
NoseBridgeParams bridgeParams{};
DirectTarget goal{};
CleanFaceProportions proportions{};
RokuganKit::HeroineCharacterPreset hero{};
RokuganKit::MaleCharacterPreset man{};
float hairline(float a)const override{
    float old=Villager<Base>::hairline(a),angle=fabsf(a);
    // Raise the sweep over the helix and turn down only behind the pinna.
    // The same edge drives the scalp tint, cap and strand roots.
    if(name=="trav_mitsue" && angle>1.25f && angle<2.22f){
        float arc=curve(angle,{{1.25f,475},{1.40f,574},{1.52f,588},{1.66f,531},
            {1.80f,496},{1.96f,485},{2.04f,518},{2.12f,686},{2.22f,858}});
        if(angle>=1.44f)return mix(arc,old,ease(2.12f,2.22f,angle));
        old=mix(old,arc,ease(1.25f,1.44f,angle));
    }
    if(!camera.radius||(!proportions.foreheadLiftY&&hero.hair.hasFrontBangs)||angle>1.44f)return old;
    float base=curve(angle,{{0,292},{.22f,280},{.49f,284},{.71f,296},{.88f,346},{1.01f,414},{1.13f,398},{1.23f,460},{1.4f,595}});
    // Move the roots on the regenerated skull, preserving the ear,
    // nape, crest and equipment datums. Portrait y increases downward.
    base-=proportions.foreheadLiftY*100.f/this->sy*ease(1.15f,.48f,angle);
    if(name=="trav_mitsue"){
        float lateral=this->radius(base)*sinf(a)*this->sx*.01f;
        base+=.006f*100/this->sy*bell(lateral,.018f)*ease(.88f,.60f,angle);
    }
    return mix(base+4*sinf(a*26)+2*sinf(a*63),old,ease(1.18f,1.44f,angle));
}
// Mitsue's separate, single-pass portrait silhouette. The neutral
// jaw envelope is sampled once. The shared proportional solver is bypassed.
Pt applyPortraitVOvalSilhouette(Pt p,float a)const{
    float t=(p.y-this->eyeY)/(1100.f-this->eyeY);
    if(t<=-.28f||t>=1.25f)return p;
    float zMask=ease(-.040f,.010f,(p.z-this->earAt.z)*this->sz*.01f);
    float env=ease(-.28f,.08f,t)*ease(1.25f,.98f,t);
    float h=curve(t,{{-.28f,.97f},{-.1f,.992f},{.14f,1},{.42f,.972f},{.64f,.918f},
        {.78f,.845f},{.89f,.729f},{1.f,.425f}});
    float side=ease(.30f,1.05f,fabsf(a))*ease(2.21f,1.68f,fabsf(a));
    float x=mix(p.x,73.5f*goal.cheekHalfWidth/this->sx*h*sinf(a),env*side);
    float m=fabsf(x)*this->sx*.01f;
    float guard=ease(.015f,.032f,m);
    float width=.018f*bell(t+.10f,.16f)+.030f*bell(t-.14f,.18f)-.096f*ease(.18f,.77f,t)+.054f*ease(.70f,1.02f,t);
    float slim=.0018f*bell(t-.55f,.22f)*ease(.025f,.055f,m)*zMask*env;
    float chinZ=this->profile(1100.f);
    float frontChinMask=ease(-.016f,-.002f,(p.z-chinZ)*this->sz*.01f);
    float drop=proportions.chinDropY*ease(.50f,1.f,t)*ease(1.25f,1.f,t)*frontChinMask;
    return {x*(1+width*zMask*guard*env),p.y+100*drop/this->sy,p.z-100*slim/this->sz};
}
Pt applyCleanFaceProportions(Pt p,float a)const{
    const auto& c=proportions;
    const float t=(p.y-this->eyeY)/(1100.f-this->eyeY);
    const bool veteran=name=="trav_tamotsu";
    float top=veteran?-.38f:-.15f;
    if(t<=top||t>=1.25f)return p;
    // The carrier narrows below the ears before reaching the mouth.
    // Build the neutral oval from the cheek and chin landmarks in this
    // rig's coordinates first. Preserve the angular location on each ring.
    float angle=fabsf(a);
    float zMask=ease(-.035f,.015f,(p.z-this->earAt.z)*this->sz*.01f);
    float vertical=ease(top,.08f,t)*ease(1.25f,.95f,t);
    float breadth=80*goal.cheekHalfWidth/this->sx;
    if(veteran)breadth=std::min(breadth,this->radius(630)*1.03f);
    float h=curve(t,{{-.15f,1},{.16f,1},{.35f,.989f},{.58f,.93f},
        {.74f,.835f},{.86f,.706f},{1,goal.chinHalfWidth/goal.cheekHalfWidth}});
    float shoulder=ease(.30f,1.05f,angle)*ease(2.21f,1.68f,angle);
    float baseX=mix(p.x,breadth*h*sinf(a),vertical*shoulder);
    float center=ease(.012f,.052f,fabsf(baseX)*this->sx*.01f);
    float delta=(veteran?.015f*bell(t+.10f,.18f):0)+(c.cheekScaleX-1)*bell(t-.16f,veteran?.26f:.24f)
               +(c.lowerCheekScaleX-1)*bell(t-.48f,.28f)
               +(c.jawScaleX-1)*bell(t-.74f,.26f)
               +(c.chinScaleX-1)*bell(t-.96f,.22f);
    float drop=c.chinDropY*100.f/this->sy*bell(t-.95f,.25f)*zMask*ease(.46f,.65f,t);
    float mid=name=="trav_tamotsu"?hero.cheekAndJaw.cheekFullness*100/this->sz:0;
    float cheek=mid*bell(t-.43f,.26f)*bell(angle-.79f,.39f);
    return {baseX*(1+delta*zMask*center*vertical),p.y+drop,p.z+cheek};
}
Pt portraitSurface(Pt neutral,float a,float v)const override{
    float sa=sinf(a),ca=cosf(a),u=fabsf(sa)*378,ang=fabsf(a),y=neutral.y;
    auto& shape=hero.cheekAndJaw;
    if(ca>.55f){
        float flare=goal.alarWidth/.0156f;
        neutral.z=deformNoseBridge(neutral.z,u,v,this->sz,bridgeParams,flare,this->wing,goal.tipProjection,name=="trav_mitsue");
    }
    if(name=="trav_mitsue")return applyPortraitVOvalSilhouette(neutral,a);
    if(proportions.foreheadLiftY>0)return applyCleanFaceProportions(neutral,a);
    if(y>560 && ang<2.22f){
        float cheek=80*goal.cheekHalfWidth/this->sx;
        float q=sat((y-633)/465);
        float taper=curve(q,{{0,1},{.2f,.98f},{.44f,mix(1.f,goal.jawTaper,.40f)},
                {.67f,goal.jawTaper},{1,goal.chinHalfWidth/goal.cheekHalfWidth}});
        float oval=cheek*taper*sa;
        float side=ease(.28f,1.f,ang)*ease(2.19f,1.61f,ang)*ease(1116.f,947.f,v);
        neutral.x=mix(neutral.x,oval,side*ease(560,728,y));
        float pad=goal.midFill*.45f/this->sz*bell((y-802)*this->sy,5.8f);
        float high=shape.cheekProjection*100/this->sz*bell(y-705,118);
        float cheekZone=ease(.31f,.78f,ang)*ease(1.63f,1.f,ang)*ease(588,720,y)*ease(1100,990,y);
        float cheekDepth=neutral.z+.38f*pad+.26f*high;
        neutral.z=mix(neutral.z,cheekDepth,cheekZone);
    }
    return neutral;
}
void identify(){
    {
        auto &p=*this;
        if(name=="trav_tamotsu"){
            camera={514,111,682,19,827,910,105};
            p.eyeX=141;p.eyeHalf=72;p.eyeY=587;p.irisSize=1.22f;p.F.brow=1.95f;
            p.noseWide=1.22f;p.noseOut=1.12f;p.noseTip=1.22f;p.wing=1.22f;
            p.mouthHalf=119;p.mouthDrop=7;p.mouthY=899;p.orbit.depth=7;p.orbit.ridge=14;
            p.orbit.glabella=9;p.brow=14;p.frown=1.17f;p.F.age=.88f;
        }else if(name=="trav_rensei"){
            camera={513,131,708,26,896,1001,96};
            p.eyeX=143;p.eyeHalf=76;p.eyeY=592;p.irisSize=1.34f;p.F.brow=1.18f;
            p.noseWide=1.11f;p.noseOut=.94f;p.mouthHalf=110;p.mouthDrop=-1;p.mouthY=901;
            p.lipFull=1.04f;p.orbit.depth=2.f;p.brow=7.f;
        }else if(name=="trav_gendo"){
            camera={522,133,629,26,825,937,94};
            p.eyeX=141;p.eyeHalf=76;p.eyeY=589;p.irisSize=1.28f;p.F.brow=1.58f;
            p.noseWide=1.16f;p.noseOut=1.01f;p.mouthHalf=111;p.mouthDrop=-2;p.mouthY=909;
            p.orbit.depth=7;p.orbit.ridge=11;p.orbit.glabella=8;p.brow=11;p.frown=1.15f;
        }else if(name=="trav_haruki"){
            camera={525,133,684,27,874,982,94};
            p.eyeX=144;p.eyeHalf=78;p.eyeY=586;p.irisSize=1.35f;p.F.brow=1.24f;
            p.noseWide=1.14f;p.noseOut=.89f;p.mouthHalf=108;p.mouthDrop=2;p.mouthY=903;
            p.lipFull=1.07f;p.brow=7;
        }else if(name=="trav_natsuko"){
            camera={526,172,638,34,884,1018,114};
            p.eyeX=159;p.eyeHalf=76;p.eyeY=585;p.irisSize=1.48f;p.F.iris={98,62,38};
            p.noseWide=1.23f;p.noseOut=.98f;p.wing=1.09f;p.noseLong=1.01f;
            p.mouthHalf=110;p.lipFull=1.26f;p.mouthDrop=-3;p.mouthY=925;
            p.chinform.width=1.03f;p.chinOut=.94f;p.bones.corner=.33f;p.bones.full=3;
            p.F.brow=1.5f;p.F.freckles=.16f;p.orbit.depth=3;
        }else if(name=="trav_shizue"){
            camera={519,146,641,29,858,962,115};
            p.eyeX=144;p.eyeHalf=77;p.eyeY=592;p.irisSize=1.39f;p.F.iris={168,95,30};
            p.noseWide=1.12f;p.wing=1.06f;p.noseOut=.88f;p.noseLong=.98f;
            p.mouthHalf=117;p.lipFull=1.19f;p.mouthDrop=13;p.mouthY=898;
            p.bones.full=5.5f;p.bones.wide=5;p.bones.corner=-.06f;p.chinform.width=.86f;p.blush=.76f;
            p.F.brow=1.08f;
        }else if(name=="trav_mitsue"){
            camera={520,146,627,27,846,947,111};
            p.earSize={1.01f,.98f,.86f};p.earAt.z=319.f;
            p.eyeX=152;p.eyeHalf=79.f*1.14f;p.eyeY=607;p.irisSize=1.32f;p.F.iris={123,44,36};
            p.noseWide=1.23f;p.wing=1.02f;p.noseOut=1.03f;p.noseLong=1.01f;
            p.mouthHalf=112.f*1.18f;p.lipFull=1.30f;p.lipform.lower=.16f;p.mouthDrop=2;p.mouthY=905;p.lipDark={161,76,70};
            p.bones.high=13;p.bones.out=8;p.bones.corner=-.2f;p.chinform.width=.77f;p.chinOut=.82f;
            p.F.brow=1.08f;p.shadow={106,35,28};p.makeup=.52f;p.browInk=.48f;
        }else if(name=="trav_sayo"){
            camera={521,145,575,30,779,888,112};
            p.eyeX=148;p.eyeHalf=74;p.eyeY=604;p.irisSize=1.47f;p.F.iris={116,72,32};
            p.noseWide=1.06f;p.wing=1.03f;p.noseLong=.92f;p.noseOut=.82f;
            p.mouthHalf=114;p.mouthDrop=12;p.lipFull=1.15f;p.mouthY=893;
            p.bones.full=7;p.bones.wide=3;p.chinform.width=.94f;p.bones.corner=.08f;
            p.F.brow=1.29f;p.F.freckles=.38f;p.blush=.68f;
        }else return;
        using namespace RokuganKit;
        if constexpr(std::is_same_v<Base,Man>){
            man=name=="trav_rensei"?getHero01_Rensei():name=="trav_gendo"?getHero02_Gendo():
                name=="trav_haruki"?getHero03_Haruki():getHero04_Tamotsu();
            hero=sharedFeatures(man);
            p.age=man.skinAndBeard.ageWrinkleIntensity;
        }else hero=name=="trav_natsuko"?getHeroine1_ScarredWarrior():
             name=="trav_shizue"?getHeroine2_AmberBob():
             name=="trav_sayo"?getHeroine3_FreckledHalfUp():getHeroine4_CrimsonSlickHair();
        const auto& preset=hero.cheekAndJaw;
        auto& n=hero.nose;
        goal=directTarget(name);
        proportions=cleanProportions(name);
        if(proportions.foreheadLiftY>0){
            if constexpr(std::is_same_v<Base,Man>){
                hero.skin.hasBeautyMark=(name=="trav_rensei");
                hero.skin.beautyMarkOffset={.032f,-.015f,0};
            }
            printf("RADIAL %s %.3f %.3f %.3f %.3f drop=%.2f lift=%.2f mm\n",name.c_str(),
                proportions.cheekScaleX,proportions.lowerCheekScaleX,proportions.jawScaleX,
                proportions.chinScaleX,proportions.chinDropY*1000,proportions.foreheadLiftY*1000);
        }
        if(name=="trav_mitsue"){
            n.bumpPosition=.40f;n.radixDepth=-.001f;n.tipTilt=.001f;
            p.frown=.08f;
            p.submentalLift=characterPreset(name).contour.subMentalLiftY*100.f;
        }
        n.bridgeHeight=goal.bridgeProjection;
        n.bridgeWidth=goal.bridgeWidth;
        n.dorsalBump=goal.bump;
        n.alarWidthScale=goal.alarWidth/.0156f;
        bridgeParams={goal.bridgeProjection,goal.bridgeWidth,goal.bump,n.bumpPosition,n.radixDepth,n.tipTilt};
        printf("TARGET %s bridge %.2f tip %.2f width %.2f alar %.2f bump %.2f\n",name.c_str(),
            goal.bridgeProjection*1000,goal.tipProjection*1000,goal.bridgeWidth,goal.alarWidth*1000,goal.bump*1000);
        p.eyeY-=14; p.eyeX+=5.f; p.mouthY=std::min(912.f,p.mouthY);
        p.browIn=55;p.browOut=258;
        if constexpr(std::is_same_v<Base,Woman>){p.frown*=.55f;p.liner=1.38f;}
        else p.liner=.75f;
        p.wing*=.90f;p.noseOut*=.92f;p.noseTip*=.70f;
        p.mouthHalf*=preset.mouthWidthScale;p.hollow=0;p.full=1.12f;
        p.chinform.width=proportions.foreheadLiftY?1.f:preset.chinWidth;
        p.chinform.height=proportions.foreheadLiftY?0.f:preset.chinHeight*100.f/p.sy;
        p.chinform.cleft=0;
        p.bones.corner=0;p.bones.full=preset.cheekFullness*1000.f;
        p.bones.out+=preset.cheekProjection*640.f;
        p.browHairs=name=="trav_tamotsu"?200:140;p.measuredPortrait=true;
        if(const char *path=getenv("TRAVELER_REFERENCE")){
            Wic io;reference=io.loadPNG(path);
            if(reference.w!=1024||reference.h!=1536)throw std::runtime_error("unexpected detail camera");
            style=extractPhotorealSkinFromPortrait(reference,camera,name=="trav_natsuko");
            ring::NoseBridgeParams raw{};
            if(!extractNoseBridgeFromPortrait(reference,camera,raw))throw std::runtime_error("bridge measurement failed");
            auto automatic=registerBridge(raw);
            (void)automatic; // Diagnostic only. Final portrait targets take precedence.
        }
        printf("PRESET %s bridge %.2f width %.2f bump %.2f position %.2f radix %.2f tilt %.2f alar %.2f\n",
            hero.id.c_str(),1000*n.bridgeHeight,n.bridgeWidth,1000*n.dorsalBump,n.bumpPosition,1000*n.radixDepth,1000*n.tipTilt,n.alarWidthScale);
        auto color=[](RokuganKit::Color3 c){return ring::Color3{c.r,c.g,c.b};};
        auto& skin=hero.skin;
        p.F.iris=displayColor(color(skin.irisColorLinear));
        p.F.freckles=skin.freckleIntensity;
        style.hasNoseBridgeScar=skin.hasNoseBridgeScar;
        style.baseSkinLinear=color(skin.baseSkinLinear);
        style.cheekBlushTint=color(skin.cheekBlushTint);
        style.lipVascularTint=color(skin.lipVascularTint);
        style.cheekBlushAmount=skin.cheekBlushAmount;
        style.poreDepthScale=skin.poreDepthScale;
        style.tZoneOiliness=skin.tZoneOiliness;
        p.blush=mix(p.blush,skin.cheekBlushAmount*1.9f,.45f);
    }
}
Visage::Slit lids(float u)const override{
    if(!camera.radius)return Villager<Base>::lids(u);
    float t=clampf((u-this->eyeX)/this->eyeHalf,-1,1),r=sqrtf(std::max(0.f,1-t*t)),y=this->eyeY;
    if(name=="trav_tamotsu"){y+=3-7*t;return {y-16*r,y+18*r,r};}
    if(name=="trav_gendo"||name=="trav_rensei"||name=="trav_haruki"){
        bool soft=name=="trav_haruki";
        y+=4-(soft?5.f:11.f)*t;
        return {y-r*(soft?31.f:22.f),y+r*(soft?26.f:21.f),r};
    }
    if(name=="trav_mitsue"){
        y+=6.8f-11.2f*t-6.8f*r+2.6f*t*t*r;
        return {y-r*(27.8f-3.8f*t),y+r*(25.5f-2.8f*t),r};
    }
    if(name=="trav_sayo"){
        float edge=powf(r,1.26f);y+=10-10.7f*t;
        return {y-(39-5*t)*edge,y+(14+5*t)*edge,edge};
    }
    if(name=="trav_shizue"){
        y+=2-8.9f*t+4.2f*t*t+3*bell(t+1,.19f);
        return {y-(30+3*t)*r,y+(25+t)*r,r};
    }
    y+=6-8*t-6*t*t+6*bell(t+1,.2f);
    return {y-(32+3*t)*r,y+(24-t)*r,r};
}
float jawRise(float ca)const override{
    if(!camera.radius)return Villager<Base>::jawRise(ca);
    float lift=98+100*(.65f-hero.cheekAndJaw.jawUndersideLevel);
    return mix(Villager<Base>::jawRise(ca),lift*(1-sq(sat(ca))),ease(-.22f,.54f,ca));
}
float browLine(float t)const override{
    if(!camera.radius)return Villager<Base>::browLine(t);
    float E=this->eyeY;
    if(name=="trav_tamotsu")return E-36-22*t-14*sinf(t*3.14f);
    if(name=="trav_gendo")return E-34-32*t-12*sinf(3.14f*t);
    if(name=="trav_rensei"||name=="trav_haruki")return E-51-16*t-17*sinf(3.14f*t);
    if(name=="trav_natsuko")return E-46-52*t-12*sinf(t*3.14f);
    if(name=="trav_mitsue")return E-51-27*t-13*sinf(t*3.14f);
    if(name=="trav_shizue")return E-58-19*t-17*sinf(t*3.14f);
    return E-62-10*t-20*sinf(t*3.14f);
}
Ink fitting(const Spot& s)const{
    Ink k=Villager<Base>::fitting(s);
    if(!camera.radius||s.area!=Eye)return k;
    bool rt=s.uv.x<.522f;
    float t=(s.uv.x-(rt?.304f:.535f))/.20f,f=(s.uv.y-.82f)/.128f;
    float u=this->eyeX+(2*t-1)*(this->eyeHalf+8);
    auto e=lids(u);
    float R=22.5f*this->irisSize,x=(u-this->eyeX)/R,y=(mix(e.hi-6,e.lo+6,f)-this->eyeY+2)/R;
    float r=hypotf(x,y),g=rt?-1.f:1.f;
    if(r<1.11f){
        V3 c=ring::iris(x*R,y*R,R,this->iris());
        if(!reference.d.empty()){
            float a=camera.mid+g*(camera.irisX+camera.radius*x);
            V3 lens=capture::sample(reference,a,camera.irisY+camera.radius*y);
            c=mix(c,lens*1.24f,.61f*ease(-.84f,-.44f,y)*ease(1,.86f,r));
        }
        c=mix(c,{16,12,15},.84f*ease(.76f,1,r));
        c=mix(c,{9,8,11},ease(.395f,.335f,r));
        c=c*(.59f+.47f*ease(.02f,.51f,f));
        c=mix(c,{240,245,252},.92f*bell(g*x-.23f,.143f)*bell(y+.27f,.127f));
        c=mix(c,{201,216,228},.74f*bell(g*x-.06f,.048f)*bell(y+.24f,.075f));
        k.color=mix(k.color,c,ease(1.09f,.93f,r));
    }
    applyEyeballLidShadowAndCorners(k,t,f);
    return k;
}
// The measured eyelid curves include the canthal tilt, so the distance
// is taken to the live curved margin in portrait space on both sides.
void applyEyelidAndSocketDetail(Ink& k,float x,float v)const{
    float d=fabsf(x-this->eyeX)/this->eyeHalf;
    auto e=lids(x);
    float mask=ease(1.17f,.84f,d);
    float root=mask*bell(v-e.hi+1.6f,4.6f);
    float fold=mask*bell(v-e.hi+23,7.7f);
    float wet=mask*bell(v-e.lo-1,3.25f);
    float brow=bell(v-browLine(sat((x-55)/203)),10)*ease(40,68,x)*ease(272,231,x);
    if(name=="trav_mitsue"){
        float outer=ease(this->eyeX-this->eyeHalf*.42f,this->eyeX+this->eyeHalf*.10f,x);
        float stroke=bell(v-e.hi+2.5f,6.4f)*mask*outer;
        float dx=x-this->eyeX-this->eyeHalf;
        float flick=bell(v-(this->eyeY-11-.57f*dx),5.f)*ease(-10,2,dx)*ease(34,5,dx);
        k.color=mix(k.color,{91,23,22},.68f*stroke+.8f*flick);
    }
    k.color=mix(k.color,{53,38,33},.68f*root);
    k.color=k.color*(1-.135f*fold-.15f*brow);
    k.color=mix(k.color,{225,164,158},.45f*wet);
    k.rough=mix(k.rough,.08f,.75f*wet);
    k.thick=mix(k.thick,.74f,wet);
}
void applyEyeballLidShadowAndCorners(Ink& k,float t,float f)const{
    float aperture=sat((f-.11f)/.78f);
    float shade=.62f*ease(.24f,0,aperture)+.30f*ease(.90f,1.f,aperture);
    k.color=product(k.color,mix(V3{1,1,1},V3{.36f,.34f,.40f},shade));
    k.color=mix(k.color,{202,136,126},.44f*ease(.68f,.98f,fabsf(2*t-1)));
    k.rough=mix(.10f,.035f,bell(aperture-.92f,.052f));
}
// Port of the supplied skin baker. Coordinates here are bind centimetres,
// X forward, Z across. The texture writer differentiates height per texel.
void surface(Ink& k,const Spot& s,float u,float v)const{
    if(!camera.radius || v<270 || v>1100 || fabsf(u)>355)return;
    float x=fabsf(u),mask=ease(270,375,v)*ease(1100,1020,v)*ease(355,290,x);
    auto e=lids(x);
    float lip=bell(v-this->lips(x),30)*ease(this->mouthHalf+2,this->mouthHalf-18,x);
    float clear=mask*(1-lip)*(1-bell(x-this->eyeX,78)*bell(v-this->eyeY,39));
    if(!mask)return;
    V3 p=s.p;
    float cheek=bell(x-198,107)*bell(v-713,70),tip=bell(x,68)*bell(v-758,52);
    float tzone=sat(bell(x,112)*ease(420,535,v)*ease(830,765,v)+.54f*bell(x,85)*bell(v-1015,41));
    float pore=ease(.38f,.05f,cells(p*22.f)),fine=ease(.34f,.04f,cells(p*45.f));
    float warp=cloud(p*9.f)*.15f;
    float lines=powf(fabsf(sinf((p.z+p.y+warp)*38)*sinf((p.z-p.y-warp)*38)),.40f);
    float grain=.0025f*lines-(pore+.45f*fine)*(.0045f+.0085f*tzone)*style.poreDepthScale;
    k.height=mix(k.height,grain,.43f*clear);
    k.rough=mix(k.rough,.54f-.20f*style.tZoneOiliness*tzone+.06f*pore,.69f*clear);
    k.rough=mix(k.rough,.23f,lip*.67f);
    k.thick=mix(k.thick,.74f,.5f*tip+.44f*lip);
    k.color=k.color+(V3{4,2,-2}*bell(v-421,125)+V3{9,-3,-1}*(cheek+.8f*tip)-V3{5,2,1}*bell(v-980,98))*clear;
    k.color=k.color*(1.f+clear*(.031f*cloud(p*.38f)-.028f*pore));
    float scar=0,rim=0;
    if(style.hasNoseBridgeScar){
        float at=705-31*bell(u-4,61)+5*sinf(.035f*u)+9*cloud(p*1.8f);
        float gap=fabsf(v-at),span=ease(231,137,x);
        scar=span*ease(6.8f,1.1f,gap);rim=span*bell(gap-6.8f,2.7f);
    }
    float weight=clear*ease(286,190,x)*bell(v-701,64)*(1-scar);
    if(weight>.01f && this->F.freckles>0){
        float a=ease(.245f,.08f,cells(p*6.15f))*(.52f+.65f*cloud(p*3.f));
        float b=ease(.21f,.06f,cells(p*10.6f+V3{8,1,7}))*.49f;
        k.color=product(k.color,mix(V3{1,1,1},V3{.63f,.46f,.37f},weight*(a+b)*this->F.freckles));
    }
    if(scar+rim>0){
        rim*=.69f+.57f*cloud(p*1.4f);
        k.height=mix(k.height,0.f,scar)-.010f*scar+.0035f*rim;
        k.color=mix(k.color,V3{194,126,104},.42f*scar);
        k.color=mix(k.color,V3{213,156,132},.24f*rim);
        k.rough=mix(k.rough,.27f,scar);k.thick=mix(k.thick,.97f,scar);
    }
    if(!reference.d.empty()){
        auto col=displayColor(style.baseSkinLinear);
        k.color=k.color+(col-this->tone.base)*(.15f*clear);
        auto tint=style.cheekBlushTint;
        k.color=product(k.color,mix(V3{1,1,1},V3{tint.r,tint.g,tint.b},cheek*style.cheekBlushAmount*.45f));
        auto l=style.lipVascularTint;
        k.color=product(k.color,mix(V3{1,1,1},V3{l.r,l.g,l.b},.22f*lip));
    }
    applyEyelidAndSocketDetail(k,x,v);
    if(hero.skin.hasBeautyMark&&v>490&&v<760){
        auto lin=[](float t){return srgbToLinear(uint8_t(clampf(t,0,255)));};
        RokuganKit::Color3 c{lin(k.color.x),lin(k.color.y),lin(k.color.z)};
        float sx=this->sx/100,sy=this->sy/100;
        RokuganKit::applyPortrait4MakeupAndBeautyMark({u*sx,-v*sy,.05f},{0,0,0},
            {this->eyeX*sx,-this->eyeY*sy,0},this->eyeHalf*sx,.115f,hero.skin,c,k.rough);
        k.color=displayColor({c.r,c.g,c.b});
    }
}
void portraitInk(Ink& k,float u,float v)const{
    if(reference.d.empty()||fabsf(u)>325||v<320||v>1080)return;
    auto& C=camera;float x=fabsf(u),eye=this->eyeY;
    auto e=lids(x);
    float a=mix(C.irisX/this->eyeX,C.mouth/this->mouthHalf,ease(eye+80,this->mouthY,v));
    float b=curve(v,{{280,C.irisY-315},{eye,C.irisY},{801,C.noseY},{this->mouthY,C.lipsY},{1100,C.lipsY+198}});
    float y=C.mid+u*a;
    float edge=ease(318,240,x)*ease(330,460,v)*ease(1080,1000,v);
    if(name=="trav_mitsue"){
        // The photograph narrows toward the chin. Do not project its
        // background or the neck's shadow onto the moving lower cheek.
        float border=curve(b,{{620,298},{835,273},{950,221},{1010,175},{1080,99},{1124,0}});
        edge*=mix(1.f,ease(border-14,border-82,fabsf(y-C.mid)),ease(780,895,b));
    }
    float lidsMask=ease(this->eyeHalf+21,this->eyeHalf-6,fabsf(x-this->eyeX))*ease(e.hi-15,e.hi+1,v)*ease(e.lo+14,e.lo-1,v);
    float browMask=bell(v-browLine(sat((x-55)/203)),25)*ease(22,65,x);
    float w=edge*(1-lidsMask)*(1-browMask);
    if(w<=0)return;
    V3 spot=capture::sample(reference,y,b);
    V3 avg{};for(int i=0;i<8;i++){float angle=i*tau/8;avg=avg+capture::sample(reference,y+6*cosf(angle),b+6*sinf(angle))*.125f;}
    V3 diff=spot-avg;
    float lips=bell(v-this->lips(x),42)*ease(this->mouthHalf+18,this->mouthHalf,x);
    float nose=bell(x,85)*bell(v-796,40);
    float* channel[]={&k.color.x,&k.color.y,&k.color.z};
    for(int j=0;j<3;j++){
        float delta=clampf(diff[j],-17.f,16.f);
        float pigment=clampf(spot[j]-k.color[j],-54.f,46.f);
        *channel[j]=clampf(k.color[j]+w*(.51f*delta+.31f*pigment)*(1-.35f*nose-.27f*lips),0.f,255.f);
    }
}


