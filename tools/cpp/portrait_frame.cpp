// Portraits for the turn-order bar: a figure cut out of two photographs (dark and light ground) or a painted face, on a lacquer
// ground with a soft glow, in a bevelled frame: gold for friends, red lacquer with gold studs for foes.
// SIZE: part of the picture's height to show, HEIGHT: where its middle lies (0 top, 1 bottom); sideways the figure itself decides.
//   portrait_frame JOBS.txt THREADS      lines (tab-separated): OUT.png  player|enemy  DARK.png LIGHT.png SIZE HEIGHT    or    OUT.png  player|enemy  FACE.png -
// Build: tools/cpp/build.bat
#include "mesh.h"
#include "png.h"
#include <mutex>
struct C4 { float r = 0, g = 0, b = 0, a = 0; };
static C4 mix(C4 a, C4 b, float t) { return {a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t, a.a + (b.a - a.a) * t}; }
static float smooth(float a, float b, float x) { x = clampf((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
static float ring(float x, float y, float half, float r) { float qx = std::fabs(x) - half + r, qy = std::fabs(y) - half + r; return std::sqrt(std::max(qx, 0.f) * std::max(qx, 0.f) + std::max(qy, 0.f) * std::max(qy, 0.f)) + std::min(std::max(qx, qy), 0.f) - r; }
static std::string job(IWICImagingFactory* wic, const vector<std::string>& a) {
    Image A = read(wic, a[2]); float part = a.size() > 5 ? stof(a[4]) : 1; int side = std::min(A.w, (int)(A.h * part)), x0 = (A.w - side) / 2, y0 = a.size() > 5 ? std::clamp((int)(A.h * stof(a[5]) - side / 2), 0, A.h - side) : (A.h - side) / 2; vector<C4> pic((size_t)side * side); bool painted = a[3] == "-";
    if (painted) for (int y = 0; y < side; y++) for (int x = 0; x < side; x++) { u8* p = &A.d[((size_t)(y + y0) * A.w + x + x0) * 4]; float al = p[3] / 255.f; pic[(size_t)y * side + x] = {p[0] / 255.f * al, p[1] / 255.f * al, p[2] / 255.f * al, al}; }
    else { Image B = read(wic, a[3]); float ga[3], gb[3]; for (int k = 0; k < 3; k++) { ga[k] = A.d[((size_t)(A.h / 2) * A.w + 6) * 4 + k]; gb[k] = B.d[((size_t)(B.h / 2) * B.w + 6) * 4 + k]; }
        if (part < .99f) { double m = 0, w = 0; for (int y = y0 + side / 6; y < y0 + side * 2 / 3; y++) for (int x = 0; x < A.w; x++) { size_t i = ((size_t)y * A.w + x) * 4; if (B.d[i + 1] - A.d[i + 1] < (gb[1] - ga[1]) / 2) m += x, w++; } if (w > 50) x0 = std::clamp((int)(m / w) - side / 2, 0, A.w - side); }
        for (int y = 0; y < side; y++) for (int x = 0; x < side; x++) { size_t i = ((size_t)(y + y0) * A.w + x + x0) * 4; float t = 0; for (int k = 0; k < 3; k++) t += (B.d[i + k] - (float)A.d[i + k]) / std::max(20.f, gb[k] - ga[k]) / 3; float al = clampf(1.03f - t * 1.06f, 0, 1); C4 c; c.a = al; float* q = &c.r; for (int k = 0; k < 3; k++) q[k] = clampf((A.d[i + k] - (1 - al) * ga[k]) / 255.f, 0, al); pic[(size_t)y * side + x] = c; } }
    // lift dark faces: the middle tone of what is skin and cloth goes to the same height in every picture
    if (!painted) { vector<float> l; for (auto& c : pic) if (c.a > .95f) l.push_back(c.r * .3f + c.g * .59f + c.b * .11f); if (l.size() > 500) { std::nth_element(l.begin(), l.begin() + l.size() * 7 / 10, l.end()); float m = l[l.size() * 7 / 10], g = clampf(std::log(.46f) / std::log(clampf(m, .03f, .97f)), .55f, 1.1f); for (auto& c : pic) if (c.a > .01f) { float L = (c.r * .3f + c.g * .59f + c.b * .11f) / c.a; if (L < .004f) continue; float k = std::pow(L, g) / L; c.r = std::min(c.a, c.r * k); c.g = std::min(c.a, c.g * k); c.b = std::min(c.a, c.b * k); } } }
    const int N = 256, S = 3; const bool foe = a[1] == "enemy"; Image o; o.w = o.h = N; o.d.assign(N * N * 4, 0); auto at = [&](float u, float v) -> C4 { float fx = clampf(u, 0, 1) * (side - 1), fy = clampf(v, 0, 1) * (side - 1); int x = std::min((int)fx, side - 2), y = std::min((int)fy, side - 2); fx -= x; fy -= y; return mix(mix(pic[(size_t)y * side + x], pic[(size_t)y * side + x + 1], fx), mix(pic[(size_t)(y + 1) * side + x], pic[(size_t)(y + 1) * side + x + 1], fx), fy); };
    // what the picture is made smaller by has to be averaged, or hair sparkles
    const float F = 13; const int tap = std::max(1, (int)std::lround(side / (float)(N * S)) * 2);
    auto soft = [&](float u, float v) { C4 c; for (int j = 0; j < tap; j++) for (int i = 0; i < tap; i++) { C4 q = at(u + ((i + .5f) / tap - .5f) / (N * S) * 1.4f, v + ((j + .5f) / tap - .5f) / (N * S) * 1.4f); c.r += q.r; c.g += q.g; c.b += q.b; c.a += q.a; } float k = 1.f / (tap * tap); return C4{c.r * k, c.g * k, c.b * k, c.a * k}; };
    for (int Y = 0; Y < N; Y++) for (int X = 0; X < N; X++) { C4 sum; for (int j = 0; j < S; j++) for (int i = 0; i < S; i++) {
        float x = X + (i + .5f) / S - N / 2.f, y = Y + (j + .5f) / S - N / 2.f, d = ring(x, y, N / 2.f - 3, 40), in = ring(x, y, N / 2.f - 3 - F, 29); if (d > 3) continue; C4 c;
        if (d > 0) c = {0, 0, 0, .55f * (1 - d / 3)};
        else if (in > 0) { // the bevel: a rounded bar of metal, light from above left
            float w = in / F, h = w * 2 - 1, nx = x / (N / 2.f), ny = y / (N / 2.f), l = std::sqrt(nx * nx + ny * ny); nx /= l; ny /= l; float lit = .5f + .5f * (h * (-nx * .5f - ny * .86f)), spec = std::pow(clampf(lit * 1.02f, 0, 1), 9.f); C4 lo = foe ? C4{.20f, .015f, .02f, 1} : C4{.30f, .17f, .045f, 1}, hi = foe ? C4{.80f, .10f, .075f, 1} : C4{.93f, .70f, .30f, 1}; c = mix(lo, hi, lit); c.r += spec * (foe ? .35f : .30f); c.g += spec * (foe ? .22f : .28f); c.b += spec * .2f;
            if (foe) { float along = std::max(std::fabs(x), std::fabs(y)) == std::fabs(x) ? y : x, t = std::fmod(std::fabs(along) + 28, 56.f) - 28, q = std::sqrt(t * t + (w - .5f) * (w - .5f) * F * F); if (q < 3.6f && std::fabs(along) < 90) { float g = 1 - q / 3.6f; c = mix(C4{.45f, .28f, .08f, 1}, C4{1, .85f, .45f, 1}, g); } }
            float rim = std::min(w, 1 - w); c = mix(C4{.05f, .02f, .02f, 1}, c, smooth(0, .13f, rim)); }
        else { float u = (x / (N / 2.f - 3 - F) + 1) / 2, v = (y / (N / 2.f - 3 - F) + 1) / 2, g = std::exp(-((u - .5f) * (u - .5f) + (v - .42f) * (v - .42f)) * 5.5f); c = foe ? mix(C4{.085f, .012f, .028f, 1}, C4{.60f, .13f, .085f, 1}, g) : mix(C4{.02f, .045f, .10f, 1}, C4{.17f, .42f, .52f, 1}, g);
            C4 p = soft(u, v), s = at(u - .02f, v - .025f); float sh = 1 - .4f * s.a; c.r = c.r * sh * (1 - p.a) + p.r; c.g = c.g * sh * (1 - p.a) + p.g; c.b = c.b * sh * (1 - p.a) + p.b; float edge = smooth(-9, 0, in) * .5f; c.r *= 1 - edge; c.g *= 1 - edge; c.b *= 1 - edge; c.a = 1; }
        sum.r += clampf(c.r, 0, 1) * c.a; sum.g += clampf(c.g, 0, 1) * c.a; sum.b += clampf(c.b, 0, 1) * c.a; sum.a += c.a; }
        if (sum.a < .001f) continue; u8* p = &o.d[((size_t)Y * N + X) * 4]; p[0] = (u8)(sum.r / sum.a * 255 + .5f); p[1] = (u8)(sum.g / sum.a * 255 + .5f); p[2] = (u8)(sum.b / sum.a * 255 + .5f); p[3] = (u8)(sum.a / (S * S) * 255 + .5f); }
    write(wic, a[0], o, true); return a[0].substr(a[0].find_last_of("/\\") + 1);
}
int main(int argc, char** argv) {
    if (argc < 3) return 1; vector<vector<std::string>> jobs; std::ifstream f(argv[1]); std::string l, x; while (std::getline(f, l)) { std::stringstream ss(l); vector<std::string> a; while (std::getline(ss, x, '\t')) a.push_back(x); if (a.size() >= 4) jobs.push_back(a); }
    std::atomic<size_t> next{0}; std::mutex lock; int bad = 0; vector<std::thread> t; for (int i = 0; i < atoi(argv[2]); i++) t.emplace_back([&] { CoInitializeEx(0, COINIT_MULTITHREADED); Com<IWICImagingFactory> wic; ok(CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&wic)), "pictures"); while (true) { size_t j = next++; if (j >= jobs.size()) return; try { job(wic.p, jobs[j]); } catch (std::exception& e) { std::lock_guard g(lock); bad++; printf("FAILED %s: %s\n", jobs[j][0].c_str(), e.what()); } } });
    for (auto& q : t) q.join(); printf("%zu portraits, %d failed\n", jobs.size(), bad); return bad ? 2 : 0;
}
