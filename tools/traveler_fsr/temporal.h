#pragma once
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <bcrypt.h>
#include <dxgi1_6.h>
#include <d3d12.h>
#include <wrl/client.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <stdexcept>
#include <string>
#include <vector>
#include <upscalers/include/ffx_upscale.h>

namespace traveler {
using Microsoft::WRL::ComPtr;
namespace fs=std::filesystem;

inline void require(bool ok,const char *why) {
    if (!ok) throw std::runtime_error(why);
}
inline void win(HRESULT hr,const char *why) {
    if (FAILED(hr)) {
        std::fprintf(stderr,"%s: HRESULT %08x\n",why,static_cast<unsigned>(hr));
        throw std::runtime_error(why);
    }
}
inline void amd(ffxReturnCode_t rc,const char *why) {
    if (rc) throw std::runtime_error(std::string(why)+" FFX code "+std::to_string(rc));
}
class FileLock {
    HANDLE file_;
public:
    explicit FileLock(const fs::path& path) {
        file_=CreateFileW(path.c_str(),GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
        require(file_!=INVALID_HANDLE_VALUE,"runtime not found");
    }
    ~FileLock(){CloseHandle(file_);}
    FileLock(const FileLock&)=delete;
    FileLock& operator=(const FileLock&)=delete;
    void verify() const {
        // Authenticode-verified AMD GPUOpen SDK 2.4.0, revision
        // 7539ae8b6568ad29ed78a753404351daf3b5cca7. Pin before LoadLibrary.
        constexpr uint8_t expected[]={
            0xaa,0xd4,0xfc,0xcc,0xcb,0x29,0x08,0x4a,0x65,0x5f,0x9a,0x4f,0x9f,0x61,0x3b,0xd2,
            0x2c,0x8c,0x03,0xfb,0x4a,0x0f,0x88,0x40,0x14,0x8c,0xc6,0x54,0x3b,0x4c,0xca,0xce};
        verify(57664272,expected);
    }
    void verify(long long sizeExpected,const uint8_t (&expected)[32]) const {
        LARGE_INTEGER size{};
        require(GetFileSizeEx(file_,&size)&&size.QuadPart==sizeExpected,"unexpected runtime size");
        std::vector<uint8_t> bytes(static_cast<size_t>(size.QuadPart));
        DWORD n=0;
        require(ReadFile(file_,bytes.data(),DWORD(bytes.size()),&n,nullptr)&&n==bytes.size(),"runtime read failed");
        std::array<uint8_t,32> digest{};
        require(BCryptHash(BCRYPT_SHA256_ALG_HANDLE,nullptr,0,bytes.data(),n,digest.data(),32)==0
                && std::equal(digest.begin(),digest.end(),expected),"runtime version mismatch");
    }
};

struct Module {
    HMODULE lib=nullptr;
    Module()=default;
    ~Module(){if(lib)FreeLibrary(lib);}
    Module(const Module&)=delete;
    Module& operator=(const Module&)=delete;
    template<class F> F get(const char* symbol) const {
        auto addr=GetProcAddress(lib,symbol);
        require(addr!=nullptr,symbol);
        F fn{};
        static_assert(sizeof(fn)==sizeof(addr));
        std::memcpy(&fn,&addr,sizeof(fn));
        return fn;
    }
};

struct Provider {uint64_t id; std::string name;};
class Runtime {
    Module module_;
public:
    PfnFfxCreateContext create;
    PfnFfxDestroyContext destroy;
    PfnFfxQuery query;
    PfnFfxDispatch dispatch;
    explicit Runtime(const fs::path &file) {
        auto path=fs::absolute(file);
        FileLock lock(path);
        lock.verify();
        module_.lib=LoadLibraryExW(path.c_str(),nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
        require(module_.lib,"runtime could not be loaded");
        create=module_.get<PfnFfxCreateContext>("ffxCreateContext");
        destroy=module_.get<PfnFfxDestroyContext>("ffxDestroyContext");
        query=module_.get<PfnFfxQuery>("ffxQuery");
        dispatch=module_.get<PfnFfxDispatch>("ffxDispatch");
    }
    std::vector<Provider> providers(ID3D12Device *device) const {
        require(device,"no D3D12 device");
        ffxCreateContextDescUpscaleVersion api={{FFX_API_CREATE_CONTEXT_DESC_TYPE_UPSCALE_VERSION,nullptr},FFX_UPSCALER_VERSION};
        uint64_t count=0;
        ffxQueryDescGetVersions q={{FFX_API_QUERY_DESC_TYPE_GET_VERSIONS,&api.header},
            FFX_API_CREATE_CONTEXT_DESC_TYPE_UPSCALE,device,&count,nullptr,nullptr};
        amd(query(nullptr,&q.header),"provider count");
        if(!count)return {};
        require(count<=128,"invalid provider count");
        std::vector<uint64_t> ids(count);
        std::vector<const char*> names(count);
        q.versionIds=ids.data(); q.versionNames=names.data();
        amd(query(nullptr,&q.header),"provider list");
        require(count<=ids.size(),"provider list changed");
        std::vector<Provider> out;
        for(size_t i=0;i<count;i++)if(ids[i] && names[i] && *names[i]) out.push_back({ids[i], names[i]});
        return out;
    }
};

// Same ABI as Kits/FidelityFX/api/include/dx12/ffx_api_dx12.h. The local
// SDK subset only includes the portable headers.
struct Backend {ffxCreateContextDescHeader header; ID3D12Device *device;};
struct Dimensions {UINT width,height,outWidth,outHeight;};
inline bool validDimensions(Dimensions d){
    return d.width>=64 && d.height>=64 && d.outWidth>=d.width && d.outHeight>=d.height &&
           d.outWidth<=7680 && d.outHeight<=4320 && d.outWidth<=3*d.width && d.outHeight<=3*d.height;
}
class Context {
    const Runtime& rt_;
    ffxContext ctx_=nullptr;
public:
    Dimensions size{};
    Provider selected{};
    int32_t phases=0;
    explicit Context(const Runtime &runtime):rt_(runtime) {}
    Context(const Context&)=delete;
    Context& operator=(const Context&)=delete;
    ~Context(){if(ctx_)rt_.destroy(&ctx_,nullptr);}
    void open(ID3D12Device *device, Dimensions dims, const std::string& request, bool hdr=false){
        require(!ctx_ && validDimensions(dims),"invalid context or dimensions");
        owner_=device;
        size=dims;
        auto options=rt_.providers(device);
        require(!options.empty(),"no temporal provider");
        ffxOverrideVersion pin={{FFX_API_DESC_TYPE_OVERRIDE_VERSION,nullptr},0};
        if(request!="Auto"){
            for(const auto& p:options)if(p.name==request)pin.versionId=p.id;
            require(pin.versionId!=0,"selected temporal provider unavailable");
        }
        Backend backend={{FFX_API_MAKE_BACKEND_SUB_ID(FFX_API_BACKEND_ID_DX12,0x02),pin.versionId?&pin.header:nullptr},device};
        ffxCreateContextDescUpscaleVersion api={{FFX_API_CREATE_CONTEXT_DESC_TYPE_UPSCALE_VERSION,&backend.header},FFX_UPSCALER_VERSION};
        ffxCreateContextDescUpscale setup{};
        setup.header={FFX_API_CREATE_CONTEXT_DESC_TYPE_UPSCALE,&api.header};
        setup.maxRenderSize={size.width,size.height};
        setup.maxUpscaleSize={size.outWidth,size.outHeight};
        setup.flags=FFX_UPSCALE_ENABLE_AUTO_EXPOSURE;
        if(hdr) setup.flags|=FFX_UPSCALE_ENABLE_HIGH_DYNAMIC_RANGE;
        amd(rt_.create(&ctx_,&setup.header,nullptr),"upscaler creation");
        ffxQueryGetProviderVersion provider={{FFX_API_QUERY_DESC_TYPE_GET_PROVIDER_VERSION,nullptr},0,nullptr};
        amd(rt_.query(&ctx_,&provider.header),"active provider");
        require(provider.versionId && provider.versionName && (!pin.versionId || pin.versionId==provider.versionId),"unexpected provider");
        selected={provider.versionId,provider.versionName};
        ffxQueryDescUpscaleGetJitterPhaseCount count={{FFX_API_QUERY_DESC_TYPE_UPSCALE_GETJITTERPHASECOUNT,nullptr},
            size.width,size.outWidth,&phases};
        amd(rt_.query(&ctx_,&count.header),"phase count");
        require(phases>0 && phases<=1024,"invalid phase count");
    }
    FfxApiFloatCoords2D jitter(unsigned frame){
        FfxApiFloatCoords2D result{};
        require(ctx_ && phases>0,"uninitialized context");
        ffxQueryDescUpscaleGetJitterOffset q={{FFX_API_QUERY_DESC_TYPE_UPSCALE_GETJITTEROFFSET,nullptr},
            int32_t(frame%phases),phases,&result.x,&result.y};
        amd(rt_.query(&ctx_,&q.header),"jitter query");
        return result;
    }
    struct Targets {
        ID3D12Resource *linearColor;
        ID3D12Resource *depth;
        ID3D12Resource *motion;
        ID3D12Resource *reactive;
        ID3D12Resource *composition;
        ID3D12Resource *output;
    };
    struct Frame {
        uint64_t serial;
        uint64_t viewID;
        float nearPlane,farPlane,fovY;
        float deltaMs;
        float preExposure;
        float metersPerUnit;
        FfxApiFloatCoords2D offset;
        bool cut;
    };
private:
    ID3D12Device *owner_=nullptr;
    bool hasHistory_=false;
    bool inFlight_=false;
    bool failed_=false;
    Frame pending_{}, prior_{};

    FfxApiResource resource(ID3D12Resource *tex, DXGI_FORMAT expected, uint32_t format, bool output=false) const{
        require(tex!=nullptr, "missing texture");
        ComPtr<ID3D12Device> owner;
        win(tex->GetDevice(IID_PPV_ARGS(&owner)),"texture owner");
        require(owner.Get()==owner_,"foreign texture device");
        auto d=tex->GetDesc();
        require(d.Dimension==D3D12_RESOURCE_DIMENSION_TEXTURE2D && d.DepthOrArraySize==1 &&
                d.SampleDesc.Count==1 && d.MipLevels==1 && d.Format==expected &&
                d.Width==(output?size.outWidth:size.width) && d.Height==(output?size.outHeight:size.height),
                "incompatible temporal surface");
        require(output ? bool(d.Flags & D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS)
                       : !(d.Flags & D3D12_RESOURCE_FLAG_DENY_SHADER_RESOURCE),"incompatible resource usage");
        FfxApiResource r{};
        r.resource=tex;
        auto& desc=r.description;
        desc.type=FFX_API_RESOURCE_TYPE_TEXTURE2D;
        desc.format=format;
        desc.width=UINT(d.Width); desc.height=d.Height; desc.depth=1; desc.mipCount=1;
        desc.usage=output?FFX_API_RESOURCE_USAGE_UAV:FFX_API_RESOURCE_USAGE_READ_ONLY;
        r.state=output?FFX_API_RESOURCE_STATE_UNORDERED_ACCESS:FFX_API_RESOURCE_STATE_COMPUTE_READ;
        return r;
    }
public:
    // The caller supplies a private list with SRV inputs and a UAV output. Submit
    // only after success. On any error discard the list and keep the GL FSR1 path.
    bool needsReset(const Frame& f) const {
        return !hasHistory_ || f.cut || f.viewID!=prior_.viewID || f.serial!=prior_.serial+1 ||
            f.deltaMs>200 || prior_.nearPlane!=f.nearPlane || prior_.farPlane!=f.farPlane ||
            std::abs(f.fovY-prior_.fovY)>0.1f;
    }
    bool record(ID3D12GraphicsCommandList *list, const Targets& t, const Frame& f){
        require(ctx_ && !inFlight_ && !failed_ && list,"inactive or busy context");
        require(list->GetType()==D3D12_COMMAND_LIST_TYPE_DIRECT,"dedicated direct list required");
        ComPtr<ID3D12Device> device;
        win(list->GetDevice(IID_PPV_ARGS(&device)),"command list owner");
        require(device.Get()==owner_,"foreign device");
        require(f.nearPlane>0 && f.farPlane>f.nearPlane && f.farPlane<1e7 &&
                f.fovY>0 && f.fovY<3.14f && f.deltaMs>0 && f.deltaMs<=1000 &&
                f.preExposure>0 && std::isfinite(f.preExposure) && f.metersPerUnit>0 && std::isfinite(f.metersPerUnit) &&
                std::abs(f.offset.x)<=0.5f && std::abs(f.offset.y)<=0.5f &&
                (f.offset.x!=0.f || f.offset.y!=0.f),"invalid frame metadata");
        require(t.output!=t.linearColor,"output aliases input");
        ffxDispatchDescUpscale d{};
        d.header.type=FFX_API_DISPATCH_DESC_TYPE_UPSCALE;
        d.commandList=list;
        d.color=resource(t.linearColor,DXGI_FORMAT_R16G16B16A16_FLOAT,FFX_API_SURFACE_FORMAT_R16G16B16A16_FLOAT);
        d.depth=resource(t.depth,DXGI_FORMAT_R32_FLOAT,FFX_API_SURFACE_FORMAT_R32_FLOAT);
        d.motionVectors=resource(t.motion,DXGI_FORMAT_R16G16_FLOAT,FFX_API_SURFACE_FORMAT_R16G16_FLOAT);
        d.reactive=resource(t.reactive,DXGI_FORMAT_R8_UNORM,FFX_API_SURFACE_FORMAT_R8_UNORM);
        d.transparencyAndComposition=resource(t.composition,DXGI_FORMAT_R8_UNORM,FFX_API_SURFACE_FORMAT_R8_UNORM);
        d.output=resource(t.output,DXGI_FORMAT_R16G16B16A16_FLOAT,FFX_API_SURFACE_FORMAT_R16G16B16A16_FLOAT,true);
        d.jitterOffset=f.offset;
        d.motionVectorScale={1.f,1.f};
        d.renderSize={size.width,size.height};
        d.upscaleSize={size.outWidth,size.outHeight};
        d.cameraNear=f.nearPlane; d.cameraFar=f.farPlane;
        d.cameraFovAngleVertical=f.fovY;
        d.frameTimeDelta=f.deltaMs; d.preExposure=f.preExposure;
        d.viewSpaceToMetersFactor=f.metersPerUnit;
        d.reset=needsReset(f);
        failed_=true;
        amd(rt_.dispatch(&ctx_,&d.header),"record temporal pass");
        pending_=f;
        inFlight_=true;
        failed_=false;
        return d.reset;
    }
    // Caller validates the resolved image before presenting it and signals
    // completion after the GPU fence. Failure invalidates the entire session.
    void complete(bool valid){
        require(inFlight_,"no dispatch to complete");
        prior_=pending_;
        inFlight_=false;
        hasHistory_=valid;
        failed_=!valid;
    }
};
}
