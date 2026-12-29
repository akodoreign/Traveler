// The painter of nature_forge: pictures of leaves, needles, blossoms, fronds, grass and bark, with their relief.
#pragma once
#include "png.h"
#include "mesh.h"
#include <functional>

struct Rng {
    uint64_t s; explicit Rng(uint64_t seed) : s(seed * 0x9E3779B97F4A7C15ull + 0x1234567) { for (int i = 0; i < 4; i++) next(); }
    uint32_t next() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return (uint32_t)(s >> 24); }
    float f() { return (next() & 0xffffff) / 16777216.f; }
    float in(float a, float b) { return a + (b - a) * f(); }
    float sign() { return next() & 64 ? 1.f : -1.f; }
    int n(int k) { return (int)(next() % (uint32_t)k); }
};
static const float PI_ = 3.14159265f;
static float mixf(float a, float b, float t) { return a + (b - a) * t; }
static V3 mix(V3 a, V3 b, float t) { return a + (b - a) * t; }
static V3 mul(V3 a, V3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static float smooth(float a, float b, float x) { x = clampf((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
static V3 hexColor(const std::string& s) { uint32_t u = (uint32_t)std::stoul(s.substr(s[0] == '#'), 0, 16); return {(u >> 16) / 255.f, (u >> 8 & 255) / 255.f, (u & 255) / 255.f}; }
static uint32_t hash2(int x, int y, int s) { uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u + (uint32_t)s * 2147483647u; h = (h ^ h >> 13) * 1274126177u; return h ^ h >> 16; }
static float rnd2(int x, int y, int s) { return (hash2(x, y, s) & 0xffffff) / 16777216.f; }
// value noise that repeats every px, py cells
static float noise(float x, float y, int px, int py, int s) {
    int i = (int)std::floor(x), j = (int)std::floor(y); float a = x - i, b = y - j; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b);
    auto w = [](int v, int p) { return p > 0 ? ((v % p) + p) % p : v; };
    float p = rnd2(w(i, px), w(j, py), s), q = rnd2(w(i + 1, px), w(j, py), s), r = rnd2(w(i, px), w(j + 1, py), s), t = rnd2(w(i + 1, px), w(j + 1, py), s);
    return mixf(mixf(p, q, a), mixf(r, t, a), b);
}
static float fbm(float x, float y, int px, int py, int s, int oct = 4) { float v = 0, a = .5f; for (int o = 0; o < oct; o++) { v += a * noise(x, y, px, py, s + o * 17); x *= 2; y *= 2; px *= 2; py *= 2; a *= .5f; } return v / (1 - std::pow(.5f, (float)oct)); }

struct Palette { vector<V3> leaf; V3 accent{1, 1, 1}; float share = 0; V3 bark[2]; V3 bloom[2]; float snow = 0; };

struct Canvas {
    int w, h; vector<V3> c, n; vector<float> a;
    Canvas(int W, int H) : w(W), h(H), c((size_t)W * H), n((size_t)W * H, V3{0, 0, 1}), a((size_t)W * H, 0.f) {}
    size_t at(int x, int y) const { return (size_t)y * w + x; }
};
struct P2 { float x, y; };
struct Cell { float x, y, w, h; };                             // one picture of the atlas, in texels

enum Shape { NEEDLE, OVATE, LANCE, MAPLE, HEART, SCALE, BLADE };
static float insideOf(Shape s, float u, float v, float W) {     // how deep inside (in lengths of the leaf)
    float av = std::fabs(v), t = clampf(u, 0, 1);
    float end = std::min(u + .004f, 1 - u + .004f);
    switch (s) {
    case NEEDLE: return std::min(W * (1 - .75f * t * t) - av, end);
    case OVATE: { float x = std::pow(t, .72f); return std::min(W * std::pow(std::sin(PI_ * x), .85f) * (1 - .25f * smooth(.75f, 1, t)) - av + .004f * std::sin(u * 95), end); }
    case HEART: { float x = std::pow(t, .5f); return std::min(W * std::pow(std::sin(PI_ * x), .75f) - av + .010f * std::sin(u * 70), end); }
    case LANCE: { float x = std::pow(t, .62f); return std::min(W * std::sin(PI_ * x) - av, end); }
    case SCALE: return std::min(W * std::sqrt(std::max(0.f, 1 - (t * 2 - 1) * (t * 2 - 1))) - av, end);
    case BLADE: return std::min(W * (1 - t) * (.55f + 1.1f * t * (1 - t) * 1.6f) + W * .25f * (1 - t) - av, end);
    case MAPLE: {
        float best = -1; static const float A[7] = {0, .80f, -.80f, 1.52f, -1.52f, 2.25f, -2.25f}, L[7] = {.62f, .56f, .56f, .42f, .42f, .22f, .22f};
        float x = u - .36f;
        for (int k = 0; k < 7; k++) { float c = std::cos(A[k]), z = std::sin(A[k]), a = (x * c + v * z) / L[k], b = std::fabs(-x * z + v * c); if (a < -.1f || a > 1) continue;
            float g = clampf(a, 0, 1), hw = L[k] * .235f * std::pow(std::sin(PI_ * std::pow(clampf(g * .86f + .14f, 0, 1), .85f)), .9f) * (1 + .13f * std::sin(g * 44)); best = std::max(best, std::min(hw - b, (1 - a) * L[k] * .6f)); }
        if (u > -.02f && u < .40f) best = std::max(best, .012f - av);                                       // its stalk
        return best; }
    }
    return -1;
}
struct LeafLook { V3 base, tip; float vein = .10f, tilt = .35f, shade = .30f; };
// A leaf from p, pointing along ang (0 = up the picture), len texels long. bend: how far its middle line curves.
static void leaf(Canvas& k, Cell cl, P2 p, float ang, float len, float W, Shape s, LeafLook look, float bend, Rng& r) {
    float dx = std::sin(ang), dy = -std::cos(ang), reach = len * 1.08f + 6, tx = r.in(-1, 1) * look.tilt, ty = r.in(-.6f, 1) * look.tilt, one = r.in(.9f, 1.08f);
    float side = s == MAPLE ? .72f : W + std::fabs(bend) + .03f;
    float ex = p.x + dx * len / 2, ey = p.y + dy * len / 2, hx = std::fabs(dx) * reach / 2 + std::fabs(dy) * side * len + 8, hy = std::fabs(dy) * reach / 2 + std::fabs(dx) * side * len + 8;
    int x0 = std::max((int)cl.x + 2, (int)(ex - hx)), x1 = std::min((int)(cl.x + cl.w) - 3, (int)(ex + hx)), y0 = std::max((int)cl.y + 2, (int)(ey - hy)), y1 = std::min((int)(cl.y + cl.h) - 3, (int)(ey + hy));
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
        float qx = x + .5f - p.x, qy = y + .5f - p.y, u = (qx * dx + qy * dy) / len, v = (qx * -dy + qy * dx) / len; v -= bend * u * u;
        float d = insideOf(s, u, v, W) * len; size_t i = k.at(x, y); if (s != MAPLE) d = std::min(d, std::min(u, 1.02f - u) * len);
        if (d < -7) continue;
        float cov = clampf(d + .5f, 0, 1);
        if (cov < 1 && k.a[i] > 0) { float sh = look.shade * (1 - clampf(-d / 7, 0, 1)); k.c[i] = k.c[i] * (1 - sh * (1 - cov)); }      // its shadow on what lies under it
        if (cov <= 0) continue;
        float t = clampf(u, 0, 1), cross_ = clampf(v / std::max(W, .02f), -1, 1);
        V3 c = mix(look.base, look.tip, t * t * .8f + .2f * t) * one;
        if (s != NEEDLE && s != SCALE && s != BLADE) {
            float rib = std::exp(-(v * len) * (v * len) / (len * .012f + .8f)); float veins = std::pow(.5f + .5f * std::cos((u - std::fabs(v) * .9f) * 52), 6.f);
            if (s == MAPLE) veins *= .35f;
            c = c * (1 + look.vein * (1.6f * rib + .5f * veins) - (cross_ > 0 ? .07f : 0));
        } else if (s == BLADE) c = c * (1 - .14f * (cross_ > 0) + .10f * std::exp(-cross_ * cross_ * 40));
        else c = c * (1.08f - .28f * cross_ * cross_);
        c = c * (1 - .22f * (1 - smooth(0, 3.2f, d)));                                                       // a darker rim keeps leaves apart
        float lx = tx + cross_ * .55f, ly = ty + (.5f - t) * .30f;                                          // each leaf has its own slope
        V3 nn = unit({lx * -dy + ly * dx, -(lx * dx + ly * dy), 1});
        k.c[i] = mix(k.c[i], c, k.a[i] > 0 ? cov : 1); k.n[i] = mix(k.n[i], nn, cov); k.a[i] = std::max(k.a[i], cov);
    }
}
static void twig(Canvas& k, Cell cl, P2 a, P2 b, float ra, float rb, V3 col, float snow = 0) {
    float L = std::hypot(b.x - a.x, b.y - a.y); if (L < .5f) return; float dx = (b.x - a.x) / L, dy = (b.y - a.y) / L, R = std::max(ra, rb) + 4 + snow * 6;
    int x0 = std::max((int)cl.x + 2, (int)(std::min(a.x, b.x) - R)), x1 = std::min((int)(cl.x + cl.w) - 3, (int)(std::max(a.x, b.x) + R)), y0 = std::max((int)cl.y + 2, (int)(std::min(a.y, b.y) - R)), y1 = std::min((int)(cl.y + cl.h) - 3, (int)(std::max(a.y, b.y) + R));
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
        float qx = x + .5f - a.x, qy = y + .5f - a.y, t = clampf((qx * dx + qy * dy) / L, 0, 1), v = std::hypot(qx - dx * t * L, qy - dy * t * L), rr = mixf(ra, rb, t), d = rr - v, off = qx * -dy + qy * dx; size_t i = k.at(x, y);
        float up = -(qy - dy * t * L), s = snow > 0 && up > 0 ? clampf(rr * .6f + snow * 3.6f * (.6f + .6f * noise(x * .09f, y * .05f, 0, 0, 5)) - v + .5f, 0, 1) : 0;
        float cov = std::max(clampf(d + .5f, 0, 1), s); if (cov <= 0) continue;
        V3 c = mix(col * (1.12f - .35f * (off / rr) * (off / rr)), V3{.93f, .96f, 1.f}, s), n = unit({-dy * off / rr * .8f, -dx * off / rr * .8f, 1});
        k.c[i] = mix(k.c[i], c, k.a[i] > 0 ? cov : 1); k.n[i] = mix(k.n[i], n, cov); k.a[i] = std::max(k.a[i], cov);
    }
}
static void dab(Canvas& k, Cell cl, P2 p, float R, V3 col, float lum = .25f) {                              // a round bud, berry or anther
    for (int y = std::max((int)cl.y + 2, (int)(p.y - R - 1)); y <= std::min((int)(cl.y + cl.h) - 3, (int)(p.y + R + 1)); y++) for (int x = std::max((int)cl.x + 2, (int)(p.x - R - 1)); x <= std::min((int)(cl.x + cl.w) - 3, (int)(p.x + R + 1)); x++) {
        float qx = (x + .5f - p.x) / R, qy = (y + .5f - p.y) / R, d = std::hypot(qx, qy), cov = clampf((1 - d) * R + .5f, 0, 1); if (cov <= 0) continue; size_t i = k.at(x, y);
        V3 c = col * (1 + lum * (-qx * .4f - qy * .9f) - .2f * d * d); k.c[i] = mix(k.c[i], c, k.a[i] > 0 ? cov : 1); k.n[i] = mix(k.n[i], unit({qx, -qy, .8f}), cov); k.a[i] = std::max(k.a[i], cov);
    }
}
// Five (or more) petals round a heart, turned a little away: flat = how much of it is seen.
static void blossom(Canvas& k, Cell cl, P2 p, float R, int petals, V3 heart, V3 rim, V3 anther, float notch, float flat, Rng& r) {
    float turn = r.in(0, 6.283f), lean = r.in(0, 6.283f), one = r.in(.93f, 1.04f), cl_ = std::cos(lean), sl = std::sin(lean);
    int B = (int)R + 9;
    for (int y = std::max((int)cl.y + 2, (int)p.y - B); y <= std::min((int)(cl.y + cl.h) - 3, (int)p.y + B); y++) for (int x = std::max((int)cl.x + 2, (int)p.x - B); x <= std::min((int)(cl.x + cl.w) - 3, (int)p.x + B); x++) {
        float qx = x + .5f - p.x, qy = y + .5f - p.y, a = qx * cl_ + qy * sl, b = (-qx * sl + qy * cl_) / flat, d = std::hypot(a, b), th = std::atan2(b, a) + turn;
        float f = th * petals / 6.28318f, w = (f - std::floor(f) - .5f) * 2; float edge = R * (1 - .52f * std::pow(std::fabs(w), 3.2f) - notch * std::exp(-w * w * 45));
        float in = edge - d; size_t i = k.at(x, y); if (in < -7) continue; float cov = clampf(in + .5f, 0, 1);
        if (cov < 1 && k.a[i] > 0) k.c[i] = k.c[i] * (1 - .28f * (1 - clampf(-in / 7, 0, 1)) * (1 - cov));
        if (cov <= 0) continue; float t = clampf(d / R, 0, 1);
        V3 c = mix(heart, rim, smooth(.05f, .55f, t)) * one * (1 - .13f * smooth(.55f, 1, std::fabs(w)) - .10f * (1 - smooth(0, 3, in))) * (1 + .03f * std::cos(w * 16) * t);
        float st = std::pow(.5f + .5f * std::cos(th * petals * 2.f), 8.f) * smooth(.12f, .2f, t) * (1 - smooth(.36f, .44f, t)); c = mix(c, heart * .85f, st * .6f);
        if (std::fabs(t - .40f) < .05f && std::cos(th * petals * 2.f) > .8f) c = anther; if (t < .10f) c = mix(anther, heart, .4f);
        V3 n = unit({std::cos(th - turn) * (.5f - t) * .9f + w * .25f, -std::sin(th - turn) * (.5f - t) * .9f, 1});
        k.c[i] = mix(k.c[i], c, k.a[i] > 0 ? cov : 1); k.n[i] = mix(k.n[i], n, cov); k.a[i] = std::max(k.a[i], cov);
    }
}
static V3 tone(const Palette& p, Rng& r, float light) {        // one of the leaf's colours: 0 dark .. 1 light
    float x = clampf(light + r.in(-.22f, .22f), 0, 1) * (p.leaf.size() - 1); int i = std::min((int)x, (int)p.leaf.size() - 2);
    V3 c = mix(p.leaf[i], p.leaf[i + 1], x - i); if (r.f() < p.share) c = mix(c, p.accent, r.in(.6f, 1)); return c;
}
static void snowOn(Canvas& k, Cell cl, float amount, int seed) {   // snow lying on what is painted: patches with a soft lower edge
    for (int y = (int)cl.y + 2; y < cl.y + cl.h - 2; y++) for (int x = (int)cl.x + 2; x < cl.x + cl.w - 2; x++) {
        size_t i = k.at(x, y); if (k.a[i] <= 0) continue; float n = fbm(x / 46.f, y / 34.f, 0, 0, seed, 4), s = smooth(.62f - amount * .5f, .74f - amount * .5f, n);
        k.c[i] = mix(k.c[i], V3{.90f, .945f, 1.f} * (.9f + .1f * n), s); k.n[i] = mix(k.n[i], V3{(n - .5f), .3f, 1}, s * .8f);
    }
}

// ---------------------------------------------------------------- the leaf atlas of a species
static P2 polar(P2 p, float ang, float d) { return {p.x + std::sin(ang) * d, p.y - std::cos(ang) * d}; }
static void grid(const std::string& kind, int& nx, int& ny) {
    if (kind == "willow" || kind == "fern" || kind == "plume") { nx = 4; ny = 1; } else if (kind == "blade" || kind == "cattail" || kind == "reed") { nx = 4; ny = 2; } else { nx = 2; ny = 2; }
}
static void bladeBunch(Canvas& k, Cell c, const Palette& p, Rng& r, int count, float width, float lean) {
    for (int i = 0; i < count; i++) {
        float t = (float)i / count, x = c.x + c.w * (.5f + r.in(-.30f, .30f)), a = (x - c.x - c.w / 2) / c.w * lean + r.in(-.10f, .10f), L = c.h * r.in(.55f, .96f) * (1 - .3f * std::fabs(a)); V3 q = tone(p, r, .15f + .75f * t);
        leaf(k, c, {x, c.y + c.h - 2}, a, L, width * c.w / L * r.in(.7f, 1.2f), BLADE, {q * .62f, q * 1.10f, .1f, .25f, .35f}, a * r.in(.1f, .7f) + r.in(-.05f, .05f), r);
    }
}
static void paintCell(Canvas& k, Cell c, const std::string& kind, const Palette& p, int which, Rng& r) {
    float S = c.w / 512; P2 mid{c.x + c.w / 2, c.y + c.h / 2}, foot{c.x + c.w / 2, c.y + c.h - 6};
    if (kind == "pine") {
        auto tuft = [&](P2 at, float dir, float spread, int count, float len, float light) { for (int i = 0; i < count; i++) { float t = (float)i / count, a = dir + spread * (r.f() * 2 - 1), L = len * r.in(.72f, 1.f) * (1 - .30f * t); V3 q = tone(p, r, light * (.35f + .65f * t));
                leaf(k, c, at, a, L, 2.7f * S / L, NEEDLE, {q * .72f, q * 1.12f, 0, .45f, .28f}, r.in(-.10f, .10f), r); } };
        if (which < 2) { for (int j = 0; j < 15; j++) { int ring = j < 9 ? 0 : j < 14 ? 1 : 2; float a = ring == 0 ? j * .698f + which : ring == 1 ? j * 1.257f + which * .5f : 0, d = (ring == 0 ? r.in(112, 146) : ring == 1 ? r.in(50, 78) : 0) * S; tuft(polar(mid, a, d), a, ring == 0 ? 1.7f : ring == 1 ? 2.2f : 3.15f, ring == 2 ? 95 : 66, (ring == 0 ? 112 : ring == 1 ? 108 : 104) * S, .42f + .20f * ring + r.in(-.06f, .12f)); }
            for (int j = 0; j < 4; j++) { P2 q = polar(mid, r.in(0, 6.28f), r.in(0, 100) * S); leaf(k, c, q, r.in(-.6f, .6f), 34 * S, .16f, LANCE, {V3{.62f, .42f, .22f}, V3{.86f, .70f, .45f}, .1f, .2f, .3f}, 0, r); } }
        else { twig(k, c, foot, polar(foot, 0, 300 * S), 9 * S, 4 * S, p.bark[0]); static const float D[7] = {330, 250, 260, 170, 185, 100, 300}, A[7] = {0, .62f, -.62f, .95f, -.95f, 0, .1f};
            for (int j = 0; j < 7; j++) { P2 q = polar({foot.x, foot.y - 40 * S}, A[j] * .7f + r.in(-.08f, .08f), D[j] * S * .9f); if (j < 5) twig(k, c, polar(foot, 0, D[j] * .5f * S), q, 5 * S, 3 * S, p.bark[0]); tuft(q, A[j], 1.35f, 95, 158 * S, .5f + .07f * j); } }
        if (p.snow > 0) snowOn(k, c, which == 0 || which == 2 ? p.snow : p.snow * .35f, 11 + which);
    } else if (kind == "sugi" || kind == "juniper") {
        bool ju = kind == "juniper"; int arms = ju ? 15 : 13;
        for (int j = 0; j < arms * 2 + 1; j++) {                                                            // branchlets off the stalk, lowest first
            float t = j / (arms * 2.f), a = (j & 1 ? 1 : -1) * mixf(ju ? 1.05f : 1.12f, .10f, t) + r.in(-.1f, .1f), L = c.w * (ju ? mixf(.50f, .32f, t) : mixf(.47f, .20f, t)) * r.in(.85f, 1.05f); if (j == arms * 2) { a = 0; L = c.w * .22f; }
            P2 q{foot.x + r.in(-4, 4) * S, foot.y - c.h * (ju ? .62f : .74f) * t}; float bend = (ju ? .10f : -.24f) * a; int N = ju ? 40 : 34;
            for (int i = 0; i < N; i++) { float u = (float)i / N, ang = a + bend * u * 1.6f; P2 s = polar(polar(q, a, L * u), a + 1.57f, bend * L * u * u * .8f); V3 g = tone(p, r, .15f + .50f * u + .30f * t); float n = (ju ? 27 : 36) * S * (1 - .45f * u) * r.in(.85f, 1.15f);
                for (int z = -1; z <= 1; z += 2) leaf(k, c, s, ang + z * (ju ? .55f : .72f), n, ju ? .19f : .085f, ju ? SCALE : LANCE, {g * .74f, g * 1.14f, .05f, .45f, .26f}, 0, r); }
            leaf(k, c, polar(q, a, L * .96f), a, 34 * S, .14f, LANCE, {tone(p, r, .9f), tone(p, r, 1.f) * 1.1f, .05f, .3f, .2f}, 0, r);
        }
        if (p.snow > 0 && which < 2) snowOn(k, c, p.snow, 31 + which);
    } else if (kind == "maple" || kind == "birch" || kind == "zelkova" || kind == "mulberry" || kind == "camellia") {
        bool ma = kind == "maple", bi = kind == "birch", ze = kind == "zelkova", ca = kind == "camellia"; int N = ma ? 34 : bi ? 74 : ze ? 80 : ca ? 34 : 22; float lo = ma ? 118 : bi ? 62 : ze ? 66 : ca ? 118 : 165, hi = ma ? 178 : bi ? 92 : ze ? 96 : ca ? 168 : 215;
        for (int j = 0; j < 7; j++) { float a = r.in(-1.2f, 1.2f); P2 m = polar(foot, a * .4f, 190 * S), e = polar(m, a, r.in(120, 230) * S); twig(k, c, foot, m, 5 * S, 3.4f * S, p.bark[0]); twig(k, c, m, e, 3.4f * S, 1.6f * S, p.bark[0]); }
        for (int i = 0; i < N; i++) { float t = (float)i / N, a = r.in(0, 6.283f), d = std::sqrt(r.f()) * (c.w * .5f - lo * S * .62f); P2 q = polar(mid, a, d); float L = r.in(lo, hi) * S, g = a + r.in(-.8f, .8f); if (bi) g = 3.14f + r.in(-1.2f, 1.2f); q = polar(q, g, -L * .45f); V3 col = tone(p, r, .10f + .85f * t);
            leaf(k, c, q, g, L, ma ? .5f : bi ? .30f : ze ? .22f : ca ? .27f : .36f, ma ? MAPLE : bi || (!ze && !ca) ? HEART : OVATE, {col * .86f, col * 1.10f, ca ? .16f : .12f, .42f, .34f}, r.in(-.09f, .09f), r); }
        if (ca) { auto flower = [&](P2 q, float R) { blossom(k, c, q, R, 6, p.bloom[0], p.bloom[1], {.98f, .80f, .25f}, .10f, .92f, r); blossom(k, c, q, R * .72f, 5, p.bloom[0], p.bloom[1] * 1.04f, {.98f, .80f, .25f}, .08f, .95f, r); for (int i = 0; i < 26; i++) dab(k, c, polar(q, r.in(0, 6.28f), r.in(0, R * .20f)), 4.5f * S, {1, .84f, .30f}); };
            if (which == 2) for (int i = 0; i < 4; i++) flower(polar(mid, i * 1.6f + .4f, 128 * S), 84 * S); if (which == 3) { flower(mid, 158 * S); } }
        if (p.snow > 0 && which < 2) snowOn(k, c, p.snow, 71 + which);
    } else if (kind == "cherry") {
        for (int j = 0; j < 6; j++) { float a = r.in(-1.1f, 1.1f); twig(k, c, foot, polar(polar(foot, a * .3f, 200 * S), a, 160 * S), 5 * S, 2 * S, p.bark[0]); }
        for (int i = 0; i < 4; i++) { float a = r.in(0, 6.283f); P2 q = polar(mid, a, r.in(150, 180) * S); V3 g = tone(p, r, .6f); leaf(k, c, q, a + r.in(-.5f, .5f), 74 * S, .22f, OVATE, {g, g * 1.15f, .12f, .4f, .3f}, 0, r); }
        for (int i = 0; i < 62; i++) { float t = i / 62.f, d = std::sqrt(r.f()) * 196 * S * (1 - .15f * t); P2 q = polar(mid, r.in(0, 6.283f), d); float dark = mixf(.90f, 1.04f, t); blossom(k, c, q, r.in(41, 58) * S, 5, p.bloom[0] * dark, p.bloom[1] * dark, {.96f, .78f, .38f}, .20f, r.in(.62f, 1.f), r); }
        for (int i = 0; i < 14; i++) dab(k, c, polar(mid, r.in(0, 6.283f), r.in(170, 236) * S), r.in(9, 14) * S, p.bloom[0] * .95f);
        if (p.snow > 0 && which < 2) snowOn(k, c, p.snow, 91 + which);
    } else if (kind == "willow") {                                                                           // strands hang: the picture's top is where they are tied
        for (int st = 0; st < 3; st++) { float x = c.x + c.w * (.5f + (st - 1) * .20f), a0 = r.in(-.02f, .02f), L = c.h * (st == 1 ? .985f : r.in(.72f, .92f)); P2 last{x, c.y + 3}; int N = 46;
            for (int i = 1; i <= N; i++) { float t = (float)i / N; P2 q{x + std::sin(t * 5 + st * 2 + which) * c.w * .035f + a0 * L * t, c.y + 3 + L * t * .95f}; twig(k, c, last, q, 2.6f * (1 - .6f * t), 2.4f * (1 - .6f * t), mix(p.bark[1], p.leaf[1], .4f + .5f * t)); last = q;
                float n = c.w * .42f * (1 - .35f * t) * r.in(.8f, 1.1f); for (int z = -1; z <= 1; z += 2) { V3 g = tone(p, r, .25f + .35f * t + .15f * st); leaf(k, c, q, 3.1416f + z * r.in(.35f, .75f), n, .075f, LANCE, {g * .85f, g * 1.12f, .12f, .4f, .28f}, -z * .12f, r); } } }
    } else if (kind == "twig") {                                                                             // bare twigs
        std::function<void(P2, float, float, float, int)> go = [&](P2 q, float a, float L, float R, int lv) { P2 e = q; int seg = 4; for (int i = 0; i < seg; i++) { P2 n = polar(e, a, L / seg); twig(k, c, e, n, R * (1 - .10f * i), R * (1 - .10f * (i + 1)), mix(p.bark[0], p.bark[1], r.in(.2f, .8f)), p.snow); e = n; a += r.in(-.16f, .16f); if (lv < 4 && i > 0) go(e, a + r.sign() * r.in(.4f, .85f), L * r.in(.48f, .66f), R * .62f, lv + 1); } if (lv < 4) go(e, a + r.in(-.3f, .3f), L * .6f, R * .6f, lv + 1); else if (p.share > 0 && r.f() < p.share) { V3 g = tone(p, r, .5f); leaf(k, c, e, r.in(2, 4), 40 * S, .26f, OVATE, {g * .85f, g * 1.1f, .1f, .4f, .3f}, .05f, r); } };
        for (int j = -1; j <= 1; j++) go(foot, j * .42f + r.in(-.1f, .1f), 215 * S, 7.5f * S, 1);
    } else if (kind == "fern") {
        int N = 26; float L = c.h * .97f; twig(k, c, foot, {foot.x, c.y + c.h * .04f}, 4, 1.4f, mix(p.leaf[1], p.bark[0], .5f));
        for (int i = 1; i < N; i++) { float t = (float)i / N, w = c.w * .49f * std::pow(std::sin(PI_ * std::pow(clampf(t * .94f + .05f, 0, 1), .55f)), .8f), y = foot.y - L * t; for (int z = -1; z <= 1; z += 2) { float a = z * mixf(1.42f, .85f, t); V3 g = tone(p, r, .25f + .6f * t); int M = 13;
                for (int j = 1; j <= M; j++) { float u = (float)j / M; P2 s = polar({foot.x, y}, a, w * u * .93f); float n = w * .26f * (1.05f - .8f * u) + 5; for (int q = -1; q <= 1; q += 2) leaf(k, c, s, a + q * .95f, n, .30f, OVATE, {g * .85f, g * 1.12f, .08f, .4f, .22f}, 0, r); } leaf(k, c, {foot.x, y}, a, w, .035f, NEEDLE, {g * .9f, g * 1.2f, 0, .1f, .1f}, 0, r); } }
    } else if (kind == "plume") {                                                                            // pampas and reed heads, silky
        float L = c.h * .96f; P2 last = foot; int N = 60; for (int i = 1; i <= N; i++) { float t = (float)i / N; P2 q{foot.x + std::pow(t, 3.f) * c.w * .16f * (which & 1 ? 1 : -1), foot.y - L * t}; twig(k, c, last, q, 4.2f * (1 - .5f * t), 4.2f * (1 - .5f * t), p.bark[1]); last = q; if (t < .42f) continue; float u = (t - .42f) / .58f, w = c.w * .40f * std::sin(PI_ * std::pow(clampf(u * .9f + .1f, 0, 1), .7f));
            for (int j = 0; j < 9; j++) { V3 g = mix(p.bloom[0], p.bloom[1], r.f()) * mixf(.82f, 1.05f, u); leaf(k, c, q, r.in(-.85f, .85f) + (which & 1 ? .15f : -.15f), w * r.in(.7f, 1.2f) + 12, .028f, NEEDLE, {g * .88f, g * 1.06f, 0, .5f, .16f}, r.in(-.25f, .25f), r); } }
    } else if (kind == "blade" || kind == "cattail" || kind == "reed") {                                                                            // 0-3 grass, 4-5 flower heads, 6 seed ears, 7 a broad leaf
        if (which < 4) bladeBunch(k, c, p, r, which < 2 ? 13 : 8, which < 2 ? .056f : .105f, which < 2 ? .95f : .50f);
        else if (which < 6) { P2 q{mid.x, mid.y}; blossom(k, c, q, c.w * .44f, which == 4 ? 9 : 6, p.bloom[0], p.bloom[1], {.98f, .80f, .24f}, .06f, .97f, r); if (which == 5) blossom(k, c, q, c.w * .27f, 5, p.bloom[0], p.bloom[1] * 1.03f, {.98f, .80f, .24f}, .05f, 1, r); for (int i = 0; i < 40; i++) dab(k, c, polar(q, r.in(0, 6.28f), r.in(0, c.w * .10f)), 4, mix(V3{.96f, .70f, .16f}, V3{1, .90f, .42f}, r.f())); }
        else if (which == 6 && kind == "cattail") { for (int s = 0; s < 2; s++) { float a = (s ? .13f : -.10f), L = c.h * (s ? .97f : .80f); P2 t = polar(foot, a, L); twig(k, c, foot, t, 4, 2, p.leaf[1]); for (int i = 0; i < 60; i++) { float u = i / 59.f, R = 21 * std::pow(std::sin(PI_ * (.08f + .84f * u)), .35f); V3 g = mix(p.bloom[0], p.bloom[1], r.f() * .8f); dab(k, c, polar(foot, a, L * (.60f + .28f * u)), R, g, .20f); } } }
        else if (which == 6 && kind == "reed") { for (int s = 0; s < 3; s++) { float a0 = (s - 1) * .20f, L = c.h * (s == 1 ? .96f : .84f); P2 last = foot; int N = 54; for (int i = 1; i <= N; i++) { float t = (float)i / N, a = a0 + (s == 0 ? -1 : 1) * .55f * t * t * t; P2 q = polar(last, a, L / N); twig(k, c, last, q, 3.2f * (1 - .5f * t), 3.0f * (1 - .5f * t), mix(p.leaf[1], p.bloom[0], t)); last = q; if (t < .40f) continue; float u = (t - .40f) / .60f, w = c.w * .20f * std::sin(PI_ * std::pow(clampf(u * .90f + .08f, 0, 1), .75f)) + 10;
            for (int j = 0; j < 10; j++) { V3 g = mix(p.bloom[0], p.bloom[1], .25f + .75f * r.f()) * mixf(.88f, 1.06f, u); leaf(k, c, q, a + r.in(-.75f, .75f), w * r.in(.7f, 1.2f), .045f, NEEDLE, {g * .90f, g * 1.08f, 0, .5f, .12f}, r.in(-.25f, .25f), r); } } } }
        else if (which == 6) { for (int s = 0; s < 3; s++) { float a = (s - 1) * .22f; twig(k, c, foot, polar(foot, a, c.h * .8f), 2.5f, 1.5f, p.leaf[2]); for (int i = 0; i < 34; i++) { float t = i / 34.f; P2 q = polar(foot, a, c.h * (.45f + .48f * t)); V3 g = mix(p.bloom[0], p.bloom[1], r.f()); leaf(k, c, q, a + (i & 1 ? .4f : -.4f), 34, .22f, OVATE, {g * .8f, g * 1.1f, .05f, .4f, .3f}, 0, r); } } }
        else { V3 g = tone(p, r, .6f); leaf(k, c, foot, 0, c.h * .96f, .15f, LANCE, {g * .7f, g * 1.1f, .16f, .3f, .3f}, .02f, r); }
    } else throw std::runtime_error("no leaf picture " + kind);
}
static void finish(Canvas& k) {                                // colour under the clear parts: nothing dark or grey bleeds in at a distance
    int nx = 8; (void)nx; vector<V3> c = k.c; vector<float> a = k.a; int w = k.w, h = k.h;
    vector<vector<V3>> C{c}; vector<vector<float>> A{a}; vector<std::pair<int, int>> S{{w, h}}; for (size_t i = 0; i < c.size(); i++) C[0][i] = c[i] * a[i];
    while (S.back().first > 1 && S.back().second > 1) { int W = S.back().first / 2, H = S.back().second / 2; vector<V3> d((size_t)W * H); vector<float> e((size_t)W * H); for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) for (int j = 0; j < 4; j++) { size_t q = (size_t)(y * 2 + j / 2) * W * 2 + x * 2 + j % 2; d[(size_t)y * W + x] = d[(size_t)y * W + x] + C.back()[q]; e[(size_t)y * W + x] += A.back()[q]; } C.push_back(d); A.push_back(e); S.push_back({W, H}); }
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { size_t i = k.at(x, y); if (a[i] >= .999f) continue; V3 f{.3f, .4f, .2f}; for (size_t l = 1; l < S.size(); l++) { size_t q = (size_t)std::min(y >> l, S[l].second - 1) * S[l].first + std::min(x >> l, S[l].first - 1); if (A[l][q] > .02f) { f = C[l][q] * (1 / A[l][q]); break; } } k.c[i] = mix(f, k.c[i], a[i] > 0 ? 1.f : 0.f); }
}
static u8 b8(float v) { return (u8)std::lround(clampf(v, 0, 1) * 255); }
static Image colourOf(const Canvas& k) { Image im; im.w = k.w; im.h = k.h; im.d.resize(k.c.size() * 4); for (size_t i = 0; i < k.c.size(); i++) { im.d[i * 4] = b8(k.c[i].x); im.d[i * 4 + 1] = b8(k.c[i].y); im.d[i * 4 + 2] = b8(k.c[i].z); im.d[i * 4 + 3] = b8(k.a[i]); } return im; }
static Image normalOf(const Canvas& k, float amount) { Image im; im.w = k.w; im.h = k.h; im.d.resize(k.c.size() * 4); for (size_t i = 0; i < k.c.size(); i++) { V3 n = k.a[i] > 0 ? unit({k.n[i].x * amount, k.n[i].y * amount, std::max(k.n[i].z, .2f)}) : V3{0, 0, 1}; im.d[i * 4] = b8(n.x * .5f + .5f); im.d[i * 4 + 1] = b8(n.y * .5f + .5f); im.d[i * 4 + 2] = b8(n.z * .5f + .5f); im.d[i * 4 + 3] = 255; } return im; }

// ---------------------------------------------------------------- bark: tiles both ways; round the trunk = across, up = up
struct Bark { Image colour, normal, matter; };
static Bark bark(const std::string& kind, const Palette& p, int seed) {
    const int W = 512, H = 1024; vector<float> hgt((size_t)W * H), cav(hgt.size()); vector<V3> col(hgt.size()); V3 d = p.bark[0], l = p.bark[1];
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        float u = (float)x / W, v = (float)y / H, h = .5f; V3 c = mix(d, l, .5f); float fine = fbm(u * 32, v * 64, 32, 64, seed + 9, 4);
        float wx = (fbm(u * 4, v * 8, 4, 8, seed, 3) - .5f), wy = (fbm(u * 4, v * 8, 4, 8, seed + 40, 3) - .5f);
        if (kind == "pine") {                                   // broad plates with deep dark cracks, orange on the young wood
            float X = u * 9 + wx * 1.6f, Y = v * 11 + wy * 1.9f, a = 9, b = 9; int id = 0; int ix = (int)std::floor(X), iy = (int)std::floor(Y);
            for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { int cx = ix + i, cy = iy + j, mx = ((cx % 9) + 9) % 9, my = ((cy % 11) + 11) % 11; float px = cx + .15f + .7f * rnd2(mx, my, seed + 3), py = cy + .15f + .7f * rnd2(mx, my, seed + 4), q = std::hypot(X - px, (Y - py) * .8f); if (q < a) { b = a; a = q; id = mx * 31 + my; } else if (q < b) b = q; }
            float gap = smooth(.0f, .22f, b - a), flake = noise(u * 26 + wx * 4, v * 34, 26, 34, seed + 6), big = noise(u * 3 + wx * 2, v * 3, 3, 3, seed + 12); h = gap * (.62f + .30f * rnd2(id, 1, seed)) + .20f * (fine - .5f) + .14f * smooth(.45f, .55f, flake) * gap; c = mix(d * .72f, mix(d, l, .18f + .45f * rnd2(id, 2, seed) + .38f * big), gap) * (.80f + .26f * fine + .14f * smooth(.45f, .55f, flake));
        } else if (kind == "cedar" || kind == "juniper") {      // long fibres, peeling strips
            float n = 0, X = u * (kind == "cedar" ? 14 : 10) + wx * (kind == "cedar" ? 1.6f : 3.f), k1 = noise(X, v * 3, kind == "cedar" ? 14 : 10, 3, seed + 5); n = 1 - std::fabs(k1 * 2 - 1); float k2 = 1 - std::fabs(noise(X * 3, v * 6, kind == "cedar" ? 42 : 30, 6, seed + 6) * 2 - 1); h = .65f * std::pow(n, .7f) + .30f * k2 + .12f * fine; c = mix(d * .55f, l, smooth(.25f, .95f, h)) * (.85f + .3f * fine);
        } else if (kind == "birch") {                           // white, with dark lenticels and black scars
            h = .55f + .08f * fine; c = mix(d, l, .75f + .25f * fine); float row = v * 40, id = std::floor(row), e = rnd2((int)id, 7, seed), X = u * 3 + e * 3; int cx = (int)std::floor(X); float s = rnd2(((cx % 3) + 3) % 3, (int)id, seed + 8), len_ = .10f + .5f * s, q = std::fabs(X - cx - .5f) / (len_ * .5f), t = std::fabs(row - id - .5f);
            float mark = s > .30f ? smooth(1, .5f, q + t * 1.9f) * (.45f + .55f * s) : 0; float scar = smooth(.70f, .78f, fbm(u * 5, v * 7, 5, 7, seed + 21, 4)) * .8f; mark = std::max(mark, scar); h -= .35f * mark; c = mix(c, V3{.16f, .13f, .13f}, mark * .9f); c = mix(c, V3{.93f, .74f, .56f}, .25f * smooth(.55f, .75f, fbm(u * 6, v * 9, 6, 9, seed + 33, 3)));
        } else if (kind == "cherry") {                          // satin, with bands of lenticels
            float row = v * 34 + wy * .8f, id = std::floor(row), e = rnd2(((int)id % 34 + 34) % 34, 3, seed), band = smooth(.35f, .12f, std::fabs(row - id - .5f)) * smooth(.40f, .62f, noise(u * 6 + e * 6, id, 6, 0, seed + 2)); float big = fbm(u * 3, v * 4, 3, 4, seed + 17, 4), cr = smooth(.86f, .97f, 1 - std::fabs(noise(u * 6 + wx * 2, v * 3, 6, 3, seed + 19) * 2 - 1)); h = .5f + .16f * band + .20f * fine + .5f * big - .35f * cr; c = mix(mix(d, l, .10f + .4f * fine + .7f * big), l * 1.05f, band * .38f) * (1 - .45f * cr);
        } else if (kind == "willow" || kind == "zelkova") {     // a net of ridges
            float X = u * 9 + wx * 2.6f, Y = v * 5 + wy * 1.2f, r1 = 1 - std::fabs(noise(X, Y, 9, 5, seed + 1) * 2 - 1), r2 = 1 - std::fabs(noise(X * 2, Y * 2, 18, 10, seed + 2) * 2 - 1); h = kind == "willow" ? 1 - .75f * std::pow(r1, 3.f) - .3f * std::pow(r2, 4.f) + .15f * fine : .55f + .25f * smooth(.5f, .56f, fbm(u * 5, v * 8, 5, 8, seed + 5, 4)) + .15f * fine; c = mix(d * .6f, l, smooth(.2f, .95f, h)) * (.85f + .3f * fine);
        } else if (kind == "dead") {                            // silver grain and long cracks
            float X = u * 18 + wx * 3, g = noise(X, v * 4, 18, 4, seed + 1), cr = smooth(.90f, .985f, 1 - std::fabs(noise(u * 9 + wx * 3, v * 4 + wy, 9, 4, seed + 2) * 2 - 1)), g2 = noise(u * 44 + wx * 7, v * 5, 44, 5, seed + 4); h = .5f + .3f * g + .18f * g2 - .5f * cr + .1f * fine; c = mix(mix(d, l, .10f + .5f * g + .4f * g2), d * .5f, cr) * (.88f + .24f * fine);
        } else if (kind == "stone") {                           // broken rock: slabs, seams, grit
            float a = fbm(u * 4, v * 8, 4, 8, seed + 1, 5), b2 = 1 - std::fabs(fbm(u * 3 + wx, v * 6 + wy, 3, 6, seed + 2, 4) * 2 - 1), cr = .45f * smooth(.955f, .998f, b2), g = noise(u * 90, v * 180, 90, 180, seed + 3), sp = smooth(.80f, .9f, noise(u * 60, v * 120, 60, 120, seed + 4)); h = .35f + .55f * a - .4f * cr + .12f * g; c = mix(d, l, clampf(.10f + 1.1f * a + .22f * (g - .5f), 0, 1)) * (1 - .45f * cr); c = mix(c, l * 1.15f, .35f * sp);
        } else if (kind == "bone") {
            float a = fbm(u * 5, v * 6, 5, 6, seed + 1, 4), g = noise(u * 40 + wx * 5, v * 6, 40, 6, seed + 2), cr = .4f * smooth(.965f, .998f, 1 - std::fabs(noise(u * 7 + wx * 3, v * 3 + wy, 7, 3, seed + 3) * 2 - 1)); h = .5f + .3f * a + .15f * g - .4f * cr; c = mix(d, l, clampf(.35f + .8f * a + .2f * (g - .5f), 0, 1)) * (1 - .4f * cr);
        } else if (kind == "clay") {
            float a = fbm(u * 6, v * 12, 6, 12, seed + 1, 4), g = noise(u * 80, v * 160, 80, 160, seed + 2), k = .5f + .5f * std::cos(v * 6.28318f * 26); h = .5f + .12f * k + .10f * g; c = mix(d, l, clampf(.25f + .8f * a, 0, 1)) * (.95f + .06f * k);
        } else if (kind == "lava") {                            // glowing rock under a broken black skin
            float a = fbm(u * 4 + wx, v * 6 + wy, 4, 6, seed + 1, 4), b2 = 1 - std::fabs(noise(u * 5 + wx * 3, v * 9 + wy * 3, 5, 9, seed + 2) * 2 - 1), hot = std::max(smooth(.62f, .97f, b2), smooth(.52f, .68f, a)); h = .7f - .45f * hot + .1f * fine; c = mix(V3{.24f, .08f, .08f} * (.7f + .6f * fine), mix(d, l, smooth(.5f, 1, hot)), smooth(.25f, .7f, hot));
        } else if (kind == "stalk") {
            float g = noise(u * 24, v * 2, 24, 2, seed + 1); h = .5f + .2f * g; c = mix(d, l, .35f + .45f * g + .2f * fine);
        } else {                                                // smooth: maple, camellia
            float s = noise(u * 16 + wx * 3, v * 3, 16, 3, seed + 1), s2 = noise(u * 40 + wx * 9, v * 6, 40, 6, seed + 2), cr = smooth(.88f, .98f, 1 - std::fabs(noise(u * 8 + wx * 3, v * 3 + wy, 8, 3, seed + 3) * 2 - 1)); h = .5f + .24f * s + .16f * s2 + .2f * fine + .4f * wx - .3f * cr; c = mix(d, l, .10f + .45f * s + .25f * s2 + .3f * fine) * (1 - .4f * cr); c = mix(c, V3{.62f, .68f, .56f}, .30f * smooth(.60f, .74f, fbm(u * 5, v * 9, 5, 9, seed + 13, 4)) * (.5f + fine));      // lichen
        }
        hgt[(size_t)y * W + x] = h; col[(size_t)y * W + x] = c;
    }
    vector<float> soft = hgt; for (int pass = 0; pass < 2; pass++) { vector<float> t = soft; const int R = 7; for (int y = 0; y < H; y++) { float s = 0; auto q = [&](int i) { return pass ? soft[(size_t)((i % H + H) % H) * W] : 0.f; }; (void)q; for (int x = 0; x < W; x++) { s = 0; for (int k = -R; k <= R; k++) s += pass ? soft[(size_t)((y + k + H) % H) * W + x] : soft[(size_t)y * W + (x + k + W) % W]; t[(size_t)y * W + x] = s / (2 * R + 1); } } soft = t; }
    Bark b; for (Image* im : {&b.colour, &b.normal, &b.matter}) { im->w = W; im->h = H; im->d.assign((size_t)W * H * 4, 255); }
    float deep = kind == "birch" ? 5.f : 11.f;
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { size_t i = (size_t)y * W + x; auto g = [&](int X, int Y) { return hgt[(size_t)((Y + H) % H) * W + (X + W) % W]; }; V3 n = unit({-(g(x + 1, y) - g(x - 1, y)) * deep * .5f, (g(x, y + 1) - g(x, y - 1)) * deep * .5f, 1}); float ao = clampf(1 + (hgt[i] - soft[i]) * 1.7f, .35f, 1.12f); V3 c = col[i] * mixf(1, ao, .55f);
        b.colour.d[i * 4] = b8(c.x); b.colour.d[i * 4 + 1] = b8(c.y); b.colour.d[i * 4 + 2] = b8(c.z); b.normal.d[i * 4] = b8(n.x * .5f + .5f); b.normal.d[i * 4 + 1] = b8(n.y * .5f + .5f); b.normal.d[i * 4 + 2] = b8(n.z * .5f + .5f); b.matter.d[i * 4] = b8(.90f - .12f * hgt[i]); b.matter.d[i * 4 + 1] = 0; b.matter.d[i * 4 + 2] = b8(std::min(ao, 1.f)); }
    return b;
}
