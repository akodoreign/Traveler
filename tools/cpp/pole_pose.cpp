// Retarget the native humanoid right-handed pole carry. Units are authoring units (not cm).
// All calculations use the game's row-vector convention, +X forward, +Y up, -Z carrying side.
#include "motion.h"
#include <cstdio>
#include <stdexcept>
static bool carry(int i) {
    // Stock idle/travel, casting and item holds, victory and conversation, directional and crouch holds.
    // Buttons with two-handed actions, guard, impact, stows, death and both critical moves are excluded.
    return (i>=0&&i<176)||(i>=384&&i<560)||(i>=664&&i<808)||(i>=848&&i<1576);
}
static bool bow(int i) {return (i>=760&&i<808)||(i>=1152&&i<1176)||(i>=1208&&i<1232);}
static bool planted(int i) {return i<64 || (i>=896&&i<928)||(i>=992&&i<1024);}
static D3 plane(D3 v,D3 normal) {return v-normal*dot(v,normal);}
static double twist(D3 from,D3 to,D3 axis) {
    D3 a=unit(plane(from,axis)),b=unit(plane(to,axis));
    return atan2(dot(cross(a,b),axis),dot(a,b));
}
static double qdot(Q a,Q b){return a.x*b.x+a.y*b.y+a.z*b.z+a.w*b.w;}
static Q continuous(Q previous,Q next) {
    if(qdot(previous,next)<0.)return {-next.w,-next.x,-next.y,-next.z};
    return next;
}
int main(int argc,char** argv){
    if(argc!=3)throw std::runtime_error("pole_pose stock.mot corrected.mot");
    Motion untouched=read(argv[1],false),working=read(argv[1]),result=untouched;
    Rig r(working);
    int u=r.at.at("upperN"),f=r.at.at("foreN"),h=r.at.at("handN"),p=r.at.at("weapon");
    const int frames=(int)working.part[p].k.size();
    if(frames!=1689||r.up[p]!=-1||r.up[h]!=f||r.up[f]!=u)throw std::runtime_error("unexpected bank");
    const X palm=r.world(h,0),rod=r.world(p,0);
    const D3 rail=rod.r.r[1];
    const D3 radius=plane(palm.p-rod.p,rail);
    int count=0;
    for(int i=0;i<frames;i++) {
        if(!carry(i))continue;
        const X shoulder=r.world(u,i),old=r.world(p,i);
        if(old.r.r[1].y<.985||old.size<.98)throw std::runtime_error("expected raised pole");
        // Keep the shoulder swing from the source, absorbing most forward excursion in the upper arm.
        // No per-key bend-pole branch: the elbow stays below and out, with the forearm ahead and rising.
        const double x=shoulder.p.x;
        const double stride=std::clamp(x/6.,-1.,1.);
        D3 humerus=unit(D3{-.045-.032*x,-1.,-.525});
        D3 fore=unit(D3{.855,.465+.018*stride,-.246});
        D3 shaft=unit(D3{-.083-.009*stride,1.,-.017});
        if(planted(i)){
            // Hold the shaft steady as the chest breathes. Solve the two-bone chain
            // toward a fixed seat and keep the elbow on the existing low/outside arc.
            const D3 target{12.10,84.54,-22.84};
            const D3 delta=target-shoulder.p,axis=unit(delta);
            const double l=len(r.local(f,i).p),m=len(r.local(h,i).p);
            const double mid=(dot(delta,delta)+l*l-m*m)/(2.*len(delta));
            const D3 reach=axis*mid+unit(plane(humerus,axis))*sqrt(std::max(0.,l*l-mid*mid));
            humerus=unit(reach);fore=unit(delta-reach);
            shaft=unit(D3{-.083,1.,-.017});
        }
        const M3 align=fromTo(rail,shaft);
        const M3 grasp=align*about(shaft,twist(palm.r.r[1]*align,fore,shaft));
        const M3 wrist=palm.r*grasp;
        // Define upper arm roll by the elbow hinge, and lower arm roll by the neutral palm.
        // Both bones are mirrored in the source bind pose.
        D3 hinge=unit(cross(fore,humerus));
        M3 upper{{hinge,humerus,unit(cross(humerus,hinge))}};
        M3 lower=wrist*fromTo(wrist.r[1],fore);
        setWorld(r,u,i,upper);setWorld(r,f,i,lower);setWorld(r,h,i,wrist);
        // Translate the staff together with the fist. Preserve the radial offset, thumb on top.
        const D3 seat=r.world(h,i).p-radius*grasp;
        // Keep the original vertical butt trajectory for the near-vertical shaft. The longest
        // compatible butt is 56.40 units below its origin. Leave a small floor margin in low strides.
        const double y=planted(i)?56.43:std::max(56.43,old.p.y-56.30*(old.r.r[1].y-shaft.y));
        const double slide=(seat.y-y)/shaft.y;
        working.part[p].k[i].p=seat-shaft*slide;
        setWorld(r,p,i,rod.r*align);
        for(int b:{u,f,h,p}){
            auto& dest=result.part[b].k[i];
            dest.q=working.part[b].k[i].q;
            if(i>0)dest.q=continuous(result.part[b].k[i-1].q,dest.q);
            if(b==p)dest.p=working.part[p].k[i].p;
        }
        // The shared obeisance clips inherit the empty-handed bow's open finger pose.
        // Keep only the carrying fingers around the pole, using the original idle curl.
        if(bow(i)){
            for(int b=0;b<(int)r.up.size();b++){
                int j=r.up[b];while(j>=0&&j!=h)j=r.up[j];
                if(j==h)result.part[b].k[i].q=untouched.part[b].k[0].q;
            }
        }
        count++;
    }
    write(result,argv[2]);
    printf("%d pole-carry keys of %d, 3 arm rotations + pole transform and the right grip during bows.\n",count,frames);
}
