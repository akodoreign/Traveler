// The living landscape: grows trees, bushes, ferns, reeds and flowers and paints their leaves and bark (tools/nature_forge.py).
//   nature_forge atlas OUTBASE KIND SIZE key=value ...          leaf picture: OUTBASE_srgb.png (cut out by alpha), OUTBASE_normal.png
//   nature_forge bark OUTBASE KIND key=value ...                bark: OUTBASE_srgb.png _normal.png _matter.png
//   nature_forge tree OUT.mdl habit=.. kind=.. seed=.. w=.. h=.. d=.. y0=.. key=value ...
//   nature_forge earth OUT.mdl IN.mdl 0,2                      ground patches and roads: distance to the rim in uv z (leaf.earth)
//   nature_forge view OUT.png W H TURN TILT MODEL.mdl LEAF BARK [snow rgb]   a look without the game
// Colours: leaf=#..,#..,#.. (dark to light) accent=#..:share bark=#dark,#light bloom=#heart,#rim snow=0..1
#include "nature_stone.h"
#include <numeric>
#include <set>

static std::map<std::string, std::string> words(int argc, char** argv, int from) { std::map<std::string, std::string> r; for (int i = from; i < argc; i++) { std::string s = argv[i]; auto e = s.find('='); if (e == std::string::npos) throw std::runtime_error("key=value, not " + s); r[s.substr(0, e)] = s.substr(e + 1); } return r; }
static vector<V3> colours(const std::string& s) { vector<V3> r; std::stringstream q(s); std::string t; while (std::getline(q, t, ',')) r.push_back(hexColor(t)); return r; }
static Palette palette(std::map<std::string, std::string>& w) {
    Palette p; p.leaf = colours(w.count("leaf") ? w["leaf"] : "#203818,#3c6428,#78a040"); if (p.leaf.size() < 2) p.leaf.push_back(p.leaf[0]);
    if (w.count("accent")) { auto c = w["accent"].find(':'); p.accent = hexColor(w["accent"].substr(0, c)); p.share = std::stof(w["accent"].substr(c + 1)); }
    auto b = colours(w.count("bark") ? w["bark"] : "#3a2a20,#7a6048"); p.bark[0] = b[0]; p.bark[1] = b.back(); auto f = colours(w.count("bloom") ? w["bloom"] : "#f0a0b8,#ffeaf0"); p.bloom[0] = f[0]; p.bloom[1] = f.back(); if (w.count("snow")) p.snow = std::stof(w["snow"]); return p;
}
static float lin(float v) { return v <= .04045f ? v / 12.92f : std::pow((v + .055f) / 1.055f, 2.4f); }
static float gam(float v) { v = clampf(v, 0, 1); return v <= .0031308f ? v * 12.92f : 1.055f * std::pow(v, 1 / 2.4f) - .055f; }

int main(int argc, char** argv) try {
    if (argc < 4) { fprintf(stderr, "see the head of nature_forge.cpp\n"); return 1; } std::string what = argv[1], out = argv[2];
    CoInitializeEx(0, COINIT_MULTITHREADED); Com<IWICImagingFactory> f; ok(CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&f)), "imaging");
    if (what == "atlas") {
        std::string kind = argv[3]; int S = atoi(argv[4]); auto w = words(argc, argv, 5); Palette p = palette(w); int nx, ny; grid(kind, nx, ny); Canvas k(S, S); int seed = w.count("seed") ? std::stoi(w["seed"]) : 7;
        for (int c = 0; c < nx * ny; c++) { Rng r(seed * 131 + c); Cell cell{(float)(c % nx * S / nx), (float)(c / nx * S / ny), (float)S / nx, (float)S / ny}; paintCell(k, cell, kind, p, c, r); }
        finish(k); write(f.p, out + "_srgb.png", colourOf(k), true); write(f.p, out + "_normal.png", normalOf(k, .9f)); double full = 0; for (float a : k.a) full += a; printf("%s: %.0f%% covered\n", kind.c_str(), 100 * full / k.a.size()); return 0;
    }
    if (what == "bark") { auto w = words(argc, argv, 4); Bark b = bark(argv[3], palette(w), w.count("seed") ? std::stoi(w["seed"]) : 5); write(f.p, out + "_srgb.png", b.colour); write(f.p, out + "_normal.png", b.normal); write(f.p, out + "_matter.png", b.matter); return 0; }
    if (what == "tree") {
        auto w = words(argc, argv, 3); Plan p; auto num = [&](const char* k, float& v) { if (w.count(k)) v = std::stof(w[k]); }; p.habit = w["habit"]; p.kind = w["kind"]; if (w.count("seed")) p.seed = std::stoi(w["seed"]); num("w", p.w); num("h", p.h); num("d", p.d); num("y0", p.y0); num("density", p.density); num("size", p.size); num("fork", p.fork); num("lean", p.lean); p.lite = w.count("lite") && w["lite"] != "0"; p.pal = palette(w);
        Mason g(p); g.carve(); auto tan = tangents(g.m); V3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}; for (auto& v : g.m.v) { lo = {std::min(lo.x, v.p.x), std::min(lo.y, v.p.y), std::min(lo.z, v.p.z)}; hi = {std::max(hi.x, v.p.x), std::max(hi.y, v.p.y), std::max(hi.z, v.p.z)}; }
        printf("%zu %zu %zu  %f %f %f %f %f %f\n", g.m.s[0].idx.size() / 3, g.m.s[1].idx.size() / 3, g.m.s[2].idx.size() / 3, lo.x, lo.y, lo.z, hi.x, hi.y, hi.z);
        vector<Surface> kept; for (auto& s : g.m.s) if (!s.idx.empty()) kept.push_back(s); g.m.s = kept; save(g.m, out, &tan); return 0;
    }
    if (what == "earth") {                                      // IN.mdl 0,2,5: patches and roads among these surfaces learn how far it is to their rim (uv z)
        Mesh m = load(argv[3]); auto tan = tangents(m); std::set<int> may; { std::stringstream q(argv[4]); std::string t; while (std::getline(q, t, ',')) may.insert(atoi(t.c_str())); } int old = m.uvdim; m.uvdim = 4; for (auto& v : m.v) { v.uv[2] = 1; v.uv[3] = 0; } (void)old;
        for (int s = 0; s < (int)m.s.size(); s++) { if (!may.count(s)) continue; auto& ix = m.s[s].idx; std::map<std::array<int, 3>, int> spot; vector<int> id(m.v.size(), -1); int n = 0; for (auto i : ix) if (id[i] < 0) { V3 a = m.v[i].p; std::array<int, 3> k{(int)std::lround(a.x * 500), (int)std::lround(a.y * 500), (int)std::lround(a.z * 500)}; auto it = spot.find(k); if (it == spot.end()) it = spot.emplace(k, n++).first; id[i] = it->second; }
            vector<int> up(n); std::iota(up.begin(), up.end(), 0); std::function<int(int)> root = [&](int a) { while (up[a] != a) a = up[a] = up[up[a]]; return a; }; std::map<std::pair<int, int>, int> edge; std::map<int, std::array<float, 7>> box;   // area, flat, box
            for (size_t i = 0; i < ix.size(); i += 3) for (int j = 0; j < 3; j++) { int a = id[ix[i + j]], b = id[ix[i + (j + 1) % 3]]; up[root(a)] = root(b); if (a != b) edge[{std::min(a, b), std::max(a, b)}]++; }
            for (size_t i = 0; i < ix.size(); i += 3) { V3 a = m.v[ix[i]].p, b = m.v[ix[i + 1]].p, c = m.v[ix[i + 2]].p, k = cross(b - a, c - a); int r = root(id[ix[i]]); auto it = box.find(r); if (it == box.end()) it = box.emplace(r, std::array<float, 7>{0, 0, 1e9f, -1e9f, 1e9f, -1e9f, 0}).first; auto& q = it->second; q[0] += len(k) / 2; q[1] += std::fabs(k.y) / 2; for (V3 p : {a, b, c}) { q[2] = std::min(q[2], p.x); q[3] = std::max(q[3], p.x); q[4] = std::min(q[4], p.z); q[5] = std::max(q[5], p.z); } }
            std::map<int, vector<std::pair<V3, V3>>> rim; vector<V3> at(n); for (auto i : ix) at[id[i]] = m.v[i].p; for (auto& e : edge) if (e.second == 1) rim[root(e.first.first)].push_back({at[e.first.first], at[e.first.second]});
            int patches = 0; float area = 0; std::set<int> good; for (auto& q : box) { auto& b = q.second; float w = b[3] - b[2], d = b[5] - b[4]; bool land = w > 30 && d > 14; if (b[1] < .90f * b[0] || land || b[0] < .5f || std::min(w, d) < .7f || rim[q.first].size() < 7) continue; good.insert(q.first); patches++; area += b[0]; }
            if (!patches) continue; for (size_t i = 0; i < m.v.size(); i++) if (id[i] >= 0 && good.count(root(id[i]))) { V3 p = m.v[i].p; float best = 1e9f; for (auto& e : rim[root(id[i])]) { V3 d{e.second.x - e.first.x, 0, e.second.z - e.first.z}, q{p.x - e.first.x, 0, p.z - e.first.z}; float t = clampf(dot(q, d) / std::max(dot(d, d), 1e-9f), 0, 1); best = std::min(best, len(q - d * t)); } m.v[i].uv[2] = best; }
            printf("%d ", s); }
        save(m, out, &tan); return 0;
    }
    if (what == "view") {                                       // MODEL.mdl then for each surface "picture,normal,kind" (kind: wood leaf snow glass)
        int W = atoi(argv[3]), H = atoi(argv[4]); float turn = (float)atof(argv[5]) * .0174533f, tilt = (float)atof(argv[6]) * .0174533f, tall = (float)atof(argv[7]); Mesh m = load(argv[8]); auto tan = tangents(m); const int S = 3; int w = W * S, h = H * S;
        V3 fw{-std::cos(turn) * std::cos(tilt), -std::sin(tilt), -std::sin(turn) * std::cos(tilt)}, right = unit(cross(fw, {0, 1, 0})), up = cross(right, fw); float lo = 1e9f, hi = -1e9f; for (auto& v : m.v) { float q = dot(v.p, up); lo = std::min(lo, q); hi = std::max(hi, q); } float px = h / (tall > 0 ? tall : (hi - lo) * 1.06f), cy = (lo + hi) / 2;
        vector<float> z((size_t)w * h, 1e9f); vector<V3> pic((size_t)w * h, V3{.32f, .42f, .30f}); V3 sun = unit(right * -.45f + V3{0, .85f, 0} + fw * -.45f);
        for (size_t s = 0; s < m.s.size(); s++) { std::stringstream q(argv[9 + s]); std::string t0, t1, kind; std::getline(q, t0, ','); std::getline(q, t1, ','); std::getline(q, kind, ','); Image a, b; if (t0.size() > 1) a = read(f.p, t0); if (t1.size() > 1) b = read(f.p, t1); bool leafy = kind == "leaf"; auto& ix = m.s[s].idx;
            for (size_t i = 0; i < ix.size(); i += 3) { const Vert* v[3]; float X[3], Y[3], Z[3]; for (int j = 0; j < 3; j++) { v[j] = &m.v[ix[i + j]]; X[j] = w / 2.f + dot(v[j]->p, right) * px; Y[j] = h / 2.f - (dot(v[j]->p, up) - cy) * px; Z[j] = dot(v[j]->p, fw); } float A = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0]); if (std::fabs(A) < 1e-6f || (!leafy && A > 0)) continue;
                for (int y = std::max(0, (int)std::min({Y[0], Y[1], Y[2]})); y <= std::min(h - 1, (int)std::max({Y[0], Y[1], Y[2]}) + 1); y++) for (int x = std::max(0, (int)std::min({X[0], X[1], X[2]})); x <= std::min(w - 1, (int)std::max({X[0], X[1], X[2]}) + 1); x++) {
                    float fx = x + .5f, fy = y + .5f, b1 = ((fx - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (fy - Y[0])) / A, b2 = ((X[1] - X[0]) * (fy - Y[0]) - (fx - X[0]) * (Y[1] - Y[0])) / A, b0 = 1 - b1 - b2; if (b0 < 0 || b1 < 0 || b2 < 0) continue; float d = b0 * Z[0] + b1 * Z[1] + b2 * Z[2]; size_t o = (size_t)y * w + x; if (d >= z[o]) continue;
                    float u = b0 * v[0]->uv[0] + b1 * v[1]->uv[0] + b2 * v[2]->uv[0], t = b0 * v[0]->uv[1] + b1 * v[1]->uv[1] + b2 * v[2]->uv[1]; V3 c{b0 * v[0]->c[0] + b1 * v[1]->c[0] + b2 * v[2]->c[0], b0 * v[0]->c[1] + b1 * v[1]->c[1] + b2 * v[2]->c[1], b0 * v[0]->c[2] + b1 * v[1]->c[2] + b2 * v[2]->c[2]}, n = unit(v[0]->n * b0 + v[1]->n * b1 + v[2]->n * b2);
                    auto tx = [&](Image& im) { return im.at((int)std::floor((u - std::floor(u)) * im.w), (int)std::floor((t - std::floor(t)) * im.h)); }; if (a.w) { auto k = tx(a); if (leafy && k[3] < 118) continue; c = mul(c, {lin(k[0] / 255.f), lin(k[1] / 255.f), lin(k[2] / 255.f)}); } else if (kind == "glass") c = mul(c, V3{.05f, .035f, .09f}); else c = mul(c, V3{.86f, .91f, 1.f}); z[o] = d;
                    if (b.w) { auto k = tx(b); auto T0 = tan[ix[i]]; V3 T{T0[0], T0[1], T0[2]}; float p = k[0] / 127.5f - 1, q2 = k[1] / 127.5f - 1; V3 nv = T * p - cross(n, T) * (T0[3] * q2); n = unit(n * (1 / (1 + len(nv))) + nv); }
                    float raw = dot(n, sun), wrap = clampf((raw + .22f) / 1.22f, 0, 1); wrap *= wrap * (1.55f - .55f * wrap); float thru = leafy ? .18f * clampf(-dot(fw, sun) * -1 + .3f, 0, 1) : 0, amb = .30f + .16f * n.y; V3 e = fw * -1, hh = unit(e + sun); float gl = kind == "glass" ? 1.2f * std::pow(clampf(dot(n, hh), 0, 1), 60.f) + .25f * std::pow(1 - clampf(dot(n, e), 0, 1), 3.f) : .03f * std::pow(clampf(dot(n, hh), 0, 1), 12.f); pic[o] = V3{c.x * 1.03f, c.y, c.z * .95f} * (wrap * 1.15f + thru) + mul(c, V3{.86f, .94f, 1.08f}) * amb + V3{gl, gl, gl}; } } }
        Image im; im.w = W; im.h = H; im.d.assign((size_t)W * H * 4, 255); for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { V3 c; for (int j = 0; j < S * S; j++) c = c + pic[(size_t)(y * S + j / S) * w + x * S + j % S]; for (int k = 0; k < 3; k++) im.at(x, y)[k] = (u8)std::lround(gam(c[k] / (S * S)) * 255); } write(f.p, out, im); return 0;
    }
    fprintf(stderr, "atlas, bark, tree or view\n"); return 1;
} catch (std::exception& e) { fprintf(stderr, "%s\n", e.what()); return 1; }
