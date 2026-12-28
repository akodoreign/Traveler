// Dedicated GL 4.3 worker. EXT_external_objects + EXT_external_objects_win32.
// Texture bytes never leave the device. D3D12 fences are directional.
struct SharedGL {
    HGLRC owner=nullptr;
    GLuint memory[3]{},images[3]{},sems[2]{};
    static constexpr GLenum general[3]={0x958D,0x958D,0x958D};
    static constexpr GLint formats[3]={0x8058,0x8234,0x8058};
    bool pending=false;
    const GLubyte* (APIENTRY *getString)(GLenum,GLuint)=nullptr;
    void (APIENTRY *getBytes)(GLenum,GLubyte*)=nullptr;
    void (APIENTRY *makeMemory)(GLsizei,GLuint*)=nullptr;
    void (APIENTRY *dropMemory)(GLsizei,const GLuint*)=nullptr;
    void (APIENTRY *paramMemory)(GLuint,GLenum,const GLint*)=nullptr;
    void (APIENTRY *importMemory)(GLuint,uint64_t,GLenum,HANDLE)=nullptr;
    void (APIENTRY *storage)(GLenum,GLsizei,GLenum,GLsizei,GLsizei,GLuint,uint64_t)=nullptr;
    void (APIENTRY *makeSem)(GLsizei,GLuint*)=nullptr;
    void (APIENTRY *dropSem)(GLsizei,const GLuint*)=nullptr;
    void (APIENTRY *importSem)(GLuint,GLenum,HANDLE)=nullptr;
    void (APIENTRY *value)(GLuint,GLenum,const uint64_t*)=nullptr;
    using SemOp=void(APIENTRY*)(GLuint,GLuint,const GLuint*,GLuint,const GLuint*,const GLenum*);
    SemOp release=nullptr,acquire=nullptr;
    void (APIENTRY *copyImage)(GLuint,GLenum,GLint,GLint,GLint,GLint,GLuint,GLenum,GLint,GLint,GLint,GLint,GLsizei,GLsizei,GLsizei)=nullptr;
    void* (APIENTRY *sync)(GLenum,GLbitfield)=nullptr;
    GLenum (APIENTRY *clientWait)(void*,GLbitfield,uint64_t)=nullptr;
    void (APIENTRY *deleteSync)(void*)=nullptr;

    template<class T> static void load(T& dst,const char* entry){
        auto fn=wglGetProcAddress(entry);
        auto address=reinterpret_cast<uintptr_t>(fn);
        require(address>3 && address!=UINTPTR_MAX,entry);
        static_assert(sizeof(fn)==sizeof(dst));std::memcpy(&dst,&fn,sizeof(dst));
    }
    struct Binding {
        GLint old=0;
        Binding(){glGetIntegerv(GL_TEXTURE_BINDING_2D,&old);}
        ~Binding(){glBindTexture(GL_TEXTURE_2D,GLuint(old));}
    };
    struct Handle {
        HANDLE h=nullptr;
        Handle(ID3D12Device* d,ID3D12DeviceChild* r){
            win(d->CreateSharedHandle(r,nullptr,GENERIC_ALL,nullptr,&h),"create DX12 handle");
        }
        ~Handle(){if(h)CloseHandle(h);}
    };
    void check(const char* what){
        auto code=glGetError();
        if(code!=GL_NO_ERROR)throw std::runtime_error(std::string(what)+" GL "+std::to_string(code));
    }
    void start(LUID luid){
        owner=wglGetCurrentContext();require(owner!=nullptr,"no WGL context");
        check("worker before start");
        load(getString,"glGetStringi");
        GLint count=0;
        glGetIntegerv(0x821D,&count);
        require(count>0 && count<65536,"GL extension list");
        for(auto name:{"GL_EXT_memory_object","GL_EXT_memory_object_win32","GL_EXT_semaphore","GL_EXT_semaphore_win32"}){
            bool found=false;
            for(GLint i=0;i<count;i++){
                auto ext=reinterpret_cast<const char*>(getString(GL_EXTENSIONS,i));
                if(ext && std::strcmp(ext,name)==0){found=true;break;}
            }
            require(found,name);
        }
        load(getBytes,"glGetUnsignedBytevEXT");
        LUID actual{};static_assert(sizeof(actual)==8);
        getBytes(0x9599,reinterpret_cast<GLubyte*>(&actual));
        GLint node=0;glGetIntegerv(0x959A,&node);check("WGL adapter");
        require(actual.HighPart==luid.HighPart && actual.LowPart==luid.LowPart && node==1,"GL LUID or node");
        load(makeMemory,"glCreateMemoryObjectsEXT");
        load(dropMemory,"glDeleteMemoryObjectsEXT");
        load(paramMemory,"glMemoryObjectParameterivEXT");
        load(importMemory,"glImportMemoryWin32HandleEXT");
        load(storage,"glTexStorageMem2DEXT");
        load(makeSem,"glGenSemaphoresEXT");
        load(dropSem,"glDeleteSemaphoresEXT");
        load(importSem,"glImportSemaphoreWin32HandleEXT");
        load(value,"glSemaphoreParameterui64vEXT");
        load(release,"glSignalSemaphoreEXT");
        load(acquire,"glWaitSemaphoreEXT");
        load(copyImage,"glCopyImageSubData");
        load(sync,"glFenceSync");load(clientWait,"glClientWaitSync");load(deleteSync,"glDeleteSync");
    }
    void connect(ID3D12Device* device,Surface* shared,ID3D12Fence* ready,ID3D12Fence* done){
        Binding restore;
        makeMemory(3,memory);glGenTextures(3,images);makeSem(2,sems);
        check("GL allocate");
        const GLint dedicated=GL_TRUE;
        for(int i=0;i<3;i++){
            auto r=shared[i].image.Get();auto d=r->GetDesc();
            Handle h(device,r);
            paramMemory(memory[i],0x9581,&dedicated);
            importMemory(memory[i],0,0x958A,h.h);
            check("GL import committed resource");
            glBindTexture(GL_TEXTURE_2D,images[i]);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
            storage(GL_TEXTURE_2D,1,formats[i],GLsizei(d.Width),GLsizei(d.Height),memory[i],0);
            check(i==0?"GL shared color":i==1?"GL shared depth":"GL shared output");
        }
        for(int i=0;i<2;i++){
            Handle h(device,i?done:ready);
            importSem(sems[i],0x9594,h.h);
            check("GL import fence");
        }
    }
    void verify(GLuint texture,UINT w,UINT h,GLint fmt){
        require(texture!=0 && glIsTexture(texture),"no shared game texture");
        glBindTexture(GL_TEXTURE_2D,texture);
        GLint width=0,height=0,format=0;
        glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_WIDTH,&width);
        glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_HEIGHT,&height);
        glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_INTERNAL_FORMAT,&format);
        check("GL game texture query");
        require(width==GLint(w)&&height==GLint(h)&&format==fmt,"texture format or dimensions");
    }
    void copy(GLuint from,GLuint to,UINT w,UINT h){
        copyImage(from,GL_TEXTURE_2D,0,0,0,0,to,GL_TEXTURE_2D,0,0,0,0,GLsizei(w),GLsizei(h),1);
    }
    void produce(unsigned color,unsigned depth,unsigned output,Dimensions d,uint64_t serial){
        require(owner==wglGetCurrentContext(),"worker context changed");
        check("worker before frame");
        require(color!=output && depth!=output && color!=depth,"aliased game inputs");
        {
            Binding restore;
            verify(color,d.width,d.height,formats[0]);
            verify(depth,d.width,d.height,formats[1]);
            verify(output,d.outWidth,d.outHeight,formats[2]);
        }
        pending=true;
        copy(color,images[0],d.width,d.height);
        check("copy GL color");
        copy(depth,images[1],d.width,d.height);
        check("copy GL depth");
        value(sems[0],0x9595,&serial);check("GL release value");
        release(sems[0],0,nullptr,3,images,general);
        glFlush();check("GL release");
    }
    void consume(unsigned output,Dimensions d,uint64_t serial){
        require(owner==wglGetCurrentContext(),"worker context changed");
        value(sems[1],0x9595,&serial);check("GL acquire value");
        acquire(sems[1],0,nullptr,3,images,general);check("GL acquire");
        copy(images[2],output,d.outWidth,d.outHeight);
        glFlush();check("copy GL output");
    }
    bool retire() noexcept {
        if(!owner || wglGetCurrentContext()!=owner)return false;
        if(!pending)return true;
        auto marker=sync(0x9117,0);
        if(!marker)return false;
        auto status=clientWait(marker,1,2000000000ull);
        deleteSync(marker);
        return status==0x911A || status==0x911C;
    }
    ~SharedGL(){
        if(!owner || owner!=wglGetCurrentContext())return;
        if(images[0])glDeleteTextures(3,images);
        if(memory[0])dropMemory(3,memory);
        if(sems[0])dropSem(2,sems);
    }
};
