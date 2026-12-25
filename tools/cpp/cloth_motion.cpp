// Robes that swing: gives every motion of a human figure sixteen cloth bones for the skirt and works out how they move, once,
// here, instead of in the game.
//   cloth_motion JOBS.txt THREADS       lines (tab-separated): IN.mot  OUT.mot  FINE  CLIPS      CLIPS: "st:en:loop:speed:wind;..."
//                                       (old frame numbers, frames per second, wind = how fast the figure travels, units a second)
// Each of the eight columns is a chain of two stiff pieces hanging from the hips: gravity, air, the pull of the cloth between the
// columns, and the legs, which push the columns aside but never pass through. A loop is run until it closes.
// Build: tools/cpp/build.bat
#include "motion.h"
#include "skirt.h"
using namespace skirt;
struct Leg { D3 a, b; };                                                               // axis of a thigh, shin or foot
static D3 vec(const float* p) { return {p[0], p[1], p[2]}; }
static double toLeg(D3 p, const Leg& l, D3& away) { D3 d = l.b - l.a; double t = std::clamp(dot(p - l.a, d) / std::max(1e-6, dot(d, d)), 0., 1.); away = p - (l.a + d * t); return len(away); }
static M3 frame(D3 down, D3 side) { D3 y = unit(down) * -1; D3 z = unit(side - y * dot(side, y), {0, 0, 1}); return {{cross(y, z), y, z}}; }
struct Skirt { D3 p[COLS][3], v[COLS][3]; };

// Folded legs give the hanging solver no room for two straight 26-unit
// lengths. Drape the upper panels over the lap and gather the rest beside
// the shins. Work in the seated figure's own horizontal frame.
static int seatedCloth(Motion& m) {
    Rig rig(m);
    if (!rig.has("skirt0b")) return 0;
    const int pelvis = rig.at.at("pelvis");
    const int frames = (int)m.part[rig.at.at("skirt0b")].k.size();
    int changed = 0;
    for (int f = 0; f < frames; ++f) {
        auto pos = [&](const char* n) { return rig.world(rig.at.at(n), f).p; };
        X hip = rig.world(pelvis, f);
        if (hip.p.y > 25) continue;
        D3 kn = pos("shinN"), kf = pos("shinF");
        D3 an = pos("footN"), af = pos("footF");
        D3 knees = (kn + kf) * .5, ankles = (an + af) * .5;
        if (std::max(kn.y,kf.y) > 11 || len(an - pos("thighN")) > 14 || len(af - pos("thighF")) > 14) continue;
        D3 up{0,1,0}, forward = knees - ankles;
        forward.y = 0;
        if (len(forward) < 19) continue;
        forward = unit(forward);
        D3 across = cross(forward, up);
        if (dot(across, kf - kn) < 9) continue;
        ++changed;
        // Cross sections from the centre front round to the back. The front
        // clears the kneecaps. The sides spread around the folded ankles.
        static const D3 lap[] = {{33,16.5,0},{31,15,14},{15,5,17},{-6,4,14},{-12,4,0}};
        static const D3 hem[] = {{35,1.8,0},{33,1.8,14},{13,1.6,20},{-8,1.5,16},{-15,1.4,0}};
        auto point = [&](D3 v, int c) {
            return D3{hip.p.x, v.y, hip.p.z} + forward*v.x + across*(c > 4 ? -v.z : v.z);
        };
        for (int c=0; c<COLS; ++c) {
            int i = std::min(c, COLS-c);
            auto& top = m.part[rig.at.at(name(c,0))];
            auto& bottom = m.part[rig.at.at(name(c,1))];
            D3 a = top.k[f].p * hip.r + hip.p, b = point(lap[i],c), d = point(hem[i],c);
            // The front folds start above the thigh, where the sash ends.
            if (i < 2) a.y = hip.p.y + (i == 0 ? 7.8 : 6.7);
            top.k[f].p = (a-hip.p)*T(hip.r);
            double angle = ANGLE[c] * 3.141592653589793 / 180;
            D3 side = across * std::cos(angle) - forward * std::sin(angle);
            M3 A = frame(b-a,side), B = frame(d-b,side);
            // Uniform local scales avoid shearing the child bone. Its offset
            // and scale both inherit the upper panel's shortening.
            double scale = len(b-a)/top.length;
            auto pose = [](Pose& p, M3 rot, double s) {
                if (dot(cross(rot.r[0],rot.r[1]),rot.r[2]) < 0) {
                    for (auto& row : rot.r) row = row * -1;
                    s = -s;
                }
                p.q = quat(rot);
                p.s = {s,s,s};
            };
            pose(top.k[f], A*T(hip.r), scale);
            pose(bottom.k[f], B*T(A), len(d-b)/(scale*bottom.length));
            bottom.k[f].p = ((b-a)*T(A)) * (1/scale);
        }
    }
    return changed;
}

static std::string job(const vector<std::string>& a) {
    Motion m = read(a[0]); int fine = std::stoi(a[2]);
    m.part.erase(std::remove_if(m.part.begin(), m.part.end(), [](const Part& p) { return p.name.rfind("skirt", 0) == 0; }), m.part.end());
    struct C { int st, en, loop; double speed, wind; }; vector<C> clips; { std::stringstream ss(a[3]); std::string c; while (std::getline(ss, c, ';')) { C k{}; float sp = 0, wi = 0; if (sscanf_s(c.c_str(), "%d:%d:%d:%f:%f", &k.st, &k.en, &k.loop, &sp, &wi) == 5) { k.speed = sp; k.wind = wi; clips.push_back(k); } } }
    Rig r(m); for (auto n : {"pelvis", "thighN", "thighF", "shinN", "shinF", "footN", "footF"}) if (!r.has(n)) return a[1] + "\tno legs"; int total = (int)m.part[r.at["thighN"]].k.size(), pel = r.at["pelvis"];
    std::sort(clips.begin(), clips.end(), [](auto& x, auto& y) { return x.en - x.st < y.en - y.st; }); vector<int> owner(total, -1); for (size_t i = 0; i < clips.size(); i++) for (int f = clips[i].st * fine; f < std::min(total, std::max(clips[i].en * fine, clips[i].st * fine + 1)); f++) if (f >= 0 && owner[f] < 0) owner[f] = (int)i;
    // the figure at rest: joints of the skirt, and how near each may come to a leg
    X pr = r.bind(pel); D3 rest[COLS][3]; for (int c = 0; c < COLS; c++) for (int k = 0; k < 3; k++) { float p[3]; joint(c, k, p); rest[c][k] = vec(p); }
    int bone[2][3] = {{r.at["thighN"], r.at["shinN"], r.at["footN"]}, {r.at["thighF"], r.at["shinF"], r.at["footF"]}}; D3 toe[2]; auto legs = [&](auto where, Leg* l) { for (int s = 0; s < 2; s++) { D3 h = where(bone[s][0]).p, k = where(bone[s][1]).p, f = where(bone[s][2]).p; X fx = where(bone[s][2]), fr = r.bind(bone[s][2]); D3 t = f + (D3{9, -3.5, 0} * T(fr.r)) * fx.r; toe[s] = t; l[s * 3] = {h, k}; l[s * 3 + 1] = {k, f}; l[s * 3 + 2] = {f, t}; } };
    Leg l0[6]; legs([&](int b) { return r.bind(b); }, l0); double gap[COLS][2][4], len1[COLS][2]; const double AT[4] = {.25, .5, .75, 1};
    for (int c = 0; c < COLS; c++) for (int s = 0; s < 2; s++) { len1[c][s] = len(rest[c][s + 1] - rest[c][s]); for (int q = 0; q < 4; q++) { D3 p = rest[c][s] + (rest[c][s + 1] - rest[c][s]) * AT[q]; double best = 9; for (int g = 0; g < 6; g++) { if (g % 3 == 2) continue; D3 w; best = std::min(best, toLeg(p, l0[g], w)); } gap[c][s][q] = best * .97; } }
    double ring[COLS][2]; for (int c = 0; c < COLS; c++) for (int k = 0; k < 2; k++) ring[c][k] = len(rest[(c + 1) % COLS][k + 1] - rest[c][k + 1]);
    vector<X> pw(total); vector<std::array<Leg, 6>> lg(total); for (int f = 0; f < total; f++) { pw[f] = r.world(pel, f); Leg l[6]; legs([&](int b) { return r.world(b, f); }, l); for (int g = 0; g < 6; g++) lg[f][g] = l[g]; }
    vector<Skirt> out(total); double deep = 0; size_t seen = 0, bad = 0;
    auto mix = [](D3 a, D3 b, double t) { return a * (1 - t) + b * t; };
    // one small step: hips at H (rotation and place), legs L
    auto step = [&](Skirt& s, const M3& H, D3 at, const Leg* L, double dt, double wind, double drag) {
        for (int c = 0; c < COLS; c++) { s.p[c][0] = (rest[c][0] - pr.p) * H + at; for (int k = 1; k < 3; k++) { D3 rel = s.v[c][k] + D3{wind, 0, 0}; D3 acc = D3{0, -876, 0} - rel * drag; s.v[c][k] = s.v[c][k] + acc * dt; s.p[c][k] = s.p[c][k] + s.v[c][k] * dt; } }
        for (int it = 0; it < 10; it++) {
            for (int k = 1; k < 3; k++) for (int c = 0; c < COLS; c++) { int d = (c + 1) % COLS; D3 e = s.p[d][k] - s.p[c][k]; double l = len(e), hi = ring[c][k - 1] * 1.45, lo = ring[c][k - 1] * .45; double w = l > hi ? l - hi : l < lo ? l - lo : 0; if (w != 0 && l > 1e-6) { D3 q = e * (.25 * w / l); s.p[c][k] = s.p[c][k] + q; s.p[d][k] = s.p[d][k] - q; }
                D3 mid = (s.p[(c + 7) % COLS][k] + s.p[d][k]) * .5, rm = (rest[(c + 7) % COLS][k] + rest[d][k]) * .5; D3 want = mid + (rest[c][k] - rm) * H; s.p[c][k] = mix(s.p[c][k], want, .03); }
            for (int c = 0; c < COLS; c++) { D3 d1 = unit(s.p[c][1] - s.p[c][0], {0, -1, 0}), fall = unit((rest[c][1] - rest[c][0]) * H); double cs = dot(d1, fall); if (cs < -.35) s.p[c][1] = s.p[c][0] + unit(d1 + fall * .3) * len1[c][0]; D3 d2 = unit(s.p[c][2] - s.p[c][1], {0, -1, 0}); if (dot(d1, d2) < -.55) s.p[c][2] = s.p[c][1] + unit(d2 + d1 * .3) * len1[c][1];
                for (int k = 0; k < 2; k++) for (int q = 0; q < 4; q++) for (int g = 0; g < 6; g++) { D3 p = mix(s.p[c][k], s.p[c][k + 1], AT[q]), w; double dist = toLeg(p, L[g], w), need = g % 3 == 2 ? std::min(4., gap[c][k][q]) : gap[c][k][q]; if (dist >= need) continue;
                    D3 outw = unit((rest[c][k + 1] - D3{0, rest[c][k + 1].y, 0}) * H); D3 n = unit(w, outw); if (dot(n, outw) < 0) n = unit(n - outw * (2 * dot(n, outw)), outw), dist = -dist * .5; D3 push = n * ((need - dist) * .8); double t = AT[q], x0 = k == 0 ? 0 : (1 - t), x1 = t, sum = x0 * x0 + x1 * x1; if (k) s.p[c][k] = s.p[c][k] + push * (x0 / sum); s.p[c][k + 1] = s.p[c][k + 1] + push * (x1 / sum); }
                for (int k = 1; k < 3; k++) if (s.p[c][k].y < 1.2) s.p[c][k].y = 1.2;
                for (int k = 0; k < 2; k++) { D3 e = s.p[c][k + 1] - s.p[c][k]; double l = len(e); if (l > 1e-6) s.p[c][k + 1] = s.p[c][k] + e * (len1[c][k] / l); else s.p[c][k + 1].y -= len1[c][k]; } } } };
    auto run = [&](Skirt& s, int f0, int f1, double dt, double wind, bool keep) { for (int f = f0; f <= f1; f++) { int g = std::max(f - 1, f0); int sub = std::clamp((int)std::ceil(dt / .004), 1, 24); double h = dt / sub; for (int u = 1; u <= sub; u++) { double t = (double)u / sub; M3 R = mat(slerp(quat(T(pr.r) * pw[g].r), quat(T(pr.r) * pw[f].r), t)); D3 at = mix(pw[g].p, pw[f].p, t); Leg L[6]; for (int q = 0; q < 6; q++) L[q] = {mix(lg[g][q].a, lg[f][q].a, t), mix(lg[g][q].b, lg[f][q].b, t)};
                Skirt was = s; step(s, R, at, L, h, wind, 5.5); for (int c = 0; c < COLS; c++) for (int k = 0; k < 3; k++) { s.v[c][k] = (s.p[c][k] - was.p[c][k]) * (1 / h) * (1 - std::min(.5, 2.2 * h)); double v = len(s.v[c][k]); if (v > 900) s.v[c][k] = s.v[c][k] * (900 / v); } }
            if (keep) out[f] = s; } };
    auto settle = [&](Skirt& s, int f, double wind) { M3 R = T(pr.r) * pw[f].r; for (int c = 0; c < COLS; c++) for (int k = 0; k < 3; k++) s.p[c][k] = (rest[c][k] - pr.p) * R + pw[f].p, s.v[c][k] = {}; for (int i = 0; i < 160; i++) { Skirt was = s; step(s, R, pw[f].p, lg[f].data(), .008, wind, 5.5); for (int c = 0; c < COLS; c++) for (int k = 0; k < 3; k++) s.v[c][k] = (s.p[c][k] - was.p[c][k]) * (1 / .008) * .93; } };
    for (int f = 0; f < total;) { int g = f; while (g + 1 < total && owner[g + 1] == owner[f]) g++; const C* c = owner[f] >= 0 ? &clips[owner[f]] : nullptr; double dt = 1 / std::max(1., (c ? c->speed : 8) * fine), wind = c ? c->wind : 0; bool loop = c && c->loop && f == c->st * fine && g >= c->en * fine - 1; Skirt s; settle(s, f, wind);
        if (loop) { for (int k = 0; k < 3; k++) { double span = (g - f + 1) * dt; run(s, f, g, dt, wind, false); if (span > 3) break; } run(s, f, g, dt, wind, true); int n = g - f + 1; Skirt next = s; vector<Skirt> kept(out.begin() + f, out.begin() + g + 1); int fade = std::max(1, n / 4); run(next, f, f + fade - 1, dt, wind, true); vector<Skirt> after(out.begin() + f, out.begin() + f + fade); std::copy(kept.begin(), kept.end(), out.begin() + f);
                for (int i = 0; i < fade; i++) { double t = 1 - soft((double)i / fade); for (int q = 0; q < COLS; q++) for (int k = 0; k < 3; k++) out[f + i].p[q][k] = mix(kept[i].p[q][k], after[i].p[q][k], t); } }
        else run(s, f, g, dt, wind, true);
        // a breath of evenness over time
        { vector<Skirt> o(out.begin() + f, out.begin() + g + 1); int n = g - f + 1, rad = std::max(1, (int)std::lround(.018 / dt)); if (n > 3) for (int i = 0; i < n; i++) for (int q = 0; q < COLS; q++) for (int k = 1; k < 3; k++) { D3 sum; double w = 0; for (int j = -rad; j <= rad; j++) { int z = i + j; if (loop) z = ((z % n) + n) % n; else z = std::clamp(z, 0, n - 1); double e = 1 + std::cos(3.14159 * j / (rad + 1)); sum = sum + (o[z].p[q][k] - o[z].p[q][0]) * e; w += e; } out[f + i].p[q][k] = out[f + i].p[q][0] + sum * (1 / w); } }
        f = g + 1; }
    // how well the legs stay inside
    for (int f = 0; f < total; f += std::max(1, fine / 2)) for (int c = 0; c < COLS; c++) for (int k = 0; k < 2; k++) for (int q = 0; q < 4; q++) for (int g = 0; g < 6; g++) { if (g % 3 == 2) continue; D3 w; double d = toLeg(mix(out[f].p[c][k], out[f].p[c][k + 1], AT[q]), lg[f][g], w), in = gap[c][k][q] - d; seen++; bad += in > 1.2; deep = std::max(deep, in); }
    // the bones
    int id = 0; for (auto& p : m.part) id = std::max(id, (int)p.id); int parent = m.part[pel].id + 1; vector<Part> made; vector<char> used(256, 0); for (auto& p : m.part) used[p.id] = 1; const Part like = m.part[bone[0][0]];
    for (int c = 0; c < COLS; c++) for (int s = 0; s < 2; s++) { Part p; p.name = name(c, s); int nid = 0; while (used[nid]) nid++; if (nid > 254) throw std::runtime_error("no bone number left"); used[nid] = 1; p.id = (u8)nid; p.parent = (u8)(s ? made.back().id + 1 : parent); p.pivot = false; p.length = (float)len1[c][s]; p.start = m.part[pel].start;
        D3 side = rest[(c + 1) % COLS][s + 1] - rest[(c + 7) % COLS][s + 1]; M3 B = frame(rest[c][s + 1] - rest[c][s], side); X parentRest = pr; for (int i = 0; i < 16; i++) p.bind[i] = i == 15 ? 1.f : 0.f; double mirror = m.part[pel].k[0].s.x < 0 && dot(cross(pr.r.r[0], pr.r.r[1]), pr.r.r[2]) < 0 ? -1 : 1; (void)mirror; (void)parentRest;
        for (int i = 0; i < 3; i++) { p.bind[i * 4] = (float)B.r[i].x; p.bind[i * 4 + 1] = (float)B.r[i].y; p.bind[i * 4 + 2] = (float)B.r[i].z; } p.bind[12] = (float)rest[c][s].x; p.bind[13] = (float)rest[c][s].y; p.bind[14] = (float)rest[c][s].z; p.k.resize(total);
        for (int f = 0; f < total; f++) { auto world = [&](int seg) { D3 now = out[f].p[c][seg + 1] - out[f].p[c][seg]; M3 H = T(pr.r) * pw[f].r; D3 sd0 = side * H, sd1 = out[f].p[(c + 1) % COLS][seg + 1] - out[f].p[(c + 7) % COLS][seg + 1]; M3 A = frame(now, sd0), Z = frame(now, sd1); return mat(slerp(quat(A), quat(Z), .6)); };
            M3 W = world(s); M3 P = s ? world(0) : pw[f].r; D3 Pp = s ? out[f].p[c][0] : pw[f].p; M3 L = W * T(P); auto& k = p.k[f]; bool flip = dot(cross(L.r[0], L.r[1]), L.r[2]) < 0; if (flip) k.s = {-1, -1, -1}, L = {{L.r[0] * -1, L.r[1] * -1, L.r[2] * -1}}; k.q = quat(L); k.p = (out[f].p[c][s] - Pp) * T(P); if (f && k.q.w * p.k[f - 1].q.w + k.q.x * p.k[f - 1].q.x + k.q.y * p.k[f - 1].q.y + k.q.z * p.k[f - 1].q.z < 0) k.q = {-k.q.w, -k.q.x, -k.q.y, -k.q.z}; }
        made.push_back(p); }
    m.part.insert(m.part.end(), made.begin(), made.end());
    seatedCloth(m);
    write(m, a[1]); std::stringstream o; o << a[1].substr(a[1].find_last_of("/\\") + 1) << "\tposes " << total << "\tleg through cloth " << std::lround(10000. * bad / std::max<size_t>(1, seen)) / 100. << "% of points, deepest " << deep; return o.str();
}
int main(int argc, char** argv) {
    if (argc == 4 && std::string(argv[1]) == "--seated") {
        // Preserve original half-float keys on every untouched track.
        Motion m = read(argv[2], false);
        int count = seatedCloth(m);
        if (count) write(m, argv[3]);
        printf("%d seated frames\n", count);
        return 0;
    }
    if (argc < 3) return 1; vector<vector<std::string>> jobs; std::ifstream f(argv[1]); std::string line, x; while (std::getline(f, line)) { std::stringstream ss(line); vector<std::string> a; while (std::getline(ss, x, '\t')) a.push_back(x); if (a.size() > 3) jobs.push_back(a); }
    std::atomic<size_t> next{0}; std::mutex lock; int bad = 0; vector<std::thread> t; for (int i = 0; i < atoi(argv[2]); i++) t.emplace_back([&] { while (true) { size_t j = next++; if (j >= jobs.size()) return; std::string r; try { r = job(jobs[j]); } catch (std::exception& e) { r = "FAILED " + jobs[j][0] + ": " + e.what(); std::lock_guard g(lock); bad++; } std::lock_guard g(lock); printf("%s\n", r.c_str()); fflush(stdout); } });
    for (auto& q : t) q.join(); return bad ? 2 : 0;
}
