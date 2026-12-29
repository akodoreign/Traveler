// Hiruma Natsuko, A173. Dimensions in the approved 1024 x 1536 front plane.
// Width and depth sections are sampled from the fitted 30-camera volume.
// Layer boundaries, rivets and braid paths follow marked visible landmarks.
#pragma once
#include "textiles.h"
namespace studio {
struct Armour:Tailor {
    Armour(Model& target,const Hull& hull,const vector<Source>& refs):Tailor{target,hull,refs}{}
    struct Section {float x,f,b;};
    static float rear(float a){return .5f-.5f*cosf(a);}
    static float cshape(float a,float power=.85f){float c=cosf(a);return sign(c)*powf(fabsf(c),power);}
    Section chest(float v)const{
        float x=curve(v,{{225,37},{239,42},{269,68},{288,102},{315,114},{353,115},{414,117},
                        {460,112},{497,107},{546,99},{601,115},{643,118},{685,126}});
        float f=curve(v,{{225,32},{247,36},{276,45},{307,65},{347,95},{391,110},{420,114},
                        {460,110},{510,101},{550,96},{603,106},{642,113},{683,119}});
        float b=curve(v,{{225,36},{247,43},{277,51},{300,63},{342,83},{390,87},{437,88},
                        {487,78},{543,74},{595,86},{656,101},{690,112}});
        float front=shape.range(0,v,f+16,f-14,f),back=-shape.range(0,v,-b-15,-b+14,-b);
        float width=shape.width(0,v,3,x+12,x-8,x);
        // In the upper back the ponytail changes the outer silhouette. Its
        // observation never inflates the inferred breastplate underneath.
        return {x+clampf(width-x,-5,4)*.55f,
                f+clampf(front-f,-6,6)*.50f,b+clampf(back-b,-5,5)*.48f};
    }
    V3 trunk(float a,float v,float gap=0)const{
        auto r=chest(v);
        float c=cshape(a,.83f);
        return p((r.x+gap)*sinf(a),v,((c>0?r.f:r.b)+gap)*c);
    }
    void robe(bool showNeck) {
        if(showNeck) {
            sheet({Underlay},Skin,60,35,[&](float a,float t){
                float v=238+82*t;
                return p(2+(32+21*t*t)*sinf(a),v,(33+31*t*t)*cosf(a));
            });
        }
        // The rear collar is continuous. The front drops to the exact
        // ivory V before the dark lapels cross beneath the left side.
        auto neckline=[&](float a){
            float s=fabsf(sinf(a));
            return 228+6*(1-sq(cosf(a)))+62*powf(1-s,1.72f)*ease(.08f,.79f,cosf(a));};
        auto cloth=[&](float a,float f) {
            float v=mix(neckline(a),653,f);
            float folds=(1.35f*sinf(11*a+v*.018f)+.86f*sinf(18*a-.005f*v))*ease(252,330,v);
            float back=8.6f*ease(.38f,-.7f,cosf(a))*ease(313,260,v);
            return trunk(a,v,mix(0.f,-7.f,ease(295,366,v))+folds+back);
        };
        sheet({Trunk},Indigo,132,89,cloth);
        auto collar=[&](float a,float t) {
            float v=neckline(a)+15*t;
            float easeAtBack=3.85f*ease(.73f,-.31f,cosf(a))+6.7f*ease(.38f,-.7f,cosf(a));
            return trunk(a,v,2.36f+easeAtBack+1.27f*sinf(3.14f*t));};
        sheet({Collar},Silk,136,9,collar);
        trim({Collar},Silk,[&](float t){return collar(tau*(t-.5f),0);},1.28f,114);
        // Inner facing rounds the top instead of ending in a single facet.
        sheet({Collar},Silk,136,6,[&](float a,float t){
            return mix(collar(a,0),trunk(a,neckline(a)+4*t,-.8f),t);
        },true);
        // A low-angle shot can see behind the folded silk. The inner
        // lining runs inward beneath the unchanged neck on every side.
        auto facing=[&](float a,float t) {
            auto edge=trunk(a,neckline(a)+4,-.8f);
            auto root=p(21*sinf(a),neckline(a)+19,19*cosf(a));
            return mix(edge,root,t);
        };
        sheet({Collar},Silk,136,11,facing,true,-tau*.5f,tau*.5f,.69f);
        // Overlapped under-collar at the tip of the V. This short folded
        // flap closes the angle above the throat mesh in a full bow.
        auto overlap=[&](float u,float t) {
            float v=mix(271.5f+10.8f*u,305.5f,t);
            float x=23.0f*u;
            float a=asinf(x/chest(v).x);
            return trunk(a,v,-1.75f-3.8f*t+.52f*bell(t-.04f,.16f));
        };
        sheet({Collar},Silk,30,11,overlap,false,-1,1,.91f);
        trim({Collar},Silk,[&](float t){return overlap(t*2-1,0);},.82f,30,6,.92f);
        sheet({Collar},Indigo,136,9,[&](float a,float t){
            float v=neckline(a)+13+20*t;
            auto out=trunk(a,v,mix(5.f,1.f,t)+7.62f*ease(.38f,-.7f,cosf(a)));
            return mix(collar(a,1),out,ease(0,.19f,t));
        });
        for(float s:{-1.f,1.f}) {
            auto lapel=[&](float u,float t) {
                float v=mix(245,340,t)+u*2.8f;
                float x=s*(mix(48,-23,t)+u*(4.3f+11*t));
                float a=asinf(clampf(x/chest(v).x,-.989f,.989f));
                // The cut end starts under the continuous silk at the
                // shoulder and rolls over the folded edge farther down.
                float roll=ease(.048f,.224f,t);
                float gap=mix(-1.52f,3.8f+1.8f*(1-u*u)+(s>0?1.4f:0),roll);
                return trunk(a,v,gap);};
            sheet({Collar},Indigo,14,44,lapel,s<0,-1,1);
            trim({Collar},Indigo,[&](float t){return lapel(-1,t);},.8f,39,5,.65f);
        }
    }
    void torso(){
        Link bind{Trunk};
        float rowCuts[]={345,401,455,490,521,551};
        // Crescent relief keeps each horizontal course independent. The cuirass
        // is a series of partially overlapping physical shells, front and rear.
        for(int j=0;j<5;j++) {
            auto plate=[&](float a,float t){
                float v=mix(rowCuts[j]-2,rowCuts[j+1]+2,t)-5*rear(a);
                v+=j==0?(1-t)*std::max(0.f,(fabsf(sinf(a))-.70f)*74.f):0;
                float offset=1.2f+3*t+.85f*bell(t-.90f,.09f)+.63f*powf(fabsf(cosf(12*a)),6);
                return trunk(a,v,offset);};
            sheet(bind,Iron,132,15,plate);
            trim(bind,j==0?Gold:Edge,[&](float t){return plate(tau*(t-.5f),.016f);},j==0?3.1f:1.24f,110);
            trim(bind,Edge,[&](float t){return plate(tau*(t-.5f),.983f);},1.06f,114,6,.74f);
        }
        for(float dir:{0.f,tau*.5f}) for(float s:{-1.f,1.f}){
            auto post=[&](float t){return trunk(dir+s*mix(.68f,.77f,t),mix(341,550,t)-rear(dir)*5,6);};
            trim(bind,Edge,post,4.8f,52,7);
            trim(bind,Gold,[&](float t){auto q=post(t);q.z+=cosf(dir)*4;return q;},1.25f,48);
            for(float y:{366.f,396.f,425.f,459.f,493.f,528.f}){
                auto hook=post((y-341)/209);
                hook.z+=cosf(dir)*3.6f;
                rivet(bind,hook,{5.5f,5.4f,3.8f},Gold,9,dir);
                auto cord=[&](float t){return hook+V3{s*8*t,3.75f*sinf(tau*t),cosf(dir)*(5+2*cosf(tau*t))};};
                trim(bind,Strap,cord,2.6f,16);
            }
        }
        for(float y:{365.f,458.f,493.f,527.f}) {
            trim(bind,Strap,[&](float u){
                float a=tau*(u-.5f),v=y+2.5f*sinf(4*a)-4*rear(a);
                return trunk(a,v,7.2f);},2.65f,149,7);
            for(int k=0;k<24;++k){
                float a=k*tau/24,v=y+2.5f*sinf(4*a)-4*rear(a);
                auto center=trunk(a,v,9.5f);
                rivet(bind,center,{3.5f,5.8f,3.4f},Crimson,7,a);
            }
        }
        for(float s:{-1.f,1.f}){
            auto strap=[&](float u,float t){
                float a=t*3.141593f;
                float v=339-66*sinf(a)+u*3;
                float x=s*(70+13*sinf(a)+u*14);
                return p(x,v,cosf(a)*83);};
            sheet(bind,Hide,14,43,strap,s>0,-1,1);
            for(float u:{-1.f,1.f})trim(bind,Gold,[&](float t){return strap(u,t);},1.62f,36);
            for(float u:{-.29f,.29f}) trim(bind,Strap,[&](float t){
                auto q=strap(u,t);q.y+=3*sinf(t*3.14f);q.z+=4*cosf(t*3.14f);return q;
            },3.6f,42);
            for(float side:{-1.f,1.f}){
                V3 center=p(70*s,side>0?335:333,side>0?94:-90);
                float yaw=side>0?s*.24f:tau*.5f-s*.24f;
                rivet(bind,center+V3{0,0,-side*10},{20.4f,20.4f,13},Hide,24,yaw);
                rivet(bind,center,{22,22,5},Gold,28,yaw);
                center.z+=side*3;
                rivet(bind,center,{19.6f,19.6f,4},Lining,24,yaw);
                for(int i=0;i<10;++i){
                    float a=i*tau/10;
                    auto q=center+V3{11.8f*cosf(a),11.8f*sinf(a),side*5.4f-11.8f*cosf(a)*tanf(yaw)};
                    rivet(bind,q,{5.68f,2.38f,1.72f},Gold,8,yaw,a);
                }
                center.z+=side*6.75f;
                rivet(bind,center,{4.6f,4.6f,2.3f},Gold,11,yaw);
            }
        }
    }
    void waist(){
        Link bind{Waist};
        sheet(bind,Hide,105,11,[&](float a,float t){return trunk(a,mix(580,625,t),4.5f-2.2f*t);});
        auto belt=[&](float a,float t){
            float y=548+55*t+4*sinf(a*2+t*3);
            float cross=3*sinf(t*12.1f+sinf(a)*2)+1.6f*sinf(t*21+a*4);
            return trunk(a,y,6+cross+7*sinf(3.14f*t));};
        sheet(bind,Crimson,142,34,belt);
        for(int j=0;j<2;++j) {
            auto wrap=[&](float a,float t){
                float y=551+j*21+27*t+9*sinf(a*1.1f+j*2.6f);
                return trunk(a,y,11+3*t+6*sinf(3.1416f*t)+1.3f*cosf(t*12+a));};
            sheet(bind,Crimson,132,11,wrap);
            trim(bind,Strap,[&](float t){return wrap(tau*(t-.5f),.96f);},1.53f,108);
        }
        for(int i=0;i<3;++i) {
            float length[]={118,241,159};
            auto cloth=[&](float u,float t){
                float x=73+t*(i==0?-16.f:i==1?19.f:58.f)+u*(16+12*t);
                float y=583+length[i]*t+(i==0?6.f:-12.f)*u*t;
                float z=109+47*t+6*sinf(u*6.3f+t*1.4f)+2*sinf(u*9-t*2);
                auto a=asinf(clampf(x/(129+63*t),-.90f,.90f));
                return p(x,y,9+z*cshape(a,.72f)+(i==0?10.f:0));};
            sheet(bind,Crimson,28,44,cloth,false,-1,1);
            bound(bind,Strap,cloth,1.12f,true,37);
        }
        V3 q=p(74,585,125);
        rivet(bind,q,{25,19,15},Crimson,27,.27f,-.48f);
        for(int j=0;j<4;++j)trim(bind,Crimson,[&](float t){
            float a=mix(-1.45f,1.46f,t);
            return q+V3{float((j-2)*6)+7*sinf(a),18*sinf(a),14*cosf(a)};
        },4.41f,22,8,.95f+j*.025f);
    }
    static V3 apron(float a,float v,float distance) {
        float t=remap(600,842,v);
        float width=126+59*t,z=109+39*t;
        return p((width+distance)*sinf(a),v,(z+distance)*cshape(a,.88f));
    }
    void skirt(){
        for(int k=0;k<8;++k) {
            float center=k*tau/8;
            Link link{Skirt,sinf(center),center};
            int courses=k==0?4:5;
            float y0=k==0?621.f:610.f,y1=k==0?803.f:839.f;
            auto plate=[&](float u,float t,float gap=0){
                float angle=center+u*(.371f+.006f*t);
                float v=mix(y0,y1,t)+2.5f*u*u;
                float groove=.84f*cosf(u*12.563f);
                return apron(angle,v,gap+2.5f*t+groove);};
            for(int j=0;j<courses;++j) {
                auto part=[&](float u,float t){return plate(u,(j+1.03f*t)/courses,1.5f+2.34f*t);};
                sheet(link,Iron,32,11,part,false,-1,1);
                trim(link,Edge,[&](float u){return part(u*2-1,.98f);},1.18f,28);
                float f=.71f;
                trim(link,Strap,[&](float u){return plate(2*u-1,(j+f)/courses,6.1f);},2.38f,32);
                for(int b=-2;b<=2;b++){
                    float u=.44f*b;
                    auto pin=plate(u,(j+f)/courses,7.55f);
                    rivet(link,pin,{3.76f,5.36f,3.3f},Crimson,7,center);
                    if(abs(b)==2) {
                        auto g=plate(1.02f*u,(j+f-.17f)/courses,6.4f);
                        rivet(link,g,{3.45f,3.35f,2.45f},Gold,7,center);
                    }
                }
            }
            for(float side:{-1.f,1.f})trim(link,Gold,[&](float t){return plate(side,t,4.1f);},2.55f,42);
            trim(link,Gold,[&](float t){return plate(2*t-1,1,4.2f);},3.64f,32,8);
        }
    }
    void constructTorso(bool preview){
        robe(preview);torso();skirt();waist();
    }
};
} // namespace studio
