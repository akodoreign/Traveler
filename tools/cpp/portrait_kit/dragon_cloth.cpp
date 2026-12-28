// Offline cloth dye pass for the captured Yosai material. The original atlas
// is the v451 input. Keep gold thread, skin, cords and neutral areas unchanged.
// cl /EHsc /O2 dragon_cloth.cpp gdiplus.lib ole32.lib
#include <windows.h>
#include <gdiplus.h>
#include <algorithm>
#include <cstdio>
#include <cmath>
using namespace Gdiplus;
static double smooth(double x){
    x=(std::min)(1.,(std::max)(0.,x));
    return x*x*(3.-2.*x);
}
int wmain(int argc,wchar_t** argv){
    if(argc!=3 || GetFileAttributesW(argv[2])!=INVALID_FILE_ATTRIBUTES)return 2;
    ULONG_PTR token;
    GdiplusStartupInput cfg;
    if(GdiplusStartup(&token,&cfg,nullptr)!=Ok)return 3;
    {
        Bitmap cloth(argv[1]);
        if(cloth.GetLastStatus()!=Ok)return 4;
        Rect area(0,0,cloth.GetWidth(),cloth.GetHeight());
        BitmapData pixels{};
        if(cloth.LockBits(&area,ImageLockModeRead|ImageLockModeWrite,PixelFormat32bppARGB,&pixels)!=Ok)return 5;
        int dyed=0;
        for(int y=0;y<area.Height;y++){
            unsigned char* p=static_cast<unsigned char*>(pixels.Scan0)+pixels.Stride*y;
            for(int x=0;x<area.Width;x++,p+=4){
                const double b=p[0],g=p[1],r=p[2];
                const double mask=smooth((b-(std::max)(r,g)-2.)/12.)*smooth((b-r-1.)/18.);
                if(!mask || !p[3])continue;
                // Preserve the stitched relief of both panels and the deep
                // shadows of the fold. Emerald midtones grade to jade in sun.
                const double grey=(std::min)(r,g);
                const double chroma=b-grey;
                const double out[]={grey+.54*chroma,grey+1.07*chroma,grey+.06*chroma};
                for(int k=0;k<3;k++)p[k]=static_cast<unsigned char>((std::min)(255.,std::round(p[k]+mask*(out[k]-p[k]))));
                ++dyed;
            }
        }
        cloth.UnlockBits(&pixels);
        std::printf("%d x %d, %d dyed texels\n",area.Width,area.Height,dyed);
        if(dyed < area.Width*area.Height/25)return 6;
        CLSID png{0x557cf406,0x1a04,0x11d3,{0x9a,0x73,0x00,0x00,0xf8,0x1e,0xf3,0x2e}};
        if(cloth.Save(argv[2],&png,nullptr)!=Ok)return 7;
    }
    GdiplusShutdown(token);
    return 0;
}
