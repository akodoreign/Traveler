// Reads and writes PNG pictures with Windows' own imaging component.
#pragma once
#define NOMINMAX
#include <windows.h>
#include <wincodec.h>
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>
#pragma comment(lib, "windowscodecs.lib")
#pragma comment(lib, "ole32.lib")
using std::vector;
typedef std::array<float, 3> F3;

static void ok(HRESULT h, const char* what) { if (FAILED(h)) throw std::runtime_error(what); }
template <class T> struct Com { T* p = nullptr; ~Com() { if (p) p->Release(); } T** operator&() { return &p; } T* operator->() { return p; } };
static std::wstring wide(const std::string& s) { std::wstring w(s.size() * 2 + 2, 0); w.resize(MultiByteToWideChar(CP_UTF8, 0, s.data(), (int)s.size(), &w[0], (int)w.size())); return w; }

struct Image {
    int w = 0, h = 0; vector<uint8_t> d;                    // RGBA
    uint8_t* at(int x, int y) { return &d[((size_t)((y + h) % h) * w + (x + w) % w) * 4]; }
};
static Image read(IWICImagingFactory* f, const std::string& path) {
    Com<IWICBitmapDecoder> dec; Com<IWICBitmapFrameDecode> fr; Com<IWICFormatConverter> c; Image im; UINT w, h;
    ok(f->CreateDecoderFromFilename(wide(path).c_str(), 0, GENERIC_READ, WICDecodeMetadataCacheOnDemand, &dec), "cannot read the picture");
    ok(dec->GetFrame(0, &fr), "frame"); ok(f->CreateFormatConverter(&c), "converter");
    ok(c->Initialize(fr.p, GUID_WICPixelFormat32bppRGBA, WICBitmapDitherTypeNone, 0, 0, WICBitmapPaletteTypeCustom), "convert");
    c->GetSize(&w, &h); im.w = w; im.h = h; im.d.resize((size_t)w * h * 4);
    ok(c->CopyPixels(0, w * 4, (UINT)im.d.size(), im.d.data()), "pixels");
    return im;
}
static void write(IWICImagingFactory* f, const std::string& path, const Image& im) {
    vector<uint8_t> bgr((size_t)im.w * im.h * 3);
    for (size_t i = 0; i < (size_t)im.w * im.h; i++) for (int k = 0; k < 3; k++) bgr[i * 3 + k] = im.d[i * 4 + 2 - k];
    Com<IWICStream> s; Com<IWICBitmapEncoder> e; Com<IWICBitmapFrameEncode> fr; WICPixelFormatGUID fmt = GUID_WICPixelFormat24bppBGR;
    ok(f->CreateStream(&s), "stream"); ok(s->InitializeFromFilename(wide(path).c_str(), GENERIC_WRITE), "cannot write the picture");
    ok(f->CreateEncoder(GUID_ContainerFormatPng, 0, &e), "encoder"); ok(e->Initialize(s.p, WICBitmapEncoderNoCache), "encoder");
    ok(e->CreateNewFrame(&fr, 0), "frame"); ok(fr->Initialize(0), "frame"); ok(fr->SetSize(im.w, im.h), "size"); ok(fr->SetPixelFormat(&fmt), "format");
    ok(fr->WritePixels(im.h, im.w * 3, (UINT)bgr.size(), bgr.data()), "pixels"); ok(fr->Commit(), "commit"); ok(e->Commit(), "commit");
}
