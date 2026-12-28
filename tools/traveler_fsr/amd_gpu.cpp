// Traveler temporal upscaler for the hardware Direct3D 12 adapter.
// The calling worker owns its WGL context, inputs, destination and lifetime.
#include "temporal.h"
#include "motion.h"
#include "conversion.h"
#include <memory>
#include <d3dcompiler.h>
#include <gl/GL.h>
namespace {
using namespace traveler;
using namespace DirectX;

using Resource=ComPtr<ID3D12Resource>;
constexpr auto Common=D3D12_RESOURCE_STATE_COMMON;
constexpr auto UAV=D3D12_RESOURCE_STATE_UNORDERED_ACCESS;
constexpr auto SRV=D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE;
struct Surface {
    Resource image;
    void create(ID3D12Device* device,UINT w,UINT h,DXGI_FORMAT fmt,bool writable,bool shared,D3D12_RESOURCE_STATES initial){
        D3D12_RESOURCE_DESC d{};
        d.Width=w; d.Height=h; d.DepthOrArraySize=1; d.MipLevels=1;
        d.Format=fmt; d.SampleDesc.Count=1;d.Dimension=D3D12_RESOURCE_DIMENSION_TEXTURE2D;
        if(writable)d.Flags=D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS;
        D3D12_HEAP_PROPERTIES heap{};heap.Type=D3D12_HEAP_TYPE_DEFAULT;
        win(device->CreateCommittedResource(&heap,shared?D3D12_HEAP_FLAG_SHARED:D3D12_HEAP_FLAG_NONE,
            &d,initial,nullptr,IID_PPV_ARGS(&image)),"GPU texture allocation");
    }
    void barrier(ID3D12GraphicsCommandList *list,D3D12_RESOURCE_STATES src,D3D12_RESOURCE_STATES dst){
        D3D12_RESOURCE_BARRIER b{};
        b.Type=D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;
        b.Transition={image.Get(),D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES,src,dst};
        list->ResourceBarrier(1,&b);
    }
};
struct Event {
    HANDLE handle=CreateEventW(nullptr,FALSE,FALSE,nullptr);
    ~Event(){if(handle)CloseHandle(handle);}
};
bool formats(ID3D12Device* device){
        D3D12_FEATURE_DATA_SHADER_MODEL sm={D3D_SHADER_MODEL_6_2};
        if(FAILED(device->CheckFeatureSupport(D3D12_FEATURE_SHADER_MODEL,&sm,sizeof(sm))) ||
           sm.HighestShaderModel<D3D_SHADER_MODEL_6_2)return false;
        for(auto fmt:{DXGI_FORMAT_R16G16B16A16_FLOAT,DXGI_FORMAT_R32_FLOAT,
                       DXGI_FORMAT_R16G16_FLOAT,DXGI_FORMAT_R8_UNORM}){
            D3D12_FEATURE_DATA_FORMAT_SUPPORT q{};
            q.Format=fmt;
            if(FAILED(device->CheckFeatureSupport(D3D12_FEATURE_FORMAT_SUPPORT,&q,sizeof(q))))return false;
            auto read=D3D12_FORMAT_SUPPORT1_TEXTURE2D|D3D12_FORMAT_SUPPORT1_SHADER_LOAD|D3D12_FORMAT_SUPPORT1_SHADER_SAMPLE;
            if((q.Support1&read)!=read)return false;
            if(fmt==DXGI_FORMAT_R16G16B16A16_FLOAT && (!(q.Support1&D3D12_FORMAT_SUPPORT1_TYPED_UNORDERED_ACCESS_VIEW) ||
               !(q.Support2&D3D12_FORMAT_SUPPORT2_UAV_TYPED_STORE)))return false;
        }
    return true;
}
#include "gl_share.h"
struct Params {
    XMFLOAT4X4 matrix;
    float zn,zf,cut,pad;
    UINT w,h,ow,oh;
    FfxApiFloatCoords2D offset,previousOffset;
};
static_assert(sizeof(Params)==112);
struct Session {
    ComPtr<ID3D12Device> device;
    std::unique_ptr<Runtime> runtime;
    std::unique_ptr<Context> ctx;
    ComPtr<ID3D12CommandQueue> queue;
    ComPtr<ID3D12CommandAllocator> allocator;
    ComPtr<ID3D12GraphicsCommandList> list;
    ComPtr<ID3D12Fence> fence;
    Event event;
    Surface src[5],dst,shared[3],history[2];
    ComPtr<ID3D12DescriptorHeap> descriptors;
    ComPtr<ID3D12RootSignature> root;
    ComPtr<ID3D12PipelineState> unpack,pack;
    ComPtr<ID3D12Fence> ready;
    UINT stride=0;
    SharedGL gl;
    Context::Targets tx{};
    Dimensions dim{};
    uint64_t serial=0;
    bool outstanding=false;
    FfxApiFloatCoords2D offset{},previousOffset{};
    bool prepared=false;
    XMFLOAT4X4 previous{};
    int open(const wchar_t* path,LUID glLuid,Dimensions d,int mode) {
        require(path && fs::path(path).is_absolute() && validDimensions(d) &&
                d.outWidth<=3840 && d.outHeight<=2160 && (mode==0 || mode==2 || mode==3),"bad session parameters");
        require(event.handle!=nullptr,"event failed");
        dim=d;
        gl.start(glLuid);
        ComPtr<IDXGIFactory4> factory;
        ComPtr<IDXGIAdapter1> adapter;
        win(CreateDXGIFactory1(IID_PPV_ARGS(&factory)),"DXGI");
        require(glLuid.LowPart || glLuid.HighPart,"no GL LUID");
        win(factory->EnumAdapterByLuid(glLuid,IID_PPV_ARGS(&adapter)),"GL adapter");
        DXGI_ADAPTER_DESC1 info{};
        win(adapter->GetDesc1(&info),"adapter");
        require(!(info.Flags&DXGI_ADAPTER_FLAG_REMOTE),"remote adapter");
        require(!(info.Flags&DXGI_ADAPTER_FLAG_SOFTWARE) &&
            glLuid.LowPart==info.AdapterLuid.LowPart && glLuid.HighPart==info.AdapterLuid.HighPart,"different adapter");
        win(D3D12CreateDevice(adapter.Get(),D3D_FEATURE_LEVEL_12_0,IID_PPV_ARGS(&device)),"D3D12 device");
        LUID id=device->GetAdapterLuid();
        require(id.LowPart==info.AdapterLuid.LowPart && id.HighPart==info.AdapterLuid.HighPart &&
                device->GetNodeCount()==1 && formats(device.Get()),"device or format mismatch");
        const char* request=mode==2?"2.3.4":"3.1.6";
        runtime=std::make_unique<Runtime>(path);
        ctx=std::make_unique<Context>(*runtime);
        ctx->open(device.Get(),dim,request);
        require(ctx->selected.name=="2.3.4" || ctx->selected.name=="3.1.6","unvalidated provider");
        D3D12_COMMAND_QUEUE_DESC q{};
        q.Type=D3D12_COMMAND_LIST_TYPE_DIRECT;
        win(device->CreateCommandQueue(&q,IID_PPV_ARGS(&queue)),"private queue");
        win(device->CreateCommandAllocator(q.Type,IID_PPV_ARGS(&allocator)),"private allocator");
        win(device->CreateCommandList(0,q.Type,allocator.Get(),nullptr,IID_PPV_ARGS(&list)),"private list");
        constexpr bool external=true;
        win(device->CreateFence(0,external?D3D12_FENCE_FLAG_SHARED:D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&fence)),"completion fence");
        win(device->CreateFence(0,external?D3D12_FENCE_FLAG_SHARED:D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&ready)),"ready fence");
        const DXGI_FORMAT input[]={DXGI_FORMAT_R16G16B16A16_FLOAT,DXGI_FORMAT_R32_FLOAT,
            DXGI_FORMAT_R16G16_FLOAT,DXGI_FORMAT_R8_UNORM,DXGI_FORMAT_R8_UNORM};
        for(int i=0;i<5;i++){
            checkFormat(input[i],true);
            src[i].create(device.Get(),d.width,d.height,input[i],true,false,UAV);
        }
        dst.create(device.Get(),d.outWidth,d.outHeight,input[0],true,false,UAV);
        tx={src[0].image.Get(),src[1].image.Get(),src[2].image.Get(),src[3].image.Get(),src[4].image.Get(),dst.image.Get()};
        checkFormat(DXGI_FORMAT_R8G8B8A8_UNORM,true);
        checkFormat(DXGI_FORMAT_R16_UINT,false);
        for(int i=0;i<2;i++){
            auto fmt=i?DXGI_FORMAT_R16_UINT:DXGI_FORMAT_R8G8B8A8_UNORM;
            shared[i].create(device.Get(),d.width,d.height,fmt,false,external,Common);
            history[i].create(device.Get(),d.width,d.height,fmt,false,false,SRV);
        }
        shared[2].create(device.Get(),d.outWidth,d.outHeight,DXGI_FORMAT_R8G8B8A8_UNORM,true,external,Common);
        createKernels();
        gl.connect(device.Get(),shared,ready.Get(),fence.Get());
        return ctx->selected.name=="3.1.6"?3:2;
    }
    void checkFormat(DXGI_FORMAT fmt,bool write){
        D3D12_FEATURE_DATA_FORMAT_SUPPORT q{};q.Format=fmt;
        win(device->CheckFeatureSupport(D3D12_FEATURE_FORMAT_SUPPORT,&q,sizeof q),"check format");
        require((q.Support1&D3D12_FORMAT_SUPPORT1_TEXTURE2D) && (q.Support1&D3D12_FORMAT_SUPPORT1_SHADER_LOAD)
            && (!write || ((q.Support1&D3D12_FORMAT_SUPPORT1_TYPED_UNORDERED_ACCESS_VIEW) &&
            (q.Support2&D3D12_FORMAT_SUPPORT2_UAV_TYPED_STORE))),"GPU format not supported");
    }
    void createKernels(){
        D3D12_DESCRIPTOR_RANGE ranges[4]{};
        D3D12_ROOT_PARAMETER params[5]{};
        params[0].ParameterType=D3D12_ROOT_PARAMETER_TYPE_32BIT_CONSTANTS;
        params[0].Constants={0,0,UINT(sizeof(Params)/4)};
        // Separate pre- and post-pass descriptor ranges. All are rebound after AMD.
        for(int i=0;i<4;i++){
            ranges[i].RangeType=(i%2)?D3D12_DESCRIPTOR_RANGE_TYPE_UAV:D3D12_DESCRIPTOR_RANGE_TYPE_SRV;
            ranges[i].NumDescriptors=i==0?4:i==1?5:1;
            ranges[i].BaseShaderRegister=i>=2?(i==2?4:5):0;
            params[1+i].ParameterType=D3D12_ROOT_PARAMETER_TYPE_DESCRIPTOR_TABLE;
            params[1+i].DescriptorTable={1,&ranges[i]};
        }
        D3D12_ROOT_SIGNATURE_DESC desc{};desc.NumParameters=5;desc.pParameters=params;
        ComPtr<ID3DBlob> bytes,err;
        auto hr=D3D12SerializeRootSignature(&desc,D3D_ROOT_SIGNATURE_VERSION_1,&bytes,&err);
        if(FAILED(hr)&&err)OutputDebugStringA(static_cast<const char*>(err->GetBufferPointer()));
        win(hr,"conversion root");
        win(device->CreateRootSignature(0,bytes->GetBufferPointer(),bytes->GetBufferSize(),IID_PPV_ARGS(&root)),"conversion signature");
        auto compile=[&](bool post,ID3D12PipelineState** result){
            D3D_SHADER_MACRO defs[]={{"PACK","1"},{nullptr,nullptr}};
            ComPtr<ID3DBlob> shader,log;
            auto rc=D3DCompile(conversionShader,sizeof(conversionShader)-1,"conversion",post?defs:nullptr,
                nullptr,"main","cs_5_0",D3DCOMPILE_OPTIMIZATION_LEVEL3|D3DCOMPILE_ENABLE_STRICTNESS,0,&shader,&log);
            if(FAILED(rc)&&log){
                auto why=static_cast<const char*>(log->GetBufferPointer());
                OutputDebugStringA(why);
            }
            win(rc,"conversion shader");
            D3D12_COMPUTE_PIPELINE_STATE_DESC pipeline{};
            pipeline.pRootSignature=root.Get();
            pipeline.CS={shader->GetBufferPointer(),shader->GetBufferSize()};
            win(device->CreateComputePipelineState(&pipeline,IID_PPV_ARGS(result)),"conversion PSO");
        };
        compile(false,unpack.GetAddressOf());compile(true,pack.GetAddressOf());
        D3D12_DESCRIPTOR_HEAP_DESC heap{};
        heap.Type=D3D12_DESCRIPTOR_HEAP_TYPE_CBV_SRV_UAV;heap.NumDescriptors=11;
        heap.Flags=D3D12_DESCRIPTOR_HEAP_FLAG_SHADER_VISIBLE;
        win(device->CreateDescriptorHeap(&heap,IID_PPV_ARGS(&descriptors)),"conversion heap");
        stride=device->GetDescriptorHandleIncrementSize(heap.Type);
        auto cpu=descriptors->GetCPUDescriptorHandleForHeapStart();
        for(auto* s:{&shared[0],&shared[1],&history[0],&history[1]}){
            device->CreateShaderResourceView(s->image.Get(),nullptr,cpu);cpu.ptr+=stride;
        }
        for(auto& s:src){device->CreateUnorderedAccessView(s.image.Get(),nullptr,nullptr,cpu);cpu.ptr+=stride;}
        device->CreateShaderResourceView(dst.image.Get(),nullptr,cpu);cpu.ptr+=stride;
        device->CreateUnorderedAccessView(shared[2].image.Get(),nullptr,nullptr,cpu);
    }
    void dispatch(const Params& params,bool post){
        auto heap=descriptors.Get();
        list->SetDescriptorHeaps(1,&heap);
        list->SetPipelineState(post?pack.Get():unpack.Get());
        list->SetComputeRootSignature(root.Get());
        list->SetComputeRoot32BitConstants(0,UINT(sizeof(Params)/4),&params,0);
        const UINT offsets[]={0,4,9,10};
        for(unsigned i=0;i<4;i++){
            auto base=heap->GetGPUDescriptorHandleForHeapStart();base.ptr+=stride*offsets[i];
            list->SetComputeRootDescriptorTable(1+i,base);
        }
        list->Dispatch(((post?dim.outWidth:dim.width)+7)/8,((post?dim.outHeight:dim.height)+7)/8,1);
    }
    void awaitFence(ID3D12Fence* f,uint64_t value) {
        if(f->GetCompletedValue()<value){
            win(f->SetEventOnCompletion(value,event.handle),"fence arm");
            constexpr DWORD ms=2000;
            require(WaitForSingleObject(event.handle,ms)==WAIT_OBJECT_0,"fence timeout");
        }
        win(device->GetDeviceRemovedReason(),"device lost");
        require(f->GetCompletedValue()==value,"unexpected fence");
    }
    void step(unsigned color,unsigned depth,const float* view,const float* projection,float zn,float zf,float dt,bool cut,unsigned output){
        require(view && projection && std::isfinite(zn+zf+dt) && zn>0 && zf>zn && zf<1e7f &&
                dt>=0 && projection[5]>0,"frame parameters");
        for(int i=0;i<16;i++)require(std::isfinite(view[i]) && std::isfinite(projection[i]),"matrix");
        XMFLOAT4X4 v(view),p(projection);
        auto cur=motion::canonicalView(v,p);
        auto det=XMVectorGetX(XMMatrixDeterminant(XMLoadFloat4x4(&cur)));
        require(std::isfinite(det)&&std::abs(det)>1.e-10f,"singular camera");
        Context::Frame frame{serial+1,1,zn,zf,2.f*std::atan(1.f/projection[5]),dt>0&&dt<=1000?dt:16.667f,1.f,1.f,
                             {0,0},cut||dt<=0||dt>200};
        Params params{{},zn,zf,0,0,dim.width,dim.height,dim.outWidth,dim.outHeight,{},{}};
        require(prepared,"rtNextJitter required before rendering the scene");
        frame.offset=params.offset=offset;
        params.previousOffset=previousOffset;
        frame.cut=ctx->needsReset(frame) || !motion::reprojection(cur,previous,params.matrix);
        params.cut=frame.cut?1.f:0.f;
        win(device->GetDeviceRemovedReason(),"lost device");
        if(serial){
            win(allocator->Reset(),"allocator reset");
            win(list->Reset(allocator.Get(),nullptr),"list reset");
        }
        for(int i=0;i<2;i++)shared[i].barrier(list.Get(),Common,SRV);
        dispatch(params,false);
        for(auto& s:src)s.barrier(list.Get(),UAV,SRV);
        ctx->record(list.Get(),tx,frame);
        for(auto& s:src)s.barrier(list.Get(),SRV,UAV);
        dst.barrier(list.Get(),UAV,SRV);
        shared[2].barrier(list.Get(),Common,UAV);
        dispatch(params,true);
        dst.barrier(list.Get(),SRV,UAV);
        shared[2].barrier(list.Get(),UAV,Common);
        for(int i=0;i<2;i++){
            shared[i].barrier(list.Get(),SRV,D3D12_RESOURCE_STATE_COPY_SOURCE);
            history[i].barrier(list.Get(),SRV,D3D12_RESOURCE_STATE_COPY_DEST);
            list->CopyResource(history[i].image.Get(),shared[i].image.Get());
            history[i].barrier(list.Get(),D3D12_RESOURCE_STATE_COPY_DEST,SRV);
            shared[i].barrier(list.Get(),D3D12_RESOURCE_STATE_COPY_SOURCE,Common);
        }
        win(list->Close(),"list close");
        gl.produce(color,depth,output,dim,serial+1);
        // Never enqueue an indefinite cross-API wait. Bound the GL signal
        // check first. No staging maps or image copies to host memory.
        awaitFence(ready.Get(),serial+1);
        win(queue->Wait(ready.Get(),serial+1),"D3D12 ready wait");
        outstanding=true;++serial;
        ID3D12CommandList* lists[]={list.Get()};
        queue->ExecuteCommandLists(1,lists);
        win(queue->Signal(fence.Get(),serial),"D3D12 signal");
        awaitFence(fence.Get(),serial);
        outstanding=false;
        gl.consume(output,dim,serial);
        ctx->complete(true);previous=cur;
        previousOffset=offset;
        prepared=false;
    }
};
// Single caller on the owning worker. Never run teardown from DllMain.
// Quarantine an unresolved queue rather than release its in-flight resources.
Session* current=nullptr;
bool quarantined=false;
char lastError[256]{};
void closeSession() noexcept {
    auto* old=current;current=nullptr;
    if(!old)return;
    if(old->outstanding && SUCCEEDED(old->device->GetDeviceRemovedReason()) &&
        old->fence->GetCompletedValue()!=old->serial){quarantined=true;return;}
    if(!old->gl.retire()){quarantined=true;return;}
    delete old;
}
void error(const char* reason) noexcept {
    std::snprintf(lastError,sizeof lastError,"%s",reason);
    OutputDebugStringA("Traveler FSR: "); OutputDebugStringA(reason);OutputDebugStringA("\n");
}
}
extern "C" const char* rtGPUError() noexcept {return lastError;}
extern "C" int rtNextJitter(float* x,float* y) noexcept {
    if(!current || !x || !y)return 0;
    try {
        if(!current->prepared){
            current->offset=current->ctx->jitter(unsigned(current->serial));
            current->prepared=true;
        }
        *x=current->offset.x;*y=current->offset.y;return 1;
    }catch(const std::exception& e){error(e.what());}catch(...){error("phase query failed");}
    closeSession();return 0;
}
extern "C" int rtOpen(const wchar_t* path,unsigned low,int high,int w,int h,int ow,int oh,int mode){
    lastError[0]=0;
    if(quarantined){error("GPU session quarantined");return 0;}
    if(current || w<=0 || h<=0 || ow<=0 || oh<=0){error("session open or invalid size");return 0;}
    try {
        auto s=std::make_unique<Session>();
        int active=s->open(path,{low,high},{UINT(w),UINT(h),UINT(ow),UINT(oh)},mode);
        if(active)current=s.release();
        return active;
    }catch(const std::exception& e){error(e.what());}catch(...){error("open error");}
    return 0;
}
extern "C" int rtTextures(unsigned color,unsigned depth,const float* view,const float* proj,
                       float zn,float zf,float dtMs,int reset,unsigned output){
    if(!current)return 0;
    try{current->step(color,depth,view,proj,zn,zf,dtMs,reset!=0,output);return 1;}
    catch(const std::exception& e){error(e.what());}catch(...){error("frame error");}
    closeSession();return 0;
}
extern "C" void rtClose(){closeSession();}
