// RPG-Cobo addon. Only a render request and acknowledgment cross the VM boundary.
// All scene textures stay on the GPU. Context creation and destruction must run
// outside DllMain. The worker owns its own GL state and all Direct3D objects.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <gl/GL.h>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <atomic>
#include <chrono>
#include <cmath>

extern "C" int rtOpen(const wchar_t*,unsigned,int,int,int,int,int,int);
extern "C" int rtTextures(unsigned,unsigned,const float*,const float*,float,float,float,int,unsigned);
extern "C" int rtNextJitter(float*,float*) noexcept;
extern "C" const char* rtGPUError() noexcept;
extern "C" void rtClose();
namespace {
struct Request {
    uint32_t magic,seq,color,depth,output,w,h,W,H,mode,reset;
    float zn,zf,dt,view[16],projection[16];
    uint32_t end;
};
struct Reply { uint32_t magic,seq,provider; float dx,dy; uint32_t end; };
static_assert(sizeof(Request)==188 && sizeof(Reply)==24);
using Clock=std::chrono::steady_clock;
using CreateContext=HGLRC(WINAPI*)(HDC,HGLRC,const int*);
using GetBytes=void(APIENTRY*)(GLenum,GLubyte*);
using GetStr=const GLubyte*(APIENTRY*)(GLenum,GLuint);
HANDLE worker=nullptr;
HDC dc=nullptr;
HGLRC shared=nullptr;
std::atomic<bool> closing(false);
wchar_t runtimePath[32768]={};
struct Channel {
    wchar_t path[96]={};
    HANDLE f=INVALID_HANDLE_VALUE;
    bool open(const wchar_t* name,DWORD size){
        swprintf_s(path,L"tmp\\rtfsr_%lu_%s.bin",GetCurrentProcessId(),name);
        f=CreateFileW(path,GENERIC_READ|GENERIC_WRITE,FILE_SHARE_READ|FILE_SHARE_WRITE,
                      nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_TEMPORARY|FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
        if(f==INVALID_HANDLE_VALUE)return false;
        BY_HANDLE_FILE_INFORMATION info{};
        if(!GetFileInformationByHandle(f,&info) || info.nNumberOfLinks!=1 ||
           info.dwFileAttributes&(FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DIRECTORY)){
            CloseHandle(f);f=INVALID_HANDLE_VALUE;return false;
        }
        uint8_t empty[sizeof(Request)]{};
        DWORD n=0;
        return WriteFile(f,empty,size,&n,nullptr) && n==size && SetEndOfFile(f);
    }
    void close(){
        if(f!=INVALID_HANDLE_VALUE){
            CloseHandle(f);f=INVALID_HANDLE_VALUE;
            DeleteFileW(path);
        }
    }
    bool rewind(){return SetFilePointer(f,0,nullptr,FILE_BEGIN)==0;}
} inbox,outbox;
bool receive(Request& q){
    DWORD n=0;
    return inbox.rewind() && ReadFile(inbox.f,&q,sizeof(q),&n,nullptr) && n==sizeof(q) &&
           q.magic==0x46545031 && q.seq && q.seq==q.end;
}
bool send(const Reply& response){
    DWORD n=0;
    return outbox.rewind() && WriteFile(outbox.f,&response,sizeof(response),&n,nullptr) && n==sizeof(response);
}
LUID luid(){
    LUID id{};
    auto str=reinterpret_cast<GetStr>(wglGetProcAddress("glGetStringi"));
    auto query=reinterpret_cast<GetBytes>(wglGetProcAddress("glGetUnsignedBytevEXT"));
    if(str && query){
        int n=0;glGetIntegerv(0x821d,&n);
        for(int i=0;i<n;i++){
            auto ext=reinterpret_cast<const char*>(str(0x1f03,i));
            if(ext && !strcmp(ext,"GL_EXT_memory_object_win32")){
                query(0x9599,reinterpret_cast<GLubyte*>(&id));
                if(glGetError()!=GL_NO_ERROR)return {};
                break;
            }
        }
    }
    return id;
}
struct Processor {
    LUID id=luid();
    Request dims{};
    int provider=0;
    void park(){
        rtClose();
        provider=0;
    }
    int frame(const Request& q){
        if(q.mode==99){park();return 1;}
        if(q.w<64 || q.h<64 || q.w>=q.W || q.h>=q.H || q.W>3840 || q.H>2160 ||
           !q.color || !q.depth || !q.output || q.color==q.output || q.depth==q.output ||
           q.depth==q.color || (q.mode!=0 && q.mode!=2 && q.mode!=3))return 0;
        if(q.reset==2){
            park();
            dims=q;
            if(!id.LowPart && !id.HighPart)return 0;
            // Only try providers validated with this SDK. Manual selections are exact.
            provider=rtOpen(runtimePath,id.LowPart,id.HighPart,q.w,q.h,q.W,q.H,q.mode ? q.mode : 3);
            if(!provider && !q.mode)
                provider=rtOpen(runtimePath,id.LowPart,id.HighPart,q.w,q.h,q.W,q.H,2);
            return provider;
        }
        if(!provider || dims.w!=q.w || dims.h!=q.h || dims.W!=q.W || dims.H!=q.H ||
           dims.mode!=q.mode || q.reset>1)return 0;
        if(!rtTextures(q.color,q.depth,q.view,q.projection,q.zn,q.zf,q.dt,q.reset,q.output))return 0;
        // Make the result visible to the render context before acknowledging.
        glFinish();
        return glGetError()==GL_NO_ERROR ? provider : 0;
    }
};
DWORD WINAPI serve(void*){
    if(!wglMakeCurrent(dc,shared))return 1;
    Processor p;
    uint32_t last=0;
    auto idle=Clock::now();
    try {
        while(!closing){
            Request q{};
            if(!receive(q) || q.seq==last){
                Sleep(Clock::now()-idle>std::chrono::milliseconds(250)?12:1);
                continue;
            }
            Reply r{0x46545032,q.seq,0,0,0,q.seq};
            if(q.seq!=last+1){send(r);break;}
            last=q.seq;
            r.provider=p.frame(q);
            if(r.provider>=2 && !rtNextJitter(&r.dx,&r.dy))r.provider=0;
            if(!r.provider){
                fprintf(stderr,"[RT FSR] backend rejected frame %u %s\n",last,rtGPUError());
                p.park();
            }
            if(!send(r))break;
            idle=Clock::now();
        }
    }catch(...){send({0x46545032,last,0,0,0,last});}
    p.park();
    wglMakeCurrent(nullptr,nullptr);
    return 0;
}
}
extern "C" __declspec(dllexport) void sakana_addon_unload(){
    closing=true;
    if(worker){WaitForSingleObject(worker,INFINITE);CloseHandle(worker);worker=nullptr;}
    if(shared){wglDeleteContext(shared);shared=nullptr;}
    inbox.close();outbox.close();
}
extern "C" __declspec(dllexport) int sakana_addon_load(){
    if(worker)return 1;
    HMODULE self=nullptr;
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
            reinterpret_cast<LPCWSTR>(&runtimePath),&self))return 0;
    DWORD n=GetModuleFileNameW(self,runtimePath,_countof(runtimePath));
    if(!n || n>=_countof(runtimePath))return 0;
    auto slash=wcsrchr(runtimePath,L'\\');
    if(!slash || _countof(runtimePath)-(slash-runtimePath)<48)return 0;
    wcscpy_s(slash+1,_countof(runtimePath)-(slash+1-runtimePath),L"amd_fidelityfx_upscaler_dx12.dll");
    dc=wglGetCurrentDC();
    auto parent=wglGetCurrentContext();
    auto create=reinterpret_cast<CreateContext>(wglGetProcAddress("wglCreateContextAttribsARB"));
    if(!parent || !dc || !create)return 0;
    const int attrs[]={0x2091,4,0x2092,3,0};
    shared=create(dc,parent,attrs);
    if(!shared)return 0;
    closing=false;
    if(inbox.open(L"in",sizeof(Request)) && outbox.open(L"out",sizeof(Reply)))
        worker=CreateThread(nullptr,0,serve,nullptr,0,nullptr);
    if(!worker){sakana_addon_unload();return 0;}
    return 1;
}
