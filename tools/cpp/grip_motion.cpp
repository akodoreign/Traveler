// Hands that hold: turns every hand around the handle it carries, bends the arm to suit, and closes the fingers; free hands hang
// with softly bent, living fingers. (No finger ever moved in the old motions, and handles ran along the flat hand.)
//   grip_motion JOBS.txt [threads]    lines (tab-separated): IN.mot OUT.mot FINE SLIDE HANDLE st:en:loop:fist;...   (st, en in old frames)
// The weapon's bone keeps its path (its y axis is the handle, the blade towards +y): only arms and fingers change. SLIDE: how far
// a hand may move along the handle to spare the wrist (staffs), HANDLE: radius of the handle.
//  1 for every fourth fine frame and every hand near the handle: all turns around the handle and places along it are weighed
//    (bent wrist, twisted forearm, reach, distance from where the hand was), and the cheapest PATH through the clip is taken
//  2 shoulder and elbow follow (two-bone solution that keeps the elbow on its side)
//  3 fingers close to the handle's thickness; else they rest; fist=1 clips clench the hand when it is fast
// Build: tools/cpp/build.bat
#include "motion.h"
#include "mesh.h"
#include <map>
#include <mutex>
struct Hold { vector<double> on, turn, slide; };
struct Arm { int upper, fore, hand; X rUpper, rFore, rHand; double l1, l2; int side; };
static const int TURNS = 48; static const double PI = 3.14159265358979;
static Arm arm(const Rig& r, const std::string& s) { Arm a; a.upper = r.at.at("upper" + s); a.fore = r.at.at("fore" + s); a.hand = r.at.at("hand" + s); a.rUpper = r.bind(a.upper); a.rFore = r.bind(a.fore); a.rHand = r.bind(a.hand); a.l1 = len(a.rFore.p - a.rUpper.p); a.l2 = len(a.rHand.p - a.rFore.p); a.side = s == "N" ? 1 : -1; return a; }
struct Fit { M3 hand; D3 wrist, elbow; double cost; };
// how the RESTING figure is carried by a bone: v (rest direction) -> v * inv(rest) * world
static M3 carried(const X& rest, const X& now) { return T(rest.r) * now.r; }
static Fit fit(const Arm& a, D3 onRod, D3 rod, double roll, double radius, D3 shoulder, D3 elbowWas, const M3& foreWas) {
    // in the resting hand: handle lies aslant through the fist, towards the thumb and a little towards the fingers
    D3 h = unit(D3{std::cos(.24), -std::sin(.24), 0}), n{0, 0, (double)a.side}, c{.05, -3.05, a.side * (.62 + radius)};
    D3 u = unit(cross(h, n)); D3 e1 = unit(cross(rod, std::fabs(rod.y) < .9 ? D3{0, 1, 0} : D3{1, 0, 0})), e2 = cross(rod, e1); D3 N = e1 * std::cos(roll) + e2 * std::sin(roll), U = unit(cross(rod, N));
    M3 A{{h, n, u}}, B{{rod, N, U}}; Fit f; f.hand = T(A) * B; f.wrist = onRod - c * f.hand;
    D3 d = f.wrist - shoulder; double l = len(d), most = (a.l1 + a.l2) * .992, over = std::max(0., l - most), under = std::max(0., 7.5 - l); D3 dir = unit(d, {0, -1, 0}); double L = std::clamp(l, 6., most);
    double x = (a.l1 * a.l1 - a.l2 * a.l2 + L * L) / (2 * L), y = std::sqrt(std::max(0., a.l1 * a.l1 - x * x)); D3 side = elbowWas - shoulder; side = side - dir * dot(side, dir);
    D3 rest{-.75, -.35, -.55 * a.side}; rest = rest - dir * dot(rest, dir); D3 pole = unit(unit(side, rest) * std::min(1., len(side) / 3) + unit(rest) * .45); f.elbow = shoulder + dir * x + pole * y;
    D3 F = unit(f.wrist - f.elbow), v = F * T(f.hand); double flex = std::atan2(v.z * a.side, -v.y), dev = std::atan2(v.x, std::sqrt(v.y * v.y + v.z * v.z)); if (v.y > 0) dev += v.x >= 0 ? .6 : -.6;
    M3 fore = foreWas * fromTo(D3{0, -1, 0} * foreWas, F); D3 a1 = D3{1, 0, 0} * fore, a2 = D3{1, 0, 0} * f.hand; a2 = unit(a2 - F * dot(a2, F), a1); double tw = std::atan2(dot(cross(a1, a2), F), dot(a1, a2));
    auto over2 = [](double x, double free, double scale) { x = std::max(0., std::fabs(x) - free) / scale; return x * x; };
    f.cost = over2(flex, .35, .45) + over2(dev + .08, .22, .26) + over2(tw, .9, .7) + (flex * flex + dev * dev + tw * tw * .3) * .12 + over * over * 1.5 + under * under * .5; return f;
}
struct Now { D3 shoulder, elbow, rodAt, rod; M3 fore; double near, along; };
static Now look(const Rig& r, const Arm& a, int weapon, int f) {
    Now n; X s = r.world(a.upper, f), e = r.world(a.fore, f), h = r.world(a.hand, f), w = r.world(weapon, f); n.shoulder = s.p; n.elbow = e.p; n.fore = carried(a.rFore, e); n.rod = unit(D3{0, 1, 0} * w.r); n.rodAt = w.p;
    D3 palm = h.p + D3{0, -3.4, 0} * carried(a.rHand, h); n.along = dot(palm - w.p, n.rod); D3 off = palm - (w.p + n.rod * n.along); n.near = w.size < .5 ? 0 : soft((4.2 - len(off)) / 1.8); return n;
}
static Hold solve(const Rig& r, const Arm& a, int weapon, int f0, int f1, bool loop, double slide, double radius, const Hold* other, int step) {
    int n = f1 - f0 + 1; Hold h; h.on.assign(n, 0); h.turn.assign(n, 0); h.slide.assign(n, 0); vector<int> at; for (int f = 0; f < n; f += step) at.push_back(f); if (at.back() != n - 1) at.push_back(n - 1); int K = (int)at.size();
    int S = slide > 0 ? 2 * std::min(10, (int)std::ceil(slide / 1.2)) + 1 : 1; auto place = [&](int s) { return S == 1 ? 0. : (s - S / 2) * slide / (S / 2); }; vector<Now> now(K); double any = 0; for (int k = 0; k < K; k++) now[k] = look(r, a, weapon, f0 + at[k]), any = std::max(any, now[k].near); if (any < .05) return h;
    int states = TURNS * S; vector<float> own((size_t)K * states), best((size_t)K * states, 1e9f); vector<int> from((size_t)K * states, 0);
    for (int k = 0; k < K; k++) for (int s = 0; s < S; s++) for (int t = 0; t < TURNS; t++) { auto& w = now[k]; double u = place(s); Fit f = fit(a, w.rodAt + w.rod * (w.along + u), w.rod, t * 2 * PI / TURNS, radius, w.shoulder, w.elbow, w.fore); double c = f.cost + u * u / std::max(4., slide * slide) * 1.2; if (other && other->on[at[k]] > .3) { double gap = std::fabs(w.along + u - other->slide[at[k]]); if (gap < 3.7) c += (3.7 - gap) * (3.7 - gap) * 3; } own[(size_t)k * states + s * TURNS + t] = (float)(c * (.15 + w.near)); }
    for (int i = 0; i < states; i++) best[i] = own[i];
    for (int k = 1; k < K; k++) for (int s = 0; s < S; s++) for (int t = 0; t < TURNS; t++) { float b = 1e9f; int by = 0; for (int ds = -2; ds <= 2; ds++) { int s2 = s + ds; if (s2 < 0 || s2 >= S) continue; for (int dt = -5; dt <= 5; dt++) { int t2 = (t + dt + TURNS) % TURNS; float c = best[(size_t)(k - 1) * states + s2 * TURNS + t2] + .05f * dt * dt + .5f * ds * ds; if (c < b) b = c, by = s2 * TURNS + t2; } } best[(size_t)k * states + s * TURNS + t] = b + own[(size_t)k * states + s * TURNS + t]; from[(size_t)k * states + s * TURNS + t] = by; }
    int end = 0; { float b = 1e9f; for (int i = 0; i < states; i++) if (best[(size_t)(K - 1) * states + i] < b) b = best[(size_t)(K - 1) * states + i], end = i; }
    vector<int> path(K); for (int k = K - 1; k >= 0; k--) { path[k] = end; end = from[(size_t)k * states + end]; }
    vector<double> turn(K), sl(K); for (int k = 0; k < K; k++) { double t = (path[k] % TURNS) * 2 * PI / TURNS; if (k) { while (t - turn[k - 1] > PI) t -= 2 * PI; while (t - turn[k - 1] < -PI) t += 2 * PI; } turn[k] = t; sl[k] = now[k].along + place(path[k] / TURNS); }
    // the solution is kept as angles in the handle's own frame: smooth between the frames that were weighed
    for (int k = 0; k + 1 < K; k++) for (int f = at[k]; f <= at[k + 1]; f++) { double t = (double)(f - at[k]) / std::max(1, at[k + 1] - at[k]); h.turn[f] = turn[k] + (turn[k + 1] - turn[k]) * t; h.slide[f] = sl[k] + (sl[k + 1] - sl[k]) * t; } if (K == 1) h.turn[0] = turn[0], h.slide[0] = sl[0];
    for (int f = 0; f < n; f++) h.on[f] = look(r, a, weapon, f0 + f).near; bool closed = loop && std::fabs(h.turn[0] - h.turn[n - 1]) < 1 && n > 8; smooth(h.turn, closed, step * 1.1); smooth(h.slide, closed, step * 1.1); smooth(h.on, loop && n > 8, step * .8); return h;
}

static std::string job(const vector<std::string>& a) {
    Motion m = read(a[0]); Rig r(m); int fine = std::stoi(a[2]); double slide = std::stod(a[3]), radius = std::stod(a[4]); vector<Clip> clips; { std::stringstream ss(a[5]); std::string c; while (std::getline(ss, c, ';')) { Clip k{}; int lp = 0, fi = 0; if (sscanf_s(c.c_str(), "%d:%d:%d:%d", &k.st, &k.en, &lp, &fi) >= 3) { k.loop = lp; k.fist = fi; clips.push_back(k); } } }
    if (!r.has("indexN1") || !r.has("handN") || !r.has("handF")) return a[1] + "\tno fingers"; int total = (int)m.part[r.at["handN"]].k.size(); if (total < 2) return a[1] + "\tone pose";
    // every frame belongs to its shortest clip
    std::sort(clips.begin(), clips.end(), [](auto& x, auto& y) { return x.en - x.st < y.en - y.st; }); vector<int> owner(total, -1); vector<std::array<int, 4>> run;      // from, to, loop, fist
    for (size_t i = 0; i < clips.size(); i++) for (int f = clips[i].st * fine; f < std::min(total, std::max(clips[i].en * fine, clips[i].st * fine + 1)); f++) if (f >= 0 && owner[f] < 0) owner[f] = (int)i;
    for (int f = 0; f < total;) { int g = f; while (g + 1 < total && owner[g + 1] == owner[f]) g++; bool whole = owner[f] >= 0 && f == clips[owner[f]].st * fine && g >= clips[owner[f]].en * fine - 1; run.push_back({f, g, owner[f] >= 0 && clips[owner[f]].loop && whole, owner[f] >= 0 ? clips[owner[f]].fist : 0}); f = g + 1; }
    int weapon = r.has("weapon") ? r.at["weapon"] : -1; double held = 0, worst = 0; vector<vector<double>> grip(2, vector<double>(total, 0)), fist = grip; Rig old(*new Motion(m)); Arm arms[2] = {arm(old, "N"), arm(old, "F")};
    if (weapon >= 0) for (auto& c : run) { Hold h[2]; for (int s = 0; s < 2; s++) h[s] = solve(old, arms[s], weapon, c[0], c[1], c[2], slide, radius, s ? &h[0] : nullptr, std::max(2, fine / 2));
        for (int s = 0; s < 2; s++) for (int f = c[0]; f <= c[1]; f++) { double on = h[s].on[f - c[0]]; grip[s][f] = on; if (on < .01) continue; held++; Now w = look(old, arms[s], weapon, f); Fit q = fit(arms[s], w.rodAt + w.rod * h[s].slide[f - c[0]], w.rod, h[s].turn[f - c[0]], radius, w.shoulder, w.elbow, w.fore); if (on > .9) worst = std::max(worst, q.cost);
            X u = old.world(arms[s].upper, f), e = old.world(arms[s].fore, f), hd = old.world(arms[s].hand, f); Q was[3] = {m.part[arms[s].upper].k[f].q, m.part[arms[s].fore].k[f].q, m.part[arms[s].hand].k[f].q};
            M3 U = carried(arms[s].rUpper, u); U = U * fromTo(e.p - u.p, q.elbow - w.shoulder); setWorld(r, arms[s].upper, f, arms[s].rUpper.r * U);
            D3 F = unit(q.wrist - q.elbow); M3 G = w.fore * fromTo(hd.p - e.p, F); D3 a1 = D3{1, 0, 0} * G, a2 = D3{1, 0, 0} * q.hand; a2 = unit(a2 - F * dot(a2, F), a1); double tw = std::atan2(dot(cross(a1, a2), F), dot(a1, a2)); G = G * about(F, tw * .72); setWorld(r, arms[s].fore, f, arms[s].rFore.r * G); setWorld(r, arms[s].hand, f, arms[s].rHand.r * q.hand);
            if (on < .995) for (int j = 0; j < 3; j++) { int b = j == 0 ? arms[s].upper : j == 1 ? arms[s].fore : arms[s].hand; m.part[b].k[f].q = slerp(was[j], m.part[b].k[f].q, on); } } }
    // fists where a fast hand carries nothing
    int chest = r.has("chest") ? r.at["chest"] : -1; if (chest >= 0) for (auto& c : run) if (c[3]) for (int s = 0; s < 2; s++) { vector<double> v(c[1] - c[0] + 1, 0); for (int f = c[0]; f <= c[1]; f++) v[f - c[0]] = .75; smooth(v, false, fine); for (int f = c[0]; f <= c[1]; f++) fist[s][f] = v[f - c[0]] * (1 - grip[s][f]); }
    // fingers: curl of the three joints: resting, around a handle, clenched
    struct Curl { double rest[3], hold[3], fist[3]; }; static const Curl C[4] = {{{16, 22, 12}, {58, 74, 40}, {76, 96, 58}}, {{19, 27, 15}, {63, 78, 43}, {80, 98, 60}}, {{24, 32, 18}, {66, 80, 44}, {82, 98, 60}}, {{29, 36, 20}, {66, 76, 42}, {80, 94, 56}}}; const char* FN[4] = {"index", "middle", "ring", "little"}; double thick = (radius - .55) * 22;
    for (int s = 0; s < 2; s++) { std::string S = s ? "F" : "N"; int side = s ? -1 : 1; for (auto& c : run) { int n = c[1] - c[0] + 1; for (int f = c[0]; f <= c[1]; f++) { double g = grip[s][f], k = fist[s][f], free = std::max(0., 1 - g - k), phase = n > 1 ? 2 * PI * (f - c[0]) / (c[2] ? n : n * 1.3) : 0;
            for (int i = 0; i < 4; i++) for (int j = 0; j < 3; j++) { std::string nm = FN[i] + S + std::to_string(j + 1); if (!r.has(nm)) continue; int b = r.at[nm]; double live = 3.2 * std::sin(phase + i * .7 + j * .4 + s * 1.9), deg = free * (C[i].rest[j] + live) + g * (C[i].hold[j] - thick * (j < 2)) + k * (c[3] == 2 && i == 0 ? 4 : C[i].fist[j]); X rest = old.bind(b); D3 ax = D3{1, 0, 0} * T(rest.r); m.part[b].k[f].q = quat(about(ax, deg * side * PI / 180) * mat(m.part[b].k[f].q)); }
            for (int j = 0; j < 2; j++) { std::string nm = "thumb" + S + std::to_string(j + 1); if (!r.has(nm)) continue; int b = r.at[nm]; X rest = old.bind(b); D3 across = D3{0, 0, 1} * T(rest.r), in = D3{1, 0, 0} * T(rest.r); double bend = free * (j ? 12 : 6) + g * (j ? 34 : 26) + k * (j ? 48 : 34), op = free * 6 + g * (j ? 24 : 34) + k * (j ? 30 : 44); m.part[b].k[f].q = quat(about(in, (j ? .4 : 1.) * bend * side * PI / 180) * about(across, -op * PI / 180) * mat(m.part[b].k[f].q)); } } } }
    write(m, a[1]); std::stringstream o; o << a[1].substr(a[1].find_last_of("/\\") + 1) << "\tframes " << total << "\thand holds " << (int)held << "\thardest " << worst; return o.str();
}
int main(int argc, char** argv) {
    if (argc < 2) return 1; vector<vector<std::string>> jobs; std::ifstream f(argv[1]); std::string line, x; while (std::getline(f, line)) { std::stringstream ss(line); vector<std::string> a; while (std::getline(ss, x, '\t')) a.push_back(x); if (a.size() > 5) jobs.push_back(a); }
    std::atomic<size_t> next{0}; std::mutex lock; int bad = 0; vector<std::thread> t; for (int i = 0; i < (argc > 2 ? atoi(argv[2]) : 8); i++) t.emplace_back([&] { while (true) { size_t j = next++; if (j >= jobs.size()) return; std::string r; try { r = job(jobs[j]); } catch (std::exception& e) { r = "FAILED " + jobs[j][0] + ": " + e.what(); std::lock_guard g(lock); bad++; } std::lock_guard g(lock); printf("%s\n", r.c_str()); fflush(stdout); } });
    for (auto& q : t) q.join(); return bad ? 2 : 0;
}
