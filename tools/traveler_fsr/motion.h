#pragma once
// Unjittered pose history. DirectXMath row vectors consume raw column-major
// GL camera arrays. Skeletal palettes match mod_transform.skfx (three vec4s).
#include <DirectXMath.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <stdexcept>
#include <unordered_map>
#include <vector>

namespace traveler::motion {
using namespace DirectX;
struct Camera {
    uint64_t view, serial;
    unsigned width,height;
    XMFLOAT4X4 worldToClip;
    XMFLOAT2 jitterPixels;
    bool cut;
};
struct Pose {
    uint64_t instance,generation; // stable object + mesh, change generation for LOD or ID reuse
    XMFLOAT4X4 objectToWorld;
    std::vector<XMFLOAT3X4> bones;
    bool discontinuity=false;
};
struct Vertex {
    XMFLOAT3 position;
    unsigned influences;
    std::array<unsigned,6> index;
    std::array<float,6> weight;
};
struct ClipPair { XMFLOAT4 now,previous; bool tracked; };
struct Guide { XMFLOAT2 pixels; float reactive,composition; bool valid; };

// Render-time script matrices are already Y-up. Flip only on the clip to
// image UV conversion. Confirmed against actual M101 skinned triangle depth.
inline XMFLOAT4X4 canonicalView(const XMFLOAT4X4& view,const XMFLOAT4X4& projection) {
    XMFLOAT4X4 result;
    XMStoreFloat4x4(&result,XMLoadFloat4x4(&view)*XMLoadFloat4x4(&projection));
    return result;
}
inline XMFLOAT4X4 jittered(const XMFLOAT4X4& input,XMFLOAT2 offset,unsigned w,unsigned h){
    if(!w || !h)throw std::invalid_argument("zero view");
    XMFLOAT4X4 output;
    XMStoreFloat4x4(&output,XMLoadFloat4x4(&input)*XMMatrixTranslation(2*offset.x/w,-2*offset.y/h,0));
    return output;
}
inline XMFLOAT4 clip(const Vertex& v,const Pose& pose,const Camera& cam){
    if(v.influences>v.index.size()) throw std::invalid_argument("invalid influence count");
    XMVECTOR a=XMVectorSetW(XMLoadFloat3(&v.position),1.f);
    XMVECTOR skinned=v.influences?XMVectorZero():a;
    float sum=0;
    for(unsigned i=0;i<v.influences;++i){
        if(!v.weight[i])continue;
        if(v.index[i]>=pose.bones.size() || v.weight[i]<0 || !std::isfinite(v.weight[i]))
            throw std::invalid_argument("invalid skin weights");
        auto bone=XMLoadFloat3x4(&pose.bones[v.index[i]]);
        skinned=XMVectorMultiplyAdd(XMVectorReplicate(v.weight[i]),XMVector4Transform(a,bone),skinned);
        sum+=v.weight[i];
    }
    if(v.influences && std::abs(sum-1.f)>.03f)throw std::invalid_argument("unnormalized skin");
    auto m=XMLoadFloat4x4(&pose.objectToWorld)*XMLoadFloat4x4(&cam.worldToClip);
    XMFLOAT4 result;
    XMStoreFloat4(&result,XMVector4Transform(XMVectorSetW(skinned,1.f),m));
    return result;
}

// Interpolate both unjittered clips with current-frame perspective weights.
// Sample previous depth at the old UV with prior jitter added only to the lookup.
inline Guide sample(const ClipPair& p,unsigned w,unsigned h,float previousDepth,
                    float tolerance,float reactive=0.f,float composition=0.f){
    const Guide reject{{0.f,0.f},.85f,1.f,false};
    if(!p.tracked || p.now.w<=1.e-5f || p.previous.w<=1.e-5f || !w || !h)return reject;
    const auto ndc=[](XMFLOAT4 c){return XMFLOAT3{c.x/c.w,c.y/c.w,c.z/c.w};};
    XMFLOAT3 a=ndc(p.now), b=ndc(p.previous);
    if(!std::isfinite(a.x+a.y+a.z+b.x+b.y+b.z+previousDepth+tolerance+reactive+composition)
       || std::abs(b.x)>1.f || std::abs(b.y)>1.f || std::abs(b.z)>1.f
       || previousDepth<0 || previousDepth>1 || std::abs(.5f*b.z+.5f-previousDepth)>tolerance)return reject;
    return {{(b.x-a.x)*.5f*w,(a.y-b.y)*.5f*h},std::clamp(reactive,0.f,.85f),std::clamp(composition,0.f,1.f),true};
}

// With Traveler's 0.1 near plane, a float inverse followed by multiplication
// can lose more than 0.05 px to cancellation even for pure camera pans. Solve
// current * X = previous in double precision once per view, then downcast X.
inline bool reprojection(const XMFLOAT4X4& current,const XMFLOAT4X4& previous,XMFLOAT4X4& out) {
    double aug[4][8]{};
    for(int i=0;i<4;i++)for(int j=0;j<4;j++) {
        aug[i][j]=current.m[i][j];
        aug[i][j+4]=previous.m[i][j];
    }
    for(int k=0;k<4;k++) {
        int pivot=k;
        for(int i=k+1;i<4;i++)if(std::abs(aug[i][k])>std::abs(aug[pivot][k]))pivot=i;
        if(!(std::abs(aug[pivot][k])>1.e-12))return false;
        if(pivot!=k)std::swap(aug[k],aug[pivot]);
        double scale=aug[k][k];
        for(double& v:aug[k])v/=scale;
        for(int i=0;i<4;i++)if(i!=k){
            double factor=aug[i][k];
            for(int j=0;j<8;j++)aug[i][j]-=factor*aug[k][j];
        }
    }
    for(int i=0;i<4;i++)for(int j=0;j<4;j++){
        out.m[i][j]=float(aug[i][j+4]);
        if(!std::isfinite(out.m[i][j]))return false;
    }
    return true;
}

class History {
    Camera current_{}, prior_{};
    XMFLOAT4X4 reprojection_{};
    bool valid_=false, active_=false, reset_=true;
    std::unordered_map<uint64_t,Pose> previous_, pending_;
public:
    bool begin(const Camera& camera){
        if(active_ || !camera.width || !camera.height)throw std::invalid_argument("bad frame");
        current_=camera;
        reset_=!valid_ || camera.cut || camera.serial!=prior_.serial+1 ||
               camera.view!=prior_.view || camera.width!=prior_.width || camera.height!=prior_.height;
        if(!reset_)reset_=!reprojection(current_.worldToClip,prior_.worldToClip,reprojection_);
        pending_.clear();
        active_=true;
        return reset_;
    }
    void submit(Pose pose) {
        if(!active_ || !pending_.emplace(pose.instance,std::move(pose)).second)
            throw std::logic_error("submit each visible object exactly once");
    }
    ClipPair vertex(uint64_t key,const Vertex& v)const{
        if(!active_)throw std::logic_error("no frame");
        const auto& curr=pending_.at(key);
        auto old=previous_.find(key);
        auto now=clip(v,curr,current_);
        if(reset_ || curr.discontinuity || old==previous_.end() ||
           curr.generation!=old->second.generation || curr.bones.size()!=old->second.bones.size())
            return {now,now,false};
        return {now,clip(v,old->second,prior_),true};
    }
    ClipPair background(float x,float y,float depth)const {
        if(!active_)throw std::logic_error("no frame");
        XMFLOAT4 now{2.f*(x+.5f-current_.jitterPixels.x)/current_.width-1.f,
                    1.f-2.f*(y+.5f-current_.jitterPixels.y)/current_.height,depth*2.f-1.f,1.f};
        if(reset_ || depth<0 || depth>=1.f)return {now,now,false};
        XMFLOAT4 last;
        XMStoreFloat4(&last,XMVector4Transform(XMLoadFloat4(&now),XMLoadFloat4x4(&reprojection_)));
        return {now,last,true};
    }
    void complete(bool accepted){
        if(!active_)throw std::logic_error("no pending frame");
        active_=false;valid_=accepted;
        if(accepted){previous_.swap(pending_);prior_=current_;}
        else previous_.clear();
        pending_.clear();
    }
};
}
