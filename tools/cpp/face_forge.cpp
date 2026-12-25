// Finishes the painted heads: hair without skin specks, real strands with relief, calm shading, wet eyes, soft skin.
//   face_forge JOBS.txt THREADS      lines (tab-separated): IN.png OUT_colour.png OUT_relief.png OUT_shine.png IN.mdl OUT.mdl [IN.mdl OUT.mdl ...]
// A picture named "0!PATH" or "1!PATH" belongs to that surface of a head whose skin (0) and hair (1) are separate surfaces.
// The first model says where every point of the picture lies on the head; the others (the same head cut for a hat) share the picture.
// Relief: normal map; shine: roughness in green, metal in blue. People look along +x, about 100 units tall.
// Build: tools/cpp/build.bat
#include "bvh.h"
#include "png.h"
#include <mutex>
#include <queue>
static float ramp(float x) { x = clampf(x, 0, 1); return x * x * (3 - 2 * x); }
static float mix(float a, float b, float t) { return a + (b - a) * t; }
static V3 mix(V3 a, V3 b, float t) { return a + (b - a) * t; }
static float hash(int x, int y, int z) { uint32_t h = x * 374761393u + y * 668265263u + z * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 65535) / 65535.f; }
static float noise(V3 p) {
    int x = (int)std::floor(p.x), y = (int)std::floor(p.y), z = (int)std::floor(p.z); float fx = p.x - x, fy = p.y - y, fz = p.z - z; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz); float r = 0;
    for (int i = 0; i < 8; i++) r += hash(x + (i & 1), y + (i >> 1 & 1), z + (i >> 2)) * (i & 1 ? fx : 1 - fx) * (i & 2 ? fy : 1 - fy) * (i & 4 ? fz : 1 - fz);
    return r;
}
// what tells hair from skin: warmth counts more than brightness, so that shaded skin stays skin
static V3 look(V3 c) { float s = c.x + c.y + c.z + .12f; return {std::sqrt((c.x * .3f + c.y * .5f + c.z * .2f)) * .8f, (c.x - c.z) / s * 1.6f, (c.y - (c.x + c.z) * .5f) / s * 1.2f}; }
static float lum(V3 c) { return c.x * .3f + c.y * .55f + c.z * .15f; }
struct Head {
    Mesh m; vector<uint32_t> node; uint32_t n = 0; vector<V3> pos; vector<vector<int>> beside;
    explicit Head(const std::string& f) : m(load(f)) {
        node = weld(m.v, n); pos.resize(n); beside.resize(n); for (size_t i = 0; i < node.size(); i++) pos[node[i]] = m.v[i].p;
        for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3) for (int k = 0; k < 3; k++) { int a = node[s.idx[i + k]], b = node[s.idx[i + (k + 1) % 3]]; if (a != b) beside[a].push_back(b), beside[b].push_back(a); }
        for (auto& q : beside) { std::sort(q.begin(), q.end()); q.erase(std::unique(q.begin(), q.end()), q.end()); }
    }
};
static V3 median(vector<V3> c) { if (c.empty()) return {.5f, .5f, .5f}; auto by = [&](auto f) { std::nth_element(c.begin(), c.begin() + c.size() / 2, c.end(), [&](V3 a, V3 b) { return f(a) < f(b); }); return f(c[c.size() / 2]); }; return {by([](V3 a) { return a.x; }), by([](V3 a) { return a.y; }), by([](V3 a) { return a.z; })}; }

struct Read { vector<float> hair; vector<V3> clean; bool two = false; V3 skin, dark, lo, hi, crown; };
static Read sort_out(const Head& h, const vector<V3>& colour) {
    Read r; r.lo = {1e9f, 1e9f, 1e9f}; r.hi = r.lo * -1.f; for (auto& p : h.pos) if (p.y > 98) { r.lo = {std::min(r.lo.x, p.x), std::min(r.lo.y, p.y), std::min(r.lo.z, p.z)}; r.hi = {std::max(r.hi.x, p.x), std::max(r.hi.y, p.y), std::max(r.hi.z, p.z)}; }
    r.lo.y = 94; float nose = -1e9f; for (auto& p : h.pos) if (p.y > 99 && p.y < 107 && std::fabs(p.z) < 3) nose = std::max(nose, p.x);
    const float tall = r.hi.y - r.lo.y, deep = r.hi.x - r.lo.x; vector<V3> neck, back; for (uint32_t i = 0; i < h.n; i++) { V3 p = h.pos[i]; if (p.y > 99 && p.y < 107 && std::fabs(p.z) < 3.6f && p.x > nose - 3.5f) neck.push_back(colour[i]); if (p.x < r.lo.x + .42f * deep && p.y > r.lo.y + .55f * tall) back.push_back(colour[i]); }
    std::sort(neck.begin(), neck.end(), [](V3 a, V3 b) { return lum(a) > lum(b); }); neck.resize((neck.size() + 1) / 2);         // the lighter half of nose and cheeks: neither beard nor mouth
    r.skin = median(neck); r.dark = median(back); V3 a = look(r.skin), b = look(r.dark); r.two = len(a - b) > .16f; r.hair.assign(h.n, 0); r.clean = colour;
    r.crown = {(r.lo.x + r.hi.x) * .5f, r.lo.y + .55f * tall, (r.lo.z + r.hi.z) * .5f}; if (!r.two) return r;
    for (uint32_t i = 0; i < h.n; i++) { V3 c = look(colour[i]); float u = len(c - a), v = len(c - b); r.hair[i] = u / (u + v + 1e-5f); }
    for (int k = 0; k < 2; k++) { auto w = r.hair; for (uint32_t i = 0; i < h.n; i++) if (!h.beside[i].empty()) { float s = 0; for (int j : h.beside[i]) s += w[j]; r.hair[i] = mix(w[i], s / h.beside[i].size(), .5f); } }
    // islands of skin behind the face that hair surrounds were never skin
    vector<int> seen(h.n, 0); for (uint32_t i = 0; i < h.n; i++) if (!seen[i] && r.hair[i] < .5f) {
        vector<int> group{(int)i}; seen[i] = 1; int rim = 0; V3 sum; for (size_t q = 0; q < group.size(); q++) { sum = sum + h.pos[group[q]]; for (int j : h.beside[group[q]]) if (r.hair[j] < .5f) { if (!seen[j]) seen[j] = 1, group.push_back(j); } else rim++; }
        V3 c = sum * (1.f / group.size()), lo{1e9f, 1e9f, 1e9f}, hi = lo * -1.f; for (int q : group) { V3 p = h.pos[q]; lo = {std::min(lo.x, p.x), std::min(lo.y, p.y), std::min(lo.z, p.z)}; hi = {std::max(hi.x, p.x), std::max(hi.y, p.y), std::max(hi.z, p.z)}; }
        float size = len(hi - lo); bool face = c.x > r.lo.x + .72f * deep; if (rim && (size < (face ? .5f : c.x < r.lo.x + .55f * deep ? 6.f : 2.6f)) && c.y > 96) for (int q : group) r.hair[q] = .8f + .001f * (q % 3); }
    // the colour of the hair alone, spread over what was wrong
    vector<float> w(h.n); for (uint32_t i = 0; i < h.n; i++) { V3 c = look(colour[i]); float s = len(c - a) / (len(c - a) + len(c - b) + 1e-5f); w[i] = r.hair[i] > .5f ? ramp((s - .45f) / .25f) + .001f : 0; r.clean[i] = colour[i]; }
    vector<V3> avg(h.n); vector<float> aw(h.n); for (uint32_t i = 0; i < h.n; i++) avg[i] = colour[i] * w[i], aw[i] = w[i];
    for (int k = 0; k < 14; k++) { auto a0 = avg; auto w0 = aw; for (uint32_t i = 0; i < h.n; i++) if (r.hair[i] > .5f) { V3 s = a0[i] * 2; float t = w0[i] * 2; for (int j : h.beside[i]) if (r.hair[j] > .5f) s = s + a0[j], t += w0[j]; float q = 1.f / (2 + h.beside[i].size()); avg[i] = s * q; aw[i] = t * q; } }
    for (uint32_t i = 0; i < h.n; i++) if (r.hair[i] > .5f) r.clean[i] = aw[i] > .02f ? avg[i] * (1 / aw[i]) : r.dark;
    return r;
}
static std::string job(IWICImagingFactory* wic, const vector<std::string>& a) {
    const int only = a[0].size() > 2 && a[0][1] == '!' ? a[0][0] - '0' : -1; Image im = read(wic, only < 0 ? a[0] : a[0].substr(2)); const int W = im.w, H = im.h; Head h(a[4]);
    auto pixel = [&](int x, int y) { uint8_t* q = im.at(x, y); return V3{q[0] / 255.f, q[1] / 255.f, q[2] / 255.f}; };
    vector<V3> colour(h.n); vector<int> many(h.n); vector<char> part(h.m.v.size(), only < 0), locks(h.n, 0); for (size_t k = 0; k < h.m.s.size(); k++) for (auto i : h.m.s[k].idx) { if ((int)k == only) part[i] = 1; if (k) locks[h.node[i]] = 1; } for (size_t i = 0; i < h.m.v.size(); i++) if (part[i]) { int x = (int)(h.m.v[i].uv[0] * W), y = (int)(h.m.v[i].uv[1] * H); V3 s; for (int j = -1; j < 2; j++) for (int k = -1; k < 2; k++) s = s + pixel(std::clamp(x + j, 0, W - 1), std::clamp(y + k, 0, H - 1)); colour[h.node[i]] = colour[h.node[i]] + s * (1 / 9.f); many[h.node[i]]++; }
    for (uint32_t i = 0; i < h.n; i++) colour[i] = colour[i] * (1.f / std::max(1, many[i]));
    Read r = sort_out(h, colour); auto known = [](Read& q, const Head& g, const vector<char>& locks) { q.two = true; for (uint32_t i = 0; i < g.n; i++) q.hair[i] = locks[i]; }; if (only >= 0) { known(r, h, locks); r.clean = colour; if (only == 1) { r.dark = median(colour); r.skin = {.95f, .70f, .55f}; } } const V3 ls = look(r.skin), lh = look(r.dark); const bool pale = lum(r.dark) > .38f; const float deep = r.hi.x - r.lo.x, tall = r.hi.y - r.lo.y;
    // how deep every point lies in the hair or under the brow
    vector<V3> nor(h.n); for (auto& s : h.m.s) for (size_t i = 0; i < s.idx.size(); i += 3) { int q[3]; for (int k = 0; k < 3; k++) q[k] = h.node[s.idx[i + k]]; V3 c = cross(h.pos[q[1]] - h.pos[q[0]], h.pos[q[2]] - h.pos[q[0]]); for (int k : q) nor[k] = nor[k] + c; } { V3 s; double t = 0; for (size_t i = 0; i < h.m.v.size(); i++) t += dot(nor[h.node[i]], h.m.v[i].n) > 0 ? 1 : -1; for (auto& q : nor) q = unit(q) * (t < 0 ? -1.f : 1.f); }
    vector<float> air(h.n, 1); { Bvh tree(h.m); for (uint32_t i = 0; i < h.n; i++) { V3 n = nor[i], u = unit(cross(std::fabs(n.y) < .9f ? V3{0, 1, 0} : V3{1, 0, 0}, n)), v = cross(n, u); float s = 0; for (int k = 0; k < 28; k++) { float z = std::sqrt(1 - (k + .5f) / 28), q = std::sqrt(1 - z * z), t = k * 2.399963f + i; s += tree.hit(h.pos[i] + n * .05f, u * (q * std::cos(t)) + v * (q * std::sin(t)) + n * z, 4.5f) / 4.5f; } air[i] = s / 28; } for (int k = 0; k < 2; k++) { auto w = air; for (uint32_t i = 0; i < h.n; i++) if (!h.beside[i].empty()) { float s = 0; for (int j : h.beside[i]) s += w[j]; air[i] = mix(w[i], s / h.beside[i].size(), .5f); } } }
    // the eyes: white patches in the front of the face, one on each side
    V3 eye[2]; float en[2] = {0, 0}; if (!pale || only == 0) { vector<V3> at[2]; for (uint32_t i = 0; i < h.n; i++) if (only < 0 || !locks[i]) { V3 p = h.pos[i], c = colour[i]; float hi = std::max({c.x, c.y, c.z}), lo = std::min({c.x, c.y, c.z}), z = std::fabs(p.z - r.crown.z); if (p.x > r.lo.x + .62f * deep && z > .9f && z < 5.5f && hi > .5f && (hi - lo) / hi < .24f && p.y > r.lo.y + .3f * tall && p.y < r.lo.y + .72f * tall) at[p.z > r.crown.z].push_back(p); } for (int s = 0; s < 2; s++) if (at[s].size() > 4) eye[s] = median(at[s]), en[s] = 1; if (en[0] && en[1] && std::fabs(eye[0].y - eye[1].y) > 1.2f) en[0] = en[1] = 0; if (en[0] + en[1] < 1.5f) en[0] = en[1] = 0; }
    auto strand = [&](V3 p) { V3 d = p - r.crown; float q = std::sqrt(d.x * d.x + d.z * d.z) + 1e-4f, fall = std::min(q, 9.f) * .16f + p.y * .15f; V3 o{d.x / q, 0, d.z / q}; float wob = .5f * noise(p * .55f); auto n = [&](float f, float l) { return noise({o.x * f + wob * f * .05f, fall * l, o.z * f + 31}); }; return .5f * n(15, 1) + .32f * n(34, 1.7f) + .18f * n(70, 2.6f); };
    auto pore = [&](V3 p) { return .6f * noise(p * 5.5f) + .4f * noise(p * 11.f); };
    auto tan = tangents(h.m); Image out = im, rel, shi; const int D = W / 2; rel.w = shi.w = D; rel.h = shi.h = D; rel.d.assign((size_t)D * D * 4, 255); shi.d = rel.d; for (size_t i = 0; i < (size_t)D * D; i++) { rel.d[i * 4] = rel.d[i * 4 + 1] = 128; shi.d[i * 4 + 1] = 150; shi.d[i * 4 + 2] = 0; }
    vector<u8> hitc((size_t)W * H, 0), hitd((size_t)D * D, 0); size_t mended = 0;
    // every triangle's patch of the picture, a little over its edge
    auto draw = [&](int N, bool colourPass) { auto& hit = colourPass ? hitc : hitd; for (auto& s : h.m.s) if (only < 0 || &s == &h.m.s[only]) for (size_t i = 0; i < s.idx.size(); i += 3) { const Vert* v[3]; int q[3]; float x[3], y[3]; for (int k = 0; k < 3; k++) { v[k] = &h.m.v[s.idx[i + k]]; q[k] = h.node[s.idx[i + k]]; x[k] = v[k]->uv[0] * N - .5f; y[k] = v[k]->uv[1] * N - .5f; }
        float area = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]); if (std::fabs(area) < 1e-7f) continue; float e = 0; for (int k = 0; k < 3; k++) e = std::max(e, std::hypot(x[k] - x[(k + 1) % 3], y[k] - y[(k + 1) % 3])); const float over = 1.3f * e / std::fabs(area);
        int x0 = (int)std::floor(std::min({x[0], x[1], x[2]}) - 1.5f), x1 = (int)std::ceil(std::max({x[0], x[1], x[2]}) + 1.5f), y0 = (int)std::floor(std::min({y[0], y[1], y[2]}) - 1.5f), y1 = (int)std::ceil(std::max({y[0], y[1], y[2]}) + 1.5f);
        for (int Y = std::max(0, y0); Y <= std::min(N - 1, y1); Y++) for (int X = std::max(0, x0); X <= std::min(N - 1, x1); X++) { float b1 = ((X - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (Y - y[0])) / area, b2 = ((x[1] - x[0]) * (Y - y[0]) - (X - x[0]) * (y[1] - y[0])) / area, b0 = 1 - b1 - b2, in = std::min({b0, b1, b2}); size_t at = (size_t)Y * N + X; if (in < -over) continue; u8 mark = in >= -1e-4f ? 2 : 1; if (hit[at] >= mark) continue; hit[at] = mark;
            float b[3] = {clampf(b0, 0, 1), clampf(b1, 0, 1), clampf(b2, 0, 1)}, bs = b[0] + b[1] + b[2]; for (float& f : b) f /= bs; V3 p, n, T, cl; float hair = 0, ao = 0; for (int k = 0; k < 3; k++) { p = p + v[k]->p * b[k]; n = n + v[k]->n * b[k]; T = T + V3{tan[s.idx[i + k]][0], tan[s.idx[i + k]][1], tan[s.idx[i + k]][2]} * b[k]; hair += r.hair[q[k]] * b[k]; ao += air[q[k]] * b[k]; cl = cl + r.clean[q[k]] * b[k]; } float side = tan[s.idx[i]][3]; float hw = only >= 0 ? (float)only : r.two ? ramp((hair - .44f) / .12f) : 0; if (only < 0 && hw > 0) { V3 l = look(pixel(std::min(W - 1, X * W / N), std::min(H - 1, Y * H / N))); float own = len(l - ls) / (len(l - ls) + len(l - lh) + 1e-5f), sure = ramp((std::min({r.hair[q[0]], r.hair[q[1]], r.hair[q[2]]}) - .56f) / .08f); hw *= std::max(sure, ramp((own - .5f) / .14f)); }
            float wet = 0; for (int k = 0; k < 2; k++) if (en[k] > 0) { V3 d = p - eye[k]; wet = std::max(wet, ramp(1.5f - std::sqrt(d.y * d.y / 1.1f + d.z * d.z / 3.2f + d.x * d.x / 6))); }
            if (colourPass) { V3 c = pixel(X, Y), l = look(c); float skinny = r.two && only < 0 ? 1 - ramp((len(l - ls) / (len(l - ls) + len(l - lh) + 1e-5f) - .38f) / .2f) : 0; float deepHair = r.two && only < 0 ? ramp((std::min({r.hair[q[0]], r.hair[q[1]], r.hair[q[2]]}) - .5f) / .08f) : 0; if (deepHair * skinny > .5f) mended++; c = mix(c, cl, deepHair * skinny);
                if (hw > 0) { c = mix(c, cl, .22f * hw * deepHair); float g = strand(p); c = c * mix(1, .72f + .56f * g, hw); float shine = ramp((g - .55f) / .25f); c = c + V3{1, .97f, .92f} * (.035f * shine * hw * (1 - wet)); }
                c = c * mix(1, mix(.62f, 1.f, ramp(ao * 1.5f)), hw > 0 ? .8f * hw + .45f * (1 - hw) : .45f); if (hw < 1 && wet < .5f) c = c * (1 + (pore(p) - .5f) * .012f * (1 - hw));
                uint8_t* o = out.at(X, Y); o[0] = (u8)(clampf(c.x, 0, 1) * 255 + .5f); o[1] = (u8)(clampf(c.y, 0, 1) * 255 + .5f); o[2] = (u8)(clampf(c.z, 0, 1) * 255 + .5f); }
            else { n = unit(n); T = unit(T - n * dot(n, T)); V3 B = cross(n, T) * side; const float e2 = .11f; auto f = [&](V3 z) { return hw > .01f ? strand(z) * .30f * hw : pore(z) * .006f * (1 - wet); }; float f0 = f(p), dx = (f(p + T * e2) - f0) / e2, dy = (f(p + B * e2) - f0) / e2; V3 g = unit(V3{-clampf(dx, -1, 1), -clampf(dy, -1, 1), 1}); uint8_t* o = rel.at(X, Y); o[0] = (u8)(g.x * 127 + 128); o[1] = (u8)(g.y * 127 + 128); o[2] = (u8)(g.z * 127 + 128);
                float rough = mix(.60f - .06f * (1 - pore(p)), .50f - .16f * ramp((f0 / std::max(.01f, .30f * hw) - .35f) / .4f), hw); rough = mix(rough, .10f, wet); o = shi.at(X, Y); o[0] = 255; o[1] = (u8)(rough * 255); o[2] = 0; } } }
        // what no triangle covers takes the nearest colour, so that no dark rim ever bleeds in
        Image* pics[2] = {colourPass ? &out : &rel, colourPass ? nullptr : &shi}; for (int k = 0; k < 6; k++) { vector<std::pair<int, int>> put; for (int Y = 0; Y < N; Y++) for (int X = 0; X < N; X++) if (!hit[(size_t)Y * N + X]) for (auto [dx, dy] : {std::pair{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) { int u = X + dx, w = Y + dy; if (u >= 0 && w >= 0 && u < N && w < N && hit[(size_t)w * N + u]) { put.push_back({Y * N + X, w * N + u}); break; } } for (auto [t, f] : put) { hit[t] = 1; for (Image* q : pics) if (q) memcpy(&q->d[(size_t)t * 4], &q->d[(size_t)f * 4], 4); } } };
    draw(W, true); draw(D, false); write(wic, a[1], out); write(wic, a[2], rel); write(wic, a[3], shi);
    if (only != 1) for (size_t j = 4; j + 1 < a.size(); j += 2) { Head g(a[j]); vector<V3> col(g.n); vector<int> cnt(g.n); for (size_t i = 0; i < g.m.v.size(); i++) { col[g.node[i]] = col[g.node[i]] + pixel(std::clamp((int)(g.m.v[i].uv[0] * W), 0, W - 1), std::clamp((int)(g.m.v[i].uv[1] * H), 0, H - 1)); cnt[g.node[i]]++; } for (uint32_t i = 0; i < g.n; i++) col[i] = col[i] * (1.f / std::max(1, cnt[i])); Read q = j == 4 ? r : sort_out(g, col); if (only == 0 && j > 4) { vector<char> l(g.n, 0); for (size_t k = 1; k < g.m.s.size(); k++) for (auto i : g.m.s[k].idx) l[g.node[i]] = 1; known(q, g, l); }
        if (q.two) { vector<V3> n(g.n); for (size_t i = 0; i < g.m.v.size(); i++) n[g.node[i]] = n[g.node[i]] + g.m.v[i].n; for (auto& x : n) x = unit(x); auto first = n; for (int k = 0; k < 5; k++) { auto w = n; for (uint32_t i = 0; i < g.n; i++) if (q.hair[i] > .5f) { V3 s = w[i] * 2; for (int t : g.beside[i]) if (dot(w[t], w[i]) > -.2f) s = s + w[t]; n[i] = unit(s, w[i]); } } for (size_t i = 0; i < g.m.v.size(); i++) { uint32_t k = g.node[i]; if (q.hair[k] > .5f) g.m.v[i].n = unit(mix(first[k], n[k], .75f), g.m.v[i].n); } }
        auto t = tangents(g.m); save(g.m, a[j + 1], &t); }
    std::stringstream o; o << a[1].substr(a[1].find_last_of("/\\") + 1) << "\thair " << (r.two ? "yes" : "no") << "\teyes " << (en[0] + en[1] > 1 ? "yes" : "no") << "\tmended " << mended << "\tskin " << (int)(r.skin.x * 255) << "," << (int)(r.skin.y * 255) << "," << (int)(r.skin.z * 255) << "\tback " << (int)(r.dark.x * 255) << "," << (int)(r.dark.y * 255) << "," << (int)(r.dark.z * 255); return o.str();
}
int main(int argc, char** argv) {
    if (argc < 3) return 1; vector<vector<std::string>> jobs; std::ifstream f(argv[1]); std::string l, x; while (std::getline(f, l)) { std::stringstream ss(l); vector<std::string> a; while (std::getline(ss, x, '\t')) a.push_back(x); if (a.size() >= 6) jobs.push_back(a); }
    std::atomic<size_t> next{0}; std::mutex lock; int bad = 0; vector<std::thread> t; for (int i = 0; i < atoi(argv[2]); i++) t.emplace_back([&] { CoInitializeEx(0, COINIT_MULTITHREADED); Com<IWICImagingFactory> wic; ok(CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&wic)), "pictures"); while (true) { size_t j = next++; if (j >= jobs.size()) return; std::string s; bool good = true; try { s = job(wic.p, jobs[j]); } catch (std::exception& e) { s = "FAILED " + jobs[j][0] + ": " + e.what(); good = false; } std::lock_guard g(lock); bad += !good; printf("%s\n", s.c_str()); } });
    for (auto& q : t) q.join(); fprintf(stderr, "%zu heads, %d failed\n", jobs.size(), bad); return bad ? 2 : 0;
}
