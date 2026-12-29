// The creature forge: makes the game's beasts, oni, goblins and ghosts anew from their old models.
//   creature_forge JOBS.txt [threads]
// Jobs (tools/creature_forge.py writes them), one block each:
//   creature NAME ... end   a rounder, denser body; its picture painted again at 2048 with real matter (skin, fur, scales ...),
//                           relief, shine, shade and glow
//   cluster IN.mdl PICTURE.png K OUT.mdl    the K main colours of a creature, painted on its points (to name its matters)
//   draw OUT.png W H COLS / view ... / end  pictures without the game
// A creature is about 80 units tall. Build: tools/cpp/build.bat
#include "creature.h"
#include "creature_paint.h"
#include "creature_sculpt.h"

static int THREADS = 4;

// ---------------------------------------------------------------- the body
static uint64_t pairKey(uint32_t a, uint32_t b) { return a < b ? (uint64_t)a << 32 | b : (uint64_t)b << 32 | a; }
struct Body {
    Mesh m; uint32_t n = 0; vector<uint32_t> id; vector<vector<uint32_t>> near_; vector<V3> at, nrm; vector<float> thick;
    // Every point once for each place and picture coordinate.
    void merge() {
        uint32_t k; auto q = weld(m.v, k); std::unordered_map<uint64_t, uint32_t> seen; vector<Vert> v; vector<uint32_t> to(m.v.size());
        std::unordered_map<Key, uint32_t, KeyHash> had; for (size_t i = 0; i < m.v.size(); i++) { Key key{q[i], (uint32_t)std::lround(m.v[i].uv[0] * 32768), (uint32_t)std::lround(m.v[i].uv[1] * 32768)}; auto r = had.try_emplace(key, (uint32_t)v.size()); if (r.second) v.push_back(m.v[i]); to[i] = r.first->second; }
        m.v.swap(v); for (auto& s : m.s) { vector<uint32_t> o; for (size_t i = 0; i < s.idx.size(); i += 3) { uint32_t a = to[s.idx[i]], b = to[s.idx[i + 1]], c = to[s.idx[i + 2]]; if (a != b && b != c && a != c) o.insert(o.end(), {a, b, c}); } s.idx.swap(o); }
        link();
    }
    void link() {
        id = weld(m.v, n); near_.assign(n, {}); at.assign(n, {}); for (size_t i = 0; i < m.v.size(); i++) at[id[i]] = m.v[i].p;
        for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) for (int k = 0; k < 3; k++) { uint32_t a = id[s.idx[i + k]], b = id[s.idx[i + (k + 1) % 3]]; if (a != b) { near_[a].push_back(b); near_[b].push_back(a); } }
        for (auto& l : near_) { std::sort(l.begin(), l.end()); l.erase(std::unique(l.begin(), l.end()), l.end()); }
        normals();
    }
    void normals() {
        nrm.assign(n, {}); for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) { uint32_t a = id[s.idx[i]], b = id[s.idx[i + 1]], c = id[s.idx[i + 2]]; V3 f = unit(cross(at[b] - at[a], at[c] - at[a]), {0, 0, 0}); uint32_t t[3] = {a, b, c};
            for (int k = 0; k < 3; k++) { V3 x = unit(at[t[(k + 1) % 3]] - at[t[k]]), y = unit(at[t[(k + 2) % 3]] - at[t[k]]); nrm[t[k]] = nrm[t[k]] + f * std::acos(clampf(dot(x, y), -1, 1)); } }
        for (size_t i = 0; i < n; i++) nrm[i] = unit(nrm[i]);
        for (size_t i = 0; i < m.v.size(); i++) m.v[i].n = nrm[id[i]], m.v[i].p = at[id[i]];
    }
    // how thick the body is under every point
    void measure() { thick.assign(n, 1e9f); Bvh bvh(m); parallel((int)n, 4, [&](int i) { thick[i] = std::max(0.f, bvh.hit(at[i] - nrm[i] * .02f, nrm[i] * -1.f, 1e6f, nullptr)); if (thick[i] > 1e5f) thick[i] = 0; }); }
    void smooth(float amount, int turns) { measure(); const auto was = at; for (int t = 0; t < turns * 2; t++) { float l = t & 1 ? -amount * 1.04f : amount; auto o = at; for (uint32_t i = 0; i < n; i++) if (near_[i].size() > 2) { V3 c; for (auto j : near_[i]) c = c + o[j]; at[i] = o[i] + (c * (1.f / near_[i].size()) - o[i]) * l; } } for (uint32_t i = 0; i < n; i++) { V3 d = at[i] - was[i]; float l = len(d), most = .10f * thick[i]; if (l > most) at[i] = was[i] + d * (most / l); } normals(); }
    static Vert between(const Vert& a, const Vert& b) {
        Vert r; r.p = (a.p + b.p) * .5f; V3 d = b.p - a.p; float dd = dot(d, d); V3 s = a.n + b.n, bent = dd > 1e-12f ? unit(s - d * (dot(d, s) / dd), unit(s, a.n)) : unit(s, a.n); r.n = unit(s * .25f + bent * .5f, a.n);
        for (int k = 0; k < 4; k++) r.uv[k] = (a.uv[k] + b.uv[k]) * .5f; for (int k = 0; k < 3; k++) r.c[k] = (a.c[k] + b.c[k]) * .5f;
        std::array<std::pair<int, float>, 8> all; int n = 0; for (auto* v : {&a, &b}) for (auto& w : v->w) if (w.second > 0) { int k = 0; while (k < n && all[k].first != w.first) k++; if (k == n) all[n++] = {w.first, 0.f}; all[k].second += w.second * .5f; }
        std::sort(all.begin(), all.begin() + n, [](auto& x, auto& y) { return x.second != y.second ? x.second > y.second : x.first < y.first; }); float sum = 0; n = std::min(n, 4); for (int k = 0; k < n; k++) sum += all[k].second; for (int k = 0; k < n; k++) r.w[k] = {all[k].first, all[k].second / sum}; return r;
    }
    // New points on the curve between the old ones, on every edge longer than `longest`.
    void refine(float longest) {
        measure();
        std::unordered_map<uint64_t, V3> cut; for (uint32_t a = 0; a < n; a++) for (auto b : near_[a]) if (a < b) { V3 d = at[b] - at[a]; float l = len(d); if (l < longest) continue; V3 s = nrm[a] * dot(d, nrm[a]) - nrm[b] * dot(d, nrm[b]); s = s * -.125f; float most = std::min(l * .16f, .05f * std::min(thick[a], thick[b])); if (dot(nrm[a], nrm[b]) < -.1f) s = {}; else if (len(s) > most) s = s * (most / len(s)); cut[pairKey(a, b)] = s; }
        std::unordered_map<uint64_t, uint32_t> made; for (auto& s : m.s) { vector<uint32_t> out;
            auto half = [&](uint32_t a, uint32_t b) { auto r = made.try_emplace(pairKey(a, b), (uint32_t)m.v.size()); if (r.second) { bool turn = id[a] > id[b]; Vert x = turn ? between(m.v[b], m.v[a]) : between(m.v[a], m.v[b]); x.p = (at[std::min(id[a], id[b])] + at[std::max(id[a], id[b])]) * .5f + cut[pairKey(id[a], id[b])]; m.v.push_back(x); } return r.first->second; };
            for (size_t i = 0; i < s.idx.size(); i += 3) { uint32_t v[3] = {s.idx[i], s.idx[i + 1], s.idx[i + 2]}, e[3]; int with = 0; bool is[3]; for (int k = 0; k < 3; k++) { is[k] = cut.count(pairKey(id[v[k]], id[v[(k + 1) % 3]])) > 0; with += is[k]; if (is[k]) e[k] = half(v[k], v[(k + 1) % 3]); }
                auto add = [&](uint32_t a, uint32_t b, uint32_t c) { out.insert(out.end(), {a, b, c}); };
                if (!with) { add(v[0], v[1], v[2]); continue; } if (with == 3) { add(v[0], e[0], e[2]); add(e[0], v[1], e[1]); add(e[2], e[1], v[2]); add(e[0], e[1], e[2]); continue; }
                if (with == 1) { int k = is[0] ? 0 : is[1] ? 1 : 2; add(v[k], e[k], v[(k + 2) % 3]); add(e[k], v[(k + 1) % 3], v[(k + 2) % 3]); continue; }
                int k = !is[2] ? 0 : !is[0] ? 1 : 2; uint32_t a = v[k], b = v[(k + 1) % 3], c = v[(k + 2) % 3], ab = e[k], bc = e[(k + 1) % 3]; add(ab, b, bc); if (len(m.v[ab].p - m.v[c].p) < len(m.v[a].p - m.v[bc].p)) { add(a, ab, c); add(ab, bc, c); } else { add(a, ab, bc); add(a, bc, c); } }
            s.idx.swap(out); }
        link();
    }
    size_t faces() const { size_t c = 0; for (auto& s : m.s) c += s.idx.size() / 3; return c; }
};

// ---------------------------------------------------------------- pictures as numbers
struct Pix { int w = 0, h = 0; vector<V3> d; V3& at(int x, int y) { return d[(size_t)std::clamp(y, 0, h - 1) * w + std::clamp(x, 0, w - 1)]; } const V3& at(int x, int y) const { return d[(size_t)std::clamp(y, 0, h - 1) * w + std::clamp(x, 0, w - 1)]; } };
static Pix linear(const Image& im) { Pix p; p.w = im.w; p.h = im.h; p.d.resize((size_t)im.w * im.h); for (size_t i = 0; i < p.d.size(); i++) p.d[i] = {toLin(im.d[i * 4] / 255.f), toLin(im.d[i * 4 + 1] / 255.f), toLin(im.d[i * 4 + 2] / 255.f)}; return p; }
static V3 cubic(const Pix& p, float u, float v) {
    float x = u * p.w - .5f, y = v * p.h - .5f; int i = (int)std::floor(x), j = (int)std::floor(y); float fx = x - i, fy = y - j; auto w = [](float t, float* o) { o[0] = ((-.5f * t + 1) * t - .5f) * t; o[1] = (1.5f * t - 2.5f) * t * t + 1; o[2] = ((-1.5f * t + 2) * t + .5f) * t; o[3] = (.5f * t - .5f) * t * t; };
    float a[4], b[4]; w(fx, a); w(fy, b); V3 r, lo{9, 9, 9}, hi{}; for (int k = 0; k < 4; k++) for (int l = 0; l < 4; l++) { V3 c = p.at(i - 1 + l, j - 1 + k); r = r + c * (a[l] * b[k]); if (k % 3 && l % 3) { lo = {std::min(lo.x, c.x), std::min(lo.y, c.y), std::min(lo.z, c.z)}; hi = {std::max(hi.x, c.x), std::max(hi.y, c.y), std::max(hi.z, c.z)}; } }
    return {clampf(r.x, lo.x * .9f, hi.x * 1.1f), clampf(r.y, lo.y * .9f, hi.y * 1.1f), clampf(r.z, lo.z * .9f, hi.z * 1.1f)};
}
static V3 bilinear(const Pix& p, float u, float v) { float x = u * p.w - .5f, y = v * p.h - .5f; int i = (int)std::floor(x), j = (int)std::floor(y); float a = x - i, b = y - j; return mix3(mix3(p.at(i, j), p.at(i + 1, j), a), mix3(p.at(i, j + 1), p.at(i + 1, j + 1), a), b); }
static void blur(vector<float>& d, int w, int h, float sigma) {      // three box runs
    int r = std::max(1, (int)std::lround(sigma * .95f)); vector<float> t(d.size());
    for (int turn = 0; turn < 3; turn++) { for (int y = 0; y < h; y++) { float s = 0; auto g = [&](int x) { return d[(size_t)y * w + std::clamp(x, 0, w - 1)]; }; for (int x = -r; x <= r; x++) s += g(x); for (int x = 0; x < w; x++) { t[(size_t)y * w + x] = s / (2 * r + 1); s += g(x + r + 1) - g(x - r); } }
        for (int x = 0; x < w; x++) { float s = 0; auto g = [&](int y) { return t[(size_t)std::clamp(y, 0, h - 1) * w + x]; }; for (int y = -r; y <= r; y++) s += g(y); for (int y = 0; y < h; y++) { d[(size_t)y * w + x] = s / (2 * r + 1); s += g(y + r + 1) - g(y - r); } } }
}
static void clean(Pix& p) {                                 // single wrong points at the pieces' borders
    Pix o = p; for (int y = 0; y < p.h; y++) for (int x = 0; x < p.w; x++) { float l[9]; int k = 0; for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) l[k++] = lum(o.at(x + i, y + j)); float me = l[4]; std::sort(l, l + 9); if (me > l[7] * 1.35f + .004f || me < l[1] * .6f - .002f) { for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) if (lum(o.at(x + i, y + j)) == l[4]) p.at(x, y) = o.at(x + i, y + j); } }
}

struct Texel { int tri = -1; float b = 0, c = 0; };
static vector<Texel> layOut(const Mesh& m, int T, vector<std::array<uint32_t, 3>>& tri) {
    tri.clear(); for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) tri.push_back({s.idx[i], s.idx[i + 1], s.idx[i + 2]});
    vector<Texel> o((size_t)T * T); vector<float> best((size_t)T * T, -9);
    for (int t = 0; t < (int)tri.size(); t++) { float x[3], y[3]; for (int k = 0; k < 3; k++) x[k] = m.v[tri[t][k]].uv[0] * T - .5f, y[k] = m.v[tri[t][k]].uv[1] * T - .5f; float det = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]); if (std::fabs(det) < 1e-9f) continue;
        for (int j = std::max(0, (int)std::floor(std::min({y[0], y[1], y[2]}) - .7f)); j <= std::min(T - 1, (int)std::ceil(std::max({y[0], y[1], y[2]}) + .7f)); j++) for (int i = std::max(0, (int)std::floor(std::min({x[0], x[1], x[2]}) - .7f)); i <= std::min(T - 1, (int)std::ceil(std::max({x[0], x[1], x[2]}) + .7f)); i++) {
            float b = ((i - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (j - y[0])) / det, c = ((x[1] - x[0]) * (j - y[0]) - (i - x[0]) * (y[1] - y[0])) / det, in = std::min({b, c, 1 - b - c}); size_t q = (size_t)j * T + i;
            if (in > best[q]) { float e = in * std::sqrt(std::fabs(det)); if (in > -1e-5f || e > -.9f) { best[q] = in; o[q] = {t, clampf(b, -.5f, 1.5f), clampf(c, -.5f, 1.5f)}; } } } }
    return o;
}

// ---------------------------------------------------------------- one creature
struct Eye { V3 p; float r; V3 col; float glow, slit, lids; };
struct Recipe { std::string name, in, pic, outMdl, outCol, outNrm, outOrm, debug, sculpt; vector<Matter> mats; vector<Eye> eyes; V3 from; float down = .6f, detail = 1, mid = .55f, sat = 1.3f, contrast = 1.12f, relief = 1, longest = .8f, even = .4f; int size = 2048; bool noTex = false; vector<Glow> glows; };

static void forge(Recipe r, IWICImagingFactory* f) {
    Body b; Pix pic; bool own = !r.sculpt.empty();
    if (own) { b.m = sculpted(r.sculpt, r.in, THREADS); } else { b.m = load(r.in); Image im = read(f, r.pic); pic = linear(im); clean(pic); }
    size_t was = b.faces(); b.merge(); if (!own) { b.smooth(.32f, 2); } if (!own) { b.refine(r.longest); if (b.faces() < 60000) b.refine(r.longest * .9f); }
    Mesh& m = b.m; const uint32_t N = b.n; const float k = r.detail;
    // how the hair lies: away from the head and down
    vector<V3> flow(N); for (uint32_t i = 0; i < N; i++) { V3 d = unit(b.at[i] - r.from) + V3{0, -r.down, 0}; d = d - b.nrm[i] * dot(d, b.nrm[i]); flow[i] = unit(d + V3{.001f, 0, .002f}); }
    for (int t = 0; t < 14; t++) { auto o = flow; for (uint32_t i = 0; i < N; i++) { V3 s = o[i]; for (auto j : b.near_[i]) s = s + o[j]; s = s - b.nrm[i] * dot(s, b.nrm[i]); flow[i] = unit(s, o[i]); } }
    // what everything is made of
    vector<V3> tone(N), raw(N); { vector<int> c(N); for (size_t i = 0; i < m.v.size(); i++) { V3 x = own ? V3{m.v[i].c[0], m.v[i].c[1], m.v[i].c[2]} : bilinear(pic, m.v[i].uv[0], m.v[i].uv[1]); tone[b.id[i]] = tone[b.id[i]] + x; c[b.id[i]]++; } for (uint32_t i = 0; i < N; i++) tone[i] = tone[i] * (1.f / std::max(1, c[i])); raw = tone; for (int t = 0; t < 2; t++) { auto o = tone; for (uint32_t i = 0; i < N; i++) { V3 s = o[i]; for (auto j : b.near_[i]) s = s + o[j]; tone[i] = s * (1.f / (1 + b.near_[i].size())); } } }
    const int M = (int)r.mats.size(); vector<float> share((size_t)N * M);
    vector<int> bone(N); for (size_t i = 0; i < m.v.size(); i++) { int q = 0; for (int z = 1; z < 4; z++) if (m.v[i].w[z].second > m.v[i].w[q].second) q = z; bone[b.id[i]] = m.v[i].w[q].first; }
    for (uint32_t i = 0; i < N; i++) { V3 lab = toLab(tone[i]); float best = 1e9f; vector<float> d(M); for (int j = 0; j < M; j++) { auto& q = r.mats[j]; float near1 = 1e9f; for (auto& a : q.labs) { V3 e = lab - a; e.x *= .55f; near1 = std::min(near1, dot(e, e)); } { float a = q.pull(b.at[i]); d[j] = q.only ? 60 - 70 * a : near1 * 400 - q.bias - 8 * a; } if (!q.inside(b.at[i], bone[i] < (int)m.bones.size() ? m.bones[bone[i]] : "")) d[j] = 60; best = std::min(best, d[j]); } float s = 0; for (int j = 0; j < M; j++) s += share[(size_t)i * M + j] = std::exp(-(d[j] - best) * 2.2f); for (int j = 0; j < M; j++) share[(size_t)i * M + j] /= s; }
    if (own) for (size_t i = 0; i < m.v.size(); i++) { int s = (int)std::lround(m.v[i].uv[2]); for (int j = 0; j < M; j++) share[(size_t)b.id[i] * M + j] = r.mats[j].slot == s ? 1.f : 0.f; }
    for (int t = 0; t < (own ? 1 : 4); t++) { auto o = share; for (uint32_t i = 0; i < N; i++) for (int j = 0; j < M; j++) { float s = o[(size_t)i * M + j] * 2, c = 2; for (auto q : b.near_[i]) s += o[(size_t)q * M + j], c++; share[(size_t)i * M + j] = s / c; } }
    for (uint32_t i = 0; i < N; i++) { float s = 0; for (int j = 0; j < M; j++) { float& w = share[(size_t)i * M + j]; w = w * w * w; s += w; } for (int j = 0; j < M; j++) share[(size_t)i * M + j] /= std::max(s, 1e-9f); }
    // brightness: the middle tone lifted to where it can be read, deeper colours
    float mid = .5f; { vector<float> l(N); for (uint32_t i = 0; i < N; i++) l[i] = toLab(tone[i]).x; std::nth_element(l.begin(), l.begin() + N / 2, l.end()); mid = l[N / 2]; }
    if (own) mid = .5f;                                     // (clay has its colours already)
    auto grade = [&](V3 c) { V3 l = toLab(c); float up = r.mid - mid; l.x = clampf(r.mid + (l.x - mid) * r.contrast - (up > 0 ? up * .15f * stepf(mid, 0, l.x) : 0), .03f, .97f); float s = r.sat * (up > 0 ? 1 + up * .8f : 1); l.y *= s; l.z *= s; return fromLab(l); };
    // scattered scales, tufts, warts ... one layer a matter
    vector<Scatter> scat(M); std::mt19937 rng(7); auto draw = [&] { return rng() / 4294967296.f; };
    for (int j = 0; j < M; j++) { auto& q = r.mats[j]; float gap = q.gap() * k; if (gap <= 0) continue; vector<Seed> got; std::unordered_map<int64_t, vector<int>> g; float cell = gap; auto ij = [&](float v) { return (int)std::floor(v / cell); };
        size_t t = 0; for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3, t++) { uint32_t a = s.idx[i], c = s.idx[i + 1], d = s.idx[i + 2]; float w = (share[(size_t)b.id[a] * M + j] + share[(size_t)b.id[c] * M + j] + share[(size_t)b.id[d] * M + j]) / 3; if (w < .15f) continue; float area = len(cross(m.v[c].p - m.v[a].p, m.v[d].p - m.v[a].p)) * .5f, want = area / (gap * gap) * 9; int tries = (int)want + (draw() < want - (int)want);
            for (int z = 0; z < tries; z++) { float u = draw(), v = draw(); if (u + v > 1) u = 1 - u, v = 1 - v; Seed e; e.p = m.v[a].p + (m.v[c].p - m.v[a].p) * u + (m.v[d].p - m.v[a].p) * v; e.n = unit(m.v[a].n * (1 - u - v) + m.v[c].n * u + m.v[d].n * v); bool ok = true;
                for (int x = -1; x < 2 && ok; x++) for (int y = -1; y < 2 && ok; y++) for (int l = -1; l < 2 && ok; l++) { auto it = g.find(Scatter::key(ij(e.p.x) + x, ij(e.p.y) + y, ij(e.p.z) + l)); if (it != g.end()) for (int o : it->second) { V3 h = got[o].p - e.p; if (dot(h, h) < gap * gap && dot(got[o].n, e.n) > 0) { ok = false; break; } } } if (!ok) continue;
                e.d = unit(flow[b.id[a]] * (1 - u - v) + flow[b.id[c]] * u + flow[b.id[d]] * v); e.rnd = draw(); e.t = {a, c, d}; e.u = u; e.v = v; float turn = (draw() - .5f) * q.wild(); e.d = unit(e.d - e.n * dot(e.d, e.n)); V3 side = cross(e.n, e.d); e.d = unit(e.d * std::cos(turn) + side * std::sin(turn)); e.c = cross(e.n, e.d);
                V3 raw1 = own ? V3{m.v[a].c[0], m.v[a].c[1], m.v[a].c[2]} : bilinear(pic, m.v[a].uv[0] * (1 - u - v) + m.v[c].uv[0] * u + m.v[d].uv[0] * v, m.v[a].uv[1] * (1 - u - v) + m.v[c].uv[1] * u + m.v[d].uv[1] * v); e.col = q.colour(grade(raw1)); g[Scatter::key(ij(e.p.x), ij(e.p.y), ij(e.p.z))].push_back((int)got.size()); got.push_back(e); } }
        scat[j].s.swap(got); scat[j].place(q.reach() * k); }
    // relief hidden in the old picture: dark lines are hollows
    vector<float> old; int ow = pic.w, oh = pic.h; if (!own) { old.resize(pic.d.size()); for (size_t i = 0; i < old.size(); i++) old[i] = std::log(lum(pic.d[i]) + .012f); auto wide = old; blur(old, ow, oh, 1.1f); blur(wide, ow, oh, ow / 90.f); for (size_t i = 0; i < old.size(); i++) old[i] = clampf(old[i] - wide[i], -1.3f, 1.0f); }
    auto oldAt = [&](float u, float v) { if (own) return 0.f; float x = u * ow - .5f, y = v * oh - .5f; int i = (int)std::floor(x), j = (int)std::floor(y); float a = x - i, c = y - j; auto g = [&](int p, int q) { return old[(size_t)std::clamp(q, 0, oh - 1) * ow + std::clamp(p, 0, ow - 1)]; }; return mixf(mixf(g(i, j), g(i + 1, j), a), mixf(g(i, j + 1), g(i + 1, j + 1), a), c); };
    vector<float> curve(N); for (uint32_t i = 0; i < N; i++) if (!b.near_[i].empty()) { V3 c; float l = 0; for (auto j : b.near_[i]) c = c + b.at[j], l += len(b.at[j] - b.at[i]); float z = (float)b.near_[i].size(); curve[i] = dot(b.nrm[i], b.at[i] - c * (1 / z)) / std::max(l / z, 1e-4f); } for (int t = 0; t < 2; t++) { auto o = curve; for (uint32_t i = 0; i < N; i++) { float s = o[i]; for (auto j : b.near_[i]) s += o[j]; curve[i] = s / (1 + b.near_[i].size()); } }
    const int T = r.size; vector<std::array<uint32_t, 3>> tri; auto lay = layOut(m, T, tri); size_t TT = (size_t)T * T; vector<float> H(TT), rough(TT), metal(TT), glow(TT); vector<V3> col(TT);
    auto surf = [&](const Texel& x, Surf& s) { auto& t = tri[x.tri]; float w[3] = {1 - x.b - x.c, x.b, x.c}; s.p = {}; s.n = {}; s.d = {}; s.curve = 0; float u = 0, v = 0; for (int z = 0; z < 3; z++) { auto& q = m.v[t[z]]; uint32_t i = b.id[t[z]]; s.p = s.p + q.p * w[z]; s.n = s.n + q.n * w[z]; s.d = s.d + flow[i] * w[z]; s.curve += curve[i] * w[z]; u += q.uv[0] * w[z]; v += q.uv[1] * w[z]; } s.n = unit(s.n); s.d = unit(s.d - s.n * dot(s.d, s.n)); s.c = cross(s.n, s.d); s.u = u; s.v = v; };
    parallel(T, THREADS, [&](int y) { for (int x = 0; x < T; x++) { size_t q = (size_t)y * T + x; const Texel& e = lay[q]; if (e.tri < 0) continue; Surf s; auto& t = tri[e.tri];
        // four looks inside every picture point: borders of scales and tufts stay smooth
        Paint sum; { auto &A = m.v[t[0]], &B = m.v[t[1]], &D = m.v[t[2]]; float u1 = (B.uv[0] - A.uv[0]) * T, v1 = (B.uv[1] - A.uv[1]) * T, u2 = (D.uv[0] - A.uv[0]) * T, v2 = (D.uv[1] - A.uv[1]) * T, det = u1 * v2 - u2 * v1; if (std::fabs(det) < 1e-9f) det = 1e9f; float whole = 0;
        for (int look = 0; look < 4; look++) { float du = look & 1 ? .25f : -.25f, dv = look & 2 ? .25f : -.25f; Texel f2 = e; f2.b += (du * v2 - u2 * dv) / det; f2.c += (u1 * dv - du * v1) / det; surf(f2, s); float w[3] = {1 - f2.b - f2.c, f2.b, f2.c};
        float o = oldAt(s.u, s.v); V3 c; int slot = -1; if (own) { Clay q = CLAY(s.p); c = q.col; slot = q.slot; } else { c = cubic(pic, s.u, s.v); V3 soft = bilinear(pic, s.u, s.v); c = c + (c - soft) * .8f; c = {std::max(c.x, .001f), std::max(c.y, .001f), std::max(c.z, .001f)}; }
        V3 g = grade(c * std::exp(-o * r.even)); s.old = o; for (int j = 0; j < M; j++) { float a = 0; if (own) a = j == slot; else for (int z = 0; z < 3; z++) a += share[(size_t)b.id[t[z]] * M + j] * w[z]; if (a < .04f) continue; a = clampf(a, 0, 1); a = a * a * (3 - 2 * a); Paint p = r.mats[j].paint(s, r.mats[j].colour(g), scat[j], k); sum.h += p.h * a; sum.col = sum.col + p.col * a; sum.rough += p.rough * a; sum.metal += p.metal * a; sum.glow += p.glow * a; whole += a; } }
        if (whole > 0) { float z = 1 / whole; sum.h *= z; sum.col = sum.col * z; sum.rough *= z; sum.metal *= z; sum.glow *= z; } surf(e, s); }
        for (auto& l : r.glows) l.paint(s, sum, k);
        for (auto& i : r.eyes) { V3 d = s.p - i.p; float l = len(d) / i.r; if (l > 1.45f) continue; V3 up{0, 1, 0}; float yy = dot(d, up) / i.r, xx = std::sqrt(std::max(0.f, l * l - yy * yy)); float sh = i.lids < 1 ? std::max(l, std::fabs(yy) / (i.lids * std::max(0.f, 1 - xx * xx) + .03f)) : l; float in = 1 - stepf(.86f, 1.0f, sh), rim = stepf(.8f, 1.02f, sh) * (1 - stepf(1.05f, 1.45f, l));
            float pupil = i.slit < 0 ? 0 : i.slit > 0 ? 1 - stepf(.7f, 1.f, std::sqrt(xx * xx * 14 + yy * yy * 1.7f)) : 1 - stepf(.30f, .40f, l); float fibre = .8f + .25f * noise({std::atan2(yy, xx) * 7, l * 2, 3}); V3 iris = mix3(i.col * 1.25f, i.col * .35f, stepf(.35f, .95f, l)) * fibre; V3 e2 = mix3(iris, {.004f, .003f, .003f}, pupil); float spark = i.slit < 0 ? 1 - stepf(0.f, .8f, l) : 1 - stepf(.1f, .2f, std::hypot(xx - .32f, yy - .36f)); e2 = mix3(e2, {1, 1, 1}, spark * .9f);
            sum.col = mix3(mix3(sum.col, sum.col * .16f, rim * .85f), e2, in); sum.rough = mixf(sum.rough, .08f, in); sum.metal *= 1 - in; sum.h = mixf(sum.h, .35f * i.r * (1 - l * l), in) - rim * .12f * i.r; sum.glow = mixf(sum.glow, i.glow * (1 - pupil) * (1 - .6f * l), in); }
        H[q] = sum.h * r.relief; col[q] = sum.col; rough[q] = sum.rough; metal[q] = sum.metal; glow[q] = sum.glow; } });
    // the broad part of the relief goes into the body itself, the fine part into the relief picture
    vector<float> Hs = H; { vector<float> mask(TT); for (size_t i = 0; i < TT; i++) mask[i] = lay[i].tri >= 0; for (size_t i = 0; i < TT; i++) if (lay[i].tri < 0) Hs[i] = 0; float sg = std::max(1.5f, T / 2048.f * 3.2f); blur(Hs, T, T, sg); blur(mask, T, T, sg); for (size_t i = 0; i < TT; i++) Hs[i] = mask[i] > .02f ? Hs[i] / mask[i] : 0; }
    vector<float> push(N), cnt(N); for (size_t i = 0; i < m.v.size(); i++) { int x = std::clamp((int)(m.v[i].uv[0] * T), 0, T - 1), y = std::clamp((int)(m.v[i].uv[1] * T), 0, T - 1); push[b.id[i]] += Hs[(size_t)y * T + x]; cnt[b.id[i]]++; } for (uint32_t i = 0; i < N; i++) push[i] = clampf(push[i] / std::max(1.f, cnt[i]), -1.6f * k, 2.2f * k);
    { auto o = push; for (uint32_t i = 0; i < N; i++) { float s = o[i] * 2, c = 2; for (auto j : b.near_[i]) s += o[j], c++; push[i] = s / c; } }
    // thin parts (horns, claws, cloth) keep their thickness
    { Bvh bvh(m); parallel((int)N, THREADS, [&](int i) { float h = bvh.hit(b.at[i] - b.nrm[i] * (.03f * k), b.nrm[i] * -1.f, 30 * k, nullptr), most = .04f * k + .085f * std::max(0.f, h); push[i] = clampf(push[i], -most, most); }); }
    vector<float> fine(TT); parallel(T, THREADS, [&](int y) { for (int x = 0; x < T; x++) { size_t q = (size_t)y * T + x; auto& e = lay[q]; if (e.tri >= 0) { auto& t = tri[e.tri]; fine[q] = H[q] - (push[b.id[t[0]]] * (1 - e.b - e.c) + push[b.id[t[1]]] * e.b + push[b.id[t[2]]] * e.c); } } });
    vector<V3> rest(m.v.size()); for (size_t i = 0; i < m.v.size(); i++) rest[i] = m.v[i].p;
    for (uint32_t i = 0; i < N; i++) b.at[i] = b.at[i] + b.nrm[i] * push[i]; b.normals(); auto tan = tangents(m);
    // how much sky every point sees
    vector<float> sky(N, 1); { Bvh bvh(m); V3 dirs[56]; for (int i = 0; i < 56; i++) { float u = (i + .5f) / 56, a = i * 2.399963f, z = std::sqrt(1 - u), s = std::sqrt(u); dirs[i] = {s * std::cos(a), s * std::sin(a), z}; } float reach = 26 * k;
        parallel((int)N, THREADS, [&](int i) { V3 z = b.nrm[i], x = unit(cross(std::fabs(z.y) < .9f ? V3{0, 1, 0} : V3{1, 0, 0}, z)), y = cross(z, x), o = b.at[i] + z * (.12f * k); float s = 0; for (auto& d : dirs) { float h = bvh.hit(o, x * d.x + y * d.y + z * d.z, reach); s += h >= reach ? 1 : .75f * h / reach; } sky[i] = s / 56; });
        for (int t = 0; t < 2; t++) { auto o = sky; for (uint32_t i = 0; i < N; i++) { float s = o[i] * 2, c = 2; for (auto j : b.near_[i]) s += o[j], c++; sky[i] = s / c; } } }
    Image C, R, O; C.w = C.h = R.w = R.h = T; C.d.assign(TT * 4, 255); R.d.assign(TT * 4, 255); int S = T / 2; O.w = O.h = S; O.d.assign((size_t)S * S * 4, 0); vector<V3> orm(TT);
    auto same = [&](size_t a, size_t c) { if (lay[c].tri < 0) return false; V3 d = m.v[tri[lay[a].tri][0]].p - m.v[tri[lay[c].tri][0]].p; return dot(d, d) < 36 * k * k; };
    parallel(T, THREADS, [&](int y) { for (int x = 0; x < T; x++) { size_t q = (size_t)y * T + x; auto& e = lay[q]; if (e.tri < 0) continue; auto& t = tri[e.tri]; const Vert &A = m.v[t[0]], &B = m.v[t[1]], &D = m.v[t[2]]; float w[3] = {1 - e.b - e.c, e.b, e.c};
        size_t l = x && same(q, q - 1) ? q - 1 : q, rr = x < T - 1 && same(q, q + 1) ? q + 1 : q, u = y && same(q, q - T) ? q - T : q, d = y < T - 1 && same(q, q + T) ? q + T : q; float hu = rr != l ? (fine[rr] - fine[l]) / (float)(rr - l) : 0, hv = d != u ? (fine[d] - fine[u]) / (float)((d - u) / T) : 0;
        V3 e1 = B.p - A.p, e2 = D.p - A.p; float u1 = (B.uv[0] - A.uv[0]) * T, v1 = (B.uv[1] - A.uv[1]) * T, u2 = (D.uv[0] - A.uv[0]) * T, v2 = (D.uv[1] - A.uv[1]) * T, det = u1 * v2 - u2 * v1; float gx = 0, gy = 0; V3 n = unit(A.n * w[0] + B.n * w[1] + D.n * w[2]);
        if (std::fabs(det) > 1e-9f) { float hb = hu * u1 + hv * v1, hc = hu * u2 + hv * v2; float a11 = dot(e1, e1), a12 = dot(e1, e2), a22 = dot(e2, e2), dd = a11 * a22 - a12 * a12; if (dd > 1e-12f) { V3 g = e1 * ((hb * a22 - hc * a12) / dd) + e2 * ((hc * a11 - hb * a12) / dd);
            V3 ta; for (int z = 0; z < 3; z++) ta = ta + V3{tan[t[z]][0], tan[t[z]][1], tan[t[z]][2]} * w[z]; ta = unit(ta - n * dot(ta, n)); float side = tan[t[0]][3]; V3 bi = cross(n, ta) * -side; gx = -dot(g, ta); gy = -dot(g, bi); } }
        float s = std::hypot(gx, gy); float most = 2.2f; if (s > 1e-6f) { float c = s / (1 + s / most); float to = (std::sqrt(1 + 4 * c) - 1) * .5f / s; gx *= to; gy *= to; } R.d[q * 4] = (u8)std::lround((clampf(gx, -1, 1) * .5f + .5f) * 255); R.d[q * 4 + 1] = (u8)std::lround((clampf(gy, -1, 1) * .5f + .5f) * 255); R.d[q * 4 + 2] = (u8)std::lround((std::sqrt(std::max(0.f, 1 - gx * gx - gy * gy)) * .5f + .5f) * 255);
        float ao = 0; for (int z = 0; z < 3; z++) ao += sky[b.id[t[z]]] * w[z]; float hollow = clampf(fine[q] / (.35f * k), -1, 1); ao = clampf(.30f + .88f * ao, 0, 1) * (1 + .3f * std::min(0.f, hollow)); V3 c = col[q] * (1 + .22f * hollow); float shade = stepf(.75f, .15f, ao) * .45f; V3 lab = toLab(c); lab.x *= 1 - shade * .35f; lab.y = lab.y * (1 + shade * .5f) + shade * .010f * (1 - glow[q]); lab.z *= 1 + shade * .3f; c = fromLab(lab);
        C.d[q * 4] = (u8)std::lround(toS(c.x) * 255); C.d[q * 4 + 1] = (u8)std::lround(toS(c.y) * 255); C.d[q * 4 + 2] = (u8)std::lround(toS(c.z) * 255); orm[q] = {clampf(rough[q], .06f, 1), clampf(metal[q], 0, 1), mixf(ao, 1, clampf(glow[q], 0, 1))}; } });
    // everything outside the pieces takes the nearest point's colour
    { vector<int> from(TT, -1); for (size_t i = 0; i < TT; i++) if (lay[i].tri >= 0) from[i] = (int)i; for (int st : {16, 8, 4, 2, 1, 1}) { auto o = from; parallel(T, THREADS, [&](int y) { for (int x = 0; x < T; x++) { size_t q = (size_t)y * T + x; if (lay[q].tri >= 0) continue; int best = o[q]; int bd = 1 << 30; auto far2 = [&](int s) { int dx = s % T - x, dy = s / T - y; return dx * dx + dy * dy; }; if (best >= 0) bd = far2(best); for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) { int X = x + i * st, Y = y + j * st; if (X < 0 || Y < 0 || X >= T || Y >= T) continue; int s = o[(size_t)Y * T + X]; if (s >= 0 && far2(s) < bd) bd = far2(s), best = s; } from[q] = best; } }); }
      for (size_t i = 0; i < TT; i++) if (lay[i].tri < 0) { int s = from[i]; if (s >= 0) { for (int z = 0; z < 3; z++) C.d[i * 4 + z] = C.d[(size_t)s * 4 + z]; orm[i] = orm[s]; glow[i] = glow[s]; } else { for (int z = 0; z < 3; z++) C.d[i * 4 + z] = 90; orm[i] = {.7f, 0, 1}; } R.d[i * 4] = R.d[i * 4 + 1] = 128; R.d[i * 4 + 2] = 255; } }
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) { V3 s; float g = 0; for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) { size_t q = (size_t)(y * 2 + j) * T + x * 2 + i; s = s + orm[q] * .25f; g += glow[q] * .25f; } u8* o = O.at(x, y); o[0] = (u8)std::lround(s.x * 255); o[1] = (u8)std::lround(s.y * 255); o[2] = (u8)std::lround(s.z * 255); o[3] = (u8)std::lround(clampf(g, 0, 1) * 255); }
    if (!r.noTex) { write(f, r.outCol, C); write(f, r.outNrm, R); write(f, r.outOrm, O, true); }
    if (!r.debug.empty()) { Mesh d = m; static const V3 P[] = {{.9f, .2f, .2f}, {.2f, .8f, .2f}, {.25f, .4f, 1}, {1, .85f, .1f}, {.9f, .3f, .9f}, {.1f, .85f, .85f}, {1, .55f, .1f}, {.6f, .6f, .6f}}; for (size_t i = 0; i < d.v.size(); i++) { V3 c; for (int j = 0; j < M; j++) c = c + P[j % 8] * share[(size_t)b.id[i] * M + j]; d.v[i].c[0] = c.x; d.v[i].c[1] = c.y; d.v[i].c[2] = c.z; } save(d, r.debug, nullptr); }
    for (auto& v : m.v) for (float& c : v.c) c = 1;
    float turn1 = 0; for (auto& q : tri) { V3 f3 = cross(m.v[q[1]].p - m.v[q[0]].p, m.v[q[2]].p - m.v[q[0]].p); turn1 += dot(f3, m.v[q[0]].n); } turn1 = turn1 < 0 ? -1.f : 1.f;
    // tufts that stand off the body, so that its outline is hairy
    size_t skinPoints = m.v.size(); for (int j = 0; j < M; j++) { auto st = r.mats[j].standing(); if (st[3] <= 0) continue; float L0 = st[0] * k, W = st[1] * k; for (auto& e : scat[j].s) { float pick2 = e.rnd * 17.31f; pick2 -= std::floor(pick2); if (pick2 > st[3]) continue; const Vert A = m.v[e.t[0]], B = m.v[e.t[1]], D = m.v[e.t[2]]; if (share[(size_t)b.id[e.t[0]] * M + j] < .6f || share[(size_t)b.id[e.t[1]] * M + j] < .6f) continue; bool eye = false; for (auto& i : r.eyes) eye |= len(e.p - i.p) < i.r * 1.6f + L0 * .5f; if (eye) continue;
        float w0 = 1 - e.u - e.v; V3 P = A.p * w0 + B.p * e.u + D.p * e.v, n = unit(A.n * w0 + B.n * e.u + D.n * e.v), d = unit(e.d - n * dot(e.d, n)), c = cross(n, d); float bend = curve[b.id[e.t[0]]]; if (bend > .20f) continue; bool onHead = bone[b.id[e.t[0]]] < (int)m.bones.size() && m.bones[bone[b.id[e.t[0]]]] == "head"; float L = L0 * (.65f + .6f * e.rnd) * (1 - stepf(.05f, .20f, bend) * .6f) * (onHead ? .62f : 1), q0 = A.uv[0] * w0 + B.uv[0] * e.u + D.uv[0] * e.v, q1 = A.uv[1] * w0 + B.uv[1] * e.u + D.uv[1] * e.v;
        V3 e1 = B.p - A.p, e2 = D.p - A.p; float a11 = dot(e1, e1), a12 = dot(e1, e2), a22 = dot(e2, e2), det = a11 * a22 - a12 * a12; if (det < 1e-10f) continue; const Vert& near1 = w0 > e.u && w0 > e.v ? A : e.u > e.v ? B : D;
        auto add = [&](float along, float side, float up, V3 nn) { Vert v = near1; V3 o = d * (along * L) + c * (side * W) + n * up; v.p = P + o; v.n = unit(nn); V3 f = (d * (along * L) + c * (side * W)) * .5f; float b1 = dot(f, e1), b2 = dot(f, e2), x = (b1 * a22 - b2 * a12) / det, y = (b2 * a11 - b1 * a12) / det; v.uv[0] = clampf(q0 + x * (B.uv[0] - A.uv[0]) + y * (D.uv[0] - A.uv[0]), 0, 1); v.uv[1] = clampf(q1 + x * (B.uv[1] - A.uv[1]) + y * (D.uv[1] - A.uv[1]), 0, 1); v.c[0] = v.c[1] = v.c[2] = 1; m.v.push_back(v); return (uint32_t)m.v.size() - 1; };
        float up = st[2] * L; bool flat = r.mats[j].kind == FEATHER || r.mats[j].kind == LEAF; float hump = flat ? .10f : .42f; uint32_t l0 = add(0, -.5f, -.25f * W, n - c * .7f), t0 = add(0, 0, hump * W, n), r0 = add(0, .5f, -.25f * W, n + c * .7f), l1 = add(.5f, flat ? -.55f : -.36f, up * .62f - .12f * W, n - c * .7f), t1 = add(.5f, 0, up * .62f + hump * .8f * W, n + d * .15f), r1 = add(.5f, flat ? .55f : .36f, up * .62f - .12f * W, n + c * .7f), z = add(1, (e.rnd - .5f) * .8f, up * (.75f + .5f * e.rnd), n + d * .4f);
        auto& ix = m.s[0].idx; auto tri3 = [&](uint32_t x, uint32_t y, uint32_t w) { if (dot(cross(m.v[y].p - m.v[x].p, m.v[w].p - m.v[x].p), m.v[x].n + m.v[y].n + m.v[w].n) * turn1 < 0) std::swap(y, w); ix.insert(ix.end(), {x, y, w}); }; tri3(l0, t0, l1); tri3(t0, t1, l1); tri3(t0, r0, t1); tri3(r0, r1, t1); tri3(l1, t1, z); tri3(t1, r1, z); if (flat) { uint32_t kk[3][3] = {{l0, l1, r0}, {r0, l1, r1}, {l1, z, r1}}; for (auto& q : kk) { V3 g = cross(m.v[q[1]].p - m.v[q[0]].p, m.v[q[2]].p - m.v[q[0]].p); if (dot(g, n) * turn1 > 0) std::swap(q[1], q[2]); ix.insert(ix.end(), {q[0], q[1], q[2]}); } } } }
    if (m.v.size() > skinPoints) { auto t2 = tangents(m); tan.insert(tan.end(), t2.begin() + skinPoints, t2.end()); }
    if (own) { for (auto& v : m.v) v.uv[2] = v.uv[3] = 0; m.uvdim = 2; m.uvshort = false; } m.tangents = true; save(m, r.outMdl, &tan);
    printf("%s: %zu -> %zu faces, middle tone %.2f\n", r.name.c_str(), was, b.faces() , mid); fflush(stdout);
}

// ---------------------------------------------------------------- pictures without the game
struct View { std::string mdl, col, nrm, orm, label; float yaw = 0, pitch = 0, zoom = 90; V3 c; std::string poses; int frame = 0; float glow = 1; bool plain = false; };
struct Loaded { Mesh m; Pix col, nrm; Image orm; bool hasN = false, hasO = false; };
static void drawInto(Image& out, int ox, int oy, int W, int H, const View& v, Loaded& L) {
    Mesh m = L.m; if (!v.poses.empty()) { std::ifstream f(v.poses, std::ios::binary); int n = 0, c = 0; f.read((char*)&n, 4); vector<std::string> names(n); for (auto& s : names) { char b[33] = {}; f.read(b, 32); s = b; } f.read((char*)&c, 4); vector<float> M((size_t)n * 12); f.seekg(4 + 32 * n + 4 + (std::streamoff)std::clamp(v.frame, 0, c - 1) * n * 48); f.read((char*)M.data(), n * 48);
        vector<int> slot(m.bones.size(), -1); for (size_t i = 0; i < slot.size(); i++) for (int j = 0; j < n; j++) if (names[j] == m.bones[i]) slot[i] = j;
        for (auto& q : m.v) { float a[12] = {}; for (auto& w : q.w) if (w.second > 0 && w.first < (int)slot.size() && slot[w.first] >= 0) for (int z = 0; z < 12; z++) a[z] += w.second * M[(size_t)slot[w.first] * 12 + z]; V3 p = q.p, d = q.n; q.p = {p.x * a[0] + p.y * a[3] + p.z * a[6] + a[9], p.x * a[1] + p.y * a[4] + p.z * a[7] + a[10], p.x * a[2] + p.y * a[5] + p.z * a[8] + a[11]}; q.n = unit({d.x * a[0] + d.y * a[3] + d.z * a[6], d.x * a[1] + d.y * a[4] + d.z * a[7], d.x * a[2] + d.y * a[5] + d.z * a[8]}); } }
    auto tan = tangents(m); float cy = std::cos(v.yaw), sy = std::sin(v.yaw), cp = std::cos(v.pitch), sp = std::sin(v.pitch); V3 fw{-cy * cp, -sp, -sy * cp}, right = unit(cross(fw, {0, 1, 0})), up = cross(right, fw);   // yaw 0 looks at the face (+x)
    float D = v.zoom * 3.2f; V3 eye = v.c - fw * D; const int A = 2; int w = W * A, h = H * A; vector<float> z((size_t)w * h, 1e9f); struct G { V3 n, c; float ro = .7f, me = 0, ao = 1, gl = 0; bool on = false; }; vector<G> g((size_t)w * h); float sc = h * D / v.zoom;
    vector<V3> s(m.v.size()); for (size_t i = 0; i < s.size(); i++) { V3 d = m.v[i].p - eye; float q = std::max(1.f, dot(d, fw)); s[i] = {w * .5f + dot(d, right) * sc / q, h * .5f - dot(d, up) * sc / q, q}; }
    for (auto& su : m.s) for (size_t i = 0; i < su.idx.size(); i += 3) { uint32_t t[3] = {su.idx[i], su.idx[i + 1], su.idx[i + 2]}; V3 a = s[t[0]], b = s[t[1]], c = s[t[2]]; float det = (b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y); if (std::fabs(det) < 1e-6f) continue;
        for (int y = std::max(0, (int)std::floor(std::min({a.y, b.y, c.y}))); y <= std::min(h - 1, (int)std::ceil(std::max({a.y, b.y, c.y}))); y++) for (int x = std::max(0, (int)std::floor(std::min({a.x, b.x, c.x}))); x <= std::min(w - 1, (int)std::ceil(std::max({a.x, b.x, c.x}))); x++) {
            float B = ((x - a.x) * (c.y - a.y) - (c.x - a.x) * (y - a.y)) / det, C = ((b.x - a.x) * (y - a.y) - (x - a.x) * (b.y - a.y)) / det; if (B < -1e-4f || C < -1e-4f || B + C > 1.0001f) continue; float q = a.z + (b.z - a.z) * B + (c.z - a.z) * C; size_t k = (size_t)y * w + x; if (q >= z[k]) continue; z[k] = q; G o; o.on = true; const Vert &VA = m.v[t[0]], &VB = m.v[t[1]], &VC = m.v[t[2]]; float w0 = 1 - B - C;
            V3 n = unit(VA.n * w0 + VB.n * B + VC.n * C); float tu = VA.uv[0] * w0 + VB.uv[0] * B + VC.uv[0] * C, tv = VA.uv[1] * w0 + VB.uv[1] * B + VC.uv[1] * C; o.c = {VA.c[0] * w0 + VB.c[0] * B + VC.c[0] * C, VA.c[1] * w0 + VB.c[1] * B + VC.c[1] * C, VA.c[2] * w0 + VB.c[2] * B + VC.c[2] * C};
            if (L.col.w && !v.plain) o.c = mul(o.c, bilinear(L.col, tu, tv));
            if (L.hasN) { V3 x2 = bilinear(L.nrm, tu, tv) * 2 - V3{1, 1, 1}; V3 ta; float sd = tan[t[0]][3]; float ww[3] = {w0, B, C}; for (int j = 0; j < 3; j++) ta = ta + V3{tan[t[j]][0], tan[t[j]][1], tan[t[j]][2]} * ww[j]; V3 nv = ta * x2.x - cross(n, ta) * (sd * x2.y); n = unit(n * (1 / (1 + len(nv))) + nv); }
            if (L.hasO) { u8* e = L.orm.at((int)(tu * L.orm.w), (int)(tv * L.orm.h)); o.ro = e[0] / 255.f; o.me = e[1] / 255.f; o.ao = e[2] / 255.f; o.gl = e[3] / 255.f; } if (dot(n, fw) > 0) n = n - fw * (dot(n, fw) * 1.0f); o.n = unit(n); g[k] = o; } }
    V3 sun = unit(fw * -.55f + right * -.55f + up * .75f);
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { V3 sum; for (int j = 0; j < A; j++) for (int i = 0; i < A; i++) { G& o = g[(size_t)(y * A + j) * w + x * A + i]; V3 c{.30f, .36f, .40f}; if (o.on) { if (v.plain) c = o.c; else { V3 V = fw * -1; float ra = dot(o.n, sun), wr = clampf((ra + .22f) / 1.22f, 0, 1); wr *= wr * (1.55f - .55f * wr); V3 dif = o.c * (1 - o.me); V3 am = mul(dif, mix3({.22f, .20f, .18f}, {.42f, .47f, .55f}, o.n.y * .5f + .5f)) * o.ao; V3 hv = unit(sun + V); float nh = clampf(dot(o.n, hv), 0, 1), al = o.ro * o.ro * .9975f + .0025f, a2 = al * al, dn = nh * nh * (a2 - 1) + 1, nvv = std::max(dot(o.n, V), 1e-3f), nl = clampf(ra, 0, 1); float Ds = a2 / (3.14159f * dn * dn), vis = .5f / (nl * std::sqrt(nvv * nvv * (1 - a2) + a2) + nvv * std::sqrt(nl * nl * (1 - a2) + a2) + 1e-4f); V3 f0 = mix3({.04f, .04f, .04f}, o.c, o.me); float fr = std::pow(1 - clampf(dot(V, hv), 0, 1), 5.f); V3 F = f0 + (V3{1, 1, 1} - f0) * fr;
                    V3 env = mul(f0 + (V3{1, 1, 1} - f0) * (std::pow(1 - nvv, 5.f) * (1 - o.ro)), mix3({.25f, .24f, .22f}, {.55f, .65f, .8f}, stepf(-.3f, .5f, (o.n * (2 * nvv) - V).y))) * (o.ao * (1 - o.ro * .5f)); am = mul(am, {.62f, .58f, .52f}); env = env * .7f; c = am + mul(dif, {.92f, .84f, .70f}) * (wr * o.ao) + F * (Ds * vis * nl * 2.6f * o.ao) + env + o.c * (o.gl * o.gl * 1.5f * v.glow); } } sum = sum + V3{toS(c.x), toS(c.y), toS(c.z)}; }
        sum = sum * (1.f / (A * A)); u8* p = &out.d[((size_t)(oy + y) * out.w + ox + x) * 4]; p[0] = (u8)(sum.x * 255); p[1] = (u8)(sum.y * 255); p[2] = (u8)(sum.z * 255); p[3] = 255; }
    if (v.plain || v.glow < 0) for (int y = 0; y < H; y += H / 10) for (int x = 0; x < W; x++) { u8* p = &out.d[((size_t)(oy + y) * out.w + ox + x) * 4]; p[0] = p[1] = (u8)std::min(255, p[0] + 40); }
}
static void drawAll(const std::string& file, int W, int H, int cols, vector<View>& vs, IWICImagingFactory* f) {
    Image out; out.w = W * cols; out.h = H * (int)((vs.size() + cols - 1) / cols); out.d.assign((size_t)out.w * out.h * 4, 30); vector<Loaded> L(vs.size());
    for (size_t i = 0; i < vs.size(); i++) { L[i].m = load(vs[i].mdl); if (vs[i].col != "-") L[i].col = linear(read(f, vs[i].col)); if (vs[i].nrm != "-") { Image n = read(f, vs[i].nrm); L[i].nrm.w = n.w; L[i].nrm.h = n.h; L[i].nrm.d.resize((size_t)n.w * n.h); for (size_t k = 0; k < L[i].nrm.d.size(); k++) L[i].nrm.d[k] = {n.d[k * 4] / 255.f, n.d[k * 4 + 1] / 255.f, n.d[k * 4 + 2] / 255.f}; L[i].hasN = true; } if (vs[i].orm != "-") { L[i].orm = read(f, vs[i].orm); L[i].hasO = true; }
        if (i % 4 == 3 || i + 1 == vs.size()) { int a = (int)(i / 4 * 4); parallel((int)i - a + 1, THREADS, [&](int j) { drawInto(out, (a + j) % cols * W, (a + j) / cols * H, W, H, vs[a + j], L[a + j]); }); for (size_t j = a; j <= i; j++) L[j] = {}; } }
    write(f, file, out);
}
static void cluster(const std::string& in, const std::string& pic, int K, const std::string& out, IWICImagingFactory* f) {
    Body b; b.m = load(in); b.merge(); Pix p = linear(read(f, pic)); clean(p); vector<V3> t(b.n), l(b.n); for (size_t i = 0; i < b.m.v.size(); i++) t[b.id[i]] = bilinear(p, b.m.v[i].uv[0], b.m.v[i].uv[1]); for (int z = 0; z < 2; z++) { auto o = t; for (uint32_t i = 0; i < b.n; i++) { V3 s = o[i]; for (auto j : b.near_[i]) s = s + o[j]; t[i] = s * (1.f / (1 + b.near_[i].size())); } }
    for (uint32_t i = 0; i < b.n; i++) { l[i] = toLab(t[i]); l[i].x *= .55f; } vector<V3> c{l[0]}; while ((int)c.size() < K) { float far_ = -1; uint32_t w = 0; for (uint32_t i = 0; i < b.n; i += 3) { float d = 1e9f; for (auto& q : c) d = std::min(d, dot(l[i] - q, l[i] - q)); if (d > far_) far_ = d, w = i; } c.push_back(l[w]); }
    vector<int> of(b.n); vector<int> n; for (int turn = 0; turn < 25; turn++) { vector<V3> s(K); n.assign(K, 0); for (uint32_t i = 0; i < b.n; i++) { float d = 1e9f; for (int j = 0; j < K; j++) { float e = dot(l[i] - c[j], l[i] - c[j]); if (e < d) d = e, of[i] = j; } s[of[i]] = s[of[i]] + l[i]; n[of[i]]++; } for (int j = 0; j < K; j++) if (n[j]) c[j] = s[j] * (1.f / n[j]); }
    static const V3 P[] = {{.9f, .1f, .1f}, {.1f, .7f, .1f}, {.1f, .25f, 1}, {1, .85f, .05f}, {.9f, .2f, .9f}, {.05f, .85f, .85f}, {1, .45f, .05f}, {.9f, .9f, .9f}}; for (size_t i = 0; i < b.m.v.size(); i++) { V3 q = P[of[b.id[i]] % 8]; b.m.v[i].c[0] = q.x; b.m.v[i].c[1] = q.y; b.m.v[i].c[2] = q.z; } save(b.m, out, nullptr);
    printf("CLUSTER %s", in.substr(in.find_last_of("/\\") + 1).c_str()); for (int j = 0; j < K; j++) { V3 q = c[j]; q.x /= .55f; q = fromLab(q); printf(" #%02x%02x%02x:%d", (int)(toS(q.x) * 255), (int)(toS(q.y) * 255), (int)(toS(q.z) * 255), (int)(100.f * n[j] / b.n)); } printf("\n"); fflush(stdout);
}

// What lies under a place in a picture (parts of its height, from the top left): point, colour.
static void pick(const vector<std::string>& a, IWICImagingFactory* f) {
    static std::string had; static Mesh m; static std::unique_ptr<Bvh> bvh; static Pix pic; if (had != a[2]) { had = a[2]; m = load(a[2]); bvh = std::make_unique<Bvh>(m); pic = linear(read(f, a[3])); clean(pic); }
    auto F = [&](int i) { return std::stof(a[i]); }; float yaw = F(4) * .0174533f, pi = F(5) * .0174533f, zoom = F(9); V3 c{F(6), F(7), F(8)}, fw{-std::cos(yaw) * std::cos(pi), -std::sin(pi), -std::sin(yaw) * std::cos(pi)}, right = unit(cross(fw, {0, 1, 0})), up = cross(right, fw), eye = c - fw * (zoom * 3.2f), d = unit(fw * 3.2f + right * (F(10) - .5f) + up * (.5f - F(11)));
    uint32_t t = 0; float h = bvh->hit(eye, d, 1e6f, &t); for (int i = 1; i < 400 && h > 9e5f; i++) { float g = .004f * std::sqrt((float)i), w = i * 2.4f; d = unit(fw * 3.2f + right * (F(10) - .5f + g * std::cos(w)) + up * (.5f - F(11) + g * std::sin(w))); h = bvh->hit(eye, d, 1e6f, &t); } if (h > 9e5f) { printf("PICK %s nothing\n", a[1].c_str()); return; } uint32_t* q = nullptr; for (auto& s : m.s) { if (t < s.idx.size() / 3) { q = &s.idx[t * 3]; break; } t -= (uint32_t)s.idx.size() / 3; }
    V3 p = eye + d * h, A = m.v[q[0]].p, e1 = m.v[q[1]].p - A, e2 = m.v[q[2]].p - A, r = p - A; float a11 = dot(e1, e1), a12 = dot(e1, e2), a22 = dot(e2, e2), b1 = dot(r, e1), b2 = dot(r, e2), det = a11 * a22 - a12 * a12, u = (b1 * a22 - b2 * a12) / det, v = (b2 * a11 - b1 * a12) / det, tu = m.v[q[0]].uv[0] * (1 - u - v) + m.v[q[1]].uv[0] * u + m.v[q[2]].uv[0] * v, tv = m.v[q[0]].uv[1] * (1 - u - v) + m.v[q[1]].uv[1] * u + m.v[q[2]].uv[1] * v;
    V3 s; for (int j = -2; j < 3; j++) for (int i = -2; i < 3; i++) s = s + bilinear(pic, tu + i * 1.f / pic.w, tv + j * 1.f / pic.h); s = s * (1 / 25.f); printf("PICK %s %.2f %.2f %.2f #%02x%02x%02x\n", a[1].c_str(), p.x, p.y, p.z, (int)(toS(s.x) * 255), (int)(toS(s.y) * 255), (int)(toS(s.z) * 255));
}

int main(int argc, char** argv) {
    if (argc < 2) return 1; THREADS = argc > 2 ? atoi(argv[2]) : 4; int bad = 0; CoInitializeEx(0, COINIT_MULTITHREADED); { Com<IWICImagingFactory> f; if (FAILED(CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, __uuidof(IWICImagingFactory), (void**)&f))) return 3;
    std::ifstream in(argv[1]); std::string line; auto cut = [](const std::string& l) { vector<std::string> a; std::stringstream s(l); std::string x; while (s >> x) a.push_back(x); return a; }; Recipe r; vector<View> vs; std::string img; int W = 0, H = 0, cols = 1; int mode = 0;
    while (std::getline(in, line)) { auto a = cut(line); if (a.empty() || a[0][0] == '/') continue; auto F = [&](size_t i, float d = 0) { return i < a.size() ? std::stof(a[i]) : d; }; try {
        if (a[0] == "creature") { r = {}; r.name = a[1]; mode = 1; } else if (a[0] == "draw") { img = a[1]; W = atoi(a[2].c_str()); H = atoi(a[3].c_str()); cols = atoi(a[4].c_str()); vs.clear(); mode = 2; }
        else if (a[0] == "cluster") cluster(a[1], a[2], atoi(a[3].c_str()), a[4], f.p);
        else if (a[0] == "pick") pick(a, f.p);
        else if (a[0] == "end") { if (mode == 1) forge(r, f.p); else if (mode == 2) drawAll(img, W, H, cols, vs, f.p); mode = 0; }
        else if (a[0] == "in") { r.in = a[1]; r.pic = a.size() > 2 ? a[2] : ""; } else if (a[0] == "out") { r.outMdl = a[1]; r.outCol = a[2]; r.outNrm = a[3]; r.outOrm = a[4]; } else if (a[0] == "debug") r.debug = a[1]; else if (a[0] == "sculpt") r.sculpt = a[1];
        else if (a[0] == "mat") r.mats.push_back(Matter::parse(a, (int)r.mats.size())); else if (a[0] == "eye") r.eyes.push_back({{F(1), F(2), F(3)}, F(4), hexColor(a[5]), F(6, .8f), F(7, 0), F(8, .62f)}); else if (a[0] == "glow") r.glows.push_back({{F(1), F(2), F(3)}, F(4), hexColor(a[5]), F(6, .8f)});
        else if (a[0] == "flow") { r.from = {F(1), F(2), F(3)}; r.down = F(4, .6f); } else if (a[0] == "set") { float v = F(2); if (a[1] == "detail") r.detail = v; else if (a[1] == "mid") r.mid = v; else if (a[1] == "sat") r.sat = v; else if (a[1] == "contrast") r.contrast = v; else if (a[1] == "relief") r.relief = v; else if (a[1] == "longest") r.longest = v; else if (a[1] == "size") r.size = (int)v; else if (a[1] == "even") r.even = v; else if (a[1] == "notex") r.noTex = v > 0; else throw std::runtime_error("unknown setting " + a[1]); }
        else if (a[0] == "view") { View v; v.mdl = a[1]; v.col = a[2]; v.nrm = a[3]; v.orm = a[4]; v.yaw = F(5) * .0174533f; v.pitch = F(6) * .0174533f; v.c = {F(7), F(8), F(9)}; v.zoom = F(10); if (a.size() > 12) { v.poses = a[11] == "-" ? "" : a[11]; v.frame = atoi(a[12].c_str()); } if (a.size() > 13) v.plain = a[13] == "plain"; vs.push_back(v); }
        else throw std::runtime_error("unknown line " + a[0]);
    } catch (std::exception& e) { bad++; printf("FAILED %s: %s\n", line.substr(0, 120).c_str(), e.what()); if (a[0] == "end") mode = 0; } } }
    return bad ? 2 : 0;
}
