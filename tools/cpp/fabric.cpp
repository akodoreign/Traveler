// Weaves the shared fabric tiles for clothes without a picture of their own (light and dark; the garment keeps its colour).
//   fabric OUTDIR      -> rt_fabric_<name>.png and rt_fabric_<name>_n.png, 512 x 512, seamless. Build: tools/cpp/build.bat
#include "png.h"
#include "weaves.h"
static const int S = WEAVE;
int main(int argc, char** argv) {
    if (argc < 2) return 2;
    CoInitializeEx(0, COINIT_MULTITHREADED);
    Com<IWICImagingFactory> f; CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&f));
    for (auto& [name, pat] : weaves()) {
        Image c, n; c.w = c.h = n.w = n.h = S; c.d.assign(S * S * 4, 255); n.d = c.d; std::vector<float> H(S * S); bool hide = name == "leather";
        for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
            float p = 0; for (int q = 0; q < 4; q++) p += pat(x + .25f + (q & 1) * .5f, y + .25f + (q >> 1) * .5f) / 4;
            float thread = ((x + y) & 7) < 4 ? 1.f : 0.f, cross_ = ((x - y + S) & 15) < 8 ? .5f : 0.f, g = grain(x, y);
            float v = hide ? .70f + .30f * p : .80f + .20f * p - .05f * thread + .05f * (g - .5f);
            H[y * S + x] = hide ? p * 5 : p * 1.3f + thread * .55f + cross_ * .3f;
            for (int k = 0; k < 3; k++) c.at(x, y)[k] = (uint8_t)std::lround(std::clamp(v, 0.f, 1.f) * 255);
        }
        for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
            auto h = [&](int a, int b) { return H[(b & (S - 1)) * S + (a & (S - 1))]; };
            float a = -(h(x + 1, y) - h(x - 1, y)) * .45f, b = -(h(x, y + 1) - h(x, y - 1)) * .45f, l = std::sqrt(a * a + b * b + 1); uint8_t* q = n.at(x, y);
            q[0] = (uint8_t)std::lround((a / l + 1) * 127.5f); q[1] = (uint8_t)std::lround((b / l + 1) * 127.5f); q[2] = (uint8_t)std::lround((1 / l + 1) * 127.5f);
        }
        write(f.p, std::string(argv[1]) + "/rt_fabric_" + name + ".png", c); write(f.p, std::string(argv[1]) + "/rt_fabric_" + name + "_n.png", n);
    }
    printf("%zu fabrics\n", weaves().size());
}
