// The day's work of a town: sweeping, hoeing, forging, washing, carrying, fishing, flying a kite, praying ... one bank of motions
// for every townsperson (tools/town_motion.py runs it, then grip_motion closes the hands and cloth_motion hangs the robes).
//   town_motion BASE.mot OUT.mot CLIPS.json       BASE: a figure's own motions as they were before the hands were closed (8 fine frames each)
// A clip is told as a body: where the hips are, how the back bends, where feet and hands go, and how the tool ("weapon" bone, its
// y axis is the handle) moves. Arms and legs are worked out from that. 30 frames a second; loops close by themselves (phase 0..1).
// Build: tools/cpp/one.bat town_motion
#include "motion.h"
#include <functional>
static const double PI = 3.14159265358979, TAU = 2 * PI;
static double S(double p, double at = 0) { return std::sin(TAU * (p + at)); }
static double C(double p, double at = 0) { return std::cos(TAU * (p + at)); }
static double rise(double p, double a, double b) { return soft((p - a) / (b - a)); }        // 0 before a, 1 after b
static double hill(double p, double a, double b, double c, double d) { return rise(p, a, b) * (1 - rise(p, c, d)); }
static D3 mix(D3 a, D3 b, double t) { return a * (1 - t) + b * t; }
struct Hand { bool set = false, rod = false; D3 at; double along = 0; D3 fingers{0, -1, 0}, palm; bool turned = false; double out = .5; };
struct Body {
    D3 hip{0, 58.5, 0}; double pitch = 0, yaw = 0, roll = 0;                  // the hips (degrees; pitch: forward)
    double bend = 0, twist = 0, side = 0, nod = 0, look = 0;                  // the back (all of it), the head
    bool legs = true; D3 foot[2] = {{0, 6, -6.5}, {0, 6, 6.5}}; double toe[2] = {-6, 6}, heel[2] = {0, 0}, knee[2] = {.25, .25};   // toe: turned out, heel: lifted (degrees)
    Hand hand[2]; bool tool = false; D3 toolAt, toolUp{0, 1, 0}, toolFace{1, 0, 0};
};
struct Clip_ { std::string name; int frames; bool loop; std::string base; std::function<Body(double)> pose; double speed = 0; };

struct Maker {
    const Motion& src; Rig old; Motion out; Rig* r = nullptr; int n = 0; X bindOf[256];
    explicit Maker(Motion& s) : src(s), old(s) { out = s; out.rest = {0, 0}; for (auto& p : out.part) { p.k.clear(); p.start = 0; } }
    int id(const std::string& s) const { return old.at.at(s); }
    static M3 lean(double pitch, double yaw, double roll) { const double D = PI / 180; return about({0, 0, 1}, -pitch * D) * about({1, 0, 0}, roll * D) * about({0, 1, 0}, yaw * D); }
    void put(Rig& g, const std::string& b, int f, const M3& turn) { int i = id(b); setWorld(g, i, f, old.bind(i).r * turn); }
    static M3 bone(D3 down, D3 front) { D3 y = unit(down) * -1, x = unit(front - y * dot(front, y), {1, 0, 0}); return {{x, y, cross(x, y)}}; }
    void limb(Rig& g, int f, const std::string& a, const std::string& b, D3 target, D3 pole, double most, D3* endDir) {
        X s = g.world(id(a), f); D3 ra = old.bind(id(a)).p, rb = old.bind(id(b)).p; double l1 = len(rb - ra); std::string c = a[0] == 'u' ? "hand" + a.substr(5) : "foot" + a.substr(5); double l2 = len(old.bind(id(c)).p - rb);
        D3 d = target - s.p; double l = std::clamp(len(d), std::fabs(l1 - l2) + 2, (l1 + l2) * most); D3 u = unit(d); double x = (l1 * l1 - l2 * l2 + l * l) / (2 * l), y = std::sqrt(std::max(0., l1 * l1 - x * x)); pole = unit(pole - u * dot(pole, u), {1, 0, 0}); D3 joint = s.p + u * x + pole * y, end = s.p + u * l;
        bool arm = a[0] == 'u'; D3 front = arm ? pole * -1 : pole; put(g, a, f, bone(joint - s.p, front)); put(g, b, f, bone(end - joint, front)); if (endDir) *endDir = unit(end - joint);
    }
    void add(const Clip_& c, double baseSt, double baseEn) {
        int first = n; for (int i = 0; i < c.frames; i++) for (size_t b = 0; b < out.part.size(); b++) { double t = c.frames > 1 ? (double)i / c.frames : 0, at = (baseSt + (baseEn - baseSt) * t) * 8; auto& k = src.part[b].k; int a = std::clamp((int)at, 0, (int)k.size() - 1), z = std::min(a + 1, (int)k.size() - 1); double w = at - a; Pose p = k[a]; p.p = mix(k[a].p, k[z].p, w); p.q = slerp(k[a].q, k[z].q, w); out.part[b].k.push_back(p); }
        n += c.frames; Rig g(out); int weapon = id("weapon");
        for (int i = 0; i < c.frames; i++) {
            int f = first + i; double p = (double)i / (c.loop ? c.frames : std::max(1, c.frames - 1)); if (!c.pose) { out.part[weapon].k[f].s = {.001, .001, .001}; continue; } Body b = c.pose(p);
            if (b.legs) out.part[id("pelvis")].k[f].p = b.hip; M3 hips = lean(b.pitch, b.yaw, b.roll);
            if (b.legs) put(g, "pelvis", f, hips); else { X was = g.world(id("pelvis"), f); hips = carried(id("pelvis"), was); }
            put(g, "spine", f, lean(b.bend * .55, b.twist * .4, b.side * .5) * hips); put(g, "chest", f, lean(b.bend, b.twist, b.side) * hips); M3 up = lean(b.bend, b.twist, b.side) * hips;
            put(g, "neck", f, lean(b.nod * .4, b.look * .4, 0) * up); put(g, "head", f, lean(b.nod, b.look, 0) * up);
            if (b.legs) for (int s = 0; s < 2; s++) { std::string S_ = s ? "F" : "N"; M3 turn = lean(-b.heel[s] * -1, -b.toe[s], 0); D3 out_ = D3{1, 0, (s ? 1 : -1) * b.knee[s]}; limb(g, f, "thigh" + S_, "shin" + S_, b.foot[s], out_, .998, nullptr); put(g, "foot" + S_, f, turn); }
            if (b.tool) { auto& k = out.part[weapon].k[f]; D3 y = unit(b.toolUp), x = unit(b.toolFace - y * dot(b.toolFace, y), {0, 0, 1}); k.s = {1, 1, 1}; k.p = b.toolAt; k.q = quat(M3{{x, y, cross(x, y)}}); } else out.part[weapon].k[f].s = {.001, .001, .001};
            for (int s = 0; s < 2; s++) { auto& h = b.hand[s]; if (!h.set) continue; std::string S_ = s ? "F" : "N"; int side = s ? -1 : 1; X sh = g.world(id("upper" + S_), f); D3 t = h.at; if (h.rod) { t = b.toolAt + unit(b.toolUp) * h.along; t = t - unit(t - sh.p) * 3.3; } else if (h.turned) t = t - unit(h.fingers) * 3.0;
                D3 pole = D3{-.8, -.45, -.8 * h.out * side}; pole = pole * up; D3 end; limb(g, f, "upper" + S_, "fore" + S_, t, pole, .985, &end); if (h.turned) { D3 y = unit(h.fingers) * -1, z = unit(h.palm * side - y * dot(h.palm * side, y), {0, 0, 1}); put(g, "hand" + S_, f, M3{{cross(y, z), y, z}}); } else { X e = g.world(id("fore" + S_), f); put(g, "hand" + S_, f, carried(id("fore" + S_), e)); } }
        }
        printf("%s\t%d\t%d\t%d\t%.2f\n", c.name.c_str(), first, first + c.frames - (c.loop ? 0 : 1), c.loop ? 1 : 0, c.speed);
        if (c.loop) { for (auto& q : out.part) q.k.push_back(q.k[first]); n++; }                     // (the engine runs from st to en: the closing frame is the first one again)
    }
    M3 carried(int b, const X& now) const { return T(old.bind(b).r) * now.r; }
};
static Hand rod(double along, double out = .5) { Hand h; h.set = h.rod = true; h.along = along; h.out = out; return h; }
static Hand at(D3 p, double out = .5) { Hand h; h.set = true; h.at = p; h.out = out; return h; }
static Hand at(D3 p, D3 fingers, D3 palm, double out = .5) { Hand h = at(p, out); h.fingers = fingers; h.palm = palm; h.turned = true; return h; }

// a real step: the standing foot stays where it is while the body passes over it (GROUND units a round), the heel rises, the leg swings
static const double GROUND = 34 / .6;
static void step(Body& b, double p, double bob = 1) {
    b.legs = true; for (int s = 0; s < 2; s++) { double u = p + (s ? .25 : .75); u -= std::floor(u); double z = s ? 5.2 : -5.2, x, y = 6, h = 0; const double A = 16, B = -18, D = PI / 180;
        auto off = [&](double toeX, double deg) { double a = deg * D; x = toeX - 8 * std::cos(a) + 4 * std::sin(a); y = 2 + 4 * std::cos(a) + 8 * std::sin(a); };     // the ankle over a planted toe
        if (u < .6) { double at_ = A + (B - A) * u / .6; h = 32 * soft((u - .36) / .24) - 12 * (1 - soft(u / .09)); if (h >= 0) off(at_ + 8, h); else x = at_, y = 6 + .4 * -h * .1; }
        else { double t = (u - .6) / .4; off(B + 8, 32); double x0 = x, y0 = y; h = 32 + (-12 - 32) * soft(t); double q = t * t * (3 - 2 * t); x = x0 + (A - x0) * q; y = y0 + (6.5 - y0) * q + 3.2 * std::sin(PI * t); }
        b.foot[s] = {x, y, z}; b.heel[s] = h; b.toe[s] = s ? 5 : -5; b.knee[s] = .12; }
    b.hip = {0, 55.7 - bob * 1.0 * C(2 * p, -.5), 1.0 * S(p, -.5) * -1}; b.yaw = -6 * C(p, -.25);
}

static vector<Clip_> clips() {
    vector<Clip_> c; auto add = [&](const char* n, int frames, bool loop, const char* base, std::function<Body(double)> f) { c.push_back({n, frames, loop, base, f}); };
    // a broom: long slow strokes from the right to the left in front of the feet
    add("sweep", 54, true, "stand", [](double p) { Body b; double s = p < .55 ? -std::cos(PI * p / .55) : std::cos(PI * (p - .55) / .45), lift = p < .55 ? 0 : std::sin(PI * (p - .55) / .45); b.hip = {-1, 57, 1.6 * s}; b.yaw = 9 * s; b.bend = 17 + 2 * std::fabs(s); b.twist = 12 * s; b.nod = 20; b.look = -5 * s; b.foot[0] = {5, 6, -8}; b.foot[1] = {-5, 6, 8}; b.toe[1] = 16;
        D3 low{29 - 3 * s * s, 1.5 + 5 * lift, 14 * -s}, top{9, 84, 4 - 3 * s}; b.tool = true; b.toolUp = unit(top - low); b.toolAt = low; b.toolFace = {0, 0, 1}; b.hand[1] = rod(72, .9); b.hand[0] = rod(47, .5); return b; });
    // a hoe (or a mallet, or an axe): up over the shoulder, down in front
    add("hoe", 66, true, "stand", [](double p) { Body b; double up = p < .52 ? soft(p / .5) : 1 - std::pow(std::clamp((p - .52) / .14, 0., 1.), 1.8), low = 1 - up, pull = hill(p, .70, .80, .86, 1.0); b.hip = {-3 * low - 2 * pull, 57 - 5 * low, 0}; b.pitch = 10 * low; b.bend = -6 * up + 34 * low; b.nod = 4 + 12 * low; b.foot[0] = {9, 6, -7}; b.foot[1] = {-9, 6, 8}; b.toe[1] = 22; b.heel[1] = 8 * low;
        D3 a0{12, 84, -1}, a1{17, 52, 0}; double an = 118 * up - 38 * low; D3 dir{std::cos(an * PI / 180), std::sin(an * PI / 180), .04}; b.tool = true; D3 grip = mix(a1, a0, up) + D3{-6 * pull, 1.5 * pull, 0}; b.toolUp = dir; b.toolAt = grip - dir * 14; b.toolFace = {0, 0, 1}; b.hand[1] = rod(10, .7); b.hand[0] = rod(30, .7); return b; });
    // the smith: hammer in one hand, the iron held by the tongs in the other
    add("hammer", 34, true, "stand", [](double p) { Body b; double up = p < .55 ? soft(p / .5) : 1 - std::pow(std::clamp((p - .55) / .22, 0., 1.), 1.7); b.hip = {-2, 56.5, 0}; b.bend = 20 - 7 * up; b.twist = -6 * up; b.nod = 18; b.foot[0] = {-4, 6, -9}; b.foot[1] = {8, 6, 8}; b.toe[0] = -16; D3 g = mix(D3{21, 54, -7}, D3{9, 84, -13}, up); double an = -8 + 82 * up; b.tool = true; b.toolUp = {std::cos(an * PI / 180), std::sin(an * PI / 180), .18}; b.toolAt = g; b.toolFace = {0, 0, 1}; b.hand[0] = rod(0, .7); b.hand[1] = at(D3{21, 50, 9}, D3{1, -.35, -.35}, D3{0, -.2, -1}, .5); return b; });
    // washing, kneading, grinding: kneeling, both hands go forward and back
    add("wash", 40, true, "seiza", [](double p) { Body b; b.legs = false; double s = S(p); b.bend = 27 + 5 * s; b.nod = 14; b.twist = 2 * S(p, .25); D3 h{21 + 4.5 * s, 12.5 - .8 * C(p), 0}; b.hand[0] = at(h + D3{0, 0, -4.6}, D3{1, -.45, .3}, D3{0, -1, .2}, .7); b.hand[1] = at(h + D3{-1.5, 0, 4.6}, D3{1, -.45, -.3}, D3{0, -1, -.2}, .7); return b; });
    // two buckets on a pole over the shoulder
    add("yoke", 32, true, "walk", [](double p) { Body b; step(b, p, .8); b.twist = 4 * C(p, -.25); b.bend = 6; b.nod = 3; double y = .9 * C(2 * p); b.tool = true; b.toolUp = {1, .035 * S(2 * p), .02 * S(p)}; b.toolAt = {1, 94.6 + y * .7, 8.6}; b.toolFace = {0, 1, 0}; b.hand[1] = rod(16, .35); return b; });
    add("yoke_stand", 80, true, "stand", [](double p) { Body b; b.hip = {0, 58, 0}; b.bend = 5; b.nod = 3 + 2 * S(p); b.look = 10 * S(p, .2); b.tool = true; b.toolUp = {1, .02 * S(p), 0}; b.toolAt = {-1, 96.6 + .5 * S(p), 8.6}; b.toolFace = {0, 1, 0}; b.hand[1] = rod(16, .35); return b; });
    // a basket or a tray carried before the belly
    auto carry = [](double p, bool walk) { Body b; if (walk) step(b, p); b.twist = walk ? 5 * C(p, -.25) : 0; b.bend = -2; b.nod = 5; double y = walk ? .8 * C(2 * p) : .5 * S(p); if (!walk) b.look = 12 * S(p, .15); b.tool = true; b.toolAt = {15.5, 60.5 + y, 0}; b.toolUp = {.0, 1, .015 * S(p)}; b.toolFace = {1, 0, 0}; b.hand[0] = at(D3{16.5, 61.5 + y, -10.4}, D3{1, -.12, .25}, D3{0, .55, 1}, .55); b.hand[1] = at(D3{16.5, 61.5 + y, 10.4}, D3{1, -.12, -.25}, D3{0, .55, -1}, .55); return b; };
    add("carry", 32, true, "walk", [=](double p) { return carry(p, true); }); add("carry_stand", 90, true, "stand", [=](double p) { return carry(p, false); });
    // a high load on the back, straps in the hands
    auto load = [](double p, bool walk) { Body b; if (walk) step(b, p, .8); b.twist = walk ? 5 * C(p, -.25) : 0; b.bend = 17; b.nod = -9; double y = walk ? .7 * C(2 * p) : .4 * S(p); b.tool = true; b.toolUp = unit(D3{.30, 1, 0}); b.toolAt = {-11.5, 59.5 + y, 0}; b.toolFace = {1, 0, 0}; b.hand[0] = at(D3{15, 75.5, -6.2}, D3{-.2, 1, .3}, D3{-1, 0, .2}, .6); b.hand[1] = at(D3{15, 75.5, 6.2}, D3{-.2, 1, -.3}, D3{-1, 0, -.2}, .6); return b; };
    add("load", 32, true, "walk", [=](double p) { return load(p, true); }); add("load_stand", 90, true, "stand", [=](double p) { return load(p, false); });
    // the angler: waits, and now and then lifts the line
    add("fish", 150, true, "stand", [](double p) { Body b; double pull = hill(p, .60, .66, .72, .84); b.hip = {-2 - 2 * pull, 57.8 + .3 * S(2 * p), 0}; b.bend = 7 - 9 * pull; b.nod = 13 - 5 * pull; b.look = 4 * S(p); b.foot[0] = {4, 6, -7}; b.foot[1] = {-4, 6, 7}; b.toe[1] = 18; double an = 24 + 1.5 * S(3 * p) + 30 * pull; b.tool = true; b.toolUp = {std::cos(an * PI / 180), std::sin(an * PI / 180), 0}; b.toolAt = D3{11, 59 + 6 * pull, 0}; b.toolFace = {0, 1, 0}; b.hand[0] = rod(12, .5); b.hand[1] = rod(1, .5); return b; });
    // a kite on its line
    add("kite", 96, true, "stand", [](double p) { Body b; double tug = hill(p, .30, .38, .44, .58) + hill(p, .70, .76, .80, .92) * .7; b.hip = {-1.5 * tug, 58, .8 * S(p)}; b.bend = -7 - 4 * tug; b.nod = -20; b.look = 6 * S(p); b.foot[0] = {-5, 6, -7}; b.foot[1] = {5, 6, 7}; b.hand[0] = at(D3{17 - 7 * tug, 84 + 3 * S(2 * p) - 8 * tug, -3}, D3{.6, .8, .1}, D3{0, .2, 1}, .8); b.hand[1] = at(D3{12 - 2 * tug, 66 + 2 * tug, 4}, D3{1, .2, -.4}, D3{0, .4, -1}, .6); b.tool = true; b.toolAt = {15.5 - 2 * tug, 67 + 2 * tug, 1.5}; b.toolUp = {.1, .3, 1}; return b; });
    // squatting: over a top, a garden bed, a low fire; hands busy
    auto squat = [](double p, double busy) { Body b; b.hip = {-9, 21 + .4 * S(p), 0}; b.pitch = 8; b.bend = 27; b.nod = 8; b.look = 7 * S(p); b.foot[0] = {-1, 8, -9}; b.foot[1] = {-1, 8, 9}; b.toe[0] = -26; b.toe[1] = 26; b.heel[0] = b.heel[1] = 24; b.knee[0] = b.knee[1] = .75; double s = S(2 * p) * busy; b.hand[0] = at(D3{24 + 3 * s, 21 + 3 * C(2 * p) * busy, -7}, D3{.9, -.5, .3}, D3{0, -.7, .7}, .8); b.hand[1] = at(D3{24 - 2.5 * s, 20 - 2 * C(2 * p) * busy, 7}, D3{.9, -.5, -.3}, D3{0, -.7, -.7}, .8); return b; };
    add("squat", 70, true, "stand", [=](double p) { return squat(p, 1); });
    add("play", 90, true, "stand", [=](double p) { Body b = squat(p, 0); double clap = hill(p, .45, .5, .8, .88); double q = clap * std::fabs(S(6 * p)); b.nod = 4 - 8 * clap; b.hand[0].at = mix(D3{17, 26, -9}, D3{23, 42, -2.2 - 6 * q}, clap); b.hand[1].at = mix(D3{17, 26, 9}, D3{23, 42, 2.2 + 6 * q}, clap); b.hand[0].fingers = mix({.9, -.5, .3}, {.7, .8, 0}, clap); b.hand[1].fingers = mix({.9, -.5, -.3}, {.7, .8, 0}, clap); b.hand[0].palm = {0, -.7 * (1 - clap), .7 + .3 * clap}; b.hand[1].palm = {0, -.7 * (1 - clap), -.7 - .3 * clap}; return b; });
    // a fan over the coals: squatting, one wrist quick
    add("fan", 24, true, "stand", [=](double p) { Body b = squat(0, 0); double s = S(p); b.tool = true; b.toolUp = unit(D3{.85, .25 + .45 * s, .1}); b.toolAt = {21, 27 + 2 * s, -6}; b.toolFace = {0, 0, 1}; b.hand[0] = rod(0, .8); return b; });
    // planting: bent low, a shoot pressed into the mud, a small step's rest
    add("plant", 72, true, "stand", [](double p) { Body b; double dn = hill(p, .05, .3, .42, .62), side = .5; b.hip = {-9, 51, 0}; b.pitch = 32; b.bend = 40 + 9 * dn; b.nod = -8; b.foot[0] = {3, 6, -9}; b.foot[1] = {-3, 6, 9}; b.hand[0] = at(mix(D3{23, 32, -2}, D3{25, 9, -5}, dn), mix({.6, -.6, .3}, {.25, -1, .1}, dn), D3{-.2, 0, 1}, .6); b.hand[1] = at(D3{20, 33 + side * S(p), 5}, D3{.8, -.3, -.5}, D3{0, .7, -.7}, .6); b.tool = true; b.toolAt = {23, 33 + side * S(p), 2.5}; b.toolUp = {.5, .8, -.25}; return b; });
    // stirring a pot at the height of the belt
    add("stir", 44, true, "stand", [](double p) { Body b; b.hip = {-1, 57.8, .6 * S(p)}; b.bend = 13; b.nod = 17; b.twist = 3 * S(p); D3 low{26 + 3.4 * C(p), 44, -1 + 3.4 * S(p)}, top{17 + 1.4 * C(p), 68, -7 + 1.4 * S(p)}; b.tool = true; b.toolUp = unit(top - low); b.toolAt = low; b.toolFace = {1, 0, 0}; b.hand[0] = rod(22, .8); b.hand[1] = at(D3{17, 55, 11}, D3{1, -.3, -.3}, D3{0, -1, 0}, .7); return b; });
    // the seller calls: a hand to the mouth, then an open arm over the goods
    add("call", 120, true, "stand", [](double p) { Body b; double cry = hill(p, .04, .12, .34, .44), show = hill(p, .48, .58, .82, .94); b.hip = {0, 58.3, .8 * S(p)}; b.bend = 2 + 3 * cry + 5 * show; b.twist = -10 * show; b.nod = -7 * cry + 5 * show; b.look = 14 * S(p, .1) - 10 * show; D3 restN{5, 63, -12}, restF{5, 63, 12}; b.hand[0] = at(mix(mix(restN, D3{14, 98, -5.5}, cry), D3{27, 63, -15}, show), mix(mix({.3, -1, .1}, {.35, .9, .1}, cry), {1, .1, -.3}, show), mix(mix({0, 0, 1}, {-.2, .1, 1}, cry), {0, 1, .3}, show), .6); b.hand[1] = at(mix(restF, D3{12, 63, 7}, .5 * show), mix({.3, -1, -.1}, {1, 0, -.4}, .5 * show), {0, 0, -1}, .5); return b; });
    // cloth over a line: reach, smooth it down, reach again
    add("hang", 96, true, "stand", [](double p) { Body b; double up = hill(p, .04, .22, .44, .60), side = S(p) * 3; b.hip = {0, 58 + 1.0 * up, side * .5}; b.heel[0] = b.heel[1] = 0; b.bend = 4 - 8 * up; b.nod = 6 - 24 * up; b.twist = 5 * S(p); D3 a = mix(D3{21, 72, -8}, D3{19, 104, -9}, up), z = mix(D3{21, 70, 8}, D3{19, 103, 9}, up); b.hand[0] = at(a + D3{0, 0, side}, mix({1, .1, .1}, {.45, .9, .1}, up), {0, -.5, 1}, .7); b.hand[1] = at(z + D3{0, 0, side}, mix({1, .1, -.1}, {.45, .9, -.1}, up), {0, -.5, -1}, .7); return b; });
    // palms together, a bow, a while of quiet
    add("pray", 150, true, "stand", [](double p) { Body b; double bow = hill(p, .12, .28, .52, .72); b.hip = {-3 * bow, 58.4, 0}; b.pitch = 10 * bow; b.bend = 3 + 22 * bow; b.nod = 8 + 8 * bow; b.foot[0] = {0, 6, -5}; b.foot[1] = {0, 6, 5}; D3 h = mix(D3{15, 82, 0}, D3{22, 72, 0}, bow); D3 up = mix(D3{.35, 1, 0}, D3{.85, .6, 0}, bow); b.hand[0] = at(h + D3{0, 0, -1.0}, up, D3{0, 0, 1}, .9); b.hand[1] = at(h + D3{0, 0, 1.0}, up, D3{0, 0, -1}, .9); return b; });
    // the bell's beam: draw back on the rope, let go forward, listen
    add("bell", 120, true, "stand", [](double p) { Body b; double back = hill(p, .06, .28, .34, .42), hit = hill(p, .34, .43, .50, .70); b.hip = {-7 * back + 4 * hit, 57 - 2 * back, 0}; b.bend = 6 - 12 * back + 12 * hit; b.nod = 2; b.foot[0] = {10, 6, -7}; b.foot[1] = {-10, 6, 8}; b.toe[1] = 24; b.heel[1] = 12 * hit; D3 h = D3{22, 82, 0} + D3{-10, -6, 0} * back + D3{9, 2, 0} * hit; b.tool = true; b.toolAt = h - D3{0, 14, 0}; b.toolUp = unit(D3{.12 * (back - hit), 1, 0}); b.toolFace = {1, 0, 0}; b.hand[0] = rod(17, .6); b.hand[1] = rod(10, .6); return b; });
    // sitting over a cup
    add("drink", 160, true, "seiza", [](double p) { Body b; b.legs = false; double sip = hill(p, .28, .42, .54, .70); b.bend = 4 - 5 * sip; b.nod = 6 - 15 * sip; b.look = 16 * S(p, .55) * (1 - sip); D3 cup = mix(D3{17, 39, -3}, D3{10.5, 65, -1}, sip); b.tool = true; b.toolAt = cup; b.toolUp = unit(mix(D3{0, 1, 0}, D3{-.75, 1, 0}, sip)); b.toolFace = {1, 0, 0}; b.hand[0] = at(cup + D3{-1.0, .5, -3.4}, D3{1, .1, .45}, D3{.2, 0, 1}, .8); b.hand[1] = at(mix(D3{13, 32, 9}, cup + D3{-.6, -2.2, 2.0}, soft(sip * 2)), D3{1, -.1, -.4}, mix({0, -1, 0}, {0, 1, -.3}, sip), .7); return b; });
    // a lantern on a stick, held out before the feet
    auto lamp = [](double p, bool walk) { Body b; if (walk) step(b, p); b.twist = walk ? 5 * C(p, -.25) : 0; b.bend = 3; b.nod = 6; double y = walk ? .8 * C(2 * p) : .4 * S(p); if (!walk) b.look = 18 * S(p); b.tool = true; b.toolAt = {13, 66 + y, -12}; b.toolUp = unit(D3{1, .22, .06 * S(p)}); b.toolFace = {0, 1, 0}; b.hand[0] = rod(0, .45); return b; };
    add("lamp", 32, true, "walk", [=](double p) { return lamp(p, true); }); add("lamp_stand", 120, true, "stand", [=](double p) { return lamp(p, false); });
    // the watch: a spear upright beside the foot
    auto spear = [](double p, bool walk) { Body b; if (walk) step(b, p); b.twist = walk ? 5 * C(p, -.25) : 0; b.bend = 1; b.nod = 1; double y = walk ? 7 + .8 * C(2 * p) : 1.0; if (!walk) { b.look = 22 * S(p) * std::fabs(S(p)); b.hip = {0, 58.6, .4 * S(p)}; b.foot[0] = {0, 6, -8}; b.foot[1] = {0, 6, 8}; b.toe[0] = -16; b.toe[1] = 16; } b.tool = true; b.toolAt = {walk ? 9.5 : 12., y, -17}; b.toolUp = unit(D3{walk ? -.05 : -.02, 1, .02}); b.toolFace = {1, 0, 0}; b.hand[0] = rod(68, .55); return b; };
    add("spear", 32, true, "walk", [=](double p) { return spear(p, true); }); add("spear_stand", 180, true, "stand", [=](double p) { return spear(p, false); });
    // children after each other: quick legs, arms out
    add("chase", 20, true, "run", [](double p) { Body b; b.legs = false; b.bend = 9; b.nod = -8; b.look = 8 * S(p); b.hand[0] = at(D3{19 + 5 * S(p), 80 + 2 * S(2 * p), -11}, D3{1, .3, 0}, D3{0, -1, 0}, .7); b.hand[1] = at(D3{15 - 6 * S(p), 78, 13}, D3{1, .3, 0}, D3{0, -1, 0}, .7); return b; });
    // walking and standing as this bank has them (so that hands and robes match)
    add("go", 32, true, "walk", [](double p) { Body b; step(b, p); b.twist = 11 * C(p, -.25); b.bend = 3; b.nod = 1 + S(2 * p); return b; }); add("idle", 96, true, "stand", nullptr);
    // a small bow of greeting
    add("greet", 54, false, "stand", [](double p) { Body b; double w = hill(p, .05, .38, .55, .95); b.hip = {-4 * w, 58.4, 0}; b.pitch = 12 * w; b.bend = 1 + 21 * w; b.nod = 2 + 8 * w; b.foot[0] = {0, 6, -5}; b.foot[1] = {0, 6, 5}; b.hand[0] = at(mix(D3{3, 62, -12}, D3{17, 50, -5}, w), mix(D3{.1, -1, .05}, D3{.3, -1, .1}, w), mix(D3{0, 0, 1}, D3{-1, -.2, .2}, w), .45); b.hand[1] = at(mix(D3{3, 62, 12}, D3{17, 50, 5}, w), mix(D3{.1, -1, -.05}, D3{.3, -1, -.1}, w), mix(D3{0, 0, -1}, D3{-1, -.2, -.2}, w), .45); return b; });
    // at home: asleep where they sit, the head sinks and comes up again; and a needle through cloth on the lap
    add("doze", 200, true, "seiza", [](double p) { Body b; b.legs = false; double sink = hill(p, .05, .55, .70, .80); b.bend = 7 + 9 * sink; b.nod = 16 + 20 * sink; b.look = 5 * S(p, .3); b.twist = 1.5 * S(p, .1); b.hand[0] = at(D3{14, 27, -4}, D3{1, -.35, .5}, D3{0, -1, .1}, .5); b.hand[1] = at(D3{14.5, 28, 3.5}, D3{1, -.35, -.5}, D3{0, -1, -.1}, .5); return b; });
    add("sew", 90, true, "seiza", [](double p) { Body b; b.legs = false; double pull = hill(p, .22, .50, .62, .92); b.bend = 11; b.nod = 24 - 5 * pull; b.look = -7 * pull; b.hand[1] = at(D3{18, 38, 5}, D3{1, .1, -.6}, D3{-.2, -.8, -.5}, .75); b.hand[0] = at(mix(D3{18, 40, -2.5}, D3{13, 53, -17}, pull), D3{1, .2, .5 - pull}, D3{0, -.6, .8}, .8); return b; });
    return c;
}
// The figures' "weapon" bone is bound mirrored (its x is the model's z): what is held is drawn the right way round when all three
// scales are -1, as in the battle motions. Done last, when the hands and the robes are settled.
static int turnTools(const char* path) {
    Motion m = read(path); Rig r(m); Q last{};
    for (auto& k : m.part[r.at["weapon"]].k) { if (k.s.x < .5) { continue; } M3 w = mat(k.q); k.q = quat(M3{{w.r[2] * -1, w.r[1] * -1, w.r[0] * -1}}); if (k.q.w * last.w + k.q.x * last.x + k.q.y * last.y + k.q.z * last.z < 0) k.q = {-k.q.w, -k.q.x, -k.q.y, -k.q.z}; last = k.q; k.s = {-1, -1, -1}; }
    write(m, path); return 0;
}
int main(int argc, char** argv) try {
    if (argc == 3 && std::string(argv[1]) == "tools") return turnTools(argv[2]);
    if (argc < 4) { fprintf(stderr, "see the head of town_motion.cpp\n"); return 1; }
    Motion s = read(argv[1]); std::map<std::string, std::array<double, 2>> base; { std::stringstream ss(argv[3]); std::string q; while (std::getline(ss, q, ';')) { auto e = q.find('='); auto k = q.find(':'); base[q.substr(0, e)] = {std::stod(q.substr(e + 1, k - e - 1)), std::stod(q.substr(k + 1))}; } }
    if (argc > 4) { Rig r(s); for (auto& b : base) { int f = (int)(b.second[0] * 8); printf("%s", b.first.c_str()); for (auto n : {"pelvis", "chest", "head", "upperN", "handN", "handF", "footN", "footF", "weapon"}) { X x = r.world(r.at[n], f); printf("  %s %.1f %.1f %.1f", n, x.p.x, x.p.y, x.p.z); } printf("\n"); }
        for (int f = 0; f < 64; f += 4) { X a = r.world(r.at["footN"], (int)(base["walk"][0] * 8) + f), b = r.world(r.at["footF"], (int)(base["walk"][0] * 8) + f); printf("walk %d: %.1f %.1f | %.1f %.1f\n", f, a.p.x, a.p.y, b.p.x, b.p.y); }
        for (int f = 0; f < 64; f += 4) { X a = r.world(r.at["footN"], (int)(base["run"][0] * 8) + f), b = r.world(r.at["footF"], (int)(base["run"][0] * 8) + f); printf("run %d: %.1f %.1f | %.1f %.1f\n", f, a.p.x, a.p.y, b.p.x, b.p.y); } return 0; }
    Maker m(s); for (auto& c : clips()) { auto b = base.at(c.base); m.add(c, b[0], c.base == "walk" || c.base == "run" ? b[1] : b[0]); } write(m.out, argv[2]); return 0;
} catch (std::exception& e) { fprintf(stderr, "%s\n", e.what()); return 1; }
