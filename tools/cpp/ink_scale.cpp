// Doubles painted pictures (busts, backgrounds) so that lines stay lines: no blur, no stairs, no halos.
//   ink_scale JOBS.txt THREADS      lines (tab-separated): IN OUT.png FACTOR(2) INK(0-1: how much lines are drawn together) KEEP(max height, 0 = any)
// 1. every new point is blended along the edge that runs through it (structure tensor), never across it;
// 2. the result is corrected until, made small again, it is the original picture;  3. ink lines are drawn a little finer.
// Colours are premultiplied, so that cut-out figures keep a clean rim.
// Build: tools/cpp/build.bat
#include "mesh.h"
#include "png.h"
#include <mutex>
struct Pic { int w = 0, h = 0; vector<float> d; float* at(int x, int y) { return &d[((size_t)std::clamp(y, 0, h - 1) * w + std::clamp(x, 0, w - 1)) * 4]; } const float* at(int x, int y) const { return &d[((size_t)std::clamp(y, 0, h - 1) * w + std::clamp(x, 0, w - 1)) * 4]; } };
static float lin(int v) { static float t[256]; static bool once = [] { for (int i = 0; i < 256; i++) t[i] = std::pow(i / 255.f, 1.8f); return true; }(); (void)once; return t[v]; }
static float back(float v) { return std::pow(clampf(v, 0, 1), 1 / 1.8f) * 255; }
static float cubic(float x) { x = std::fabs(x); return x < 1 ? 1.5f * x * x * x - 2.5f * x * x + 1 : x < 2 ? -.5f * x * x * x + 2.5f * x * x - 4 * x + 2 : 0; }
static float lumi(const float* p) { return p[0] * .3f + p[1] * .55f + p[2] * .15f + p[3] * .35f; }
static Pic shrink(const Pic& a, int f) { Pic o; o.w = a.w / f; o.h = a.h / f; o.d.assign((size_t)o.w * o.h * 4, 0); for (int y = 0; y < o.h; y++) for (int x = 0; x < o.w; x++) { float* q = o.at(x, y); for (int j = 0; j < f; j++) for (int i = 0; i < f; i++) { const float* p = a.at(x * f + i, y * f + j); for (int k = 0; k < 4; k++) q[k] += p[k] / (f * f); } } return o; }
struct Edge { float x, y, sure; };                          // the way an edge runs, and how clear it is
static vector<Edge> edges(const Pic& a, float wide) {
    size_t n = (size_t)a.w * a.h; vector<float> xx(n), yy(n), xy(n); for (int y = 0; y < a.h; y++) for (int x = 0; x < a.w; x++) { float g[3][3]; for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) g[j + 1][i + 1] = lumi(a.at(x + i, y + j)); float gx = (g[0][2] - g[0][0]) * 3 + (g[1][2] - g[1][0]) * 10 + (g[2][2] - g[2][0]) * 3, gy = (g[2][0] - g[0][0]) * 3 + (g[2][1] - g[0][1]) * 10 + (g[2][2] - g[0][2]) * 3; size_t i = (size_t)y * a.w + x; xx[i] = gx * gx; yy[i] = gy * gy; xy[i] = gx * gy; }
    int R = (int)std::ceil(wide * 2); vector<float> k(R * 2 + 1); float s = 0; for (int i = -R; i <= R; i++) s += k[i + R] = std::exp(-i * i / (2 * wide * wide)); for (auto& q : k) q /= s; vector<float> t(n);
    for (auto* v : {&xx, &yy, &xy}) { for (int y = 0; y < a.h; y++) for (int x = 0; x < a.w; x++) { float q = 0; for (int i = -R; i <= R; i++) q += k[i + R] * (*v)[(size_t)y * a.w + std::clamp(x + i, 0, a.w - 1)]; t[(size_t)y * a.w + x] = q; } for (int y = 0; y < a.h; y++) for (int x = 0; x < a.w; x++) { float q = 0; for (int i = -R; i <= R; i++) q += k[i + R] * t[(size_t)std::clamp(y + i, 0, a.h - 1) * a.w + x]; (*v)[(size_t)y * a.w + x] = q; } }
    vector<Edge> e(n); for (size_t i = 0; i < n; i++) { float d = xx[i] - yy[i], r = std::sqrt(d * d + 4 * xy[i] * xy[i]), a2 = .5f * std::atan2(2 * xy[i], d); e[i] = {-std::sin(a2), std::cos(a2), clampf(r / (xx[i] + yy[i] + .02f), 0, 1)}; } return e;
}
static Pic grow(const Pic& a, int f) {
    auto e = edges(a, .9f); Pic o; o.w = a.w * f; o.h = a.h * f; o.d.resize((size_t)o.w * o.h * 4);
    for (int Y = 0; Y < o.h; Y++) for (int X = 0; X < o.w; X++) { float sx = (X + .5f) / f - .5f, sy = (Y + .5f) / f - .5f; int x0 = (int)std::floor(sx), y0 = (int)std::floor(sy); const Edge& q = e[(size_t)std::clamp((int)(sy + .5f), 0, a.h - 1) * a.w + std::clamp((int)(sx + .5f), 0, a.w - 1)];
        // a long narrow window along the edge, a round one where there is none
        float along = 1 - .52f * q.sure, across = 1 + .10f * q.sure, s = 0, c[4] = {0, 0, 0, 0}, lo[4] = {9, 9, 9, 9}, hi[4] = {-9, -9, -9, -9}; for (int j = -2; j <= 3; j++) for (int i = -2; i <= 3; i++) { float dx = x0 + i - sx, dy = y0 + j - sy, u = (dx * q.x + dy * q.y) * along, v = (dy * q.x - dx * q.y) * across, w = cubic(std::sqrt(u * u + v * v)); if (w == 0) continue; const float* p = a.at(x0 + i, y0 + j); s += w; for (int k = 0; k < 4; k++) c[k] += w * p[k]; if (i >= 0 && i < 2 && j >= 0 && j < 2) for (int k = 0; k < 4; k++) lo[k] = std::min(lo[k], p[k]), hi[k] = std::max(hi[k], p[k]); }
        float* r = o.at(X, Y); for (int k = 0; k < 4; k++) { float m = (hi[k] - lo[k]) * .12f; r[k] = clampf(c[k] / s, lo[k] - m, hi[k] + m); } }
    return o;
}
static std::string job(IWICImagingFactory* wic, const vector<std::string>& a) {
    Image im = read(wic, a[0]); int f = stoi(a[2]); float ink = stof(a[3]); int keep = stoi(a[4]); bool cut = false; Pic s; s.w = im.w; s.h = im.h; s.d.resize(im.d.size()); for (size_t i = 0; i < im.d.size(); i += 4) { float al = im.d[i + 3] / 255.f; cut |= im.d[i + 3] < 255; for (int k = 0; k < 3; k++) s.d[i + k] = lin(im.d[i + k]) * al; s.d[i + 3] = al; }
    if (keep && im.h >= keep) return a[1].substr(a[1].find_last_of("/\\") + 1) + "\tlarge enough";
    Pic o = grow(s, f);
    for (int k = 0; k < 3; k++) { Pic d = shrink(o, f); for (size_t i = 0; i < d.d.size(); i++) d.d[i] = s.d[i] - d.d[i]; Pic g = grow(d, f); for (size_t i = 0; i < o.d.size(); i++) o.d[i] += g.d[i] * .8f; }
    if (ink > 0) for (int pass = 0; pass < 2; pass++) { // points beside a line move away from its middle: the line gets finer and its rim crisp
        vector<float> g((size_t)o.w * o.h); for (int y = 0; y < o.h; y++) for (int x = 0; x < o.w; x++) { float dx = lumi(o.at(x + 1, y)) - lumi(o.at(x - 1, y)), dy = lumi(o.at(x, y + 1)) - lumi(o.at(x, y - 1)); g[(size_t)y * o.w + x] = std::min(.35f, std::sqrt(dx * dx + dy * dy)); } auto G = [&](int x, int y) { return g[(size_t)std::clamp(y, 0, o.h - 1) * o.w + std::clamp(x, 0, o.w - 1)]; }; auto S = [&](int x, int y) { return (G(x, y) * 4 + 2 * (G(x + 1, y) + G(x - 1, y) + G(x, y + 1) + G(x, y - 1)) + G(x + 1, y + 1) + G(x - 1, y - 1) + G(x + 1, y - 1) + G(x - 1, y + 1)) / 16; };
        Pic n = o; for (int y = 0; y < o.h; y++) for (int x = 0; x < o.w; x++) { float dx = S(x + 1, y) - S(x - 1, y), dy = S(x, y + 1) - S(x, y - 1); if (std::fabs(dx) + std::fabs(dy) < .004f) continue; float k = ink * 5.5f, mx = clampf(dx * k, -.55f, .55f), my = clampf(dy * k, -.55f, .55f); float sx = x - mx, sy = y - my; int x0 = (int)std::floor(sx), y0 = (int)std::floor(sy); float u = sx - x0, v = sy - y0; float* r = n.at(x, y); for (int c = 0; c < 4; c++) r[c] = (o.at(x0, y0)[c] * (1 - u) + o.at(x0 + 1, y0)[c] * u) * (1 - v) + (o.at(x0, y0 + 1)[c] * (1 - u) + o.at(x0 + 1, y0 + 1)[c] * u) * v; } o = n; }
    Image r; r.w = o.w; r.h = o.h; r.d.resize(o.d.size()); for (size_t i = 0; i < o.d.size(); i += 4) { float al = clampf(o.d[i + 3], 0, 1); if (al < .004f) { r.d[i] = r.d[i + 1] = r.d[i + 2] = r.d[i + 3] = 0; continue; } for (int k = 0; k < 3; k++) r.d[i + k] = (u8)(back(std::max(0.f, o.d[i + k]) / al) + .5f); r.d[i + 3] = (u8)(al * 255 + .5f); }
    write(wic, a[1], r, cut); std::stringstream z; z << a[1].substr(a[1].find_last_of("/\\") + 1) << "\t" << r.w << "x" << r.h; return z.str();
}
int main(int argc, char** argv) {
    if (argc < 3) return 1; vector<vector<std::string>> jobs; std::ifstream f(argv[1]); std::string l, x; while (std::getline(f, l)) { std::stringstream ss(l); vector<std::string> a; while (std::getline(ss, x, '\t')) a.push_back(x); if (a.size() >= 5) jobs.push_back(a); }
    std::atomic<size_t> next{0}; std::mutex lock; int bad = 0; vector<std::thread> t; for (int i = 0; i < atoi(argv[2]); i++) t.emplace_back([&] { CoInitializeEx(0, COINIT_MULTITHREADED); Com<IWICImagingFactory> wic; ok(CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&wic)), "pictures"); while (true) { size_t j = next++; if (j >= jobs.size()) return; std::string s; bool good = true; try { s = job(wic.p, jobs[j]); } catch (std::exception& e) { s = "FAILED " + jobs[j][0] + ": " + e.what(); good = false; } std::lock_guard g(lock); bad += !good; printf("%s\n", s.c_str()); } });
    for (auto& q : t) q.join(); fprintf(stderr, "%zu pictures, %d failed\n", jobs.size(), bad); return bad ? 2 : 0;
}
