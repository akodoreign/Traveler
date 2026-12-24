// Clan crests: drawn as embroidery (cloth) or gilded relief (armour), and laid on the garments.
//   crests draw OUTDIR            writes OUTDIR/<clan>/crest.png and crest_hard.png: left tile the back, right tile the chest
//   crests lay JOBS.txt           a job a line: garment.mdl <tab> old decal.mdl <tab> new decal.mdl [<tab> "back": no crest on the chest]
// Laying takes the garment's own triangles under the crest, so it follows every fold; a crest that an opening would cut
// moves to the nearest whole piece of cloth. Pictures are linear light (only names ending in _srgb are read as sRGB).
#include "png.h"
#include "mesh.h"
#include <functional>
#include <filesystem>

struct P { float x, y; };
static P operator+(P a, P b) { return {a.x + b.x, a.y + b.y}; }
static P operator-(P a, P b) { return {a.x - b.x, a.y - b.y}; }
static P operator*(P a, float s) { return {a.x * s, a.y * s}; }
static float dot(P a, P b) { return a.x * b.x + a.y * b.y; }
static float len(P a) { return std::sqrt(dot(a, a)); }
static P polar(float r, float deg) { float a = deg * .01745329f; return {r * std::cos(a), -r * std::sin(a)}; }    // 0 right, 90 up
static float sat(float v) { return clampf(v, 0, 1); }
static F3 mix(F3 a, F3 b, float t) { return {a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t}; }

struct Shape { vector<P> at; vector<float> wide; bool area = false; F3 ink; float raise = .05f, grain = 0; };   // wide: half width
struct Crest { vector<Shape> s; F3 ground{}, ring{}; float disc = 0; };

static vector<P> curve(const vector<P>& c, bool closed, int steps = 10) {                                // Catmull-Rom
    vector<P> r; int n = (int)c.size();
    auto at = [&](int i) { return closed ? c[(i + n) % n] : c[std::clamp(i, 0, n - 1)]; };
    for (int i = 0; i < (closed ? n : n - 1); i++) for (int k = 0; k < steps; k++) {
        float t = (float)k / steps; P a = at(i - 1), b = at(i), d = at(i + 1), e = at(i + 2);
        r.push_back((b * 2 + (d - a) * t + (a * 2 - b * 5 + d * 4 - e) * (t * t) + (b * 3 - a - d * 3 + e) * (t * t * t)) * .5f);
    }
    if (!closed) r.push_back(c.back());
    return r;
}
struct Pen {
    Crest c;
    void stroke(vector<P> p, vector<float> w, F3 ink, float raise = .05f) {
        Shape s; s.at = curve(p, false); s.ink = ink; s.raise = raise; size_t n = s.at.size();
        for (size_t i = 0; i < n; i++) { float t = (float)i / (n - 1) * (w.size() - 1); int k = std::min((int)t, (int)w.size() - 2); s.wide.push_back(w[k] + (w[k + 1] - w[k]) * (t - k)); }
        c.s.push_back(s);
    }
    void area(vector<P> p, F3 ink, float raise = .07f, float grain = 45, bool round = true) { Shape s; s.at = round ? curve(p, true) : p; s.area = true; s.ink = ink; s.raise = raise; s.grain = grain; c.s.push_back(s); }
    void disc(P o, float r, F3 ink, float raise = .05f) { vector<P> p; for (int i = 0; i < 20; i++) p.push_back(o + polar(r, i * 18.f)); area(p, ink, raise, 20, false); }
    void feather(P from, P to, float bend, float w, F3 ink) {
        P d = to - from, side{-d.y, d.x}; stroke({from, from + d * .5f + side * bend, to}, {w * .55f, w, w * .95f, w * .1f}, ink, w);
    }
};
static F3 C(int r, int g, int b) { return {r / 255.f, g / 255.f, b / 255.f}; }                            // as seen (sRGB)

static Crest design(const std::string& clan, bool chest) {
    Pen d; const F3 gold = C(236, 186, 84), pale = C(246, 238, 218), dark = C(26, 20, 24), red = C(196, 34, 36);
    d.c.disc = .94f; d.c.ring = gold;
    if (clan == "lion") {
        d.c.ground = C(86, 24, 18); F3 amber = C(214, 130, 34), deep = C(168, 78, 22), face = C(250, 214, 128);
        for (int i = 0; i < 18; i++) { float a = i * 20.f + 10; d.feather(polar(.38f, a), polar(.86f, a + 12), .10f, .085f, deep); }
        for (int i = 0; i < 16; i++) { float a = i * 22.5f; d.feather(polar(.30f, a), polar(.70f, a + 13), .12f, .085f, amber); }
        for (int i = 0; i < 12; i++) { float a = i * 30.f + 15; d.feather(polar(.24f, a), polar(.54f, a + 12), .12f, .075f, gold); }
        for (float s : {-1.f, 1.f}) d.area({{s * .20f, -.34f}, {s * .38f, -.46f}, {s * .42f, -.26f}, {s * .30f, -.18f}}, amber);
        d.area({{0, -.38f}, {.26f, -.30f}, {.34f, -.04f}, {.24f, .24f}, {.12f, .42f}, {0, .46f}, {-.12f, .42f}, {-.24f, .24f}, {-.34f, -.04f}, {-.26f, -.30f}}, face, .12f, 90);
        for (float s : {-1.f, 1.f}) {
            d.stroke({{s * .05f, -.10f}, {s * .16f, -.17f}, {s * .29f, -.16f}}, {.015f, .04f, .012f}, deep);
            d.area({{s * .08f, -.03f}, {s * .17f, -.09f}, {s * .26f, -.06f}, {s * .17f, -.01f}}, dark, .02f, 0);
            d.area({{s * .02f, .16f}, {s * .15f, .15f}, {s * .20f, .25f}, {s * .10f, .33f}, {s * .02f, .30f}}, pale, .06f, 0);
            d.stroke({{0, .30f}, {s * .08f, .36f}, {s * .16f, .33f}}, {.02f, .018f, .006f}, dark, .01f);
        }
        d.area({{-.09f, .08f}, {.09f, .08f}, {.04f, .18f}, {0, .20f}, {-.04f, .18f}}, dark, .03f, 0);
        d.stroke({{0, -.30f}, {0, -.12f}, {0, .08f}}, {.01f, .035f, .02f}, gold);
    } else if (clan == "crab") {
        d.c.ground = C(14, 28, 66); d.c.ring = C(198, 208, 220); F3 shell = C(206, 218, 232), limb = C(156, 176, 204);
        for (float s : {-1.f, 1.f}) {
            for (int i = 0; i < 4; i++) { float y = .06f + i * .10f, o = i * .03f; d.stroke({{s * .28f, y}, {s * (.58f - o), y - .06f}, {s * (.76f - o * 2.4f), y + .22f}}, {.05f, .05f, .008f}, limb); }
            d.stroke({{s * .28f, -.04f}, {s * .58f, -.10f}, {s * .60f, -.36f}}, {.06f, .075f, .07f}, limb);
            d.area({{s * .50f, -.34f}, {s * .40f, -.56f}, {s * .46f, -.76f}, {s * .60f, -.84f}, {s * .55f, -.62f}, {s * .64f, -.52f}, {s * .74f, -.72f}, {s * .80f, -.50f}, {s * .70f, -.32f}}, shell, .07f, 80);
            d.stroke({{s * .10f, -.20f}, {s * .13f, -.34f}}, {.025f, .02f}, limb); d.disc({s * .13f, -.37f}, .05f, red);
        }
        d.area({{0, -.24f}, {.24f, -.20f}, {.42f, 0}, {.36f, .24f}, {.16f, .40f}, {0, .43f}, {-.16f, .40f}, {-.36f, .24f}, {-.42f, 0}, {-.24f, -.20f}}, shell, .14f, 90);
        d.stroke({{-.26f, .04f}, {0, -.04f}, {.26f, .04f}}, {.006f, .022f, .006f}, C(70, 96, 146), .01f);
        for (float s : {-1.f, 1.f}) d.disc({s * .12f, .14f}, .035f, C(70, 96, 146), .03f);
    } else if (clan == "crane") {
        d.c.ground = C(20, 70, 138); d.c.ring = C(214, 226, 240); F3 white = C(248, 250, 255), shade = C(178, 208, 238);
        for (float s : {-1.f, 1.f}) {
            for (int i = 0; i < 9; i++) { float a = -28 + i * 11.5f; P t = polar(.84f, a), b{s * (.10f + .035f * i), .28f - .055f * i}; d.feather(b, {s * t.x, t.y}, -s * .10f, .055f, i % 2 ? white : shade); }
            for (int i = 0; i < 6; i++) { float a = -14 + i * 15.f; P t = polar(.52f, a), b{s * (.08f + .03f * i), .24f - .05f * i}; d.feather(b, {s * t.x, t.y}, -s * .10f, .05f, i % 2 ? shade : white); }
        }
        for (int i = -2; i <= 2; i++) d.feather({i * .03f, .44f}, {i * .11f, .82f - std::abs(i) * .05f}, 0, .05f, i % 2 ? shade : dark);
        d.area({{0, -.02f}, {.13f, .14f}, {.12f, .38f}, {0, .54f}, {-.12f, .38f}, {-.13f, .14f}}, white, .1f, 90);
        d.stroke({{0, .10f}, {.10f, -.10f}, {-.06f, -.32f}, {.04f, -.56f}, {.12f, -.60f}}, {.075f, .055f, .045f, .045f, .05f}, white);
        d.stroke({{.12f, -.60f}, {.34f, -.52f}}, {.035f, .006f}, gold); d.area({{.04f, -.64f}, {.12f, -.70f}, {.18f, -.63f}, {.10f, -.62f}}, red, .03f, 0); d.disc({.14f, -.59f}, .014f, dark, .01f);
    } else if (clan == "dragon") {
        d.c.ground = C(8, 62, 46); F3 jade = C(92, 190, 140), belly = C(248, 220, 140);
        vector<P> b; vector<float> w; for (int i = 0; i <= 16; i++) { float t = i / 16.f; b.push_back(polar(.66f - .10f * t * t, 128 + t * 322)); w.push_back(.02f + .115f * std::sin(std::min(1.f, t * 1.25f) * 1.5708f)); }
        for (int i = 2; i < 34; i++) { float t = i / 34.f, a = 128 + t * 322, r = .66f - .10f * t * t + .10f * std::sin(std::min(1.f, t * 1.25f) * 1.5708f); d.stroke({polar(r - .02f, a), polar(r + .085f, a - 5)}, {.035f, .003f}, jade); }
        d.stroke({polar(.66f, 132), polar(.80f, 122), polar(.72f, 108)}, {.03f, .05f, .004f}, jade);
        d.stroke(b, w, gold, .11f);
        for (int i = 3; i < 40; i++) { float t = i / 41.f, a = 128 + t * 322, r = .66f - .10f * t * t, h = .02f + .10f * std::sin(std::min(1.f, t * 1.25f) * 1.5708f); d.stroke({polar(r - h * .8f, a), polar(r, a + 3.2f), polar(r + h * .8f, a)}, {.004f, .009f, .004f}, C(150, 96, 30), .004f); }
        for (float a : {205.f, 290.f, 350.f}) for (int k = -1; k <= 1; k++) d.stroke({polar(.54f, a), polar(.40f, a + 6), polar(.27f, a + k * 17)}, {.045f, .035f, .004f}, gold);
        P h = polar(.55f, 86);                                                     // the head, turned to the pearl in the middle
        for (int i = 0; i < 6; i++) d.stroke({h + P{.06f, 0}, h + P{.18f, -.08f + i * .04f}, h + P{.33f, -.20f + i * .075f}}, {.04f, .035f, .003f}, jade);
        d.stroke({h + P{.02f, -.08f}, h + P{.14f, -.22f}, h + P{.30f, -.25f}}, {.03f, .022f, .004f}, belly); d.stroke({h + P{-.04f, -.09f}, h + P{.03f, -.25f}, h + P{.16f, -.33f}}, {.03f, .02f, .004f}, belly);
        d.area({h + P{.12f, -.10f}, h + P{-.06f, -.13f}, h + P{-.22f, -.03f}, h + P{-.35f, .04f}, h + P{-.33f, .12f}, h + P{-.18f, .11f}, h + P{-.28f, .20f}, h + P{-.12f, .20f}, h + P{.05f, .15f}, h + P{.14f, .04f}}, gold, .09f, 80);
        d.area({h + P{-.12f, -.02f}, h + P{-.04f, -.07f}, h + P{0, -.01f}, h + P{-.06f, .02f}}, pale, .02f, 0); d.disc(h + P{-.05f, -.02f}, .02f, red, .01f);
        d.stroke({h + P{-.32f, .06f}, h + P{-.46f, .04f}, h + P{-.44f, .22f}, h + P{-.34f, .26f}}, {.016f, .013f, .010f, .003f}, belly);
        d.disc({0, .06f}, .11f, pale, .1f);
    } else if (clan == "phoenix") {
        d.c.ground = C(112, 14, 22); F3 flame = C(244, 132, 34), sun = C(252, 206, 92), rose = C(222, 66, 32);
        for (int i = -2; i <= 2; i++) {
            float s = i < 0 ? -1.f : 1.f, a = std::abs((float)i); P tip{i * .27f, .80f - a * a * .055f};
            d.stroke({{i * .03f, .26f}, {i * .06f + s * .03f * a, .50f}, tip}, {.04f, .05f, .03f}, i % 2 ? rose : flame); d.disc(tip, .075f, sun, .06f); d.disc(tip, .035f, C(40, 90, 150), .02f);
        }
        for (float s : {-1.f, 1.f}) {
            for (int i = 0; i < 9; i++) { float a = -8 + i * 10.5f; P t = polar(.85f - .01f * i, a); d.feather({s * (.08f + .04f * i), .20f - .055f * i}, {s * t.x, t.y}, s * .12f, .055f, i % 2 ? flame : rose); }
            for (int i = 0; i < 6; i++) { float a = 2 + i * 14.f; P t = polar(.52f, a); d.feather({s * (.07f + .03f * i), .18f - .05f * i}, {s * t.x, t.y}, s * .12f, .05f, i % 2 ? sun : flame); }
        }
        d.area({{0, -.10f}, {.13f, .06f}, {.11f, .26f}, {0, .40f}, {-.11f, .26f}, {-.13f, .06f}}, sun, .1f, 90);
        d.stroke({{0, .02f}, {.07f, -.16f}, {-.03f, -.34f}, {.02f, -.50f}, {.09f, -.53f}}, {.08f, .06f, .05f, .05f, .055f}, sun);
        d.stroke({{.09f, -.53f}, {.21f, -.50f}, {.24f, -.43f}}, {.032f, .024f, .004f}, C(255, 236, 190));
        for (int i = 0; i < 3; i++) d.stroke({{.04f, -.56f}, {-.03f - .06f * i, -.68f + .02f * i}, {-.01f - .10f * i, -.80f + .06f * i}}, {.016f, .018f, .003f}, flame);
        d.disc({.10f, -.54f}, .014f, dark, .01f);
    } else if (clan == "scorpion") {
        d.c.ground = C(24, 6, 12); F3 body = C(206, 26, 38), lit = C(238, 74, 62);
        for (float s : {-1.f, 1.f}) {
            for (int i = 0; i < 4; i++) d.stroke({{s * .10f, .02f + i * .09f}, {s * .34f, -.04f + i * .13f}, {s * (.52f - i * .02f), .10f + i * .17f}}, {.028f, .03f, .004f}, body);
            d.stroke({{s * .08f, -.10f}, {s * .34f, -.12f}, {s * .46f, -.36f}}, {.04f, .055f, .05f}, body);
            d.area({{s * .40f, -.34f}, {s * .30f, -.52f}, {s * .36f, -.72f}, {s * .48f, -.80f}, {s * .45f, -.60f}, {s * .52f, -.52f}, {s * .62f, -.70f}, {s * .66f, -.50f}, {s * .56f, -.32f}}, lit, .07f, 80);
        }
        vector<P> t{{0, .36f}, {.03f, .52f}, {.16f, .66f}, {.36f, .68f}, {.55f, .57f}, {.67f, .38f}, {.70f, .16f}};
        t = curve(t, false, 2);
        for (int i = (int)t.size() - 1; i >= 0; i--) d.disc(t[i], .115f - i * .0035f, i % 2 ? lit : body, .08f);
        d.disc({.70f, .06f}, .088f, lit, .07f); d.stroke({{.70f, .02f}, {.69f, -.12f}, {.54f, -.20f}}, {.06f, .042f, .003f}, gold);
        for (int i = 4; i >= 0; i--) { float y = -.12f + i * .105f, r = .13f + .045f * std::sin((i + 1) * .55f); d.area({{0, y - .075f}, {r, y - .03f}, {r * .94f, y + .06f}, {0, y + .085f}, {-r * .94f, y + .06f}, {-r, y - .03f}}, i % 2 ? lit : body, .07f, 90); }
        d.area({{0, -.30f}, {.12f, -.24f}, {.15f, -.12f}, {0, -.06f}, {-.15f, -.12f}, {-.12f, -.24f}}, body, .08f, 90);
        for (float s : {-1.f, 1.f}) d.disc({s * .05f, -.20f}, .024f, gold, .02f);
    } else if (clan == "unicorn") {
        d.c.ground = C(66, 24, 104); d.c.ring = C(222, 206, 240); F3 coat = C(250, 246, 255), mane = C(188, 146, 226), mane2 = C(148, 96, 200);
        for (int i = 0; i < 9; i++) { float k = i / 8.f; P b{.06f + .20f * k, -.46f + .80f * k}; d.stroke({b, b + P{.22f, -.10f + .10f * k}, b + P{.34f, .12f}, b + P{.54f - .20f * k, .10f + .10f * k}}, {.05f, .06f, .045f, .003f}, i % 2 ? mane : mane2); }
        d.area({{.10f, -.52f}, {-.06f, -.44f}, {-.20f, -.26f}, {-.44f, .02f}, {-.60f, .12f}, {-.58f, .28f}, {-.44f, .32f}, {-.28f, .22f}, {-.12f, .20f}, {-.10f, .40f}, {-.20f, .74f}, {.10f, .84f}, {.40f, .72f}, {.36f, .34f}, {.28f, -.10f}, {.24f, -.38f}}, coat, .13f, 70);
        d.area({{.02f, -.46f}, {.08f, -.70f}, {.20f, -.44f}}, coat, .05f, 80);
        d.stroke({{-.12f, -.36f}, {-.46f, -.78f}}, {.05f, .004f}, gold); for (int i = 1; i < 6; i++) { P c = P{-.12f, -.36f} + P{-.34f, -.42f} * (i / 6.f); float h = .045f * (1 - i / 6.f); d.stroke({c + P{-h, h * .4f}, c + P{h, -h * .4f}}, {.007f, .007f}, C(150, 96, 30), .003f); }
        for (int i = 0; i < 4; i++) d.stroke({{.12f + i * .03f, -.50f + i * .05f}, {.02f, -.38f + i * .04f}, {-.02f + i * .02f, -.20f + i * .07f}}, {.03f, .035f, .003f}, i % 2 ? mane2 : mane);
        d.area({{-.18f, -.12f}, {-.10f, -.18f}, {-.03f, -.13f}, {-.10f, -.09f}}, dark, .02f, 0); d.disc({-.50f, .16f}, .018f, dark, .01f); d.stroke({{-.56f, .25f}, {-.46f, .24f}, {-.38f, .19f}}, {.004f, .010f, .004f}, mane2, .004f);
    } else if (clan == "mantis") {
        d.c.ground = C(6, 70, 74); F3 leaf = C(140, 206, 96), lit = C(202, 236, 142);
        for (float s : {-1.f, 1.f}) {
            d.stroke({{s * .06f, -.02f}, {s * .40f, -.14f}, {s * .52f, -.50f}}, {.05f, .06f, .05f}, leaf); d.stroke({{s * .52f, -.50f}, {s * .72f, -.36f}, {s * .70f, -.06f}, {s * .58f, .10f}}, {.055f, .06f, .04f, .003f}, lit);
            for (int i = 0; i < 5; i++) d.stroke({{s * (.67f - i * .005f), -.32f + i * .08f}, {s * (.57f - i * .005f), -.30f + i * .08f}}, {.016f, .002f}, gold);
            d.stroke({{s * .08f, .16f}, {s * .44f, .18f}, {s * .66f, .48f}}, {.035f, .035f, .004f}, leaf); d.stroke({{s * .07f, .30f}, {s * .34f, .42f}, {s * .44f, .74f}}, {.035f, .035f, .004f}, leaf);
            d.stroke({{s * .04f, -.60f}, {s * .14f, -.78f}, {s * .34f, -.82f}}, {.014f, .012f, .003f}, lit);
        }
        d.area({{0, -.02f}, {.15f, .20f}, {.13f, .52f}, {0, .84f}, {-.13f, .52f}, {-.15f, .20f}}, lit, .11f, 90); d.stroke({{0, .04f}, {0, .40f}, {0, .78f}}, {.012f, .02f, .004f}, leaf, .02f);
        d.area({{0, -.40f}, {.08f, -.20f}, {.08f, .02f}, {0, .08f}, {-.08f, .02f}, {-.08f, -.20f}}, leaf, .07f, 90);
        d.area({{-.20f, -.60f}, {0, -.64f}, {.20f, -.60f}, {.08f, -.44f}, {0, -.36f}, {-.08f, -.44f}}, lit, .08f, 80); for (float s : {-1.f, 1.f}) d.disc({s * .15f, -.57f}, .055f, gold, .05f);
    } else if (clan == "imperial") {
        d.c.ground = C(20, 60, 40); F3 light = C(255, 224, 130);
        for (int i = 0; i < 16; i++) { float a = i * 22.5f + 11.25f; d.stroke({polar(.2f, a), polar(.60f, a), polar(.84f, a)}, {.05f, .12f, .09f}, C(204, 140, 44), .06f); }
        for (int i = 0; i < 16; i++) { float a = i * 22.5f; d.stroke({polar(.16f, a), polar(.55f, a), polar(.78f, a)}, {.03f, .105f, .085f}, light, .08f); }
        d.disc({0, 0}, .17f, gold, .1f); for (int i = 0; i < 8; i++) d.disc(polar(.09f, i * 45.f), .026f, light, .02f);
    } else if (clan == "ronin") {                                                  // the crest was cut away: a few cut threads
        d.c.disc = 0; F3 old = C(150, 132, 104);
        if (!chest) for (int i = 0; i < 26; i++) { float a = i * 13.85f, r = .74f + .03f * std::sin(i * 2.3f); if (i % 5 == 3 || (i > 7 && i < 12)) continue; d.stroke({polar(r, a), polar(r + .02f, a + 4), polar(r + .03f * std::sin(i * 4.1f), a + 8.5f)}, {.004f, .014f, .004f}, old, .012f); }
    } else if (clan == "peasant") {                                                // a sprig of rice, sewn on by someone at home
        d.c.disc = 0; F3 green = C(110, 138, 62), rice = C(224, 186, 96);
        if (chest) {
            d.stroke({{-.30f, .60f}, {-.06f, .06f}, {.24f, -.42f}}, {.022f, .02f, .008f}, green); d.stroke({{-.20f, .34f}, {-.46f, .04f}, {-.50f, -.28f}}, {.01f, .04f, .003f}, green); d.stroke({{-.12f, .20f}, {.22f, .14f}, {.46f, .34f}}, {.01f, .04f, .003f}, green);
            for (int i = 0; i < 7; i++) { P b = P{-.02f, .0f} + P{.045f, -.075f} * (float)i; float s = i % 2 ? 1.f : -1.f; d.feather(b, b + P{s * .13f + .05f, -.08f}, 0, .038f, rice); }
        }
    } else d.c.disc = 0;
    return d.c;
}

static float hash(int x, int y) { uint32_t h = x * 374761393u + y * 668265263u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 65535) / 65535.f; }
static float lin(float c) { return c <= .04045f ? c / 12.92f : std::pow((c + .055f) / 1.055f, 2.4f); }

static void render(Image& im, int x0, int size, const Crest& c, bool hard) {
    const float px = 2.f / size; vector<F3> col((size_t)size * size, F3{0, 0, 0}); vector<float> cover((size_t)size * size, 0);
    auto put = [&](int x, int y, F3 ink, float a) { size_t i = (size_t)y * size + x; col[i] = cover[i] > 0 ? mix(col[i], ink, a) : ink; cover[i] = std::max(cover[i], a); };
    const P sun{-.55f, -.83f};
    auto shade = [&](F3 ink, float slopeX, float slopeY, float thread, float edge) {      // light from above on the raised thread or metal
        float l = (slopeX * sun.x + slopeY * sun.y), g = hard ? 1 + l * .75f + .25f * std::pow(std::max(0.f, l), 3.f) : (1 + l * .42f) * (1 + thread * .15f);
        g *= .55f + .45f * edge; return F3{sat(ink[0] * g), sat(ink[1] * g), sat(ink[2] * g)};
    };
    if (c.disc > 0) for (int y = 0; y < size; y++) for (int x = 0; x < size; x++) {
        P p{(x + .5f) * px - 1, (y + .5f) * px - 1}; float r = len(p), a = sat((c.disc - r) / px + .5f); if (a <= 0) continue;
        float t = std::sin((p.x + p.y) * 150) * .5f + (hash(x / 2, y / 2) - .5f) * .7f; put(x, y, shade(c.ground, 0, 0, t, 1), a);
        float q = (r - (c.disc - .045f)) / .045f, a2 = sat((1 - std::abs(q)) * .045f / px + .5f);      // the cord round it
        float ang = std::atan2(p.y, p.x); if (a2 > 0) { P n = p * (1 / std::max(r, 1e-4f)); put(x, y, shade(c.ring, n.x * q, n.y * q, std::sin(ang * 90 + q * 2.2f) * 1.6f, sat((1 - std::abs(q)) * 2.5f)), a2); }
    }
    for (auto& s : c.s) {
        float lx = 9, ly = 9, hx = -9, hy = -9, w = 0; for (float v : s.wide) w = std::max(w, v); for (P p : s.at) { lx = std::min(lx, p.x); ly = std::min(ly, p.y); hx = std::max(hx, p.x); hy = std::max(hy, p.y); }
        const float rim = .014f; w += rim + px * 2;
        int ax = std::max(0, (int)((lx - w + 1) / px)), ay = std::max(0, (int)((ly - w + 1) / px)), bx = std::min(size - 1, (int)((hx + w + 1) / px)), by = std::min(size - 1, (int)((hy + w + 1) / px));
        size_t n = s.at.size(); vector<float> along(n + 1, 0); for (size_t i = 1; i <= n; i++) along[i] = along[i - 1] + len(s.at[i % n] - s.at[i - 1]);
        float gc = std::cos(s.grain * .01745f), gs = std::sin(s.grain * .01745f);
        for (int y = ay; y <= by; y++) for (int x = ax; x <= bx; x++) {
            P p{(x + .5f) * px - 1, (y + .5f) * px - 1}; float best = 9, seg = 0, half = 0; P away{0, 0}; bool in = false;
            for (size_t i = 0; i < (s.area ? n : n - 1); i++) {
                P a = s.at[i], b = s.at[(i + 1) % n], e = b - a, f = p - a; float t = sat(dot(f, e) / std::max(dot(e, e), 1e-12f)); P o = f - e * t; float d = len(o), wide = s.area ? 0 : s.wide[i] + (s.wide[i + 1] - s.wide[i]) * t;
                if (d - wide < best) { best = d - wide; seg = along[i] + (along[i + 1] - along[i]) * t; half = wide; away = o; }
                if (s.area && (a.y > p.y) != (b.y > p.y) && p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x) in = !in;
            }
            float d = s.area ? (in ? -best : best) : best; float under = sat((rim - d) / px + .5f); if (under <= 0) continue;
            put(x, y, mix(c.disc > 0 ? c.ground : s.ink, F3{0, 0, 0}, .62f), under * (c.disc > 0 ? 1.f : .0f + (d < 0)));      // the dark line that parts it from its neighbours
            float a = sat(-d / px + .5f); if (a <= 0) continue;
            float deep = sat(-d / (s.area ? s.raise : std::max(half, 1e-3f))), slope = std::sqrt(sat(1 - deep)); float l = std::max(len(away), 1e-5f); P out = away * ((s.area && in ? -1.f : 1.f) / l);
            float t = s.area ? std::sin((p.x * gc + p.y * gs) * 150) : std::sin(seg * 150 + (s.area ? 0 : dot(p, {1, 1}) * 12)); t += (hash(x, y) - .5f) * .5f;
            put(x, y, shade(s.ink, out.x * slope, out.y * slope, t, sat(.25f + deep * 3)), a);
        }
    }
    for (int y = 0; y < size; y++) for (int x = 0; x < size; x++) {
        size_t i = (size_t)y * size + x; uint8_t* o = im.at(x0 + x, y); for (int k = 0; k < 3; k++) o[k] = (uint8_t)std::lround(sat(lin(col[i][k])) * 255); o[3] = (uint8_t)std::lround(cover[i] * 255);
    }
}

static void drawAll(const std::string& dir) {
    ok(CoInitializeEx(0, COINIT_MULTITHREADED), "com"); Com<IWICImagingFactory> f; ok(CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&f)), "wic");
    vector<std::pair<std::string, bool>> todo; for (auto c : {"crab", "crane", "dragon", "lion", "phoenix", "scorpion", "unicorn", "mantis", "imperial", "ronin", "peasant", "eta"}) for (bool h : {false, true}) todo.push_back({c, h});
    vector<Image> im(todo.size()); vector<std::thread> crew; std::atomic<size_t> next{0};
    for (int t = 0; t < 12; t++) crew.emplace_back([&] { for (size_t i; (i = next++) < todo.size();) {
        const int S = 512; im[i].w = S * 2; im[i].h = S; im[i].d.assign((size_t)S * S * 8, 0); for (int k = 0; k < 2; k++) render(im[i], k * S, S, design(todo[i].first, k), todo[i].second);
    } });
    for (auto& t : crew) t.join();
    for (size_t i = 0; i < todo.size(); i++) { std::string d = dir + "/" + todo[i].first; std::filesystem::create_directories(d); write(f.p, d + (todo[i].second ? "/crest_hard.png" : "/crest.png"), im[i], true); }
}

// ---------------------------------------------------------------- laying the crests on
static std::string lay(const std::string& cloth, const std::string& old, const std::string& out, bool backOnly) {
    Mesh g = load(cloth), d = load(old), r = d; r.v.clear(); r.s.assign(1, {}); r.bones = g.bones; r.weights = g.weights; std::string said;
    for (int tile = 0; tile < (backOnly ? 1 : 2); tile++) {
        // Where the old patch lies: position = O + U * u + V * v, fitted over its points (u, v = -1..1 inside the tile).
        double a[3][3] = {}, b[3][3] = {}; int n = 0; V3 nn{};
        for (auto& v : d.v) if ((v.uv[0] > .5f) == (tile == 1)) {
            double q[3] = {1, (v.uv[0] - .25 - .5 * tile) * 4, (v.uv[1] - .5) * 2}; for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) { a[i][j] += q[i] * q[j]; b[i][j] += q[i] * v.p[j]; } nn = nn + v.n; n++;
        }
        if (n < 9) continue;
        for (int i = 0; i < 3; i++) { double p = a[i][i]; if (std::abs(p) < 1e-9) return "a flat patch"; for (int j = 0; j < 3; j++) { a[i][j] /= p; b[i][j] /= p; } for (int k = 0; k < 3; k++) if (k != i) { double f = a[k][i]; for (int j = 0; j < 3; j++) { a[k][j] -= f * a[i][j]; b[k][j] -= f * b[i][j]; } } }
        V3 O{(float)b[0][0], (float)b[0][1], (float)b[0][2]}, U{(float)b[1][0], (float)b[1][1], (float)b[1][2]}, V{(float)b[2][0], (float)b[2][1], (float)b[2][2]};
        auto arm = [&](uint32_t i) {                         // cloth that goes with the arm is no place for a crest
            float w = 0; for (auto& q : g.v[i].w) if (q.second > 0 && q.first < (int)g.bones.size()) { auto& n = g.bones[q.first]; if (!n.rfind("upper", 0) || !n.rfind("fore", 0) || !n.rfind("hand", 0)) w += q.second; } return w > .4f; };
        float half = (len(U) + len(V)) * .5f; V3 N = unit(cross(U, V)); if (dot(N, nn) < 0) N = N * -1;
        V3 X = unit(U), Y = unit(V - X * dot(V, X)); if (half < .3f) continue;
        // The outermost cloth over a wider field, as a height map.
        const int R = 96; float step = (half + 9) * 2 / R; vector<float> top(R * R, -1e9f), turn(R * R, 0);
        struct T { uint32_t i[3]; float x[3], y[3], z[3]; bool arm; }; vector<T> tri;
        for (auto& s : g.s) for (size_t i = 0; i + 2 < s.idx.size(); i += 3) {
            T t; V3 fn{}; for (int k = 0; k < 3; k++) { t.i[k] = s.idx[i + k]; V3 p = g.v[t.i[k]].p - O; t.x[k] = dot(p, X); t.y[k] = dot(p, Y); t.z[k] = dot(p, N); fn = fn + g.v[t.i[k]].n; }
            float face = dot(unit(fn), N); if (face < .15f) continue; if (t.arm = arm(t.i[0]) || arm(t.i[1]) || arm(t.i[2])) face = 0; float lim = half + 9; if (std::min({t.x[0], t.x[1], t.x[2]}) > lim || std::max({t.x[0], t.x[1], t.x[2]}) < -lim || std::min({t.y[0], t.y[1], t.y[2]}) > lim || std::max({t.y[0], t.y[1], t.y[2]}) < -lim) continue;
            if (std::max({t.z[0], t.z[1], t.z[2]}) < -9 || std::min({t.z[0], t.z[1], t.z[2]}) > 9) continue;
            tri.push_back(t); auto cell = [&](float v) { return (int)std::floor((v + lim) / step); }; float den = (t.y[1] - t.y[2]) * (t.x[0] - t.x[2]) + (t.x[2] - t.x[1]) * (t.y[0] - t.y[2]); if (std::abs(den) < 1e-9f) continue;
            for (int y = std::max(0, cell(std::min({t.y[0], t.y[1], t.y[2]}))); y <= std::min(R - 1, cell(std::max({t.y[0], t.y[1], t.y[2]}))); y++) for (int x = std::max(0, cell(std::min({t.x[0], t.x[1], t.x[2]}))); x <= std::min(R - 1, cell(std::max({t.x[0], t.x[1], t.x[2]}))); x++) {
                float px = (x + .5f) * step - lim, py = (y + .5f) * step - lim, w0 = ((t.y[1] - t.y[2]) * (px - t.x[2]) + (t.x[2] - t.x[1]) * (py - t.y[2])) / den, w1 = ((t.y[2] - t.y[0]) * (px - t.x[2]) + (t.x[0] - t.x[2]) * (py - t.y[2])) / den, w2 = 1 - w0 - w1;
                if (w0 < -.02f || w1 < -.02f || w2 < -.02f) continue; float z = w0 * t.z[0] + w1 * t.z[1] + w2 * t.z[2]; if (z > top[y * R + x]) { top[y * R + x] = z; turn[y * R + x] = face; }
            }
        }
        auto whole = [&](float cx, float cy) {              // how much of the crest would lie on one even piece of cloth
            int good = 0, all = 0; float lim = half + 9; for (int y = 0; y < R; y++) for (int x = 0; x < R; x++) {
                float px = (x + .5f) * step - lim - cx, py = (y + .5f) * step - lim - cy; if (px * px + py * py > half * half * .92f) continue; all++; int i = y * R + x; if (top[i] < -1e8f || turn[i] < .3f) continue;
                bool even = true; for (int k : {-1, 1, -R, R}) { int j = i + k; if (j < 0 || j >= R * R || top[j] < -1e8f || std::abs(top[j] - top[i]) > .35f + step * 2.2f) even = false; } good += even;
            } return all ? (float)good / all : 0.f; };
        float bx = 0, by = 0, first = whole(0, 0), best = first - 0, was = first;
        for (float y = -7; y <= 7; y += .7f) for (float x = -7; x <= 7; x += .7f) { if (tile == 0 && std::abs(x) > .1f) continue; float w = whole(x, y), score = std::min(w, .985f) - (tile ? .018f : .04f) * std::sqrt(x * x + y * y); if (score > best + .01f) { best = score; bx = x; by = y; was = w; } }
        if (was < .45f) { said += " skipped"; for (auto& s : d.s) for (size_t i = 0; i + 2 < s.idx.size(); i += 3) if ((d.v[s.idx[i]].uv[0] > .5f) == (tile == 1)) for (int k = 0; k < 3; k++) { r.s[0].idx.push_back((uint32_t)r.v.size()); Vert v = d.v[s.idx[i + k]]; for (auto& w : v.w) if (w.second > 0) { auto at = std::find(g.bones.begin(), g.bones.end(), d.bones[w.first]); w.first = at == g.bones.end() ? 0 : (int)(at - g.bones.begin()); } r.v.push_back(v); } continue; }
        float lim = half + 9; if (tile == 0) half *= .88f; std::unordered_map<uint32_t, uint32_t> same;
        for (auto& t : tri) if (!t.arm) {
            float mx = (t.x[0] + t.x[1] + t.x[2]) / 3, my = (t.y[0] + t.y[1] + t.y[2]) / 3, mz = (t.z[0] + t.z[1] + t.z[2]) / 3; int gx = std::clamp((int)((mx + lim) / step), 0, R - 1), gy = std::clamp((int)((my + lim) / step), 0, R - 1); if (mz < top[gy * R + gx] - .8f) continue;
            struct C2 { Vert v; float x, y; }; vector<C2> poly; for (int k = 0; k < 3; k++) poly.push_back({g.v[t.i[k]], (t.x[k] - bx) / half, (t.y[k] - by) / half}); bool cut = false;
            for (int side = 0; side < 4 && poly.size() > 2; side++) {
                auto dist = [&](const C2& c) { return .97f - (side == 0 ? c.x : side == 1 ? -c.x : side == 2 ? c.y : -c.y); }; vector<C2> in;
                for (size_t k = 0; k < poly.size(); k++) {
                    C2 &p = poly[k], &q = poly[(k + 1) % poly.size()]; float dp = dist(p), dq = dist(q); if (dp >= 0) in.push_back(p);
                    if ((dp >= 0) != (dq >= 0)) { cut = true; float f = dp / (dp - dq); C2 c = p; c.v.p = p.v.p + (q.v.p - p.v.p) * f; c.v.n = unit(p.v.n + (q.v.n - p.v.n) * f); c.x = p.x + (q.x - p.x) * f; c.y = p.y + (q.y - p.y) * f; if (f > .5f) c.v.w = q.v.w; for (int j = 0; j < 3; j++) c.v.c[j] = p.v.c[j] + (q.v.c[j] - p.v.c[j]) * f; in.push_back(c); }
                }
                poly.swap(in);
            }
            if (poly.size() < 3) continue; vector<uint32_t> id;
            for (size_t k = 0; k < poly.size(); k++) {
                if (!cut) { auto it = same.find(t.i[k]); if (it != same.end()) { id.push_back(it->second); continue; } same[t.i[k]] = (uint32_t)r.v.size(); }
                Vert v = poly[k].v; v.p = v.p + v.n * .06f; v.uv[0] = .25f + .5f * tile + poly[k].x * .25f; v.uv[1] = .5f + poly[k].y * .5f; v.uv[2] = v.uv[3] = 0; id.push_back((uint32_t)r.v.size()); r.v.push_back(v);
            }
            for (size_t k = 2; k < id.size(); k++) for (uint32_t i : {id[0], id[k - 1], id[k]}) r.s[0].idx.push_back(i);
        }
        char b2[90]; snprintf(b2, sizeof b2, "  %s %.0f%% -> %.0f%% moved %.1f,%.1f", tile ? "chest" : "back", first * 100, was * 100, bx, by); said += b2;
    }
    if (r.v.empty()) return "nothing to lay";
    vector<std::array<float, 4>> t; if (r.tangents) t = tangents(r); save(r, out, r.tangents ? &t : nullptr); return said;
}

int main(int argc, char** argv) try {
    std::string what = argc > 2 ? argv[1] : ""; if (what == "draw") { drawAll(argv[2]); return 0; } if (what != "lay") { puts("crests draw OUTDIR | crests lay JOBS.txt"); return 2; }
    vector<std::array<std::string, 4>> jobs; std::ifstream f(argv[2]); std::string line;
    while (std::getline(f, line)) { if (!line.empty() && line.back() == '\r') line.pop_back(); std::array<std::string, 4> j; std::stringstream ss(line); for (auto& x : j) std::getline(ss, x, '\t'); if (!j[2].empty()) jobs.push_back(j); }
    vector<std::string> said(jobs.size()); std::atomic<size_t> next{0}, bad{0}; vector<std::thread> crew;
    for (int t = 0; t < 12; t++) crew.emplace_back([&] { for (size_t i; (i = next++) < jobs.size();) try { said[i] = lay(jobs[i][0], jobs[i][1], jobs[i][2], jobs[i][3] == "back"); } catch (std::exception& e) { said[i] = std::string("FAILED ") + e.what(); bad++; } });
    for (auto& t : crew) t.join(); for (size_t i = 0; i < jobs.size(); i++) printf("%s\t%s\n", jobs[i][2].c_str(), said[i].c_str()); fprintf(stderr, "%zu crests laid, %zu failed\n", jobs.size(), bad.load()); return bad ? 1 : 0;
} catch (std::exception& e) { fprintf(stderr, "FAILED %s\n", e.what()); return 1; }
