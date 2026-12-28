// Separate sleeve, guard, hakama, knee, greave and tabi surfaces. The
// evidence comes from the measured section volume and opposed source masks.
#pragma once
#include "armour.h"
namespace studio {
struct Limbs:Armour {
    using Armour::Armour;
    static float armAxis(float v){
        return curve(v,{{267,110},{280,119},{319,142},{383,159},{446,177},
          {487,191},{534,212},{563,228},{607,246},{680,271},{723,278},{763,281},{838,279}});
    }
    static float armDepth(float v) {
        return curve(v,{{275,-13},{358,-19},{430,-12},{510,-9},{558,-8},{632,-2},{688,1},{754,8},{844,18}});
    }
    static V3 arm(float s,float a,float v,float radius,float depth,float slope=.33f) {
        float x=sinf(a)*radius;
        return p(s*armAxis(v)+x,v-s*slope*x,armDepth(v)+depth*cosf(a));
    }
    void sleeve(float s) {
        Link binding{Sleeve,s};
        auto body=[&](float a,float t) {
            float v=mix(274,571,t);
            float radius=curve(v,{{274,6},{282,15},{310,27},{347,31},{394,35},{429,40},{449,43},
                {471,46},{484,51},{498,44},{513,48},{533,43},{546,42},{564,34},{571,29}});
            float z=armDepth(v);
            float measured=shape.width(s*armAxis(v),v,z,s*(radius+15),s*(radius-15),s*radius);
            float blend=ease(427,462,v)*ease(559,530,v);
            radius+=clampf(s*measured-radius,-5,5)*.38f*blend;
            float fold=2.2f*sinf(5*a+v*.009f)+1.24f*sinf(10*a-v*.02f);
            float gather=(2.81f*sinf(v*.179f+s*2.1f*sinf(a)+.51f*cosf(3*a))+
                         1.55f*sinf(v*.322f-2.1f*cosf(a)))*ease(404,485,v);
            return arm(s,a,v,radius+fold+gather,radius*.97f+fold+gather,.29f);};
        sheet(binding,Indigo,63,83,body);
        // The inner sleeve carries through the shoulder and under the tie.
        // Its flexible gusset stays behind the rigid shoulder leaves when
        // the arm is drawn forward to grasp a shaft or raised to strike.
        auto gusset=[&](float a,float t) {
            float v=mix(269.f,381.f,t);
            float width=curve(v,{{269,3},{281,28},{305,44},{337,43},{381,29}});
            float depth=curve(v,{{269,4},{282,31},{307,48},{334,42},{381,29}});
            auto q=arm(s,a,v,width,depth,.18f);
            q.x-=s*(13+11*ease(344,280,v))*ease(381,312,v);
            return q;
        };
        sheet(binding,Indigo,51,33,gusset);
        for(int i=0;i<4;i++){
            float v=541+10*i;
            trim(binding,i<2?Strap:Hide,[&](float f){float a=tau*f;
                return arm(s,a,v,41.3f-i*1.2f,41.f-i*1.25f,.39f);
            },i==0?4.65f:4.1f,54,7);
        }
    }
    void shoulder(float s) {
        Link link{Shoulder,s};
        // The four leaves turn around the outside of the arm. Mirroring
        // a leaf also reverses its winding and its outer brass binding.
        for(int i=0;i<4;i++) {
            auto tile=[&](float u,float t,float gap=0.f){
                float f=(i+t)/4.f;
                float y=285+153*f+7*sq(u)-5*sinf(3.14f*t);
                float x=157+82*f-59*sq(u)-8*sq(f)+3*t;
                float z=-16+(58+6*f)*u;
                float channel=1.05f*cosf(12.566f*u);
                return p(s*(x+gap+channel),y,z+u*gap*.59f);};
            auto shell=[&](float u,float t){return tile(u,t);};
            if(i==0){
                auto lip=[&](float u,float t){
                    auto point=tile(u,0,-1.3f);
                    point.x-=s*(38+9*(1-sq(u)))*t;
                    point.y+=14.2f*sinf(t*3.14159265f)-6*t;
                    point.z-=9*u*t;return point;
                };
                sheet(link,Iron,36,15,lip,s<0,-1,1);
                // From below the raised shoulder exposes the reverse of
                // this turned edge. Back the metal with the same lining
                // as the four leaves so the gold trim stays connected.
                sheet(link,Lining,36,15,[&](float u,float t) {
                    auto point=lip(u,t);
                    point.y-=.92f*sinf(t*3.14159265f);
                    return point;
                },s>0,-1,1);
                bound(link,Gold,lip,2.41f,false,16);
                trim(link,Gold,[&](float t){return lip(2*t-1,.86f);},2.15f,32,7);
            }
            sheet(link,Iron,36,11,shell,s>0,-1,1);
            sheet(link,Lining,24,6,[&](float u,float t){return tile(u,t,-4.8f);},s<0,-1,1);
            bound(link,Gold,shell,2.31f,false,13);
            if(i==0||i==3) trim(link,Gold,[&](float t){return tile(2*t-1,i==0?0.f:1.f,1.1f);},3.5f,36,7);
            else trim(link,Edge,[&](float t){return tile(2*t-1,1,.7f);},1.44f,36,6);
            trim(link,Strap,[&](float t){return tile(2*t-1,.63f,3);},2.91f,42,7);
            for(int j=-3;j<=3;j++) {
                float u=.296f*j;
                float yaw=s*(1.57f-u*1.29f);
                rivet(link,tile(u,.63f,4.4f),{3.7f,5.1f,3.1f},Crimson,8,yaw);
                if(std::abs(j)==3)
                    rivet(link,tile(u,.37f,3.3f),{2.71f,3.31f,2.77f},Gold,8,yaw);
            }
        }
    }
    void forearm(float s,bool preview) {
        Link br{Bracer,s},gl{Glove,s};
        auto radius=[](float v){
            return curve(v,{{536,31},{552,40},{589,39},{625,32},{676,25},{695,24}});};
        auto under=[&](float a,float t) {
            float v=mix(545,704,t),r=radius(v);
            return arm(s,a,v,r,r*.98f,.32f);};
        sheet(br,Hide,45,28,under);
        auto lamella=[&](float u,float t,float gap=0) {
            float v=561+111*t-7*(1-u*u),r=radius(v);
            float a=s*(1.22f+1.74f*u);
            float rib=1.24f*powf(fabsf(cosf(3.14f*u*4)),7);
            return arm(s,a,v,r+1.5f+rib+gap,r+1.5f+rib+gap,.32f);};
        auto plate=[&](float u,float t){return lamella(u,t);};
        sheet(br,Iron,41,31,plate,s<0,-1,1);
        bound(br,Gold,plate,1.77f,true,27);
        for(float u:{-.47f,0.f,.47f})trim(br,Edge,[&](float t){return lamella(u,t,.6f);},.73f,24);
        for(float v:{555.f,667.f,686.f}){
            trim(br,Strap,[&](float t){float a=tau*t;
                return arm(s,a,v,radius(v)+4,radius(v)+4,.28f);
            },3.41f,54,7);
        }
        auto glove=[&](float a,float t){
            float v=mix(679,774,t),r=curve(t,{{0,23},{.23f,25},{.67f,28},{.9f,26},{1,21}});
            return arm(s,a,v,r,28+9*sinf(2.42f*t),.15f);};
        sheet(gl,Hide,42,24,glove);
        auto handplate=[&](float u,float t){
            float a=s*(1.28f+1.12f*u);
            float v=697+t*(61-12*sq(u));
            return arm(s,a,v,28+3*t,36+4*t,.19f);};
        sheet(gl,Iron,22,18,handplate,s<0,-1,1);
        bound(gl,Gold,handplate,1.58f,true,18);
        if(preview){
            // In the native fit these preview contact shapes are removed.
            // The real 28 articulated finger chains and exposed shared
            // hand surfaces continue to carry grips and held equipment.
            for(int j=0;j<5;++j){
                auto finger=[&](float a,float t) {
                    float reach[]={58,67,78,77,62};
                    float start=j==0?732.f:761.f;
                    float x=j==0?256-4*sinf(3.14f*t):294-(j-1)*5-8*t*t;
                    float z=j==0?24.f:-15.f+(j-1)*15.f;
                    float width=((j==0?9.3f:7.8f)-1.55f*t)*sqrtf(std::max(.004f,1-sq(ease(.90f,1,t))));
                    return p(x*s+width*sinf(a),start+t*reach[j],z+width*cosf(a)+t*t*8);};
                sheet({Underlay,s},Skin,11,17,finger);
            }
        }
    }
    static float legAxis(float v) {
        return curve(v,{{617,66},{737,80},{810,85},{916,97},{1016,106},{1077,109},
                        {1161,114},{1294,121},{1382,123},{1494,126}});
    }
    static float legDepth(float v) {
        return curve(v,{{620,1},{751,0},{891,-1},{985,0},{1054,9},{1155,-3},{1262,-5},{1376,0},{1470,1}});
    }
    void trousers(float s) {
        Link leg{Trouser,s};
        auto shapeLeg=[&](float a,float t){
            float v=mix(619,1068,t);
            float center=legAxis(v);
            float r=curve(v,{{619,55},{661,65},{765,83},{841,91},{896,98},{930,94},
                {967,92},{985,89},{1003,73},{1021,57},{1043,43},{1068,36}});
            float z=curve(v,{{619,88},{694,104},{790,112},{838,115},{912,105},
                {961,99},{996,78},{1024,51},{1055,41}});
            float folds=(3.4f*sinf(a*9+v*.015f)+2.7f*cosf(a*6-v*.012f)+1.38f*sinf(a*15+v*.03f));
            float gathers=ease(913,987,v)*(5.2f*sinf(v*.142f+2.24f*sinf(2*a))+2.28f*cosf(v*.27f-3*a))*ease(1044,1008,v);
            float ca=cosf(a),sa=sinf(a);
            float xCenter=s*center;
            float width=shape.width(xCenter,v,2,s*(r+13),s*(r-12),s*r);
            float outer=ease(-.33f,.74f,s*sa);
            r+=clampf(s*width-r,-8,7)*.47f*outer*ease(812,878,v);
            float f=shape.range(xCenter,v,z+18,z-17,z);
            z+=clampf(f-z,-10,9)*.49f*ease(834,905,v)*ease(.1f,.72f,ca);
            r=std::min(r+folds+gathers,center-1+25*ease(931,815,v));
            return p(xCenter+sa*r,v+4*sinf(a*4)*ease(901,988,v),
                     legDepth(v)+(z+folds+gathers)*ca);};
        sheet(leg,Navy,80,104,shapeLeg);
    }
    void lower(float s) {
        Link knee{Knee,s},leg{Shin,s},foot{Boot,s};
        auto calf=[](float v){
            return curve(v,{{1023,48},{1067,48},{1103,45},{1140,49},{1196,47},
                {1262,39},{1329,31},{1364,29},{1387,33}});
        };
        auto pad=[&](float a,float v,float lift=0.f){
            float r=calf(v);
            return p(s*legAxis(v)+(r+lift)*sinf(a),v,legDepth(v)+(r+lift)*cosf(a));};
        sheet(leg,Navy,52,65,[&](float a,float t){
            float v=1029+394*t;
            return pad(a,v,1.74f*sinf(a*7+v*.035f)+2.16f*sinf(v*.16f+2.21f*cosf(a))*ease(1307,1354,v));});
        auto shin=[&](float u,float t,float gap=0.f){
            float v=1101+230*t+7*sq(u);
            float a=u*1.24f+s*.15f;
            return pad(a,v,3.6f+1.79f*cosf(4*3.14f*u)+gap);};
        sheet(leg,Iron,49,46,[&](float u,float t){return shin(u,t);},false,-1,1);
        for(float u:{-1.f,1.f})trim(leg,Gold,[&](float t){return shin(u,t,1.5f);},1.73f,42);
        for(float u:{-.74f,-.25f,.25f,.74f})trim(leg,Edge,[&](float t){return shin(u,t,.84f);},.93f,30,5);
        for(float v:{1102.f,1140.f,1199.f,1274.f,1335.f,1385.f}){
            bool cuff=v==1335.f;
            bool nearAnkle=v>1350;
            float support=(cuff||nearAnkle)?2.7f:5.7f;
            auto band=[&](float u){
                float a=(u-.5f)*tau;
                return pad(a,v+1.41f*sinf(4*a),support);
            };
            trim(nearAnkle?foot:leg,cuff?Gold:Strap,band,cuff?7.4f:v==1102?6.35f:3.05f,66,8);
            if(!cuff&&!nearAnkle){
                for(float t:{.35f,.65f}) {
                    rivet(leg,band(t),{4,6.3f,4.5f},Gold,8,(t-.5f)*tau);
                    rivet(leg,band(t)+V3{0,0,3.3f},{3.1f,4.6f,3.2f},Crimson,8,(t-.5f)*tau);
                }
            }
        }
        for(float v:{1045.f,1093.f})trim(knee,Strap,[&](float t){return pad(t*tau,v,3.5f);},5.18f,58);
        auto cap=[&](float a,float r,float gap=0.f){
            float v=1057+42*r*sinf(a);
            return p(s*legAxis(v)+44*r*cosf(a),v,53-9*r*sinf(a)+34*sqrtf(std::max(0.f,1-r*r))+gap);};
        rivet(knee,p(s*legAxis(1057),1057,38),{46,44,34},Hide,23);
        sheet(knee,Iron,64,19,[&](float a,float t){return cap(a,.004f+.994f*t);},true);
        for(float r:{.91f,.994f})trim(knee,r<.95f?Strap:Gold,[&](float t){return cap(t*tau,r,1);},r<.95f?3.03f:2.62f,57);
        trim(knee,Strap,[&](float u){return pad(-1.35f*s+u*.34f,1097+43*u,8+14*u);},4.81f,19);
    }
    void boots(float s) {
        Link foot{Boot,s};
        auto shoe=[&](float a,float t,float gap=0) {
            float d=mix(-52.f,144.f,t);
            float width=curve(t,{{0,11},{.045f,29},{.14f,32},{.42f,34},{.71f,41},{.89f,39},{.97f,30},{1,2}});
            float height=curve(t,{{0,18},{.09f,73},{.24f,87},{.39f,79},{.55f,58},
                {.74f,43},{.9f,32},{.98f,20},{1,6}});
            float x=(width+gap)*sinf(a);
            float raised=.5f+.5f*cshape(a,.77f);
            float split=bell(x*s+10,2.6f)*ease(.68f,.97f,t);
            return p(s*(121+24*t)+x,1481-height*raised+split*9-gap,
                     d-14*split);};
        sheet(foot,Hide,54,46,[&](float a,float t){return shoe(a,t);},false);
        auto sole=[&](float u,float t){
            float a=tau*(u-.5f);
            float z=46+100*cosf(a);
            float x=39*sinf(a)*(.96f+.18f*cosf(a));
            return p(s*(121+.122f*(z+52))+x,1476+17*t,z);};
        sheet(foot,Sole,78,7,sole,false,0,1);
        for(float v:{0.f,1.f}){
            auto middle=p(133*s,1476+17*v,46);
            sheet(foot,Sole,78,4,[&](float u,float t){return mix(middle,sole(u,v),t);},v>0,0,1);
        }
        for(float t:{.08f,.88f})trim(foot,Edge,[&](float u){return sole(u,t);},1.93f,87);
        for(float t:{.20f,.43f,.70f})trim(foot,Gold,[&](float u){
            float a=mix(-1.94f,1.94f,u);
            return shoe(a,t+.106f*sq(sinf(a)),1.1f);},3.36f,34,7);
        for(float j:{-1.f,1.f})trim(foot,Gold,[&](float u){
            return shoe(j*mix(1.48f,.09f,u),mix(.22f,.58f,u),.96f);},3.21f,24);
    }
    void assembleSuit(bool preview){
        constructTorso(preview);
        for(float s:{-1.f,1.f}){
            sleeve(s);shoulder(s);forearm(s,preview);
            trousers(s);lower(s);boots(s);
        }
    }
};
} // namespace studio
