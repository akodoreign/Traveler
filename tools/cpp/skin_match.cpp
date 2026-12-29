// Finds the skin tone of a painted face, so that a body can wear the same skin.
//   skin_match JOBS.txt [threads]     lines (tab-separated):  NAME  FACE.mdl  SURFACE  PICTURE.png  srgb|linear  BODY.mdl  NECK_SURFACE
//   prints                            NAME  r g b (what the body's flat colour must be, plain light 0..1)  r g b (the face's tone)  found
// The cheeks and the nose say what this person's skin is; the tone is then taken from that skin near the neck. The
// shading painted into the points of both models is allowed for, so the two agree where they meet.
//   skin_match split IN.mdl SURFACE PICTURE.png srgb|linear OUT.mdl
//   Many outfits were made on a figure and still carry its painted throat and chest. This moves those triangles to a surface
//   of their own (the last one), which then gets the wearer's skin. Prints how many it moved (0: nothing written).
// Build: tools/cpp/build.bat
#include "png.h"
#include "mesh.h"
#include <mutex>

static float lin(float c) { return c <= .04045f ? c / 12.92f : std::pow((c + .055f) / 1.055f, 2.4f); }
static F3 lab(F3 c) {
    float x = (.4124f * c[0] + .3576f * c[1] + .1805f * c[2]) / .9505f, y = .2126f * c[0] + .7152f * c[1] + .0722f * c[2], z = (.0193f * c[0] + .1192f * c[1] + .9505f * c[2]) / 1.089f;
    auto f = [](float t) { return t > .008856f ? std::cbrt(t) : 7.787f * t + 16 / 116.f; };
    return {116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))};
}
struct Sample { F3 tone, shown, look; float h, front, area; };
static float median(vector<std::pair<float, float>>& v) {       // value, weight
    std::sort(v.begin(), v.end()); float all = 0, sum = 0; for (auto& p : v) all += p.second;
    for (auto& p : v) if ((sum += p.second) >= all / 2) return p.first;
    return 0;
}
template <class Pick> static F3 middle(const vector<Sample>& s, F3 Sample::*what, Pick pick) {
    F3 r{}; for (int c = 0; c < 3; c++) { vector<std::pair<float, float>> v; for (auto& q : s) if (float w = pick(q)) v.push_back({(q.*what)[c], w}); r[c] = v.empty() ? -1 : median(v); }
    return r;
}
static std::string job(IWICImagingFactory* f, const vector<std::string>& a) {
    Mesh m = load(a[1]); Image im = read(f, a[3]); bool srgb = a[4] == "srgb"; auto& idx = m.s.at(std::stoi(a[2])).idx;
    float lo = 1e9f, hi = -1e9f; for (auto i : idx) lo = std::min(lo, m.v[i].p.y), hi = std::max(hi, m.v[i].p.y);
    vector<Sample> s;
    static const float B[7][3] = {{.34f, .33f, .33f}, {.7f, .15f, .15f}, {.15f, .7f, .15f}, {.15f, .15f, .7f}, {.45f, .45f, .1f}, {.45f, .1f, .45f}, {.1f, .45f, .45f}};
    for (size_t t = 0; t < idx.size(); t += 3) {
        auto &p = m.v[idx[t]], &q = m.v[idx[t + 1]], &r = m.v[idx[t + 2]]; V3 n = cross(q.p - p.p, r.p - p.p); float area = len(n); if (area < 1e-9f) continue;
        for (auto& b : B) {
            Sample x; float u = p.uv[0] * b[0] + q.uv[0] * b[1] + r.uv[0] * b[2], v = p.uv[1] * b[0] + q.uv[1] * b[1] + r.uv[1] * b[2];
            uint8_t* c = im.at((int)std::floor(u * im.w), (int)std::floor(v * im.h));
            for (int k = 0; k < 3; k++) {
                x.tone[k] = srgb ? lin(c[k] / 255.f) : c[k] / 255.f;
                x.shown[k] = x.tone[k] * (p.c[k] * b[0] + q.c[k] * b[1] + r.c[k] * b[2]);
            }
            x.look = lab(x.tone); x.h = ((p.p.y * b[0] + q.p.y * b[1] + r.p.y * b[2]) - lo) / (hi - lo);
            x.front = unit(p.n + q.n + r.n).x; x.area = area; s.push_back(x);
        }
    }
    // Hair lies over and under most of a head: only skin-like colours may say what the skin is, and the commonest of them wins.
    auto warm = [](const F3& c) {                               // tinted grey hair and shaded hollows count little
        if (c[0] > 86 && c[1] > -1 && c[2] > 0 && c[2] < 14) return .5f;
        if (c[0] < 44 || c[1] < 4 || c[1] > 42 || c[2] < 5 || c[2] > 68) return 0.f;
        float chroma = std::sqrt(c[1] * c[1] + c[2] * c[2]), light = c[0] / 70; return clampf((chroma - 11) / 12, .04f, 1) * light * light * light;
    };
    std::unordered_map<int, float> votes; float all = 0;
    auto bin = [](const F3& c, int i, int j, int k) { return ((int)(c[0] / 6) + i) * 10000 + ((int)((c[1] + 60) / 5) + j) * 100 + (int)((c[2] + 60) / 5) + k; };
    for (auto& q : s) if (q.front > .1f && q.h < .75f) { all += q.area; votes[bin(q.look, 0, 0, 0)] += q.area * q.front * warm(q.look); }
    F3 skin{}; float best = 0;
    for (auto& q : s) if (q.front > .1f && q.h < .75f && warm(q.look) > 0) {
        float sum = 0; for (int i = -1; i < 2; i++) for (int j = -1; j < 2; j++) for (int k = -1; k < 2; k++) { auto it = votes.find(bin(q.look, i, j, k)); if (it != votes.end()) sum += it->second * (i || j || k ? .5f : 1); }
        if (sum > best) best = sum, skin = q.look;
    }
    float share = best / all;                                   // small: no living skin (a mask, a spirit): the caller leaves that body alone
    auto alike = [&](const Sample& q, float d) { float l = (q.look[0] - skin[0]) * .6f, x = q.look[1] - skin[1], y = q.look[2] - skin[2]; return l * l + x * x + y * y < d * d; };
    F3 tone{-1, -1, -1}; size_t found = 0;
    for (float d : {11.f, 18.f, 30.f}) {                        // low on the head counts most; all of the skin when there is little there
        auto pick = [&](const Sample& q) { return alike(q, d) ? q.area * (q.h < .3f ? 1.f : .12f) : 0.f; };
        found = 0; for (auto& q : s) found += pick(q) > 0;
        tone = middle(s, &Sample::shown, pick); if (found > 200) break;
    }
    Mesh b = load(a[5]); F3 shade{}; auto& neck = b.s.at(std::stoi(a[6])).idx;
    for (int k = 0; k < 3; k++) { double sum = 0; for (auto i : neck) sum += b.v[i].c[k]; shade[k] = (float)(sum / neck.size()); }
    char out[256]; snprintf(out, sizeof out, "%s\t%.4f %.4f %.4f\t%.4f %.4f %.4f\t%zu\t%.4f\n", a[0].c_str(), clampf(tone[0] / shade[0], 0, 1), clampf(tone[1] / shade[1], 0, 1),
        clampf(tone[2] / shade[2], 0, 1), tone[0], tone[1], tone[2], found, share);
    return out;
}
static int split(IWICImagingFactory* f, char** a) {
    Mesh m = load(a[0]); int at = std::stoi(a[1]); Image im = read(f, a[2]); bool srgb = std::string(a[3]) == "srgb";
    uint32_t n; auto id = weld(m.v, n); auto idx = m.s.at(at).idx; size_t T = idx.size() / 3;
    vector<F3> look(T); vector<V3> mid(T), face(T); vector<float> area(T);
    for (size_t t = 0; t < T; t++) {
        auto &p = m.v[idx[t * 3]], &q = m.v[idx[t * 3 + 1]], &r = m.v[idx[t * 3 + 2]]; mid[t] = (p.p + q.p + r.p) * (1 / 3.f); face[t] = unit(p.n + q.n + r.n); area[t] = len(cross(q.p - p.p, r.p - p.p));
        F3 c{}; for (int i = 0; i < 4; i++) {
            float b[3] = {i == 1 ? .6f : i ? .2f : 1 / 3.f, i == 2 ? .6f : i ? .2f : 1 / 3.f, i == 3 ? .6f : i ? .2f : 1 / 3.f};
            uint8_t* x = im.at((int)std::floor((p.uv[0] * b[0] + q.uv[0] * b[1] + r.uv[0] * b[2]) * im.w), (int)std::floor((p.uv[1] * b[0] + q.uv[1] * b[1] + r.uv[1] * b[2]) * im.h));
            for (int k = 0; k < 3; k++) c[k] += (srgb ? lin(x[k] / 255.f) : x[k] / 255.f) / 4;
        }
        look[t] = lab(c);
    }
    auto warm = [](const F3& c) { return c[0] > 36 && c[0] < 93 && c[1] > 1.5f && c[1] < 34 && c[2] > 3 && c[2] < 44; };
    // the front of the throat, close to its middle, is where the figure's skin shows if there is any
    vector<Sample> s; float seen = 0, all = 0;
    for (size_t t = 0; t < T; t++) {
        float x = mid[t].x - 1, z = mid[t].z, r = std::sqrt(x * x + z * z);
        if (mid[t].y < 90 || mid[t].y > 100 || r > 5 || face[t].x < .35f) continue;
        all += area[t]; if (!warm(look[t])) continue;
        seen += area[t]; Sample q; q.look = look[t]; q.area = area[t]; s.push_back(q);
    }
    if (s.size() < 12 || seen < .25f * all) { printf("0\tno skin at the throat (%.2f)\n", all ? seen / all : 0); return 0; }
    F3 skin = middle(s, &Sample::look, [](const Sample& q) { return q.area; });
    vector<vector<uint32_t>> of(n); for (size_t i = 0; i < idx.size(); i++) of[id[idx[i]]].push_back((uint32_t)(i / 3));
    auto alike = [&](size_t t) {                                // its shaded side is skin too: lightness counts little
        float l = (look[t][0] - skin[0]) * .45f, x = look[t][1] - skin[1], y = look[t][2] - skin[2];
        return l * l + x * x + y * y < 13 * 13 && mid[t].y > 72 && std::fabs(mid[t].z) < 8;
    };
    vector<char> mine(T); vector<uint32_t> todo;
    for (uint32_t t = 0; t < T; t++) { float x = mid[t].x - 1, z = mid[t].z; if (mid[t].y > 90 && mid[t].y < 100 && x * x + z * z < 25 && face[t].x > .2f && alike(t)) mine[t] = 1, todo.push_back(t); }
    while (todo.size()) { uint32_t t = todo.back(); todo.pop_back(); for (int k = 0; k < 3; k++) for (auto o : of[id[idx[t * 3 + k]]]) if (!mine[o] && alike(o)) mine[o] = 1, todo.push_back(o); }
    for (int turn = 0; turn < 3; turn++) for (size_t t = 0; t < T; t++) {   // single specks go with their surroundings
        int with = 0, count = 0; for (int k = 0; k < 3; k++) for (auto o : of[id[idx[t * 3 + k]]]) if (o != t) count++, with += mine[o];
        if (count && with > count * .72f && mid[t].y > 72) mine[t] = 1; else if (count && with < count * .28f) mine[t] = 0;
    }
    Surface keep, own; for (size_t t = 0; t < T; t++) for (int k = 0; k < 3; k++) (mine[t] ? own : keep).idx.push_back(idx[t * 3 + k]);
    if (own.idx.size() < 60) { printf("0\ttoo little\n"); return 0; }
    m.s[at] = keep; m.s.push_back(own); save(m, a[4], nullptr);
    printf("%zu\t%.0f %.0f %.0f\n", own.idx.size() / 3, skin[0], skin[1], skin[2]); return 0;
}
int main(int argc, char** argv) {
    if (argc == 7 && std::string(argv[1]) == "split") try {
        CoInitializeEx(0, COINIT_MULTITHREADED); IWICImagingFactory* f; ok(CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&f)), "imaging"); return split(f, argv + 2);
    } catch (std::exception& e) { fprintf(stderr, "%s\n", e.what()); return 2; }
    if (argc < 2) return 1;
    vector<vector<std::string>> jobs; std::ifstream in(argv[1]); std::string line;
    while (std::getline(in, line)) { vector<std::string> a; std::stringstream ss(line); std::string x; while (std::getline(ss, x, '\t')) a.push_back(x); if (a.size() > 6) jobs.push_back(a); }
    std::atomic<size_t> next{0}; std::atomic<int> bad{0}; std::mutex talk; vector<std::thread> pool;
    for (int t = 0; t < (argc > 2 ? std::stoi(argv[2]) : 8); t++) pool.emplace_back([&] {
        CoInitializeEx(0, COINIT_MULTITHREADED);
        { Com<IWICImagingFactory> f; ok(CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&f)), "imaging");
          for (size_t i; (i = next++) < jobs.size();) try { auto r = job(f.p, jobs[i]); std::lock_guard<std::mutex> g(talk); fputs(r.c_str(), stdout); }
              catch (std::exception& e) { bad++; std::lock_guard<std::mutex> g(talk); fprintf(stderr, "%s: %s\n", jobs[i][0].c_str(), e.what()); } }
        CoUninitialize();
    });
    for (auto& t : pool) t.join();
    return bad ? 2 : 0;
}
