// The clan crests as flat pictures for photo mode's lacquer border: the designs of crests.cpp in gilded relief, sRGB.
//   photo_crests OUTDIR           writes OUTDIR/mon_<clan>.png, 512 x 512 (the ronin's is a road under the moon)
#define main crests_main
#include "crests.cpp"
#undef main

static Crest road() {
    Pen d; const F3 gold = C(236, 186, 84), pale = C(246, 238, 218), hill = C(92, 124, 170), ridge = C(64, 88, 136);
    d.c.disc = .94f; d.c.ring = gold; d.c.ground = C(30, 40, 84);
    d.disc({.30f, -.38f}, .19f, pale, .12f);
    d.area({{-.80f, .22f}, {-.36f, -.30f}, {-.10f, -.02f}, {.12f, -.16f}, {.80f, .24f}, {.62f, .52f}, {-.62f, .52f}}, ridge, .10f, 60, false);
    d.area({{-.76f, .36f}, {-.30f, .16f}, {.20f, .34f}, {.76f, .28f}, {.60f, .60f}, {0, .84f}, {-.60f, .60f}}, hill, .10f, 20);
    d.stroke({{-.06f, .80f}, {.16f, .60f}, {-.12f, .44f}, {.05f, .30f}, {-.02f, .22f}}, {.085f, .062f, .045f, .028f, .014f}, gold, .05f);
    for (float s : {0.f, 1.f}) d.stroke({{-.62f + s * .10f, -.34f - s * .13f}, {-.50f + s * .10f, -.40f - s * .13f}, {-.40f + s * .10f, -.34f - s * .13f}, {-.30f + s * .10f, -.40f - s * .13f}, {-.18f + s * .10f, -.35f - s * .13f}}, {.006f, .018f, .012f, .018f, .006f}, pale);
    return d.c;
}

int main(int argc, char** argv) try {
    if (argc < 2) { puts("photo_crests OUTDIR"); return 2; }
    ok(CoInitializeEx(0, COINIT_MULTITHREADED), "com"); Com<IWICImagingFactory> f; ok(CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&f)), "wic");
    std::filesystem::create_directories(argv[1]);
    for (std::string clan : {"crab", "crane", "dragon", "lion", "phoenix", "scorpion", "unicorn", "mantis", "imperial", "ronin"}) {
        const int S = 1536, N = 512, K = S / N; Image big, out; big.w = big.h = S; big.d.assign((size_t)S * S * 4, 0); out.w = out.h = N; out.d.assign((size_t)N * N * 4, 0);
        render(big, 0, S, clan == "ronin" ? road() : design(clan, false), true);
        for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) {                                         // average in linear light, then to sRGB
            float c[3] = {0, 0, 0}, a = 0;
            for (int j = 0; j < K; j++) for (int i = 0; i < K; i++) { const uint8_t* p = big.at(x * K + i, y * K + j); float w = p[3] / 255.f; a += w; for (int k = 0; k < 3; k++) c[k] += p[k] / 255.f * w; }
            uint8_t* o = out.at(x, y); for (int k = 0; k < 3; k++) { float v = a > 0 ? c[k] / a : 0; o[k] = (uint8_t)std::lround(255 * sat(v <= .0031308f ? v * 12.92f : 1.055f * std::pow(v, 1 / 2.4f) - .055f)); }
            o[3] = (uint8_t)std::lround(255 * a / (K * K));
        }
        write(f.p, std::string(argv[1]) + "/mon_" + clan + ".png", out, true);
    }
    puts("10 crests"); return 0;
} catch (std::exception& e) { fprintf(stderr, "FAILED %s\n", e.what()); return 1; }
