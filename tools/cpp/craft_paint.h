// The materials of the craft tools, painted into shared pictures: every weapon uses ARMS, hats, masks and small things use WEAR.
// Each picture has three sheets: colour (sRGB), relief (normal), shine (red roughness, green metal, blue shade in the hollows).
// Bands run along the picture (u repeats after 2048 points); v = 0..1 lies across a band.
#pragma once
#include "png.h"
#include "craft.h"
struct Px { V3 c{.5f, .5f, .5f}; float h = 0, rough = .6f, metal = 0, ao = 1; };
struct Band { std::string name; int y = 0, h = 0; };
#ifndef TRAVELER_SHEET_SIZE
#define TRAVELER_SHEET_SIZE 2048
#endif
static const int SHEET = TRAVELER_SHEET_SIZE, PAD = 5 * SHEET / 2048;
static vector<Band> bandsOf(const char* list) { vector<Band> b; std::stringstream s(list); std::string n; int h, y = 0; while (s >> n >> h) { b.push_back({n, y, h}); y += h; } if (y > SHEET) throw std::runtime_error("the picture is too small: " + std::to_string(y)); return b; }
static const char* ARMS = "suguha 96 notare 96 gunome 96 choji 96 tanto 96 steel 64 iron 96 ironcarved 96 gold 64 karakusa 112 ray 72 braid 56 cord 48 lacquer 80 makieblack 128 makiered 128 oak 128 bamboo 96 rattan 72 leather 72 bone 72 jade 72 rope 48 paper 64";
static const char* WEAR = "straw 256 ajiro 192 clothweave 128 brocade 160 linen 96 lacquer 96 gold 64 cord 48 rope 48 fur 64 gesso 128 wood 128 paper 64 fans 256 fansb 256";
static Strip band(const vector<Band>& b, const std::string& n) { for (auto& x : b) if (x.name == n) return {(x.y + PAD) / (float)SHEET, (x.y + x.h - PAD) / (float)SHEET}; throw std::runtime_error("no material " + n); }

static float hash1(int x, int y, int s) { uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u + (uint32_t)s * 2147483647u; h = (h ^ h >> 13) * 1274126177u; return ((h ^ h >> 16) & 0xffffff) / 16777216.f; }
static int wrapi(int a, int n) { a %= n; return a < 0 ? a + n : a; }
static float noise(float x, float y, int px, int py, int s) { int ix = (int)std::floor(x), iy = (int)std::floor(y); float a = x - ix, b = y - iy; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); auto H = [&](int i, int j) { return hash1(wrapi(i, px), py ? wrapi(j, py) : j, s); }; return mix(mix(H(ix, iy), H(ix + 1, iy), a), mix(H(ix, iy + 1), H(ix + 1, iy + 1), a), b); }
// u,v in 0..1; fu, fv: how many bumps across; both ends meet
static float fbm(float u, float v, int fu, int fv, int oct, int s) { float r = 0, k = .5f, all = 0; for (int i = 0; i < oct; i++) { r += k * noise(u * fu, v * fv, fu, fv, s + i * 17); all += k; k *= .55f; fu *= 2; fv *= 2; } return r / all; }
static V3 tone(float r, float g, float b) { return {toLinear(r / 255), toLinear(g / 255), toLinear(b / 255)}; }

// A drawing in black and white with soft edges, for engraving and gold painting; wraps round at both ends.
struct Ink {
    int w, h; vector<float> d; Ink(int w_, int h_) : w(w_), h(h_), d((size_t)w_ * h_, 0) {}
    void dot(float x, float y, float r, float k = 1) { int R = (int)std::ceil(r + 1); for (int j = -R; j <= R; j++) for (int i = -R; i <= R; i++) { int X = (int)std::floor(x) + i, Y = (int)std::floor(y) + j; if (Y < 0 || Y >= h) continue; float q = clampf(r + .5f - std::hypot(X + .5f - x, Y + .5f - y), 0, 1) * k; float& o = d[(size_t)Y * w + wrapi(X, w)]; o = std::max(o, q); } }
    void line(const vector<std::array<float, 2>>& p, float r0, float r1) { for (size_t i = 0; i + 1 < p.size(); i++) { float l = std::hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]); int n = std::max(1, (int)(l * 2)); for (int k = 0; k <= n; k++) { float t = (float)k / n, q = (i + t) / (p.size() - 1); dot(mix(p[i][0], p[i + 1][0], t), mix(p[i][1], p[i + 1][1], t), mix(r0, r1, q)); } } }
    void spiral(float x, float y, float r, float a0, float turns, float w0, float w1) { vector<std::array<float, 2>> p; int n = 60; for (int i = 0; i <= n; i++) { float t = (float)i / n, a = a0 + turns * TAU * t, q = r * (1 - t * .86f); p.push_back({x + q * std::cos(a), y + q * std::sin(a)}); } line(p, w0, w1); }
    void leaf(float x, float y, float a, float l, float w0) { int n = (int)(l * 2); for (int i = 0; i <= n; i++) { float t = (float)i / n; dot(x + std::cos(a) * l * t, y + std::sin(a) * l * t, w0 * std::sin(PI * std::pow(t, .7f)) + .2f); } }
    void blossom(float x, float y, float r, float a0) { for (int k = 0; k < 5; k++) { float a = a0 + TAU * k / 5; for (float t = .25f; t < 1; t += .06f) dot(x + std::cos(a) * r * t, y + std::sin(a) * r * t, r * .36f * std::sin(PI * std::min(t * .8f + .1f, 1.f))); } }
    float at(int x, int y) const { return d[(size_t)std::clamp(y, 0, h - 1) * w + wrapi(x, w)]; }
};
static void vines(Ink& k, int waves, float r) { float H = (float)k.h, L = (float)k.w / waves; for (int i = 0; i < waves; i++) for (int s = 0; s < 2; s++) { float x0 = L * i + (s ? L / 2 : 0), dir = s ? -1.f : 1.f; vector<std::array<float, 2>> p; for (int q = 0; q <= 24; q++) { float t = q / 24.f; p.push_back({x0 + L / 2 * t, H / 2 - dir * H * .30f * std::sin(PI * t)}); } k.line(p, r, r); k.spiral(x0 + L * .27f, H / 2 + dir * H * .04f, H * .25f, dir * -1.2f, dir * 1.35f, r, r * .7f); for (int q = 0; q < 5; q++) { float t = .1f + q * .2f; k.leaf(x0 + L / 2 * t, H / 2 - dir * H * .30f * std::sin(PI * t), -dir * (1.0f + q * .35f), H * .17f, r * 1.7f); } } }

static void paintBand(const Band& b, vector<Px>& px, int seed) {
    int W = SHEET, H = b.h; float in = (float)(H - 2 * PAD); const std::string& n = b.name; Ink ink(W, H);
    if (n == "karakusa" || n == "ironcarved") vines(ink, n == "karakusa" ? 10 : 8, H * .032f);
    if (n == "makieblack") { vines(ink, 5, 2.0f); for (int i = 0; i < 26; i++) ink.blossom(hash1(i, 1, 5) * W, H * (.15f + .7f * hash1(i, 2, 5)), 7 + 6 * hash1(i, 3, 5), hash1(i, 4, 5) * 6); }
    if (n == "makiered") { for (int i = 0; i < 9; i++) for (int j = 0; j < 3; j++) { float x = W * (i + .5f * (j % 2)) / 9.f + 20 * hash1(i, j, 9), y = H * (.2f + .3f * j); for (int q = 0; q < 4; q++) ink.line({{x - 60 + 14.f * q, y + 5.f * q}, {x + 60 - 9.f * q, y + 5.f * q}}, 1.5f, 1.5f); ink.spiral(x - 60, y - 6, 11, 1.5f, 1.1f, 1.6f, 1); ink.spiral(x + 62, y - 6, 9, 1.5f, -1.1f, 1.6f, 1); } }
    if (n == "brocade") { int m = 16; float L = (float)W / m; for (int i = 0; i < m; i++) for (int j = 0; j < 2; j++) { float x = L * (i + .5f * j), y = H * (j ? .75f : .25f); ink.blossom(x, y, L * .20f, .3f); for (int q = 0; q < 40; q++) { float a = TAU * q / 40; ink.dot(x + std::cos(a) * L * .33f, y + std::sin(a) * H * .20f, 1.3f); } } }
    vector<float> ht((size_t)W * H);
    #define EACH for (int y = 0; y < H; y++) for (int x = 0; x < W; x++)
    EACH {
        Px o; float u = (x + .5f) / W, v = (y + .5f - PAD) / in; float vw = v - std::floor(v); int yi = y;
        if (n == "suguha" || n == "notare" || n == "gunome" || n == "choji" || n == "tanto") {
            v = clampf(v, 0, 1); float d = 1 - v, s = u * 40, tip = step3(.86f, .97f, u); float hm = .24f;
            if (n == "suguha") hm = .25f + .02f * (fbm(u, 0, 30, 1, 3, 3) - .5f);
            if (n == "tanto") hm = .24f + .03f * std::sin(u * 30) * fbm(u, 0, 14, 1, 2, 8);
            if (n == "notare") hm = .26f + .085f * std::sin(s * 1.3f + 1.2f * std::sin(s * .23f)) + .02f * fbm(u, 0, 60, 1, 3, 4);
            if (n == "gunome") { float q = std::fabs(std::sin(s * 1.75f)); hm = .19f + .17f * std::pow(q, .7f) * (.75f + .5f * noise(s * .55f, 0, 22, 1, 6)); }
            if (n == "choji") { float a = noise(u * 90, 0, 90, 1, 11), c = std::pow(std::fabs(std::sin(u * PI * 62 + 2 * a)), .6f); hm = .17f + .20f * c * (.45f + .8f * a); }
            hm = mix(hm, .22f, tip);
            float hada = fbm(u, v + .05f * std::sin(u * 25), 26, 9, 4, 21) - .5f, run = std::fabs(std::sin((hada * 7 + v * 4) * PI)), mist = fbm(u, v, 220, 14, 2, 31) - .5f;
            float hard = step3(-.012f, .016f, hm - d + mist * .035f), line = std::exp(-std::pow((d - hm) / .018f, 2.f)), haze = std::exp(-std::max(0.f, d - hm) / .05f) * .5f;
            float ridge = step3(.30f, .325f, v); V3 ji = tone(150, 160, 174) * (1 + .10f * (run - .5f)), burn = tone(122, 131, 146), ha = tone(214, 219, 223) * (1 - .10f * (1 - v) + mist * .16f);
            o.c = mix(burn, ji, ridge); o.c = mix(o.c, tone(205, 211, 218), haze * ridge); o.c = mix(o.c, ha, hard); o.c = o.c + V3{.24f, .25f, .25f} * line;
            o.rough = mix(mix(.15f, .24f + .05f * run, ridge), .36f, hard); o.metal = mix(.60f, .40f, hard); o.h = -.25f * run * ridge * (1 - hard);
            float yok = std::exp(-std::pow((u - (.885f - .006f * v)) * W / 2.2f, 2.f)); if (n != "tanto") { o.c = o.c * (1 - .35f * yok); if (u > .887f) o.c = o.c + V3{.05f, .05f, .05f}; }
            float edge = step3(.975f, 1, v); o.c = mix(o.c, tone(238, 241, 243), edge); o.rough = mix(o.rough, .2f, edge);
        } else if (n == "steel") {
            float g = fbm(u, vw, 12, 40, 3, 41); o.c = tone(176, 184, 195) * (.92f + .16f * g); o.rough = .27f + .1f * g; o.metal = .62f; o.h = g * .4f;
        } else if (n == "iron" || n == "ironcarved") {
            float g = fbm(u, vw, 90, 5, 4, 51), big = fbm(u, vw, 40, 3, 2, 52), rust = step3(.60f, .78f, fbm(u, vw, 60, 4, 4, 53)); o.c = tone(132, 134, 145) * (.75f + .5f * g); o.rough = .50f + .16f * g; o.metal = .52f; o.h = big * 5 + g * 1.6f;
            o.c = mix(o.c, tone(112, 74, 52), rust * .45f); o.metal -= rust * .35f; o.rough += rust * .15f;
            if (n == "ironcarved") { float q = ink.at(x, y); o.c = mix(o.c, tone(214, 164, 74), q); o.rough = mix(o.rough, .28f, q); o.metal = mix(o.metal, .74f, q); o.h += q * 2.2f; }
        } else if (n == "gold" || n == "karakusa") {
            float g = fbm(u, vw, 60, 4, 3, 61); o.c = tone(222, 170, 78) * (.88f + .24f * g); o.metal = .74f; o.rough = .26f + .10f * g; o.h = g * .8f;
            if (n == "karakusa") { float cx = std::fmod(x + (y / 5 % 2) * 2.5f, 5.f) - 2.5f, cy = std::fmod((float)y, 5.f) - 2.5f, nan = clampf(1 - std::hypot(cx, cy) / 2.4f, 0, 1), q = ink.at(x, y); o.c = mix(tone(150, 98, 40) * (.65f + .6f * nan), tone(240, 192, 98), q); o.h = mix(nan * 1.3f, 5, q); o.rough = mix(.5f, .22f, q); o.ao = mix(.55f + .4f * nan, 1, q); }
        } else if (n == "ray") {
            float best = 9; float size = 0; float sx = x / 9.f, sy = y / 9.f; int cx = (int)std::floor(sx), cy = (int)std::floor(sy); int N = (W + 8) / 9; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { int a = cx + i, c = cy + j; float px_ = a + .5f + .55f * (hash1(wrapi(a, N), c, 71) - .5f) + (c & 1) * .5f, py_ = c + .5f + .5f * (hash1(wrapi(a, N), c, 72) - .5f), r = .36f + .2f * hash1(wrapi(a, N), c, 73), d = std::hypot(sx - px_, sy - py_) / r; if (d < best) { best = d; size = r; } }
            float k = clampf(1 - best * best * .8f, 0, 1); o.c = mix(tone(150, 138, 112), tone(244, 238, 220), std::sqrt(k)); o.h = std::sqrt(k) * 4 * size * 2; o.rough = .42f; o.ao = .6f + .4f * std::sqrt(k);
        } else if (n == "braid") {       // a flat silk band, plaited
            float a = std::fmod(x / 8.f + std::fabs(vw - .5f) * 6 + 64, 1.f), t = std::sin(PI * a), th = std::fabs(std::sin((x * .9f - std::fabs(vw - .5f) * in * 1.4f) * 1.1f)); o.c = V3{.86f, .86f, .86f} * (.62f + .42f * t) * (.93f + .1f * th); o.h = t * 2.4f + th * .4f; o.rough = .62f; o.ao = .65f + .35f * t;
        } else if (n == "cord" || n == "rope") {
            int turns = n == "cord" ? 128 : 96; float a = u * turns + vw * 2, f = a - std::floor(a), t = std::sin(PI * f), th = noise(x * .5f, (f * 9), W / 2, 0, 81); if (n == "cord") { o.c = V3{.86f, .86f, .86f} * (.5f + .5f * t) * (.92f + .16f * th); o.rough = .58f; } else { o.c = tone(196, 168, 118) * (.42f + .58f * t) * (.75f + .5f * th); o.rough = .9f; } o.h = t * 4 + th * .8f; o.ao = .5f + .5f * t;
        } else if (n == "lacquer") {
            float g = fbm(u, vw, 24, 3, 3, 91), sp = fbm(u, vw, 300, 12, 2, 92); o.c = V3{.90f, .90f, .90f} * (.94f + .1f * g); o.rough = .15f + .05f * g + .05f * step3(.68f, .8f, sp); o.h = g * .5f; 
        } else if (n == "makieblack" || n == "makiered") {
            float q = ink.at(x, y), sp = step3(.90f, .97f, hash1(x, y, 93)) * step3(.5f, .75f, fbm(u, vw, 12, 2, 3, 94)); V3 base = n == "makieblack" ? tone(17, 13, 15) : tone(122, 18, 15); o.c = mix(base, tone(214, 160, 66), std::max(q, sp * .8f)); o.rough = mix(.14f, .32f, q); o.metal = std::max(q, sp * .7f) * .74f; o.h = q * 1.6f;
        } else if (n == "oak" || n == "wood") {
            float wv = fbm(u, vw, 7, 3, 3, 101), g = std::fmod(vw * 9 + wv * 5.f, 1.f), ring = std::pow(g, 2.5f), fib = fbm(u, vw, 60, 64, 3, 102), pore = step3(.66f, .8f, fbm(u, vw, 130, 60, 2, 103)); o.c = mix(V3{1.0f, .95f, .88f}, V3{.46f, .36f, .29f}, ring * .7f + .25f * fib) * (1 - .35f * pore) * (.86f + .3f * wv); o.rough = .48f + .2f * fib; o.h = -ring * 1.1f - pore * 1.6f + fib * .7f; o.ao = 1 - .3f * pore;
        } else if (n == "bamboo") {
            float f = fbm(u, vw, 14, 60, 3, 111), sp = step3(.62f, .8f, fbm(u, vw, 40, 6, 4, 112)); o.c = mix(V3{1.0f, .95f, .86f}, V3{.70f, .56f, .42f}, f) * (1 - .25f * sp); o.rough = .32f + .14f * f; o.h = f * 1.1f;
        } else if (n == "rattan") {      // cane wound round and round
            float a = x / 10.6667f, f = a - std::floor(a), t = std::sqrt(clampf(1 - std::pow(2 * f - 1, 2.f), 0, 1)), g = noise(std::floor(a) * 3.f, vw * 7, 576, 7, 121); o.c = mix(tone(66, 34, 14), mix(tone(206, 146, 74), tone(176, 108, 48), g), std::sqrt(t)); o.h = t * 5; o.rough = .38f; o.ao = .4f + .6f * t;
        } else if (n == "leather") {
            float g = fbm(u, vw, 180, 7, 4, 131), cr = std::fabs(fbm(u, vw, 70, 3, 3, 132) - .5f) * 2; o.c = V3{.8f, .8f, .8f} * (.62f + .5f * g) * (.7f + .45f * step3(0, .2f, cr)); o.h = g * 2.4f + step3(0, .15f, cr) * 1.6f; o.rough = .58f + .14f * g; o.ao = .8f + .2f * step3(0, .12f, cr);
        } else if (n == "bone") {
            float g = fbm(u, vw, 30, 5, 4, 141), cr = std::fabs(fbm(u, vw, 24, 4, 4, 142) - .5f); o.c = mix(tone(232, 218, 184), tone(186, 158, 112), g * .8f); o.c = o.c * (.55f + .45f * step3(0, .02f, cr)); o.h = g * 2 + step3(0, .025f, cr) * 2; o.rough = .55f;
        } else if (n == "jade") {
            float g = fbm(u, vw, 36, 4, 5, 151), vein = std::pow(1 - std::fabs(fbm(u, vw, 20, 3, 4, 152) - .5f) * 2, 9.f); o.c = mix(tone(24, 118, 78), tone(110, 204, 146), g); o.c = mix(o.c, tone(206, 240, 208), vein * .55f); o.rough = .13f; o.h = g * .6f;
        } else if (n == "paper") {
            float f = fbm(u, vw, 160, 6, 3, 161), fib = step3(.7f, .85f, fbm(u, vw, 90, 30, 2, 162)); o.c = V3{.88f, .87f, .82f} * (.93f + .1f * f) * (1 - .1f * fib); o.rough = .86f; o.h = f * 1.2f + fib * .8f;
        } else if (n == "straw") {       // sedge laid side by side from the crown to the rim (v), stitched round
            float stalk = x / 8.f, f = stalk - std::floor(stalk), t = std::sin(PI * f), id = hash1((int)std::floor(stalk), 0, 171), g = noise(x * .35f, v * 24, 717, 0, 172), row = v * 13, rf = row - std::floor(row), st = std::exp(-std::pow((rf - .5f) / .10f, 2.f)) * (f > .25f && f < .8f && ((int)std::floor(stalk) & 1) ? 1.f : .35f);
            o.c = mix(V3{1.0f, .95f, .84f}, V3{.66f, .54f, .40f}, id * .7f + .3f * g) * (.45f + .55f * t); o.c = mix(o.c, o.c * .4f, st * .5f); o.h = t * 4 * (1 - .55f * st); o.rough = .72f; o.ao = .5f + .5f * t;
        } else if (n == "ajiro") {       // flat strips plaited, two over two
            int c = 16; int i = x / c, j = wrapi(y - PAD, 192) / c; bool over = wrapi(i - j, 4) < 2; float a = (x % c + .5f) / c, d = (wrapi(y - PAD, c) + .5f) / c, t = over ? d : a, l = over ? a : d; float prof = std::pow(std::sin(PI * clampf(t, .02f, .98f)), .4f); float g = over ? noise(x * .06f, y * .8f, 123, 0, 181) : noise(x * .8f, y * .06f, 1638, 0, 182); (void)l; o.c = mix(V3{1.0f, .95f, .86f}, V3{.70f, .59f, .46f}, g) * (.55f + .45f * prof) * (over ? 1.f : .86f); o.h = prof * 4; o.rough = .55f; o.ao = .5f + .5f * prof;
        } else if (n == "clothweave" || n == "linen") {
            int c = n == "linen" ? 6 : 4; int i = x / c, j = y / c; bool over = (i + j) & 1; float a = (x % c + .5f) / c, d = (y % c + .5f) / c, t = over ? std::sin(PI * d) : std::sin(PI * a), g = fbm(u, vw, 60, 6, 3, 191), slub = noise(x * .04f, (float)j, 82, 0, 192); o.c = V3{.84f, .84f, .84f} * (.74f + .26f * t) * (.88f + .18f * g + .08f * slub); o.h = t * 1.7f + slub; o.rough = .86f; o.ao = .8f + .2f * t;
        } else if (n == "brocade") {
            float q = ink.at(x, y), tw = std::fabs(std::sin((x + y) * .8f)); o.c = mix(V3{.42f, .42f, .42f}, V3{.95f, .88f, .62f}, q) * (.85f + .2f * tw); o.h = q * 2.6f + tw * .9f; o.rough = mix(.62f, .42f, q); o.metal = q * .35f;
        } else if (n == "fur") {
            float g = noise(x * .06f + 2 * noise(x * .02f, vw * 3, 41, 0, 201), v * 30, 123, 0, 202), h2 = noise(x * .02f, v * in * .7f, 41, 0, 203); o.c = V3{.85f, .85f, .85f} * (.45f + .6f * (g * .5f + h2 * .5f)); o.h = h2 * 3; o.rough = .7f;
        } else if (n == "gesso") {
            float g = fbm(u, vw, 40, 4, 4, 211), cr = std::fabs(fbm(u, vw, 30, 4, 5, 212) - .5f); o.c = V3{.90f, .90f, .90f} * (.94f + .09f * g) * (.80f + .2f * step3(0, .012f, cr)); o.rough = .28f + .08f * g; o.h = g * .8f + step3(0, .012f, cr) * .8f;
        }
        px[(size_t)y * W + x] = o; ht[(size_t)yi * W + x] = o.h;
    }
    #undef EACH
}

static const char* FANCOLORS[8] = {"3c60aa", "d4aa46", "967850", "a4362c", "467048", "f6ce5c", "c0cbdb", "f4efe2"};
// Eight fan leaves (512 x 256 each): u over the opened fan, v from the outer rim (0) to the ribs (1).
static void paintFans(vector<Px>& px, int y0) {
    for (int k = 0; k < 8; k++) {
        int X0 = (k % 4) * 512, Y0 = y0 + k / 4 * 256; Ink gold(2048, 256), dark(2048, 256), pale(2048, 256); V3 bg = hexColor(FANCOLORS[k]); auto R = [&](int a, int b) { return hash1(a, b, 300 + k); };
        if (k == 0) { for (int r = 0; r < 5; r++) for (int i = 0; i < 9; i++) for (int q = 3; q; q--) { float x = 64.f * i + (r & 1) * 32, y = 262.f - r * 26; Ink& t = q & 1 ? pale : dark; for (int s = 0; s <= 60; s++) { float a = PI + PI * s / 60; t.dot(x + std::cos(a) * 10.5f * q, y + std::sin(a) * 10.5f * q, 1.3f); } } for (float a = 0; a < TAU; a += .02f) for (float s = 0; s < 34; s += 2) gold.dot(390 + std::cos(a) * s, 72 + std::sin(a) * s, 2); }
        if (k == 1 || k == 7) { for (int i = 0; i < 9; i++) { float x = 512 * R(i, 1), y = 30 + 190 * R(i, 2); for (int q = 0; q < 5; q++) { pale.dot(x + 22.f * q, y + 6 * std::sin(q * 2.f), 13 + 6 * R(i, q + 5)); } } vector<std::array<float, 2>> b = {{20, 210}, {110, 160}, {200, 150}, {300, 96}, {420, 84}}; dark.line(b, 5, 1.5f); dark.line({{200, 150}, {250, 180}, {330, 186}}, 3, 1); for (int i = 0; i < 26; i++) { float t = R(i, 7); gold.blossom(90 + 340 * t, 170 - 90 * t + 60 * (R(i, 8) - .5f), 8 + 5 * R(i, 9), R(i, 3) * 6); } }
        if (k == 2) { for (int i = 0; i < 5; i++) { float x = 90 + 85.f * i; dark.line({{x, 256}, {x + 12, 130}, {x + 20, 20}}, 4, 2.5f); for (int q = 0; q < 9; q++) { float y = 40 + 200 * R(i, q), a = (R(i, q + 20) - .5f) * 2 + (q & 1 ? .4f : 2.7f); dark.leaf(x + 14, y, a, 42, 4.5f); } } }
        if (k == 3) { for (float a = 0; a < TAU; a += .012f) for (float s = 0; s < 74; s += 1.5f) gold.dot(256 + std::cos(a) * s, 118 + std::sin(a) * s * .8f, 1.6f); for (int i = 0; i < 6; i++) for (int q = 0; q < 3; q++) pale.line({{60.f + 80 * i + 14 * q, 176.f + 16 * (i % 3) + 6 * q}, {150.f + 80 * i - 12 * q, 176.f + 16 * (i % 3) + 6 * q}}, 2.2f, 2.2f); }
        if (k == 4) { dark.line({{0, 230}, {120, 190}, {230, 176}, {360, 120}, {512, 100}}, 8, 3); for (int i = 0; i < 9; i++) { float x = 40 + 52.f * i, y = 206 - 12.f * i; for (int q = 0; q < 34; q++) { float a = PI + PI * q / 34; pale.line({{x, y}, {x + std::cos(a) * 34, y + std::sin(a) * 24}}, .9f, .6f); } } }
        if (k == 5) { for (int i = 0; i < 7; i++) { float x = 40 + 74.f * i; for (int q = 0; q < 3; q++) dark.line({{x + 8.f * q, 256}, {x - 14 + 12.f * q, 190}, {x + 16, 140.f - 22 * q}, {x + 2, 96.f - 24 * q}}, 7.f - 2 * q, .6f); } for (int i = 0; i < 60; i++) gold.dot(512 * R(i, 1), 130 * R(i, 2), 1 + 1.6f * R(i, 3)); }
        if (k == 6) { for (int i = 0; i < 130; i++) pale.dot(512 * R(i, 1), 256 * R(i, 2), 1 + 3 * R(i, 3)); for (int i = 0; i < 5; i++) dark.line({{40.f + 110 * i, 256}, {100.f + 110 * i, 196.f - 20 * (i & 1)}, {160.f + 110 * i, 256}}, 2, 2); }
        for (int y = 0; y < 256; y++) for (int x = 0; x < 512; x++) {
            float u = x / 512.f, v = y / 256.f, g = fbm(u, v, 24, 12, 3, 320 + k), fl = step3(.965f, .985f, hash1(x / 3, y / 3, 330 + k)); Px o; float shade = 1 - .22f * v * v; V3 deep = bg * .42f, light = mix(bg, {.92f, .90f, .84f}, .72f);
            o.c = bg * ((.90f + .2f * g) * shade); o.c = mix(o.c, light, pale.at(x, y) * .85f); o.c = mix(o.c, k == 7 ? tone(60, 40, 34) : deep, dark.at(x, y) * .9f); float q = std::max(gold.at(x, y), fl * .7f); if (v < .035f || v > .965f) q = 1; o.c = mix(o.c, k == 1 ? tone(248, 226, 206) : tone(214, 162, 70), q); o.metal = k == 1 ? .1f * q : .85f * q; o.rough = mix(.74f, .34f, q); o.h = g * .8f + q * .8f; px[(size_t)(Y0 + y) * SHEET + X0 + x] = o;
        }
    }
}

static void paintSheets(const char* list, const std::string& to, void (*paint)(const Band&, vector<Px>&, int) = paintBand) {
    auto b = bandsOf(list); vector<Px> px((size_t)SHEET * SHEET); vector<std::thread> th; std::atomic<size_t> next{0};
    auto work = [&] { for (size_t i; (i = next++) < b.size();) { if (b[i].name.rfind("fans", 0) == 0) continue; vector<Px> part((size_t)SHEET * b[i].h); paint(b[i], part, 0); std::copy(part.begin(), part.end(), px.begin() + (size_t)b[i].y * SHEET); } };
    for (int i = 0; i < 4; i++) th.emplace_back(work); for (auto& t : th) t.join(); for (auto& x : b) if (x.name == "fans") paintFans(px, x.y);
    Image c, n, s; for (Image* i : {&c, &n, &s}) { i->w = i->h = SHEET; i->d.assign((size_t)SHEET * SHEET * 4, 255); }
    auto G = [](float v) { v = clampf(v, 0, 1); v = v <= .0031308f ? v * 12.92f : 1.055f * std::pow(v, 1 / 2.4f) - .055f; return (uint8_t)std::lround(v * 255); }; auto L = [](float v) { return (uint8_t)std::lround(clampf(v, 0, 1) * 255); };
    for (auto& x : b) for (int y = x.y; y < x.y + x.h; y++) for (int i = 0; i < SHEET; i++) { auto P = [&](int a, int d) -> Px& { return px[(size_t)std::clamp(d, x.y, x.y + x.h - 1) * SHEET + wrapi(a, SHEET)]; }; Px& p = P(i, y); float dx = (P(i + 1, y).h - P(i - 1, y).h) * .5f, dy = (P(i, y + 1).h - P(i, y - 1).h) * .5f; V3 q = unit({-dx * .5f, dy * .5f, 1}); auto C = c.at(i, y), N = n.at(i, y), S = s.at(i, y); C[0] = G(p.c.x); C[1] = G(p.c.y); C[2] = G(p.c.z); N[0] = L(q.x * .5f + .5f); N[1] = L(q.y * .5f + .5f); N[2] = L(q.z * .5f + .5f); S[0] = L(p.rough); S[1] = L(p.metal); S[2] = L(p.ao); }
    CoInitializeEx(0, COINIT_MULTITHREADED); Com<IWICImagingFactory> f; ok(CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&f)), "imaging");
    write(f.p, to + "_color_srgb.png", c); write(f.p, to + "_normal.png", n); write(f.p, to + "_shine.png", s);
}
